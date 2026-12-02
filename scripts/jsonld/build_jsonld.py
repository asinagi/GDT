"""
scripts/jsonld/build_jsonld.py
-------------------------------
현행 CLI: mapping_graph.main()이 매핑어휘표 기반 RDF를 생성·검증한 뒤 JSON-LD/Turtle로 저장한다.
이 모듈의 build_nodes() 등은 기존 계약의 원천·조건·후보 구조를 재사용하는 입력 어댑터다.
아래 S3-B 설명과 legacy_main()은 이전 형식의 이력이며 현행 실행 경로가 아니다.

  data/jsonld/jdt_context.jsonld   공통 @context 원본(손으로 관리한다. 이 스크립트는 읽고 대조만 한다)
  data/entities-draft.json          S3-A 표본 16곳(강의 실습 초안, 들여쓰기)
  data/entities.json                전체 6,481곳(노드 한 줄에 하나)
  data/jsonld/manifest.json         계약 버전, 입력·출력 해시, 건수, 명시·계산 가능·제외 범위

표현 범위(근거: docs/data_audit/s3b_jsonld_report_2026-11-04.md)
  - 명시 진술: 장소, 원천 레코드, 행정구역, 분류 개념, 관측이 있는 조건 판정 14,578건, 공간 관계 8,499건(후보 상태 그대로),
    동일성 후보 47건(미결정 그대로)
  - 계약 규칙으로 계산 가능(트리플 없음): 관측 없는 조건 판정 181,053건, 연결 근거·상태·근거 문구, 장소의 파생 열
  - 제외: 관측의 원천 필드·원문, 매칭 평가 이력, 후보의 구형 열, 감사·호환 표
설계 밖의 값(병합된 장소, ID 규칙 밖의 연결, 계약 규칙과 다른 기본 판정 등)이 나오면 만들지 않고 멈춘다.
같은 입력이면 같은 바이트를 만든다(실행 시각·입력 순서에 따라 달라지는 값 없음).

사용: py -I -X utf8 scripts/jsonld/build_jsonld.py
"""

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.jsonld import jdt_jsonld as J  # noqa: E402
from scripts.xml import jdt_xml as X  # noqa: E402

COMMAND = "py -I -X utf8 scripts/jsonld/build_jsonld.py"
ACTIVITY_ID = "_:spatial-nearby-parking"  # 근접 주차장 후보 계산(문서 안 빈 노드)
DECIMAL_RE = re.compile(r"-?[0-9]+(\.[0-9]+)?")
TYPE_ORDER = ["Place", "SourceRecord", "AdminArea", "Concept", "SpatialRelation", "Activity", "MatchCandidate"]
CLASS_TERMS = TYPE_ORDER + ["ConditionAssertion"]
LINK_TERMS = ["hasSourceRecord", "anchorSourceRecord", "category", "inAdminArea", "hasCondition", "wasDerivedFrom",
              "wasGeneratedBy", "relationSubject", "relationObject", "candidateLeft", "candidateRight"]

# 생성기가 쓰는 용어와 context에서 기대하는 해석. 어긋나면 만들지 않는다(검사 J02가 따로 다시 본다).
TERM_KINDS = {
    "identifier": "string", "name": "ko", "wasDerivedFrom": "iri-set", "wasGeneratedBy": "iri",
    "placeStatus": "string", "anchorSourceRecord": "iri", "hasSourceRecord": "iri-set", "category": "iri",
    "inAdminArea": "iri", "address": "ko", "latitude": "decimal", "longitude": "decimal", "crsStatus": "string",
    "routable": "boolean", "hasCondition": "iri-set", "sourceSystem": "string", "sourceId": "string",
    "sourceNaturalId": "string", "datasetId": "string", "cleanFile": "string", "cleanRowId": "string",
    "cleanRowSha1": "string", "lifecycle": "string", "adminLevel": "string", "prefLabel": "ko", "notation": "string",
    "conditionType": "string", "conditionStatus": "string", "reasonCode": "string", "qualifier": "string",
    "conflict": "string", "resolutionRule": "string", "observationCount": "integer", "observationId": "string-set",
    "candidateLeft": "iri", "candidateRight": "iri", "relationKind": "string", "matchBasis": "string",
    "confidenceGrade": "string", "ambiguous": "boolean", "identityDecision": "string", "decisionSource": "string",
    "reviewState": "string", "reviewer": "string", "reviewedAt": "string", "distanceM": "decimal",
    "nameSimilarity": "decimal", "addressSimilarity": "decimal", "relationSubject": "iri", "relationObject": "iri",
    "relationType": "string", "relationStatus": "string", "rank": "integer", "radiusM": "integer", "evidence": "ko",
    "distanceMethod": "ko", "producer": "string", "sourceFile": "string",
}
LINK_EVIDENCE = {"ANCHOR": "기준 원천 레코드", "SHARED_CONTENT_ID": "{anchor_source} contentid {anchor_id}와 같은 식별자"}


