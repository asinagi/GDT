"""
scripts/contract/jdt_contract.py
---------------------------------
JDT 데이터 계약 v1. 연결키(K1~K5), 식별자, 매칭 상태, 조건 상태, 지식그래프 관계의 단일 정의.

원칙
  - 표준 필드명은 P4 정제 계층(data/clean/*.csv)의 이름을 그대로 쓴다. 기존 파일을 대량 개명하지 않는다.
  - 정규화 계층의 K1_name~K5_category는 구형 임시 명칭이다. 지우지 않고 LEGACY_K_COLUMNS로 표준 필드에 대응시킨다.
  - 식별자는 문자열이다. 숫자로 바꾸지 않는다. 새 ID를 임의로 만들지 않고, 장소 ID는 기준 원천 레코드에서 결정적으로 정한다.
  - 동일 개체 확정(SAME)은 같은 원천 식별자 규칙이나 사람의 승인으로만 생긴다. 휴리스틱 이름·상태명으로는 생기지 않는다.
  - 조건은 명시적 근거가 있을 때만 MET/NOT_MET이다. 미수집·정보 없음·판정 불가는 필수 조건을 만족하지 않는다.

이 모듈은 외부 라이브러리를 쓰지 않는다. 검사는 scripts/contract/check_contract.py가 한다.
문서: docs/data_design/13_data_contract_v1.md
"""

import hashlib
import re
import unicodedata
from collections import Counter, defaultdict
from urllib.parse import quote

CONTRACT_VERSION = "1.0.1"

# 개정 기록. v1.0.1은 v1.0.0과 하위 호환이다(기존 필드·상태·함수의 의미를 바꾸지 않고 추가만 한다).
CONTRACT_CHANGELOG = [
    ("1.0.0", "2026-11-02", "최초 정의(S2-A)"),
    ("1.0.1", "2026-11-03", "S2-B1 실제 적용 중 보완: 조건 적용 대상(분모) 명시, 원천별 관측과 장소 판정 분리·충돌 해소 규칙, "
                            "반려동물 요구 수준(ANY_AREA·ALL_AREAS), 매칭 평가 이력 분리, 사람 검토 기록 검증, "
                            "주차장 ID 등록부(파일 순서로 만든 parking_id 고정), 사유 코드 CONFLICTING_OBSERVATIONS 추가"),
]

# ───────────────────────── 공통: NULL·불리언 ─────────────────────────
# 값으로 쓰면 안 되는 문자열. "NA"는 넣지 않는다: TourAPI 분류체계 lclsSystm1의 정상 코드(자연)다.
NULL_TOKENS = {"None", "none", "nan", "NaN", "NULL", "null", "N/A"}
CANONICAL_BOOL = {"Y", "N"}             # 계약 불리언. 빈 값은 '모름'(NULL)
LEGACY_BOOL = {"True": "Y", "False": "N", "true": "Y", "false": "N", "1": "Y", "0": "N"}


def to_bool(value: str) -> str:
    """구형 불리언 표기를 계약 표기(Y/N/빈 값)로 읽는다. 해석할 수 없으면 ValueError."""
    v = (value or "").strip()
    if v == "" or v in CANONICAL_BOOL:
        return v
    if v in LEGACY_BOOL:
        return LEGACY_BOOL[v]
    raise ValueError(f"불리언으로 해석할 수 없는 값: {v!r}")


# ───────────────────────── 1. 연결키 K1~K5 ─────────────────────────
LINKING_KEYS = {
    "K1": "행정구역·법정동코드",
    "K2": "좌표 및 좌표계",
    "K3": "주소",
    "K4": "시간",
    "K5": "분류",
}

# 열거형
K1_CODE_LEVELS = ["ri", "dong", "eupmyeon", "sigungu", "sido", ""]
K1_MATCH_STATUS = ["EXACT", "PARTIAL", "AMBIGUOUS", "UNMATCHED", "MISSING"]
K2_STATUS = ["ok", "missing", "out_of_range", "parse_error"]
K2_CRS_STATUS = ["declared_wgs84", "assumed_wgs84_unverified", ""]
K3_ADDR_TYPES = ["road", "jibun", "admin_only", "sigungu_only", "unknown", "missing"]
K3_OFFICIAL_VALIDATION = ["not_validated", "validated", "failed"]
K4_STATUS = ["ok", "parse_error", "missing", "no_time_field"]
K4_TIME_SEMANTICS = {
    "CONTENT_CREATED": "원천 콘텐츠 등록 시각",
    "CONTENT_MODIFIED": "원천 콘텐츠 수정 시각(영업시간 아님)",
    "LICENSE_DATE": "인허가일",
    "RECORD_CREATED": "원천 레코드 생성 시각(의미 미검증)",
    "BATCH_UPDATED": "원천 일괄 갱신 시각(업소별 최신성 아님)",
    "DATA_REFERENCE_DATE": "데이터 기준일",
    "OPERATING_HOURS": "운영시간",
}

# 표준 필드: (필드명, 연결키, 자료형, NULL 정책, 설명). 자료형은 CHECKERS의 키.
STANDARD_FIELDS = [
    ("area_code", "K1", "code10", "빈 값=코드 미확정", "주소로 확인한 가장 상세한 법정동코드(주소로 시군구를 못 찾은 TourAPI 계열은 원천 법정동 시군구 코드, 정제 R04f). 수준은 k1_code_level"),
    ("k1_code_level", "K1", "enum:K1_CODE_LEVELS", "빈 값=판정 불가", "area_code의 행정 수준"),
    ("k1_match_status", "K1", "enum:K1_MATCH_STATUS", "필수", "주소→법정동 판정 결과"),
    ("k1_beopjeong_code", "K1", "code10", "EXACT일 때만 값", "동·리 수준으로 확정한 법정동코드"),
    ("k1_sigungu_code", "K1", "code10", "빈 값=시군구 미확정", "시군구 수준 법정동코드"),
    ("tourapi_area_code", "K1-source", "legacy_area_code", "빈 값=원천에 없음", "원천 구 지역코드(areacode). 법정동코드가 아님"),
    ("tourapi_sigungu_code", "K1-source", "legacy_area_code", "빈 값=원천에 없음", "원천 구 시군구코드(sigungucode). 법정동코드가 아님"),
    ("tourapi_ldong_regn_cd", "K1-source", "ldong_regn", "빈 값=원천에 없음", "원천 법정동 시도 코드(2자리)"),
    ("tourapi_ldong_signgu_cd", "K1-source", "ldong_signgu", "빈 값=원천에 없음", "원천 법정동 시군구 코드(3자리)"),
    ("lat", "K2", "lat", "빈 값=좌표 없음(routable=N)", "위도, 십진 도, 소수 6자리"),
    ("lng", "K2", "lng", "빈 값=좌표 없음(routable=N)", "경도, 십진 도, 소수 6자리"),
    ("k2_status", "K2", "enum:K2_STATUS", "필수", "좌표 검증 결과"),
    ("k2_crs_status", "K2", "enum:K2_CRS_STATUS", "빈 값=좌표 없음", "좌표계 근거 수준. 좌표계는 EPSG:4326으로 가정"),
    ("routable", "K2", "bool", "필수", "거리 계산 가능 여부"),
    ("addr", "K3", "text", "빈 값=주소 없음", "원천 주소 원문(공백·NFC 정리)"),
    ("addr_norm", "K3", "text", "빈 값=주소 없음", "정규화 주소"),
    ("k3_addr_type", "K3", "enum:K3_ADDR_TYPES", "필수", "주소 상세 수준"),
    ("k3_official_validation", "K3", "enum:K3_OFFICIAL_VALIDATION", "필수", "공식 주소 검증 여부"),
    ("k4_*_iso", "K4", "iso8601_local", "빈 값=값 없음 또는 변환 실패", "시간대 없는 ISO-8601. 의미는 K4_FIELD_SEMANTICS"),
    ("k4_*_status", "K4", "enum:K4_STATUS", "필수", "시간 변환 결과"),
    ("k5_skos_concept_id", "K5", "concept", "필수", "JDT 분류 개념 ID(data/metadata/k5_category_skos_map.csv)"),
    ("k5_skos_label_ko", "K5", "text", "필수", "분류 한글 라벨"),
    ("k5_parent", "K5", "concept_or_empty", "빈 값=최상위", "상위 개념"),
]

