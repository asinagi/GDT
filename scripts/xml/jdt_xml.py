"""
scripts/xml/jdt_xml.py
-----------------------
S3-A XML 공통 정의. 네임스페이스와 경로, 안전한 파서, DTD·XSD 검증, XML을 계약 표와 같은 행으로 되읽기,
DTD·XSD로 표현할 수 없는 의미 검사를 둔다. 직렬화는 build_xml.py, 변환은 transform_xml.py, 시험은 check_xml.py.

보안: 파서는 엔터티 치환·네트워크 접근·DTD 자동 로드를 끈다. 내부 DTD 선언, 엔터티 참조,
      우리 DTD가 아닌 외부 DTD 참조가 있는 문서는 읽지 않는다(UnsafeXmlError).
"""

import functools
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402

NS = "urn:jdt:place-data:1.0"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
XML_DIR = ROOT / "data" / "xml"
SCHEMA_DIR = XML_DIR / "schema"
DTD_PATH = SCHEMA_DIR / "jdt_places.dtd"
XSD_PATH = SCHEMA_DIR / "jdt_places.xsd"
DTD_SYSTEM_ID = "schema/jdt_places.dtd"
XSD_LOCATION = f"{NS} schema/jdt_places.xsd"
FULL_XML = XML_DIR / "jdt_places_full.xml"
SAMPLE_XML = XML_DIR / "jdt_places_sample.xml"
EXPORT_DIR = XML_DIR / "export"
XML_MANIFEST = XML_DIR / "manifest.json"
DEFAULT_CONFLICT = "NONE"
ROOT_START = re.compile(rb"<[A-Za-z_]")


class UnsafeXmlError(ValueError):
    """문서 정책(엔터티·외부 DTD 금지)을 어긴 XML."""

    def __init__(self, problems):
        super().__init__(f"안전하지 않은 XML: {problems}")
        self.problems = problems


def q(tag: str) -> str:
    return f"{{{NS}}}{tag}"


def safe_parser() -> etree.XMLParser:
    """외부 엔터티·네트워크·DTD 자동 로드를 막은 파서. DTD는 load_dtd()가 로컬 파일만 따로 읽는다."""
    return etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, dtd_validation=False,
                           huge_tree=False)


def has_internal_subset(data: bytes) -> bool:
    """루트 요소 앞 DOCTYPE에 내부 부분집합 [ ... ](엔터티·요소를 선언할 수 있는 곳)이 있는지."""
    m = ROOT_START.search(data)
    prolog = data[:m.start()] if m else data
    d = prolog.find(b"<!DOCTYPE")
    return d >= 0 and b"[" in prolog[d:]


def policy_problems(tree, data: bytes) -> list:
    info = tree.docinfo
    out = []
    if has_internal_subset(data):
        out.append("내부 DTD 부분집합(엔터티·요소를 선언할 수 있음)")
    if info.public_id:
        out.append(f"공개 식별자 DTD 참조: {info.public_id}")
    if info.system_url not in (None, DTD_SYSTEM_ID):
        out.append(f"허용하지 않은 외부 DTD 참조: {info.system_url}")
    if any(isinstance(n, etree._Entity) for n in tree.iter()):
        out.append("엔터티 참조")
    return out


def parse(source):
    """경로 또는 바이트를 안전한 파서로 읽고 문서 정책을 검사한다."""
    data = bytes(source) if isinstance(source, (bytes, bytearray)) else Path(source).read_bytes()
    tree = etree.fromstring(data, safe_parser()).getroottree()
    problems = policy_problems(tree, data)
    if problems:
        raise UnsafeXmlError(problems)
    return tree


@functools.lru_cache(maxsize=None)
def load_dtd():
    with open(DTD_PATH, "rb") as f:
        return etree.DTD(f)


@functools.lru_cache(maxsize=None)
def load_xsd():
    return etree.XMLSchema(etree.parse(str(XSD_PATH), safe_parser()))


def validate(tree, validator) -> list:
    """검증 오류 목록(빈 목록이면 통과)."""
    if validator.validate(tree):
        return []
    return [f"{e.line}: {e.message}" for e in validator.error_log]


# ───────────────────────── XML → 계약 표 형태 ─────────────────────────
def _a(el, name):
    v = el.get(name)
    return "" if v is None else v


