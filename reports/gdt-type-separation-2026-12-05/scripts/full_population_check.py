"""그래프의 모든 트리플을 입력 파일에서 독립적으로 다시 만든 기대 집합과 1:1로 견준다.

기존 재감사는 '검사한 값 142,538건에서 불일치 0'이었다. 이 스크립트는 분모를 그래프 전체(모든 트리플)로 잡는다.
  - 생성기(scripts/jsonld/*.py, scripts/contract/*.py)를 불러 쓰지 않는다. IRI 규칙·자료형·선별 규칙을 여기서 다시 적었다.
  - 입력: data/contract/*.csv · data/clean/*.csv · data/filtered/gunsan/tourapi_gunsan.csv · data/metadata/*.csv
          · data/normalized/beopjeongdong_normalized.csv · 보조 원천 CSV 2개 · 매핑어휘표(클래스 매핑·신규정의 시트)
  - 판정: 그래프 트리플 ∈ 기대 → VERIFIED / 그래프에만 → UNEXPECTED / 기대에만 → MISSING
  - 기대 집합을 만드는 규칙마다 '무엇으로 확인한 것인지'(값·연결·구조)를 적어, 확인 수준을 구분한다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/full_population_check.py [--ttl 경로] [--tag 이름]
출력: evidence/source_coverage.csv · evidence/full_population_diff.csv · checks/full_population_check[_tag].json
종료 코드: UNEXPECTED 또는 MISSING이 있으면 1.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

import openpyxl
import rdflib
from rdflib import Literal, URIRef

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
B = "https://knowledgemap.kr/kogdt/"
V = B + "def/"
SC = "https://schema.org/"
PROV = "http://www.w3.org/ns/prov#"
DC = "http://purl.org/dc/terms/"
SKOS = "http://www.w3.org/2004/02/skos/core#"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
OWL = "http://www.w3.org/2002/07/owl#"
XSD = "http://www.w3.org/2001/XMLSchema#"
KOAD = "http://vocab.datahub.kr/def/administrative-division/"
TYPE = RDF + "type"
PFX = ((V, "kogdt:"), (SC, "schema:"), (PROV, "prov:"), (DC, "dcterms:"), (SKOS, "skos:"), (RDF, "rdf:"), (RDFS, "rdfs:"), (OWL, "owl:"),
       (XSD, "xsd:"), (KOAD, "koad:"), (B, ""))
CLEAN = {"tourapi": "tour_spots.csv", "accessibility": "accessibility.csv", "pettour": "pet_tour.csv", "foodservice": "foodservice.csv", "parking": "parking.csv"}
ENUMS = {"placeStatus", "crsStatus", "lifecycle", "adminLevel", "conditionType", "conditionStatus", "reasonCode", "qualifier", "conflict",
         "resolutionRule", "relationKind", "matchBasis", "confidenceGrade", "identityDecision", "decisionSource", "reviewState", "relationType", "relationStatus"}


def cur(x: str) -> str:
    for a, b in PFX:
        if x.startswith(a):
            return b + x[len(a):]
    return x


def rows(rel):
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def I(x):  # noqa: E743
    return ("I", x)


def L(text, dt="", lang=""):
    return ("L", str(text), dt, lang)


class Expect:
    def __init__(self):
        self.t = {}       # 트리플 → 규칙 ID
        self.rule = {}    # 규칙 ID → 설명
        self.dup = Counter()

    def define(self, rid, dataset, level, source, note):
        self.rule[rid] = {"rule_id": rid, "dataset": dataset, "level": level, "source": source, "note": note}

    def add(self, rid, s, p, o):
        k = (s, p, o)
        if k in self.t and self.t[k] != rid:
            self.dup[(self.t[k], rid)] += 1
            return
        self.t[k] = rid


def build_expected() -> Expect:
    E = Expect()
    D = E.define
    places = rows("data/contract/places.csv")
    links = rows("data/contract/place_source_links.csv")
    records = rows("data/contract/source_records.csv")
    asserts = rows("data/contract/condition_assertions.csv")
    obs = {o["observation_id"]: o for o in rows("data/contract/condition_observations.csv")}
    rels = rows("data/contract/spatial_relations.csv")
    cands = rows("data/contract/match_candidates.csv")
    clean = {s: {r["content_id"]: r for r in rows("data/clean/" + f)} for s, f in CLEAN.items()}
    tour_f = {r["source_id"]: r for r in rows("data/filtered/gunsan/tourapi_gunsan.csv")}
    k5 = rows("data/metadata/k5_category_skos_map.csv")
    wb = openpyxl.load_workbook(ROOT / "docs/data_design/GDT_매핑어휘표.xlsx", data_only=True, read_only=True)
    cls_map = {str(r[0]).split(":", 1)[1]: str(r[4]).split(":", 1)[1] for r in wb["클래스 매핑"].iter_rows(min_row=3, max_row=14, values_only=True)
               if r[0] and str(r[0]).startswith("kogdt:")}
    # 2026-12-05 분리: 'schema:Place 하위' 열(K)이 N인 분류(행사·여행코스)의 장소 노드는 schema:Place만 갖는다.
    # 생성기는 '등급 코드' 열(H)의 NOT_PLACE로 고른다. 여기서는 일부러 다른 열로 고른다.
    not_place = {str(r[0]).split(":", 1)[1] for r in wb["클래스 매핑"].iter_rows(min_row=3, max_row=14, values_only=True)
                 if r[0] and str(r[0]).startswith("kogdt:") and r[10] == "N"}

    def enum(term, val):
        iri = B + "concept/" + term + "/" + quote(str(val), safe="")
        E.add("ENUM", iri, TYPE, I(SKOS + "Concept"))
        E.add("ENUM", iri, SKOS + "notation", L(val))
        return I(iri)

    def rec_iri(key):
        s, i = key.split(":", 1)
        return f"{B}source/{s}/{i}"

    def art(path):
        a = B + "artifact/" + quote(path, safe="/")
        E.add("ARTIFACT", a, TYPE, I(PROV + "Entity"))
        E.add("ARTIFACT", a, DC + "identifier", L(path))
        return I(a)

    D("ENUM", "공통", "구조", "(값을 쓰는 진술에서 파생)", "열거 값 개념: 쓰인 값마다 skos:Concept + skos:notation. 표기(prefLabel)는 원천이 없다")
    D("ARTIFACT", "공통", "구조", "계약 clean_file·source_file 경로", "정제 파일·후보 파일을 가리키는 prov:Entity")
    C = "data/contract/"
    D("PLACE-TYPE", "핵심 장소", "값", C + "places.csv k5_skos_concept_id + 어휘표 클래스 매핑", "kogdt:Place + 분류에 대응하는 schema 클래스")
    D("PLACE-ID", "핵심 장소", "값", C + "places.csv place_id", "dcterms:identifier")
    D("PLACE-NAME", "핵심 장소", "값", C + "places.csv name", "schema:name @ko")
    D("PLACE-STATUS", "핵심 장소", "값", C + "places.csv place_status", "kogdt:placeStatus")
    D("PLACE-CAT", "핵심 장소", "값", C + "places.csv k5_skos_concept_id", "kogdt:category")
    D("PLACE-ADMIN", "핵심 장소", "값", C + "places.csv area_code", "kogdt:inAdminArea")
    D("PLACE-ADDR", "핵심 장소", "값", C + "places.csv addr", "schema:address → 주소 노드(유형 + schema:name @ko)")
    D("PLACE-GEO", "핵심 장소", "값", C + "places.csv lat·lng", "schema:latitude·longitude xsd:decimal(글자 그대로)")
    D("PLACE-CRS", "핵심 장소", "값", C + "places.csv k2_crs_status", "kogdt:crsStatus(좌표 있을 때만)")
    D("PLACE-ANCHOR", "핵심 장소", "연결", C + "places.csv anchor_source_record_key", "kogdt:anchorSourceRecord + prov:wasDerivedFrom")
    D("PLACE-LINK", "핵심 장소", "연결", C + "place_source_links.csv", "kogdt:hasSourceRecord(연결 행마다)")
    D("COND", "조건 판정", "값", C + "condition_assertions.csv(관측 1건 이상) + condition_observations.csv", "판정 노드와 그 9개 속성, 장소 → 판정 연결")
    D("TOUR-TEL", "TourAPI", "값", "data/clean/tour_spots.csv tel", "schema:telephone(값 있는 곳만)")
    D("TOUR-ZIP", "TourAPI", "값", "data/filtered/gunsan/tourapi_gunsan.csv zipcode", "주소 노드의 schema:postalCode")
    D("PARK-CAP", "주차장", "값", "data/clean/parking.csv capacity", "schema:additionalProperty → PropertyValue(주차구획수)")
    D("PARK-FEE", "주차장", "값", "data/clean/parking.csv fee_type", "schema:isAccessibleForFree(무료=true, 유료=false)")
    D("PARK-DIS", "주차장", "값", "data/clean/parking.csv disabled_parking", "schema:amenityFeature → LocationFeatureSpecification(장애인전용주차구역 Y/N)")
    D("PARK-REFDATE", "주차장", "값", "data/clean/parking.csv k4_data_ref_date_iso", "데이터셋 dcterms:modified(유일 값)")
    D("PET-FEATURE", "반려동물", "값", C + "condition_assertions.csv(PET_ACCOMPANY, MET) qualifier", "어휘표 31번: MET 판정만 schema:amenityFeature로 파생")
    D("REC", "원천 레코드", "값", C + "source_records.csv", "유형·식별자·이름·sourceId·sourceNaturalId·lifecycle·cleanRowId·cleanRowSha1·정제 파일·데이터셋")
    D("REC-DATES", "원천 레코드", "값", "data/clean/tour_spots.csv·accessibility.csv k4_created_iso·k4_modified_iso", "dcterms:created·modified xsd:dateTime")
    D("REC-LICENSE", "식품접객업", "값", "data/clean/foodservice.csv k4_license_date_iso·license_no", "kogdt:licenseDate + schema:identifier → PropertyValue(LCNS_NO)")
    D("REC-PETDESC", "반려동물", "값", "data/clean/pet_tour.csv acmpy_psbl_cpam·acmpy_need_mtr·etc_acmpy_info", "schema:description @ko(값 있는 곳만)")
    D("REL", "근접 주차 후보", "값", C + "spatial_relations.csv", "관계 노드 13개 속성 + 활동 노드")
    D("CAND", "동일성 후보", "값", C + "match_candidates.csv", "후보 노드 13개 속성")
    D("ADMIN", "행정구역", "값", "data/normalized/beopjeongdong_normalized.csv", "군산시 법정동 전체 + 장소가 가리키는 코드 + 상위")
    D("CONCEPT", "분류 개념", "값", "data/metadata/k5_category_skos_map.csv", "개념·코드(notation)·이름·상위")
    D("DATASET", "데이터셋", "값", "data/metadata/datasets.csv", "식별자·이름·제공 기관·URL")
    D("BF", "무장애 음식점(보조)", "값", "data/disabled_restaurant_gunsan.csv", "선별 129곳의 장소·주소 노드·원천 레코드·분류 개념·데이터셋")
    D("FEST", "축제(보조)", "값", "data/festivals/gunsan_festivals.csv id·name·content_id", "이벤트 노드 4개(유형·식별자·이름·출처)")
    D("EVENT-LOC", "TourAPI 행사", "값", "data/clean/tour_spots.csv contenttypeid=15 + data/festivals/gunsan_festivals.csv content_id", "행사 → schema:location → 같은 레코드의 장소 노드")
    D("TRIP", "TourAPI 여행코스", "값", "data/clean/tour_spots.csv contenttypeid=25 의 content_id·name", "여행코스 개체(유형·식별자·이름·출처·공간 참조)")
    D("ONT", "어휘 정의", "값", "매핑어휘표 ‘신규정의(kogdt)’ 시트", "용어 유형 선언 + 상위 선언")

    pmap = {p["place_id"]: p for p in places}

    def place_iri(pid):
        s, i = pmap[pid]["anchor_source_record_key"].split(":", 1)
        return f"{B}place/{s}/{i}"

    link_by = defaultdict(list)
    for l in links:
        link_by[l["place_id"]].append(l)
    for p in places:
        src, sid = p["anchor_source_record_key"].split(":", 1)
        s = f"{B}place/{src}/{sid}"
        concept = p["k5_skos_concept_id"].split(":", 1)[1]
        E.add("PLACE-TYPE", s, TYPE, I(V + "Place"))
        E.add("PLACE-TYPE", s, TYPE, I(SC + ("Place" if concept in not_place else cls_map[concept])))
        E.add("PLACE-ID", s, DC + "identifier", L(p["place_id"]))
        E.add("PLACE-NAME", s, SC + "name", L(p["name"], lang="ko"))
        E.add("PLACE-STATUS", s, V + "placeStatus", enum("placeStatus", p["place_status"]))
        E.add("PLACE-CAT", s, V + "category", I(V + concept))
        if p["area_code"]:
            E.add("PLACE-ADMIN", s, V + "inAdminArea", I(B + "admin/" + p["area_code"]))
        if p["addr"]:
            a = s + "/address"
            E.add("PLACE-ADDR", s, SC + "address", I(a))
            E.add("PLACE-ADDR", a, TYPE, I(SC + "PostalAddress"))
            E.add("PLACE-ADDR", a, SC + "name", L(p["addr"], lang="ko"))
        if p["lat"]:
            E.add("PLACE-GEO", s, SC + "latitude", L(p["lat"], XSD + "decimal"))
            E.add("PLACE-GEO", s, SC + "longitude", L(p["lng"], XSD + "decimal"))
        if p["k2_crs_status"]:
            E.add("PLACE-CRS", s, V + "crsStatus", enum("crsStatus", p["k2_crs_status"]))
        anchor = rec_iri(p["anchor_source_record_key"])
        E.add("PLACE-ANCHOR", s, V + "anchorSourceRecord", I(anchor))
        E.add("PLACE-ANCHOR", s, PROV + "wasDerivedFrom", I(anchor))
        for l in link_by[p["place_id"]]:
            E.add("PLACE-LINK", s, V + "hasSourceRecord", I(rec_iri(l["source_record_key"])))
        row = clean[src][sid]
        if src == "tourapi":
            if row.get("tel"):
                E.add("TOUR-TEL", s, SC + "telephone", L(row["tel"]))
            z = tour_f[sid].get("zipcode")
            if z and p["addr"]:
                E.add("TOUR-ZIP", s + "/address", SC + "postalCode", L(z))
        if src == "parking":
            if row.get("capacity", "").isdigit():
                n = s + "/property/capacity"
                E.add("PARK-CAP", s, SC + "additionalProperty", I(n))
                E.add("PARK-CAP", n, TYPE, I(SC + "PropertyValue"))
                E.add("PARK-CAP", n, SC + "name", L("주차구획수", lang="ko"))
                E.add("PARK-CAP", n, SC + "value", L(row["capacity"], XSD + "nonNegativeInteger"))
            if row.get("fee_type") in ("무료", "유료"):
                E.add("PARK-FEE", s, SC + "isAccessibleForFree", L("true" if row["fee_type"] == "무료" else "false", XSD + "boolean"))
            if row.get("disabled_parking") in ("Y", "N"):
                n = s + "/feature/disabled-parking"
                E.add("PARK-DIS", s, SC + "amenityFeature", I(n))
                E.add("PARK-DIS", n, TYPE, I(SC + "LocationFeatureSpecification"))
                E.add("PARK-DIS", n, SC + "name", L("장애인전용주차구역", lang="ko"))
                E.add("PARK-DIS", n, SC + "value", L("true" if row["disabled_parking"] == "Y" else "false", XSD + "boolean"))
    ref = {r["k4_data_ref_date_iso"] for r in clean["parking"].values() if r.get("k4_data_ref_date_iso")}
    if len(ref) == 1:
        E.add("PARK-REFDATE", B + "dataset/PARKING-GUNSAN-20260417", DC + "modified", L(next(iter(ref)), XSD + "date"))

    # 조건 판정: 관측이 1건 이상인 판정만 노드가 된다
    for a in asserts:
        if int(a["observation_count"]) == 0:
            continue
        ps = place_iri(a["place_id"])
        n = ps + "/condition/" + a["condition"]
        E.add("COND", ps, V + "hasCondition", I(n))
        E.add("COND", n, TYPE, I(V + "ConditionAssertion"))
        E.add("COND", n, V + "conditionType", enum("conditionType", a["condition"]))
        E.add("COND", n, V + "conditionStatus", enum("conditionStatus", a["status"]))
        E.add("COND", n, V + "reasonCode", enum("reasonCode", a["reason"]))
        if a["qualifier"]:
            E.add("COND", n, V + "qualifier", enum("qualifier", a["qualifier"]))
        E.add("COND", n, V + "conflict", enum("conflict", a["conflict"]))
        E.add("COND", n, V + "resolutionRule", enum("resolutionRule", a["resolution_rule"]))
        ids = a["observation_ids"].split(";")
        E.add("COND", n, V + "observationCount", L(str(len(ids)), XSD + "integer"))
        for i in ids:
            E.add("COND", n, V + "observationId", L(i))
            E.add("COND", n, PROV + "wasDerivedFrom", I(rec_iri(obs[i]["source_record_key"])))
        # 어휘표 31번(PetTour acmpyTypeCd): MET 판정만 편의 특성으로 파생. 범위(전구역/일부구역)는 판정의 qualifier 그대로.
        if a["condition"] == "PET_ACCOMPANY" and a["status"] == "MET":
            scope = {"ALL_AREAS": "전구역", "PARTIAL_AREAS": "일부구역"}[a["qualifier"]]
            fn = ps + "/feature/pet-accompany"
            E.add("PET-FEATURE", ps, SC + "amenityFeature", I(fn))
            E.add("PET-FEATURE", fn, TYPE, I(SC + "LocationFeatureSpecification"))
            E.add("PET-FEATURE", fn, SC + "name", L(f"반려동물 동반 가능({scope})", lang="ko"))
            E.add("PET-FEATURE", fn, SC + "value", L("true", XSD + "boolean"))
            E.add("PET-FEATURE", fn, PROV + "wasDerivedFrom", I(n))

    for r in records:
        s = rec_iri(r["source_record_key"])
        src, sid = r["source"], r["source_id"]
        E.add("REC", s, TYPE, I(V + "SourceRecord"))
        E.add("REC", s, DC + "identifier", L(r["source_record_key"]))
        if r["name"]:
            E.add("REC", s, SC + "name", L(r["name"], lang="ko"))
        E.add("REC", s, V + "sourceId", L(sid))
        if r["source_natural_id"]:
            E.add("REC", s, V + "sourceNaturalId", L(r["source_natural_id"]))
        E.add("REC", s, V + "lifecycle", enum("lifecycle", r["lifecycle"]))
        E.add("REC", s, V + "cleanRowId", L(r["clean_row_id"]))
        E.add("REC", s, V + "cleanRowSha1", L(r["clean_row_sha1"]))
        E.add("REC", s, PROV + "wasDerivedFrom", art(r["clean_file"]))
        E.add("REC", s, DC + "isPartOf", I(B + "dataset/" + r["dataset_id"]))
        row = clean[src][sid]
        if src in ("tourapi", "accessibility"):
            for col, pred in (("k4_created_iso", "created"), ("k4_modified_iso", "modified")):
                if row.get(col):
                    E.add("REC-DATES", s, DC + pred, L(row[col], XSD + "dateTime"))
        if src == "foodservice":
            if row.get("k4_license_date_iso"):
                E.add("REC-LICENSE", s, V + "licenseDate", L(row["k4_license_date_iso"], XSD + "date"))
            if row.get("license_no"):
                n = s + "/identifier/LCNS_NO"
                E.add("REC-LICENSE", s, SC + "identifier", I(n))
                E.add("REC-LICENSE", n, TYPE, I(SC + "PropertyValue"))
                E.add("REC-LICENSE", n, SC + "propertyID", L("LCNS_NO"))
                E.add("REC-LICENSE", n, SC + "value", L(row["license_no"]))
        if src == "pettour":
            d = [row.get(k, "") for k in ("acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info")]
            if any(d):
                E.add("REC-PETDESC", s, SC + "description", L("\n".join(x for x in d if x), lang="ko"))

    act = B + "activity/spatial-nearby-parking"
    for r in rels:
        s = B + "relation/" + r["relation_id"]
        E.add("REL", s, TYPE, I(V + "SpatialRelation"))
        E.add("REL", s, DC + "identifier", L(r["relation_id"]))
        for term, col in (("relationKind", "relation_kind"), ("relationType", "relation_type"), ("relationStatus", "relation_status"), ("crsStatus", "crs_status")):
            E.add("REL", s, V + term, enum(term, r[col]))
        E.add("REL", s, V + "relationSubject", I(place_iri(r["subject_place_id"])))
        E.add("REL", s, V + "relationObject", I(place_iri(r["object_place_id"])))
        E.add("REL", s, V + "distanceM", L(r["distance_m"], XSD + "decimal"))
        E.add("REL", s, V + "rank", L(r["rank"], XSD + "integer"))
        E.add("REL", s, V + "radiusM", L(r["radius_m"], XSD + "integer"))
        E.add("REL", s, V + "evidence", L(r["evidence"], lang="ko"))
        E.add("REL", s, PROV + "wasGeneratedBy", I(act))
        for pid in (r["subject_place_id"], r["object_place_id"]):
            E.add("REL", s, PROV + "wasDerivedFrom", I(rec_iri(pmap[pid]["anchor_source_record_key"])))
    keys = {(r["distance_method"], r["producer"], r["source_file"]) for r in rels}
    if len(keys) == 1:
        m, producer, sf = next(iter(keys))
        E.add("REL", act, TYPE, I(PROV + "Activity"))
        E.add("REL", act, V + "distanceMethod", L(m, lang="ko"))
        E.add("REL", act, DC + "identifier", L(producer))
        E.add("REL", act, PROV + "used", art(sf))

    for c in cands:
        s = B + "candidate/" + c["candidate_id"]
        l, r_ = rec_iri(c["left_record"]), rec_iri(c["right_record"])
        E.add("CAND", s, TYPE, I(V + "MatchCandidate"))
        E.add("CAND", s, DC + "identifier", L(c["candidate_id"]))
        for term, col in (("relationKind", "relation_kind"), ("matchBasis", "basis"), ("confidenceGrade", "confidence_grade"), ("identityDecision", "identity_decision"),
                          ("decisionSource", "decision_source"), ("reviewState", "review_state")):
            E.add("CAND", s, V + term, enum(term, c[col]))
        E.add("CAND", s, V + "candidateLeft", I(l))
        E.add("CAND", s, V + "candidateRight", I(r_))
        E.add("CAND", s, V + "ambiguous", L("true" if c["ambiguous"] == "Y" else "false", XSD + "boolean"))
        for term, col in (("distanceM", "distance_m"), ("nameSimilarity", "name_similarity"), ("addressSimilarity", "address_similarity")):
            if c[col]:
                E.add("CAND", s, V + term, L(c[col], XSD + "decimal"))
        E.add("CAND", s, PROV + "wasDerivedFrom", I(l))
        E.add("CAND", s, PROV + "wasDerivedFrom", I(r_))

    legal = {r["beopjeong_code"]: r for r in rows("data/normalized/beopjeongdong_normalized.csv")}
    want = {p["area_code"] for p in places if p["area_code"]} | {c for c in legal if c.startswith("52130")}
    for c in list(want):
        par = legal.get(c, {}).get("parent_code", "")
        while par and par in legal and par not in want:
            want.add(par)
            par = legal[par].get("parent_code", "")
    for c in sorted(want):
        r = legal[c]
        s = B + "admin/" + c
        lv = r["level"]
        E.add("ADMIN", s, TYPE, I(V + "AdminArea"))
        E.add("ADMIN", s, TYPE, I(KOAD + "SpecialSelfGoverningProvince" if lv == "sido" else KOAD + "City" if lv == "sigungu" else V + "LegalDong"))
        E.add("ADMIN", s, DC + "identifier", L(c))
        E.add("ADMIN", s, V + "adminLevel", enum("adminLevel", lv))
        E.add("ADMIN", s, SC + "name", L(r["full_name"], lang="ko"))
        if r.get("created_date"):
            E.add("ADMIN", s, DC + "created", L(r["created_date"], XSD + "date"))
        if r.get("parent_code") in legal:
            E.add("ADMIN", s, SC + "containedInPlace", I(B + "admin/" + r["parent_code"]))
            if lv == "sigungu":
                E.add("ADMIN", s, KOAD + "isCityOf", I(B + "admin/" + r["parent_code"]))

    for r in k5:
        name = r["skos_concept_id"].split(":", 1)[1]
        s = V + name
        E.add("CONCEPT", s, TYPE, I(SKOS + "Concept"))
        E.add("CONCEPT", s, SKOS + "notation", L(r["skos_concept_id"]))
        E.add("CONCEPT", s, SKOS + "prefLabel", L(r["skos_label_ko"], lang="ko"))
        if r.get("parent_concept"):
            par = V + r["parent_concept"].split(":", 1)[1]
            if par != s:
                E.add("CONCEPT", s, SKOS + "broader", I(par))
                E.add("CONCEPT", par, TYPE, I(SKOS + "Concept"))
                E.add("CONCEPT", par, SKOS + "notation", L(r["parent_concept"]))

    for r in rows("data/metadata/datasets.csv"):
        s = B + "dataset/" + r["dataset_id"]
        org = B + "organization/" + hashlib.sha256(r["provider"].encode()).hexdigest()[:16]
        E.add("DATASET", s, TYPE, I(SC + "Dataset"))
        E.add("DATASET", s, DC + "identifier", L(r["dataset_id"]))
        E.add("DATASET", s, SC + "name", L(r["title"], lang="ko"))
        E.add("DATASET", s, SC + "publisher", I(org))
        if re.fullmatch(r"https?://[^\s]+", r.get("portal_url", "")):
            E.add("DATASET", s, SC + "url", L(r["portal_url"], XSD + "anyURI"))
        E.add("DATASET", org, TYPE, I(SC + "Organization"))
        E.add("DATASET", org, SC + "name", L(r["provider"], lang="ko"))

    # 보조 원천: 무장애 음식점. 선별 규칙을 여기서 다시 적는다(영업 상태·이름 패턴·군산 사각형).
    junk = re.compile(r"(근린생활|근,생|약품|약국|의원|병원|^GS25|^CU|세븐일레븐|이마트24|미니스톱|빌딩|일반음식점|휴게음식점|소매점|상가|^\d+$)")
    false_words = {"n", "no", "false", "f", "0", "x", "없음", "불가", "불가능", "무", "아니오", "미설치", "미보유", "해당없음"}
    neg = re.compile(r"(없음|없다|없습니다|불가|미설치|미비|어려움|곤란|안\s*됨|해당\s*없음)")
    ds = B + "dataset/BARRIERFREE-GUNSAN"
    E.add("BF", ds, TYPE, I(SC + "Dataset"))
    E.add("BF", ds, DC + "identifier", L("BARRIERFREE-GUNSAN"))
    E.add("BF", ds, SC + "name", L("원격 main 제공 무장애 음식점 자료", lang="ko"))
    rob = V + "rest_or_bakery"
    crs_u = I(B + "concept/crsStatus/assumed_wgs84_unverified")
    for r in rows("data/disabled_restaurant_gunsan.csv"):
        st, name = (r.get("salStaNm") or "").strip(), (r.get("faclNm") or "").strip()
        try:
            lat, lng = float(r["faclLat"]), float(r["faclLng"])
        except (TypeError, ValueError):
            continue
        closed = "폐업" in st or st.lower() in false_words or (st.lower() not in {"영업"} and bool(neg.search(st)))
        if closed or not name or junk.search(name) or not (35.60 <= lat <= 36.10 and 126.10 <= lng <= 126.95):
            continue
        sid = r["faclInfId"].strip()
        p, sr = f"{B}place/barrierfree/{sid}", f"{B}source/barrierfree/{sid}"
        ft = (r.get("faclTyCd") or "").strip()
        E.add("BF", p, TYPE, I(V + "Place"))
        E.add("BF", p, TYPE, I(SC + "FoodEstablishment"))
        E.add("BF", p, DC + "identifier", L("P-barrierfree-" + sid))
        if ft == "일반음식점":
            E.add("BF", p, V + "category", I(V + "food"))
        elif ft in ("휴게음식점·제과점", "휴게음식점·제과점 등"):
            E.add("BF", p, V + "category", I(rob))
            E.add("BF", rob, TYPE, I(SKOS + "Concept"))
            E.add("BF", rob, SKOS + "notation", L("휴게음식점·제과점"))
            E.add("BF", rob, SKOS + "prefLabel", L("휴게음식점·제과점", lang="ko"))
            E.add("BF", rob, SKOS + "broader", I(V + "food"))
            if ft != "휴게음식점·제과점":
                E.add("BF", rob, SKOS + "hiddenLabel", L(ft, lang="ko"))
        E.add("BF", p, SC + "name", L(r["faclNm"], lang="ko"))
        if r.get("lcMnad"):
            E.add("BF", p, SC + "address", I(p + "/address"))
            E.add("BF", p + "/address", TYPE, I(SC + "PostalAddress"))
            E.add("BF", p + "/address", SC + "name", L(r["lcMnad"], lang="ko"))
        E.add("BF", p, SC + "latitude", L(str(lat), XSD + "decimal"))
        E.add("BF", p, SC + "longitude", L(str(lng), XSD + "decimal"))
        E.add("BF", p, V + "crsStatus", crs_u)
        for pred in (V + "anchorSourceRecord", V + "hasSourceRecord", PROV + "wasDerivedFrom"):
            E.add("BF", p, pred, I(sr))
        E.add("BF", sr, TYPE, I(V + "SourceRecord"))
        E.add("BF", sr, V + "sourceId", L(sid))
        E.add("BF", sr, DC + "identifier", L("barrierfree:" + sid))
        E.add("BF", sr, DC + "isPartOf", I(ds))

    for r in rows("data/festivals/gunsan_festivals.csv"):
        s = B + "event/" + quote(r["id"], safe="")
        E.add("FEST", s, TYPE, I(SC + "Event"))
        E.add("FEST", s, DC + "identifier", L(r["id"]))
        E.add("FEST", s, SC + "name", L(r["name"], lang="ko"))
        E.add("FEST", s, PROV + "wasDerivedFrom", I(f"{B}source/tourapi/{r['content_id']}"))

    # 행사·여행코스 분리(2026-12-05). 대상은 분류 개념이 아니라 TourAPI 정제본의 contenttypeid(15 행사, 25 여행코스)로 고른다.
    tour_rows = rows("data/clean/tour_spots.csv")
    fest_by_cid = {r["content_id"]: r["id"] for r in rows("data/festivals/gunsan_festivals.csv")}
    for r in tour_rows:
        cid = r["content_id"]
        if r["contenttypeid"] == "15":
            # 행사 개체가 없으면 기대 트리플의 주어가 그래프에 없는 IRI가 되어 '기대에만 있음'으로 드러난다
            E.add("EVENT-LOC", B + "event/" + quote(fest_by_cid.get(cid, "MISSING-" + cid), safe=""), SC + "location", I(f"{B}place/tourapi/{cid}"))
        elif r["contenttypeid"] == "25":
            t = f"{B}trip/tourapi/{cid}"
            E.add("TRIP", t, TYPE, I(SC + "TouristTrip"))
            E.add("TRIP", t, DC + "identifier", L(cid))
            E.add("TRIP", t, SC + "name", L(r["name"], lang="ko"))
            E.add("TRIP", t, PROV + "wasDerivedFrom", I(f"{B}source/tourapi/{cid}"))
            E.add("TRIP", t, DC + "spatial", I(f"{B}place/tourapi/{cid}"))

    # 어휘 정의: 신규정의 시트의 용어마다 유형 선언, '선언 관계'가 rdfs:subClassOf·rdfs:subPropertyOf면 상위 선언
    for r in wb["신규정의(kogdt)"].iter_rows(min_row=2, values_only=True):
        if not isinstance(r[0], str) or not r[0].startswith("kogdt:"):
            continue
        s = V + r[0].split(":", 1)[1]
        E.add("ONT", s, TYPE, I(RDFS + "Class" if r[2] == "클래스" else RDF + "Property"))
        if r[3] == "Object Property":
            E.add("ONT", s, TYPE, I(OWL + "ObjectProperty"))
        elif r[3] == "Datatype Property":
            E.add("ONT", s, TYPE, I(OWL + "DatatypeProperty"))
        if r[12] in ("rdfs:subClassOf", "rdfs:subPropertyOf") and isinstance(r[11], str) and r[11].startswith("http"):
            E.add("ONT", s, RDFS + r[12].split(":")[1], I(r[11].strip()))
    return E


def main() -> int:
    t0 = time.time()
    ttl = ROOT / (sys.argv[sys.argv.index("--ttl") + 1] if "--ttl" in sys.argv else "data/rdf/gdt.ttl")
    tag = "_" + sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else ""
    (OUT / "evidence").mkdir(exist_ok=True)
    (OUT / "checks").mkdir(exist_ok=True)
    E = build_expected()
    g = rdflib.Graph()
    g.parse(ttl, format="turtle")
    G = set()
    for s, p, o in g:
        if isinstance(o, Literal):
            ok = ("L", str(o), str(o.datatype) if o.datatype else "", o.language or "")
        elif isinstance(o, URIRef):
            ok = ("I", str(o))
        else:
            ok = ("B", str(o))
        G.add((str(s), str(p), ok))
    bnodes = sum(1 for s, p, o in G if o[0] == "B" or s.startswith("_:") or not s.startswith("http"))

    def kind(s):
        x = s[len(B):] if s.startswith(B) else s
        a = x.split("/")
        if a[0] in ("place", "source") and len(a) > 3:
            return f"{a[0]}/{a[1]}/…/{a[3]}"
        if a[0] in ("place", "source") and len(a) > 1:
            return f"{a[0]}/{a[1]}"
        return a[0]

    def oform(o):
        return "IRI" if o[0] == "I" else ("@" + o[3] if o[3] else (cur(o[2]) if o[2] else "문자열"))

    ver = Counter()      # (kind, pred, oform, rule) → n
    unexpected, missing = [], []
    for t in G:
        r = E.t.get(t)
        if r:
            ver[(kind(t[0]), cur(t[1]), oform(t[2]), r)] += 1
        else:
            unexpected.append(t)
    for t, r in E.t.items():
        if t not in G:
            missing.append((t, r))
    pat_total = Counter((kind(s), cur(p), oform(o)) for s, p, o in G)
    pat_unexp = Counter((kind(s), cur(p), oform(o)) for s, p, o in unexpected)
    pat_miss = Counter((kind(t[0]), cur(t[1]), oform(t[2]), r) for t, r in missing)

    cov = []
    for (k, p, of), n in sorted(pat_total.items()):
        rules = sorted({r for (k2, p2, of2, r), c in ver.items() if (k2, p2, of2) == (k, p, of)})
        v = sum(c for (k2, p2, of2, r), c in ver.items() if (k2, p2, of2) == (k, p, of))
        rr = [E.rule[r] for r in rules]
        cov.append({"subject_pattern": k, "predicate": p, "object_form": of, "graph_triples": n, "verified": v, "unexpected": pat_unexp.get((k, p, of), 0),
                    "rules": " ".join(rules), "dataset": "; ".join(sorted({x["dataset"] for x in rr})), "verification_level": "; ".join(sorted({x["level"] for x in rr})) or "규칙 없음",
                    "source_of_expected_value": "; ".join(sorted({x["source"] for x in rr})), "note": "; ".join(x["note"] for x in rr)})
    with open(OUT / f"evidence/source_coverage{tag}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(cov)
    with open(OUT / f"evidence/full_population_diff{tag}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["kind", "rule", "subject", "predicate", "object", "datatype_or_lang"])
        for s, p, o in sorted(unexpected)[:5000]:
            w.writerow(["UNEXPECTED(그래프에만)", "", cur(s), cur(p), o[1], oform(o)])
        for (s, p, o), r in sorted(missing)[:5000]:
            w.writerow(["MISSING(기대에만)", r, cur(s), cur(p), o[1], oform(o)])
        if not unexpected and not missing:
            w.writerow(["(차이 없음)", "", "", "", "", ""])
    by_rule = Counter()
    for (_, _, _, r), c in ver.items():
        by_rule[r] += c
    by_level = Counter()
    for r, c in by_rule.items():
        by_level[E.rule[r]["level"]] += c
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "graph": (ttl.relative_to(ROOT).as_posix() if ttl.is_relative_to(ROOT) else "(저장소 밖 임시 빌드)/" + ttl.name), "graph_sha256": hashlib.sha256(ttl.read_bytes()).hexdigest(),
           "graph_triples": len(G), "blank_node_triples": bnodes, "expected_triples": len(E.t), "verified": len(G) - len(unexpected), "unexpected_in_graph": len(unexpected),
           "missing_from_graph": len(missing), "patterns": len(pat_total), "verified_by_level": dict(by_level), "verified_by_rule": dict(sorted(by_rule.items())),
           "missing_by_pattern": [{"pattern": " | ".join(k[:3]), "rule": k[3], "n": n} for k, n in pat_miss.most_common(40)],
           "unexpected_by_pattern": [{"pattern": " | ".join(k), "n": n} for k, n in pat_unexp.most_common(40)],
           "expected_rule_overlaps": {f"{a}/{b}": n for (a, b), n in E.dup.items()}, "rules": list(E.rule.values()), "seconds": round(time.time() - t0, 1)}
    (OUT / f"checks/full_population_check{tag}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"그래프 {len(G):,} · 기대 {len(E.t):,} · 일치 {doc['verified']:,} · 그래프에만 {len(unexpected):,} · 기대에만 {len(missing):,} · 패턴 {len(pat_total)} · {doc['seconds']}초")
    print("  확인 수준:", dict(by_level))
    for x in doc["unexpected_by_pattern"][:15]:
        print("  그래프에만:", x["n"], x["pattern"])
    for x in doc["missing_by_pattern"][:15]:
        print("  기대에만:", x["n"], x["pattern"], x["rule"])
    return 1 if unexpected or missing else 0


if __name__ == "__main__":
    sys.exit(main())