class DesignError(SystemExit):
    """계약 값이 이번 JSON-LD 표현 설계 밖이다(조용히 바꾸거나 빼지 않고 멈춘다)."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def contract_manifest_sha256() -> str:
    return sha256((ROOT / C.CONTRACT_MANIFEST).read_bytes())


# ───────────────────────── context 대조 ─────────────────────────
def context_kind(defn) -> str:
    if isinstance(defn, str):
        return "string"
    if defn.get("@type") == "@id":
        return "iri-set" if defn.get("@container") == "@set" else "iri"
    if defn.get("@language") == "ko":
        return "ko"
    kind = {"xsd:decimal": "decimal", "xsd:integer": "integer", "xsd:boolean": "boolean"}.get(defn.get("@type"))
    if kind:
        return kind
    return "string-set" if defn.get("@container") == "@set" else "string"


def context_problems(ctx: dict) -> list:
    terms = ctx["@context"]
    out = [f"용어 {t}: 기대 {k}, context {context_kind(terms[t]) if t in terms else '없음'}"
           for t, k in TERM_KINDS.items() if t not in terms or context_kind(terms[t]) != k]
    return out + [f"클래스 용어 없음: {t}" for t in CLASS_TERMS if t not in terms]


# ───────────────────────── 변환 전 확인 ─────────────────────────
def preflight(d: dict) -> tuple:
    """S3-A XML이 지금 계약 산출물에서 만들어졌고 값이 같은지 본다. (문제 목록, 표본 선정 목록)."""
    problems = []
    xm = json.loads(X.XML_MANIFEST.read_bytes().decode("utf-8"))
    if xm["contract_version"] != C.CONTRACT_VERSION or xm["input_sha256"] != contract_manifest_sha256():
        problems.append("XML 매니페스트의 계약 버전·입력 해시가 현재 계약 산출물과 다름")
    for o in xm["outputs"]:
        if sha256((ROOT / o["path"]).read_bytes()) != o["sha256"]:
            problems.append(f"XML 파일 해시가 XML 매니페스트와 다름: {o['path']}")
    full = X.read_tables(X.parse(X.FULL_XML))
    sample = X.read_tables(X.parse(X.SAMPLE_XML))
    problems += [f"전체 XML: {p}" for p in X.semantic_problems(full, d)]
    problems += [f"표본 XML: {p}" for p in X.semantic_problems(sample, d) + X.sample_closure_problems(sample, d)]
    return problems, sample["selection"]


# ───────────────────────── 조건 판정 나누기 ─────────────────────────
def split_assertions(d: dict, places: dict) -> tuple:
    """(관측이 있는 판정 = 명시 진술, 관측 없는 판정 수 = 계약 규칙으로 계산). 관측 없는 판정이 규칙과 다르면 멈춘다."""
    conditions = sorted(r["condition"] for r in d["condition_coverage"])
    want = {(pid, c) for pid, p in places.items() for c in conditions if C.is_applicable(c, p["anchor_source"])}
    got = {(a["place_id"], a["condition"]) for a in d["condition_assertions"]}
    if want != got:
        raise DesignError(f"[중단] 조건 판정이 적용 대상과 다름: 빠짐 {len(want - got)}, 남음 {len(got - want)}")
    explicit, computable = [], 0
    for a in d["condition_assertions"]:
        if int(a["observation_count"]) > 0:
            explicit.append(a)
            continue
        reason = C.NO_OBSERVATION_REASON.get((C.condition_group(a["condition"]), places[a["place_id"]]["anchor_source"]))
        rule = {k: str(v) for k, v in C.resolve_condition([], reason).items()} if reason else None
        if rule is None or any(a[k] != v for k, v in rule.items()):
            raise DesignError(f"[중단] 관측 없는 판정이 계약 규칙(NO_OBSERVATION_REASON)과 다름: {a['place_id']} {a['condition']}")
        computable += 1
    return explicit, computable


# ───────────────────────── 노드 ─────────────────────────
def nonempty(node: dict) -> dict:
    """빈 값(계약 표의 빈 문자열)은 진술하지 않는다. False·0은 값이므로 남긴다."""
    return {k: v for k, v in node.items() if not (v == "" or v is None or v == [])}


def decimal(value: str, what: str) -> str:
    if value and not DECIMAL_RE.fullmatch(value):
        raise DesignError(f"[중단] 십진수 형식 위반 {what}: {value!r}")
    return value


def integer(value: str, what: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        raise DesignError(f"[중단] 정수 형식 위반 {what}: {value!r}")
    return int(value)


def time_value(text: str):
    """검토 시각(계약 형식: 날짜, 분 단위 시각, 초 단위 시각)을 형식이 붙은 값으로. 분 단위는 :00을 붙인다(같은 시각)."""
    if not text:
        return ""
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return {"@value": text, "@type": "xsd:date"}
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", text):
        return {"@value": text + ":00", "@type": "xsd:dateTime"}
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", text):
        return {"@value": text, "@type": "xsd:dateTime"}
    raise DesignError(f"[중단] 검토 시각 형식 위반: {text!r}")


def assertion_node(src: str, sid: str, a: dict, observations: dict) -> dict:
    obs = [observations[i] for i in a["observation_ids"].split(";")]
    if len(obs) != int(a["observation_count"]) or any(
            (o["place_id"], o["condition"]) != (a["place_id"], a["condition"]) for o in obs):
        raise DesignError(f"[중단] 판정과 관측이 맞지 않음: {a['place_id']} {a['condition']}")
    return nonempty({
        "@id": J.rel_iri("condition", source=src, source_id=sid, condition=a["condition"]), "@type": "ConditionAssertion",
        "conditionType": a["condition"], "conditionStatus": a["status"], "reasonCode": a["reason"],
        "qualifier": a["qualifier"], "conflict": a["conflict"], "resolutionRule": a["resolution_rule"],
        "observationCount": len(obs), "observationId": sorted(o["observation_id"] for o in obs),
        "wasDerivedFrom": sorted({J.record_iri(o["source_record_key"]) for o in obs})})


def place_node(p: dict, links: list, assertions: list, observations: dict) -> dict:
    src, sid = p["anchor_source_record_key"].split(":", 1)
    iri = J.rel_iri("place", source=src, source_id=sid)
    if p["place_iri"] != f"{J.BASE_PLACEHOLDER}/{iri}" or p["anchor_source"] != src:
        raise DesignError(f"[중단] 장소 IRI·기준 원천이 계약 규칙과 다름: {p['place_id']}")
    if p["place_status"] != "ACTIVE":
        raise DesignError(f"[중단] ACTIVE가 아닌 장소(병합·분리·폐기) 표현은 설계 밖: {p['place_id']}")
    if p["routable"] not in ("Y", "N") or (p["routable"] == "Y") != bool(p["lat"] and p["lng"]) \
            or bool(p["area_code"]) != bool(p["k1_code_level"]) or p["source_record_count"] != str(len(links)):
        raise DesignError(f"[중단] 장소 열 사이 규칙 위반: {p['place_id']}")
    for l in links:
        basis = "ANCHOR" if l["source_record_key"] == p["anchor_source_record_key"] else "SHARED_CONTENT_ID"
        evidence = LINK_EVIDENCE[basis].format(anchor_source=src, anchor_id=sid)
        if (l["link_basis"], l["decision_source"], l["link_status"], l["evidence"]) != (basis, "ID_RULE", "ACTIVE", evidence):
            raise DesignError(f"[중단] ID 규칙·ACTIVE 밖의 연결은 설계 밖: {l['place_id']} {l['source_record_key']}")
    anchor = J.record_iri(p["anchor_source_record_key"])
    return nonempty({
        "@id": iri, "@type": "Place", "identifier": p["place_id"], "name": p["name"], "placeStatus": p["place_status"],
        "category": J.rel_iri("concept", concept_name=J.concept_name(p["k5_skos_concept_id"])),
        "inAdminArea": J.rel_iri("admin_area", code10=p["area_code"]) if p["area_code"] else "",
        "address": p["addr"], "latitude": decimal(p["lat"], "lat"), "longitude": decimal(p["lng"], "lng"),
        "crsStatus": p["k2_crs_status"], "routable": p["routable"] == "Y", "anchorSourceRecord": anchor,
        "hasSourceRecord": sorted(J.record_iri(l["source_record_key"]) for l in links), "wasDerivedFrom": [anchor],
        "hasCondition": [assertion_node(src, sid, a, observations) for a in sorted(assertions, key=lambda a: a["condition"])]})


def record_node(r: dict) -> dict:
    if r["source_record_key"] != C.source_record_key(r["source"], r["source_id"]):
        raise DesignError(f"[중단] 원천 레코드 키가 원천·ID와 다름: {r['source_record_key']}")
    return nonempty({
        "@id": J.record_iri(r["source_record_key"]), "@type": "SourceRecord", "identifier": r["source_record_key"],
        "name": r["name"], "sourceSystem": r["source"], "sourceId": r["source_id"],
        "sourceNaturalId": r["source_natural_id"], "datasetId": r["dataset_id"], "lifecycle": r["lifecycle"],
        "cleanFile": r["clean_file"], "cleanRowId": r["clean_row_id"], "cleanRowSha1": r["clean_row_sha1"]})


def relation_node(s: dict, places: dict) -> dict:
    ends = [places[s["subject_place_id"]], places[s["object_place_id"]]]
    return {
        "@id": J.rel_iri("spatial_relation", relation_id=s["relation_id"]), "@type": "SpatialRelation",
        "identifier": s["relation_id"], "relationKind": s["relation_kind"], "relationType": s["relation_type"],
        "relationStatus": s["relation_status"], "relationSubject": J.place_iri(s["subject_place_id"], places),
        "relationObject": J.place_iri(s["object_place_id"], places), "distanceM": decimal(s["distance_m"], "distance_m"),
        "rank": integer(s["rank"], "rank"), "radiusM": integer(s["radius_m"], "radius_m"), "crsStatus": s["crs_status"],
        "evidence": s["evidence"], "wasGeneratedBy": ACTIVITY_ID,
        "wasDerivedFrom": sorted({J.record_iri(p["anchor_source_record_key"]) for p in ends})}


def activity_node(relations: list) -> dict:
    keys = {(s["distance_method"], s["producer"], s["source_file"]) for s in relations}
    if len(keys) != 1:
        raise DesignError(f"[중단] 공간 관계의 계산 방법·생성기·원천 파일이 {len(keys)}가지(활동 노드 하나로 표현하는 설계 밖)")
    method, producer, source_file = keys.pop()
    return {"@id": ACTIVITY_ID, "@type": "Activity", "distanceMethod": method, "producer": producer,
            "sourceFile": source_file}


def candidate_node(c: dict) -> dict:
    if c["ambiguous"] not in ("Y", "N"):
        raise DesignError(f"[중단] ambiguous 값 위반: {c['candidate_id']}")
    left, right = J.record_iri(c["left_record"]), J.record_iri(c["right_record"])
    return nonempty({
        "@id": J.rel_iri("match_candidate", candidate_id=c["candidate_id"]), "@type": "MatchCandidate",
        "identifier": c["candidate_id"], "relationKind": c["relation_kind"], "candidateLeft": left,
        "candidateRight": right, "matchBasis": c["basis"], "confidenceGrade": c["confidence_grade"],
        "ambiguous": c["ambiguous"] == "Y", "identityDecision": c["identity_decision"],
        "decisionSource": c["decision_source"], "reviewState": c["review_state"], "reviewer": c["reviewer"],
        "reviewedAt": time_value(c["reviewed_at"]), "distanceM": decimal(c["distance_m"], "distance_m"),
        "nameSimilarity": decimal(c["name_similarity"], "name_similarity"),
        "addressSimilarity": decimal(c["address_similarity"], "address_similarity"),
        "wasDerivedFrom": sorted({left, right})})


def build_nodes(d: dict, place_ids=None) -> list:
    """장소(전체 또는 고른 장소)와 그 원천 레코드·행정구역·분류 개념, 양 끝이 안에 있는 공간 관계·동일성 후보."""
    places = {p["place_id"]: p for p in d["places"]}
    chosen = sorted(places) if place_ids is None else sorted(set(place_ids))
    links, asr = defaultdict(list), defaultdict(list)
    for l in d["place_source_links"]:
        links[l["place_id"]].append(l)
    explicit, _ = split_assertions(d, places)
    for a in explicit:
        asr[a["place_id"]].append(a)
    observations = {o["observation_id"]: o for o in d["condition_observations"]}
    nodes = [place_node(places[pid], links[pid], asr[pid], observations) for pid in chosen]
    keys = {l["source_record_key"] for pid in chosen for l in links[pid]}
    nodes += [record_node(r) for r in d["source_records"] if r["source_record_key"] in keys]
    areas, concepts = defaultdict(set), defaultdict(set)
    for pid in chosen:
        p = places[pid]
        if p["area_code"]:
            areas[p["area_code"]].add(p["k1_code_level"])
        concepts[p["k5_skos_concept_id"]].add(p["k5_skos_label_ko"])
    if any(len(v) != 1 for v in list(areas.values()) + list(concepts.values())):
        raise DesignError("[중단] 같은 행정구역 코드의 수준 또는 같은 분류 개념의 이름이 여러 가지")
    nodes += [{"@id": J.rel_iri("admin_area", code10=code), "@type": "AdminArea", "identifier": code,
               "adminLevel": min(level)} for code, level in areas.items()]
    nodes += [{"@id": J.rel_iri("concept", concept_name=J.concept_name(cid)), "@type": "Concept", "notation": cid,
               "prefLabel": min(label)} for cid, label in concepts.items()]
    inside = set(chosen)
    relations = [s for s in d["spatial_relations"] if s["subject_place_id"] in inside and s["object_place_id"] in inside]
    nodes += [relation_node(s, places) for s in relations]
    if relations:
        nodes.append(activity_node(relations))
    nodes += [candidate_node(c) for c in d["match_candidates"] if c["left_record"] in keys and c["right_record"] in keys]
    ids = [n["@id"] for n in nodes]
    if len(ids) != len(set(ids)):
        raise DesignError("[중단] 노드 @id 중복")
    return sorted(nodes, key=lambda n: (TYPE_ORDER.index(n["@type"]), n["@id"]))


# ───────────────────────── 직렬화 ─────────────────────────
def document_bytes(nodes: list, pretty: bool) -> bytes:
    if pretty:
        text = json.dumps({"@context": J.CONTEXT_REF, "@graph": nodes}, ensure_ascii=False, indent=2) + "\n"
    else:
        lines = [json.dumps(n, ensure_ascii=False, separators=(",", ":")) for n in nodes]
        text = '{"@context":' + json.dumps(J.CONTEXT_REF) + ',"@graph":[\n' + ",\n".join(lines) + "\n]}\n"
    return text.encode("utf-8")


def node_stats(nodes: list) -> dict:
    """노드 종류별 수, 연결 용어별 값 수, 조건 판정 상태별 수, 기대 트리플 수(rdf:type 포함)."""
    types, links, statuses = Counter(), Counter(), Counter()
    triples = 0

    def walk(n):
        nonlocal triples
        types[n["@type"]] += 1
        triples += 1
        if n["@type"] == "ConditionAssertion":
            statuses[n["conditionStatus"]] += 1
        for k, v in n.items():
            if k.startswith("@"):
                continue
            values = v if isinstance(v, list) else [v]
            triples += len(values)
            if k in LINK_TERMS:
                links[k] += len(values)
            for x in values:
                if isinstance(x, dict) and "@id" in x:
                    walk(x)

    for n in nodes:
        walk(n)
    links["sharedContentIdLinks"] = links["hasSourceRecord"] - links["anchorSourceRecord"]
    return {"nodes": {t: types[t] for t in CLASS_TERMS if types[t]}, "links": dict(sorted(links.items())),
            "condition_assertions_by_status": dict(sorted(statuses.items())), "triples_expected": triples}


def build_all(d: dict, selection: list) -> dict:
    """{경로: 바이트}. selection은 S3-A 표본 선정 목록 [(장소 ID, 이유), ...]."""
    full, draft = build_nodes(d), build_nodes(d, [pid for pid, _ in selection])
    return {J.DRAFT_PATH: document_bytes(draft, pretty=True), J.FULL_PATH: document_bytes(full, pretty=False)}


def representation(d: dict, explicit_count: int, computable: int) -> dict:
    """무엇을 RDF 진술로 넣었고, 무엇이 계약 규칙으로만 계산되며, 무엇을 뺐는지(건수 포함)."""
    obs = len(d["condition_observations"])
    defaults = [{"condition_group": g, "place_type": t, "status": "NOT_COLLECTED", "reason": r,
                 "resolution_rule": "NO_OBSERVATION"} for (g, t), r in sorted(C.NO_OBSERVATION_REASON.items())]
    return {
        "explicit": [
            {"table": "places", "rows": len(d["places"]), "as": "jdt:Place",
             "columns": "place_id→identifier, name→name, place_status→placeStatus, k5_skos_concept_id→category(IRI), "
                        "area_code→inAdminArea(IRI), addr→address, lat·lng→latitude·longitude(xsd:decimal), "
                        "k2_crs_status→crsStatus, routable→routable(xsd:boolean), anchor_source_record_key→"
                        "anchorSourceRecord·wasDerivedFrom(IRI)"},
            {"table": "place_source_links", "rows": len(d["place_source_links"]), "as": "jdt:hasSourceRecord(IRI)"},
            {"table": "source_records", "rows": len(d["source_records"]), "as": "jdt:SourceRecord", "columns": "전체 10열"},
            {"table": "places(area_code·k1_code_level)", "as": "jdt:AdminArea", "columns": "identifier, adminLevel"},
            {"table": "places(k5_skos_concept_id·k5_skos_label_ko)", "as": "skos:Concept", "columns": "notation, prefLabel"},
            {"table": "condition_assertions(관측 있음)", "rows": explicit_count, "as": "jdt:ConditionAssertion",
             "columns": "전체 9열(observation_ids→observationId), 근거 관측의 원천 레코드→wasDerivedFrom(IRI)"},
            {"table": "spatial_relations", "rows": len(d["spatial_relations"]), "as": "jdt:SpatialRelation",
             "columns": "전체 14열. distance_method·producer·source_file은 wasGeneratedBy가 가리키는 prov:Activity 하나에 둔다. "
                        "relation_status=CANDIDATE 그대로"},
            {"table": "match_candidates", "rows": len(d["match_candidates"]), "as": "jdt:MatchCandidate",
             "columns": "evaluation_id·legacy_* 6열을 뺀 15열. identity_decision=UNDECIDED 그대로, owl:sameAs 없음"},
        ],
        "computable_by_contract_rule": [
            {"what": "관측 없는 조건 판정", "rows": computable,
             "rule": "jdt_contract.CONDITION_APPLICABILITY의 적용 대상 장소·조건 중 관측이 없는 쌍 → "
                     "resolve_condition([], NO_OBSERVATION_REASON[(조건 종류, 장소 유형)])", "defaults": defaults,
             "rdf": "장소별 트리플이 없다. 진술이 없는 것을 NOT_COLLECTED 진술로 보지 않는다. 필요하면 규칙으로 만든다"},
            {"what": "장소–원천 연결의 근거·결정·상태·근거 문구", "rows": len(d["place_source_links"]),
             "columns": ["link_basis", "decision_source", "link_status", "evidence"],
             "rule": "anchorSourceRecord와 같으면 ANCHOR, 아니면 SHARED_CONTENT_ID. 결정 ID_RULE, 상태 ACTIVE(생성기가 확인). "
                     f"근거 문구 {LINK_EVIDENCE}"},
            {"what": "장소의 파생 열", "columns": ["anchor_source", "source_record_count", "k5_skos_label_ko",
                                              "k1_code_level", "place_iri"],
             "rule": "기준 레코드의 sourceSystem, hasSourceRecord 수, 개념의 prefLabel, 행정구역의 adminLevel, BASE + '/' + @id"},
            {"what": "판정의 근거 관측(관측 1건 판정)", "rows": obs,
             "columns": ["observation_id", "place_id", "condition", "source_record_key", "status", "reason", "qualifier"],
             "rule": "observationId, 판정을 가진 장소, conditionType, wasDerivedFrom, 판정의 상태·사유·한정어(관측 1건이면 같다)"},
        ],
        "excluded": [
            {"table": "condition_observations", "columns": ["source_field", "raw_value"], "rows": obs,
             "reason": "관측 원문은 해석하지 않은 값이다. 판정에는 observationId를 두어 계약 표에서 찾게 한다"},
            {"table": "match_candidates", "columns": ["evaluation_id", "legacy_score", "legacy_mapping_status",
                                                      "legacy_candidate_status", "legacy_method", "legacy_status_note",
                                                      "legacy_canonical_place_id"],
             "reason": "평가 이력·구형 매칭 열(S2-B2에서 감사용으로 격리)"},
            {"table": "match_evaluations", "rows": len(d["match_evaluations"]), "reason": "평가 이력(이번 단계 클래스 밖)"},
            {"table": "match_reviews", "rows": len(d["match_reviews"]), "reason": "검토 0건. 후보의 reviewState로 대신한다"},
            {"table": "condition_coverage", "rows": len(d["condition_coverage"]), "reason": "판정에서 계산되는 집계"},
            {"table": "parking_id_registry", "rows": len(d["parking_id_registry"]),
             "reason": "주차장 ID 고정용 등록부. 원천 ID 대응은 SourceRecord의 sourceNaturalId에 있다"},
            {"table": "source_records_out_of_scope", "rows": len(d["source_records_out_of_scope"]),
             "reason": "활성 장소에 연결하지 않는 범위 밖 레코드(감사용)"},
            {"table": "id_repair_log", "rows": len(d["id_repair_log"]), "reason": "식별자 복구 감사 기록"},
            {"table": "legacy_canonical_place_id_map", "rows": len(d["legacy_canonical_place_id_map"]),
             "reason": "구형 canonical ID 대응(감사용)"},
            {"what": "분류 개념 체계(skos:broader·ConceptScheme), 행정구역 이름", "reason": "P8(S5-2)에서 만든다. 계약 표에 행정구역 이름이 없다"},
        ],
    }


def manifest_bytes(d: dict, outputs: dict, scopes: dict) -> bytes:
    explicit, computable = split_assertions(d, {p["place_id"]: p for p in d["places"]})
    ctx = J.CONTEXT_PATH.read_bytes()
    inputs = [(C.CONTRACT_MANIFEST, "공식 계약 산출물(값의 원천)"), ("data/xml/manifest.json", "변환 전 계약·XML 일치 확인"),
              ("data/xml/jdt_places_sample.xml", "초안 16곳 선정 목록(S3-A 표본과 같은 장소)")]
    m = {
        "contract_version": C.CONTRACT_VERSION,
        "generated_by": "scripts/jsonld/build_jsonld.py",
        "command": COMMAND,
        "inputs": [{"path": p, "sha256": sha256((ROOT / p).read_bytes()), "role": role} for p, role in inputs],
        "context": {"path": J.CONTEXT_PATH.relative_to(ROOT).as_posix(), "reference": J.CONTEXT_REF,
                    "sha256": sha256(ctx), "bytes": len(ctx)},
        "iri": {"contract_template": "jdt_contract.IRI_TEMPLATES ({BASE}/place/{source}/{source_id} 등)",
                "base": J.BASE_PLACEHOLDER, "base_status": "배포 도메인 미정. 문서·context에 BASE 값을 넣지 않는다",
                "document_form": "계약 IRI에서 '{BASE}/'를 뗀 상대 IRI 참조",
                "rdf_processing": "JSON-LD 처리 기준 IRI(base) = BASE + '/'. 기준 없이 읽으면 파일 위치가 기준이 되므로 금지",
                "concept_name": "k5_skos_concept_id에서 'JDT:'를 뗀 이름(JDT:food → concept/food)",
                "vocabulary": {"jdt": "urn:jdt:vocab#", "status": "임시 어휘 네임스페이스. P8에서 BASE와 함께 확정(context 한 곳만 바꾼다)"},
                "xml_namespace": "urn:jdt:place-data:1.0 (XML 요소 이름용. RDF IRI로 쓰지 않는다)"},
        "outputs": [{"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(data), "bytes": len(data),
                     **scopes[path]} for path, data in outputs.items()],
        "representation": representation(d, len(explicit), computable),
        "notes": ["실행 시각을 기록하지 않는다(같은 입력이면 같은 출력).",
                  "출력은 UTF-8(BOM 없음)·LF. .gitattributes에서 줄바꿈 변환을 끈다.",
                  "triples_expected는 생성기가 JSON 값 수로 센 기대값이다. 검사(check_jsonld.py)가 rdflib 해석 결과와 대조한다."],
    }
    return (json.dumps(m, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def scopes_for(d: dict, selection: list, outputs: dict) -> dict:
    out = {}
    for path, data in outputs.items():
        nodes = json.loads(data.decode("utf-8"))["@graph"]
        scope = {"scope": "sample" if path == J.DRAFT_PATH else "full"}
        if path == J.DRAFT_PATH:
            scope["selection"] = [{"place_id": pid, "reason": why} for pid, why in selection]
        out[path] = {**scope, **node_stats(nodes)}
    return out


def legacy_main():
    d = CD.load()
    problems = context_problems(J.load_context())
    if problems:
        print("[중단] context 원본이 생성기 기대와 다름:", problems[:5])
        return 1
    problems, selection = preflight(d)
    if problems:
        print("[중단] 계약과 S3-A XML이 일치하지 않음:", problems[:5])
        return 1
    outputs = build_all(d, selection)
    for path, data in outputs.items():
        path.write_bytes(data)
    J.MANIFEST_PATH.write_bytes(manifest_bytes(d, outputs, scopes_for(d, selection, outputs)))
    for path in [*outputs, J.MANIFEST_PATH]:
        print(f"  {path.relative_to(ROOT).as_posix():34s} {path.stat().st_size:>12,} 바이트")
    m = json.loads(J.MANIFEST_PATH.read_bytes().decode("utf-8"))
    for o in m["outputs"]:
        print(f"  {o['path']}: 노드 {o['nodes']}, 기대 트리플 {o['triples_expected']:,}")
    print(f"JSON-LD 생성 완료(계약 v{C.CONTRACT_VERSION}, 변환 전 계약·XML 일치 확인 통과)")
    return 0


def main(argv=None):
    from scripts.jsonld.mapping_graph import main as mapping_main
    return mapping_main(argv)


if __name__ == "__main__":
    sys.exit(main())
