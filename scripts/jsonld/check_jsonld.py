"""
scripts/jsonld/check_jsonld.py
-------------------------------
현행 CLI는 validate_mapping.main()으로 위임한다: 원천 전수 대조·매핑·자료형·네임스페이스·해시 검사.
기존 J01~J23 검출기는 이전 urn:jdt 계약의 이력으로 보존한다. 현행 합격 판정에 재사용하지 않는다.
기대값은 생성기 코드가 아니라 공식 계약 표(contract_data.py), 계약 규칙(jdt_contract.py), S3-A XML 되읽기
(jdt_xml.read_tables), 이 파일에 따로 적은 어휘 대응표에서 만든다. RDF 해석은 rdflib가 한다. 생성기를 부르는 곳은
J10의 시각 형식 단위 시험, J17·J18 재생성, J23 비용 측정뿐이다.

  logs/s3b_jsonld/jsonld_check.csv     검사 J01~J23 결과
  logs/s3b_jsonld/negative_cases.csv   망가뜨린 문서·context마다 기대한 검출기가 막았는지
  logs/s3b_jsonld/key_triples.txt      핵심 트리플(표본 장소). 시험용 기준 IRI 자리에 {BASE}/를 적는다
시험용 처리 기준 IRI는 예약 도메인(.example, RFC 2606) 두 개다. BASE 값이 아니며 산출물에 쓰지 않는다.
종료코드: FAIL이 하나라도 있으면 1

사용: py -I -X utf8 scripts/jsonld/check_jsonld.py
"""

import copy
import csv
import gc
import hashlib
import io
import json
import logging
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import RDF, XSD

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.jsonld import jdt_jsonld as J  # noqa: E402
from scripts.xml import jdt_xml as X  # noqa: E402

logging.getLogger("rdflib").setLevel(logging.ERROR)  # 음성 시험의 잘못된 리터럴 경고는 검사 결과로 따로 남긴다

LOG = ROOT / "logs" / "s3b_jsonld"
BASE_A = "https://jdt-base-a.example/"  # 시험용 처리 기준 IRI(예약 도메인). BASE가 아니다
BASE_B = "https://jdt-base-b.example/nested/root/"
results, cases = [], []


def record(cid, item, ok, detail):
    results.append({"check_id": cid, "item": item, "result": "PASS" if ok else "FAIL", "detail": detail})


# ───────────────────────── 어휘 대응표(검사 쪽 기대값. context 원본과 따로 적어 서로 대조한다) ─────────────────────────
NS = {"jdt": "urn:jdt:vocab#", "schema": "https://schema.org/", "prov": "http://www.w3.org/ns/prov#",
      "skos": "http://www.w3.org/2004/02/skos/core#", "dcterms": "http://purl.org/dc/terms/",
      "xsd": "http://www.w3.org/2001/XMLSchema#"}
CLASSES = {"Place": "jdt:Place", "SourceRecord": "jdt:SourceRecord", "AdminArea": "jdt:AdminArea",
           "Concept": "skos:Concept", "ConditionAssertion": "jdt:ConditionAssertion",
           "MatchCandidate": "jdt:MatchCandidate", "SpatialRelation": "jdt:SpatialRelation", "Activity": "prov:Activity"}
_S, _K, _D, _I, _B, _R, _RS = "string", "ko", "decimal", "integer", "boolean", "iri", "iri-set"
TERMS = {
    "identifier": ("dcterms:identifier", _S), "name": ("schema:name", _K), "address": ("schema:address", _K),
    "latitude": ("schema:latitude", _D), "longitude": ("schema:longitude", _D), "prefLabel": ("skos:prefLabel", _K),
    "notation": ("skos:notation", _S), "wasDerivedFrom": ("prov:wasDerivedFrom", _RS),
    "wasGeneratedBy": ("prov:wasGeneratedBy", _R), "placeStatus": ("jdt:placeStatus", _S),
    "anchorSourceRecord": ("jdt:anchorSourceRecord", _R), "hasSourceRecord": ("jdt:hasSourceRecord", _RS),
    "category": ("jdt:category", _R), "inAdminArea": ("jdt:inAdminArea", _R), "crsStatus": ("jdt:crsStatus", _S),
    "routable": ("jdt:routable", _B), "hasCondition": ("jdt:hasCondition", _RS), "sourceSystem": ("jdt:sourceSystem", _S),
    "sourceId": ("jdt:sourceId", _S), "sourceNaturalId": ("jdt:sourceNaturalId", _S), "datasetId": ("jdt:datasetId", _S),
    "cleanFile": ("jdt:cleanFile", _S), "cleanRowId": ("jdt:cleanRowId", _S), "cleanRowSha1": ("jdt:cleanRowSha1", _S),
    "lifecycle": ("jdt:lifecycle", _S), "adminLevel": ("jdt:adminLevel", _S), "conditionType": ("jdt:conditionType", _S),
    "conditionStatus": ("jdt:conditionStatus", _S), "reasonCode": ("jdt:reasonCode", _S),
    "qualifier": ("jdt:qualifier", _S), "conflict": ("jdt:conflict", _S), "resolutionRule": ("jdt:resolutionRule", _S),
    "observationCount": ("jdt:observationCount", _I), "observationId": ("jdt:observationId", "string-set"),
    "candidateLeft": ("jdt:candidateLeft", _R), "candidateRight": ("jdt:candidateRight", _R),
    "relationKind": ("jdt:relationKind", _S), "matchBasis": ("jdt:matchBasis", _S),
    "confidenceGrade": ("jdt:confidenceGrade", _S), "ambiguous": ("jdt:ambiguous", _B),
    "identityDecision": ("jdt:identityDecision", _S), "decisionSource": ("jdt:decisionSource", _S),
    "reviewState": ("jdt:reviewState", _S), "reviewer": ("jdt:reviewer", _S), "reviewedAt": ("jdt:reviewedAt", _S),
    "distanceM": ("jdt:distanceM", _D), "nameSimilarity": ("jdt:nameSimilarity", _D),
    "addressSimilarity": ("jdt:addressSimilarity", _D), "relationSubject": ("jdt:relationSubject", _R),
    "relationObject": ("jdt:relationObject", _R), "relationType": ("jdt:relationType", _S),
    "relationStatus": ("jdt:relationStatus", _S), "rank": ("jdt:rank", _I), "radiusM": ("jdt:radiusM", _I),
    "evidence": ("jdt:evidence", _K), "distanceMethod": ("jdt:distanceMethod", _K), "producer": ("jdt:producer", _S),
    "sourceFile": ("jdt:sourceFile", _S),
}
TIME_TYPES = {"xsd:date", "xsd:dateTime"}  # reviewedAt은 값마다 형식을 붙인다(날짜·시각 둘 다 가능)


def curie(c: str) -> str:
    prefix, local = c.split(":", 1)
    return NS[prefix] + local


TU = {t: URIRef(curie(i)) for t, (i, _) in TERMS.items()}
TERM_OF = {u: t for t, u in TU.items()}
CU = {t: URIRef(curie(i)) for t, i in CLASSES.items()}
CLASS_OF = {u: t for t, u in CU.items()}
IDENTITY_PREDICATES = {URIRef("http://www.w3.org/2002/07/owl#sameAs"), URIRef(NS["skos"] + "exactMatch"),
                       URIRef(NS["skos"] + "closeMatch"), URIRef(NS["schema"] + "sameAs")}
MERGED_INTO = URIRef(NS["jdt"] + "mergedInto")
# 클래스마다 술어별 (최소, 최대) 값 수. 최대 None은 여러 값. 여기에 없는 술어는 허용하지 않는다(rdf:type 제외).
SHAPES = {
    "Place": {"identifier": (1, 1), "name": (1, 1), "placeStatus": (1, 1), "category": (1, 1), "inAdminArea": (0, 1),
              "address": (0, 1), "latitude": (0, 1), "longitude": (0, 1), "crsStatus": (0, 1), "routable": (1, 1),
              "anchorSourceRecord": (1, 1), "hasSourceRecord": (1, None), "wasDerivedFrom": (1, 1),
              "hasCondition": (0, None)},
    "SourceRecord": {t: (1, 1) for t in ("identifier", "name", "sourceSystem", "sourceId", "sourceNaturalId", "datasetId",
                                         "lifecycle", "cleanFile", "cleanRowId", "cleanRowSha1")},
    "AdminArea": {"identifier": (1, 1), "adminLevel": (1, 1)},
    "Concept": {"notation": (1, 1), "prefLabel": (1, 1)},
    "ConditionAssertion": {"conditionType": (1, 1), "conditionStatus": (1, 1), "reasonCode": (1, 1), "qualifier": (0, 1),
                           "conflict": (1, 1), "resolutionRule": (1, 1), "observationCount": (1, 1),
                           "observationId": (1, None), "wasDerivedFrom": (1, None)},
    "SpatialRelation": {**{t: (1, 1) for t in ("identifier", "relationKind", "relationType", "relationStatus",
                                               "relationSubject", "relationObject", "distanceM", "rank", "radiusM",
                                               "crsStatus", "evidence", "wasGeneratedBy")}, "wasDerivedFrom": (2, 2)},
    "Activity": {"distanceMethod": (1, 1), "producer": (1, 1), "sourceFile": (1, 1)},
    "MatchCandidate": {**{t: (1, 1) for t in ("identifier", "relationKind", "candidateLeft", "candidateRight", "matchBasis",
                                              "confidenceGrade", "ambiguous", "identityDecision", "decisionSource",
                                              "reviewState")},
                       **{t: (0, 1) for t in ("reviewer", "reviewedAt", "distanceM", "nameSimilarity", "addressSimilarity")},
                       "wasDerivedFrom": (2, 2)},
}
RANGES = {"anchorSourceRecord": "SourceRecord", "hasSourceRecord": "SourceRecord", "wasDerivedFrom": "SourceRecord",
          "category": "Concept", "inAdminArea": "AdminArea", "hasCondition": "ConditionAssertion",
          "relationSubject": "Place", "relationObject": "Place", "candidateLeft": "SourceRecord",
          "candidateRight": "SourceRecord", "wasGeneratedBy": "Activity"}
_PLACE_SRC = "|".join(C.ANCHOR_PRECEDENCE)
_REC_SRC = "|".join(C.SOURCES)
IRI_PATTERNS = {  # 계약 IRI 규칙에서 {BASE}/를 뗀 모양(경로 조각은 퍼센트 인코딩)
    "Place": rf"place/({_PLACE_SRC})/[^/?#]+", "SourceRecord": rf"source/({_REC_SRC})/[^/?#]+",
    "ConditionAssertion": rf"place/({_PLACE_SRC})/[^/?#]+/condition/[^/?#]+", "AdminArea": r"admin/[0-9]{10}",
    "Concept": r"concept/[A-Za-z0-9_\-]+", "SpatialRelation": r"relation/[0-9a-f]{16}",
    "MatchCandidate": r"candidate/[0-9a-f]{16}",
}
INSTANCE_LIKE = re.compile(r"(place|source|admin|concept|candidate|relation)/")
# JSON-LD에 넣은 동일성 후보 열(evaluation_id·legacy_* 6열 제외)과 판정에서 되살리는 근거 관측 열(source_field·raw_value 제외)
CANDIDATE_COLS = ["candidate_id", "left_record", "right_record", "relation_kind", "basis", "confidence_grade", "ambiguous",
                  "identity_decision", "decision_source", "review_state", "reviewer", "reviewed_at", "distance_m",
                  "name_similarity", "address_similarity"]
OBSERVATION_COLS = ["observation_id", "place_id", "condition", "source_record_key", "status", "reason", "qualifier"]
DECIMAL_RE = re.compile(r"-?[0-9]+(\.[0-9]+)?")
LINK_EVIDENCE = {"ANCHOR": "기준 원천 레코드", "SHARED_CONTENT_ID": "{src} contentid {sid}와 같은 식별자"}
KEYWORDS = {"@id", "@type", "@value", "@graph", "@context"}


