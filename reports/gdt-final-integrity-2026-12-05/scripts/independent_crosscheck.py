"""검증기끼리 같은 오류를 공유하는지 보는 검사 3종.

1. 해석기 독립: rdflib을 쓰지 않는 직접 작성 Turtle 판독기로 gdt.ttl을 읽어 rdflib 해석 결과와 트리플 집합을 비교한다.
   기준 JSON-LD(entities.json)는 JSON으로만 읽어 주어 집합과 진술 수를 센다.
2. 결함 주입: 그래프 사본에 일부러 오류 10종을 넣고 전수 대조(full_population_check.py)가 각각을 잡는지 본다.
   한 종이라도 놓치면 FAIL이다(전수 대조가 그 종류의 오류를 볼 수 없다는 뜻).
3. 새 형상 음성 시험: 행사·여행코스 분리 형상이 일부러 틀린 작은 그래프를 위반으로 잡는지 본다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/independent_crosscheck.py [--skip-mutation]
출력: checks/independent_crosscheck.json · evidence/mutation_tests.csv
종료 코드: FAIL이 있으면 1.

이 검사가 보지 못하는 것: 입력 파일(정제본·계약) 자체가 틀린 경우. 생성기와 전수 대조가 같은 입력을 읽기 때문이다.
그 구간은 원천 파일에서 바로 그래프로 가는 별도 대조(independent_audit/, reaudit의 원천 값 대조)가 맡는다.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
TTL = ROOT / "data/rdf/gdt.ttl"
JSONLD = ROOT / "data/entities.json"
B = "https://knowledgemap.kr/kogdt/"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
XSD = "http://www.w3.org/2001/XMLSchema#"
checks = []


def check(cid, title, ok, measured, expected="", status=None):
    st = status or ("PASS" if ok else "FAIL")
    checks.append({"id": cid, "title": title, "status": st, "measured": str(measured), "expected": str(expected)})
    print(f"  {st:5} [{cid}] {title} — {measured}" + (f" (기대 {expected})" if expected else ""))


# ───────────────────────── 1. 직접 작성 Turtle 판독기 ─────────────────────────
TOKEN = re.compile(r'"""(?:[^"\\]|\\.|"(?!""))*"""|"(?:[^"\\\n]|\\.)*"|<[^>\s]*>|[^\s"<]+')
ESC = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "b": "\b", "f": "\f", "'": "'"}


def unescape(body):
    return re.sub(r"\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|.)", lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] in "uU" and len(m.group(1)) > 1 else ESC[m.group(1)], body)


def read_turtle(text):
    """rdflib이 쓰는 형태의 Turtle(접두어 선언, 주어 묶음, ; , . 구분, 빈 노드 없음)만 읽는다. 다른 형태를 만나면 멈춘다."""
    prefixes, triples = {}, set()
    toks = TOKEN.findall(text)
    i, n = 0, len(toks)

    def iri(tok):
        if tok.startswith("<"):
            return tok[1:-1]
        if tok == "a":
            return RDF_TYPE
        pfx, _, local = tok.partition(":")
        if pfx not in prefixes:
            raise ValueError("알 수 없는 접두어: " + tok)
        return prefixes[pfx] + local

    while i < n:
        if toks[i] == "@prefix":
            prefixes[toks[i + 1][:-1]] = toks[i + 2][1:-1]
            if toks[i + 3] != ".":
                raise ValueError("접두어 선언 형식")
            i += 4
            continue
        subj = iri(toks[i])
        i += 1
        while True:  # 술어 묶음
            pred = iri(toks[i])
            i += 1
            while True:  # 목적어 묶음
                tok = toks[i]
                i += 1
                more = False
                if tok.startswith('"'):
                    long_ = tok.startswith('"""')
                    lex = unescape(tok[3:-3] if long_ else tok[1:-1])
                    dt = lang = None
                    if i < n and (toks[i].startswith("^^") or toks[i].startswith("@")):
                        suf = toks[i]
                        i += 1
                        if suf.endswith(","):
                            suf, more = suf[:-1], True
                        if suf.startswith("@"):
                            lang = suf[1:]
                        else:
                            rest = suf[2:]
                            if not rest:  # ^^ 뒤의 <IRI>가 다음 토큰
                                rest = toks[i]
                                i += 1
                            dt = iri(rest)
                    obj = ("L", lex, dt, lang)
                else:
                    if tok.endswith(",") and not tok.startswith("<"):
                        tok, more = tok[:-1], True
                    if tok in ("true", "false"):
                        obj = ("L", tok, XSD + "boolean", None)
                    elif re.fullmatch(r"[+-]?\d+", tok):
                        obj = ("L", tok, XSD + "integer", None)
                    elif re.fullmatch(r"[+-]?\d*\.\d+", tok):
                        obj = ("L", tok, XSD + "decimal", None)
                    elif re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)[eE][+-]?\d+", tok):
                        obj = ("L", tok, XSD + "double", None)
                    else:
                        obj = ("I", iri(tok))
                triples.add((subj, pred, obj))
                if not more and i < n and toks[i] == ",":
                    more = True
                    i += 1
                if not more:
                    break
            sep = toks[i]
            i += 1
            if sep == ".":
                break
            if sep != ";":
                raise ValueError(f"구분 기호가 아니다: {sep!r} (주어 {subj})")
        continue
    return prefixes, triples


