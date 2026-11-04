"""
scripts/xml/build_xml.py
-------------------------
공식 데이터 계약(data/contract/, contract_data.load())을 XML로 직렬화한다(S3-A).

출력(data/xml/)
  jdt_places_sample.xml  표본: 학습·발표용으로 고른 장소와 그 연결·조건·관계(선정 이유 포함)
  jdt_places_full.xml    전체: 장소 6,481곳 전부
  manifest.json          입력(계약 매니페스트) 해시, 스키마·출력 해시, 건수

중복을 줄이는 규칙(되읽기 jdt_xml.read_tables가 정확히 되살린다)
  - 데이터셋 ID·정제 파일은 원천마다 하나라 <sources>에 한 번만 둔다
  - 관측이 없는 조건 판정(전부 NOT_COLLECTED)은 <conditionCatalog>의 기본 판정으로만 두고, 관측이 있는 판정만 장소 안에 쓴다
  - 모든 공간 관계가 같은 값(종류·상태·반경·거리 계산 방식·출처·생성기·근거 문장 틀)은 <spatialRelations>에 한 번만 둔다
  - naturalId·cleanRowId는 sourceId와 다를 때만 쓴다. 빈 선택 속성은 쓰지 않는다
  이 규칙에 맞지 않는 입력이 오면 정보를 버리지 않고 멈춘다.

메모리: 장소·레코드·관계를 하나씩 만들어 바로 쓰는 스트리밍 방식(lxml xmlfile)이라 전체 트리를 메모리에 올리지 않는다.
결정론: 실행 시각을 쓰지 않고, 입력 순서와 무관하게 식별자 순으로 정렬해 쓴다.

사용: py -I -X utf8 scripts/xml/build_xml.py
"""

import hashlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.xml import jdt_xml as X  # noqa: E402

INDENT = "  "
COMMAND = "py -I -X utf8 scripts/xml/build_xml.py"
EVIDENCE_RANK = "{rank}"


def contract_manifest_sha256(root: Path = ROOT) -> str:
    return hashlib.sha256((root / C.CONTRACT_MANIFEST).read_bytes()).hexdigest()


def el(tag, attrs=(), text=None):
    """네임스페이스 없이 만든 요소. 기본 네임스페이스를 선언한 루트 안에 쓰면 urn:jdt:place-data:1.0에 속한다."""
    e = etree.Element(tag)
    for k, v in attrs:
        if v != "":
            e.set(k, v)
    if text:
        e.text = text
    return e


# ───────────────────────── 계약 → 요소 ─────────────────────────
def condition_order(names) -> list:
    groups = list(C.CONDITION_APPLICABILITY)
    return sorted(names, key=lambda n: (groups.index(C.condition_group(n)), n))


def sources_el():
    e = el("sources")
    for code, s in C.SOURCES.items():
        e.append(el("source", [("code", code), ("dataset", s["dataset_id"]), ("cleanFile", f"data/clean/{s['clean']}"),
                               ("idPattern", s["id_pattern"]),
                               ("role", "ATTRIBUTE" if code in C.ATTRIBUTE_SOURCES else "ANCHOR"),
                               ("attachesTo", C.ATTRIBUTE_SOURCES.get(code, ""))]))
    return e


def catalog_el(names):
    e = el("conditionCatalog")
    for name in condition_order(names):
        group = C.condition_group(name)
        rule = C.CONDITION_APPLICABILITY[group]
        c = el("condition", [("name", name), ("group", group)])
        for ptype in rule["applies_to"]:
            reason = C.NO_OBSERVATION_REASON.get((group, ptype))  # 없으면 그 유형은 관측이 반드시 있다
            c.append(el("appliesTo", [("placeType", ptype), ("defaultStatus", "NOT_COLLECTED" if reason else ""),
                                      ("defaultReason", reason or ""), ("defaultRule", "NO_OBSERVATION" if reason else "")]))
        for ptype, why in rule["excluded"].items():
            c.append(el("excluded", [("placeType", ptype)], why))
        e.append(c)
    return e


def record_el(r, oos=None):
    sid = r["source_id"]
    s = C.SOURCES[r["source"]]
    if r["dataset_id"] != s["dataset_id"] or (oos is None and r["clean_file"] != f"data/clean/{s['clean']}"):
        raise SystemExit(f"원천 목록과 다른 데이터셋·정제 파일: {r['source_record_key']}")
    attrs = [("id", r["source_record_key"]), ("source", r["source"]), ("sourceId", sid)]
    if oos is None:
        attrs += [("naturalId", r["source_natural_id"] if r["source_natural_id"] != sid else ""),
                  ("cleanRowId", r["clean_row_id"] if r["clean_row_id"] != sid else "")]
    attrs += [("lifecycle", r["lifecycle"]), ("cleanRowSha1", "" if oos else r["clean_row_sha1"])]
    e = el("sourceRecord", attrs)
    e.append(el("name", text=r["name"]))
    if oos:
        e.append(el("exclusion", [("reason", oos["exclusion_reason"]), ("evidenceFile", oos["evidence_file"])],
                    oos["evidence_detail"]))
    return e