class Problems:
    """검출기별 문제를 종류마다 건수와 첫 예시로 모은다(큰 문서에서 목록이 끝없이 길어지지 않게)."""

    def __init__(self):
        self.count, self.example = defaultdict(Counter), {}

    def add(self, key, kind, example=""):
        self.count[key][kind] += 1
        self.example.setdefault((key, kind), str(example)[:160])

    def keys(self):
        return {k for k, c in self.count.items() if c}

    def get(self, key):
        return [f"{kind} ×{n}" + (f" (예: {self.example[(key, kind)]})" if self.example[(key, kind)] else "")
                for kind, n in sorted(self.count[key].items())]

    def summary(self, keys=None):
        keys = sorted(self.keys() if keys is None else keys)
        return "; ".join(f"[{k}] " + " / ".join(self.get(k)[:3]) for k in keys if self.count[k]) or "문제 없음"


# ───────────────────────── JSON 단계 검출기 ─────────────────────────
def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"중복 키 {sorted(k for k, n in Counter(keys).items() if n > 1)[:3]}")
    return dict(pairs)


def _reject_constant(name):
    raise ValueError(f"JSON 밖 상수 {name}")


def syntax_problems(raw: bytes, pr: Problems, key="syntax"):
    """UTF-8(BOM 없음)·LF·끝 줄바꿈·JSON 문법(중복 키·NaN 없음). 읽은 dict 또는 None."""
    if raw.startswith(b"\xef\xbb\xbf"):
        pr.add(key, "UTF-8 BOM")
    if b"\r" in raw:
        pr.add(key, "CR 줄바꿈", raw.count(b"\r"))
    if not raw.endswith(b"\n"):
        pr.add(key, "끝 줄바꿈 없음")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
    except (UnicodeDecodeError, ValueError) as e:
        pr.add(key, "JSON 문법 오류", e)
        return None


def _expand(value, prefixes):
    if isinstance(value, str) and ":" in value and value.split(":", 1)[0] in prefixes:
        return prefixes[value.split(":", 1)[0]] + value.split(":", 1)[1]
    return value


def _kind(defn) -> str:
    if isinstance(defn, str):
        return _S
    t, lang, cont = defn.get("@type"), defn.get("@language"), defn.get("@container")
    if t == "@id":
        return _RS if cont == "@set" else _R
    if lang == "ko" and t is None:
        return _K
    return {"xsd:decimal": _D, "xsd:integer": _I, "xsd:boolean": _B}.get(t, "string-set" if cont == "@set" else _S)


def context_file_problems(ctx: dict, pr: Problems, key="context"):
    """context 원본: 접두어·용어 대응이 검사 쪽 대응표와 같고, BASE·기본 어휘·원격 가져오기가 없다."""
    if not isinstance(ctx, dict) or set(ctx) != {"@context"} or not isinstance(ctx["@context"], dict):
        pr.add(key, "context 파일 최상위는 @context 객체 하나여야 함")
        return
    c = ctx["@context"]
    for kw in ("@base", "@vocab", "@import", "@language", "@propagate", "@direction"):
        if kw in c:
            pr.add(key, f"context에 {kw} 금지(BASE·기본 어휘·원격 가져오기를 들이지 않는다)")
    if c.get("@version") != 1.1 or c.get("@protected") is not True:
        pr.add(key, "@version 1.1·@protected true가 아님")
    prefixes = {k: v for k, v in c.items() if k in NS}
    if prefixes != NS:
        pr.add(key, "접두어 대응이 대응표와 다름", {k: v for k, v in c.items() if k in NS and NS[k] != v} or "빠짐")
    if any(str(v).startswith(X.NS) for v in prefixes.values()):
        pr.add(key, "RDF 어휘에 XML 네임스페이스를 씀")
    expected = {**{t: (curie(i), _S) for t, i in CLASSES.items()}, **{t: (curie(i), k) for t, (i, k) in TERMS.items()}}
    actual = {k: v for k, v in c.items() if not k.startswith("@") and k not in NS}
    for t in sorted(set(actual) | set(expected)):
        if t not in actual:
            pr.add(key, "context에 없는 용어", t)
        elif t not in expected:
            pr.add(key, "대응표에 없는 용어", t)
        else:
            defn = actual[t]
            iri = _expand(defn if isinstance(defn, str) else defn.get("@id"), prefixes)
            extra = set(defn) - {"@id", "@type", "@language", "@container"} if isinstance(defn, dict) else set()
            if (iri, _kind(defn)) != expected[t] or extra:
                pr.add(key, "용어 해석이 대응표와 다름", f"{t}: {iri} {_kind(defn)} {sorted(extra)}")


def probe_problems(ctx: dict, pr: Problems, key="context"):
    """용어마다 표본 값을 rdflib로 해석해 술어 IRI와 값 종류(IRI·언어·형식)가 대응표와 같은지 본다."""
    sample = {_R: "probe/target", _RS: ["probe/target"], _K: "값", _D: "1.50", _I: 2, _B: True, _S: "값",
              "string-set": ["값"]}
    doc = {"@context": J.CONTEXT_REF, "@id": "probe/subject", "@type": sorted(CLASSES),
           **{t: sample[k] for t, (_, k) in TERMS.items()}}
    doc["wasGeneratedBy"] = "probe/target"
    try:
        g = J.to_graph(doc, BASE_A, context=ctx)
    except Exception as e:
        pr.add(key, "표본 문서 해석 실패", f"{type(e).__name__}: {e}")
        return
    s, target = URIRef(BASE_A + "probe/subject"), URIRef(BASE_A + "probe/target")
    want = {_R: (target,), _RS: (target,), _K: ("값", None, "ko"), _D: ("1.50", XSD.decimal, None),
            _I: ("2", XSD.integer, None), _B: ("true", XSD.boolean, None), _S: ("값", None, None),
            "string-set": ("값", None, None)}
    for t, (iri, k) in TERMS.items():
        objs = list(g.objects(s, URIRef(curie(iri))))
        got = [(o,) if isinstance(o, URIRef) else (str(o), o.datatype, o.language) for o in objs]
        if got != [want[k]]:
            pr.add(key, "용어 해석 결과가 대응표와 다름(rdflib)", f"{t}: {got}")
    if set(g.objects(s, RDF.type)) != set(CU.values()):
        pr.add(key, "클래스 용어 해석 결과가 대응표와 다름(rdflib)")
    if len(g) != len(TERMS) + len(CLASSES):
        pr.add(key, "표본 문서 트리플 수가 용어 수와 다름(버려진 용어)", len(g))


def _nodes(value):
    """문서 안 노드 객체(값 객체 제외)."""
    if isinstance(value, dict):
        if "@value" not in value:
            yield value
        for k, v in value.items():
            if k not in ("@context", "@value"):
                yield from _nodes(v)
    elif isinstance(value, list):
        for v in value:
            yield from _nodes(v)


def document_problems(doc, ctx: dict, pr: Problems):
    """문서 규칙: 공통 context 참조 하나, 문서 안 context 없음, 모든 키가 context 용어(버려지는 키 없음), 값의 JSON 형식."""
    if not isinstance(doc, dict) or set(doc) != {"@context", "@graph"} or not isinstance(doc.get("@graph"), list):
        pr.add("context", "문서 최상위는 @context·@graph 둘이어야 함", sorted(doc) if isinstance(doc, dict) else doc)
    try:
        J.inline_context(doc, ctx)
    except J.JsonLdPolicyError as e:
        pr.add("context", "context 참조 정책 위반", e)
    c = ctx.get("@context", {}) if isinstance(ctx, dict) else {}
    terms = {k for k in c if not k.startswith("@")}
    for n in _nodes(doc.get("@graph", []) if isinstance(doc, dict) else []):
        if not isinstance(n, dict):
            continue
        for k, v in n.items():
            if k.startswith("@"):
                if k not in KEYWORDS:
                    pr.add("context", "허용하지 않은 키워드", k)
                continue
            if k not in terms:
                pr.add("context", "context에 없는 키(RDF로 바뀌지 않고 버려진다)", k)
                continue
            kind = TERMS.get(k, (None, _S))[1]
            for x in v if isinstance(v, list) else [v]:
                if kind in (_R, _RS):
                    if k == "hasCondition" and isinstance(x, dict) and "@id" in x:
                        continue
                    if not isinstance(x, str):
                        pr.add("iri_literal", f"{k}: IRI 자리에 문자열 참조가 아닌 값", x)
                elif kind == _D and not (isinstance(x, str) and DECIMAL_RE.fullmatch(x)):
                    pr.add("datatypes", f"{k}: 십진수는 어휘형 그대로 문자열로 적는다", x)
                elif kind == _I and not (isinstance(x, int) and not isinstance(x, bool)):
                    pr.add("datatypes", f"{k}: 정수가 아님", x)
                elif kind == _B and not isinstance(x, bool):
                    pr.add("datatypes", f"{k}: 참거짓이 아님", x)
                elif k == "reviewedAt":
                    if not (isinstance(x, dict) and set(x) == {"@value", "@type"} and x["@type"] in TIME_TYPES):
                        pr.add("datatypes", "reviewedAt: 형식을 붙인 값 객체가 아님", x)
                elif kind in (_S, _K, "string-set") and not isinstance(x, str):
                    pr.add("datatypes", f"{k}: 문자열이 아님", x)
        types = n.get("@type")
        for t in types if isinstance(types, list) else ([types] if types is not None else []):
            if t not in CLASSES:
                pr.add("context", "클래스 용어가 아닌 @type", t)


def id_problems(doc, pr: Problems):
    """@id 고유성: 모든 노드에 @id가 있고, 같은 @id를 두 번 정의하지 않으며, 빈 노드는 활동 하나뿐이다."""
    nodes = [n for n in _nodes(doc.get("@graph", []) if isinstance(doc, dict) else []) if isinstance(n, dict)]
    for n in nodes:
        if "@id" not in n:
            pr.add("ids", "@id 없는 노드(빈 노드가 된다)", n.get("identifier", n.get("@type")))
        elif str(n["@id"]).startswith("_:") and n.get("@type") != "Activity":
            pr.add("ids", "활동이 아닌 빈 노드", n["@id"])
    counts = Counter(n["@id"] for n in nodes if "@id" in n)
    for i, c in counts.items():
        if c > 1:
            pr.add("ids", "같은 @id를 두 번 이상 정의", i)


def collision_problems(doc, pr: Problems):
    """종류별 IRI 모양과 종류 사이 충돌(특히 장소 IRI = 원천 레코드 IRI)."""
    by_type = defaultdict(set)
    for n in _nodes(doc.get("@graph", []) if isinstance(doc, dict) else []):
        if isinstance(n, dict) and "@id" in n and isinstance(n.get("@type"), str):
            by_type[n["@type"]].add(n["@id"])
            pat = IRI_PATTERNS.get(n["@type"])
            if pat and not re.fullmatch(pat, n["@id"]):
                pr.add("collision", f"{n['@type']} IRI가 계약 IRI 규칙 모양과 다름", n["@id"])
    types = sorted(by_type)
    for i, a in enumerate(types):
        for b in types[i + 1:]:
            both = by_type[a] & by_type[b]
            if both:
                pr.add("collision", f"{a}·{b} IRI 충돌", min(both))


# ───────────────────────── 계약 쪽 기대값 ─────────────────────────
def scope_tables(d: dict, scope: set) -> dict:
    places = [p for p in d["places"] if p["place_id"] in scope]
    links = [l for l in d["place_source_links"] if l["place_id"] in scope]
    keys = {l["source_record_key"] for l in links}
    return {
        "places": places, "links": links, "keys": keys,
        "records": [r for r in d["source_records"] if r["source_record_key"] in keys],
        "assertions": [a for a in d["condition_assertions"] if a["place_id"] in scope],
        "observations": [o for o in d["condition_observations"] if o["place_id"] in scope],
        "relations": [s for s in d["spatial_relations"] if s["subject_place_id"] in scope and s["object_place_id"] in scope],
        "candidates": [c for c in d["match_candidates"] if c["left_record"] in keys and c["right_record"] in keys],
    }