def _text(el):
    return "" if el is None or el.text is None else el.text


def read_tables(tree) -> dict:
    """XML을 공식 계약 표와 같은 열·값(모두 문자열)의 행으로 되읽는다. 생략한 기본값과 공통 속성을 되살린다."""
    root = tree.getroot()
    sources = {s.get("code"): dict(s.attrib) for s in root.find(q("sources"))}
    catalog = []
    for c in root.find(q("conditionCatalog")):
        catalog.append({"name": c.get("name"), "group": c.get("group"),
                        "applies": {a.get("placeType"): dict(a.attrib) for a in c.findall(q("appliesTo"))},
                        "excluded": {e.get("placeType"): _text(e) for e in c.findall(q("excluded"))}})
    selection = [(s.get("place"), _text(s)) for s in root.iterfind(f"{q('sampleSelection')}/{q('selected')}")]
    records, out_of_scope = [], []
    rec_el = root.find(q("sourceRecords"))
    for r in rec_el:
        if not isinstance(r.tag, str):
            continue
        src, sid = r.get("source"), r.get("sourceId")
        base = {"source_record_key": r.get("id"), "source": src, "source_id": sid,
                "dataset_id": sources[src]["dataset"], "lifecycle": r.get("lifecycle"), "name": _text(r.find(q("name")))}
        if r.get("lifecycle") == "OUT_OF_SCOPE":
            ex = r.find(q("exclusion"))
            out_of_scope.append({**base, "exclusion_reason": _a(ex, "reason"), "evidence_file": _a(ex, "evidenceFile"),
                                 "evidence_detail": _text(ex)})
        else:
            records.append({"source_record_key": base["source_record_key"], "source": src, "source_id": sid,
                            "dataset_id": base["dataset_id"], "source_natural_id": r.get("naturalId", sid),
                            "clean_file": sources[src]["cleanFile"], "clean_row_id": r.get("cleanRowId", sid),
                            "lifecycle": base["lifecycle"], "name": base["name"], "clean_row_sha1": _a(r, "cleanRowSha1")})
    places, links, observations, explicit = [], [], [], []
    pl_el = root.find(q("places"))
    for p in pl_el:
        if not isinstance(p.tag, str):
            continue
        pid = p.get("id")
        cat, reg, loc = p.find(q("category")), p.find(q("region")), p.find(q("location"))
        plinks = p.findall(f"{q('sourceLinks')}/{q('sourceLink')}")
        places.append({"place_id": pid, "anchor_source_record_key": p.get("anchorRecord"), "anchor_source": p.get("type"),
                       "place_status": p.get("status"), "name": _text(p.find(q("name"))),
                       "k5_skos_concept_id": _a(cat, "concept"), "k5_skos_label_ko": _text(cat),
                       "area_code": "" if reg is None else reg.get("code"),
                       "k1_code_level": "" if reg is None else reg.get("level"),
                       "addr": _text(p.find(q("address"))),
                       "lat": "" if loc is None else loc.get("lat"), "lng": "" if loc is None else loc.get("lng"),
                       "routable": "N" if loc is None else "Y", "k2_crs_status": "" if loc is None else loc.get("crs"),
                       "place_iri": p.get("iri"), "source_record_count": str(len(plinks))})
        for l in plinks:
            links.append({"place_id": pid, "source_record_key": l.get("record"), "link_basis": l.get("basis"),
                          "decision_source": l.get("decision"), "link_status": l.get("status"),
                          "evidence": l.get("evidence")})
        for a in p.iterfind(f"{q('conditions')}/{q('assertion')}"):
            obs = a.findall(q("observation"))
            for o in obs:
                observations.append({"observation_id": o.get("id"), "place_id": pid, "condition": a.get("condition"),
                                     "source_record_key": o.get("record"), "source_field": o.get("field"),
                                     "raw_value": _text(o), "status": o.get("status"), "reason": o.get("reason"),
                                     "qualifier": _a(o, "qualifier")})
            explicit.append({"place_id": pid, "condition": a.get("condition"), "status": a.get("status"),
                             "reason": a.get("reason"), "qualifier": _a(a, "qualifier"), "conflict": a.get("conflict"),
                             "resolution_rule": a.get("rule"), "observation_count": str(len(obs)),
                             "observation_ids": ";".join(sorted(o.get("id") for o in obs))})
    sp_el = root.find(q("spatialRelations"))
    common = dict(sp_el.attrib)
    spatial = [{"relation_id": s.get("id"), "subject_place_id": s.get("subject"), "object_place_id": s.get("object"),
                "relation_kind": common["kind"], "relation_type": common["type"], "relation_status": common["status"],
                "distance_m": s.get("distanceM"), "distance_method": common["distanceMethod"],
                "radius_m": common["radiusM"], "rank": s.get("rank"), "crs_status": s.get("crs"),
                "source_file": common["sourceFile"], "producer": common["producer"],
                "evidence": common["evidenceTemplate"].replace("{rank}", s.get("rank"))}
               for s in sp_el if isinstance(s.tag, str)]
    ev_el = root.find(q("matchEvaluations"))
    evaluations = [{"evaluation_id": e.get("id"), "subject_record": e.get("subject"), "target_source": e.get("target"),
                    "evaluation_state": e.get("state"), "outcome": _a(e, "outcome"),
                    "candidate_count_recorded": _a(e, "candidateCount"), "method": _a(e, "method"),
                    "legacy_mapping_status": _a(e, "legacyMappingStatus"),
                    "legacy_candidate_status": _a(e, "legacyCandidateStatus"), "legacy_source": _a(e, "legacySource"),
                    "legacy_recorded_on": _a(e, "recordedOn"), "note": _text(e.find(q("note")))}
                   for e in ev_el if isinstance(e.tag, str)]
    ca_el = root.find(q("matchCandidates"))
    candidates = []
    for c in ca_el:
        if not isinstance(c.tag, str):
            continue
        s, lg = c.find(q("scores")), c.find(q("legacy"))
        candidates.append({"candidate_id": c.get("id"), "evaluation_id": c.get("evaluation"),
                           "left_record": c.get("left"), "right_record": c.get("right"), "relation_kind": c.get("kind"),
                           "basis": c.get("basis"), "confidence_grade": c.get("confidence"), "ambiguous": c.get("ambiguous"),
                           "identity_decision": c.get("identityDecision"), "decision_source": c.get("decisionSource"),
                           "review_state": c.get("reviewState"), "reviewer": _a(c, "reviewer"),
                           "reviewed_at": _a(c, "reviewedAt"), "distance_m": _a(s, "distanceM"),
                           "name_similarity": _a(s, "nameSimilarity"), "address_similarity": _a(s, "addressSimilarity"),
                           "legacy_score": _a(s, "legacyScore"), "legacy_mapping_status": _a(lg, "mappingStatus"),
                           "legacy_candidate_status": _a(lg, "candidateStatus"), "legacy_method": _a(lg, "method"),
                           "legacy_status_note": _text(lg), "legacy_canonical_place_id": _a(lg, "canonicalPlaceId")})
    counts = {"sourceRecords": (rec_el.get("count"), len(records) + len(out_of_scope)),
              "places": (pl_el.get("count"), len(places)), "spatialRelations": (sp_el.get("count"), len(spatial)),
              "matchEvaluations": (ev_el.get("count"), len(evaluations)),
              "matchCandidates": (ca_el.get("count"), len(candidates))}
    return {"meta": {"scope": root.get("scope"), "contract_version": root.get("contractVersion"),
                     "contract_manifest_sha256": root.get("contractManifestSha256"), "counts": counts},
            "sources": sources, "catalog": catalog, "selection": selection,
            "source_records": records, "source_records_out_of_scope": out_of_scope, "places": places,
            "place_source_links": links, "condition_observations": observations, "explicit_assertions": explicit,
            "spatial_relations": spatial, "match_evaluations": evaluations, "match_candidates": candidates}