# K4 필드별 시간 의미(데이터셋 → 필드 → 의미)
K4_FIELD_SEMANTICS = {
    "TourAPI": {"k4_created_iso": "CONTENT_CREATED", "k4_modified_iso": "CONTENT_MODIFIED"},
    "Accessibility": {"k4_created_iso": "CONTENT_CREATED", "k4_modified_iso": "CONTENT_MODIFIED"},
    "Foodservice": {"k4_license_date_iso": "LICENSE_DATE", "k4_created_iso": "RECORD_CREATED",
                    "k4_last_updated_iso": "BATCH_UPDATED"},
    "Parking": {"k4_data_ref_date_iso": "DATA_REFERENCE_DATE",
                "weekday_open": "OPERATING_HOURS", "weekday_close": "OPERATING_HOURS",
                "saturday_open": "OPERATING_HOURS", "saturday_close": "OPERATING_HOURS",
                "holiday_open": "OPERATING_HOURS", "holiday_close": "OPERATING_HOURS"},
    "PetTour": {},
}

# 구형 임시 연결키 컬럼(정규화·필터 계층) → 표준 필드. 값 의미는 실제 파일로 확인했다(2026-11-02).
LEGACY_K_COLUMNS = {
    "K1_name": {"standard": "name_norm", "official_key": None,
                "meaning": "정규화 장소명(normalized_name과 같음). 공식 K1(행정구역)이 아니다"},
    "K2_address": {"standard": "addr", "official_key": "K3",
                   "meaning": "주소 문자열(address와 같음). 공식 정의에서는 K3"},
    "K3_latitude": {"standard": "lat", "official_key": "K2",
                    "meaning": "위도 문자열(latitude와 같음). 공식 정의에서는 K2"},
    "K4_longitude": {"standard": "lng", "official_key": "K2",
                     "meaning": "경도 문자열(longitude와 같음). 공식 정의에서는 K2"},
    "K5_category": {"standard": "category_source", "official_key": "K5",
                    "meaning": "원천별 거친 분류. 파일마다 의미가 다르다(K5_LEGACY_SEMANTICS). k5_skos_concept_id가 아니다"},
}
# K5_category의 파일별 실제 의미(같은 이름, 다른 의미 — 계약 충돌로 기록)
K5_LEGACY_SEMANTICS = {
    "normalized_category_label": "TourAPI·무장애·주차장·반려동물 정규화본: food/tourist_attraction 등 영문 라벨",
    "coarse_food_only": "Foodservice 정규화본: 모든 업소가 food (일반·휴게·제과 구분 소실)",
    "contenttypeid_code": "지역별 관광명소 500건: TourAPI contenttypeid 숫자 코드",
}
# 구형 K5 값이 기대되는 열 → 의미 종류
K5_LEGACY_EXPECTATION = {
    "normalized_category": "normalized_category_label",
    "contenttypeid": "contenttypeid_code",
    "food": "coarse_food_only",
}
# 정규화 계층에서 구 지역코드 칸에 법정동 코드가 섞였던 원천(구형 동작). S2-B2에서 고쳤고 C03L이 재발을 막는다.
LEGACY_MIXED_AREA_CODE = {"data/normalized/accessibility_normalized.csv":
                          "S2-B2 전에는 areacode가 비면 lDongRegnCd로 채움(5,637행). 지금은 source_region_codes로 체계별 열에 둔다"}
# 정규화 계층의 원천 지역코드 열 → (원천 키, 자료형). 구 지역코드와 법정동 코드를 다른 열에 두고,
# 한쪽이 비어도 다른 체계의 값으로 채우지 않는다.
NORMALIZED_REGION_FIELDS = {
    "area_code": ("areacode", "legacy_area_code"),
    "sigungu_code": ("sigungucode", "legacy_area_code"),
    "ldong_regn_cd": ("lDongRegnCd", "ldong_regn"),
    "ldong_signgu_cd": ("lDongSignguCd", "ldong_signgu"),
}


def source_region_codes(item: dict) -> dict:
    """원천 항목의 지역코드를 체계별 열로 옮긴다. 값은 문자열 그대로(NFC·앞뒤 공백 정리), 빈 값은 빈 값으로 둔다."""
    return {col: normalize_source_id(item.get(key) or "") for col, (key, _) in NORMALIZED_REGION_FIELDS.items()}


FIELD_CHECKERS = {
    "code10": lambda v: v == "" or bool(re.fullmatch(r"\d{10}", v)),
    "legacy_area_code": lambda v: v == "" or bool(re.fullmatch(r"\d{1,2}", v)),
    "ldong_regn": lambda v: v == "" or bool(re.fullmatch(r"\d{2}", v)),
    "ldong_signgu": lambda v: v == "" or bool(re.fullmatch(r"\d{3}", v)),
    "lat": lambda v: v == "" or (re.fullmatch(r"-?\d+(\.\d+)?", v) is not None and 33 <= float(v) <= 39),
    "lng": lambda v: v == "" or (re.fullmatch(r"-?\d+(\.\d+)?", v) is not None and 124 <= float(v) <= 132),
    "bool": lambda v: v in CANONICAL_BOOL,
    "iso8601_local": lambda v: v == "" or bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{1,6})?)?", v)),
    "concept": lambda v: bool(re.fullmatch(r"JDT:[a-z_]+", v)),
    "concept_or_empty": lambda v: v == "" or bool(re.fullmatch(r"JDT:[a-z_]+", v)),
    "text": lambda v: v not in NULL_TOKENS,
}
ENUMS = {"K1_CODE_LEVELS": K1_CODE_LEVELS, "K1_MATCH_STATUS": K1_MATCH_STATUS, "K2_STATUS": K2_STATUS,
         "K2_CRS_STATUS": K2_CRS_STATUS, "K3_ADDR_TYPES": K3_ADDR_TYPES,
         "K3_OFFICIAL_VALIDATION": K3_OFFICIAL_VALIDATION, "K4_STATUS": K4_STATUS}


def check_field(dtype: str, value: str) -> bool:
    if dtype.startswith("enum:"):
        return value in ENUMS[dtype[5:]]
    return FIELD_CHECKERS[dtype](value)


# ───────────────────────── 2. 식별자 ─────────────────────────
# 원천 코드: 원천 레코드 키와 IRI 경로에 쓴다. 바꾸지 않는다.
SOURCES = {
    "tourapi": {"dataset_id": "TOURAPI-KR-20261006", "id_pattern": r"\d+", "clean": "tour_spots.csv",
                "legacy_names": ["DS-TOURAPI", "TourAPI", "TOUR_API"]},
    "accessibility": {"dataset_id": "ACCESSIBILITY-KR-20261007", "id_pattern": r"\d+", "clean": "accessibility.csv",
                      "legacy_names": ["DS-ACCESSIBILITY", "Accessibility", "KOR_WITH_SERVICE2"]},
    "pettour": {"dataset_id": "TOURAPI-GUNSAN-PET-20261006", "id_pattern": r"\d+", "clean": "pet_tour.csv",
                "legacy_names": ["DS-PET", "PetTour", "Pet Tour"]},
    "foodservice": {"dataset_id": "FOODSERVICE-KR-20261006", "id_pattern": r"\d{16}", "clean": "foodservice.csv",
                    "legacy_names": ["DS-FOODSERVICE", "Foodservice", "FOOD_SAFETY_I1200"]},
    "parking": {"dataset_id": "PARKING-GUNSAN-20260417", "id_pattern": r"PARK-\d{4}", "clean": "parking.csv",
                "legacy_names": ["DS-PARKING", "Parking", "PUBLIC_DATA_PORTAL"]},
}
LEGACY_SOURCE_NAME = {n: code for code, s in SOURCES.items() for n in s["legacy_names"]}