def expected_triples(d: dict, scope: set) -> int:
    """계약 표에서 센 기대 트리플 수(설계: 빈 값은 진술 없음, 관측 없는 판정은 트리플 없음)."""
    t = scope_tables(d, scope)
    obs = {o["observation_id"]: o for o in d["condition_observations"]}
    n = sum(8 + sum(bool(p[c]) for c in ("area_code", "addr", "lat", "lng", "k2_crs_status")) for p in t["places"])
    n += len(t["links"])
    for a in t["assertions"]:
        if int(a["observation_count"]) == 0:
            continue
        ids = a["observation_ids"].split(";")
        n += 2 + sum(bool(a[c]) for c in ("condition", "status", "reason", "qualifier", "conflict", "resolution_rule"))
        n += 1 + len(ids) + len({obs[i]["source_record_key"] for i in ids})
    n += sum(1 + sum(bool(r[c]) for c in ("source_record_key", "name", "source", "source_id", "source_natural_id",
                                          "dataset_id", "lifecycle", "clean_file", "clean_row_id", "clean_row_sha1"))
             for r in t["records"])
    n += 3 * len({p["area_code"] for p in t["places"] if p["area_code"]}) + 3 * len({p["k5_skos_concept_id"] for p in t["places"]})
    n += 15 * len(t["relations"]) + (4 if t["relations"] else 0)
    for c in t["candidates"]:
        n += 11 + sum(bool(c[k]) for k in ("reviewer", "reviewed_at", "distance_m", "name_similarity", "address_similarity"))
        n += len({c["left_record"], c["right_record"]})
    return n


# ───────────────────────── RDF 단계 검출기 ─────────────────────────
def short(term, base):
    s = str(term)
    return "{BASE}/" + s[len(base):] if s.startswith(base) else s


def graph_index(g) -> dict:
    idx = defaultdict(lambda: defaultdict(list))
    for s, p, o in g:
        idx[s][p].append(o)
    return idx


def reconstruct(idx, cls, base) -> dict:
    """RDF에서 계약 표 모양의 행을 되살린다(링크 근거·문구는 설계한 계산 규칙으로)."""
    def vals(s, t):
        return idx[s].get(TU[t], []) if s in idx else []

    def one(s, t):
        v = vals(s, t)
        return v[0] if v else None

    def text(v):
        return "" if v is None else str(v)

    by = defaultdict(list)
    for s, k in cls.items():
        by[k].append(s)
    rec = {s: {"source_record_key": text(one(s, "identifier")), "source": text(one(s, "sourceSystem")),
               "source_id": text(one(s, "sourceId")), "dataset_id": text(one(s, "datasetId")),
               "source_natural_id": text(one(s, "sourceNaturalId")), "clean_file": text(one(s, "cleanFile")),
               "clean_row_id": text(one(s, "cleanRowId")), "lifecycle": text(one(s, "lifecycle")),
               "name": text(one(s, "name")), "clean_row_sha1": text(one(s, "cleanRowSha1"))} for s in by["SourceRecord"]}
    concept = {s: (text(one(s, "notation")), text(one(s, "prefLabel"))) for s in by["Concept"]}
    admin = {s: (text(one(s, "identifier")), text(one(s, "adminLevel"))) for s in by["AdminArea"]}
    places, links, explicit, observations, place_of = [], [], [], [], {}
    for s in by["Place"]:
        pid = text(one(s, "identifier"))
        place_of[s] = pid
        anchor = one(s, "anchorSourceRecord")
        a = rec.get(anchor, {})
        cat, area = concept.get(one(s, "category"), ("", "")), admin.get(one(s, "inAdminArea"), ("", ""))
        routable = one(s, "routable")
        places.append({"place_id": pid, "anchor_source_record_key": a.get("source_record_key", ""),
                       "anchor_source": a.get("source", ""), "place_status": text(one(s, "placeStatus")),
                       "name": text(one(s, "name")), "k5_skos_concept_id": cat[0], "k5_skos_label_ko": cat[1],
                       "area_code": area[0], "k1_code_level": area[1], "addr": text(one(s, "address")),
                       "lat": text(one(s, "latitude")), "lng": text(one(s, "longitude")),
                       "routable": "Y" if isinstance(routable, Literal) and routable.toPython() is True else "N",
                       "k2_crs_status": text(one(s, "crsStatus")), "place_iri": short(s, base),
                       "source_record_count": str(len(vals(s, "hasSourceRecord")))})
        for r in vals(s, "hasSourceRecord"):
            basis = "ANCHOR" if r == anchor else "SHARED_CONTENT_ID"
            links.append({"place_id": pid, "source_record_key": rec.get(r, {}).get("source_record_key", short(r, base)),
                          "link_basis": basis, "decision_source": "ID_RULE", "link_status": "ACTIVE",
                          "evidence": LINK_EVIDENCE[basis].format(src=a.get("source", ""), sid=a.get("source_id", ""))})
        for c in vals(s, "hasCondition"):
            ids = sorted(text(x) for x in vals(c, "observationId"))
            derived = [rec.get(r, {}).get("source_record_key", short(r, base)) for r in vals(c, "wasDerivedFrom")]
            row = {"place_id": pid, "condition": text(one(c, "conditionType")), "status": text(one(c, "conditionStatus")),
                   "reason": text(one(c, "reasonCode")), "qualifier": text(one(c, "qualifier")),
                   "conflict": text(one(c, "conflict")), "resolution_rule": text(one(c, "resolutionRule")),
                   "observation_count": text(one(c, "observationCount")), "observation_ids": ";".join(ids)}
            explicit.append(row)
            if len(ids) == 1 and len(derived) == 1:
                observations.append({"observation_id": ids[0], "place_id": pid, "condition": row["condition"],
                                     "source_record_key": derived[0], "status": row["status"], "reason": row["reason"],
                                     "qualifier": row["qualifier"]})
    relations = []
    for s in by["SpatialRelation"]:
        act = one(s, "wasGeneratedBy")
        relations.append({"relation_id": text(one(s, "identifier")), "subject_place_id": place_of.get(one(s, "relationSubject"), ""),
                          "object_place_id": place_of.get(one(s, "relationObject"), ""),
                          "relation_kind": text(one(s, "relationKind")), "relation_type": text(one(s, "relationType")),
                          "relation_status": text(one(s, "relationStatus")), "distance_m": text(one(s, "distanceM")),
                          "distance_method": text(one(act, "distanceMethod")), "radius_m": text(one(s, "radiusM")),
                          "rank": text(one(s, "rank")), "crs_status": text(one(s, "crsStatus")),
                          "source_file": text(one(act, "sourceFile")), "producer": text(one(act, "producer")),
                          "evidence": text(one(s, "evidence"))})
    candidates = []
    for s in by["MatchCandidate"]:
        amb = one(s, "ambiguous")
        candidates.append({"candidate_id": text(one(s, "identifier")),
                           "left_record": rec.get(one(s, "candidateLeft"), {}).get("source_record_key", ""),
                           "right_record": rec.get(one(s, "candidateRight"), {}).get("source_record_key", ""),
                           "relation_kind": text(one(s, "relationKind")), "basis": text(one(s, "matchBasis")),
                           "confidence_grade": text(one(s, "confidenceGrade")),
                           "ambiguous": "Y" if isinstance(amb, Literal) and amb.toPython() is True else "N",
                           "identity_decision": text(one(s, "identityDecision")),
                           "decision_source": text(one(s, "decisionSource")), "review_state": text(one(s, "reviewState")),
                           "reviewer": text(one(s, "reviewer")), "reviewed_at": text(one(s, "reviewedAt")),
                           "distance_m": text(one(s, "distanceM")), "name_similarity": text(one(s, "nameSimilarity")),
                           "address_similarity": text(one(s, "addressSimilarity"))})
    return {"places": places, "records": list(rec.values()), "links": links, "explicit": explicit,
            "observations": observations, "relations": relations, "candidates": candidates,
            "concepts": sorted(concept.values()), "admins": sorted(admin.values())}


def diff_rows(got, want, keycols, cols=None):
    """(빠진 키, 남는 키, 값이 다른 키와 열) — 기본키로 맞춰 비교한다."""
    gi = {tuple(r[c] for c in keycols): r for r in got}
    wi = {tuple(r[c] for c in keycols): r for r in want}
    cols = cols or list(next(iter(want), {}).keys())
    bad = sorted((k, [c for c in cols if gi[k].get(c) != wi[k].get(c)]) for k in gi.keys() & wi.keys()
                 if any(gi[k].get(c) != wi[k].get(c) for c in cols))
    dup = len(got) - len(gi)
    return sorted(wi.keys() - gi.keys()), sorted(gi.keys() - wi.keys()), bad, dup


def report_diff(pr, key, what, got, want, keycols, cols=None, values_key=None):
    missing, extra, bad, dup = diff_rows(got, want, keycols, cols)
    if missing:
        pr.add(key, f"{what}: 빠진 행", f"{len(missing)}건 예 {missing[0]}")
    if extra:
        pr.add(key, f"{what}: 계약에 없는 행", f"{len(extra)}건 예 {extra[0]}")
    if dup:
        pr.add(key, f"{what}: 키 중복", dup)
    if bad:
        pr.add(values_key or key, f"{what}: 값이 다른 행", f"{len(bad)}건 예 {bad[0][0]} 열 {bad[0][1][:4]}")