def expand_assertions(x: dict) -> list:
    """조건 목록의 기본 판정과 명시 판정을 합쳐 계약의 condition_assertions와 같은 행을 만든다."""
    explicit = {(a["place_id"], a["condition"]): a for a in x["explicit_assertions"]}
    out = []
    for p in x["places"]:
        for c in x["catalog"]:
            rule = c["applies"].get(p["anchor_source"])
            key = (p["place_id"], c["name"])
            if rule is None or (key not in explicit and not rule.get("defaultStatus")):
                continue  # 적용 대상이 아니거나, 관측이 반드시 있어야 하는데 없는 경우(의미 검사가 잡는다)
            out.append(explicit.get(key) or {
                "place_id": p["place_id"], "condition": c["name"], "status": rule["defaultStatus"],
                "reason": rule["defaultReason"], "qualifier": "", "conflict": DEFAULT_CONFLICT,
                "resolution_rule": rule["defaultRule"], "observation_count": "0", "observation_ids": ""})
    return out


# ───────────────────────── 의미 검사 ─────────────────────────
KEYS = {
    "source_records": ("source_record_key",), "source_records_out_of_scope": ("source_record_key",),
    "places": ("place_id",), "place_source_links": ("place_id", "source_record_key"),
    "condition_observations": ("observation_id",), "condition_assertions": ("place_id", "condition"),
    "spatial_relations": ("relation_id",), "match_evaluations": ("evaluation_id",),
    "match_candidates": ("candidate_id",),
}