# 장소의 기준(anchor) 원천 우선순위. accessibility·pettour는 TourAPI contentid를 공유하는 보조 원천이라 기준이 되지 않는다.
ANCHOR_PRECEDENCE = ["tourapi", "foodservice", "parking"]
ATTRIBUTE_SOURCES = {"accessibility": "tourapi", "pettour": "tourapi"}  # 같은 contentid의 TourAPI 장소에 붙는다

PLACE_LIFECYCLE = ["ACTIVE", "MERGED", "SPLIT", "RETIRED"]  # MERGED·RETIRED ID는 재사용하지 않고 이력으로 남긴다
SOURCE_RECORD_LIFECYCLE = ["PRESENT", "WITHDRAWN_AT_SOURCE", "OUT_OF_SCOPE"]

ID_DAMAGE = ["OK", "FLOAT_SUFFIX_REPAIRABLE", "FLOAT_SUFFIX_UNRESOLVED", "SCIENTIFIC_NOTATION",
             "WHITESPACE", "PATTERN_MISMATCH", "EMPTY"]


def normalize_source_id(value) -> str:
    """원천 식별자 문자열 정리: NFC, 앞뒤 공백 제거. 숫자 변환은 하지 않는다."""
    return unicodedata.normalize("NFC", "" if value is None else str(value)).strip()


def diagnose_source_id(value: str, source: str, known_ids=None) -> tuple:
    """(손상 유형, 제안 값). 'x.0'은 원천 식별자 집합에 정수부가 있을 때만 복구 가능으로 본다."""
    raw = "" if value is None else str(value)
    v = normalize_source_id(raw)
    pat = SOURCES[source]["id_pattern"]
    if v == "":
        return "EMPTY", ""
    if raw != v:
        return "WHITESPACE", v
    if re.fullmatch(r"\d+(\.\d+)?[eE][+-]?\d+", v):
        return "SCIENTIFIC_NOTATION", ""  # 자릿수 손실 가능 — 자동 복구하지 않는다
    m = re.fullmatch(r"(\d+)\.0+", v)
    if m:
        cand = m.group(1)
        if known_ids is not None and cand in known_ids and re.fullmatch(pat, cand):
            return "FLOAT_SUFFIX_REPAIRABLE", cand
        return "FLOAT_SUFFIX_UNRESOLVED", ""
    if not re.fullmatch(pat, v):
        return "PATTERN_MISMATCH", ""
    return "OK", v


def source_record_key(source: str, source_id: str) -> str:
    """원천 레코드 키 'tourapi:2605528'. 같은 contentid라도 원천(서비스)이 다르면 다른 레코드다."""
    sid = normalize_source_id(source_id)
    if source not in SOURCES or not re.fullmatch(SOURCES[source]["id_pattern"], sid):
        raise ValueError(f"원천 식별자 형식 위반: {source}:{sid!r}")
    return f"{source}:{sid}"


def place_id_for(anchor_source: str, anchor_source_id: str) -> str:
    """장소 ID 'P-tourapi-2605528'. 기준 원천 레코드에서 결정적으로 정한다(순번·해시·임의값 없음)."""
    if anchor_source not in ANCHOR_PRECEDENCE:
        raise ValueError(f"기준 원천이 될 수 없음: {anchor_source}")
    key = source_record_key(anchor_source, anchor_source_id)
    return "P-" + key.replace(":", "-")


def anchor_for(source: str, source_id: str) -> tuple:
    """원천 레코드가 붙을 기준 원천. 보조 원천은 같은 contentid의 TourAPI 장소를 가리킨다."""
    return ATTRIBUTE_SOURCES.get(source, source), normalize_source_id(source_id)


def surviving_place_id(place_ids: list) -> str:
    """승인된 병합에서 남는 장소 ID: 기준 원천 우선순위, 같은 원천이면 문자열 순서가 앞선 것."""
    def rank(pid):
        _, src, sid = pid.split("-", 2)
        return (ANCHOR_PRECEDENCE.index(src), sid)
    return sorted(place_ids, key=rank)[0]


IRI_TEMPLATES = {
    "place": "{base}/place/{source}/{source_id}",
    "source_record": "{base}/source/{source}/{source_id}",
    "admin_area": "{base}/admin/{code10}",
    "concept": "{base}/concept/{concept_name}",
    "condition": "{base}/place/{source}/{source_id}/condition/{condition}",
    "match_candidate": "{base}/candidate/{candidate_id}",
    "spatial_relation": "{base}/relation/{relation_id}",
}


def iri(kind: str, base: str = "{BASE}", **parts) -> str:
    safe = {k: quote(str(v), safe="") for k, v in parts.items()}
    return IRI_TEMPLATES[kind].format(base=base, **safe)


def pair_id(left_key: str, right_key: str, kind: str) -> str:
    """후보·관계 ID: 두 원천 레코드 키와 관계 종류의 SHA-1 앞 16자리(순서 무관, 결정적)."""
    a, b = sorted([left_key, right_key])
    return hashlib.sha1(f"{kind}|{a}|{b}".encode("utf-8")).hexdigest()[:16]


# ───────────────────────── 3. 매칭 상태 ─────────────────────────
RELATION_KINDS = {
    "SHARED_CONTENT_ID": "같은 원천 체계의 같은 식별자(TourAPI contentid)를 쓰는 원천 레코드 연결",
    "IDENTITY_CANDIDATE": "서로 다른 원천 레코드가 같은 장소일 수 있다는 후보",
    "NO_CANDIDATE": "기준을 넘는 후보를 찾지 못함(다르다는 판정이 아님)",
    "SPATIAL_NEARBY": "공간적 근접 관계(동일성 아님)",
}
MATCH_BASIS = ["ID_EXACT", "NAME_DISTANCE_HEURISTIC", "NAME_PROXIMITY_HEURISTIC", "DISTANCE_ONLY", "NONE"]
CONFIDENCE_GRADES = ["HIGH", "MEDIUM", "LOW", "NONE"]
IDENTITY_DECISIONS = ["SAME", "DIFFERENT", "UNDECIDED"]
DECISION_SOURCES = ["ID_RULE", "HUMAN_REVIEW", "NONE"]
REVIEW_STATES = ["NOT_REVIEWED", "APPROVED", "REJECTED", "ON_HOLD"]
MATCH_EVALUATION = ["EVALUATED", "NOT_EVALUATED"]

# 구형 상태 → 새 모델. (relation_kind, basis, confidence_grade, ambiguous, identity_decision, decision_source)
LEGACY_STATUS_MAP = {
    "CONFIRMED": ("SHARED_CONTENT_ID", "ID_EXACT", "HIGH", "N", "SAME", "ID_RULE"),
    "HIGH_CONFIDENCE": ("IDENTITY_CANDIDATE", "NAME_DISTANCE_HEURISTIC", "HIGH", "N", "UNDECIDED", "NONE"),
    "EXACT_MATCH": ("IDENTITY_CANDIDATE", "NAME_DISTANCE_HEURISTIC", "HIGH", "N", "UNDECIDED", "NONE"),
    "HIGH_CONFIDENCE_MATCH": ("IDENTITY_CANDIDATE", "NAME_DISTANCE_HEURISTIC", "HIGH", "N", "UNDECIDED", "NONE"),
    "REVIEW": ("IDENTITY_CANDIDATE", "NAME_DISTANCE_HEURISTIC", "MEDIUM", "N", "UNDECIDED", "NONE"),
    "AMBIGUOUS": ("IDENTITY_CANDIDATE", "NAME_DISTANCE_HEURISTIC", "MEDIUM", "Y", "UNDECIDED", "NONE"),
    "NO_MATCH": ("NO_CANDIDATE", "NONE", "NONE", "N", "UNDECIDED", "NONE"),
    "CANDIDATE": ("SPATIAL_NEARBY", "DISTANCE_ONLY", "NONE", "N", "UNDECIDED", "NONE"),
}
LEGACY_STATUS_NOTES = {
    "EXACT_MATCH": "이름 완전 일치 + 거리 기준의 휴리스틱이다. 식별자 일치가 아니므로 SAME이 아니다",
    "HIGH_CONFIDENCE": "휴리스틱 신뢰 등급일 뿐 동일성 확정이 아니다",
    "CONFIRMED": "contentid가 같은 원천 레코드끼리만 해당. 같은 장소의 서로 다른 원천 레코드를 연결한다",
    "CANDIDATE": "주차장 근접 후보. 동일성 관계가 아니라 공간 관계다",
}