def rdf_problems(g, d: dict, scope: set, base: str, pr: Problems) -> tuple:
    """RDF 그래프 검출기. (색인, 클래스, 되살린 표)를 돌려준다."""
    n_triples = len(g)
    idx = graph_index(g)
    cls = {}
    for s, props in idx.items():
        ts = props.get(RDF.type, [])
        known = [CLASS_OF.get(t) for t in ts]
        if not ts:
            pr.add("parse", "rdf:type 없는 주어", short(s, base))
        elif None in known:
            pr.add("shape", "대응표에 없는 클래스", [str(t) for t in ts if t not in CLASS_OF][0])
        if len(set(known) - {None}) > 1:
            pr.add("collision", "한 IRI에 클래스 둘 이상", f"{short(s, base)} {sorted(set(known) - {None})}")
        if len(set(known) - {None}) == 1:
            cls[s] = next(iter(set(known) - {None}))
    # IRI·빈 노드·리터럴 구분
    for s, props in idx.items():
        k = cls.get(s)
        if isinstance(s, BNode):
            if k == "Place":
                pr.add("ids", "IRI 없는 장소(빈 노드)")
            elif k != "Activity":
                pr.add("ids", "활동이 아닌 빈 노드", k)
        for p, objs in props.items():
            if p == RDF.type:
                continue
            if p in IDENTITY_PREDICATES or p == MERGED_INTO:
                pr.add("identity", "동일성 확정·병합 술어", f"{short(s, base)} {p}")
                continue
            term = TERM_OF.get(p)
            if term is None:
                pr.add("shape", "대응표에 없는 술어", p)
                continue
            kind = TERMS[term][1]
            for o in objs:
                if kind in (_R, _RS):
                    if isinstance(o, Literal):
                        pr.add("iri_literal", f"{term}: IRI 자리에 문자열 리터럴", o)
                    elif isinstance(o, BNode) and term != "wasGeneratedBy":
                        pr.add("iri_literal", f"{term}: IRI 자리에 빈 노드")
                    continue
                if not isinstance(o, Literal):
                    pr.add("iri_literal", f"{term}: 리터럴 자리에 IRI", o)
                    continue
                if term == "reviewedAt":
                    ok = o.datatype in (XSD.date, XSD.dateTime) and o.language is None
                else:
                    ok = (o.datatype, o.language) == {_K: (None, "ko"), _D: (XSD.decimal, None), _I: (XSD.integer, None),
                                                      _B: (XSD.boolean, None)}.get(kind, (None, None))
                if not ok:
                    pr.add("datatypes", f"{term}: 형식 {o.datatype}·언어 {o.language}", o)
                if getattr(o, "ill_typed", None) is True:
                    pr.add("datatypes", f"{term}: 어휘형이 형식에 맞지 않음", o)
                if kind in (_S, "string-set", _K) and (INSTANCE_LIKE.match(str(o)) or str(o).startswith(base)):
                    pr.add("iri_literal", f"{term}: IRI여야 할 값이 문자열", o)
        for t in [s] + [o for p, objs in props.items() if p != RDF.type for o in objs]:
            if isinstance(t, URIRef):
                u = str(t)
                if u.startswith("file:"):
                    pr.add("parse", "file: IRI(기준 IRI 없이 해석됨)", u)
                elif not u.startswith(base):
                    pr.add("iri_literal", "기준 IRI 밖의 IRI(접두어 표기·원천 키가 IRI로 해석됨 등)", u)
                elif not any(re.fullmatch(pat, u[len(base):]) for pat in IRI_PATTERNS.values()):
                    pr.add("iri_literal", "계약 IRI 규칙 밖의 IRI", u)
    # 모양(필수·단일 값·허용 술어)과 범위(가리키는 노드의 클래스)
    for s, k in cls.items():
        props = idx[s]
        shape = SHAPES[k]
        for t, (lo, hi) in shape.items():
            n = len(props.get(TU[t], []))
            if n < lo or (hi is not None and n > hi):
                pr.add("shape", f"{k}.{t} 값 수 {n}(허용 {lo}~{hi or '여럿'})", short(s, base))
        for p in props:
            t = TERM_OF.get(p)
            if t is not None and t not in shape:
                pr.add("shape", f"{k}에 허용하지 않은 술어 {t}", short(s, base))
        for t, rk in RANGES.items():
            for o in props.get(TU[t], []):
                if cls.get(o) != rk:
                    pr.add("unsourced" if t == "wasDerivedFrom" else "shape",
                           f"{k}.{t}가 그래프 안 {rk} 노드를 가리키지 않음", short(o, base))
    tables = reconstruct(idx, cls, base)
    want = scope_tables(d, scope)
    if n_triples != expected_triples(d, scope):
        pr.add("parse", "트리플 수가 계약에서 센 기대값과 다름", f"{n_triples} ≠ {expected_triples(d, scope)}")
    # J05 장소 집합
    place_iris = {short(s, base) for s, k in cls.items() if k == "Place"}
    if place_iris != {p["place_iri"] for p in want["places"]}:
        pr.add("places", "장소 IRI 집합이 계약과 다름",
               f"빠짐 {len({p['place_iri'] for p in want['places']} - place_iris)}, 남음 {len(place_iris - {p['place_iri'] for p in want['places']})}")
    report_diff(pr, "places", "장소", tables["places"], want["places"], ["place_id"], values_key="values")
    # J06 장소–원천 연결, 공간 관계, 동일성 후보(세 관계를 섞지 않는다)
    report_diff(pr, "links", "장소–원천 연결", tables["links"], want["links"], ["place_id", "source_record_key"])
    report_diff(pr, "links", "공간 관계", tables["relations"], want["relations"], ["relation_id"])
    report_diff(pr, "links", "동일성 후보 양 끝", tables["candidates"],
                [{k: c[k] for k in CANDIDATE_COLS} for c in want["candidates"]], ["candidate_id"], ["left_record", "right_record"])
    same_place = {(l["place_id"], l["source_record_key"]) for l in tables["links"]}
    rec_place = defaultdict(set)
    for pid, key in same_place:
        rec_place[key].add(pid)
    for c in tables["candidates"]:
        if rec_place.get(c["left_record"], {1}) & rec_place.get(c["right_record"], {2}):
            pr.add("identity", "미결정 후보의 두 레코드가 한 장소에 묶임", c["candidate_id"])
    for s in tables["relations"]:
        if s["subject_place_id"] == s["object_place_id"]:
            pr.add("links", "공간 관계의 양 끝이 같은 장소", s["relation_id"])
    # J16 값(계약과 같은 열 값)
    report_diff(pr, "values", "원천 레코드", tables["records"], want["records"], ["source_record_key"])
    report_diff(pr, "values", "동일성 후보", tables["candidates"],
                [{k: c[k] for k in CANDIDATE_COLS} for c in want["candidates"]], ["candidate_id"])
    # J08 분류 개념
    for p, w in zip(sorted(tables["places"], key=lambda r: r["place_id"]), sorted(want["places"], key=lambda r: r["place_id"])):
        if p["place_id"] == w["place_id"] and (p["k5_skos_concept_id"], p["k5_skos_label_ko"]) != \
                (w["k5_skos_concept_id"], w["k5_skos_label_ko"]):
            pr.add("category", "장소의 분류 개념이 계약과 다름", p["place_id"])
    concepts = {(w["k5_skos_concept_id"], w["k5_skos_label_ko"]) for w in want["places"]}
    if set(tables["concepts"]) != concepts:
        pr.add("category", "분류 개념 집합이 계약과 다름", sorted(set(tables["concepts"]) ^ concepts)[:2])
    for s, k in cls.items():
        if k == "Concept":
            local = short(s, base).split("/")[-1]
            if [str(x) for x in idx[s].get(TU["notation"], [])] != [J.CONCEPT_PREFIX + local]:
                pr.add("category", "개념 IRI 이름과 notation이 다름", short(s, base))
        if k == "Place":
            for o in idx[s].get(TU["category"], []):
                if cls.get(o) != "Concept":
                    pr.add("category", "분류가 그래프 안 skos:Concept을 가리키지 않음", short(o, base))
    if set(tables["admins"]) != {(w["area_code"], w["k1_code_level"]) for w in want["places"] if w["area_code"]}:
        pr.add("places", "행정구역 집합이 계약과 다름")
    # J09 출처
    anchors = {w["place_id"]: w["anchor_source_record_key"] for w in want["places"]}
    obs_rec = defaultdict(set)
    for o in want["observations"]:
        obs_rec[(o["place_id"], o["condition"])].add(o["source_record_key"])
    rec_key = {s: str((idx[s].get(TU["identifier"]) or [""])[0]) for s, k in cls.items() if k == "SourceRecord"}
    owner_of = {a: str((idx[s].get(TU["identifier"]) or [""])[0])
                for s, k in cls.items() if k == "Place" for a in idx[s].get(TU["hasCondition"], [])}
    for s, k in cls.items():
        derived = {rec_key.get(o, short(o, base)) for o in idx[s].get(TU["wasDerivedFrom"], [])}
        if k == "Place":
            pid = str((idx[s].get(TU["identifier"]) or [""])[0])
            if derived != {anchors.get(pid)}:
                pr.add("provenance", "장소의 wasDerivedFrom이 기준 원천 레코드가 아님", pid)
        elif k == "ConditionAssertion":
            owner = owner_of.get(s, "")
            cond = str((idx[s].get(TU["conditionType"]) or [""])[0])
            if derived != obs_rec.get((owner, cond), set()):
                pr.add("provenance", "판정의 wasDerivedFrom이 근거 관측의 원천 레코드와 다름", f"{owner} {cond}")
        elif k in ("SourceRecord", "AdminArea", "Concept", "Activity") and derived:
            pr.add("provenance", f"{k}에 wasDerivedFrom", short(s, base))
    rel_want = {r["relation_id"]: {anchors.get(r["subject_place_id"]), anchors.get(r["object_place_id"])} for r in want["relations"]}
    cand_want = {c["candidate_id"]: {c["left_record"], c["right_record"]} for c in want["candidates"]}
    for s, k in cls.items():
        if k in ("SpatialRelation", "MatchCandidate"):
            rid = str((idx[s].get(TU["identifier"]) or [""])[0])
            derived = {rec_key.get(o, short(o, base)) for o in idx[s].get(TU["wasDerivedFrom"], [])}
            if derived != (rel_want if k == "SpatialRelation" else cand_want).get(rid):
                pr.add("provenance", f"{k}의 wasDerivedFrom이 양 끝 원천 레코드와 다름", rid)
    report_diff(pr, "provenance", "근거 관측(판정에서 되살림)", tables["observations"],
                [{k: o[k] for k in OBSERVATION_COLS} for o in want["observations"]], ["observation_id"])
    # J10 좌표·거리 범위
    for p in tables["places"]:
        if p["lat"] and not 33 <= float(p["lat"]) <= 39 or p["lng"] and not 124 <= float(p["lng"]) <= 132:
            pr.add("datatypes", "좌표 범위 밖(위도 33~39, 경도 124~132)", p["place_id"])
        if (p["routable"] == "Y") != bool(p["lat"] and p["lng"]):
            pr.add("datatypes", "routable과 좌표 유무가 다름", p["place_id"])
    for r in tables["relations"]:
        if r["distance_m"] and r["radius_m"] and not 0 <= float(r["distance_m"]) <= int(r["radius_m"]):
            pr.add("datatypes", "근접 거리가 반경 밖", r["relation_id"])
    # J11 동일성
    for c in tables["candidates"]:
        if (c["identity_decision"], c["decision_source"], c["review_state"]) != ("UNDECIDED", "NONE", "NOT_REVIEWED"):
            pr.add("identity", "동일성 후보가 미결정·미검토 상태가 아님", c["candidate_id"])
    for r in tables["relations"]:
        if r["relation_status"] != "CANDIDATE":
            pr.add("identity", "공간 관계가 후보(CANDIDATE) 상태가 아님", r["relation_id"])
    for p in tables["places"]:
        if p["place_status"] != "ACTIVE":
            pr.add("identity", "ACTIVE가 아닌 장소(병합 등)", p["place_id"])
    # J12 조건 판정: 명시 범위(관측 있는 판정)와 계산 범위(관측 없는 판정)를 합치면 계약과 같다
    explicit_want = [a for a in want["assertions"] if int(a["observation_count"]) > 0]
    report_diff(pr, "conditions", "명시 조건 판정", tables["explicit"], explicit_want, ["place_id", "condition"])
    if any(a["resolution_rule"] == "NO_OBSERVATION" for a in tables["explicit"]):
        pr.add("conditions", "관측 없는 기본 판정을 명시 진술로 넣음(계산 범위와 중복)")
    conditions = sorted(r["condition"] for r in d["condition_coverage"])
    have = {(a["place_id"], a["condition"]): a for a in tables["explicit"]}
    rebuilt = []
    for p in want["places"]:
        for c in conditions:
            if not C.is_applicable(c, p["anchor_source"]):
                continue
            if (p["place_id"], c) in have:
                rebuilt.append(have[(p["place_id"], c)])
                continue
            reason = C.NO_OBSERVATION_REASON.get((C.condition_group(c), p["anchor_source"]))
            if reason is None:
                pr.add("conditions", "관측이 반드시 있어야 하는 판정이 없음", f"{p['place_id']} {c}")
                continue
            rebuilt.append({"place_id": p["place_id"], "condition": c,
                            **{k: str(v) for k, v in C.resolve_condition([], reason).items()}})
    report_diff(pr, "conditions", "판정 전체(명시 + 계약 규칙 계산)", rebuilt, want["assertions"], ["place_id", "condition"])
    met_got = {(a["place_id"], a["condition"], a["qualifier"]) for a in tables["explicit"] if a["status"] == "MET"}
    met_want = {(a["place_id"], a["condition"], a["qualifier"]) for a in want["assertions"] if a["status"] == "MET"}
    if met_got != met_want:
        pr.add("conditions", "MET 판정이 계약과 다름(미확인 조건의 승격 등)", sorted(met_got ^ met_want)[:2])
    for level in ("ANY_AREA", "ALL_AREAS"):
        got = sum(C.satisfies_requirement(a, a["condition"], level) for a in rebuilt if a["condition"] == "PET_ACCOMPANY")
        exp = sum(C.satisfies_requirement(a, a["condition"], level) for a in want["assertions"] if a["condition"] == "PET_ACCOMPANY")
        if got != exp:
            pr.add("conditions", f"반려동물 {level} 요구 충족 수가 계약과 다름", f"{got} ≠ {exp}")
    other = sum(C.satisfies_requirement(a, a["condition"]) for a in rebuilt if a["condition"] != "PET_ACCOMPANY")
    if other != sum(C.satisfies_requirement(a, a["condition"]) for a in want["assertions"] if a["condition"] != "PET_ACCOMPANY"):
        pr.add("conditions", "반려동물 밖 조건의 필수 충족 수가 계약과 다름")
    # J13 출처 없는 사실 진술
    for s, k in cls.items():
        if k in ("Place", "ConditionAssertion", "SpatialRelation", "MatchCandidate"):
            if not any(cls.get(o) == "SourceRecord" for o in idx[s].get(TU["wasDerivedFrom"], [])):
                pr.add("unsourced", f"원천 레코드를 가리키는 wasDerivedFrom이 없는 {k}", short(s, base))
        if k == "SpatialRelation":
            act = (idx[s].get(TU["wasGeneratedBy"]) or [None])[0]
            if cls.get(act) != "Activity" or not idx[act].get(TU["producer"]) or not idx[act].get(TU["sourceFile"]):
                pr.add("unsourced", "공간 관계의 생성 활동(생성기·원천 파일)이 없음", short(s, base))
        if k == "SourceRecord" and not all(idx[s].get(TU[t]) for t in ("identifier", "datasetId", "cleanFile", "cleanRowSha1")):
            pr.add("unsourced", "원천 레코드에 데이터셋·정제 파일·행 해시가 없음", short(s, base))
    for s, props in idx.items():
        for p, objs in props.items():
            if p != RDF.type and TERMS.get(TERM_OF.get(p), ("", ""))[1] in (_R, _RS):
                for o in objs:
                    if o not in idx:
                        pr.add("unsourced" if TERM_OF[p] == "wasDerivedFrom" else "shape",
                               f"{TERM_OF[p]}가 그래프에 정의되지 않은 노드를 가리킴", short(o, base))
    return idx, cls, tables, n_triples