def _index(rows, key):
    return {tuple(r[k] for k in key): r for r in rows}


def compare_rows(name, xml_rows, contract_rows, subset: bool) -> list:
    """XML에서 되읽은 행과 계약 행을 기본키·전체 값으로 대조한다. subset이면 XML 쪽이 계약의 부분집합이면 된다."""
    key = KEYS[name]
    xi, ci = _index(xml_rows, key), _index(contract_rows, key)
    out = []
    if len(xi) != len(xml_rows):
        out.append(f"{name}: XML 안 기본키 중복 {len(xml_rows) - len(xi)}")
    missing = sorted(set(ci) - set(xi))
    extra = sorted(set(xi) - set(ci))
    if extra:
        out.append(f"{name}: 계약에 없는 행 {len(extra)} {extra[:3]}")
    if missing and not subset:
        out.append(f"{name}: XML에 빠진 행 {len(missing)} {missing[:3]}")
    diff = [k for k in xi if k in ci and xi[k] != ci[k]]
    if diff:
        k = diff[0]
        cols = [c for c in ci[k] if xi[k].get(c) != ci[k].get(c)]
        out.append(f"{name}: 값이 다른 행 {len(diff)} 예 {k} 열 {cols[:4]}")
    return out


def semantic_problems(x: dict, contract: dict) -> list:
    """DTD·XSD가 볼 수 없는 규칙. 공식 계약 산출물과 값이 같은지(전체는 집합까지, 표본은 부분집합과 닫힘)도 본다."""
    out = []
    full = x["meta"]["scope"] == "full"
    if x["meta"]["contract_version"] != C.CONTRACT_VERSION:
        out.append(f"계약 버전 {x['meta']['contract_version']} ≠ {C.CONTRACT_VERSION}")
    for name, (declared, actual) in x["meta"]["counts"].items():
        if declared != str(actual):
            out.append(f"{name} count 속성 {declared} ≠ 실제 {actual}")
    if (x["meta"]["scope"] == "sample") != bool(x["selection"]):
        out.append("표본 선정 목록은 표본 XML에만 있어야 함")

    # 원천 목록·조건 목록이 계약 정의와 같은지
    for code, s in C.SOURCES.items():
        got = x["sources"].get(code, {})
        role = "ATTRIBUTE" if code in C.ATTRIBUTE_SOURCES else "ANCHOR"
        if (got.get("dataset"), got.get("cleanFile"), got.get("idPattern"), got.get("role"), got.get("attachesTo")) != \
                (s["dataset_id"], f"data/clean/{s['clean']}", s["id_pattern"], role, C.ATTRIBUTE_SOURCES.get(code)):
            out.append(f"원천 목록 불일치 {code}")
    for c in x["catalog"]:
        rule = C.CONDITION_APPLICABILITY[C.condition_group(c["name"])]
        if c["group"] != C.condition_group(c["name"]) or set(c["applies"]) != set(rule["applies_to"]) \
                or c["excluded"] != rule["excluded"]:
            out.append(f"조건 적용 대상 불일치 {c['name']}")
        for ptype, a in c["applies"].items():
            reason = C.NO_OBSERVATION_REASON.get((C.condition_group(c["name"]), ptype))
            want = ("NOT_COLLECTED", reason, "NO_OBSERVATION") if reason else (None, None, None)
            if (a.get("defaultStatus"), a.get("defaultReason"), a.get("defaultRule")) != want:
                out.append(f"기본 판정 불일치 {c['name']}·{ptype}")

    # 장소와 원천 레코드
    records = {r["source_record_key"]: r for r in x["source_records"]}
    oos = {r["source_record_key"] for r in x["source_records_out_of_scope"]}
    places = {p["place_id"]: p for p in x["places"]}
    linked = Counter(l["source_record_key"] for l in x["place_source_links"])
    for p in x["places"]:
        rec = records.get(p["anchor_source_record_key"])
        if rec is None or rec["source"] != p["anchor_source"] or p["place_id"] != C.place_id_for(rec["source"], rec["source_id"]) \
                or p["place_iri"] != C.iri("place", source=rec["source"], source_id=rec["source_id"]):
            out.append(f"장소와 기준 레코드 불일치 {p['place_id']}")
    for l in x["place_source_links"]:
        src, sid = l["source_record_key"].split(":", 1)
        place = places.get(l["place_id"])
        if l["source_record_key"] in oos:
            out.append(f"범위 밖 레코드가 장소에 연결됨 {l['source_record_key']}")
        elif l["link_basis"] == "ANCHOR" and l["source_record_key"] != (place or {}).get("anchor_source_record_key"):
            out.append(f"기준 연결이 기준 레코드가 아님 {l['source_record_key']}")
        elif l["link_basis"] == "SHARED_CONTENT_ID" and (src not in C.ATTRIBUTE_SOURCES or place is None
                                                       or place["place_id"] != C.place_id_for(C.ATTRIBUTE_SOURCES[src], sid)):
            out.append(f"공유 contentid 규칙 위반 {l['source_record_key']}")
    if any(n != 1 for n in linked.values()) or (full and set(linked) != set(records)):
        out.append("원천 레코드마다 연결이 정확히 하나여야 함")

    # 조건: 적용 대상, 관측으로 다시 판정한 결과, 승격 금지
    obs_by = defaultdict(list)
    for o in x["condition_observations"]:
        obs_by[(o["place_id"], o["condition"])].append(o)
    have = {(a["place_id"], a["condition"]) for a in x["explicit_assertions"]}
    for p in x["places"]:
        for c in x["catalog"]:
            rule = c["applies"].get(p["anchor_source"])
            if rule is not None and not rule.get("defaultStatus") and (p["place_id"], c["name"]) not in have:
                out.append(f"관측이 반드시 있어야 하는 조건의 판정이 없음 {p['place_id']}·{c['name']}")
    for a in x["explicit_assertions"]:
        place = places.get(a["place_id"])
        if place is None or not C.is_applicable(a["condition"], place["anchor_source"]):
            out.append(f"적용 대상이 아닌 판정 {a['place_id']}·{a['condition']}")
            continue
        redo = C.resolve_condition(obs_by[(a["place_id"], a["condition"])], "")
        if (redo["status"], redo["reason"], redo["qualifier"], redo["conflict"], redo["resolution_rule"]) != \
                (a["status"], a["reason"], a["qualifier"], a["conflict"], a["resolution_rule"]):
            out.append(f"관측으로 다시 판정한 결과와 다름 {a['place_id']}·{a['condition']}")
    link_pairs = {(l["place_id"], l["source_record_key"]) for l in x["place_source_links"]}
    for o in x["condition_observations"]:
        if (o["place_id"], o["source_record_key"]) not in link_pairs:
            out.append(f"관측의 원천 레코드가 그 장소에 연결되지 않음 {o['observation_id']}")
    for a in expand_assertions(x):
        g = C.condition_group(a["condition"])
        if g == "ACCESSIBILITY" and a["status"] in ("MET", "NOT_MET"):
            out.append(f"무장애 원문을 충족·미충족으로 승격 {a['place_id']}·{a['condition']}")
        if a["status"] == "MET" and a["reason"] not in ("PET_EXPLICIT_ALLOWED", "PARKING_CANDIDATE_CRS_DECLARED"):
            out.append(f"명시 근거 없는 MET {a['place_id']}·{a['condition']}")
        if g == "PET_ACCOMPANY" and a["status"] == "MET" and a["qualifier"] not in ("ALL_AREAS", "PARTIAL_AREAS"):
            out.append(f"반려동물 MET에 범위 없음 {a['place_id']}")
        if a["reason"] == "PARKING_CANDIDATE_CRS_UNVERIFIED" and a["status"] == "MET":
            out.append(f"좌표계 미확인 근접 주차를 충족으로 승격 {a['place_id']}")

    # 공간 관계
    ranks = defaultdict(list)
    for s in x["spatial_relations"]:
        subj, obj = places.get(s["subject_place_id"]), places.get(s["object_place_id"])
        if subj is None or obj is None or obj["anchor_source"] != "parking" or subj["anchor_source"] == "parking":
            out.append(f"공간 관계의 기준·대상 장소 종류 {s['relation_id']}")
        if float(s["distance_m"]) > float(s["radius_m"]):
            out.append(f"반경 밖 근접 관계 {s['relation_id']}")
        ranks[s["subject_place_id"]].append(int(s["rank"]))
    if full and any(sorted(v) != list(range(1, len(v) + 1)) for v in ranks.values()):
        out.append("기준 장소별 순위가 1부터 이어지지 않음")

    # 매칭: 무단 확정·병합 금지
    place_of = {l["source_record_key"]: l["place_id"] for l in x["place_source_links"]}
    evaluations = {e["evaluation_id"]: e for e in x["match_evaluations"]}
    for c in x["match_candidates"]:
        if not C.identity_is_valid(c) or (c["identity_decision"] == "SAME" and c["decision_source"] != "HUMAN_REVIEW"):
            out.append(f"승인 근거 없는 동일성 결정 {c['candidate_id']}")
        if place_of.get(c["left_record"]) is not None and place_of.get(c["left_record"]) == place_of.get(c["right_record"]):
            out.append(f"후보 두 레코드가 한 장소에 병합됨 {c['candidate_id']}")
        if c["evaluation_id"] in evaluations and evaluations[c["evaluation_id"]]["outcome"] != "CANDIDATE_FOUND":
            out.append(f"후보가 있는데 평가 결과가 CANDIDATE_FOUND가 아님 {c['candidate_id']}")

    # 공식 계약 산출물과 값 대조
    if contract is not None:
        if full and set(places) != {p["place_id"] for p in contract["places"]}:
            out.append("장소 ID 집합이 공식 계약과 다름")
        tables = dict(x)
        tables["condition_assertions"] = expand_assertions(x)
        for name in KEYS:
            out += compare_rows(name, tables[name], contract[name], subset=not full)
        if not full:
            out += sample_closure_problems(x, contract)
    return out