def map_legacy_status(status: str, match_method: str = "") -> dict:
    """구형 상태를 새 매칭 모델로 바꾼다. 알 수 없는 상태는 KeyError(침묵하지 않는다)."""
    kind, basis, grade, amb, ident, dsrc = LEGACY_STATUS_MAP[status]
    if status == "CONFIRMED" and not match_method.startswith("contentid_exact"):
        raise ValueError(f"CONFIRMED인데 식별자 일치가 아님: {match_method}")
    if basis == "NAME_DISTANCE_HEURISTIC" and "proximity_latin_name" in match_method:
        basis = "NAME_PROXIMITY_HEURISTIC"
    return {"relation_kind": kind, "basis": basis, "confidence_grade": grade, "ambiguous": amb,
            "identity_decision": ident, "decision_source": dsrc, "review_state": "NOT_REVIEWED",
            "reviewer": "", "reviewed_at": "", "legacy_status": status}


def identity_is_valid(rec: dict) -> bool:
    """SAME은 식별자 규칙(ID_EXACT) 또는 검토자·시각이 있는 승인으로만 허용한다. REVIEW·AMBIGUOUS 출신은 승인 없이 SAME 불가."""
    if rec["identity_decision"] != "SAME":
        return True
    if rec["decision_source"] == "ID_RULE":
        return rec["basis"] == "ID_EXACT" and rec["relation_kind"] == "SHARED_CONTENT_ID"
    if rec["decision_source"] == "HUMAN_REVIEW":
        return rec["review_state"] == "APPROVED" and bool(rec.get("reviewer")) and bool(rec.get("reviewed_at"))
    return False


# ───────────────────────── 4. 조건 상태 ─────────────────────────
CONDITION_STATUS = {
    "MET": "조건 충족이 원천에 명시적으로 있음",
    "NOT_MET": "조건 미충족이 원천에 명시적으로 있음",
    "INDETERMINATE": "자료는 있으나 충족 여부를 판정할 수 없음(의미 미검증, 원문 미해석 등)",
    "NO_INFORMATION": "조회·대조는 했으나 해당 정보가 없음(미확인)",
    "NOT_COLLECTED": "상세 자료를 수집하지 않았거나 이 장소에 대한 원천이 없음(미수집)",
}
CONDITION_TYPES = {
    "ACCESSIBILITY": "무장애 항목별(acc_<항목>). 항목 28개",
    "PET_ACCOMPANY": "반려동물 동반",
    "PUBLIC_PARKING_WITHIN_300M": "직선 300m 안 공영주차장(전용 주차장 아님)",
    "OPERATING_HOURS": "운영시간",
}
REASON_CODES = {
    "ACC_TEXT_PRESENT": "무장애 원문이 있음. 원문을 해석하지 않아 충족 여부 미판정",
    "ACC_FIELD_EMPTY_AFTER_FETCH": "무장애 상세를 받았으나 해당 항목이 비어 있음",
    "ACC_DETAIL_NOT_COLLECTED": "무장애 상세를 받지 않음",
    "ACC_NOT_IN_SOURCE": "무장애 원천 목록에 이 장소가 없음",
    "PET_EXPLICIT_ALLOWED": "반려동물 동반 가능이 명시됨",
    "PET_EXPLICIT_NOT_ALLOWED": "반려동물 동반 불가가 명시됨",
    "PET_TEXT_UNCLASSIFIED": "반려동물 정보가 있으나 동반 가능 여부 문구를 분류하지 못함",
    "PET_NO_DATA": "detailPetTour2 조회 결과 정보 없음(동반 불가가 아님)",
    "PET_NOT_QUERIED": "반려동물 상세를 조회하지 않음",
    "PET_SOURCE_MEANING_UNVERIFIED": "Foodservice PET_OUTIN_YN 값의 공식 의미 미검증",
    "PET_FIELD_EMPTY": "Foodservice PET_OUTIN_YN 값 없음",
    "PET_NO_SOURCE": "이 장소 유형에 반려동물 원천 없음(v1.0.1부터 쓰지 않음: 주차장은 반려동물 조건의 적용 대상이 아님)",
    "PARKING_CANDIDATE_CRS_DECLARED": "300m 안 공영주차장 후보가 있고 양쪽 좌표계 선언이 확인됨(전용 주차장 아님)",
    "PARKING_CANDIDATE_CRS_UNVERIFIED": "300m 안 공영주차장 후보가 있으나 좌표계 미확인 거리",
    "PARKING_NO_CANDIDATE": "알려진 공영주차장 중 300m 안 후보 없음(민영·건물 주차는 모름)",
    "PARKING_NOT_ROUTABLE": "좌표가 없어 거리 계산 불가",
    "HOURS_NO_SOURCE_FIELD": "운영시간 원천 필드 없음(콘텐츠 수정 시각은 운영시간이 아님)",
    "HOURS_SOURCE_UNIFORM_UNVERIFIED": "원천 운영시각이 있으나 전 행 동일 값으로 검증되지 않음",
    "CONFLICTING_OBSERVATIONS": "원천별 관측이 서로 MET·NOT_MET으로 충돌해 장소 단위로 판정하지 않음(v1.0.1)",
}
PET_ALLOWED_PATTERNS = (re.compile(r"(전\s*구역|일부\s*구역)\s*동반\s*가능"), re.compile(r"동반\s*가능"))
PET_NOT_ALLOWED_PATTERN = re.compile(r"동반\s*불가")
PARKING_RADIUS_M = 300


def satisfies_required(status: str) -> bool:
    """필수 조건은 MET만 만족한다. 판정 불가·정보 없음·미수집은 만족하지 않는다."""
    if status not in CONDITION_STATUS:
        raise ValueError(f"알 수 없는 조건 상태: {status}")
    return status == "MET"


def condition(status, reason, source_key="", source_field="", raw_value="", qualifier="") -> dict:
    if status not in CONDITION_STATUS or reason not in REASON_CODES:
        raise ValueError(f"조건 상태·사유 코드 위반: {status}/{reason}")
    return {"status": status, "reason": reason, "source_record_key": source_key, "source_field": source_field,
            "raw_value": raw_value, "qualifier": qualifier}


def accessibility_condition(acc_row, feature: str) -> dict:
    """무장애 항목 하나. acc_*_available=True는 '원문 있음'일 뿐 시설 존재가 아니다."""
    if acc_row is None:
        return condition("NOT_COLLECTED", "ACC_NOT_IN_SOURCE")
    key = source_record_key("accessibility", acc_row["content_id"])
    raw = acc_row.get(f"acc_{feature}_raw", "")
    if acc_row.get("detail_status") != "fetched":
        return condition("NOT_COLLECTED", "ACC_DETAIL_NOT_COLLECTED", key, "detail_status", acc_row.get("detail_status", ""))
    if raw.strip():
        return condition("INDETERMINATE", "ACC_TEXT_PRESENT", key, f"acc_{feature}_raw", raw)
    return condition("NO_INFORMATION", "ACC_FIELD_EMPTY_AFTER_FETCH", key, f"acc_{feature}_raw", "")