def analyze(doc, ctx, base, d, scope, parse_fn=None) -> tuple:
    """문서 하나를 모든 검출기로 본다. (Problems, 색인, 클래스, 표, 트리플 수)."""
    pr = Problems()
    document_problems(doc, ctx, pr)
    id_problems(doc, pr)
    collision_problems(doc, pr)
    try:
        g = (parse_fn or (lambda dd, b, c: J.to_graph(dd, b, context=c)))(doc, base, ctx)
    except J.JsonLdPolicyError as e:
        pr.add("context", "정책 거부(해석하지 않음)", e)
        return pr, None, None, None, 0
    except Exception as e:
        pr.add("parse", "RDF 해석 거부·실패", f"{type(e).__name__}: {e}")
        return pr, None, None, None, 0
    try:
        idx, cls, tables, n = rdf_problems(g, d, scope, base, pr)
    except Exception as e:  # 망가진 그래프에서 되살리기가 깨질 수 있다
        pr.add("values", "RDF 되살리기 실패", f"{type(e).__name__}: {e}")
        return pr, None, None, None, len(g)
    return pr, idx, cls, tables, n


def digest_triples(triples, base) -> tuple:
    """기준 IRI를 {BASE}/로, 빈 노드를 한 이름으로 바꾼 정렬 트리플의 SHA-256(기준 IRI에 무관한지 비교용)."""
    def term(t):
        if isinstance(t, URIRef) and str(t).startswith(base):
            return "<{BASE}/" + str(t)[len(base):] + ">"
        return "_:b" if isinstance(t, BNode) else t.n3()
    lines = sorted(f"{term(s)} {term(p)} {term(o)}" for s, p, o in triples)
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest(), len(lines)


# ───────────────────────── 검사 ─────────────────────────
def j01(raws):
    detail = []
    ok = True
    for name, raw in raws.items():
        pr = Problems()
        doc = syntax_problems(raw, pr)
        ok &= doc is not None and not pr.keys()
        detail.append(f"{name} {len(raw):,}바이트 {pr.summary()}")
    record("J01", "JSON 문법(UTF-8·BOM 없음·LF·중복 키·NaN 없음)", ok, "; ".join(detail))


def j02(ctx, docs, prs):
    pr = Problems()
    context_file_problems(ctx, pr)
    probe_problems(ctx, pr)
    file_ok = not pr.keys()
    doc_ok = all("context" not in p.keys() for p in prs.values())
    record("J02", "@context 유효성", file_ok and doc_ok,
           f"context 원본: 접두어 {len(NS)}개·클래스 {len(CLASSES)}개·용어 {len(TERMS)}개가 검사 쪽 대응표와 같고 @base·@vocab·"
           f"@import 없음, 용어마다 rdflib 해석 결과(술어 IRI·IRI/언어/형식) 대조 {pr.summary()}; 문서: @context는 "
           f"{J.CONTEXT_REF!r} 하나, 문서 안 context 없음, context에 없는 키(버려지는 키) 없음 — "
           + "; ".join(f"{n} {p.summary(['context'])}" for n, p in prs.items()))


def j03_j04(docs, prs):
    detail = []
    for n, doc in docs.items():
        places = [x["@id"] for x in doc["@graph"] if x.get("@type") == "Place"]
        detail.append(f"{n}: 장소 @id {len(places):,}개 중 고유 {len(set(places)):,}")
    record("J03", "장소 @id 고유성", all("ids" not in p.keys() for p in prs.values()),
           "; ".join(detail) + "; 모든 노드에 @id, 같은 @id 재정의 없음, 빈 노드는 활동 하나 — "
           + "; ".join(f"{n} {p.summary(['ids'])}" for n, p in prs.items()))
    full = docs["entities.json"]
    by = defaultdict(set)
    for x in _nodes(full["@graph"]):
        if isinstance(x, dict) and "@id" in x:
            by[x.get("@type")].add(x["@id"])
    record("J04", "PLACE·SOURCE RECORD IRI 충돌 0", all("collision" not in p.keys() for p in prs.values())
           and not by["Place"] & by["SourceRecord"],
           f"장소 IRI {len(by['Place']):,} ∩ 원천 레코드 IRI {len(by['SourceRecord']):,} = {len(by['Place'] & by['SourceRecord'])}; "
           f"종류 8가지 사이 교집합 0, 종류별 IRI가 계약 규칙 모양과 같음, RDF에서 한 IRI에 클래스 하나 — "
           + "; ".join(f"{n} {p.summary(['collision'])}" for n, p in prs.items()))


def legacy_main():
    LOG.mkdir(parents=True, exist_ok=True)
    d = CD.load()
    ctx_raw = J.CONTEXT_PATH.read_bytes()
    raws = {"jdt_context.jsonld": ctx_raw, "entities-draft.json": J.DRAFT_PATH.read_bytes(),
            "entities.json": J.FULL_PATH.read_bytes(), "manifest.json": J.MANIFEST_PATH.read_bytes()}
    j01(raws)
    ctx = json.loads(ctx_raw.decode("utf-8"))
    docs = {"entities-draft.json": json.loads(raws["entities-draft.json"].decode("utf-8")),
            "entities.json": json.loads(raws["entities.json"].decode("utf-8"))}
    manifest = json.loads(raws["manifest.json"].decode("utf-8"))
    sample_x = X.read_tables(X.parse(X.SAMPLE_XML))
    selection = sample_x["selection"]
    scopes = {"entities-draft.json": {pid for pid, _ in selection}, "entities.json": {p["place_id"] for p in d["places"]}}

    # 기준 IRI 무관성: 전체 문서를 시험용 기준 B로 먼저 읽어 지문만 남긴다(메모리를 아끼려고 그래프는 버린다)
    gb = J.to_graph(docs["entities.json"], BASE_B)
    digest_b = digest_triples(gb, BASE_B)
    del gb
    gc.collect()

    prs, info = {}, {}
    for name, doc in docs.items():
        pr, idx, cls, tables, n = analyze(doc, ctx, BASE_A, d, scopes[name])
        prs[name], info[name] = pr, {"idx": idx, "cls": cls, "tables": tables, "triples": n}
    j02(ctx, docs, prs)
    j03_j04(docs, prs)
    checks(d, docs, prs, info, manifest, digest_b, sample_x, selection, ctx, scopes)
    for v in info.values():
        v.clear()
    gc.collect()
    regeneration(d, selection)
    regression(d, manifest)
    costs(d, docs, selection)
    write_logs()
    for r in sorted(results, key=lambda r: r["check_id"]):
        print(f"{r['check_id']} {r['result']:4} {r['item']} — {r['detail']}")
    summary = Counter(r["result"] for r in results)
    print(f"\nS3-B JSON-LD 검사 합계: {dict(sorted(summary.items()))}")
    return 1 if summary["FAIL"] else 0