def sample_closure_problems(x: dict, contract: dict) -> list:
    """표본은 고른 장소의 연결·관측·명시 판정을 빠짐없이 담고, 양 끝이 표본 안에 있는 관계만 담는다."""
    out = []
    pids = {p["place_id"] for p in x["places"]}
    recs = {r["source_record_key"] for r in x["source_records"]}
    want = {
        "place_source_links": {(l["place_id"], l["source_record_key"]) for l in contract["place_source_links"]
                               if l["place_id"] in pids},
        "condition_observations": {(o["observation_id"],) for o in contract["condition_observations"] if o["place_id"] in pids},
        "spatial_relations": {(s["relation_id"],) for s in contract["spatial_relations"]
                              if s["subject_place_id"] in pids and s["object_place_id"] in pids},
        "match_candidates": {(c["candidate_id"],) for c in contract["match_candidates"]
                             if c["left_record"] in recs and c["right_record"] in recs},
    }
    for name, keys in want.items():
        got = set(_index(x[name], KEYS[name]))
        if got != keys:
            out.append(f"표본 닫힘 위반 {name}: 빠짐 {len(keys - got)}, 남음 {len(got - keys)}")
    if {r["source_record_key"] for r in x["source_records_out_of_scope"]} != \
            {r["source_record_key"] for r in contract["source_records_out_of_scope"]}:
        out.append("표본에 범위 밖 레코드 예시가 빠짐")
    return out