def place_el(p, links, assertions, observations):
    e = el("place", [("id", p["place_id"]), ("type", p["anchor_source"]), ("anchorRecord", p["anchor_source_record_key"]),
                     ("status", p["place_status"]), ("iri", p["place_iri"])])
    e.append(el("name", text=p["name"]))
    e.append(el("category", [("concept", p["k5_skos_concept_id"])], p["k5_skos_label_ko"]))
    if p["addr"]:
        e.append(el("address", text=p["addr"]))
    if p["area_code"]:
        e.append(el("region", [("code", p["area_code"]), ("level", p["k1_code_level"])]))
    if p["lat"] or p["lng"]:
        e.append(el("location", [("lat", p["lat"]), ("lng", p["lng"]), ("crs", p["k2_crs_status"])]))
    ls = el("sourceLinks")
    for l in sorted(links, key=lambda x: x["source_record_key"]):
        ls.append(el("sourceLink", [("record", l["source_record_key"]), ("basis", l["link_basis"]),
                                    ("decision", l["decision_source"]), ("status", l["link_status"]),
                                    ("evidence", l["evidence"])]))
    e.append(ls)
    if assertions:
        cs = el("conditions")
        for a in assertions:
            ae = el("assertion", [("condition", a["condition"]), ("status", a["status"]), ("reason", a["reason"]),
                                  ("qualifier", a["qualifier"]), ("conflict", a["conflict"]), ("rule", a["resolution_rule"])])
            for o in sorted(observations[(p["place_id"], a["condition"])], key=lambda x: x["observation_id"]):
                ae.append(el("observation", [("id", o["observation_id"]), ("record", o["source_record_key"]),
                                             ("field", o["source_field"]), ("status", o["status"]),
                                             ("reason", o["reason"]), ("qualifier", o["qualifier"])], o["raw_value"]))
            cs.append(ae)
        e.append(cs)
    return e


def spatial_common(rels):
    """모든 공간 관계가 같은 값. 하나라도 다르면 상위 요소로 묶지 않고 멈춘다."""
    if not rels:
        return {"kind": "SPATIAL_NEARBY", "type": "NEARBY_PARKING", "status": "CANDIDATE", "radiusM": "300",
                "distanceMethod": "-", "sourceFile": "-", "producer": "-", "evidenceTemplate": "-"}
    first = rels[0]
    template = first["evidence"].replace(f"{first['rank']}위", f"{EVIDENCE_RANK}위", 1)
    common = {"kind": first["relation_kind"], "type": first["relation_type"], "status": first["relation_status"],
              "radiusM": first["radius_m"], "distanceMethod": first["distance_method"],
              "sourceFile": first["source_file"], "producer": first["producer"], "evidenceTemplate": template}
    for r in rels:
        if (r["relation_kind"], r["relation_type"], r["relation_status"], r["radius_m"], r["distance_method"],
                r["source_file"], r["producer"], template.replace(EVIDENCE_RANK, r["rank"])) != \
                (common["kind"], common["type"], common["status"], common["radiusM"], common["distanceMethod"],
                 common["sourceFile"], common["producer"], r["evidence"]):
            raise SystemExit(f"공통 값과 다른 공간 관계: {r['relation_id']}")
    return common


def evaluation_el(e):
    x = el("matchEvaluation", [("id", e["evaluation_id"]), ("subject", e["subject_record"]), ("target", e["target_source"]),
                               ("state", e["evaluation_state"]), ("outcome", e["outcome"]),
                               ("candidateCount", e["candidate_count_recorded"]), ("method", e["method"]),
                               ("legacyMappingStatus", e["legacy_mapping_status"]),
                               ("legacyCandidateStatus", e["legacy_candidate_status"]),
                               ("legacySource", e["legacy_source"]), ("recordedOn", e["legacy_recorded_on"])])
    if e["note"]:
        x.append(el("note", text=e["note"]))
    return x