def checks(d, docs, prs, info, manifest, digest_b, sample_x, selection, ctx, scopes):
    full, draft = info["entities.json"], info["entities-draft.json"]
    pf, pd = prs["entities.json"], prs["entities-draft.json"]
    t = full["tables"]
    out = {o["path"]: o for o in manifest["outputs"]}

    # J05 장소 집합: 공식 계약 = XML 되읽기 = JSON-LD
    xf = X.read_tables(X.parse(X.FULL_XML))
    contract_ids = {p["place_id"] for p in d["places"]}
    xml_ids = {p["place_id"] for p in xf["places"]}
    ld_ids = {p["place_id"] for p in t["places"]}
    ld_iris = {p["place_iri"] for p in t["places"]}
    record("J05", "6,481 장소 집합 일치(공식 계약·XML 되읽기·JSON-LD)",
           contract_ids == xml_ids == ld_ids and len(ld_ids) == 6481 and ld_iris == {p["place_iri"] for p in d["places"]}
           and "places" not in pf.keys() and "places" not in pd.keys(),
           f"계약 {len(contract_ids):,} / XML {len(xml_ids):,} / JSON-LD 장소 노드 {len(ld_ids):,}(IRI {len(ld_iris):,}, "
           f"BASE 자리에 시험용 기준을 넣어 풀면 계약 place_iri와 같음); 표본 {len(info['entities-draft.json']['tables']['places'])}곳은 "
           f"S3-A 표본 선정 목록과 같음 {sorted(p['place_id'] for p in draft['tables']['places']) == sorted(pid for pid, _ in selection)}; "
           f"행정구역 {len(t['admins'])}곳 — {pf.summary(['places'])}")

    # J06 링크 집합
    shared = sum(1 for l in t["links"] if l["link_basis"] == "SHARED_CONTENT_ID")
    record("J06", "링크 집합 일치(장소–원천 연결·공간 관계·동일성 후보를 섞지 않음)",
           "links" not in pf.keys() and "links" not in pd.keys() and len(t["links"]) == 6667 and shared == 186,
           f"jdt:hasSourceRecord {len(t['links']):,}쌍 = 계약 연결 6,667(기준 6,481 + 같은 contentid 연결 {shared}), 연결 근거·"
           f"결정·상태·근거 문구를 설계한 계산 규칙으로 되살리면 계약 6열과 같음; 공간 관계 {len(t['relations']):,}건 14열 같음"
           f"(장소→주차장 장소, 원천 레코드 연결 아님); 동일성 후보 {len(t['candidates'])}건은 원천 레코드 쌍만 가리키고 장소를 "
           f"합치지 않음 — {pf.summary(['links'])}")

    # J07 IRI·문자열 리터럴
    idx, cls = full["idx"], full["cls"]
    iri_objs = sum(len(o) for s, p in idx.items() for q, o in p.items() if TERMS.get(TERM_OF.get(q), ("", ""))[1] in (_R, _RS))
    lit_objs = sum(len(o) for s, p in idx.items() for q, o in p.items()
                   if q != RDF.type and TERMS.get(TERM_OF.get(q), ("", ""))[1] not in (_R, _RS))
    record("J07", "IRI·문자열 리터럴 구분", "iri_literal" not in pf.keys() and "iri_literal" not in pd.keys(),
           f"IRI 자리 값 {iri_objs:,}개 모두 IRI(공간 관계의 활동 하나만 빈 노드), 리터럴 자리 값 {lit_objs:,}개 모두 리터럴; 모든 "
           f"IRI가 처리 기준 아래이고 계약 IRI 규칙 모양; 'tourapi:…'·'JDT:…'처럼 접두어가 IRI 체계로 읽힌 값, IRI 모양 문자열 "
           f"없음 — {pf.summary(['iri_literal'])}")

    # J08 분류 개념
    record("J08", "분류 개념 IRI", "category" not in pf.keys() and "category" not in pd.keys() and len(t["concepts"]) == 12,
           f"장소 6,481곳 모두 jdt:category 하나가 그래프 안 skos:Concept을 가리킴; 개념 {len(t['concepts'])}개 IRI = "
           f"{{BASE}}/concept/{{JDT: 뗀 이름}}, skos:notation(문자열) = 계약 k5_skos_concept_id, skos:prefLabel@ko = "
           f"k5_skos_label_ko — {pf.summary(['category'])}")

    # J09 prov:wasDerivedFrom
    wdf = Counter(cls[s] for s, p in idx.items() for o in p.get(TU["wasDerivedFrom"], []))
    record("J09", "prov:wasDerivedFrom", "provenance" not in pf.keys() and "provenance" not in pd.keys(),
           f"wasDerivedFrom 값 수 {dict(sorted(wdf.items()))}: 장소 → 기준 원천 레코드, 조건 판정 → 근거 관측의 원천 레코드"
           f"(무장애·반려동물 판정은 연결된 무장애·반려동물 레코드), 공간 관계 → 양 끝 기준 레코드, 동일성 후보 → 두 레코드; "
           f"판정에서 되살린 근거 관측 {len(t['observations']):,}건(관측 ID·레코드·상태·사유·한정어)이 계약 관측과 같음 — "
           f"{pf.summary(['provenance'])}")

    # J10 좌표·시각 datatype
    from scripts.jsonld import build_jsonld as BJ
    unit = [(BJ.time_value(v) or {}).get("@type") for v in ("2026-11-04", "2026-11-04T10:30", "2026-11-04T10:30:15")]
    try:
        BJ.time_value("2026/11/04")
        unit.append("형식 위반을 받아들임")
    except SystemExit:
        unit.append("형식 위반 거부")
    probe = {"@context": J.CONTEXT_REF, "@graph": [{"@id": "probe/t", "@type": "MatchCandidate", "reviewedAt": [
        {"@value": "2026-11-04", "@type": "xsd:date"}, {"@value": "2026-11-04T10:30:00", "@type": "xsd:dateTime"}]}]}
    gp = J.to_graph(probe, BASE_A)
    probe_types = sorted(str(o.datatype).split("#")[-1] for o in gp.objects(None, TU["reviewedAt"]))
    lat = [o for s, p in idx.items() for o in p.get(TU["latitude"], [])]
    times = [o for s, p in idx.items() for o in p.get(TU["reviewedAt"], [])]
    lex = sum(1 for p in t["places"] if p["lat"]) == 6472 and all(p["lat"] == w["lat"] and p["lng"] == w["lng"] for p, w in zip(
        sorted(t["places"], key=lambda r: r["place_id"]), sorted(d["places"], key=lambda r: r["place_id"])))
    ok = "datatypes" not in pf.keys() and "datatypes" not in pd.keys() and lex \
        and unit == ["xsd:date", "xsd:dateTime", "xsd:dateTime", "형식 위반 거부"] and probe_types == ["date", "dateTime"]
    record("J10", "좌표·시각 datatype", ok,
           f"위도·경도 {len(lat):,}개 xsd:decimal, 어휘형이 계약 문자열과 같음(소수 6자리 유지) {lex}, 범위 33~39·124~132, 좌표 없는 "
           f"9곳은 위도·경도 진술 없음·routable false; 거리 xsd:decimal(0~반경), 순위·반경·관측 수 xsd:integer, 참거짓 "
           f"xsd:boolean, 이름·주소·근거 문구 @ko; 검토 시각 값 {len(times)}개(현재 검토 0건) — 시각 형식 단위 시험(생성기 "
           f"time_value) 날짜·분·초 → {unit}, context로 날짜·시각 값 해석 → {probe_types} — {pf.summary(['datatypes'])}")

    # J11 미결정 동일성 확정 0
    same = sum(1 for s, p in idx.items() for q in p if q in IDENTITY_PREDICATES or q == MERGED_INTO)
    dec = Counter((c["identity_decision"], c["review_state"]) for c in t["candidates"])
    record("J11", "미결정 동일성 확정 0", "identity" not in pf.keys() and "identity" not in pd.keys() and same == 0
           and dec == Counter({("UNDECIDED", "NOT_REVIEWED"): 47}),
           f"owl:sameAs·skos:exactMatch·closeMatch·schema:sameAs·jdt:mergedInto {same}개; 동일성 후보 {dict(dec)}"
           f"(결정 출처 NONE), 후보 양쪽 레코드가 서로 다른 장소에 연결, 장소 수 6,481 그대로(병합 없음); 공간 관계 "
           f"{len(t['relations']):,}건 모두 CANDIDATE — {pf.summary(['identity'])}")

    # J12 미확인 조건 MET 승격 0
    status = Counter(a["status"] for a in t["explicit"])
    record("J12", "미확인 조건 MET 승격 0", "conditions" not in pf.keys() and "conditions" not in pd.keys()
           and status.get("MET") == 4,
           f"명시 판정 {len(t['explicit']):,}건 상태 {dict(sorted(status.items()))}가 계약과 같음; MET 4건(반려동물 ALL_AREAS 1·"
           f"PARTIAL_AREAS 3)만 있고 요구 수준별 충족 수(ANY_AREA 4, ALL_AREAS 1)가 계약과 같음; 관측 없는 판정은 명시 진술에 "
           f"없고 계약 규칙으로 계산하면 명시 판정과 합쳐 195,631건이 계약과 같음(누락·중복 0); 조건을 참거짓 하나로 줄인 "
           f"술어 없음 — {pf.summary(['conditions'])}")

    # J13 출처 없는 사실 진술
    record("J13", "출처 없는 사실 진술 탐지", "unsourced" not in pf.keys() and "unsourced" not in pd.keys(),
           f"장소·조건 판정·공간 관계·동일성 후보 {sum(1 for k in cls.values() if k in ('Place', 'ConditionAssertion', 'SpatialRelation', 'MatchCandidate')):,}개 "
           f"모두 그래프 안 원천 레코드를 가리키는 wasDerivedFrom이 있음, 원천 레코드는 데이터셋·정제 파일·행 해시를 가짐, "
           f"공간 관계는 생성 활동(생성기·원천 파일)을 가리킴, IRI 참조가 모두 그래프 안 노드로 닫힘(음성 시험 N21·N22가 "
           f"탐지를 확인) — {pf.summary(['unsourced'])}")

    # J14 JSON-LD → RDF 해석과 핵심 트리플
    digest_a = digest_triples(((s, p, o) for s, ps in idx.items() for p, os in ps.items() for o in os), BASE_A)
    exp_full, exp_draft = expected_triples(d, scopes["entities.json"]), expected_triples(d, scopes["entities-draft.json"])
    keys_ok, key_lines = key_triples(d, info["entities-draft.json"], full)
    record("J14", "JSON-LD → RDF 해석·핵심 트리플", "parse" not in pf.keys() and "shape" not in pf.keys()
           and "parse" not in pd.keys() and "shape" not in pd.keys() and full["triples"] == exp_full
           == out["data/entities.json"]["triples_expected"] and draft["triples"] == exp_draft
           == out["data/entities-draft.json"]["triples_expected"] and digest_a == digest_b and keys_ok,
           f"rdflib {__import__('rdflib').__version__}로 네트워크를 막고 로컬 context로 해석: 전체 {full['triples']:,}트리플 = 계약에서 센 "
           f"기대값 {exp_full:,} = 매니페스트 {out['data/entities.json']['triples_expected']:,}, 초안 {draft['triples']:,} = "
           f"{exp_draft:,}; 클래스별 모양(필수·단일 값·허용 술어·가리키는 노드의 클래스) 위반 0; 시험용 기준 IRI 두 개(A, B)로 "
           f"읽은 그래프가 기준만 다르고 같음 {digest_a == digest_b}({digest_a[1]:,}트리플); 핵심 트리플 {len(key_lines)}개 확인 "
           f"{keys_ok}(logs/s3b_jsonld/key_triples.txt) — {pf.summary(['parse', 'shape'])}")
    (LOG / "key_triples.txt").write_bytes(("# S3-B 핵심 트리플(entities-draft.json). {BASE}는 배포 도메인이 정해지면 바뀌는 자리표시다.\n"
                                           "# jdt: = urn:jdt:vocab#  schema: = https://schema.org/  prov: = http://www.w3.org/ns/prov#\n"
                                           "# skos: = http://www.w3.org/2004/02/skos/core#  dcterms: = http://purl.org/dc/terms/\n"
                                           + "\n".join(key_lines) + "\n").encode("utf-8"))

    # J15 음성 시험
    negatives(d, docs["entities-draft.json"], ctx, scopes["entities-draft.json"])
    caught = sum(1 for c in cases if c["result"] == "PASS")
    record("J15", "음성 시험(잘못된 @context, @id 누락 등)", caught == len(cases) and not pd.keys(),
           f"망가뜨린 문서·context {len(cases)}가지 중 기대한 검출기가 막은 것 {caught}(logs/s3b_jsonld/negative_cases.csv); "
           f"정상 초안은 모든 검출기 통과 {not pd.keys()}")

    # J16 XML·JSON-LD 공통 속성
    pairs = [("장소 16열", t["places"], xf["places"], ["place_id"]), ("원천 레코드 10열", t["records"], xf["source_records"], ["source_record_key"]),
             ("장소–원천 연결 6열", t["links"], xf["place_source_links"], ["place_id", "source_record_key"]),
             ("명시 조건 판정 9열", t["explicit"], xf["explicit_assertions"], ["place_id", "condition"]),
             ("근거 관측 7열", t["observations"], [{k: o[k] for k in OBSERVATION_COLS} for o in xf["condition_observations"]],
              ["observation_id"]),
             ("공간 관계 14열", t["relations"], xf["spatial_relations"], ["relation_id"]),
             ("동일성 후보 15열", t["candidates"], [{k: c[k] for k in CANDIDATE_COLS} for c in xf["match_candidates"]],
              ["candidate_id"])]
    res = []
    for what, got, want, key in pairs:
        missing, extra, bad, dup = diff_rows(got, want, key)
        res.append((what, len(got), len(missing) + len(extra) + len(bad) + dup))
    ts = draft["tables"]
    sample_pairs = [(ts["places"], sample_x["places"], ["place_id"]), (ts["links"], sample_x["place_source_links"], ["place_id", "source_record_key"]),
                    (ts["explicit"], sample_x["explicit_assertions"], ["place_id", "condition"]),
                    (ts["relations"], sample_x["spatial_relations"], ["relation_id"])]
    sample_bad = sum(sum(map(len, diff_rows(g, w, k)[:3])) for g, w, k in sample_pairs)
    record("J16", "XML·JSON-LD 공통 속성 일치", all(n == 0 for _, _, n in res) and sample_bad == 0
           and "values" not in pf.keys() and "values" not in pd.keys(),
           "전체 XML 되읽기(read_tables)와 JSON-LD에서 되살린 행 비교(행 수, 다른 행): "
           + ", ".join(f"{w} {n:,}행 {b}" for w, n, b in res)
           + f"; 표본 XML과 초안 차이 {sample_bad}; 이름·좌표·분류·주소·행정구역 불일치 0 — {pf.summary(['values'])}")
    del xf


