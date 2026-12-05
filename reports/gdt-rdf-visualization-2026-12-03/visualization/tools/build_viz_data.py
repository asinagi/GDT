"""GDT 매핑 보기 확장(다중 뷰) 데이터 빌더.

읽기 전용이다. 저장소의 원천·정제·계약·JSON-LD·매핑어휘표 파일을 읽어
docs/data_design/GDT_매핑_보기_assets/data/ 아래에 화면용 요약 JS 파일만 쓴다.
어떤 입력 파일도 수정하지 않으며, 동일 장소를 병합하거나 owl:sameAs를 만들지 않는다.

실행(저장소 루트):
    py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[4]
REPORT_DIR = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/data_design/GDT_매핑_보기_assets/data"
N_SHARDS = 128
KST = timezone(timedelta(hours=9))
SCHEMA_VERSION = "gdtv-1"

P = {  # 입력 파일(저장소 상대 경로)
    "jsonld": "data/entities.json",
    "ttl": "data/rdf/gdt.ttl",
    "graph_manifest": "data/export/graph/manifest.json",
    "validation": "logs/rdf_migration/validation.json",
    "sample_jsonld": "docs/data_design/GDT_매핑_JSON-LD_표본.jsonld",
    "workbook": "docs/data_design/GDT_매핑어휘표.xlsx",
    "clean_tourapi": "data/clean/tour_spots.csv",
    "clean_accessibility": "data/clean/accessibility.csv",
    "clean_foodservice": "data/clean/foodservice.csv",
    "clean_parking": "data/clean/parking.csv",
    "clean_pettour": "data/clean/pet_tour.csv",
    "places": "data/contract/places.csv",
    "source_records": "data/contract/source_records.csv",
    "place_source_links": "data/contract/place_source_links.csv",
    "match_candidates": "data/contract/match_candidates.csv",
    "match_evaluations": "data/contract/match_evaluations.csv",
    "match_reviews": "data/contract/match_reviews.csv",
    "raw_foodservice": "data/raw/foodservice/foodservice_gunsan_raw.csv",
    "raw_tourapi": "data/filtered/gunsan/tourapi_gunsan_source_items.json",
    "filtered_tourapi": "data/filtered/gunsan/tourapi_gunsan.csv",
    "raw_accessibility": "data/raw/accessibility/accessibility_list.json",
    "raw_pettour": "data/raw/tourapi/pet/pet_tour_gunsan_raw.json",
    "raw_parking": "data/normalized/parking_gunsan_normalized.csv",
    "raw_barrierfree": "data/disabled_restaurant_gunsan.csv",
    "k5_map": "data/metadata/k5_category_skos_map.csv",
    "filter_manifest": "data/filtered/gunsan/filter_manifest.json",
    "clean_log": "logs/wk05_clean_log.csv",
    "festivals": "data/festivals/gunsan_festivals.csv",
    "audit_kg": "audit/03_rdf_knowledge_graph_audit.md",
}
# 화면·데이터에 넣지 않는 개인정보성 원천 컬럼(매핑어휘표 '제외' 행)
PRIVATE_RAW_COLUMNS = {"PRSDNT_NM", "TELNO"}

SRC_BIT = {"tourapi": 1, "accessibility": 2, "pettour": 4, "foodservice": 8, "parking": 16, "barrierfree": 32}
SRC_LABEL = {"tourapi": "TourAPI", "accessibility": "Accessibility", "pettour": "PetTour",
             "foodservice": "Foodservice", "parking": "Parking", "barrierfree": "BarrierFree(보조)"}


def path(key):
    return ROOT / P[key]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(p: Path):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def header(p: Path):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def nfc_ws(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s or "")).strip()


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ───────────────────────── JSON-LD 해석 도우미 ─────────────────────────
class Ctx:
    def __init__(self, ctx):
        self.ctx = ctx
        self.base = ctx.get("@base", "")
        self.prefixes = {k: v for k, v in ctx.items()
                         if isinstance(v, str) and not k.startswith("@") and v.endswith(("/", "#"))}
        self.terms = {}
        for k, v in ctx.items():
            if k.startswith("@") or k in self.prefixes:
                continue
            if isinstance(v, str):
                self.terms[k] = {"iri": self.expand(v)}
            elif isinstance(v, dict) and "@id" in v:
                self.terms[k] = {"iri": self.expand(v["@id"]), "type": v.get("@type"), "lang": v.get("@language")}

    def expand(self, s):
        if not isinstance(s, str):
            return s
        if re.match(r"^https?://|^urn:", s):
            return s
        if ":" in s:
            p, local = s.split(":", 1)
            if p in self.prefixes:
                return self.prefixes[p] + local
        if s in self.terms:
            return self.terms[s]["iri"]
        return urljoin(self.base, s)

    def curie(self, iri):
        best = None
        for p, ns in self.prefixes.items():
            if iri.startswith(ns) and (best is None or len(ns) > len(self.prefixes[best])):
                best = p
        return best + ":" + iri[len(self.prefixes[best]):] if best else iri

    def key_info(self, key):
        """노드의 키 → (술어 IRI, 기본 @type, 기본 @language)."""
        if key in self.terms:
            t = self.terms[key]
            tp = t.get("type")
            return t["iri"], (self.expand(tp) if tp and tp != "@id" else tp), t.get("lang")
        return self.expand(key), None, None

    def describe(self, key, value):
        """JSON-LD 값 하나의 RDF 해석: kind(IRI/literal), 어휘 형태, datatype, lang."""
        pred, tp, lang = self.key_info(key)
        out = {"pred": self.curie(pred)}
        if isinstance(value, dict):
            if "@id" in value:
                out.update(kind="IRI", value=self.expand(value["@id"]))
            else:
                out.update(kind="literal", value=value.get("@value"),
                           datatype=self.curie(self.expand(value["@type"])) if value.get("@type") else None,
                           lang=value.get("@language"))
        elif isinstance(value, bool):
            out.update(kind="literal", value=str(value).lower(), datatype="xsd:boolean")
        elif tp == "@id":
            out.update(kind="IRI", value=self.expand(value))
        elif tp:
            out.update(kind="literal", value=value, datatype=self.curie(tp))
        else:
            out.update(kind="literal", value=value, lang=lang or self.ctx.get("@language"),
                       datatype=None if (lang or self.ctx.get("@language")) else "xsd:string")
        return out


def types_of(n):
    t = n.get("@type", [])
    return [t] if isinstance(t, str) else list(t)


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def ref(v):
    """노드 참조 값 → 압축 IRI 문자열."""
    if isinstance(v, dict):
        return v.get("@id")
    return v


def lit(v):
    if isinstance(v, dict):
        return v.get("@value", v.get("@id"))
    if isinstance(v, bool):
        return str(v).lower()
    return v


# ───────────────────────── 비교 규칙 ─────────────────────────
SAME, RULE_OK, UNEXPLAINED, RULE_NR, MISMATCH, NO_TRACE, NA, EMPTY = (
    "SAME", "RULE_OK", "UNEXPLAINED", "RULE_NR", "MISMATCH", "NO_TRACE", "NA", "EMPTY")


def f_float(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def cmp_text(a, b):
    if not a and not b:
        return EMPTY
    if a == b:
        return SAME
    if nfc_ws(a) == nfc_ws(b) and b:
        return RULE_OK
    return UNEXPLAINED


def cmp_round6(a, b):
    if not a and not b:
        return EMPTY
    fa, fb = f_float(a), f_float(b)
    if fa is None or fb is None:
        return UNEXPLAINED
    if a == b:
        return SAME
    return RULE_OK if abs(round(fa, 6) - fb) < 5e-7 else UNEXPLAINED


def cmp_date8(a, b):
    if not a and not b:
        return EMPTY
    a2 = re.sub(r"\D", "", a or "")
    if len(a2) >= 8 and f"{a2[:4]}-{a2[4:6]}-{a2[6:8]}" == b:
        return RULE_OK
    return UNEXPLAINED


def cmp_dt14(a, b):
    if not a and not b:
        return EMPTY
    a2 = re.sub(r"\D", "", a or "")
    if len(a2) == 14 and f"{a2[:4]}-{a2[4:6]}-{a2[6:8]}T{a2[8:10]}:{a2[10:12]}:{a2[12:14]}" == b:
        return RULE_OK
    return UNEXPLAINED


def cmp_rule_nr(a, b):
    if not a and not b:
        return EMPTY
    return RULE_NR


def same_or_mismatch(a, b):
    if (a or "") == (b or ""):
        return EMPTY if not a else SAME
    return MISMATCH


# ───────────────────────── 계보 명세 ─────────────────────────
# node: 'place' = 장소 노드, 'record' = 해당 원천 레코드 노드, 그 외 = 하위 노드 접미사
LINEAGE_SPECS = []


def spec(**kw):
    kw.setdefault("contract", None)
    kw.setdefault("clean", None)
    kw.setdefault("raw_note", "")
    kw.setdefault("wb", None)
    kw.setdefault("drop_ok", None)
    kw["idx"] = len(LINEAGE_SPECS)
    LINEAGE_SPECS.append(kw)
    return kw


CODE_PLACE = "scripts/jsonld/build_jsonld.py build_nodes() → place_node(); scripts/jsonld/mapping_graph.py prepare_nodes()"
CODE_RECORD = "scripts/jsonld/build_jsonld.py record_node(); scripts/jsonld/mapping_graph.py prepare_nodes() SourceRecord 분기"


def j_text(prev, j):
    if not prev and j is None:
        return EMPTY
    return SAME if prev == j else MISMATCH


def j_decimal(prev, j):
    if not prev and j is None:
        return EMPTY
    if prev == j:
        return SAME
    fa, fb = f_float(prev), f_float(j)
    return RULE_OK if fa is not None and fb is not None and abs(fa - fb) < 1e-12 else MISMATCH


def j_concept(prev, j):
    if not prev and j is None:
        return EMPTY
    return SAME if prev and j == "kogdt:" + prev.split(":", 1)[-1] else MISMATCH


def j_admin(prev, j):
    if not prev and j is None:
        return EMPTY
    return RULE_OK if j == f"/kogdt/admin/{prev}" else MISMATCH


def j_crs(prev, j):
    if not prev and j is None:
        return EMPTY
    return RULE_OK if j == f"/kogdt/concept/crsStatus/{prev}" else MISMATCH


def j_fee(prev, j):
    exp = {"무료": "true", "유료": "false"}.get(prev)
    if exp is None:
        return EMPTY if j is None else MISMATCH
    return RULE_OK if j == exp else MISMATCH


def j_yn_bool(prev, j):
    exp = {"Y": "true", "N": "false"}.get(prev)
    if exp is None:
        return EMPTY if j is None else MISMATCH
    return RULE_OK if j == exp else MISMATCH


def j_capacity(prev, j):
    if not (prev or "").isdigit():
        return EMPTY if j is None else MISMATCH
    return SAME if j == prev else MISMATCH


for src, rawk, ncol, acol, latc, lngc, catv, catc, wbds in (
    ("foodservice", "raw_foodservice", "BSSH_NM", "LOCP_ADDR", "SITE_Y", "SITE_X", "Foodservice_INDUTY_NM", "INDUTY_NM", "Foodservice"),
    ("tourapi", "raw_tourapi", "title", "addr1+addr2", "mapy", "mapx", "TourAPI_contenttypeid", "contenttypeid", "TourAPI"),
    ("parking", "raw_parking", "name", "address", "latitude", "longitude", "Parking_주차장유형", "주차장유형", "Parking"),
):
    wb_name = {"foodservice": ("Foodservice", "BSSH_NM"), "tourapi": ("TourAPI", "title"), "parking": ("Parking", "주차장명 (name)")}[src]
    wb_addr = {"foodservice": ("Foodservice", "LOCP_ADDR"), "tourapi": ("TourAPI", "addr1+addr2"), "parking": ("Parking", "소재지주소 (address)")}[src]
    wb_xy = {"foodservice": ("Foodservice", "SITE_Y·SITE_X"), "tourapi": ("TourAPI", "mapy·mapx"), "parking": ("Parking", "위도·경도 (latitude·longitude)")}[src]
    wb_cat = {"foodservice": ("Foodservice", "INDUTY_NM"), "tourapi": ("TourAPI", "contenttypeid"), "parking": ("Parking", "주차장유형")}[src]
    wb_id = {"foodservice": ("Foodservice", "BSN_LCNS_LEDG_NO"), "tourapi": ("TourAPI", "contentid"), "parking": ("Parking", "parking_id (등록부)")}[src]
    rnote = "정규화 파일이 저장소에 남은 최초 보관본(공공데이터포털 원문 미보관)" if src == "parking" else ""
    spec(id=f"{src}.name", src=src, label="장소명", node="place", term="name", raw=(rawk, ncol), raw_note=rnote,
         clean="name", contract=("places", "name"), f1=cmp_text, f3=j_text, wb=wb_name,
         rules=["N1·N2: 앞뒤 공백 제거·연속 공백 1칸·NFC(원문 유지). 괄호·지점명 분리는 파생 컬럼(name_norm 등)에만", "계약 places.name = 정제 name 그대로", "schema:name, 언어 태그 @ko (context의 name 정의)"],
         code=CODE_PLACE)
    spec(id=f"{src}.address", src=src, label="주소", node="place:/address", term="name", raw=(rawk, acol), raw_note=rnote,
         clean="addr", contract=("places", "addr"), f1=cmp_text, f3=j_text, wb=wb_addr,
         rules=["원문 주소" + (" addr1 + ' ' + addr2 결합" if src == "tourapi" else "") + " · 공백 정리(NFC)", "계약 places.addr = 정제 addr", "schema:address → {장소}/address(schema:PostalAddress) 노드의 schema:name @ko (2026-12-04 수정: 주소 노드로 옮김, 도로명·지번 분해는 하지 않음)"],
         code=CODE_PLACE)
    spec(id=f"{src}.latitude", src=src, label="위도", node="place", term="latitude", raw=(rawk, latc), raw_note=rnote,
         clean="lat", contract=("places", "lat"), f1=cmp_round6, f3=j_decimal, wb=wb_xy,
         rules=["소수 6자리 반올림(K2 좌표 판정)", "계약 places.lat = 정제 lat", "schema:latitude xsd:decimal. 좌표계는 crsStatus가 별도 진술"],
         code=CODE_PLACE)
    spec(id=f"{src}.longitude", src=src, label="경도", node="place", term="longitude", raw=(rawk, lngc), raw_note=rnote,
         clean="lng", contract=("places", "lng"), f1=cmp_round6, f3=j_decimal, wb=wb_xy,
         rules=["소수 6자리 반올림(K2 좌표 판정)", "계약 places.lng = 정제 lng", "schema:longitude xsd:decimal"],
         code=CODE_PLACE)
    spec(id=f"{src}.category", src=src, label="분류", node="place", term="category", raw=(rawk, catc), raw_note=rnote,
         clean="k5_skos_concept_id", contract=("places", "k5_skos_concept_id"), f1="k5", f3=j_concept, wb=wb_cat, k5vocab=catv,
         rules=[f"data/metadata/k5_category_skos_map.csv에서 ({catv}, 원문값) → skos_concept_id 조회", "계약 places.k5_skos_concept_id = 정제값", "JDT:xxx → kogdt:xxx(어휘 IRI). kogdt:category ⊑ dcterms:type, 값은 skos:Concept IRI"],
         code=CODE_PLACE + " transform()의 concept/ → vocabulary 치환")
    spec(id=f"{src}.adminArea", src=src, label="행정구역", node="place", term="inAdminArea", raw=(rawk, acol), raw_note=rnote,
         clean="area_code", contract=("places", "area_code"), f1=cmp_rule_nr, f3=j_admin,
         wb=("TourAPI", "(주소 → 법정동 판정)") if src == "tourapi" else None,
         rules=["K1 법정동 판정(주소·코드 근거, scripts/clean). 이 화면은 판정을 재현하지 않고 결과와 근거(k1_evidence)만 보인다", "계약 places.area_code = 정제값", "/kogdt/admin/{법정동코드 10자리} IRI. 시군구만 판정되면 5213000000"],
         code=CODE_PLACE)
    spec(id=f"{src}.crs", src=src, label="좌표계 상태", node="place", term="crsStatus", raw=(None, None),
         raw_note="원천에 좌표계 선언 컬럼이 없다. 정제 단계 K2 판정값", clean="k2_crs_status", contract=("places", "k2_crs_status"),
         f1=None, f3=j_crs, wb=("TourAPI", "(좌표 판정)") if src == "tourapi" else None,
         rules=["(원천 컬럼 없음) TourAPI는 WGS84 선언(declared_wgs84), Foodservice·Parking은 미선언(assumed_wgs84_unverified)", "계약 places.k2_crs_status = 정제값", "/kogdt/concept/crsStatus/{값} skos:Concept IRI"],
         code="scripts/jsonld/mapping_graph.py ENUM_TERMS → enum()")
    spec(id=f"{src}.sourceId", src=src, label="원천 ID", node="record", term="sourceId", raw=(rawk, {"foodservice": "BSN_LCNS_LEDG_NO", "tourapi": "contentid", "parking": "parking_id"}[src]),
         raw_note=rnote, clean="content_id", contract=("source_records", "source_id"), f1=cmp_text, f3=j_text, wb=wb_id,
         rules=["원천 PK 그대로(R01 PK 결측 검사)" if src != "parking" else "주차장 등록부 ID(PARK-xxxx). 원천 관리번호는 sourceNaturalId", "계약 source_records.source_id", "kogdt:sourceId ⊑ dcterms:identifier, 문자열"],
         code=CODE_RECORD)

spec(id="foodservice.licenseDate", src="foodservice", label="인허가일", node="record", term="licenseDate", raw=("raw_foodservice", "PRMS_DT"),
     clean="k4_license_date_iso", contract=None, f1=cmp_date8, f3=j_text, wb=("Foodservice", "PRMS_DT"),
     rules=["YYYYMMDD → YYYY-MM-DD(K4 시간 정규화)", "계약 표 없음: mapping_graph.py가 정제 CSV를 직접 읽음", "kogdt:licenseDate xsd:date (SourceRecord 노드)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): row['k4_license_date_iso'] → n['licenseDate']")
spec(id="foodservice.licenseNo", src="foodservice", label="인허가번호", node="record:/identifier/LCNS_NO", term="schema:value", raw=("raw_foodservice", "LCNS_NO"),
     clean="license_no", contract=None, f1=cmp_text, f3=j_text, wb=("Foodservice", "LCNS_NO"),
     rules=["원문 그대로", "계약 표 없음: 정제 CSV 직접", "schema:identifier → schema:PropertyValue(propertyID LCNS_NO)의 schema:value"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): row['license_no'] → PropertyValue")
spec(id="tourapi.created", src="tourapi", label="원천 등록일시", node="record", term="dcterms:created", raw=("raw_tourapi", "createdtime"),
     clean="k4_created_iso", f1=cmp_dt14, f3=j_text, wb=("TourAPI", "createdtime"),
     rules=["YYYYMMDDhhmmss → ISO-8601(시간대 표기 없음)", "계약 표 없음: 정제 CSV 직접", "dcterms:created xsd:dateTime (SourceRecord)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): k4_created_iso → dcterms:created")
spec(id="tourapi.modified", src="tourapi", label="원천 수정일시", node="record", term="dcterms:modified", raw=("raw_tourapi", "modifiedtime"),
     clean="k4_modified_iso", f1=cmp_dt14, f3=j_text, wb=("TourAPI", "modifiedtime"),
     rules=["YYYYMMDDhhmmss → ISO-8601", "계약 표 없음: 정제 CSV 직접", "dcterms:modified xsd:dateTime (SourceRecord)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): k4_modified_iso → dcterms:modified")
spec(id="tourapi.postalCode", src="tourapi", label="우편번호", node="place:/address", term="schema:postalCode", raw=("raw_tourapi", "zipcode"),
     clean="@filtered:zipcode", f1=cmp_text, f3=j_text, wb=("TourAPI", "zipcode"),
     rules=["원문 그대로(군산 추출본 data/filtered/gunsan/tourapi_gunsan.csv)", "정제·계약 표를 거치지 않음: mapping_graph.py가 추출본을 직접 읽음", "schema:postalCode 문자열 — 장소가 아니라 schema:PostalAddress 노드에 진술(2026-12-04 수정)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): tour[sid]['zipcode'] → {장소}/address schema:postalCode")
spec(id="tourapi.telephone", src="tourapi", label="전화", node="place", term="schema:telephone", raw=("raw_tourapi", "tel"),
     clean="tel", f1=cmp_text, f3=j_text, wb=("TourAPI", "tel"),
     rules=["공백 정리", "계약 표 없음: 정제 CSV 직접", "schema:telephone 문자열(값 있는 곳만)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): row['tel'] → schema:telephone")
spec(id="accessibility.name", src="accessibility", label="무장애 원천 레코드명", node="record", term="name", raw=("raw_accessibility", "title"),
     clean="name", contract=("source_records", "name"), f1=cmp_text, f3=j_text, wb=("Accessibility", "title"),
     rules=["N1·N2 공백·NFC", "계약 source_records.name", "schema:name @ko (SourceRecord 노드)"], code=CODE_RECORD)
spec(id="accessibility.created", src="accessibility", label="무장애 등록일시", node="record", term="dcterms:created", raw=("raw_accessibility", "createdtime"),
     clean="k4_created_iso", f1=cmp_dt14, f3=j_text, wb=("Accessibility", "createdtime·modifiedtime"),
     rules=["YYYYMMDDhhmmss → ISO-8601", "계약 표 없음", "dcterms:created xsd:dateTime"], code="scripts/jsonld/mapping_graph.py prepare_nodes()")
spec(id="accessibility.modified", src="accessibility", label="무장애 수정일시", node="record", term="dcterms:modified", raw=("raw_accessibility", "modifiedtime"),
     clean="k4_modified_iso", f1=cmp_dt14, f3=j_text, wb=("Accessibility", "createdtime·modifiedtime"),
     rules=["YYYYMMDDhhmmss → ISO-8601", "계약 표 없음", "dcterms:modified xsd:dateTime"], code="scripts/jsonld/mapping_graph.py prepare_nodes()")
spec(id="pettour.description", src="pettour", label="반려동물 동반 안내", node="record", term="schema:description",
     raw=("raw_pettour", "acmpyPsblCpam+acmpyNeedMtr+etcAcmpyInfo"), clean="@pet_desc", f1="pet", f3=j_text,
     wb=("PetTour", "acmpyPsblCpam·acmpyNeedMtr·etcAcmpyInfo"),
     rules=["세 항목 원문(조회 결과 raw)", "정제 acmpy_psbl_cpam·acmpy_need_mtr·etc_acmpy_info를 줄바꿈으로 결합(빈 값 제외)", "schema:description @ko (SourceRecord)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): pettour desc 결합")
spec(id="parking.capacity", src="parking", label="주차구획수", node="place:/property/capacity", term="schema:value", raw=("raw_parking", "주차구획수"),
     clean="capacity", f1=cmp_text, f3=j_capacity, wb=("Parking", "주차구획수"),
     rules=["원문 정수", "계약 표 없음: 정제 CSV 직접. 숫자일 때만 진술", "schema:additionalProperty → PropertyValue(주차구획수) schema:value xsd:nonNegativeInteger"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): capacity → PropertyValue")
spec(id="parking.free", src="parking", label="무료 여부", node="place", term="schema:isAccessibleForFree", raw=("raw_parking", "요금정보"),
     clean="fee_type", f1=cmp_text, f3=j_fee, wb=("Parking", "요금정보"),
     rules=["원문 그대로", "계약 표 없음. 무료→true, 유료→false, 그 밖의 값은 진술하지 않음", "schema:isAccessibleForFree xsd:boolean"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): fee_type")
spec(id="parking.disabledParking", src="parking", label="장애인전용주차구역", node="place:/feature/disabled-parking", term="schema:value", raw=("raw_parking", "장애인전용주차구역보유여부"),
     clean="disabled_parking", f1=cmp_text, f3=j_yn_bool, wb=("Parking", "장애인전용주차구역보유여부"),
     rules=["원문 Y/N", "계약 표 없음. Y→true, N→false, 그 밖은 진술하지 않음", "schema:amenityFeature → LocationFeatureSpecification schema:value xsd:boolean"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): disabled_parking")
spec(id="parking.dateModified", src="parking", label="데이터기준일자", node="dataset", term="dcterms:modified", raw=("raw_parking", "데이터기준일자"),
     clean="k4_data_ref_date_iso", f1=cmp_date8, f3=j_text, wb=("Parking", "데이터기준일자"),
     rules=["YYYY-MM-DD 형식 정규화(K4)", "계약 표 없음", "dcterms:modified xsd:date — 장소가 아니라 데이터셋 노드(dataset/PARKING-GUNSAN-20260417)에 한 번만 진술(2026-12-04 수정)"],
     code="scripts/jsonld/mapping_graph.py prepare_nodes(): k4_data_ref_date_iso → dataset dcterms:modified")
spec(id="parking.sourceNaturalId", src="parking", label="주차장관리번호", node="record", term="sourceNaturalId", raw=("raw_parking", "source_id"),
     raw_note="정규화 파일이 최초 보관본", clean="source_id", contract=("source_records", "source_natural_id"), f1=cmp_text, f3=j_text,
     wb=("Parking", "주차장관리번호 (source_id)"),
     rules=["원문 그대로", "계약 source_records.source_natural_id", "kogdt:sourceNaturalId ⊑ dcterms:identifier"], code=CODE_RECORD)
for term, label, col in (("name", "장소명", "faclNm"), ("address", "주소", "lcMnad"), ("latitude", "위도", "faclLat"), ("longitude", "경도", "faclLng")):
    spec(id=f"barrierfree.{term}", src="barrierfree", label=label, node="place:/address" if term == "address" else "place",
         term="name" if term == "address" else term, raw=("raw_barrierfree", col),
         raw_note="원격 main 제공 무장애 음식점 CSV(보조 자료). 정제·계약 단계 없음", clean=None,
         f1=None, f3=j_decimal if term in ("latitude", "longitude") else j_text, wb=None,
         rules=["(정제 단계 없음)", "(계약 단계 없음)", "mapping_graph.add_supplementary(): 원천 CSV → RDF 직접. 좌표는 str(float())"],
         code="scripts/jsonld/mapping_graph.py add_supplementary()")


# ───────────────────────── 메인 빌드 ─────────────────────────
def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shards").mkdir(exist_ok=True)

    log("JSON-LD 읽기", P["jsonld"])
    doc = json.loads(path("jsonld").read_text(encoding="utf-8"))
    C = Ctx(doc["@context"])
    G = {n["@id"]: n for n in doc["@graph"]}
    graph_manifest = json.loads(path("graph_manifest").read_text(encoding="utf-8"))
    validation = json.loads(path("validation").read_text(encoding="utf-8"))

    # ── rdflib로 JSON-LD 해석: 트리플·술어·IRI 통계 ──
    log("rdflib로 JSON-LD 해석(수 분 걸릴 수 있음)")
    import rdflib
    from rdflib import URIRef, Literal, RDF
    g = rdflib.Graph()
    g.parse(data=json.dumps(doc, ensure_ascii=False), format="json-ld")
    n_triples = len(g)
    log("트리플", n_triples)
    base = C.base
    host_base = urljoin(base, "/kogdt/")
    vocab = C.prefixes.get("kogdt", "")
    subjects = set(s for s in g.subjects() if isinstance(s, URIRef))
    pred_count, pred_src = Counter(), defaultdict(Counter)
    type_count = Counter()
    iri_rel, iri_internal, ill_typed, dtype_count = 0, 0, 0, Counter()
    dangling, foreign_ns = Counter(), Counter()
    std_ns = ("https://schema.org/", "http://purl.org/dc/terms/", "http://www.w3.org/", "http://vocab.datahub.kr/")
    cat_of_pred = {}
    PRED_CAT = {
        "provenance": {"hasSourceRecord", "anchorSourceRecord", "wasDerivedFrom", "isPartOf", "publisher", "used", "wasGeneratedBy"},
        "semantic": {"category", "inAdminArea", "containedInPlace", "isCityOf", "adminLevel", "broader"},
        "identity": {"candidateLeft", "candidateRight"},
        "spatial": {"relationSubject", "relationObject"},
        "condition": {"hasCondition", "conditionType", "conditionStatus", "reasonCode", "resolutionRule", "conflict", "qualifier"},
        "attribute": {"additionalProperty", "amenityFeature", "identifier"},
        "enum": {"placeStatus", "crsStatus", "lifecycle", "relationKind", "matchBasis", "confidenceGrade", "identityDecision",
                 "decisionSource", "reviewState", "relationType", "relationStatus"},
        "ontology": {"subClassOf", "subPropertyOf"},
    }
    for c_, names in PRED_CAT.items():
        for nme in names:
            cat_of_pred[nme] = c_
    rel_by_cat, rel_by_pred = Counter(), Counter()
    src_re = re.compile(r"/kogdt/(?:place|source)/([a-z]+)/")
    # 2026-12-04 수정: 트리플을 데이터셋에 귀속하는 규칙을 12-04 화면·정합성 감사와 맞춘다(12-03 규칙은 주어 경로만 봐서
    # 무장애·반려 조건 판정, 행정구역·데이터셋 노드를 놓쳤다 — 감사 MAP-07).
    #   주어 경로 place|source/{ds}/ · 행정구역 노드 → beopjeongdong · 데이터셋 노드 → catalog ·
    #   조건 판정 노드 → wasDerivedFrom 원천 레코드의 데이터셋 · 목적어가 source/{ds}/인 관계는 그 데이터셋에도 ·
    #   주소 노드의 schema:name은 이름으로 세지 않음 · 데이터셋 노드의 dcterms:modified는 소속 레코드의 데이터셋에도.
    osrc_re = re.compile(r"/kogdt/source/([a-z]+)/")
    addr_re = re.compile(r"/kogdt/place/[a-z]+/[^/]+/address$")
    P_WDF = URIRef("http://www.w3.org/ns/prov#wasDerivedFrom")
    P_PART = URIRef("http://purl.org/dc/terms/isPartOf")
    P_MOD = "http://purl.org/dc/terms/modified"
    P_NAME = "https://schema.org/name"
    cond_ds = defaultdict(set)
    for c_node in g.subjects(RDF.type, URIRef(vocab + "ConditionAssertion")):
        for w in g.objects(c_node, P_WDF):
            mm = osrc_re.search(str(w))
            if mm:
                cond_ds[c_node].add(mm.group(1))
    ds_members = defaultdict(set)
    for rec_, dsn_ in g.subject_objects(P_PART):
        mm = osrc_re.search(str(rec_))
        if mm:
            ds_members[dsn_].add(mm.group(1))
    for s, p, o in g:
        ps = str(p)
        pred_count[ps] += 1
        ss = str(s)
        m = src_re.search(ss)
        dss = {m.group(1)} if m else set()
        if "/kogdt/admin/" in ss:
            dss.add("beopjeongdong")
        if "/kogdt/dataset/" in ss:
            dss.add("catalog")
            if ps == P_MOD:
                dss |= ds_members.get(s, set())
        dss |= cond_ds.get(s, set())
        if isinstance(o, URIRef):
            mo = osrc_re.search(str(o))
            if mo:
                dss.add(mo.group(1))
            if "/kogdt/dataset/" in str(o):   # 데이터셋 노드를 가리키는 관계(dcterms:isPartOf 등)는 카탈로그 행에도 귀속
                dss.add("catalog")
        if not (ps == P_NAME and addr_re.search(ss)):
            for d_ in dss:
                pred_src[ps][d_] += 1
        if p == RDF.type:
            type_count[str(o)] += 1
            continue
        if isinstance(o, URIRef):
            iri_rel += 1
            local = re.split(r"[#/]", ps)[-1]
            cat = cat_of_pred.get(local, "other")
            rel_by_cat[cat] += 1
            rel_by_pred[C.curie(ps)] += 1
            if o in subjects:
                iri_internal += 1
            elif str(o).startswith(host_base):
                dangling[C.curie(ps)] += 1
            if not (str(o).startswith(host_base) or str(o).startswith(std_ns)):
                foreign_ns[str(o)[:40]] += 1
        elif isinstance(o, Literal):
            dtype_count[C.curie(str(o.datatype)) if o.datatype else ("@" + o.language if o.language else "plain")] += 1
            if getattr(o, "ill_typed", False):
                ill_typed += 1
    # 장소→장소 직접 술어
    place_iris = set(str(s) for s in g.subjects(RDF.type, URIRef(vocab + "Place")))
    direct_pp = sum(1 for s, p, o in g if str(s) in place_iris and str(o) in place_iris)
    del g

    # ── 입력 표 읽기 ──
    log("정제·계약·원천 읽기")
    clean_files = {"tourapi": "clean_tourapi", "accessibility": "clean_accessibility", "foodservice": "clean_foodservice",
                   "parking": "clean_parking", "pettour": "clean_pettour"}
    clean = {}
    for src, k in clean_files.items():
        clean[src] = {r["content_id"]: (i + 1, r) for i, r in enumerate(read_csv(path(k)))}
    places_c = {r["place_id"]: (i + 1, r) for i, r in enumerate(read_csv(path("places")))}
    srec_c = {r["source_record_key"]: (i + 1, r) for i, r in enumerate(read_csv(path("source_records")))}
    links_c = read_csv(path("place_source_links"))
    filtered_tour = {r["source_id"]: (i + 1, r) for i, r in enumerate(read_csv(path("filtered_tourapi")))}

    def index_csv(k, key):
        out, dup = {}, Counter()
        for i, r in enumerate(read_csv(path(k))):
            for c in PRIVATE_RAW_COLUMNS:
                r.pop(c, None)
            dup[r[key]] += 1
            out.setdefault(r[key], (i + 1, r))
        return out, {k_ for k_, v in dup.items() if v > 1}

    def index_items(k, key, sub=None):
        d = json.loads(path(k).read_text(encoding="utf-8"))
        out = {}
        for i, it in enumerate(d["items"]):
            row = it
            if sub:
                row = dict(it.get(sub) or {})
                row["_status"] = it.get("status")
            out.setdefault(str(it[key]), (i, row))
        return out, d

    raw = {}
    raw["raw_foodservice"], fs_dup = index_csv("raw_foodservice", "BSN_LCNS_LEDG_NO")
    raw["raw_tourapi"], tour_meta = index_items("raw_tourapi", "contentid")
    raw["raw_accessibility"], acc_meta = index_items("raw_accessibility", "contentid")
    raw["raw_pettour"], pet_meta = index_items("raw_pettour", "contentid", sub="raw")
    raw["raw_parking"], _ = index_csv("raw_parking", "parking_id")
    raw["raw_barrierfree"], _ = index_csv("raw_barrierfree", "faclInfId")
    raw_ref_kind = {"raw_foodservice": "행", "raw_parking": "행", "raw_barrierfree": "행",
                    "raw_tourapi": "items[]", "raw_accessibility": "items[]", "raw_pettour": "items[]"}
    raw_key_col = {"raw_foodservice": "BSN_LCNS_LEDG_NO", "raw_parking": "parking_id", "raw_barrierfree": "faclInfId",
                   "raw_tourapi": "contentid", "raw_accessibility": "contentid", "raw_pettour": "contentid"}
    k5 = {(r["source_vocab"], r["source_code"]): r["skos_concept_id"] for r in read_csv(path("k5_map"))}

    # ── 장소·노드 색인 ──
    places = [n for n in doc["@graph"] if "Place" in types_of(n)]
    record_place = {}
    for p_ in places:
        for r_ in as_list(p_.get("hasSourceRecord")):
            record_place[ref(r_)] = p_["@id"]
    hubs_in = Counter()
    spatial_by_place = defaultdict(list)
    cand_by_record = defaultdict(list)
    for n in doc["@graph"]:
        t = types_of(n)
        if "SpatialRelation" in t:
            s_, o_ = ref(n["relationSubject"]), ref(n["relationObject"])
            item = [n["@id"], lit(n.get("distanceM")), lit(n.get("rank")), ref(n.get("relationStatus", "")).rsplit("/", 1)[-1],
                    ref(n.get("crsStatus", "")).rsplit("/", 1)[-1], ref(n.get("relationType", "")).rsplit("/", 1)[-1]]
            spatial_by_place[s_].append([o_, "out"] + item)
            spatial_by_place[o_].append([s_, "in"] + item)
        if "MatchCandidate" in t:
            for side in ("candidateLeft", "candidateRight"):
                cand_by_record[ref(n[side])].append(n["@id"])
    for p_ in places:
        for key in ("category", "inAdminArea"):
            if p_.get(key):
                hubs_in[ref(p_[key])] += 1
    for n in doc["@graph"]:
        if "SourceRecord" in types_of(n) and n.get("dcterms:isPartOf"):
            hubs_in[ref(n["dcterms:isPartOf"])] += 1

    hub_types = ("schema:Dataset", "Concept", "AdminArea", "schema:Organization", "prov:Entity", "Activity", "skos:Concept")
    hubs = {}
    for iid, n in G.items():
        t = types_of(n)
        if any(x in hub_types for x in t) or iid.startswith("kogdt:") and "rdfs:Class" in t:
            hubs[iid] = n
    # Concept 노드 중 kogdt:food처럼 CURIE로 쓰이는 것
    for n in doc["@graph"]:
        if n["@id"].startswith("kogdt:") and ("Concept" in types_of(n) or "skos:Concept" in types_of(n)):
            hubs[n["@id"]] = n

    # 표본 21곳
    sample_doc = json.loads(path("sample_jsonld").read_text(encoding="utf-8"))
    sample_ids = ["/kogdt/" + n["@id"] for n in sample_doc["@graph"]]
    sample_set = set(sample_ids)

    # ── 계보 계산 ──
    log("계보 대조 계산")
    lineage_by_place = {}
    agg = defaultdict(lambda: Counter())
    agg_steps = defaultdict(lambda: [Counter(), Counter(), Counter()])
    examples = defaultdict(lambda: defaultdict(list))

    def jsonld_value(pid, s):
        node = None
        pn = G[pid]
        src = s["src"]
        if s["node"] == "place":
            node = pn
        elif s["node"].startswith("place:"):
            node = G.get(pid + s["node"].split(":", 1)[1])
        elif s["node"] == "dataset":  # 이 장소의 원천 레코드가 속한 데이터셋 노드(데이터셋 수준 값)
            rid = next((ref(r) for r in as_list(pn.get("hasSourceRecord")) if f"/source/{src}/" in ref(r)), None)
            rec = G.get(rid) if rid else None
            node = G.get(ref(rec["dcterms:isPartOf"])) if rec is not None and rec.get("dcterms:isPartOf") else None
        else:
            rid = next((ref(r) for r in as_list(pn.get("hasSourceRecord")) if f"/source/{src}/" in ref(r)), None)
            if rid:
                node = G.get(rid)
                if s["node"].startswith("record:") and node is not None:
                    node = G.get(rid + s["node"].split(":", 1)[1])
        if node is None:
            return None, None, None
        v = node.get(s["term"])
        if v is None:
            return node["@id"], None, None
        if isinstance(v, list):
            v = v[0]
        desc = C.describe(s["term"], v)
        if isinstance(v, dict) and "@id" in v:
            val = v["@id"]
        elif isinstance(v, dict):
            val = v.get("@value")
        elif isinstance(v, bool):
            val = str(v).lower()
        else:
            val = v
        return node["@id"], val, desc

    def get_raw(s, sid):
        rk, col = s["raw"]
        if rk is None:
            return None, None, NA
        hit = raw[rk].get(sid)
        if hit is None:
            return None, None, NO_TRACE
        i, row = hit
        if col == "addr1+addr2":
            v = nfc_ws(" ".join(x for x in (row.get("addr1", ""), row.get("addr2", "")) if x))
        elif col == "acmpyPsblCpam+acmpyNeedMtr+etcAcmpyInfo":
            v = "\n".join(x for x in (row.get("acmpyPsblCpam", ""), row.get("acmpyNeedMtr", ""), row.get("etcAcmpyInfo", "")) if x)
        else:
            if col not in row:
                return i, None, NO_TRACE
            v = row.get(col)
            v = "" if v is None else str(v)
        return i, v, None

    def clip(v, n=400):
        if v is None:
            return None
        v = str(v)
        return v if len(v) <= n else v[:n] + "…"

    desc_table = {}
    STEP_CODE = {SAME: "S", RULE_OK: "R", UNEXPLAINED: "U", RULE_NR: "N", MISMATCH: "M", NO_TRACE: "T", NA: "-", EMPTY: "E"}
    specs_by_src = defaultdict(list)
    for s in LINEAGE_SPECS:
        specs_by_src[s["src"]].append(s)

    for p_ in places:
        pid = p_["@id"]
        psrc, psid = pid.split("/")[3], "/".join(pid.split("/")[4:])
        lanes = []
        srcs_here = [psrc]
        for r_ in as_list(p_.get("hasSourceRecord")):
            rs = ref(r_).split("/")[3]
            if rs not in srcs_here:
                srcs_here.append(rs)
        for src in srcs_here:
            for s in specs_by_src.get(src, []):
                if src != psrc and s["node"] != "record":
                    continue
                sid = psid  # 같은 contentid 공유(SHARED_CONTENT_ID)
                ri, rv, rstat = get_raw(s, sid)
                # 정제
                if s["clean"] is None:
                    ci, cv = None, None
                elif s["clean"] == "@filtered:zipcode":
                    hit = filtered_tour.get(sid)
                    ci, cv = (hit[0], hit[1].get("zipcode", "")) if hit else (None, None)
                elif s["clean"] == "@pet_desc":
                    hit = clean["pettour"].get(sid)
                    ci, cv = (hit[0], "\n".join(x for x in (hit[1].get(k_, "") for k_ in ("acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info")) if x)) if hit else (None, None)
                else:
                    hit = clean[src].get(sid)
                    ci, cv = (hit[0], hit[1].get(s["clean"], "")) if hit else (None, None)
                # 계약
                coi, cov = None, None
                if s["contract"]:
                    tbl, col = s["contract"]
                    if tbl == "places":
                        hit = places_c.get(f"P-{src}-{sid}")
                    else:
                        hit = srec_c.get(f"{src}:{sid}")
                    coi, cov = (hit[0], hit[1].get(col, "")) if hit else (None, None)
                nid, jv, jdesc = jsonld_value(pid, s)
                # 단계 판정
                if rstat in (NA, NO_TRACE):
                    s1 = rstat
                elif s["clean"] is None:
                    s1 = NA
                elif s["f1"] == "k5":
                    exp = k5.get((s["k5vocab"], rv or ""))
                    s1 = EMPTY if not rv and not cv else (RULE_OK if exp == cv else (UNEXPLAINED if exp is None else MISMATCH))
                elif s["f1"] == "pet":
                    s1 = cmp_text(rv, cv)
                elif s["f1"] is None:
                    s1 = NA
                else:
                    s1 = s["f1"](rv, cv)
                if s["contract"]:
                    s2 = same_or_mismatch(cv, cov) if cv is not None and cov is not None else NO_TRACE
                else:
                    s2 = NA
                prev = cov if s["contract"] else (cv if s["clean"] is not None else rv)
                s3 = s["f3"](prev or "", jv) if prev is not None or jv is not None else NO_TRACE
                st = [x for x in (s1, s2, s3) if x != NA]
                if MISMATCH in st:
                    overall = "MISMATCH"
                elif all(x == EMPTY for x in st):
                    overall = "EMPTY"
                elif s1 == NO_TRACE:
                    overall = "NOT_TRACEABLE"
                elif any(x in (UNEXPLAINED, RULE_NR, NO_TRACE) for x in st):
                    overall = "PARTIAL"
                else:
                    overall = "PASS"
                dkey = json.dumps([jdesc.get(k_) for k_ in ("pred", "kind", "datatype", "lang")], ensure_ascii=False) if jdesc else None
                if dkey is not None and dkey not in desc_table:
                    desc_table[dkey] = len(desc_table)
                lanes.append([s["idx"], ri, clip(rv), ci, clip(cv), coi, clip(cov), clip(jv), STEP_CODE[s1], STEP_CODE[s2], STEP_CODE[s3],
                              overall, nid, desc_table.get(dkey, -1)])
                agg[s["id"]][overall] += 1
                for k_, x in enumerate((s1, s2, s3)):
                    agg_steps[s["id"]][k_][x] += 1
                if len(examples[s["id"]][overall]) < 3:
                    examples[s["id"]][overall].append([pid, p_.get("name") if isinstance(p_.get("name"), str) else lit(p_.get("name")),
                                                       clip(rv, 80), clip(cv, 80), clip(jv, 80)])
        lineage_by_place[pid] = lanes

    # ── 장소 색인·샤드 ──
    log("장소 색인·샤드 작성")

    def shard_of(pid):
        return int(hashlib.md5(pid.encode()).hexdigest()[:6], 16) % N_SHARDS

    concept_label = {}
    for iid, n in G.items():
        if "Concept" in types_of(n) or "skos:Concept" in types_of(n):
            lab = n.get("prefLabel") or n.get("skos:prefLabel")
            concept_label[iid] = lit(lab) if lab else (n.get("notation") or n.get("skos:notation") or iid.rsplit("/", 1)[-1])
    admin_name = {iid: lit(n.get("name") or n.get("schema:name") or "") for iid, n in G.items() if "AdminArea" in types_of(n)}

    index_rows = []
    shards = defaultdict(dict)
    for p_ in places:
        pid = p_["@id"]
        psrc = pid.split("/")[3]
        recs = [ref(r) for r in as_list(p_.get("hasSourceRecord"))]
        mask = 0
        for r_ in recs:
            mask |= SRC_BIT.get(r_.split("/")[3], 0)
        cands = sorted({c for r_ in recs for c in cand_by_record.get(r_, [])})
        sp = spatial_by_place.get(pid, [])
        conds = [ref(c) for c in as_list(p_.get("hasCondition"))]
        cls = [t for t in types_of(p_) if t != "Place"]
        worst = Counter(l[11] for l in lineage_by_place[pid])
        nm = p_.get("name")
        nm = lit(nm) if not isinstance(nm, str) else nm
        index_rows.append([pid, nm, psrc, ",".join(cls), concept_label.get(ref(p_.get("category")), ""),
                           admin_name.get(ref(p_.get("inAdminArea")), ""), mask, len(cands), len(sp), len(conds),
                           1 if pid in sample_set else 0, shard_of(pid),
                           worst.get("MISMATCH", 0), worst.get("PARTIAL", 0) + worst.get("NOT_TRACEABLE", 0), worst.get("PASS", 0)])
        nodes = {pid: p_}
        for r_ in recs:
            if r_ in G:
                nodes[r_] = G[r_]
                for suffix in ("/identifier/LCNS_NO",):
                    if r_ + suffix in G:
                        nodes[r_ + suffix] = G[r_ + suffix]
        for k_ in ("schema:additionalProperty", "schema:amenityFeature"):
            for v in as_list(p_.get(k_)):
                if ref(v) in G:
                    nodes[ref(v)] = G[ref(v)]
        for c in conds:
            if c in G:
                nodes[c] = G[c]
        cand_nodes = {c: G[c] for c in cands}
        # 이벤트(축제) 노드가 이 장소의 원천 레코드에서 파생된 경우
        shards[shard_of(pid)][pid] = {
            "nodes": nodes, "cands": cand_nodes,
            "spatial": sorted(sp, key=lambda x: (f_float(x[3]) or 0))[:400], "spatialTotal": len(sp),
            "lineage": lineage_by_place[pid],
        }
    for k_, data in shards.items():
        (OUT / "shards" / f"s{k_:03d}.js").write_text(
            "GDTV_SHARD(" + str(k_) + "," + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ");\n", encoding="utf-8")
    write_js("index.js", "GDTV_INDEX", {
        "cols": ["id", "name", "src", "cls", "catLabel", "admin", "srcMask", "nCand", "nSpatial", "nCond", "sample", "shard",
                 "linMismatch", "linPartial", "linPass"],
        "rows": index_rows})

    # ── 후보(동일 장소) ──
    log("동일성 후보")
    mc_rows = {r["candidate_id"]: r for r in read_csv(path("match_candidates"))}
    ev_rows = {r["evaluation_id"]: r for r in read_csv(path("match_evaluations"))}
    reviews = read_csv(path("match_reviews"))
    cand_out = []

    def rec_detail(rid):
        src, sid = rid.split("/")[3], "/".join(rid.split("/")[4:])
        pid = record_place.get(rid)
        pn = G.get(pid, {})
        cl = clean.get(src, {}).get(sid, (None, {}))[1]
        rk = {"foodservice": "raw_foodservice", "tourapi": "raw_tourapi"}.get(src)
        rr = raw.get(rk, {}).get(sid) if rk else None
        raw_name = None
        if rr:
            raw_name = rr[1].get("BSSH_NM") if src == "foodservice" else rr[1].get("title")
        raw_addr = None
        if rr:
            raw_addr = rr[1].get("LOCP_ADDR") if src == "foodservice" else nfc_ws(rr[1].get("addr1", "") + " " + rr[1].get("addr2", ""))
        return {
            "record": rid, "dataset": SRC_LABEL.get(src, src), "src": src, "sourceId": sid, "place": pid,
            "placeName": lit(pn.get("name")) if pn else None,
            "rawFile": P.get(rk) if rk else None, "rawRow": rr[0] if rr else None, "rawName": raw_name, "rawAddr": raw_addr,
            "cleanFile": P.get(clean_files.get(src)), "cleanName": cl.get("name"), "nameNorm": cl.get("name_norm"),
            "nameKey": cl.get("name_comparison_key"), "addr": cl.get("addr"), "addrType": cl.get("k3_addr_type"),
            "addrQuality": cl.get("k3_quality_flag"), "areaCode": cl.get("area_code"), "areaLevel": cl.get("k1_code_level"),
            "lat": cl.get("lat"), "lng": cl.get("lng"), "crs": cl.get("k2_crs_status"),
            "category": cl.get("k5_skos_concept_id"), "categorySource": cl.get("category_source"),
            "licenseDate": cl.get("k4_license_date_iso"),
        }

    for cid, n in sorted(((k, v) for k, v in G.items() if "MatchCandidate" in types_of(v)), key=lambda kv: kv[0]):
        short = n.get("identifier")
        row = mc_rows.get(short, {})
        ev = ev_rows.get(row.get("evaluation_id", ""), {})
        cand_out.append({
            "id": cid, "identifier": short,
            "left": rec_detail(ref(n["candidateLeft"])), "right": rec_detail(ref(n["candidateRight"])),
            "relationKind": ref(n.get("relationKind", "")).rsplit("/", 1)[-1],
            "basis": ref(n.get("matchBasis", "")).rsplit("/", 1)[-1],
            "grade": ref(n.get("confidenceGrade", "")).rsplit("/", 1)[-1],
            "ambiguous": lit(n.get("ambiguous")),
            "decision": ref(n.get("identityDecision", "")).rsplit("/", 1)[-1] or "UNKNOWN",
            "decisionSource": ref(n.get("decisionSource", "")).rsplit("/", 1)[-1],
            "reviewState": ref(n.get("reviewState", "")).rsplit("/", 1)[-1],
            "distanceM": lit(n.get("distanceM")), "nameSimilarity": lit(n.get("nameSimilarity")),
            "addressSimilarity": lit(n.get("addressSimilarity")),
            "jsonld": n,
            "contractRow": {k_: row.get(k_) for k_ in ("candidate_id", "evaluation_id", "left_record", "right_record", "basis",
                                                      "confidence_grade", "ambiguous", "identity_decision", "decision_source",
                                                      "review_state", "distance_m", "name_similarity", "address_similarity")},
            "legacy": {k_: row.get(k_) for k_ in ("legacy_score", "legacy_mapping_status", "legacy_candidate_status",
                                                 "legacy_method", "legacy_status_note")},
            "evaluation": {k_: ev.get(k_) for k_ in list(ev.keys())[:12]} if ev else None,
            "inSample": record_place.get(ref(n["candidateLeft"])) in sample_set or record_place.get(ref(n["candidateRight"])) in sample_set,
        })
    write_js("candidates.js", "GDTV_CANDS", {"rows": cand_out, "reviewsRows": len(reviews),
                                              "source": [P["jsonld"], P["match_candidates"], P["match_evaluations"], P["match_reviews"]]})

    # ── 매핑 매트릭스 ──
    log("매핑 매트릭스")
    import openpyxl
    wb = openpyxl.load_workbook(path("workbook"), data_only=True, read_only=True)
    ws = wb["매핑어휘표"]
    hdr = None
    wb_rows = []
    for i, r in enumerate(ws.iter_rows(values_only=True), 1):
        if i == 1:
            hdr = [str(x) if x is not None else "" for x in r]
            continue
        rec = {hdr[j]: ("" if v is None else str(v)) for j, v in enumerate(r) if j < len(hdr)}
        rec["_xlsx_row"] = i
        wb_rows.append(rec)
    spec_by_wb = defaultdict(list)
    for s in LINEAGE_SPECS:
        if s["wb"]:
            spec_by_wb[s["wb"]].append(s)
    matched_wb = set()
    raw_headers = {
        "TourAPI": set(json.loads(path("raw_tourapi").read_text(encoding="utf-8"))["items"][0].keys()),
        "Foodservice": set(header(path("raw_foodservice"))),
        "Parking": set(header(path("raw_parking"))),
        "Accessibility": set().union(*[set(it.keys()) for it in acc_meta["items"][:200]]),
        "PetTour": set().union(*[set((it.get("raw") or {}).keys()) for it in pet_meta["items"]]),
    }
    clean_headers = {"TourAPI": set(header(path("clean_tourapi"))), "Accessibility": set(header(path("clean_accessibility"))),
                     "Foodservice": set(header(path("clean_foodservice"))), "Parking": set(header(path("clean_parking"))),
                     "PetTour": set(header(path("clean_pettour")))}
    ds_src = {"TourAPI": "tourapi", "Accessibility": "accessibility", "PetTour": "pettour", "Foodservice": "foodservice", "Parking": "parking",
              "Beopjeongdong": "beopjeongdong", "Catalog": "catalog"}

    def split_cols(t):
        parts = [x.strip() for x in re.split(r"[+·,]| 등| 외", t) if x.strip()]
        return [x for x in parts if not x.startswith("detail.")]

    def raw_cols_of(text):
        """'주차장명 (name)'처럼 괄호 안이 정규화 컬럼명이면 둘 다 후보로 본다."""
        outside = split_cols(re.sub(r"\(.*?\)", "", text))
        inside = split_cols(" ".join(re.findall(r"\((.*?)\)", text)).lstrip("+"))
        return [outside, inside] if inside else [outside]

    def term_usage(terms_text, ds):
        out = []
        src = ds_src.get(ds)
        for line in (terms_text or "").split("\n"):
            line = line.strip()
            if not line or line.startswith("⊑") or line in ("—", "-"):
                continue
            term = line.split()[0]
            if ":" not in term:
                continue
            iri = C.expand(term)
            is_class = term.split(":", 1)[1][:1].isupper()
            if is_class:
                n_all = type_count.get(iri, 0)
                out.append({"term": term, "iri": iri, "kind": "class", "all": n_all, "ds": None})
            else:
                out.append({"term": term, "iri": iri, "kind": "property", "all": pred_count.get(iri, 0),
                            "ds": pred_src.get(iri, {}).get(src, 0) if src else None})
        return out

    matrix = []
    for rec in wb_rows:
        ds, rc = rec.get("데이터셋", ""), rec.get("원천 컬럼명", "")
        is_title = rec.get("검토상황") == "DS_URI"
        specs_here = spec_by_wb.get((ds, rc), [])
        if specs_here:
            matched_wb.add((ds, rc))
        rcols = raw_cols_of(rc) if not rc.startswith("(") else []
        raw_hdr = raw_headers.get(ds)
        raw_exists = None
        if raw_hdr is not None and rcols and rcols[0] and not is_title:
            raw_exists = any(group and all(c in raw_hdr for c in group) for group in rcols)
        clean_col = rec.get("정제 컬럼", "")
        clean_hdr = clean_headers.get(ds)
        clean_exists = None
        if clean_hdr is not None and clean_col and not clean_col.startswith("(") and not is_title:
            clean_exists = clean_col in clean_hdr or clean_col.replace("*", "") in " ".join(clean_hdr)
        check = None
        if specs_here:
            tot = Counter()
            for s in specs_here:
                tot.update(agg[s["id"]])
            check = {"specs": [s["id"] for s in specs_here], "counts": dict(tot), "n": sum(tot.values()),
                     "examples": {s["id"]: dict(examples[s["id"]]) for s in specs_here},
                     "steps": {s["id"]: [dict(c) for c in agg_steps[s["id"]]] for s in specs_here}}
        matrix.append({
            "xlsxRow": rec["_xlsx_row"], "no": rec.get("번호", ""), "ds": ds, "raw": rc, "desc": rec.get("컬럼 설명", ""),
            "fmt": rec.get("원천 형식", ""), "clean": clean_col, "nonEmpty": rec.get("값 있음", ""), "total": rec.get("전체", ""),
            "basis": rec.get("집계 기준", ""), "terms": rec.get("매핑 어휘", ""), "uri": rec.get("Full URI", ""), "type": rec.get("유형", ""),
            "range": rec.get("자료형·치역", ""), "rule": rec.get("변환 규칙", ""), "wbGraph": rec.get("그래프 반영", ""),
            "audit": rec.get("감사 상태", ""), "review": rec.get("검토상황", ""), "note": rec.get("비고", ""), "evidence": rec.get("근거", ""),
            "isTitle": is_title, "outOfWorkbook": False,
            "measured": {"rawCols": rcols, "rawExists": raw_exists, "cleanExists": clean_exists,
                         "rdf": [] if is_title else term_usage(rec.get("매핑 어휘", ""), ds), "check": check},
        })
    # 어휘표에 행이 없는데 구현된 계보 명세
    for s in LINEAGE_SPECS:
        if s["wb"] is None:
            tot = agg[s["id"]]
            pred = C.key_info(s["term"])[0]
            matrix.append({
                "xlsxRow": None, "no": "—", "ds": SRC_LABEL[s["src"]], "raw": s["raw"][1] or "(원천 컬럼 없음)", "desc": s["label"],
                "fmt": "", "clean": s["clean"] or "", "nonEmpty": "", "total": "", "basis": "", "terms": C.curie(pred), "uri": pred,
                "type": "", "range": "", "rule": " / ".join(s["rules"]), "wbGraph": "", "audit": "", "review": "(어휘표에 행 없음)",
                "note": "생성 코드에는 구현되어 있으나 매핑어휘표의 이 데이터셋 행에는 없다. 어휘표 보완 대상", "evidence": s["code"],
                "isTitle": False, "outOfWorkbook": True,
                "measured": {"rawCols": [], "rawExists": None, "cleanExists": None,
                             "rdf": [{"term": C.curie(pred), "iri": pred, "kind": "property", "all": pred_count.get(pred, 0),
                                      "ds": pred_src.get(pred, {}).get(s["src"] if s["src"] != "barrierfree" else "barrierfree", 0)}],
                             "check": {"specs": [s["id"]], "counts": dict(tot), "n": sum(tot.values()),
                                       "examples": {s["id"]: dict(examples[s["id"]])},
                                       "steps": {s["id"]: [dict(c) for c in agg_steps[s["id"]]]}}},
            })
    unmatched_specs = [s["id"] for s in LINEAGE_SPECS if s["wb"] and s["wb"] not in {(m["ds"], m["raw"]) for m in matrix}]
    if unmatched_specs:
        raise SystemExit(f"[중단] 매핑어휘표에서 찾지 못한 계보 명세: {unmatched_specs}")
    write_js("matrix.js", "GDTV_MATRIX", {"rows": matrix, "workbook": P["workbook"], "sheet": "매핑어휘표",
                                          "headerRow": hdr})

    # ── 개요: 단계 흐름·교차·관계·품질 ──
    log("개요 지표")
    fman = json.loads(path("filter_manifest").read_text(encoding="utf-8"))
    clog = {r["dataset"]: r for r in read_csv(path("clean_log"))}
    places_by_src = Counter(r[1]["anchor_source"] for r in places_c.values())
    graph_place_src = Counter(p_["@id"].split("/")[3] for p_ in places)
    rec_by_src = Counter(k.split("/")[3] for k, v in G.items() if "SourceRecord" in types_of(v))
    raw_counts = {
        "foodservice_gunsan_raw": sum(1 for _ in read_csv(path("raw_foodservice"))),
        "tourapi_items": len(tour_meta["items"]), "accessibility_items": len(acc_meta["items"]),
        "pettour_items": len(pet_meta["items"]), "parking_rows": len(raw["raw_parking"]),
        "barrierfree_rows": sum(1 for _ in read_csv(path("raw_barrierfree"))),
    }
    flow = [
        {"dataset": "TourAPI", "stages": [
            {"stage": "원천(전국)", "count": fman["datasets"]["tourapi"]["total_rows"], "unit": "행", "source": P["filter_manifest"] + " datasets.tourapi.total_rows (tourapi_normalized.csv)"},
            {"stage": "군산 범위", "count": fman["datasets"]["tourapi"]["gunsan_rows"], "unit": "행", "source": P["filter_manifest"] + " gunsan_rows (검토 " + str(fman["datasets"]["tourapi"]["review_rows"]) + "행 별도)"},
            {"stage": "정제 포함", "count": int(clog["TourAPI"]["clean_rows"]), "unit": "행", "source": P["clean_log"] + " TourAPI.clean_rows"},
            {"stage": "계약 장소", "count": places_by_src["tourapi"], "unit": "장소", "source": P["places"] + " anchor_source=tourapi"},
            {"stage": "JSON-LD Place", "count": graph_place_src["tourapi"], "unit": "Place 노드", "source": P["jsonld"]}]},
        {"dataset": "Foodservice", "stages": [
            {"stage": "원천(전국)", "count": fman["datasets"]["foodservice"]["total_rows"], "unit": "행", "source": P["filter_manifest"] + " datasets.foodservice.total_rows"},
            {"stage": "군산 범위", "count": raw_counts["foodservice_gunsan_raw"], "unit": "행", "source": P["raw_foodservice"] + " 행 수(정제 입력). 필터 매니페스트 gunsan_rows=" + str(fman["datasets"]["foodservice"]["gunsan_rows"]) + "와 2행 차이: 서로 다른 추출본"},
            {"stage": "정제 포함", "count": int(clog["Foodservice"]["clean_rows"]), "unit": "행", "source": P["clean_log"] + " — " + clog["Foodservice"]["note"]},
            {"stage": "계약 장소", "count": places_by_src["foodservice"], "unit": "장소", "source": P["places"]},
            {"stage": "JSON-LD Place", "count": graph_place_src["foodservice"], "unit": "Place 노드", "source": P["jsonld"]}]},
        {"dataset": "Parking", "stages": [
            {"stage": "원천(군산 정규화본)", "count": raw_counts["parking_rows"], "unit": "행", "source": P["raw_parking"] + " (전국 원문 미보관)"},
            {"stage": "정제 포함", "count": int(clog["Parking"]["clean_rows"]), "unit": "행", "source": P["clean_log"]},
            {"stage": "계약 장소", "count": places_by_src["parking"], "unit": "장소", "source": P["places"]},
            {"stage": "JSON-LD Place", "count": graph_place_src["parking"], "unit": "Place 노드", "source": P["jsonld"]}]},
        {"dataset": "Accessibility", "stages": [
            {"stage": "원천(전국)", "count": fman["datasets"]["accessibility"]["total_rows"], "unit": "행", "source": P["filter_manifest"]},
            {"stage": "군산 범위", "count": fman["datasets"]["accessibility"]["gunsan_rows"], "unit": "행", "source": P["filter_manifest"]},
            {"stage": "정제 포함", "count": int(clog["Accessibility"]["clean_rows"]), "unit": "행", "source": P["clean_log"]},
            {"stage": "JSON-LD SourceRecord", "count": rec_by_src["accessibility"], "unit": "원천 레코드(장소 아님)", "source": P["jsonld"] + " — TourAPI 장소에 같은 contentid로 연결"}]},
        {"dataset": "PetTour", "stages": [
            {"stage": "원천(조회 요청)", "count": raw_counts["pettour_items"], "unit": "조회 결과", "source": P["raw_pettour"] + " (AVAILABLE " + str(pet_meta.get("available_count")) + " · NO_DATA " + str(pet_meta.get("no_data_count")) + ")"},
            {"stage": "정제 포함", "count": int(clog["PetTour"]["clean_rows"]), "unit": "행", "source": P["clean_log"] + " — " + clog["PetTour"]["note"]},
            {"stage": "JSON-LD SourceRecord", "count": rec_by_src["pettour"], "unit": "원천 레코드(장소 아님)", "source": P["jsonld"]}]},
        {"dataset": "BarrierFree(보조)", "stages": [
            {"stage": "원천 CSV", "count": raw_counts["barrierfree_rows"], "unit": "행", "source": P["raw_barrierfree"]},
            {"stage": "JSON-LD Place", "count": graph_place_src["barrierfree"], "unit": "Place 노드", "source": P["jsonld"] + " — mapping_graph.add_supplementary() 필터(폐업·이름·좌표)"}]},
    ]
    # UpSet: 같은 contentid로 입증된 TourAPI 계열 원천 조합
    combos = Counter()
    for p_ in places:
        if p_["@id"].split("/")[3] != "tourapi":
            continue
        s = tuple(sorted({ref(r).split("/")[3] for r in as_list(p_.get("hasSourceRecord"))},
                         key=lambda x: ["tourapi", "accessibility", "pettour"].index(x)))
        combos[s] += 1
    link_basis = Counter(r["link_basis"] for r in links_c)
    shared_links = link_basis.get("SHARED_CONTENT_ID", 0)
    shared_by_src = Counter(r["source_record_key"].split(":")[0] for r in links_c if r["link_basis"] == "SHARED_CONTENT_ID")
    # 관계 범주
    places_with = {
        "provenance_multi": sum(1 for p_ in places if len(as_list(p_.get("hasSourceRecord"))) > 1),
        "identity": len({record_place.get(ref(n[s])) for n in G.values() if "MatchCandidate" in types_of(n) for s in ("candidateLeft", "candidateRight")}),
        "spatial_subject": len({ref(n["relationSubject"]) for n in G.values() if "SpatialRelation" in types_of(n)}),
        "spatial_object": len({ref(n["relationObject"]) for n in G.values() if "SpatialRelation" in types_of(n)}),
        "condition": sum(1 for p_ in places if p_.get("hasCondition")),
    }
    n_sr = sum(1 for n in G.values() if "SpatialRelation" in types_of(n))
    n_mc = sum(1 for n in G.values() if "MatchCandidate" in types_of(n))
    n_ca = sum(1 for n in G.values() if "ConditionAssertion" in types_of(n))
    sr_status = Counter(ref(n.get("relationStatus", "")).rsplit("/", 1)[-1] for n in G.values() if "SpatialRelation" in types_of(n))
    sr_crs = Counter(ref(n.get("crsStatus", "")).rsplit("/", 1)[-1] for n in G.values() if "SpatialRelation" in types_of(n))
    mc_dec = Counter(ref(n.get("identityDecision", "")).rsplit("/", 1)[-1] for n in G.values() if "MatchCandidate" in types_of(n))
    mc_grade = Counter(ref(n.get("confidenceGrade", "")).rsplit("/", 1)[-1] for n in G.values() if "MatchCandidate" in types_of(n))
    ca_status = Counter(ref(n.get("conditionStatus", "")).rsplit("/", 1)[-1] for n in G.values() if "ConditionAssertion" in types_of(n))
    crs_places = Counter(ref(p_.get("crsStatus", "")).rsplit("/", 1)[-1] or "(없음)" for p_ in places)
    relations = [
        {"key": "provenance", "label": "출처 연결(확정, ID 규칙)", "edge": "solid",
         "triples": rel_by_cat["provenance"], "detail": {"hasSourceRecord": rel_by_pred.get("kogdt:hasSourceRecord", 0),
                                                            "SHARED_CONTENT_ID 링크(계약)": shared_links, "그중 무장애": shared_by_src.get("accessibility", 0),
                                                            "그중 반려동물": shared_by_src.get("pettour", 0)},
         "places": places_with["provenance_multi"], "placesNote": "원천 레코드가 2개 이상인 장소 수",
         "meaning": "같은 contentid로 입증된 원천 레코드 연결과 출처(isPartOf·wasDerivedFrom). 두 장소의 동일성 판단이 아니다"},
        {"key": "semantic", "label": "의미 참조(분류·행정구역)", "edge": "solid-thin",
         "triples": rel_by_cat["semantic"], "detail": {"kogdt:category": rel_by_pred.get("kogdt:category", 0),
                                                          "kogdt:inAdminArea": rel_by_pred.get("kogdt:inAdminArea", 0)},
         "places": len(places), "placesNote": "모든 장소가 분류·행정구역 허브를 공유 → 허브 공유는 장소 간 관계가 아님",
         "meaning": "공통 허브(skos:Concept·AdminArea)를 가리킨다. 같은 허브를 가리킨다고 장소끼리 연결된 것이 아니다"},
        {"key": "identity", "label": "동일 장소 후보(미결정)", "edge": "dashed",
         "triples": rel_by_cat["identity"], "detail": {"MatchCandidate 노드": n_mc, **{"identityDecision=" + k: v for k, v in mc_dec.items()},
                                                          **{"신뢰등급 " + k: v for k, v in mc_grade.items()}},
         "places": places_with["identity"], "placesNote": "후보 양쪽 장소 수(서로 다른 장소로 유지)",
         "meaning": "이름·거리 휴리스틱 후보. owl:sameAs 0건, 병합 0건"},
        {"key": "spatial", "label": "공간 근접 후보(주차 300m)", "edge": "dotted",
         "triples": rel_by_cat["spatial"], "detail": {"SpatialRelation 노드": n_sr, **{"relationStatus=" + k: v for k, v in sr_status.items()},
                                                         **{"crsStatus=" + k: v for k, v in sr_crs.items()}},
         "places": places_with["spatial_subject"], "placesNote": f"근접 주차 후보가 있는 장소 수(대상 주차장 {places_with['spatial_object']}곳)",
         "meaning": "직선거리 후보. 이용 가능·전용 여부 미확인, 좌표계 미검증 쌍 포함"},
        {"key": "condition", "label": "조건 판정 노드", "edge": "dashdot",
         "triples": rel_by_cat["condition"], "detail": {"ConditionAssertion 노드": n_ca, **{"conditionStatus=" + k: v for k, v in ca_status.most_common()}},
         "places": places_with["condition"], "placesNote": "판정 노드가 있는 장소 수",
         "meaning": "장소의 속성 판정(무장애·반려동물·주차·운영시간). 장소 간 관계 아님"},
    ]
    cand_sides = Counter()
    for c in cand_out:
        cand_sides[(c["left"]["dataset"], c["right"]["dataset"])] += 1
    lineage_total = Counter()
    for sid_, c in agg.items():
        lineage_total.update(c)
    review_counts = Counter(r.get("검토상황", "") for r in wb_rows if r.get("검토상황") != "DS_URI")
    quality = [
        {"key": "parse", "title": "파싱", "status": "PASS", "value": f"{n_triples:,} 트리플",
         "detail": f"rdflib {rdflib.__version__}로 {P['jsonld']} 해석. 생성 로그 {P['validation']}의 triples={validation.get('triples'):,}와 " + ("일치" if validation.get("triples") == n_triples else "불일치"),
         "source": [P["jsonld"], P["validation"]]},
        {"key": "datatype", "title": "자료형", "status": "PASS" if ill_typed == 0 else "MISMATCH", "value": f"형식 오류 리터럴 {ill_typed}건",
         "detail": "rdflib Literal.ill_typed 검사. 자료형 분포: " + ", ".join(f"{k} {v:,}" for k, v in dtype_count.most_common(8)),
         "source": [P["jsonld"]]},
        {"key": "iri", "title": "IRI 일관성", "status": "PASS" if not dangling and not foreign_ns else "PARTIAL",
         "value": f"미정의 참조 {sum(dangling.values())}건 · 외부 이름공간 {sum(foreign_ns.values())}건",
         "detail": f"노드 간 IRI 관계(rdf:type 제외) {iri_rel:,}건 중 그래프 안에 주어로 정의된 대상 {iri_internal:,}건. 미정의 대상 술어: " + (", ".join(f"{k} {v}" for k, v in dangling.most_common(5)) or "없음"),
         "source": [P["jsonld"]]},
        {"key": "lineage", "title": "원천값 대조(이 화면 규칙 재현)", "status": "MISMATCH" if lineage_total.get("MISMATCH") else "PARTIAL",
         "value": " · ".join(f"{k} {v:,}" for k, v in lineage_total.most_common()),
         "detail": f"계보 명세 {len(LINEAGE_SPECS)}개 × 해당 장소. PARTIAL = 정제 규칙을 이 화면이 재현하지 못한 단계 포함(예: 법정동 판정). 전수 감사 아님",
         "source": [P["raw_foodservice"], P["raw_tourapi"], "data/clean/*.csv", P["places"], P["jsonld"]]},
        {"key": "unverified", "title": "미검증·미결정", "status": "PARTIAL",
         "value": f"좌표계 미검증 장소 {sum(v for k, v in crs_places.items() if k != 'declared_wgs84'):,} · 동일성 미결정 {mc_dec.get('UNDECIDED', 0)} · 어휘표 값확인필요 {review_counts.get('값확인필요', 0)}행",
         "detail": "crsStatus 분포: " + ", ".join(f"{k} {v:,}" for k, v in crs_places.items()) + f" · 매칭 검토 기록 {len(reviews)}건",
         "source": [P["jsonld"], P["workbook"], P["match_reviews"]]},
    ]

    nodes_by_type = Counter()
    for n in doc["@graph"]:
        nodes_by_type[" + ".join(types_of(n))] += 1
    sample_stats = sample_graph_stats()
    meta = {
        "schema": SCHEMA_VERSION, "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "builder": Path(__file__).resolve().relative_to(ROOT).as_posix(),
        "scopes": {
            "full": {"label": "전체 그래프", "file": P["jsonld"], "ttl": P["ttl"], "asOf": "2026-12-04 재생성(P0~P2 수정 반영) · 미커밋 작업본, 기준 커밋 4290341",
                     "triples": n_triples, "triplesLogged": validation.get("triples"),
                     "nodes": len(doc["@graph"]), "nodesByType": dict(nodes_by_type.most_common()),
                     "placesBySrc": dict(graph_place_src), "placesTotal": len(places), "corePlaces": validation.get("core_places"),
                     "recordsBySrc": dict(rec_by_src), "typeTriples": sum(type_count.values()),
                     "iriRelations": iri_rel, "iriInternal": iri_internal, "relByCat": dict(rel_by_cat), "relByPred": dict(rel_by_pred.most_common()),
                     "directPlaceToPlace": direct_pp, "spatialRelations": n_sr, "matchCandidates": n_mc, "conditionAssertions": n_ca,
                     "contractVersion": graph_manifest.get("contract_version"), "base": graph_manifest.get("base"), "vocabulary": graph_manifest.get("vocabulary")},
            "sample": {"label": "표본 21곳", "file": P["sample_jsonld"], "asOf": "2026-11-24", "ids": sample_ids, **sample_stats,
                       "note": "기존 GDT_매핑_보기 화면의 표본. 생성 당시 그래프(jdt: 이름공간 시기)에서 뽑은 별도 산출물이라 현행 전체 그래프와 값·어휘가 다를 수 있다"},
            "midterm": {"label": "중간발표·감사 기록(참고)", "asOf": "2026-11-10 감사", "source": P["audit_kg"],
                        "triples": 438477, "places": 6481, "sharedContentIdLinks": 186, "matchCandidates": 47,
                        "note": "과거 그래프를 메모리에서 해석한 기록값. 현행 수치가 아니다"},
        },
        "flow": flow, "upset": {"sets": ["tourapi", "accessibility", "pettour"], "combos": [[list(k), v] for k, v in combos.most_common()],
                                 "basis": "place_source_links.link_basis = SHARED_CONTENT_ID (같은 contentid, decision_source ID_RULE)",
                                 "linkBasis": dict(link_basis), "candidatesBySides": [[list(k), v] for k, v in cand_sides.items()]},
        "relations": relations, "quality": quality,
        "lineageSpecs": [{k: v for k, v in s.items() if k in ("idx", "id", "src", "label", "node", "term", "raw", "raw_note", "clean", "contract", "rules", "code", "wb")}
                         for s in LINEAGE_SPECS],
        "lineageTotals": {k: dict(v) for k, v in agg.items()},
        "lineageDesc": [json.loads(k) for k, _ in sorted(desc_table.items(), key=lambda kv: kv[1])],
        "lineageLaneCols": ["spec", "rawRef", "raw", "cleanRow", "clean", "contractRow", "contract", "jsonld", "s1", "s2", "s3", "overall", "node", "desc"],
        "stepCodes": {"S": "값 동일", "R": "규칙 변환 재현 일치", "U": "차이 — 재현한 규칙으로 설명 안 됨", "N": "변환 규칙 재현 안 함(추적만)",
                      "M": "불일치", "T": "추적 불가", "-": "해당 단계 없음", "E": "값 없음(양쪽 비어 일관)"},
        "files": {k: v for k, v in P.items()},
        "rawFiles": {"raw_foodservice": P["raw_foodservice"], "raw_tourapi": P["raw_tourapi"], "raw_accessibility": P["raw_accessibility"],
                     "raw_pettour": P["raw_pettour"], "raw_parking": P["raw_parking"], "raw_barrierfree": P["raw_barrierfree"]},
        "rawRefKind": raw_ref_kind, "rawKeyCol": raw_key_col,
        "rawNotes": {"raw_tourapi": "data/raw/tourapi/tourapi_all.json(전국 원천, sha256 " + tour_meta.get("source_sha256", "")[:12] + "…)에서 군산 범위 항목을 원래 필드명 그대로 뽑은 추출본",
                     "raw_parking": "공공데이터포털 원문은 저장소에 없다. 군산 정규화 CSV가 최초 보관본",
                     "raw_foodservice": "식품안전나라 I1200 군산 조회 원문. 대표자명·전화(PRSDNT_NM·TELNO)는 화면에 싣지 않음",
                     "raw_accessibility": "KorWithService2 전국 목록 원문", "raw_pettour": "detailPetTour2 조회 원문(items[].raw)",
                     "raw_barrierfree": "원격 main 제공 무장애 음식점 CSV(보조 자료)"},
        "cleanFiles": {k: P[v] for k, v in clean_files.items()},
        "hubs": {k: {"node": v, "inDegree": hubs_in.get(k, 0)} for k, v in hubs.items()},
        "context": {"base": C.base, "prefixes": C.prefixes},
        "srcBits": SRC_BIT, "srcLabels": SRC_LABEL, "nShards": N_SHARDS,
        "privacyExcludedRawColumns": sorted(PRIVATE_RAW_COLUMNS),
    }
    write_js("meta.js", "GDTV_META", meta)

    # ── 출처 기록(DATA_PROVENANCE.json) ──
    log("입력 SHA-256")
    prov = {"generatedAt": meta["generatedAt"], "builder": meta["builder"], "outputDir": OUT.relative_to(ROOT).as_posix(),
            "inputs": [], "outputs": []}
    for k, v in P.items():
        p_ = ROOT / v
        if p_.exists():
            prov["inputs"].append({"key": k, "path": v, "bytes": p_.stat().st_size, "sha256": sha256(p_),
                                   "modified": datetime.fromtimestamp(p_.stat().st_mtime, KST).isoformat(timespec="seconds")})
        else:
            prov["inputs"].append({"key": k, "path": v, "missing": True})
    for p_ in sorted(OUT.rglob("*.js")):
        prov["outputs"].append({"path": p_.relative_to(ROOT).as_posix(), "bytes": p_.stat().st_size})
    prov["scopes"] = {k: {kk: vv for kk, vv in v.items() if kk not in ("ids", "nodesByType", "relByPred")} for k, v in meta["scopes"].items()}
    prov["notFound"] = ["GDT_JSONLD_연결성_품질감사_대시보드.html", "GDT_JSONLD_FieldChecks.csv", "GDT_JSONLD_Mapping_Review.csv",
                        "GDT_JSONLD_Candidates.csv", "GDT_JSONLD_Issues.csv", "GDT_JSONLD_감사보고서.md"]
    (REPORT_DIR / "DATA_PROVENANCE.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log(f"완료 {time.time() - t0:.0f}s · 장소 {len(places)} · 샤드 {len(shards)} · 후보 {len(cand_out)} · 매트릭스 {len(matrix)}행")


def sample_graph_stats():
    import rdflib
    from rdflib import URIRef, RDF
    g = rdflib.Graph().parse(path("sample_jsonld"), format="json-ld")
    subs = set(s for s in g.subjects() if isinstance(s, URIRef))
    iri = [t for t in g if isinstance(t[2], URIRef) and t[1] != RDF.type]
    cands = set(g.subjects(RDF.type, URIRef("https://knowledgemap.kr/kogdt/def/MatchCandidate")))
    return {"triples": len(g), "iriRelations": len(iri), "iriInternal": sum(1 for t in iri if t[2] in subs),
            "places": len(json.loads(path("sample_jsonld").read_text(encoding="utf-8"))["@graph"]), "matchCandidates": len(cands)}


def write_js(name, var, data):
    (OUT / name).write_text("window." + var + "=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
