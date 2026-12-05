"""P1-A RDF/JSON-LD 구조 무결성·온톨로지 준수 감사.

- Turtle(data/rdf/gdt.ttl)과 JSON-LD(data/entities.json)를 rdflib로 각각 해석하고 같은 그래프인지 비교한다
  (빈 노드가 있으면 rdflib.compare.isomorphic, 없으면 트리플 집합 비교).
- 클래스·술어·IRI 네임스페이스·리터럴 자료형·언어 태그·참조 해소·좌표·정의역/치역을 센다.
- 정의역/치역 규칙은 매핑어휘표 '어휘 검증'·'신규정의(kogdt)' 시트에서 읽는다(저장소에 SHACL 형상이 없다).
  schema.org 정의역은 domainIncludes(기대값)이고 RDFS 정의역은 추론 규칙이므로, 벗어남은 '오류'가 아니라
  '기대 정의역 밖'으로 분류한다.

출력: evidence/rdf_integrity_findings.csv, rdf_predicate_profile.csv, rdf_iri_namespaces.csv,
      rdf_domain_range.csv, rdf_stats.json, checks/audit_rdf_integrity.json
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (BASE, DC, EVID, JSONLD, KOAD, OWL, PROV, RDF, RDF_TYPE, RDFS, ROOT, SC, SKOS, TTL, VOC,  # noqa: E402
                     WORKBOOK, XSD, Checks, G, _term, curie, expand, fmt_obj, iri_dataset, read_csv, short, write_csv, write_json)

FIND_FIELDS = ["finding_id", "category", "status", "count", "denominator", "example_subject", "example_predicate",
               "example_object", "detail", "evidence", "reproduce"]
CMD = "py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/audit_rdf_integrity.py"

RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_DT = re.compile(r"^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2}):(\d{2})(\.\d+)?(Z|[+-]\d{2}:\d{2})?$")
RE_DEC = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
RE_INT = re.compile(r"^[+-]?\d+$")
RE_NNI = re.compile(r"^\+?\d+$")
SUSPECT = re.compile(r"(JDT:|urn:jdt|example\.org|localhost|file://|\bTODO\b|\bTBD\b|\bdummy\b|lorem|샘플|예시값|^None$|^nan$|^null$|^NaN$)", re.I)


def valid_lexical(lex, dtype):
    if dtype == XSD + "date":
        if not RE_DATE.match(lex):
            return False
        try:
            dt.date.fromisoformat(lex)
            return True
        except ValueError:
            return False
    if dtype == XSD + "dateTime":
        m = RE_DT.match(lex)
        if not m:
            return False
        try:
            dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}")
            return True
        except ValueError:
            return False
    if dtype == XSD + "decimal":
        return bool(RE_DEC.match(lex))
    if dtype == XSD + "integer":
        return bool(RE_INT.match(lex))
    if dtype == XSD + "nonNegativeInteger":
        return bool(RE_NNI.match(lex))
    if dtype == XSD + "boolean":
        return lex in ("true", "false", "1", "0")
    if dtype == XSD + "anyURI":
        return bool(re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:\S+$", lex))
    return True


def parse_graph(path, fmt):
    from rdflib import Graph
    t0 = time.time()
    g = Graph()
    g.parse(path, format=fmt)
    return g, time.time() - t0


def workbook_rules():
    """'어휘 검증' 시트: 용어 → (종류, 정의역 목록, 치역 목록, 클래스 경로). '신규정의(kogdt)': kogdt 용어 → (유형, 값 형태, 권고 코드)."""
    import openpyxl
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True, read_only=True)
    terms, ancestors = {}, defaultdict(set)
    for r in wb["어휘 검증"].iter_rows(min_row=2, values_only=True):
        if not r[0] or ":" not in str(r[0]):
            continue
        term = str(r[0]).strip()
        dom = [x.strip() for x in str(r[4] or "").split(",") if x.strip()]
        rng = [x.strip() for x in str(r[5] or "").split(",") if x.strip()]
        terms[term] = {"exists": r[2], "kind": r[3], "domain": dom, "range": rng}
        if r[3] == "class" and r[10]:
            for path in str(r[10]).split("|"):
                for name in path.split(">"):
                    name = name.strip()
                    if name:
                        ancestors[term].add(name if ":" in name else "schema:" + name)
    kog = {}
    for r in wb["신규정의(kogdt)"].iter_rows(min_row=2, values_only=True):
        if isinstance(r[0], str) and r[0].startswith("kogdt:"):
            kog[r[0]] = {"kind": r[2], "ptype": r[3], "form": r[4], "code": r[9]}
    return terms, ancestors, kog


def main():
    ck = Checks("audit_rdf_integrity")
    findings = []

    def find(fid, cat, status, count, denom, ex=(None, None, None), detail="", evidence=""):
        s, p, o = ex
        findings.append({"finding_id": fid, "category": cat, "status": status, "count": count, "denominator": denom,
                         "example_subject": curie(s) if s else "", "example_predicate": curie(p) if p else "",
                         "example_object": fmt_obj(o) if isinstance(o, tuple) else (o or ""), "detail": detail,
                         "evidence": evidence, "reproduce": CMD})

    # ── 1. 해석·동등성 ──
    print("Turtle 해석…", flush=True)
    gt, tt = parse_graph(TTL, "turtle")
    print(f"  {len(gt):,} triples · {tt:.0f}s", flush=True)
    print("JSON-LD 해석(내장 context, 원격 요청 없음)…", flush=True)
    gj, tj = parse_graph(JSONLD, "json-ld")
    print(f"  {len(gj):,} triples · {tj:.0f}s", flush=True)
    from rdflib import BNode
    bn_t = sum(1 for t in gt for x in t if isinstance(x, BNode))
    bn_j = sum(1 for t in gj for x in t if isinstance(x, BNode))
    if bn_t or bn_j:
        from rdflib.compare import isomorphic
        same = isomorphic(gt, gj)
        how = "rdflib.compare.isomorphic(빈 노드 있음)"
        only_t = only_j = None
    else:
        st = {(s, p, o) for s, p, o in gt}
        sj = {(s, p, o) for s, p, o in gj}
        only_t, only_j = len(st - sj), len(sj - st)
        same = only_t == 0 and only_j == 0
        how = "트리플 집합 비교(빈 노드 0)"
        del st, sj
    ck.add("RDF-01", "Turtle 해석", "PASS", "", f"{len(gt):,} 트리플, {tt:.0f}초", evidence="data/rdf/gdt.ttl")
    ck.add("RDF-02", "JSON-LD 해석", "PASS", "", f"{len(gj):,} 트리플, {tj:.0f}초", evidence="data/entities.json")
    ck.add("RDF-03", "JSON-LD ≡ Turtle (같은 2026-12-01 스냅숏)", "PASS" if same else "FAIL", f"{len(gt):,}",
           f"{how}: Turtle에만 {only_t} · JSON-LD에만 {only_j}" if only_t is not None else how, "동일")
    ck.add("RDF-04", "빈 노드 수", "PASS" if not (bn_t or bn_j) else "INFO", "", f"Turtle {bn_t} · JSON-LD {bn_j}")
    find("RDF-03", "serialization", "PASS" if same else "FAIL", 0 if same else (only_t or 0) + (only_j or 0), len(gt),
         detail=how, evidence="data/rdf/gdt.ttl; data/entities.json")
    rdflib_ill = sum(1 for _, _, o in gt if getattr(o, "ill_typed", False))
    ck.add("RDF-05", "rdflib ill_typed 리터럴", "PASS" if not rdflib_ill else "FAIL", len(gt), rdflib_ill, 0)

    # JSON 수준: @graph 노드 @id 중복
    doc = json.loads(JSONLD.read_text(encoding="utf-8"))
    ids = Counter(n.get("@id") for n in doc["@graph"])
    dup = [k for k, v in ids.items() if v > 1]
    ck.add("RDF-06", "JSON-LD @graph 노드 @id 중복", "PASS" if not dup else "FAIL", len(doc["@graph"]), len(dup), 0,
           note="; ".join(map(str, dup[:5])))
    ctx = doc["@context"]
    del doc

    g = G([(str(s), str(p), _term(o)) for s, p, o in gt])
    del gj
    triples = g.triples
    N = len(triples)

    # ── 2. 클래스·장소 구조 ──
    type_count = Counter(o[1] for _, p, o in triples if p == RDF_TYPE)
    places = g.subjects_of_type(VOC + "Place")
    place_ds = Counter(iri_dataset(p) for p in places)
    combo = Counter((iri_dataset(p), " + ".join(sorted(curie(t) for t in g.types[p] if t != VOC + "Place"))) for p in places)
    stats = {"triples": N, "subjects": len(g.spo), "predicates": len(g.pidx), "types": {curie(k): v for k, v in type_count.most_common()},
             "places_by_dataset": dict(place_ds), "place_class_combos": {f"{a} | {b}": v for (a, b), v in sorted(combo.items())}}
    ck.add("RDF-07", "kogdt:Place 노드", "INFO", "", f"{len(places):,} = " + " + ".join(f"{k} {v}" for k, v in place_ds.most_common()))
    no_schema = [p for p in places if not any(t.startswith(SC) for t in g.types[p])]
    ck.add("RDF-08", "장소마다 schema 클래스 1개 이상", "PASS" if not no_schema else "FAIL", len(places), len(places) - len(no_schema), len(places))
    nonplace = [(p, t) for p in places for t in g.types[p] if t in (SC + "Event", SC + "TouristTrip")]
    find("RDF-09", "class", "PARTIAL", len(nonplace), len(places), (nonplace[0][0], RDF_TYPE, ("I", nonplace[0][1])) if nonplace else (None, None, None),
         "kogdt:Place 노드가 schema:Event·schema:TouristTrip(schema:Place 하위 아님)으로 함께 선언됨. 어휘표 '클래스 매핑' NOT_PLACE 등급과 같은 사실. "
         "kogdt:Place ⊑ schema:Place는 선언 보류(DEFERRED)라 논리 모순은 아니나, 이 노드의 위도·주소는 schema 기대 정의역 밖이다.",
         "evidence/rdf_domain_range.csv")
    ck.add("RDF-09", "장소이면서 schema:Event/TouristTrip", "PARTIAL" if nonplace else "PASS", len(places), len(nonplace), 0)

    # 축제 이벤트 노드와 같은 TourAPI 레코드를 가리키는 장소 노드
    events = [s for s in g.subjects_of_type(SC + "Event") if s.startswith(BASE + "event/")]
    dup_ev = []
    for e in events:
        for src in g.iris(e, PROV + "wasDerivedFrom"):
            pl = [s for s, p in g.rev.get(src, []) if p == VOC + "anchorSourceRecord"]
            if pl:
                dup_ev.append((e, src, pl[0]))
    find("RDF-10", "class", "PARTIAL" if dup_ev else "PASS", len(dup_ev), len(events),
         (dup_ev[0][0], PROV + "wasDerivedFrom", ("I", dup_ev[0][1])) if dup_ev else (None, None, None),
         "같은 TourAPI 축제 레코드에서 장소 노드(place/tourapi/…, schema:Event)와 별도 이벤트 노드(event/…)가 따로 나온다. "
         "두 노드를 잇는 술어는 없고 출처 레코드만 공유한다.", "evidence/source_value_checks.csv (OUT-FEST)")

    # ── 3. 술어 프로필 ──
    prof = defaultdict(lambda: {"n": 0, "iri": 0, "lit": 0, "dtypes": Counter(), "langs": Counter(), "subj_types": Counter()})
    for s, p, o in triples:
        r = prof[p]
        r["n"] += 1
        if o[0] == "I":
            r["iri"] += 1
        elif o[0] == "L":
            r["lit"] += 1
            if o[3]:
                r["langs"][o[3]] += 1
            else:
                r["dtypes"][curie(o[2]) if o[2] else "plain"] += 1
    for p in prof:
        c = Counter()
        for s, _ in g.pidx[p]:
            ts = g.types.get(s)
            c[" + ".join(sorted(curie(t) for t in ts)) if ts else "(유형 없음)"] += 1
        prof[p]["subj_types"] = c
    prow = []
    mixed = []
    for p, r in sorted(prof.items(), key=lambda kv: -kv[1]["n"]):
        kinds = (r["iri"] > 0) + (r["lit"] > 0)
        forms = len(r["dtypes"]) + len(r["langs"])
        flag = []
        if kinds > 1:
            flag.append("IRI·리터럴 혼용")
        if forms > 1:
            flag.append("자료형/언어 혼용")
        if flag:
            mixed.append((p, ";".join(flag)))
        prow.append({"predicate": curie(p), "triples": r["n"], "iri_objects": r["iri"], "literal_objects": r["lit"],
                     "datatypes": "; ".join(f"{k} {v}" for k, v in r["dtypes"].most_common()),
                     "languages": "; ".join(f"@{k} {v}" for k, v in r["langs"].most_common()),
                     "subject_types_top": "; ".join(f"{k} {v}" for k, v in r["subj_types"].most_common(4)),
                     "flag": ";".join(flag)})
    write_csv(EVID / "rdf_predicate_profile.csv", prow, list(prow[0].keys()))
    uniform = {}
    for p, why in mixed:
        per = defaultdict(set)
        for s_, o in g.pidx[p]:
            form = "IRI" if o[0] == "I" else (("@" + o[3]) if o[3] else (o[2] or "plain"))
            key = " + ".join(sorted(curie(t) for t in g.types.get(s_, ()))) or "(유형 없음)"
            if p == SC + "value":
                # schema:PropertyValue·LocationFeatureSpecification은 ‘무엇의 값인가’(propertyID, 없으면 name)에 따라 형태가 정해진다.
                kind = [o_[1] for o_ in g.objs(s_, SC + "propertyID")] or [o_[1] for o_ in g.objs(s_, SC + "name")]
                key += " | " + (kind[0] if kind else "(종류 없음)")
            per[key].add(form)
        uniform[p] = all(len(v) == 1 for v in per.values())
    for p, why in mixed:
        r = prof[p]
        if uniform[p]:
            find("RDF-11", "datatype", "INFO", r["n"], r["n"], (None, p, None),
                 f"{curie(p)}: {why} — 주어 유형마다 한 가지 형태(의도된 혼용): 자료형 {dict(r['dtypes'])} 언어 {dict(r['langs'])}",
                 "evidence/rdf_predicate_profile.csv")
            continue
        ex = next(((s, p, o) for s, o in g.pidx[p] if o[0] == "L" and not o[3]), (None, None, None)) if "언어" in why else (None, None, None)
        find("RDF-11", "datatype", "PARTIAL", r["n"], r["n"], ex,
             f"{curie(p)}: {why} — 자료형 {dict(r['dtypes'])} 언어 {dict(r['langs'])} IRI {r['iri']}", "evidence/rdf_predicate_profile.csv")
    nonuni = [(p, w) for p, w in mixed if not uniform[p]]
    ck.add("RDF-11", "술어별 값 형태가 주어 유형마다 한 가지", "PASS" if not nonuni else "PARTIAL", len(prof),
           f"{len(prof) - len(nonuni)}/{len(prof)}",
           note="의도된 혼용(주어 유형별 일정): " + ", ".join(curie(p) for p, w in mixed if uniform[p]) +
                ("; 혼용: " + ", ".join(f"{curie(p)}({w})" for p, w in nonuni) if nonuni else ""))

    # ── 4. 리터럴 어휘 형식 ──
    bad_lex = defaultdict(list)
    tz_less = Counter()
    for s, p, o in triples:
        if o[0] == "L" and o[2]:
            if not valid_lexical(o[1], o[2]):
                bad_lex[(p, o[2])].append((s, o))
            if o[2] == XSD + "dateTime" and not re.search(r"(Z|[+-]\d{2}:\d{2})$", o[1]):
                tz_less[p] += 1
    nbad = sum(len(v) for v in bad_lex.values())
    for (p, d), lst in bad_lex.items():
        find("RDF-12", "datatype", "FAIL", len(lst), prof[p]["n"], (lst[0][0], p, lst[0][1]), f"{curie(d)} 어휘 형식 위반")
    ck.add("RDF-12", "형식 붙은 리터럴의 어휘 형식(xsd:date·dateTime·decimal·integer·boolean·anyURI)", "PASS" if not nbad else "FAIL",
           sum(1 for _, _, o in triples if o[0] == "L" and o[2] and o[2] != XSD + "string"), nbad, 0)
    find("RDF-13", "datatype", "INFO", sum(tz_less.values()), "", (None, None, None),
         "xsd:dateTime에 시간대 없음: " + "; ".join(f"{curie(p)} {n}" for p, n in tz_less.items()) +
         " — 원천에 시간대가 없어 붙이지 않은 것(어휘표 '시간대 정보 없음'). 다른 시간대 자료와 비교할 때 주의")
    ck.add("RDF-13", "시간대 없는 xsd:dateTime", "INFO", "", sum(tz_less.values()))

    # 의심 문자열(구 네임스페이스·예시값·자리값)
    sus = defaultdict(list)
    for s, p, o in triples:
        if o[0] == "L" and SUSPECT.search(o[1]):
            sus[p].append((s, o))
    # skos:notation의 ‘JDT:’ 문자열은 분류 계약(K5 매핑표)의 개념 코드다. 자리값이 아닌지 계약과 대조해 확인한다.
    k5 = read_csv(ROOT / "data/metadata/k5_category_skos_map.csv")
    k5_codes = {r["skos_concept_id"] for r in k5} | {r["parent_concept"] for r in k5 if r["parent_concept"]}
    enum_values = set()
    for fn_ in ("condition_assertions.csv", "match_candidates.csv", "places.csv", "source_records.csv", "spatial_relations.csv"):
        for r in read_csv(ROOT / "data/contract" / fn_):
            enum_values |= {v for v in r.values() if v and len(v) < 40}
    unexplained = 0
    for p, lst in sus.items():
        if p == SKOS + "notation":
            # 열거 값 개념(concept/{용어}/{값})의 notation은 계약 열거 값 그대로다(예: 충돌 없음 ‘NONE’). IRI의 값과 같으면 설명된다.
            off = [(s, o) for s, o in lst if not (o[1] in k5_codes and s == VOC + o[1].split(":", 1)[1])
                   and not (s.startswith(BASE + "concept/") and s.rsplit("/", 1)[1] == o[1] and o[1] in enum_values)]
            unexplained += len(off)
            find("RDF-14", "placeholder", "PARTIAL" if off else "INFO", len(lst), prof[p]["n"], (off or lst)[0][0:1] + (p, (off or lst)[0][1]),
                 f"skos:notation 의심 문자열 {len(lst)}개(‘JDT:’ 분류 코드, 열거 값 ‘NONE’) — 계약 값과 글자 그대로 같고 개념 IRI와 짝이 맞는 것 {len(lst) - len(off)}, 아닌 것 {len(off)}",
                 "data/metadata/k5_category_skos_map.csv")
            continue
        unexplained += len(lst)
        find("RDF-14", "placeholder", "PARTIAL", len(lst), prof[p]["n"], (lst[0][0], p, lst[0][1]),
             "리터럴에 구 네임스페이스·예시·자리값 형태 문자열: " + ", ".join(sorted({short(o[1], 30) for _, o in lst})[:6]))
    ck.add("RDF-14", "리터럴의 구 네임스페이스·예시값·자리값 문자열(계약 코드로 확인된 것 제외)", "PASS" if not unexplained else "PARTIAL",
           sum(len(v) for v in sus.values()), f"설명 안 되는 것 {unexplained} · 계약 코드로 확인 {sum(len(v) for v in sus.values()) - unexplained}", "설명 안 되는 것 0",
           "data/metadata/k5_category_skos_map.csv",
           "‘JDT:’ 표기는 계약 코드 문자열 그대로다(접두어를 kogdt로 바꾸면 계약과 달라진다). 표기 통일은 계약 개정 사안")

    # ── 5. IRI 네임스페이스 ──
    ns = Counter()
    odd = defaultdict(list)
    for s, p, o in triples:
        for pos, x in (("s", s), ("p", p), ("o", o[1] if o[0] == "I" else None)):
            if not x:
                continue
            m = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):(//)?([^/#]*)([/#][^/#]*)?", x)
            key = f"{m.group(1)}://{m.group(3)}{m.group(4) or ''}" if m and m.group(2) else (x.split(":")[0] + ":" if ":" in x else x)
            if x.startswith(BASE):
                key = BASE + x[len(BASE):].split("/")[0] + "/…"
            ns[(key, pos)] += 1
            if re.search(r"example\.(org|com)|localhost|^file:|^urn:jdt|^jdt:|^http://schema\.org|\s|None$|/nan$", x):
                odd[key].append((s, p, o))
    nrow = [{"namespace": k, "position": pos, "count": v} for (k, pos), v in sorted(ns.items(), key=lambda kv: (-kv[1], kv[0]))]
    write_csv(EVID / "rdf_iri_namespaces.csv", nrow, ["namespace", "position", "count"])
    for k, lst in odd.items():
        find("RDF-15", "iri", "FAIL", len(lst), N, lst[0], f"문제 IRI 형태: {k}", "evidence/rdf_iri_namespaces.csv")
    hosts = sorted({k.split("://")[1].split("/")[0] for (k, _) in ns if "://" in k})
    ck.add("RDF-15", "IRI에 example.org·localhost·file:·urn:jdt·http://schema.org·공백 없음", "PASS" if not odd else "FAIL", N,
           sum(len(v) for v in odd.values()), 0, "evidence/rdf_iri_namespaces.csv", "호스트: " + ", ".join(hosts))
    schema_http = sum(v for (k, _), v in ns.items() if k.startswith("http://schema.org"))
    ck.add("RDF-16", "schema.org 표기(https만)", "PASS" if not schema_http else "FAIL", "", f"http://schema.org {schema_http}", 0)
    ctx_ok = ctx.get("@base") == BASE and ctx.get("kogdt") == VOC and ctx.get("schema") == SC
    ck.add("RDF-17", "JSON-LD @context의 @base·kogdt·schema", "PASS" if ctx_ok else "FAIL", "",
           f"@base={ctx.get('@base')} kogdt={ctx.get('kogdt')} schema={ctx.get('schema')}")

    # ── 6. 참조 해소 ──
    undefined = defaultdict(list)
    for s, p, o in triples:
        if o[0] == "I" and o[1].startswith(BASE) and p != RDF_TYPE and not g.is_subject(o[1]):
            seg = o[1][len(BASE):].split("/")[0]
            undefined[seg].append((s, p, o))
    for seg, lst in undefined.items():
        find("RDF-18", "reference", "FAIL", len(lst), "", lst[0], f"내부 IRI({seg}/…)를 가리키나 그 IRI를 주어로 하는 트리플이 없음")
    ck.add("RDF-18", "내부 IRI 참조의 대상 정의", "PASS" if not undefined else "FAIL",
           sum(1 for _, p, o in triples if o[0] == "I" and o[1].startswith(BASE) and p != RDF_TYPE),
           sum(len(v) for v in undefined.values()), 0, note="; ".join(f"{k} {len(v)}" for k, v in undefined.items()))
    # 어휘 IRI(def/…) 정의: 술어·클래스로 쓰인 kogdt 용어가 온톨로지에 선언됐나
    used_terms = {p for p in g.pidx if p.startswith(VOC)} | {o[1] for _, p, o in triples if p == RDF_TYPE and o[1].startswith(VOC)}
    declared = {s for s, p, o in triples if p == RDF_TYPE and o[1] in (RDF + "Property", RDFS + "Class", OWL + "ObjectProperty", OWL + "DatatypeProperty")}
    undeclared = sorted(used_terms - declared)
    ck.add("RDF-19", "kogdt 술어·클래스가 그래프 안 온톨로지에 선언", "PASS" if not undeclared else "FAIL", len(used_terms),
           f"{len(used_terms) - len(undeclared)}/{len(used_terms)}", note=", ".join(curie(x) for x in undeclared))
    for t in undeclared:
        find("RDF-19", "ontology", "FAIL", 1, len(used_terms), (t, None, None), "그래프에서 쓰이나 rdf:Property/rdfs:Class 선언 없음")
    concept_objs = {o[1] for _, p, o in triples if o[0] == "I" and (o[1].startswith(BASE + "concept/") or (o[1].startswith(VOC) and p == VOC + "category"))}
    not_concept = [c for c in concept_objs if SKOS + "Concept" not in g.types.get(c, set())]
    ck.add("RDF-20", "개념 IRI(concept/…, 분류 def/…)가 skos:Concept", "PASS" if not not_concept else "FAIL", len(concept_objs), len(not_concept), 0)

    # ── 7. 좌표 ──
    coord = defaultdict(Counter)
    outside = []
    for p in places:
        ds = iri_dataset(p)
        la, lo = g.lits(p, SC + "latitude"), g.lits(p, SC + "longitude")
        if bool(la) != bool(lo):
            coord[ds]["위도·경도 중 하나만"] += 1
            continue
        if not la:
            coord[ds]["좌표 없음"] += 1
            continue
        y, x = float(la[0][1]), float(lo[0][1])
        coord[ds]["좌표 있음"] += 1
        if not (33 <= y <= 39 and 124 <= x <= 132):
            coord[ds]["국내 범위 밖"] += 1
        elif not (35.70 <= y <= 36.20 and 125.90 <= x <= 127.00):
            coord[ds]["군산 외곽 사각형 밖"] += 1
            outside.append((p, y, x))
        crs = g.iris(p, VOC + "crsStatus")
        coord[ds]["crsStatus=" + (crs[0].rsplit("/", 1)[1] if crs else "(없음)")] += 1
    stats["coordinates"] = {k: dict(v) for k, v in coord.items()}
    no_crs = sum(v.get("crsStatus=(없음)", 0) for v in coord.values())
    ck.add("RDF-21", "좌표 범위(국내·군산 외곽 사각형)", "PASS" if not outside and not any(v.get("국내 범위 밖") for v in coord.values()) else "PARTIAL",
           sum(v["좌표 있음"] for v in coord.values()), f"사각형 밖 {len(outside)}",
           note="사각형: 위도 35.70~36.20, 경도 125.90~127.00(어청도 포함 느슨한 경계). 밖이면 검토 대상이지 오류 단정 아님")
    for p, y, x in outside[:50]:
        find("RDF-21", "coordinate", "PARTIAL", 1, "", (p, SC + "latitude", ("L", f"{y},{x}", "", "")), "군산 외곽 사각형 밖 좌표 — 원천 값 확인 필요")
    ck.add("RDF-22", "좌표가 있는 장소의 좌표계 상태(crsStatus) 진술", "PARTIAL" if no_crs else "PASS",
           sum(v["좌표 있음"] for v in coord.values()), f"crsStatus 없음 {no_crs}",
           note="; ".join(f"{ds}: " + ", ".join(f"{k} {n}" for k, n in sorted(v.items()) if k.startswith("crs")) for ds, v in coord.items()))
    if no_crs:
        ex = next(p for p in places if g.lits(p, SC + "latitude") and not g.iris(p, VOC + "crsStatus"))
        find("RDF-22", "coordinate", "PARTIAL", no_crs, sum(v["좌표 있음"] for v in coord.values()), (ex, SC + "latitude", g.lits(ex, SC + "latitude")[0]),
             "좌표는 진술됐지만 좌표계 확인 수준(crsStatus)이 없는 장소(보조 원천 barrierfree). 좌표계 근거 없는 좌표")

    # ── 8. 정의역·치역(어휘표 규칙) ──
    terms, anc, kog = workbook_rules()
    # 그래프 안 rdfs:subClassOf로 상위 클래스 보강
    sub = defaultdict(set)
    for s, p, o in triples:
        if p == RDFS + "subClassOf":
            sub[curie(s)].add(curie(o[1]))

    def closure(types):
        out = set()
        stack = [curie(t) for t in types]
        while stack:
            t = stack.pop()
            if t in out:
                continue
            out.add(t)
            stack.extend(anc.get(t, ()))
            stack.extend(sub.get(t, ()))
        out.add("schema:Thing")
        return out

    UNIVERSAL = {"rdfs:Resource", "Thing", "schema:Thing"}
    META = {RDF_TYPE, RDFS + "subClassOf", RDFS + "subPropertyOf"}

    def fits(cl, names):
        return bool(UNIVERSAL & set(names)) or any(("schema:" + n if ":" not in n else n) in cl for n in names)

    drows = []
    for p in sorted(g.pidx, key=lambda x: -len(g.pidx[x])):
        c = curie(p)
        rule = terms.get(c)
        k = kog.get(c)
        n = len(g.pidx[p])
        dom_bad, rng_bad, dom_ex, rng_ex = 0, 0, None, None
        bad_types = Counter()
        if rule and rule["domain"]:
            for s, o in g.pidx[p]:
                cl = closure(g.types.get(s, ()))
                if not fits(cl, rule["domain"]):
                    dom_bad += 1
                    bad_types[" + ".join(sorted(curie(t) for t in g.types.get(s, ()))) or "(유형 없음)"] += 1
                    dom_ex = dom_ex or (s, p, o)
        if rule and rule["range"] and p not in META:  # 메타 술어의 치역(외부 클래스 선언)은 그래프 밖 정의라 검사하지 않음
            for s, o in g.pidx[p]:
                ok = True
                rset = set(rule["range"])
                if o[0] == "L":
                    lit_ok = {"Text", "rdfs:Literal", "URL", "Number", "Boolean", "Date", "DateTime", "Integer",
                              "xsd:dateTime", "skos:Concept"} & rset
                    if o[2] == XSD + "boolean":
                        ok = "Boolean" in rset or "Text" in rset or "rdfs:Literal" in rset
                    elif o[2] in (XSD + "decimal", XSD + "integer", XSD + "nonNegativeInteger"):
                        ok = bool({"Number", "Integer", "Text", "rdfs:Literal"} & rset)
                    elif o[2] in (XSD + "date",):
                        ok = bool({"Date", "DateTime", "rdfs:Literal", "Text"} & rset)
                    elif o[2] in (XSD + "dateTime",):
                        ok = bool({"DateTime", "xsd:dateTime", "rdfs:Literal", "Text"} & rset)
                    elif o[2] == XSD + "anyURI":
                        ok = "URL" in rset
                    else:
                        ok = bool({"Text", "rdfs:Literal", "URL"} & rset) or not lit_ok and False
                else:
                    cl = closure(g.types.get(o[1], ())) if o[0] == "I" else set()
                    ok = fits(cl, rset) or "URL" in rset or "Thing" in rset
                if not ok:
                    rng_bad += 1
                    rng_ex = rng_ex or (s, p, o)
        kog_issue = ""
        if k:
            if k["ptype"] == "Object Property":
                lit = sum(1 for _, o in g.pidx[p] if o[0] != "I")
                if lit:
                    kog_issue = f"Object Property인데 리터럴 {lit}"
                if k["code"] == "VALUE_TO_SKOS":
                    nc = sum(1 for _, o in g.pidx[p] if o[0] == "I" and SKOS + "Concept" not in g.types.get(o[1], set()))
                    if nc:
                        kog_issue += f" SKOS 개념 아닌 값 {nc}"
            elif k["ptype"] == "Datatype Property":
                iri = sum(1 for _, o in g.pidx[p] if o[0] == "I")
                if iri:
                    kog_issue = f"Datatype Property인데 IRI {iri}"
                form = str(k["form"] or "")
                if form.startswith("xsd:"):
                    wrong = sum(1 for _, o in g.pidx[p] if o[0] == "L" and o[2] != expand(form))
                    if wrong:
                        kog_issue += f" 자료형 {form} 아님 {wrong}"
        rule_src = "어휘 검증" if rule else ("신규정의(kogdt)" if k else "규칙 없음")
        drows.append({"predicate": c, "triples": n, "rule_source": rule_src,
                      "declared_domain": ", ".join(rule["domain"]) if rule else (k["ptype"] if k else ""),
                      "declared_range": ", ".join(rule["range"]) if rule else (str(k["form"]) if k else ""),
                      "outside_expected_domain": dom_bad, "outside_domain_subject_types": "; ".join(f"{a} {b}" for a, b in bad_types.most_common(4)),
                      "outside_expected_range": rng_bad, "kogdt_rule_issue": kog_issue.strip(),
                      "example": " ".join(x for x in (curie(dom_ex[0]) if dom_ex else "", fmt_obj(rng_ex[2]) if rng_ex else "") if x)})
        if dom_bad:
            find("RDF-23", "domain", "PARTIAL", dom_bad, n, dom_ex,
                 f"{c}: schema/PROV 기대 정의역({', '.join(rule['domain'])}) 밖 주어 — " + "; ".join(f"{a} {b}" for a, b in bad_types.most_common(3)),
                 "evidence/rdf_domain_range.csv")
        if rng_bad:
            find("RDF-24", "range", "PARTIAL", rng_bad, n, rng_ex, f"{c}: 기대 치역({', '.join(rule['range'])}) 밖 값", "evidence/rdf_domain_range.csv")
        if kog_issue:
            find("RDF-25", "ontology", "FAIL", n, n, (None, p, None), f"{c}: {kog_issue.strip()}", "evidence/rdf_domain_range.csv")
    write_csv(EVID / "rdf_domain_range.csv", drows, list(drows[0].keys()))
    no_rule = [r["predicate"] for r in drows if r["rule_source"] == "규칙 없음"]
    dom_total = sum(r["outside_expected_domain"] for r in drows)
    dom_prov = sum(r["outside_expected_domain"] for r in drows if r["predicate"].startswith("prov:"))
    dom_schema = sum(r["outside_expected_domain"] for r in drows if r["predicate"].startswith("schema:"))
    dom_other = dom_total - dom_prov - dom_schema
    # (가) W3C 형식 의미론: PROV-O는 prov:Entity와 prov:Activity를 서로소로 선언한다. RDFS 함의로 얻은 두 집합이 겹치면 실제 모순이다.
    sub_p = defaultdict(set)
    for s_, o_ in g.pidx.get(RDFS + "subPropertyOf", ()):
        sub_p[o_[1]].add(s_)

    def with_sub(p_):
        seen, todo = set(), [p_]
        while todo:
            x_ = todo.pop()
            if x_ not in seen:
                seen.add(x_)
                todo += sub_p.get(x_, ())
        return seen
    sub_c = defaultdict(set)
    for s_, o_ in g.pidx.get(RDFS + "subClassOf", ()):
        sub_c[o_[1]].add(s_)
    ent_classes, todo = set(), [PROV + "Entity"]
    while todo:
        x_ = todo.pop()
        if x_ not in ent_classes:
            ent_classes.add(x_)
            todo += sub_c.get(x_, ())
    entity = {s_ for s_, ts in g.types.items() if ts & ent_classes}
    declared_entity = set(entity)
    for p_ in with_sub(PROV + "wasDerivedFrom") | with_sub(PROV + "hadPrimarySource"):
        for s_, o_ in g.pidx.get(p_, ()):
            entity.add(s_)
            if o_[0] == "I":
                entity.add(o_[1])
    activity = {s_ for s_, ts in g.types.items() if PROV + "Activity" in ts}
    for s_, o_ in g.pidx.get(PROV + "wasGeneratedBy", ()):
        entity.add(s_)
        activity.add(o_[1])
    for s_, o_ in g.pidx.get(PROV + "used", ()):
        activity.add(s_)
        entity.add(o_[1])
    clash = sorted(entity & activity)
    ck.add("RDF-23a", "W3C 형식 검사: RDFS 함의로 얻은 prov:Entity ∩ prov:Activity = ∅ (PROV-O 서로소)", "PASS" if not clash else "FAIL", len(entity) + len(activity),
           f"겹침 {len(clash)} · 함의된 Entity {len(entity):,}(유형 선언 {len(declared_entity):,} + 함의만 {len(entity - declared_entity):,}) · Activity {len(activity)}", "겹침 0",
           "evidence/rdf_domain_range.csv", "rdfs:domain·range는 제약이 아니라 함의다. 함의 결과가 서로소 선언과 부딪힐 때만 형식 오류다")
    ck.add("RDF-23b", "PROV 정의역 함의: 유형 선언 없이 prov:Entity로 함의되는 주어의 진술(기록)", "INFO", N,
           f"{dom_prov:,}트리플", "", "evidence/rdf_domain_range.csv",
           "장소·축제 노드의 prov:wasDerivedFrom. 형식상 유효하고 모순 없음(RDF-23a). 장소를 prov:Entity로 명시 선언할지는 결정 D-05에 따라 하지 않는다")
    ck.add("RDF-23", "schema.org 권고 정의역(domainIncludes) 안의 주어", "PARTIAL" if dom_schema or dom_other else "PASS", N,
           f"권고 정의역 밖 {dom_schema + dom_other}트리플 (schema {dom_schema} · 기타 {dom_other}) — 이전 집계 {dom_total:,} = PROV 함의 {dom_prov:,} + 이 값",
           0, evidence="evidence/rdf_domain_range.csv",
           note="schema.org domainIncludes는 권고이며 형식 제약이 아니다. 남은 것은 행사·코스 유형 5곳의 주소·좌표·전화(RDF-09와 같은 정책 결정). 규칙 없는 술어: " + ", ".join(no_rule))
    ck.add("RDF-24", "어휘표 기대 치역 안의 값", "PARTIAL" if any(r["outside_expected_range"] for r in drows) else "PASS", N,
           sum(r["outside_expected_range"] for r in drows), 0, "evidence/rdf_domain_range.csv")
    ck.add("RDF-25", "kogdt 용어의 Object/Datatype·SKOS·자료형 규칙", "PASS" if not any(r["kogdt_rule_issue"] for r in drows) else "FAIL",
           sum(1 for r in drows if r["rule_source"] == "신규정의(kogdt)"),
           "; ".join(f"{r['predicate']}: {r['kogdt_rule_issue']}" for r in drows if r["kogdt_rule_issue"]) or 0)
    # SHACL: 저장소 형상 파일(data/rdf/shapes/gdt_shapes.ttl)로 이 스크립트가 직접 pyshacl을 돌린다(생성기·저장소 검증 스크립트를 부르지 않음).
    shapes_file = ROOT / "data/rdf/shapes/gdt_shapes.ttl"
    try:
        import pyshacl
        import rdflib
        if not shapes_file.exists():
            raise FileNotFoundError("형상 파일 없음")
        dg = rdflib.Graph().parse(TTL, format="turtle")
        sg = rdflib.Graph().parse(shapes_file, format="turtle")
        conforms, rep, _ = pyshacl.validate(dg, shacl_graph=sg, inference="none", advanced=True, allow_warnings=True)
        SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")
        res = list(rep.subjects(rdflib.RDF.type, SH.ValidationResult))
        n_warn = sum(1 for r in res if rep.value(r, SH.resultSeverity) == SH.Warning)
        n_viol = len(res) - n_warn
        wmsg = Counter(str(rep.value(r, SH.resultMessage)) for r in res if rep.value(r, SH.resultSeverity) == SH.Warning)
        srows = [{"severity": "Warning" if rep.value(r, SH.resultSeverity) == SH.Warning else "Violation", "focus_node": str(rep.value(r, SH.focusNode)).replace(BASE, ""),
                  "path": str(rep.value(r, SH.resultPath) or ""), "value": str(rep.value(r, SH.value) or ""), "message": str(rep.value(r, SH.resultMessage) or "")} for r in res]
        write_csv(EVID / "shacl_results.csv", srows, ["severity", "focus_node", "path", "value", "message"])
        n_shapes = len(set(sg.subjects(rdflib.RDF.type, SH.NodeShape)))
        ck.add("RDF-26", "SHACL 형상 검증(pyshacl, 추론 없음)", "PASS" if conforms and n_viol == 0 else "FAIL", f"형상 {n_shapes}개 · 트리플 {len(dg):,}",
               f"위반 {n_viol} · 경고 {n_warn}", "위반 0", "evidence/shacl_results.csv",
               "경고: " + ("; ".join(f"{k} {v}" for k, v in wmsg.items()) or "없음") + f" · pyshacl {pyshacl.__version__}")
    except Exception as e:  # 도구·형상이 없으면 성공으로 세지 않는다
        ck.add("RDF-26", "SHACL 형상 검증", "NOT_VERIFIED", "", f"{type(e).__name__}: {e}", note="pyshacl 또는 형상 파일이 없어 검증하지 못함")

    # ── 9. 확정되지 않은 값이 사실로 나오지 않나 ──
    same_as = len(g.pidx.get(OWL + "sameAs", []))
    dec = Counter(o[1].rsplit("/", 1)[1] for _, o in g.pidx.get(VOC + "identityDecision", []))
    rel_status = Counter(o[1].rsplit("/", 1)[1] for _, o in g.pidx.get(VOC + "relationStatus", []))
    ck.add("RDF-27", "owl:sameAs 없음", "PASS" if not same_as else "FAIL", N, same_as, 0)
    ck.add("RDF-28", "동일성 판정이 모두 UNDECIDED", "PASS" if set(dec) <= {"UNDECIDED"} else "FAIL", sum(dec.values()), dict(dec))
    ck.add("RDF-29", "공간 관계 상태가 모두 CANDIDATE", "PASS" if set(rel_status) <= {"CANDIDATE"} else "FAIL", sum(rel_status.values()), dict(rel_status))
    cond = Counter()
    for s, o in g.pidx.get(VOC + "conditionStatus", []):
        srcs = {iri_dataset(x) for x in g.iris(s, PROV + "wasDerivedFrom")}
        rs = g.iris(s, VOC + "reasonCode")
        cond[(",".join(sorted(srcs)), o[1].rsplit("/", 1)[1], rs[0].rsplit("/", 1)[1] if rs else "")] += 1
    met = {k: v for k, v in cond.items() if k[1] == "MET"}
    stats["condition_status_by_source_reason"] = {" | ".join(k): v for k, v in sorted(cond.items())}
    met_ok = all(k[2] in ("PET_EXPLICIT_ALLOWED",) for k in met)
    ck.add("RDF-30", "MET 판정은 명시적 원천 근거에서만", "PASS" if met_ok else "FAIL", sum(cond.values()),
           "; ".join(f"{a}/{c} {v}" for (a, b, c), v in met.items()) or "MET 0",
           note="무장애 텍스트(ACC_TEXT_PRESENT)·식품접객업 Y/N(PET_SOURCE_MEANING_UNVERIFIED)은 INDETERMINATE로 남아야 함")
    acc_text_met = sum(v for k, v in cond.items() if k[2] == "ACC_TEXT_PRESENT" and k[1] == "MET")
    ck.add("RDF-31", "무장애 원문 텍스트를 MET로 승격하지 않음", "PASS" if not acc_text_met else "FAIL", "", acc_text_met, 0)
    # 주차장의 장애인전용주차구역(원천 Y/N)과 반려동물 MET 판정의 파생 특징(어휘표 31번)은 무장애 상세가 아니다. 그 밖의 것이 있으면 위반.
    amen_acc = [s for s, o in g.pidx.get(SC + "amenityFeature", [])
                if not s.startswith(BASE + "place/parking/") and not (o[0] == "I" and o[1] == s + "/feature/pet-accompany")]
    ck.add("RDF-32", "무장애 상세를 schema:amenityFeature로 진술하지 않음(어휘표 이슈사항 행 22)", "PASS" if not amen_acc else "FAIL", "", len(amen_acc), 0)
    fs_addr = Counter(o[1] for s, o in g.pidx.get(SC + "address", []) if s.startswith(BASE + "place/foodservice/"))
    top = fs_addr.most_common(3)
    ck.add("RDF-33", "식품접객업 schema:address의 정밀도", "INFO", sum(fs_addr.values()),
           "; ".join(f"'{k}' {v}" for k, v in top), note="원천 LOCP_ADDR가 시군구까지뿐 — 값은 원천에 충실하나 상세 주소가 아님(어휘표 행 40 비고와 같음)")

    # ── 10. 표본(11-24) 경계 참조 ──
    sample = ROOT / "docs/data_design/GDT_매핑_JSON-LD_표본.jsonld"
    gs, _ = parse_graph(sample, "json-ld")
    s_subj = {str(s) for s in gs.subjects()}
    s_refs = {str(o) for _, p, o in gs if str(o).startswith(BASE) and str(p) != RDF_TYPE and hasattr(o, "n3") and not hasattr(o, "language")}
    boundary = sorted(r for r in s_refs if r not in s_subj)
    in_full = [r for r in boundary if g.is_subject(r)]
    ck.add("RDF-34", "11-24 표본의 경계 참조(표본 안에 정의 없음)를 전체 그래프에서 다시 확인", "INFO", len(boundary),
           f"전체 그래프에 있음 {len(in_full)} · 없음 {len(boundary) - len(in_full)}",
           note=f"표본 {len(gs)} 트리플은 다른 스냅숏. 전체 그래프에 없는 IRI는 IRI 형식이 바뀐 것일 수 있어 '결측'으로 단정하지 않음. 예: " +
                ", ".join(curie(x) for x in boundary if not g.is_subject(x))[:300])
    stats["sample_boundary"] = {"sample_triples": len(gs), "boundary_refs": len(boundary), "resolved_in_full": len(in_full),
                                "unresolved_examples": [curie(x) for x in boundary if not g.is_subject(x)][:20]}

    write_csv(EVID / "rdf_integrity_findings.csv", findings, FIND_FIELDS)
    write_json(EVID / "rdf_stats.json", stats)
    ck.save({"stats_file": "evidence/rdf_stats.json"})


if __name__ == "__main__":
    main()