def key_triples(d, draft, full) -> tuple:
    """표본 장소의 핵심 트리플이 있는지 보고, 사람이 읽을 줄로 돌려준다(값은 계약에서 가져와 대조)."""
    idx, base = draft["idx"], BASE_A
    places = {p["place_id"]: p for p in d["places"]}
    multi = next(p for p in sorted(d["places"], key=lambda p: p["place_id"])
                 if p["place_id"] in {x["place_id"] for x in draft["tables"]["places"]} and p["source_record_count"] == "3")
    met = next(a for a in d["condition_assertions"] if a["status"] == "MET" and a["qualifier"] == "ALL_AREAS")
    obs = {o["observation_id"]: o for o in d["condition_observations"]}
    rel = next(r for r in d["spatial_relations"] if r["relation_id"] in {x["relation_id"] for x in draft["tables"]["relations"]})
    cand = sorted(draft["tables"]["candidates"], key=lambda c: c["candidate_id"])[0]

    def u(rel_iri):
        return URIRef(base + rel_iri)

    def lit(v, lang=None, dt=None):
        return Literal(v, lang=lang, datatype=dt)

    src, sid = multi["anchor_source_record_key"].split(":", 1)
    p_iri = u(J.rel_iri("place", source=src, source_id=sid))
    links = [l["source_record_key"] for l in d["place_source_links"] if l["place_id"] == multi["place_id"]]
    msrc, msid = places[met["place_id"]]["anchor_source_record_key"].split(":", 1)
    a_iri = u(J.rel_iri("condition", source=msrc, source_id=msid, condition=met["condition"]))
    r_iri = u(J.rel_iri("spatial_relation", relation_id=rel["relation_id"]))
    c_iri = u(J.rel_iri("match_candidate", candidate_id=cand["candidate_id"]))
    want = [(p_iri, RDF.type, CU["Place"]), (p_iri, TU["identifier"], lit(multi["place_id"])),
            (p_iri, TU["name"], lit(multi["name"], lang="ko")),
            (p_iri, TU["category"], u(J.rel_iri("concept", concept_name=J.concept_name(multi["k5_skos_concept_id"])))),
            (p_iri, TU["latitude"], lit(multi["lat"], dt=XSD.decimal)),
            (p_iri, TU["wasDerivedFrom"], u(J.record_iri(multi["anchor_source_record_key"])))]
    want += [(p_iri, TU["hasSourceRecord"], u(J.record_iri(k))) for k in sorted(links)]
    want += [(u(J.record_iri(k)), RDF.type, CU["SourceRecord"]) for k in sorted(links)]
    want += [(a_iri, RDF.type, CU["ConditionAssertion"]), (a_iri, TU["conditionStatus"], lit("MET")),
             (a_iri, TU["qualifier"], lit(met["qualifier"]))]
    want += [(a_iri, TU["wasDerivedFrom"], u(J.record_iri(obs[i]["source_record_key"]))) for i in met["observation_ids"].split(";")]
    want += [(r_iri, RDF.type, CU["SpatialRelation"]), (r_iri, TU["relationStatus"], lit("CANDIDATE")),
             (r_iri, TU["relationSubject"], u(J.place_iri(rel["subject_place_id"], places))),
             (r_iri, TU["relationObject"], u(J.place_iri(rel["object_place_id"], places))),
             (r_iri, TU["distanceM"], lit(rel["distance_m"], dt=XSD.decimal))]
    want += [(c_iri, RDF.type, CU["MatchCandidate"]), (c_iri, TU["identityDecision"], lit("UNDECIDED")),
             (c_iri, TU["candidateLeft"], u(J.record_iri(cand["left_record"]))),
             (c_iri, TU["candidateRight"], u(J.record_iri(cand["right_record"])))]
    ok = all(o in idx.get(s, {}).get(p, []) and o in full["idx"].get(s, {}).get(p, []) for s, p, o in want)

    def n3(t):
        if isinstance(t, URIRef):
            for prefix, ns in NS.items():
                if str(t).startswith(ns) and prefix != "xsd":
                    return f"{prefix}:{str(t)[len(ns):]}"
            return "rdf:type" if t == RDF.type else "<" + short(t, base) + ">"
        text = json.dumps(str(t), ensure_ascii=False)
        if t.datatype:
            return f"{text}^^xsd:{str(t.datatype)[len(str(XSD)):]}"
        return f"{text}@{t.language}" if t.language else text

    return ok, [f"{n3(s)} {n3(p)} {n3(o)} ." for s, p, o in want]


# ───────────────────────── J15 음성 시험 ─────────────────────────
def negatives(d, draft, ctx, scope):
    def first(doc, pred):
        return next(n for n in doc["@graph"] if pred(n))

    def multi(doc):
        return first(doc, lambda n: n.get("@type") == "Place" and len(n.get("hasSourceRecord", [])) >= 3)

    def met_assertion(doc):
        for n in doc["@graph"]:
            for a in n.get("hasCondition", []):
                if a["conditionStatus"] == "MET":
                    return a

    def unconfirmed_assertion(doc):
        for n in doc["@graph"]:
            for a in n.get("hasCondition", []):
                if a["conditionStatus"] == "INDETERMINATE":
                    return a

    def acc_assertion(doc):
        for n in doc["@graph"]:
            for a in n.get("hasCondition", []):
                if a["conditionType"].startswith("ACCESSIBILITY."):
                    return n, a

    def ctx_set(fn):
        c = copy.deepcopy(ctx)
        fn(c["@context"])
        return c

    def no_base(doc, base, c):
        g = Graph()
        with J.no_network():
            g.parse(data=json.dumps(J.inline_context(doc, c), ensure_ascii=False), format="json-ld")
        return g

    attempts = []

    def raw_remote(doc, base, c):
        g = Graph()
        with J.no_network() as guard:
            try:
                g.parse(data=json.dumps(doc, ensure_ascii=False), format="json-ld", base=base)
            finally:
                attempts.append(guard["attempts"])
        return g

    def default_node(doc):
        pl = first(doc, lambda n: n.get("@type") == "Place" and n["@id"].startswith("place/foodservice/"))
        cond = sorted({a["conditionType"] for a in pl.get("hasCondition", [])})
        names = sorted(r["condition"] for r in d["condition_coverage"])
        c = next(x for x in names if x not in cond and C.is_applicable(x, "foodservice"))
        pl["hasCondition"].append({"@id": pl["@id"] + "/condition/" + c, "@type": "ConditionAssertion", "conditionType": c,
                                   "conditionStatus": "NOT_COLLECTED", "reasonCode": "ACC_NOT_IN_SOURCE", "conflict": "NONE",
                                   "resolutionRule": "NO_OBSERVATION", "observationCount": 0,
                                   "observationId": ["0000000000000000"], "wasDerivedFrom": pl["wasDerivedFrom"]})

    def dup_place(doc):
        p = copy.deepcopy(multi(doc))
        p["name"] = p["name"] + " (사본)"
        doc["@graph"].append(p)

    def collide(doc):
        p = multi(doc)
        p["@id"] = p["anchorSourceRecord"]

    def remote_ctx(doc):
        doc["@context"] = "https://jdt-remote.example/context.jsonld"

    specs = [
        ("N01", "@context를 원격 URL로 바꿈", {"context"}, remote_ctx, None, None),
        ("N02", "@context를 다른 로컬 파일로 바꿈", {"context"}, lambda doc: doc.update({"@context": "jsonld/other.jsonld"}), None, None),
        ("N03", "문서에 context를 덧붙여 name을 schema:description으로 재정의", {"context"},
         lambda doc: doc.update({"@context": [J.CONTEXT_REF, {"name": "schema:description"}]}), None, None),
        ("N04", "장소 노드 안에 @context를 둠", {"context"}, lambda doc: multi(doc).update({"@context": {"x": "jdt:x"}}), None, None),
        ("N05", "context에서 category의 @type: @id를 뺌(분류 IRI가 문자열로)", {"context", "iri_literal", "category"}, None,
         lambda c: c.update({"category": {"@id": "jdt:category"}}), None),
        ("N06", "context에 @base를 넣음(새 BASE 도입)", {"context"}, None, lambda c: c.update({"@base": "https://jdt.invalid/"}), None),
        ("N07", "context에 @vocab을 넣음(정의 안 된 키가 조용히 jdt 술어가 됨)", {"context"}, None,
         lambda c: c.update({"@vocab": "urn:jdt:vocab#"}), None),
        ("N08", "jdt 접두어를 XML 네임스페이스로 바꿈", {"context", "shape"}, None,
         lambda c: c.update({"jdt": X.NS + "#"}), None),
        ("N09", "context에서 latitude를 xsd:string으로 강제", {"context", "datatypes"}, None,
         lambda c: c.update({"latitude": {"@id": "schema:latitude", "@type": "xsd:string"}}), None),
        ("N10", "장소 노드의 @id를 지움", {"ids", "places"}, lambda doc: multi(doc).pop("@id"), None, None),
        ("N11", "같은 @id의 장소 노드를 이름만 바꿔 하나 더 둠", {"ids", "shape"}, dup_place, None, None),
        ("N12", "장소 IRI를 기준 원천 레코드 IRI와 같게 함", {"collision"}, collide, None, None),
        ("N13", "분류를 접두어 표기 'JDT:food'로 씀(IRI 체계 JDT로 해석)", {"iri_literal", "category"},
         lambda doc: multi(doc).update({"category": "JDT:food"}), None, None),
        ("N14", "원천 연결을 문자열 값 객체로 씀", {"iri_literal", "links"},
         lambda doc: multi(doc).update({"hasSourceRecord": [{"@value": r} for r in multi(doc)["hasSourceRecord"]]}), None, None),
        ("N15", "위도를 JSON 숫자로 씀(어휘형 손실)", {"datatypes"},
         lambda doc: multi(doc).update({"latitude": float(multi(doc)["latitude"])}), None, None),
        ("N16", "정의되지 않은 키(name → nmae)", {"context", "shape"},
         lambda doc: multi(doc).update({"nmae": multi(doc).pop("name")}), None, None),
        ("N17", "동일성 후보의 두 레코드 사이에 owl:sameAs", {"identity", "context"},
         lambda doc: first(doc, lambda n: n["@id"] == first(doc, lambda m: m.get("@type") == "MatchCandidate")["candidateLeft"])
         .update({"http://www.w3.org/2002/07/owl#sameAs": {"@id": first(doc, lambda m: m.get("@type") == "MatchCandidate")["candidateRight"]}}),
         None, None),
        ("N18", "동일성 후보의 identityDecision을 SAME으로", {"identity"},
         lambda doc: first(doc, lambda n: n.get("@type") == "MatchCandidate").update({"identityDecision": "SAME"}), None, None),
        ("N19", "미확인(INDETERMINATE) 판정을 MET으로 바꿈", {"conditions"},
         lambda doc: unconfirmed_assertion(doc).update({"conditionStatus": "MET"}), None, None),
        ("N20", "공간 관계 상태를 CONFIRMED로", {"identity", "links"},
         lambda doc: first(doc, lambda n: n.get("@type") == "SpatialRelation").update({"relationStatus": "CONFIRMED"}), None, None),
        ("N21", "장소의 prov:wasDerivedFrom을 지움", {"provenance", "unsourced"}, lambda doc: multi(doc).pop("wasDerivedFrom"),
         None, None),
        ("N22", "wasDerivedFrom이 그래프에 없는 원천 레코드를 가리킴", {"unsourced", "provenance"},
         lambda doc: multi(doc).update({"wasDerivedFrom": ["source/tourapi/999999999"]}), None, None),
        ("N23", "처리 기준 IRI 없이 해석(파일 위치가 기준이 됨)", {"parse"}, None, None, no_base),
        ("N24", "처리 기준 IRI 끝의 '/'를 뺌", {"parse"}, None, None,
         lambda doc, b, c: J.to_graph(doc, b.rstrip("/"), context=c)),
        ("N25", "다중 출처 장소의 원천 연결 하나를 지움", {"links"},
         lambda doc: multi(doc).update({"hasSourceRecord": multi(doc)["hasSourceRecord"][:-1]}), None, None),
        ("N26", "장소 이름을 바꿈", {"values"}, lambda doc: multi(doc).update({"name": multi(doc)["name"] + "X"}), None, None),
        ("N27", "관측 없는 기본 판정을 명시 노드로 추가", {"conditions"}, default_node, None, None),
        ("N28", "장소의 @type을 지움", {"places", "parse"}, lambda doc: multi(doc).pop("@type"), None, None),
        ("N29", "무장애 판정의 근거를 기준 레코드로 바꿈", {"provenance"},
         lambda doc: acc_assertion(doc)[1].update({"wasDerivedFrom": acc_assertion(doc)[0]["wasDerivedFrom"]}), None, None),
        ("N30", "정책을 건너뛰고 원격 context를 처리기에 바로 넘김", {"parse"}, remote_ctx, None, raw_remote),
        ("N31", "위도를 범위 밖 값으로", {"datatypes", "values"}, lambda doc: multi(doc).update({"latitude": "40.500000"}), None, None),
    ]
    for cid, desc, expect, mut_doc, mut_ctx, parse_fn in specs:
        doc = copy.deepcopy(draft)
        c = ctx_set(mut_ctx) if mut_ctx else ctx
        if mut_doc:
            mut_doc(doc)
        n_attempts = len(attempts)
        pr = analyze(doc, c, BASE_A, d, scope, parse_fn)[0]
        if cid in ("N05", "N06", "N07", "N08", "N09"):
            context_file_problems(c, pr)
        got = pr.keys()
        net = f"; 네트워크 연결 시도 {attempts[-1]}회(막힘)" if len(attempts) > n_attempts else ""
        cases.append({"case": cid, "mutation": desc, "expected": "+".join(sorted(expect)), "caught_by": "+".join(sorted(got)),
                      "first_problem": (pr.summary(sorted(expect & got)[:1]) + net)[:300],
                      "result": "PASS" if expect <= got else "FAIL"})


