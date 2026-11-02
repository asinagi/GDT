"""
scripts/clean/utils.py
-----------------------
공통 정제 유틸리티 — K1~K5 표준화, 이름 정규화(N1~N6), 좌표 검증 등.

사용:
    from scripts.clean.utils import (
        normalize_text, build_name_fields,
        validate_and_round_coords, parse_time_to_iso,
        K5_SKOS_MAP, K1_GUNSAN_SIGUNGU_CODE
    )
"""

import csv
import re
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_csv(path) -> list:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows: list, fieldnames: list = None) -> None:
    """행이 없어도 헤더만 있는 파일을 남겨 재실행 결과가 항상 같은 파일 집합이 되게 한다."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for r in rows:
            for k in r:
                if k not in fieldnames:
                    fieldnames.append(k)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def normalize_address(value: str) -> str:
    """K3 문자열 정규화: 공백·NFC 정리와 괄호·쉼표 앞 불필요 공백 제거. 도로명 자체는 고치지 않는다."""
    v = normalize_text(value)
    v = re.sub(r"\s+([,)）])", r"\1", v)
    v = re.sub(r"([(（])\s+", r"\1", v)
    v = re.sub(r",(?=\S)", ", ", v)
    return v

# ─────────────────────────────────────────
# K1 — 법정동코드 상수
# ─────────────────────────────────────────

# 군산시 시군구 수준 법정동코드. 장소별 상세 법정동코드가 아니다.
# 근거: 국토교통부_전국 법정동_20260630.csv (전북특별자치도 군산시, 생성일자 2024-01-18).
# 구 전라북도 체계의 4513000000은 이 코드표에 존재하지 않는다.
K1_GUNSAN_SIGUNGU_CODE = "5213000000"
K1_SIGUNGU_NOTE = (
    "전북특별자치도(52)+군산시(130) → 시군구 수준 5213000000. "
    "장소별 상세 코드는 scripts/clean/k1_beopjeong.py가 주소에서 판정한다."
)

# ─────────────────────────────────────────
# K2 — 좌표계 확인 수준
# ─────────────────────────────────────────

CRS_DECLARED = "declared_wgs84"          # 원천 명세가 WGS84로 명시
CRS_ASSUMED = "assumed_wgs84_unverified"  # 값 범위만 호환, 원천 CRS 선언 미확인

# ─────────────────────────────────────────
# K5 — SKOS 분류 매핑표
# ─────────────────────────────────────────

# 미매핑 코드: JDT:unmapped
K5_SKOS_MAP = {
    "tourist_attraction": {
        "concept_id": "JDT:tourist_attraction",
        "label_ko": "관광지",
        "parent": "JDT:place",
    },
    "cultural_facility": {
        "concept_id": "JDT:cultural_facility",
        "label_ko": "문화시설",
        "parent": "JDT:place",
    },
    "event": {
        "concept_id": "JDT:event",
        "label_ko": "행사/공연",
        "parent": "JDT:place",
    },
    "travel_course": {
        "concept_id": "JDT:travel_course",
        "label_ko": "여행코스",
        "parent": "JDT:place",
    },
    "leisure_sports": {
        "concept_id": "JDT:leisure_sports",
        "label_ko": "레저/스포츠",
        "parent": "JDT:place",
    },
    "accommodation": {
        "concept_id": "JDT:accommodation",
        "label_ko": "숙박",
        "parent": "JDT:place",
    },
    "shopping": {
        "concept_id": "JDT:shopping",
        "label_ko": "쇼핑",
        "parent": "JDT:place",
    },
    "food": {
        "concept_id": "JDT:food",
        "label_ko": "음식점",
        "parent": "JDT:place",
    },
    "restaurant": {
        "concept_id": "JDT:food",
        "label_ko": "음식점",
        "parent": "JDT:place",
    },
    "cafe_or_snack": {
        "concept_id": "JDT:cafe_or_snack",
        "label_ko": "카페/간식",
        "parent": "JDT:food",
    },
    "bakery": {
        "concept_id": "JDT:bakery",
        "label_ko": "제과점",
        "parent": "JDT:food",
    },
    "other": {
        "concept_id": "JDT:other",
        "label_ko": "기타",
        "parent": "JDT:place",
    },
    "노외": {
        "concept_id": "JDT:parking_off_street",
        "label_ko": "노외주차장",
        "parent": "JDT:parking",
    },
    "노상": {
        "concept_id": "JDT:parking_on_street",
        "label_ko": "노상주차장",
        "parent": "JDT:parking",
    },
}

# 실제 분류로 인정하지 않는 개념 (K5 성공 건수에서 제외)
K5_NON_MAPPED_CONCEPTS = {"JDT:unmapped", "JDT:other", ""}

SKOS_UNMAPPED = {
    "concept_id": "JDT:unmapped",
    "label_ko": "미매핑",
    "parent": "",
}


def get_k5_skos(normalized_category: str) -> dict:
    return K5_SKOS_MAP.get(str(normalized_category).strip(), SKOS_UNMAPPED)


# ─────────────────────────────────────────
# 텍스트 기반 정규화 (N1·N2)
# ─────────────────────────────────────────

def normalize_text(value: str) -> str:
    """N1+N2: 공백 정리 + 유니코드 NFC."""
    if not value:
        return ""
    value = unicodedata.normalize("NFC", str(value))
    value = value.strip()
    value = re.sub(r"\s+", " ", value)
    return value


# ─────────────────────────────────────────
# 법인격·접미어 목록
# ─────────────────────────────────────────

_LEGAL_SUFFIXES = [
    "(주)", "(유)", "(사)", "(재)", "(사단법인)", "(재단법인)",
    "주식회사", "유한회사", "사단법인", "재단법인",
]

_FACILITY_SUFFIXES = [
    "주차장", "부설주차장", "후면주차장", "공용주차장",
    "매표소", "안내소", "관리사무소",
    "1호점", "2호점", "3호점", "4호점", "5호점",
    "본점", "본사", "지점", "분점",
]


def build_name_fields(name: str) -> dict:
    """
    N1~N6 이름 정규화.

    Returns dict with keys:
        name_norm         : N1+N2 정규화 (원본 보존, 이 컬럼으로 대체 금지)
        name_comparison_key : N6 공백 제거 비교키
        name_parenthetical  : N3 괄호 내용 (분리, 삭제 아님)
        name_main           : N3 괄호 제거 후 주요 명칭
        name_legal_suffix   : N4 법인격 표기 (있으면)
        name_facility_suffix: N5 지점·부속 시설 표기 (있으면)
    """
    cleaned = normalize_text(name)

    # N4: 법인격 표기 분리. '(주)', '(유)'는 괄호 내용(N3)보다 먼저 떼어낸다.
    legal_suffix = ""
    name_without_legal = cleaned
    for suffix in _LEGAL_SUFFIXES:
        if name_without_legal.startswith(suffix):
            legal_suffix = suffix
            name_without_legal = name_without_legal[len(suffix):].strip()
            break
        if name_without_legal.endswith(suffix):
            legal_suffix = suffix
            name_without_legal = name_without_legal[: -len(suffix)].strip()
            break

    # N3: 괄호 내용 분리
    parenthetical = ""
    name_after_legal = name_without_legal
    paren_match = re.search(r"[\(\（]([^\)\）]+)[\)\）]", name_without_legal)
    if paren_match:
        parenthetical = paren_match.group(1).strip()
        name_after_legal = re.sub(r"\s*[\(\（][^\)\）]+[\)\）]\s*", " ", name_without_legal).strip()
        name_after_legal = re.sub(r"\s+", " ", name_after_legal)

    # N5: 지점·부속 시설 분리
    facility_suffix = ""
    name_main = name_after_legal
    for suffix in _FACILITY_SUFFIXES:
        if name_main.endswith(suffix):
            facility_suffix = suffix
            name_main = name_main[: -len(suffix)].strip()
            break

    # N6: 공백 제거 비교키
    comparison_key = re.sub(r"\s+", "", cleaned)

    return {
        "name_norm": cleaned,
        "name_comparison_key": comparison_key,
        "name_parenthetical": parenthetical,
        "name_main": name_main if (parenthetical or legal_suffix or facility_suffix) else "",
        "name_legal_suffix": legal_suffix,
        "name_facility_suffix": facility_suffix,
    }


# ─────────────────────────────────────────
# K2 — 좌표 검증·정규화
# ─────────────────────────────────────────

LAT_MIN, LAT_MAX = 33.0, 39.0
LNG_MIN, LNG_MAX = 124.0, 132.0
COORD_DECIMALS = 6


def validate_and_round_coords(lat_raw, lng_raw) -> dict:
    """
    WGS84 좌표 검증 및 소수점 6자리 정규화.

    Returns dict:
        k2_lat        : 소수점 6자리 위도 (float or "")
        k2_lng        : 소수점 6자리 경도 (float or "")
        k2_status     : "ok" | "missing" | "out_of_range" | "parse_error"
        k2_note       : 문제 설명 (정상이면 "")
    """
    lat_str = str(lat_raw).strip() if lat_raw not in ("", None) else ""
    lng_str = str(lng_raw).strip() if lng_raw not in ("", None) else ""

    if not lat_str or not lng_str:
        return {"k2_lat": "", "k2_lng": "", "k2_status": "missing", "k2_note": "좌표 결측"}

    try:
        lat = float(lat_str)
        lng = float(lng_str)
    except ValueError:
        return {
            "k2_lat": "", "k2_lng": "",
            "k2_status": "parse_error",
            "k2_note": f"파싱 실패: lat={lat_str!r}, lng={lng_str!r}",
        }

    # 위경도 뒤바뀜 자동 교정
    swapped = False
    if LAT_MIN <= lng <= LAT_MAX and LNG_MIN <= lat <= LNG_MAX:
        lat, lng = lng, lat
        swapped = True

    if not (LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX):
        return {
            "k2_lat": lat_str, "k2_lng": lng_str,
            "k2_status": "out_of_range",
            "k2_note": f"국내 범위 벗어남: lat={lat}, lng={lng}",
        }

    note = "위경도 뒤바뀜 자동 교정" if swapped else ""
    return {
        "k2_lat": round(lat, COORD_DECIMALS),
        "k2_lng": round(lng, COORD_DECIMALS),
        "k2_status": "ok",
        "k2_note": note,
    }


# ─────────────────────────────────────────
# K4 — 시간 → ISO-8601
# ─────────────────────────────────────────

_FRACTIONAL_TS = re.compile(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})(\.\d{1,6})$")


def parse_time_to_iso(value: str) -> dict:
    """
    다양한 원본 시간 형식을 ISO-8601로 변환.

    지원 형식:
      '20261001123000' → '2026-10-01T12:30:00'  (14자리)
      '20261001'       → '2026-10-01'             (8자리)
      '2024-01-17 20:38:22' → '2024-01-17T20:38:22'
      '2024-01-17 20:38:22.174902' → '2024-01-17T20:38:22.174902'
      '2024-01-17T20:38:22' → 그대로

    시간대 없음 → 추가 안 함 (원천 미명시).

    Returns:
        k4_iso    : 변환 결과 (빈 문자열이면 실패)
        k4_status : "ok" | "parse_error" | "empty"
    """
    v = str(value).strip() if value not in ("", None) else ""
    if not v or v in ("None", "NaT"):
        return {"k4_iso": "", "k4_status": "empty"}

    # 소수 초(1~6자리)는 원본 자릿수 그대로 보존한다.
    m = _FRACTIONAL_TS.match(v)
    if m:
        try:
            datetime.strptime(f"{m.group(1)} {m.group(2)}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return {"k4_iso": "", "k4_status": "parse_error"}
        return {"k4_iso": f"{m.group(1)}T{m.group(2)}{m.group(3)}", "k4_status": "ok"}

    formats = [
        ("%Y%m%d%H%M%S", True),   # 20261001123000
        ("%Y%m%d", False),         # 20261001
        ("%Y-%m-%d %H:%M:%S", True),
        ("%Y-%m-%dT%H:%M:%S", True),
        ("%Y-%m-%d", False),
    ]
    for fmt, has_time in formats:
        try:
            dt = datetime.strptime(v, fmt)
            if has_time:
                return {"k4_iso": dt.strftime("%Y-%m-%dT%H:%M:%S"), "k4_status": "ok"}
            else:
                return {"k4_iso": dt.strftime("%Y-%m-%d"), "k4_status": "ok"}
        except ValueError:
            continue

    return {"k4_iso": "", "k4_status": "parse_error"}