def tourapi_pet_condition(pet_row) -> dict:
    """반려동물(TourAPI 계열). NO_DATA는 동반 불가가 아니다."""
    if pet_row is None:
        return condition("NOT_COLLECTED", "PET_NOT_QUERIED")
    key = source_record_key("pettour", pet_row["content_id"])
    status = pet_row.get("pet_data_status", "")
    text = pet_row.get("acmpy_type", "")
    if status == "NO_DATA":
        return condition("NO_INFORMATION", "PET_NO_DATA", key, "pet_data_status", status)
    if status == "AVAILABLE":
        if PET_NOT_ALLOWED_PATTERN.search(text):
            return condition("NOT_MET", "PET_EXPLICIT_NOT_ALLOWED", key, "acmpy_type", text)
        m = PET_ALLOWED_PATTERNS[0].search(text)
        if m:
            return condition("MET", "PET_EXPLICIT_ALLOWED", key, "acmpy_type", text,
                             "ALL_AREAS" if m.group(1).replace(" ", "") == "전구역" else "PARTIAL_AREAS")
        return condition("INDETERMINATE", "PET_TEXT_UNCLASSIFIED", key, "acmpy_type", text)
    return condition("INDETERMINATE", "PET_TEXT_UNCLASSIFIED", key, "pet_data_status", status)


def foodservice_pet_condition(fs_row) -> dict:
    """Foodservice PET_OUTIN_YN(정제본 pet_allowed). Y·N 모두 공식 의미 검증 전까지 판정하지 않는다."""
    key = source_record_key("foodservice", fs_row["content_id"])
    v = fs_row.get("pet_allowed", "")
    if v == "":
        return condition("NO_INFORMATION", "PET_FIELD_EMPTY", key, "pet_allowed", "")
    return condition("INDETERMINATE", "PET_SOURCE_MEANING_UNVERIFIED", key, "pet_allowed", v)


def parking_condition(place_row, place_source: str, candidates: list) -> dict:
    """근접 공영주차장. 후보가 있어도 전용 주차장이 아니며, 좌표계 미확인 거리는 판정하지 않는다."""
    key = source_record_key(place_source, place_row["content_id"])
    if place_row.get("routable") != "Y":
        return condition("NOT_COLLECTED", "PARKING_NOT_ROUTABLE", key, "routable", place_row.get("routable", ""))
    near = [c for c in candidates if float(c["distance_m"]) <= PARKING_RADIUS_M]
    if not near:
        return condition("NO_INFORMATION", "PARKING_NO_CANDIDATE", key, "parking_nearby_candidates", "0")
    if all(c["distance_confidence"] == "crs_declared_both" for c in near):
        return condition("MET", "PARKING_CANDIDATE_CRS_DECLARED", key, "parking_nearby_candidates", str(len(near)))
    return condition("INDETERMINATE", "PARKING_CANDIDATE_CRS_UNVERIFIED", key, "parking_nearby_candidates",
                     f"{len(near)}; 최단 {min(float(c['distance_m']) for c in near):.1f}m")


def hours_condition(place_source: str, place_row) -> dict:
    """운영시간. 콘텐츠 수정 시각(k4_modified_iso)은 운영시간이 아니다."""
    key = source_record_key(place_source, place_row["content_id"])
    if place_source == "parking" and place_row.get("weekday_open"):
        return condition("INDETERMINATE", "HOURS_SOURCE_UNIFORM_UNVERIFIED", key, "weekday_open~holiday_close",
                         f"{place_row.get('weekday_open')}~{place_row.get('weekday_close')}")
    return condition("NOT_COLLECTED", "HOURS_NO_SOURCE_FIELD", key)


# ───────────────────────── 5. 지식그래프 관계 ─────────────────────────
KG_CLASSES = {
    "jdt:Place": "실제 장소. IRI는 기준 원천 레코드에서 정한다",
    "jdt:SourceRecord": "원천 시스템의 레코드. 장소와 구분한다",
    "jdt:AdminArea": "법정동(시군구·읍면동·리). IRI는 10자리 코드",
    "skos:Concept": "K5 분류 개념",
    "jdt:ConditionAssertion": "장소의 조건 상태 단언(상태·사유·근거 원천 레코드)",
    "jdt:MatchCandidate": "동일성 후보(확정 아님). 상태·근거·검토 이력을 가진다",
    "jdt:SpatialRelation": "공간 관계(근접 공영주차장 등). 동일성 아님",
}
KG_PROPERTIES = {
    "jdt:hasSourceRecord": ("jdt:Place", "jdt:SourceRecord", "장소–원천 레코드 연결(PLACE SOURCE LINK)"),
    "prov:wasDerivedFrom": ("any", "jdt:SourceRecord", "값·단언의 출처"),
    "jdt:inAdminArea": ("jdt:Place", "jdt:AdminArea", "장소–행정구역. 수준은 jdt:adminLevel"),
    "jdt:category": ("jdt:Place", "skos:Concept", "장소–분류"),
    "jdt:hasCondition": ("jdt:Place", "jdt:ConditionAssertion", "장소–조건(무장애·반려동물·주차·운영시간)"),
    "jdt:candidateLeft": ("jdt:MatchCandidate", "jdt:SourceRecord", "후보의 한쪽 원천 레코드"),
    "jdt:candidateRight": ("jdt:MatchCandidate", "jdt:SourceRecord", "후보의 다른 쪽 원천 레코드"),
    "jdt:relationSubject": ("jdt:SpatialRelation", "jdt:Place", "공간 관계의 기준 장소"),
    "jdt:relationObject": ("jdt:SpatialRelation", "jdt:Place", "공간 관계의 대상(주차장 장소)"),
    "jdt:mergedInto": ("jdt:Place", "jdt:Place", "승인된 병합으로 사라진 장소 ID → 남은 장소 ID(이력)"),
}
KG_RULES = [
    "owl:sameAs는 원천 레코드 사이에 쓰지 않는다. 같은 장소는 같은 jdt:Place에 jdt:hasSourceRecord로 묶는다",
    "휴리스틱 후보는 jdt:MatchCandidate 노드로만 표현한다. 승인 전에는 장소를 합치지 않는다",
    "주차장 근접은 jdt:SpatialRelation이다. 동일성·소유 관계로 표현하지 않는다",
    "조건은 jdt:ConditionAssertion으로 상태와 근거를 함께 둔다. 불리언 속성 하나로 줄이지 않는다",
]