def candidate_el(c):
    x = el("matchCandidate", [("id", c["candidate_id"]), ("evaluation", c["evaluation_id"]), ("left", c["left_record"]),
                              ("right", c["right_record"]), ("kind", c["relation_kind"]), ("basis", c["basis"]),
                              ("confidence", c["confidence_grade"]), ("ambiguous", c["ambiguous"]),
                              ("identityDecision", c["identity_decision"]), ("decisionSource", c["decision_source"]),
                              ("reviewState", c["review_state"]), ("reviewer", c["reviewer"]),
                              ("reviewedAt", c["reviewed_at"])])
    x.append(el("scores", [("distanceM", c["distance_m"]), ("nameSimilarity", c["name_similarity"]),
                           ("addressSimilarity", c["address_similarity"]), ("legacyScore", c["legacy_score"])]))
    x.append(el("legacy", [("mappingStatus", c["legacy_mapping_status"]), ("candidateStatus", c["legacy_candidate_status"]),
                           ("method", c["legacy_method"]), ("canonicalPlaceId", c["legacy_canonical_place_id"])],
                c["legacy_status_note"]))
    return x


# ───────────────────────── 표본 선정 ─────────────────────────
def select_sample(d: dict) -> list:
    """학습·발표용 대표 장소. 기준마다 장소 ID 순으로 처음 만족하는 장소를 고른다(같은 입력이면 같은 선정)."""
    places = sorted(d["places"], key=lambda p: p["place_id"])
    asr = {(a["place_id"], a["condition"]): a for a in d["condition_assertions"]}
    rels = defaultdict(list)
    for s in d["spatial_relations"]:
        rels[s["subject_place_id"]].append(s)
    cands = sorted(d["match_candidates"], key=lambda c: c["candidate_id"])
    evaluated = {e["subject_record"]: e for e in d["match_evaluations"]}

    def pid_of(key):
        src, sid = key.split(":", 1)
        return C.place_id_for(src, sid)

    def first(pred):
        hits = [p["place_id"] for p in places if pred(p)]
        if not hits:
            raise SystemExit("표본 기준을 만족하는 장소가 없음")
        return next((h for h in hits if h not in chosen), hits[0])

    def first_candidate(pred):
        c = next(c for c in cands if pred(c))
        return pid_of(c["left_record"]), pid_of(c["right_record"])

    chosen = {}
    rules = [
        ("무장애·반려동물 원천이 같은 contentid로 함께 연결된 TourAPI 장소(원천 레코드 3개)",
         lambda p: p["anchor_source"] == "tourapi" and p["source_record_count"] == "3"),
        ("반려동물 동반 MET·일부 구역(PARTIAL_AREAS). 전 구역(ALL_AREAS) 요구를 만족하지 않는다",
         lambda p: asr.get((p["place_id"], "PET_ACCOMPANY"), {}).get("qualifier") == "PARTIAL_AREAS"),
        ("반려동물 동반 MET·전 구역(ALL_AREAS)",
         lambda p: asr.get((p["place_id"], "PET_ACCOMPANY"), {}).get("qualifier") == "ALL_AREAS"),
        ("반려동물 조회 결과 정보 없음(PET_NO_DATA). 동반 불가가 아니라 NO_INFORMATION",
         lambda p: asr.get((p["place_id"], "PET_ACCOMPANY"), {}).get("reason") == "PET_NO_DATA"),
        ("범위 복구로 추가돼 매칭을 평가하지 않은(NOT_EVALUATED) TourAPI 음식점",
         lambda p: evaluated.get(p["anchor_source_record_key"], {}).get("evaluation_state") == "NOT_EVALUATED"),
        ("Foodservice 반려동물 값(PET_OUTIN_YN)의 의미 미검증으로 INDETERMINATE인 업소",
         lambda p: asr.get((p["place_id"], "PET_ACCOMPANY"), {}).get("reason") == "PET_SOURCE_MEANING_UNVERIFIED"),
        ("좌표가 없어 근접 주차 판정이 NOT_COLLECTED(PARKING_NOT_ROUTABLE)인 장소",
         lambda p: asr.get((p["place_id"], "PUBLIC_PARKING_WITHIN_300M"), {}).get("reason") == "PARKING_NOT_ROUTABLE"),
        ("이름에 &와 괄호가 든 장소(XML·HTML 이스케이프 확인)",
         lambda p: "&" in p["name"] and "(" in p["name"]),
    ]
    for reason, pred in rules:
        chosen.setdefault(first(pred), reason)
    pairs = [("동일성 후보 EXACT_MATCH(이름 일치+거리 휴리스틱, UNDECIDED)", lambda c: c["legacy_mapping_status"] == "EXACT_MATCH"),
             ("복수 후보로 모호한 동일성 후보(AMBIGUOUS, UNDECIDED)", lambda c: c["ambiguous"] == "Y")]
    for reason, pred in pairs:
        left, right = first_candidate(pred)
        chosen.setdefault(left, f"{reason}의 TourAPI 음식점")
        chosen.setdefault(right, f"{reason}의 Foodservice 업소. 공식 마스터에서는 병합하지 않은 별도 장소")
    subject = first(lambda p: p["anchor_source"] == "tourapi" and len(rels[p["place_id"]]) == 3)
    chosen.setdefault(subject, "300m 안 공영주차장 후보 3곳(좌표계 미확인이라 INDETERMINATE)이 있는 TourAPI 장소")
    for s in sorted(rels[subject], key=lambda s: int(s["rank"])):
        chosen.setdefault(s["object_place_id"], f"근접 관계 {s['rank']}순위 대상 주차장(운영시간은 INDETERMINATE)")
    return sorted(chosen.items())