# ───────────────────────── J17~J22 ─────────────────────────
def regeneration(d, selection):
    from scripts.jsonld import build_jsonld as BJ
    files = {J.DRAFT_PATH: J.DRAFT_PATH.read_bytes(), J.FULL_PATH: J.FULL_PATH.read_bytes()}
    out = BJ.build_all(d, selection)
    same = {p.name: out[p] == files[p] for p in files}
    man = BJ.manifest_bytes(d, out, BJ.scopes_for(d, selection, out)) == J.MANIFEST_PATH.read_bytes()
    record("J17", "재생성 바이트 동일", all(same.values()) and man,
           f"계약 표에서 다시 만든 바이트가 저장된 파일과 같음 {same}, 매니페스트 {man}; 출력에 실행 시각 없음")
    del out
    gc.collect()
    rng = random.Random(20261104)
    results_ = {}
    for label, shuffle in (("무작위", lambda rows: rng.sample(rows, len(rows))), ("역순", lambda rows: rows[::-1])):
        shuffled = {name: shuffle(rows) for name, rows in d.items()}
        out = BJ.build_all(shuffled, list(reversed(selection)))
        results_[label] = all(out[p] == files[p] for p in files)
        del out, shuffled
        gc.collect()
    record("J18", "입력 순서 무관(결정론)", all(results_.values()),
           f"계약 표 14개의 행 순서와 표본 선정 목록 순서를 바꿔 다시 만든 바이트가 같음 {results_}")


def git_status(*paths):
    return subprocess.run(["git", "status", "--porcelain", "--", *paths], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8").stdout.strip()


def regression(d, manifest):
    sha = hashlib.sha256((ROOT / C.CONTRACT_MANIFEST).read_bytes()).hexdigest()
    st = git_status("data/contract")
    inputs = {i["path"]: i["sha256"] for i in manifest["inputs"]}
    record("J19", "공식 계약 데이터 변경 0", not st and inputs.get(C.CONTRACT_MANIFEST) == sha and not CD.check(d),
           f"data/contract git 변경 {st.splitlines()[:3]}; JSON-LD 매니페스트의 계약 매니페스트 SHA-256 {sha[:12]}…가 현재와 같음 "
           f"{inputs.get(C.CONTRACT_MANIFEST) == sha}; 공식 로더 검사 통과")

    xm = json.loads(X.XML_MANIFEST.read_bytes().decode("utf-8"))
    hashes = all(hashlib.sha256((ROOT / o["path"]).read_bytes()).hexdigest() == o["sha256"] for o in xm["outputs"] + xm["schemas"])
    xst = git_status("data/xml")
    dtd, xsd = X.load_dtd(), X.load_xsd()
    valid, sem = {}, []
    for path in (X.SAMPLE_XML, X.FULL_XML):
        tree = X.parse(path)
        valid[path.name] = (not X.validate(tree, dtd), not X.validate(tree, xsd))
        x = X.read_tables(tree)
        sem += X.semantic_problems(x, d) + (X.sample_closure_problems(x, d) if path == X.SAMPLE_XML else [])
        del tree, x
        gc.collect()
    record("J20", "S3-A XML 회귀 0", not xst and hashes and all(all(v) for v in valid.values()) and not sem,
           f"data/xml git 변경 {xst.splitlines()[:3]}; XML·스키마 해시가 XML 매니페스트와 같음 {hashes}; (DTD, XSD) 검증 {valid}; "
           f"계약과의 의미 검사·표본 닫힘 문제 {len(sem)} — 전체 검사(check_xml.py X01~X20)는 보고서의 회귀 절에 따로 기록")

    out = {}
    for name, script, log in (("계약 검사", "scripts/contract/check_contract.py", "logs/s2a_contract/contract_check.csv"),
                              ("산출물 검사", "scripts/contract/check_materialization.py",
                               "logs/s2b1_contract/materialization_check.csv")):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", script], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8")
        with open(ROOT / log, encoding="utf-8-sig", newline="") as f:
            res = Counter(x["result"] for x in csv.DictReader(f))
        out[name] = (r.returncode, dict(sorted(res.items())))
    # P4 검증기는 추적 중인 로그에 결과를 쓴다. 설명 문구가 실행 환경(Git에 없는 전국 원천 유무)에 따라 달라지므로
    # 검사가 추적 파일을 바꾸지 않도록 실행 전 바이트로 되돌리고, 판정은 이번 실행 결과로 한다.
    p4_log = ROOT / "logs/wk05_validation.csv"
    before = p4_log.read_bytes()
    try:
        p4 = subprocess.run([sys.executable, "-I", "-X", "utf8", "scripts/clean/09_validate.py"], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8")
        p4_rows = list(csv.DictReader(io.StringIO(p4_log.read_bytes().decode("utf-8-sig"), newline="")))
    finally:
        p4_log.write_bytes(before)
    line = next((l for l in p4.stdout.splitlines() if l.startswith("합계")), "")
    p4_res = Counter(r["result"] for r in p4_rows)
    out["P4 정제 검증"] = (p4.returncode, dict(sorted(p4_res.items())))
    ok = all(rc == 0 and "FAIL" not in res for rc, res in out.values()) and p4_res.get("PASS") == 20 and p4_res.get("BLOCKED") == 5
    record("J21", "P4·계약·산출물 검사 회귀 0", ok and not git_status("data/clean", "data/contract"),
           f"(종료코드, 결과) {out}; P4 {line!r}(BLOCKED 5는 외부 근거가 필요한 기존 항목, 추적 로그는 실행 전 바이트로 "
           f"되돌림); data/clean·data/contract 변경 없음")

    from scripts.security import check_secrets as S
    secrets = S.load_secret_values()
    targets = [J.CONTEXT_PATH, J.MANIFEST_PATH, J.DRAFT_PATH, J.FULL_PATH, *sorted((ROOT / "scripts/jsonld").glob("*.py")),
               *[ROOT / p for p in ("docs/structure_validation.md", "docs/data_audit/s3b_jsonld_report_2026-11-04.md",
                                    "logs/s3b_jsonld/jsonld_check.csv", "logs/s3b_jsonld/negative_cases.csv",
                                    "logs/s3b_jsonld/key_triples.txt") if (ROOT / p).exists()]]
    hits = [f"{p.relative_to(ROOT).as_posix()}: {what}" for p in targets for _, what in S.scan_bytes(p.read_bytes(), p.name, secrets)]
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
    tracked_env = [p for p in tracked if S.is_env_path(p)]  # 보안 훅과 같은 규칙(.env.example 견본은 허용)
    record("J22", "신규 비밀정보 노출 0", not hits and not tracked_env,
           f"S3-B 파일 {len(targets)}개에서 로컬 .env 값({len(secrets)}개 키)·키 형태 문자열 발견 {len(hits)} {hits[:3]}; "
           f"Git이 추적하는 .env 파일 {tracked_env}(보안 훅 규칙, 견본 .env.example 제외); 커밋 때 pre-commit 훅"
           f"(check_secrets.py)이 다시 막는다")


# ───────────────────────── J23 크기·시간·메모리, 판정 전체 펼침 비용 ─────────────────────────
PEAK = """
import ctypes, sys, time
from ctypes import wintypes
sys.path.insert(0, r"{root}")
t = time.perf_counter()
{body}
class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]
k32 = ctypes.WinDLL("kernel32")
k32.GetCurrentProcess.restype = wintypes.HANDLE
k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
m = PMC(); m.cb = ctypes.sizeof(PMC)
if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(m), m.cb):
    raise SystemExit("메모리 정보 조회 실패")
print(round(m.PeakWorkingSetSize / 2**20), round(time.perf_counter() - t, 1), N)
"""


def measure(body):
    if sys.platform != "win32":
        return None
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", PEAK.format(root=ROOT, body=body)], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    return tuple(float(x) for x in r.stdout.split()) if r.returncode == 0 else ("측정 실패", r.stderr[-200:])


def all_conditions_document(full: dict, d: dict) -> tuple:
    """관측 없는 판정 181,053건까지 장소마다 노드로 펼친 문서(비용 측정용, 저장하지 않음). (바이트, 노드 줄 목록, 늘어난 트리플)."""
    places = {p["place_id"]: p for p in d["places"]}
    explicit = {(a["place_id"], a["condition"]) for a in d["condition_assertions"] if int(a["observation_count"]) > 0}
    names = sorted(r["condition"] for r in d["condition_coverage"])
    lines, extra = [], 0
    for n in full["@graph"]:
        if n.get("@type") == "Place":
            p = places[n["identifier"]]
            src, sid = p["anchor_source_record_key"].split(":", 1)
            add = []
            for c in names:
                if C.is_applicable(c, src) and (p["place_id"], c) not in explicit:
                    a = C.resolve_condition([], C.NO_OBSERVATION_REASON[(C.condition_group(c), src)])
                    add.append({"@id": J.rel_iri("condition", source=src, source_id=sid, condition=c),
                                "@type": "ConditionAssertion", "conditionType": c, "conditionStatus": a["status"],
                                "reasonCode": a["reason"], "conflict": a["conflict"], "resolutionRule": a["resolution_rule"],
                                "observationCount": a["observation_count"]})
            extra += 8 * len(add)
            n = {**n, "hasCondition": sorted(n.get("hasCondition", []) + add, key=lambda x: x["conditionType"])}
        lines.append(json.dumps(n, ensure_ascii=False, separators=(",", ":")))
    return lines, extra


def wrap(lines) -> bytes:
    return ('{"@context":' + json.dumps(J.CONTEXT_REF) + ',"@graph":[\n' + ",\n".join(lines) + "\n]}\n").encode("utf-8")


def costs(d, docs, selection):
    sizes = {p.relative_to(ROOT).as_posix(): p.stat().st_size for p in (J.CONTEXT_PATH, J.MANIFEST_PATH, J.DRAFT_PATH, J.FULL_PATH)}
    build = measure("from scripts.contract import contract_data as CD\nfrom scripts.jsonld import build_jsonld as BJ\n"
                    "from scripts.xml import jdt_xml as X\nd = CD.load()\nsel = X.read_tables(X.parse(X.SAMPLE_XML))['selection']\n"
                    "N = len(BJ.build_all(d, sel))")
    parse = measure(f"from scripts.jsonld import jdt_jsonld as J\nN = len(J.to_graph(J.FULL_PATH, {BASE_A!r}))")
    lines, extra = all_conditions_document(docs["entities.json"], d)
    full_bytes = len(wrap(lines))
    total = expected_triples(d, {p["place_id"] for p in d["places"]}) + extra
    points = []
    with tempfile.TemporaryDirectory() as tmp:
        for stride in (20, 10):
            path = Path(tmp) / f"slice_{stride}.json"
            path.write_bytes(wrap(lines[::stride]))
            points.append(measure(f"from scripts.jsonld import jdt_jsonld as J\nN = len(J.to_graph(r'{path}', {BASE_A!r}))"))
    del lines
    gc.collect()
    est = check = None
    if all(isinstance(p, tuple) and len(p) == 3 and isinstance(p[0], float) for p in points):
        (m1, t1, n1), (m2, t2, n2) = points
        k_m, k_t = (m2 - m1) / (n2 - n1), (t2 - t1) / (n2 - n1)
        est = (round(m1 + k_m * (total - n1)), round(t1 + k_t * (total - n1)))
        if isinstance(parse, tuple) and len(parse) == 3 and isinstance(parse[0], float):
            check = (round(m1 + k_m * (parse[2] - n1)), round(t1 + k_t * (parse[2] - n1)))
    full = sizes["data/entities.json"]
    record("J23", "파일 크기·실행 시간·메모리·판정 전체 펼침 비용", full < 50 * 2**20,
           f"파일 크기(바이트) {sizes}; 생성(계약 적재 포함) (최대 작업 메모리 MB, 초, 출력 수) {build}; 전체 JSON-LD rdflib 해석 "
           f"(MB, 초, 트리플) {parse}; 관측 없는 판정 181,053건까지 노드로 펼친 경우(저장하지 않음): {full_bytes:,}바이트"
           f"(50MB {'초과' if full_bytes >= 50 * 2**20 else '이하'}), 트리플 {total:,}(+{extra:,}), 1/20·1/10 표본 해석 {points}로 "
           f"선형 추정한 전체 해석 (MB, 초) {est}(같은 식으로 지금 전체 문서를 추정하면 {check} — 위 실측과 비교)")


def write_logs():
    with open(LOG / "jsonld_check.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check_id", "item", "result", "detail"], lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(results, key=lambda r: r["check_id"]))
    with open(LOG / "negative_cases.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["case", "mutation", "expected", "caught_by", "first_problem", "result"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(cases)


def main():
    from scripts.jsonld.validate_mapping import main as mapping_check
    return mapping_check()


if __name__ == "__main__":
    sys.exit(main())