# ───────────────────────── 6. v1.0.1: 조건 적용 대상·원천별 관측·장소 판정 ─────────────────────────
# 조건별 적용 대상(기준 원천 = 장소 유형). 적용 대상이 아닌 장소에는 조건 단언을 만들지 않는다.
# 적용 대상이 아닌 것을 NOT_COLLECTED나 NOT_MET으로 바꾸지 않는다.
CONDITION_APPLICABILITY = {
    "ACCESSIBILITY": {"applies_to": ["tourapi", "foodservice"],
                      "excluded": {"parking": "주차장은 방문 목적지가 아니다. 장애인 주차구역은 주차장 속성(disabled_parking)이다"}},
    "PET_ACCOMPANY": {"applies_to": ["tourapi", "foodservice"],
                      "excluded": {"parking": "반려동물 동반은 방문 목적지의 조건이다"}},
    "PUBLIC_PARKING_WITHIN_300M": {"applies_to": ["tourapi", "foodservice"],
                                   "excluded": {"parking": "주차장 자신에게 근접 주차장 조건을 적용하지 않는다"}},
    "OPERATING_HOURS": {"applies_to": ["tourapi", "foodservice", "parking"], "excluded": {}},
}
# 관측이 하나도 없는 적용 대상 장소의 판정 사유(조건 종류, 장소 유형). 목록에 없는 조합에서 관측이 없으면 오류다.
NO_OBSERVATION_REASON = {
    ("ACCESSIBILITY", "tourapi"): "ACC_NOT_IN_SOURCE",
    ("ACCESSIBILITY", "foodservice"): "ACC_NOT_IN_SOURCE",
    ("PET_ACCOMPANY", "tourapi"): "PET_NOT_QUERIED",
    ("PUBLIC_PARKING_WITHIN_300M", "tourapi"): "PARKING_NOT_ROUTABLE",
    ("PUBLIC_PARKING_WITHIN_300M", "foodservice"): "PARKING_NOT_ROUTABLE",
    ("OPERATING_HOURS", "tourapi"): "HOURS_NO_SOURCE_FIELD",
    ("OPERATING_HOURS", "foodservice"): "HOURS_NO_SOURCE_FIELD",
    ("OPERATING_HOURS", "parking"): "HOURS_NO_SOURCE_FIELD",
}
NON_DECISIVE_PRECEDENCE = ["INDETERMINATE", "NO_INFORMATION", "NOT_COLLECTED"]  # 앞쪽이 더 많은 정보를 담은 상태
QUALIFIER_RESTRICTIVENESS = {"PET_ACCOMPANY": ["PARTIAL_AREAS", "ALL_AREAS"]}  # 앞쪽이 더 제한적
CONFLICT_TYPES = ["NONE", "STATUS", "QUALIFIER"]
RESOLUTION_RULES = {
    "NO_OBSERVATION": "관측 없음 → NOT_COLLECTED(조건·장소 유형별 사유)",
    "SINGLE_OBSERVATION": "관측 하나 → 그 관측의 상태",
    "AGREEING_OBSERVATIONS": "여러 관측이 같은 결정 상태(MET 또는 NOT_MET) → 그 상태",
    "MOST_RESTRICTIVE_QUALIFIER": "MET 관측끼리 qualifier가 다름 → 가장 제한적인 qualifier(충돌 종류 QUALIFIER)",
    "CONFLICT_MET_VS_NOT_MET": "MET과 NOT_MET이 함께 있음 → INDETERMINATE·CONFLICTING_OBSERVATIONS(충돌 종류 STATUS)",
    "MOST_INFORMATIVE_NON_DECISIVE": "결정 상태가 없음 → INDETERMINATE > NO_INFORMATION > NOT_COLLECTED 순",
}
# 요구 수준: 반려동물은 '일부 구역이라도 동반 가능'과 '전 구역 동반 가능'을 구분한다.
REQUIREMENT_LEVELS = {"PET_ACCOMPANY": {"ANY_AREA": {"ALL_AREAS", "PARTIAL_AREAS"}, "ALL_AREAS": {"ALL_AREAS"}}}


def condition_group(condition_name: str) -> str:
    return condition_name.split(".")[0]


def is_applicable(condition_name: str, place_source: str) -> bool:
    return place_source in CONDITION_APPLICABILITY[condition_group(condition_name)]["applies_to"]


def observation_id(place_id: str, condition_name: str, source_key: str) -> str:
    """관측 ID: 장소·조건·원천 레코드의 SHA-1 앞 16자리(결정적)."""
    return hashlib.sha1(f"OBS|{place_id}|{condition_name}|{source_key}".encode("utf-8")).hexdigest()[:16]


def resolve_condition(observations: list, no_observation_reason: str) -> dict:
    """원천별 관측을 장소 단위 판정으로 모은다. 관측 순서와 무관하며 마지막 값으로 덮어쓰지 않는다."""
    obs = sorted(observations, key=lambda o: o["observation_id"])
    if not obs:
        if no_observation_reason not in REASON_CODES:
            raise ValueError(f"관측 없음 사유 코드 위반: {no_observation_reason}")
        return {"status": "NOT_COLLECTED", "reason": no_observation_reason, "qualifier": "", "conflict": "NONE",
                "resolution_rule": "NO_OBSERVATION", "observation_ids": "", "observation_count": 0}
    base = {"observation_ids": ";".join(o["observation_id"] for o in obs), "observation_count": len(obs)}
    statuses = {o["status"] for o in obs}
    if "MET" in statuses and "NOT_MET" in statuses:
        return {**base, "status": "INDETERMINATE", "reason": "CONFLICTING_OBSERVATIONS", "qualifier": "",
                "conflict": "STATUS", "resolution_rule": "CONFLICT_MET_VS_NOT_MET"}
    for decisive in ("MET", "NOT_MET"):
        chosen = [o for o in obs if o["status"] == decisive]
        if not chosen:
            continue
        quals = sorted({o["qualifier"] for o in chosen})
        if len(quals) > 1:
            order = QUALIFIER_RESTRICTIVENESS.get(condition_group(chosen[0]["condition"]), [])
            q = min(quals, key=lambda x: (order.index(x) if x in order else len(order), x))
            pick = next(o for o in chosen if o["qualifier"] == q)
            return {**base, "status": decisive, "reason": pick["reason"], "qualifier": q,
                    "conflict": "QUALIFIER", "resolution_rule": "MOST_RESTRICTIVE_QUALIFIER"}
        return {**base, "status": decisive, "reason": chosen[0]["reason"], "qualifier": quals[0], "conflict": "NONE",
                "resolution_rule": "SINGLE_OBSERVATION" if len(obs) == 1 else "AGREEING_OBSERVATIONS"}
    for s in NON_DECISIVE_PRECEDENCE:
        chosen = [o for o in obs if o["status"] == s]
        if chosen:
            return {**base, "status": s, "reason": chosen[0]["reason"], "qualifier": chosen[0]["qualifier"],
                    "conflict": "NONE",
                    "resolution_rule": "SINGLE_OBSERVATION" if len(obs) == 1 else "MOST_INFORMATIVE_NON_DECISIVE"}
    raise ValueError(f"알 수 없는 관측 상태: {statuses}")


def satisfies_requirement(assertion: dict, condition_name: str, level: str = "") -> bool:
    """요구 수준까지 본 필수 조건 판정. 반려동물은 수준(ANY_AREA·ALL_AREAS)을 반드시 지정한다."""
    if not satisfies_required(assertion["status"]):
        return False
    levels = REQUIREMENT_LEVELS.get(condition_group(condition_name))
    if not levels:
        return True
    if level not in levels:
        raise ValueError(f"{condition_name}는 요구 수준을 지정해야 함: {sorted(levels)}")
    return assertion["qualifier"] in levels[level]


# ───────────────────────── 7. v1.0.1: 매칭 평가 이력·사람 검토 ─────────────────────────
EVALUATION_STATES = ["EVALUATED", "NOT_EVALUATED"]
EVALUATION_OUTCOMES = ["CANDIDATE_FOUND", "NO_CANDIDATE"]  # NOT_EVALUATED는 결과 없음(빈 값)
# 구형 매칭 산출물의 출처(첫 커밋 기준). 평가 이력의 근거로 쓴다.
LEGACY_ARTIFACTS = {
    "data/mapped/tourapi_foodservice_mapping.csv": {"producer": "scripts/mapping/01_map_tourapi_foodservice.py",
                                                    "first_commit": "3a6af78", "date": "2026-10-06"},
    "docs/data_audit/place_match_candidates.csv": {"producer": "scripts/audit/generate_candidates.py",
                                                   "first_commit": "073d893", "date": "2026-10-12"},
    "data/mapped/canonical_places.csv": {"producer": "scripts/mapping/02_build_canonical_places.py",
                                         "first_commit": "3a6af78", "date": "2026-10-06"},
    "data/mapped/parking_nearby_candidates.csv": {"producer": "scripts/clean/07_link_candidates.py",
                                                  "first_commit": "a031a3d", "date": "2026-10-13"},
}
REVIEW_FIELDS = ["review_id", "candidate_id", "left_record", "right_record", "decision", "reviewer", "reviewed_at",
                 "rationale", "contract_version"]
REVIEW_DECISION_EFFECT = {"APPROVED": "SAME", "REJECTED": "DIFFERENT", "ON_HOLD": "UNDECIDED"}
NON_HUMAN_REVIEWERS = {"auto", "automatic", "system", "rule", "script", "pipeline", "claude", "bot", "ai"}