def subset(d: dict, place_ids: set) -> dict:
    """고른 장소와 그 연결·관측·판정, 양 끝이 표본 안에 있는 관계·후보만 남긴다. 범위 밖 레코드 예시는 모두 둔다."""
    links = [l for l in d["place_source_links"] if l["place_id"] in place_ids]
    recs = {l["source_record_key"] for l in links}
    cands = [c for c in d["match_candidates"] if c["left_record"] in recs and c["right_record"] in recs]
    evals = {c["evaluation_id"] for c in cands}
    out = dict(d)
    out.update({
        "places": [p for p in d["places"] if p["place_id"] in place_ids],
        "place_source_links": links,
        "source_records": [r for r in d["source_records"] if r["source_record_key"] in recs],
        "condition_observations": [o for o in d["condition_observations"] if o["place_id"] in place_ids],
        "condition_assertions": [a for a in d["condition_assertions"] if a["place_id"] in place_ids],
        "spatial_relations": [s for s in d["spatial_relations"]
                              if s["subject_place_id"] in place_ids and s["object_place_id"] in place_ids],
        "match_evaluations": [e for e in d["match_evaluations"]
                              if e["evaluation_id"] in evals or e["subject_record"] in recs],
        "match_candidates": cands,
    })
    return out


# ───────────────────────── 쓰기 ─────────────────────────
def write_document(out, d: dict, scope: str, manifest_sha: str, selection=()):
    """XML 문서를 out(경로 또는 파일 객체)에 쓴다."""
    names = [r["condition"] for r in d["condition_coverage"]]
    obs = defaultdict(list)
    for o in d["condition_observations"]:
        obs[(o["place_id"], o["condition"])].append(o)
    explicit = defaultdict(list)
    for a in d["condition_assertions"]:
        if a["observation_count"] != "0":
            explicit[a["place_id"]].append(a)
            continue
        group = C.condition_group(a["condition"])
        ptype = a["place_id"].split("-", 2)[1]
        reason = C.NO_OBSERVATION_REASON.get((group, ptype))
        if reason is None or (a["status"], a["reason"], a["qualifier"], a["conflict"], a["resolution_rule"],
                              a["observation_ids"]) != ("NOT_COLLECTED", reason, "", X.DEFAULT_CONFLICT, "NO_OBSERVATION", ""):
            raise SystemExit(f"관측이 없는데 기본 판정과 다른 판정: {a['place_id']} {a['condition']}")
    order = {n: i for i, n in enumerate(condition_order(names))}
    links = defaultdict(list)
    for l in d["place_source_links"]:
        links[l["place_id"]].append(l)
    oos = {r["source_record_key"]: r for r in d["source_records_out_of_scope"]}
    records = sorted(list(d["source_records"]) + [{**r, "source_natural_id": "", "clean_file": "", "clean_row_id": "",
                                                    "clean_row_sha1": ""} for r in oos.values()],
                     key=lambda r: r["source_record_key"])
    places = sorted(d["places"], key=lambda p: p["place_id"])
    rels = sorted(d["spatial_relations"], key=lambda s: (s["subject_place_id"], int(s["rank"]), s["object_place_id"]))
    evals = sorted(d["match_evaluations"], key=lambda e: e["subject_record"])
    cands = sorted(d["match_candidates"], key=lambda c: c["candidate_id"])
    common = spatial_common(rels)
    root_attrs = {f"{{{X.XSI}}}schemaLocation": X.XSD_LOCATION, "contractVersion": C.CONTRACT_VERSION,
                  "scope": scope, "contractManifestSha256": manifest_sha}
    comment = (f" JDT 군산 장소 데이터({'표본' if scope == 'sample' else '전체'}). 공식 입력 data/contract/(계약 v{C.CONTRACT_VERSION}, "
               f"매니페스트 SHA-256 {manifest_sha[:12]}…). 생성 {COMMAND}. 손으로 고치지 않는다. ")

    with etree.xmlfile(out, encoding="UTF-8") as xf:
        xf.write_declaration()
        xf.write_doctype(f'<!DOCTYPE jdtData SYSTEM "{X.DTD_SYSTEM_ID}">')

        def child(e, level):
            etree.indent(e, space=INDENT, level=level)
            xf.write("\n" + INDENT * level)
            xf.write(e)

        with xf.element(X.q("jdtData"), root_attrs, nsmap={None: X.NS, "xsi": X.XSI}):
            xf.write("\n" + INDENT)
            xf.write(etree.Comment(comment))
            child(sources_el(), 1)
            if selection:
                sel = el("sampleSelection")
                for pid, reason in selection:
                    sel.append(el("selected", [("place", pid)], reason))
                child(sel, 1)
            child(catalog_el(names), 1)
            xf.write("\n" + INDENT)
            with xf.element("sourceRecords", {"count": str(len(records))}):
                for r in records:
                    child(record_el(r, oos.get(r["source_record_key"])), 2)
                xf.write("\n" + INDENT)
            xf.write("\n" + INDENT)
            with xf.element("places", {"count": str(len(places))}):
                for p in places:
                    pa = sorted(explicit[p["place_id"]], key=lambda a: order[a["condition"]])
                    child(place_el(p, links[p["place_id"]], pa, obs), 2)
                xf.write("\n" + INDENT)
            xf.write("\n" + INDENT)
            with xf.element("spatialRelations", {"count": str(len(rels)), **common}):
                for s in rels:
                    child(el("spatialRelation", [("id", s["relation_id"]), ("subject", s["subject_place_id"]),
                                                 ("object", s["object_place_id"]), ("distanceM", s["distance_m"]),
                                                 ("rank", s["rank"]), ("crs", s["crs_status"])]), 2)
                xf.write("\n" + INDENT)
            xf.write("\n" + INDENT)
            with xf.element("matchEvaluations", {"count": str(len(evals))}):
                for e in evals:
                    child(evaluation_el(e), 2)
                xf.write("\n" + INDENT)
            xf.write("\n" + INDENT)
            with xf.element("matchCandidates", {"count": str(len(cands))}):
                for c in cands:
                    child(candidate_el(c), 2)
                xf.write("\n" + INDENT)
            xf.write("\n")