def v_parsers():
    print("1. 해석기 독립")
    import rdflib
    text = TTL.read_text(encoding="utf-8")
    t0 = time.time()
    _, mine = read_turtle(text)
    g = rdflib.Graph().parse(TTL, format="turtle")
    theirs = set()
    for s, p, o in g:
        if isinstance(o, rdflib.Literal):
            theirs.add((str(s), str(p), ("L", str(o), str(o.datatype) if o.datatype else None, o.language)))
        else:
            theirs.add((str(s), str(p), ("I", str(o))))
    only_mine, only_theirs = mine - theirs, theirs - mine
    check("X-PARSE-01", "직접 작성 판독기의 트리플 집합 = rdflib 해석 결과", not only_mine and not only_theirs,
          f"직접 {len(mine):,} · rdflib {len(theirs):,} · 직접에만 {len(only_mine)} · rdflib에만 {len(only_theirs)} · {round(time.time() - t0)}초", "차이 0")
    for t in list(only_mine)[:3] + list(only_theirs)[:3]:
        print("     ·", str(t)[:200])
    # JSON-LD: JSON으로만 읽는다(문맥 처리 없이 구조만). 주어 집합과 진술 수.
    doc = json.loads(JSONLD.read_text(encoding="utf-8"))
    ctx = doc["@context"]
    base = ctx["@base"]

    def expand(v):
        if re.match(r"^[a-z][a-z0-9+.-]*://", v):
            return v
        pfx, sep, local = v.partition(":")
        if sep and isinstance(ctx.get(pfx), str) and ctx[pfx].startswith("http"):
            return ctx[pfx] + local
        return urljoin(base, v)  # 상대 참조(예: /kogdt/place/…)는 RFC 3986대로 @base에 풀어 쓴다
    subjects, statements = set(), 0
    todo = list(doc["@graph"])
    while todo:
        node = todo.pop()
        keys = [k for k in node if k != "@id"]
        if "@id" in node and keys:
            subjects.add(expand(node["@id"]))
        for k in keys:
            vals = node[k] if isinstance(node[k], list) else [node[k]]
            statements += len(vals)
            for v in vals:
                if isinstance(v, dict) and "@id" in v and len(v) > 1:
                    todo.append(v)
    ttl_subjects = {s for s, _, _ in mine}
    check("X-PARSE-02", "JSON-LD의 주어 집합 = Turtle의 주어 집합(rdflib 없이)", subjects == ttl_subjects,
          f"JSON-LD {len(subjects):,} · Turtle {len(ttl_subjects):,} · 한쪽에만 {len(subjects ^ ttl_subjects)}", "차이 0")
    check("X-PARSE-03", "JSON-LD의 진술 수 = Turtle의 트리플 수(rdflib 없이)", statements == len(mine), f"JSON-LD {statements:,} · Turtle {len(mine):,}", "같음")
    return text


# ───────────────────────── 2. 결함 주입 ─────────────────────────
def block(text, subject):
    a = text.index(f"\n<{subject}> ")
    return a, text.index("\n\n", a + 1)


def in_block(text, subject, old, new):
    a, b = block(text, subject)
    seg = text[a:b]
    if seg.count(old) != 1:
        raise ValueError(f"결함 주입 대상이 정확히 한 번 있어야 한다: {old!r} ({seg.count(old)})")
    return text[:a] + seg.replace(old, new) + text[b:]