def evaluation_id(subject_key: str, target_source: str) -> str:
    return hashlib.sha1(f"EVAL|{subject_key}|{target_source}".encode("utf-8")).hexdigest()[:16]


def validate_review(row: dict, candidates_by_id: dict) -> list:
    """사람 검토 기록 한 행의 오류 목록(빈 목록이면 통과). 검토 결과를 만들지 않고 검사만 한다."""
    errs = []
    missing = [f for f in REVIEW_FIELDS if f not in row]
    if missing:
        return [f"필드 없음: {missing}"]
    if not row["review_id"].strip():
        errs.append("review_id 비어 있음")
    cand = candidates_by_id.get(row["candidate_id"])
    if cand is None:
        errs.append(f"후보 없음: {row['candidate_id']}")
    elif (row["left_record"], row["right_record"]) != (cand["left_record"], cand["right_record"]):
        errs.append("원천 레코드 키가 후보와 다름")
    if row["decision"] not in REVIEW_DECISION_EFFECT:
        errs.append(f"결정 값 위반: {row['decision']}")
    reviewer = row["reviewer"].strip()
    if not reviewer or reviewer.lower() in NON_HUMAN_REVIEWERS:
        errs.append("검토자가 비어 있거나 사람이 아님")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?", row["reviewed_at"].strip()):
        errs.append("검토 시각 형식 위반(ISO-8601)")
    if len(row["rationale"].strip()) < 5:
        errs.append("판단 근거가 비어 있거나 너무 짧음")
    if row["contract_version"] != CONTRACT_VERSION:
        errs.append(f"계약 버전 불일치: {row['contract_version']}")
    return errs


def apply_reviews(candidates: list, reviews: list) -> list:
    """검증된 검토 기록을 후보에 반영한 새 목록. 후보마다 가장 늦은 검토(검토 시각, review_id 순)를 쓴다."""
    by_id = {c["candidate_id"]: c for c in candidates}
    dup = sorted(k for k, n in Counter(r.get("review_id") for r in reviews).items() if n > 1)
    if dup:
        raise ValueError(f"review_id 중복: {dup[:5]}")
    latest = {}
    for r in reviews:
        errs = validate_review(r, by_id)
        if errs:
            raise ValueError(f"검토 기록 {r.get('review_id')} 오류: {errs}")
        k = r["candidate_id"]
        if k not in latest or (r["reviewed_at"], r["review_id"]) > (latest[k]["reviewed_at"], latest[k]["review_id"]):
            latest[k] = r
    out = []
    for c in candidates:
        r = latest.get(c["candidate_id"])
        if r is None:
            out.append(dict(c))
            continue
        out.append({**c, "identity_decision": REVIEW_DECISION_EFFECT[r["decision"]], "decision_source": "HUMAN_REVIEW",
                    "review_state": r["decision"], "reviewer": r["reviewer"], "reviewed_at": r["reviewed_at"]})
    return out


# ───────────────────────── 8. v1.0.1: 주차장 ID 등록부 ─────────────────────────
# 제공된 정규화 파일의 parking_id(PARK-0001…)는 파일 행 순서로 붙은 번호다(2026-11-03 확인).
# 다시 받은 파일의 순서가 바뀌거나 행이 추가돼도 기존 장소 ID가 바뀌지 않도록, 현재 ID를 자연키에 고정한 등록부를 쓴다.
PARKING_REGISTRY_FIELDS = ["parking_id", "source_natural_id", "name_key", "address_key", "name", "address",
                           "registry_status", "registered_from", "registration_rule"]
PARKING_MATCH_RULES = ["PRIMARY_NUMBER_NAME", "FALLBACK_UNIQUE_NUMBER", "FALLBACK_NUMBER_ADDRESS"]
PARKING_RESOLUTION = ["MATCHED", "NEW", "AMBIGUOUS"]
REGISTRY_STATUSES = ["ACTIVE", "RETIRED"]