def document_bytes(d: dict, scope: str, manifest_sha: str, selection=()) -> bytes:
    buf = io.BytesIO()
    write_document(buf, d, scope, manifest_sha, selection)
    return buf.getvalue() + b"\n"


def build_all(d: dict, manifest_sha: str) -> dict:
    """{경로: 바이트}. 표본과 전체."""
    selection = select_sample(d)
    sample = subset(d, {pid for pid, _ in selection})
    return {X.SAMPLE_XML: document_bytes(sample, "sample", manifest_sha, selection),
            X.FULL_XML: document_bytes(d, "full", manifest_sha)}


def manifest(outputs: dict, manifest_sha: str) -> str:
    def entry(path, data):
        return {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}

    m = {"contract_version": C.CONTRACT_VERSION, "input": C.CONTRACT_MANIFEST, "input_sha256": manifest_sha,
         "namespace": X.NS, "generated_by": "scripts/xml/build_xml.py", "command": COMMAND,
         "schemas": [entry(p, p.read_bytes()) for p in (X.DTD_PATH, X.XSD_PATH)],
         "outputs": [entry(p, data) for p, data in sorted(outputs.items())],
         "notes": ["실행 시각을 기록하지 않는다(같은 입력이면 같은 출력).",
                   "관측이 없는 조건 판정은 conditionCatalog의 기본 판정으로 표현한다. 되읽으면 계약의 판정과 같다."]}
    return json.dumps(m, ensure_ascii=False, indent=1) + "\n"


def main():
    d = CD.load()
    sha = contract_manifest_sha256()
    outputs = build_all(d, sha)
    for path, data in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(f"  {path.relative_to(ROOT).as_posix():36s} {len(data):>12,} bytes")
    X.XML_MANIFEST.write_bytes(manifest(outputs, sha).encode("utf-8"))
    print(f"XML {len(outputs)}개 + manifest.json → data/xml/ (계약 v{C.CONTRACT_VERSION})")


if __name__ == "__main__":
    main()