def first(text, pattern, repl):
    out, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise ValueError("결함 주입 대상을 찾지 못했다: " + pattern)
    return out


def v_mutation(text):
    print("2. 결함 주입 → 전수 대조가 잡는지")
    place, other = B + "place/tourapi/2786998", B + "place/tourapi/2788157"
    muts = [
        ("M01", "좌표 한 자리 변경", "값", lambda t: in_block(t, place, "schema:latitude 35.981309", "schema:latitude 35.981308")),
        ("M02", "장소 이름 한 글자 변경", "값", lambda t: in_block(t, place, 'schema:name "시간을 건너 군산에 빠지다"@ko', 'schema:name "시간을 건너 군산에 빠졌다"@ko')),
        ("M03", "원천 레코드 연결 삭제", "누락", lambda t: in_block(t, place, f"    kogdt:hasSourceRecord <{B}source/tourapi/2786998> ;\n", "")),
        ("M04", "확정 동일성(owl:sameAs) 추가", "근거 없는 사실", lambda t: t + f"\n<{place}> <http://www.w3.org/2002/07/owl#sameAs> <{other}> .\n"),
        ("M05", "장소 유형을 여행코스로 되돌림", "유형", lambda t: in_block(t, place, "        schema:Place ;", "        schema:TouristTrip ;")),
        ("M06", "축제 시작일 추가", "근거 없는 사실", lambda t: t + f'\n<{B}event/time_travel> schema:startDate "2026-10-09"^^xsd:date .\n'),
        ("M07", "조건 판정 상태를 MET로 변경", "값", lambda t: first(t, r"conditionStatus/NO_INFORMATION> ;", "conditionStatus/MET> ;")),
        ("M08", "우편번호 한 자리 변경", "값", lambda t: first(t, r'schema:postalCode "54021" \.', 'schema:postalCode "54022" .')),
        ("M09", "여행코스의 공간 참조를 다른 장소로 변경", "연결", lambda t: in_block(t, B + "trip/tourapi/2786998", f"dcterms:spatial <{place}>", f"dcterms:spatial <{other}>")),
        ("M10", "여행코스에 근거 없는 경유지 추가", "근거 없는 사실", lambda t: t + f"\n<{B}trip/tourapi/2786998> schema:itinerary <{other}> .\n"),
    ]
    rows, missed = [], []
    with tempfile.TemporaryDirectory() as td:
        for mid, title, kind, fn in muts:
            mutated = fn(text)
            if mutated == text:
                raise ValueError(mid + ": 사본이 바뀌지 않았다")
            path = Path(td) / f"{mid}.ttl"
            path.write_text(mutated, encoding="utf-8", newline="\n")
            p = subprocess.run([sys.executable, "-X", "utf8", str(OUT / "scripts/full_population_check.py"), "--ttl", str(path), "--tag", "mutation"],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            m = re.search(r"그래프에만 (\d+) · 기대에만 (\d+)", p.stdout)
            extra, lack = (int(m.group(1)), int(m.group(2))) if m else (None, None)
            caught = bool(m) and (extra + lack) > 0 and p.returncode == 1
            rows.append({"id": mid, "injected_fault": title, "fault_kind": kind, "graph_only": extra, "expected_only": lack, "exit_code": p.returncode, "caught": "Y" if caught else "N"})
            print(f"     {mid} {title}: 그래프에만 {extra} · 기대에만 {lack} → {'잡음' if caught else '놓침'}")
            if not caught:
                missed.append(mid)
    for f in list((OUT / "checks").glob("*_mutation.json")) + list((OUT / "evidence").glob("*_mutation.csv")):
        f.unlink()  # 결함을 넣은 사본의 결과 파일은 남기지 않는다(요약은 mutation_tests.csv)
    with open(OUT / "evidence/mutation_tests.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    check("X-MUT-01", "주입한 결함 10종을 전수 대조가 모두 잡음", not missed, f"{len(rows) - len(missed)}/{len(rows)}" + (f" · 놓침 {missed}" if missed else ""), "10/10")


# ───────────────────────── 3. 새 형상 음성 시험 ─────────────────────────
def v_shapes():
    print("3. 행사·여행코스 분리 형상의 음성 시험")
    import pyshacl
    import rdflib
    shapes = rdflib.Graph().parse(ROOT / "data/rdf/shapes/gdt_shapes.ttl", format="turtle")
    head = f"""@prefix schema: <https://schema.org/> . @prefix kogdt: <{B}def/> . @prefix prov: <http://www.w3.org/ns/prov#> .
@prefix dcterms: <http://purl.org/dc/terms/> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> . @prefix xsd: <{XSD}> .
<{B}source/tourapi/1> a kogdt:SourceRecord . <{B}source/tourapi/2> a kogdt:SourceRecord .
"""
    def place(i, types="kogdt:Place, schema:Place"):
        return f'<{B}place/tourapi/{i}> a {types} ; schema:name "장소{i}"@ko ; kogdt:hasSourceRecord <{B}source/tourapi/{i}> ; kogdt:anchorSourceRecord <{B}source/tourapi/{i}> .\n'
    ev = f'<{B}event/e> a schema:Event ; schema:name "행사"@ko ; prov:wasDerivedFrom <{B}source/tourapi/1> '
    tr = f'<{B}trip/tourapi/1> a schema:TouristTrip ; schema:name "코스"@ko ; prov:wasDerivedFrom <{B}source/tourapi/1> '
    cases = [
        ("정상(행사 → 같은 레코드의 장소)", place(1) + ev + f"; schema:location <{B}place/tourapi/1> .", True),
        ("정상(여행코스 → 같은 레코드의 장소)", place(1) + tr + f"; dcterms:spatial <{B}place/tourapi/1> .", True),
        ("행사에 위치가 없음", place(1) + ev + ".", False),
        ("행사 위치가 문자열", place(1) + ev + '; schema:location "은파호수공원" .', False),
        ("행사 위치가 다른 레코드의 장소", place(1) + place(2) + ev + f"; schema:location <{B}place/tourapi/2> .", False),
        ("행사에 시작일", place(1) + ev + f'; schema:location <{B}place/tourapi/1> ; schema:startDate "2026-10-09"^^xsd:date .', False),
        ("장소 노드에 행사 유형", place(1, "kogdt:Place, schema:Place, schema:Event") + ev + f"; schema:location <{B}place/tourapi/1> .", False),
        ("장소 노드에 여행코스 유형", place(1, "kogdt:Place, schema:TouristTrip"), False),
        ("여행코스에 경유지", place(1) + place(2) + tr + f"; dcterms:spatial <{B}place/tourapi/1> ; schema:itinerary <{B}place/tourapi/2> .", False),
        ("여행코스의 공간 참조가 다른 레코드의 장소", place(1) + place(2) + tr + f"; dcterms:spatial <{B}place/tourapi/2> .", False),
        ("여행코스에 공간 참조가 없음", place(1) + tr + ".", False),
    ]
    # 작은 시험 그래프는 다른 형상(원천 레코드의 필수 속성 등)을 일부러 채우지 않는다. 분리 형상 3개가 낸 결과만 센다.
    SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")
    gsh = rdflib.Namespace(B + "shape/")
    mine = set()
    for name in ("FestivalEventShape", "TouristTripShape", "PlaceIsNotEventShape"):
        if (gsh[name], rdflib.RDF.type, SH.NodeShape) not in shapes:
            raise ValueError("형상이 없다: " + name)
        mine |= {gsh[name]} | set(shapes.objects(gsh[name], SH.property))
    res, bad = [], []
    for title, body, want in cases:
        data = rdflib.Graph().parse(data=head + body, format="turtle")
        _, rep, _ = pyshacl.validate(data, shacl_graph=shapes, advanced=True, inference="none")
        viol = sum(1 for r in rep.subjects(rdflib.RDF.type, SH.ValidationResult) if rep.value(r, SH.sourceShape) in mine)
        conforms = viol == 0
        res.append(f"{title}: {'적합' if conforms else f'위반 {viol}'}")
        if conforms != want:
            bad.append(title)
    check("X-SHACL-01", "분리 형상 음성 시험(정상 2종만 적합, 틀린 9종은 위반)", not bad, " · ".join(res) + (f" · 기대와 다름 {bad}" if bad else ""), "정상 2 적합 · 9 위반")


def main():
    text = v_parsers()
    if "--skip-mutation" not in sys.argv:
        v_mutation(text)
    v_shapes()
    tot = Counter(c["status"] for c in checks)
    (OUT / "checks/independent_crosscheck.json").write_text(json.dumps({"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "totals": dict(tot), "checks": checks},
                                                                         ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("합계:", dict(tot))
    return 1 if tot.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