def text_key(value: str) -> str:
    """자연키 비교용 문자열: NFC, 공백 전부 제거, 소문자."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", value or "")).lower()


def resolve_parking_ids(incoming: list, registry: list) -> list:
    """입력 행(source_natural_id·name·address)을 등록부 ID에 대응시킨다. 행 순서와 무관하다.
    반환: 입력과 같은 순서의 {parking_id, resolution, rule}. NEW는 parking_id가 빈 값(번호는 next_parking_ids로 정한다)."""
    by_primary = defaultdict(list)
    by_number = defaultdict(list)
    by_number_addr = defaultdict(list)
    for r in registry:
        by_primary[(r["source_natural_id"], r["name_key"])].append(r["parking_id"])
        by_number[r["source_natural_id"]].append(r["parking_id"])
        by_number_addr[(r["source_natural_id"], r["address_key"])].append(r["parking_id"])
    incoming_numbers = Counter(normalize_source_id(x["source_natural_id"]) for x in incoming)
    out = []
    for x in incoming:
        num, nk, ak = normalize_source_id(x["source_natural_id"]), text_key(x["name"]), text_key(x["address"])
        if len(by_primary.get((num, nk), [])) == 1:
            out.append({"parking_id": by_primary[(num, nk)][0], "resolution": "MATCHED", "rule": "PRIMARY_NUMBER_NAME"})
        elif len(by_number.get(num, [])) == 1 and incoming_numbers[num] == 1:
            out.append({"parking_id": by_number[num][0], "resolution": "MATCHED", "rule": "FALLBACK_UNIQUE_NUMBER"})
        elif len(by_number_addr.get((num, ak), [])) == 1:
            out.append({"parking_id": by_number_addr[(num, ak)][0], "resolution": "MATCHED", "rule": "FALLBACK_NUMBER_ADDRESS"})
        elif by_number.get(num):
            out.append({"parking_id": "", "resolution": "AMBIGUOUS", "rule": ""})
        else:
            out.append({"parking_id": "", "resolution": "NEW", "rule": ""})
    claimed = Counter(o["parking_id"] for o in out if o["parking_id"])
    for o in out:  # 두 입력 행이 같은 등록 ID를 가리키면 둘 다 확정하지 않는다
        if o["parking_id"] and claimed[o["parking_id"]] > 1:
            o.update(parking_id="", resolution="AMBIGUOUS", rule="")
    return out


def next_parking_ids(registry: list, count: int) -> list:
    """새 주차장 번호. 등록부의 최댓값 다음부터 쓰며 RETIRED 번호도 재사용하지 않는다."""
    nums = [int(r["parking_id"].split("-")[1]) for r in registry]
    start = max(nums, default=0) + 1
    return [f"PARK-{n:04d}" for n in range(start, start + count)]


def register_parking_rows(incoming: list, registry: list, registered_from: str) -> tuple:
    """등록부 갱신. 기존 등록 행은 바꾸지 않고 NEW 행에만 다음 번호를 준다. 번호는 자연키 순서로 매겨 입력 순서와 무관하다.
    AMBIGUOUS가 있거나 NEW 행끼리 자연키가 겹치면 사람이 확인할 때까지 멈춘다. 반환: (새 등록부, 추가된 행)."""
    res = resolve_parking_ids(incoming, registry)
    ambiguous = sorted(normalize_source_id(x["source_natural_id"]) for x, r in zip(incoming, res)
                       if r["resolution"] == "AMBIGUOUS")
    if ambiguous:
        raise ValueError(f"등록부와 모호하게 대응하는 주차장 행: {ambiguous[:5]}")
    new = [x for x, r in zip(incoming, res) if r["resolution"] == "NEW"]
    keys = [(normalize_source_id(x["source_natural_id"]), text_key(x["name"]), text_key(x["address"])) for x in new]
    if len(set(k[:2] for k in keys)) != len(keys):
        raise ValueError("새 주차장 행끼리 관리번호·이름이 같다")
    ordered = [x for _, x in sorted(zip(keys, new), key=lambda kx: kx[0])]
    added = [{"parking_id": pid, "source_natural_id": normalize_source_id(x["source_natural_id"]),
              "name_key": text_key(x["name"]), "address_key": text_key(x["address"]), "name": x["name"],
              "address": x["address"], "registry_status": "ACTIVE", "registered_from": registered_from,
              "registration_rule": "NEW_ROW: 등록부에 없는 자연키에 다음 번호를 준다"}
             for pid, x in zip(next_parking_ids(registry, len(ordered)), ordered)]
    return [dict(r) for r in registry] + added, added


# ───────────────────────── 9. S2-B2: 공식 데이터 경로·구형 산출물 통제 ─────────────────────────
# 계약 모델(식별자·상태·관계)은 v1.0.1 그대로다. 아래는 새 코드가 읽을 경로와 구형 이름·파일을 쓸 수 있는 범위다.
CONTRACT_MANIFEST = "data/contract/manifest.json"
# 새 기능(XML·JSON-LD·RDF·UI·분석)이 읽는 공식 표. scripts/contract/contract_data.py로 읽는다.
OFFICIAL_DATA_PATHS = {
    "source_records": "data/contract/source_records.csv",
    "places": "data/contract/places.csv",
    "place_source_links": "data/contract/place_source_links.csv",
    "parking_id_registry": "data/contract/parking_id_registry.csv",
    "match_evaluations": "data/contract/match_evaluations.csv",
    "match_candidates": "data/contract/match_candidates.csv",
    "match_reviews": "data/contract/match_reviews.csv",
    "condition_observations": "data/contract/condition_observations.csv",
    "condition_assertions": "data/contract/condition_assertions.csv",
    "condition_coverage": "data/contract/condition_coverage.csv",
    "spatial_relations": "data/contract/spatial_relations.csv",
}
# 감사·호환용 표. 공식 모델이 아니며 장소·동일성 판단에 쓰지 않는다.
SUPPORT_DATA_PATHS = {
    "source_records_out_of_scope": "data/contract/source_records_out_of_scope.csv",
    "id_repair_log": "data/contract/id_repair_log.csv",
    "legacy_canonical_place_id_map": "data/contract/legacy/canonical_place_id_map.csv",
}
# 구형 장소 마스터와 매칭 결과. 지우거나 고치지 않고 감사·호환용으로 보존한다(출처는 LEGACY_ARTIFACTS).
LEGACY_MASTER_FILES = ["data/mapped/canonical_places.csv", "data/mapped/tourapi_foodservice_mapping.csv"]
LEGACY_REFERENCE_ROLES = {
    "LEGACY_PRODUCER": "구형 파일 생성기. --allow-legacy-rebuild 없이 실행하면 멈춘다",
    "LEGACY_VALIDATOR": "구형 파일 자체를 검증만 한다",
    "PROTECTED_INPUT": "P4 불변 입력으로 해시만 확인한다",
    "AUDIT": "과거 병합·식별자 손상을 감사한다",
    "COMPAT_INPUT": "평가 이력의 근거와 구형 ID 대응표를 만드는 데만 읽는다",
    "REGISTRY": "이 목록 자체",
}
# 구형 파일(LEGACY_MASTER_FILES)의 파일 이름을 참조해도 되는 코드와 역할. 목록 밖 코드가 참조하면 C07L이 FAIL이다.
# 공식 장소 마스터로 읽는 역할은 없다. 구형 ID 열(legacy_canonical_place_id)은 파일 참조가 아니므로 대상이 아니다.
LEGACY_MASTER_REFERENCES = {
    "scripts/mapping/01_map_tourapi_foodservice.py": "LEGACY_PRODUCER",
    "scripts/mapping/02_build_canonical_places.py": "LEGACY_PRODUCER",
    "scripts/audit/generate_candidates.py": "LEGACY_PRODUCER",
    "scripts/mapping/03_validate_mapping.py": "LEGACY_VALIDATOR",
    "scripts/clean/run_all.py": "PROTECTED_INPUT",
    "scripts/clean/09_validate.py": "AUDIT",
    "scripts/contract/check_contract.py": "AUDIT",
    "scripts/contract/materialize_contract.py": "COMPAT_INPUT",
    "scripts/contract/jdt_contract.py": "REGISTRY",
}
# 구형 연결키 이름(정규화 계층의 K 임시 열)을 쓰는 코드의 분류(S2-B2 M10).
LEGACY_CODE_CLASSES = {
    "A": "현재 실행되는 코드. 표준 열·계약 함수로 바꿨고 구형 이름이 0개여야 한다",
    "B": "과거 데이터 호환 계층. 구형 열을 만들거나 해석하며 남겨 둔다",
    "C": "실행하지 않는 역사적 코드·생성 문서 문구. 고치지 않고 상태와 실행 금지 여부만 기록한다",
}
LEGACY_K_CODE_USAGE = {
    "scripts/accessibility/04_validate_accessibility.py": ("A", "P4 V16이 실행. 표준 열로 전환"),
    "scripts/accessibility/03_make_metadata.py": ("A", "M8 메타데이터 재생성에 실행. 표준 열로 전환, dataset_id·retrieved_at 유지"),
    "scripts/mapping/03_validate_mapping.py": ("A", "P4 V16이 실행. 음식점 판정을 원천 contenttypeid와 SKOS 매핑표로"),
    "scripts/accessibility/02_normalize_accessibility.py": ("B", "정규화본에 구형 호환 열을 쓴다. 내부 집계는 표준 열"),
    "scripts/tourapi/03_normalize.py": ("B", "정규화본에 구형 호환 열을 쓴다. 재수집 때만 실행"),
    "scripts/foodservice/02_normalize.py": ("B", "정규화본에 구형 호환 열을 쓴다. 재수집 때만 실행. 이 파일의 K5 값 food는 업종 구분이 없다"),
    "scripts/tourapi/07_normalize_pet_tour.py": ("B", "반려동물 정규화본에 TourAPI 정규화본의 구형 열을 복사한다. 재수집 때만 실행"),
    "scripts/contract/jdt_contract.py": ("B", "호환 계층 정의(LEGACY_K_COLUMNS·K5_LEGACY_SEMANTICS)와 이 분류"),
    "scripts/contract/check_contract.py": ("B", "구형 열의 실제 의미 감사(C01·C12)와 이 분류 검사(C14)"),
    "scripts/mapping/01_map_tourapi_foodservice.py": ("C", "구형 매칭 생성기. 실행 금지(--allow-legacy-rebuild 없으면 멈춤)"),
    "scripts/mapping/02_build_canonical_places.py": ("C", "구형 장소 마스터 생성기. 실행 금지(--allow-legacy-rebuild 없으면 멈춤)"),
    "scripts/tourapi/04_make_catalog.py": ("C", "구 메타데이터 생성기. dataset_id·수집일을 실행 날짜로 바꾸므로 고치기 전 실행 금지"),
    "scripts/foodservice/03_make_metadata.py": ("C", "구 메타데이터 생성기. dataset_id·수집일을 실행 날짜로 바꾸므로 고치기 전 실행 금지"),
    "scripts/tourapi/08_make_pet_metadata.py": ("C", "구 메타데이터 생성기. dataset_id·수집일을 실행 날짜로 바꾸므로 고치기 전 실행 금지"),
    "scripts/clean/10_build_reports.py": ("C", "생성 문서의 설명 문구(구 임시 컬럼명을 지적하는 문장). 데이터를 읽지 않음"),
}
# 구형 canonical_place_id → 공식 장소 대응(data/contract/legacy/canonical_place_id_map.csv). 동일성을 확정하지 않는다.
LEGACY_ID_CORRESPONDENCE = {
    "SINGLE_RECORD": "구형 장소가 원천 레코드 하나만 가리킴. 그 레코드의 공식 장소와 대응",
    "MERGED_WITHOUT_APPROVAL": "구형 장소가 두 원천 레코드를 사람 승인 없이 합침. 공식 마스터에서는 두 장소이고 후보는 UNDECIDED",
}
