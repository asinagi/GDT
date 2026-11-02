"""
scripts/docs/build_cleaning_results.py
---------------------------------------
수집원별 컬럼 정제 수행 결과표·정제 전후 통계·차트·제출 문서를 만든다.

정제 자체는 하지 않는다. 정제 파이프라인의 입력 파일(정제 전)과 data/clean 산출물(정제 후)을
같은 레코드끼리 맞대어, 컬럼마다 실제로 값이 몇 건 바뀌었는지 센다.

입력 (읽기 전용):
  정제 전  data/filtered/gunsan/*.csv, data/raw/foodservice/*, data/normalized/*, data/raw/beopjeongdong/*
  정제 후  data/clean/*.csv, data/normalized/beopjeongdong_normalized.csv
  컬럼 명세 docs/data_design/column_dictionary/<dataset>_columns.csv
  로그     logs/wk05_clean_log.csv, logs/wk05_validation.csv

출력: docs/data_design/cleaning_results/
  JDT_p4_cleaning_submission.md / .html     제출 문서 (①컬럼 명세 ②Skill·Agent ③컬럼별 결과 ④정제 데이터셋 ⑤차트)
  column_cleaning_results_all.csv           전 컬럼 결과 (규칙·실행 주체·건수 포함)
  <dataset>_cleaning_results.csv            데이터셋별 6열 결과표
  dataset_cleaning_summary.csv              데이터셋별 요약
  quality_validity_by_key.csv               품질 규칙별 정제 전후 유효값
  charts/*.png

용어
  변경 건수   정제 전 컬럼과 1:1로 대응하는 컬럼에서, 같은 레코드의 값이 달라진 건수
  변경률      변경 건수 / 비교 가능한 값 수
  유효값 비율 품질 규칙(QUALITY_RULES)을 충족한 값의 비율. 규칙이 없는 컬럼은 N/A
  개선 폭     정제 후 유효값 비율 − 정제 전 유효값 비율 (%p)

사용: py -I -X utf8 scripts/docs/build_cleaning_results.py
"""

import base64
import csv
import html
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import K5_NON_MAPPED_CONCEPTS, normalize_address, normalize_text

OUT = ROOT / "docs" / "data_design" / "cleaning_results"
CHARTS = OUT / "charts"
DICT_DIR = ROOT / "docs" / "data_design" / "column_dictionary"
LOGS = ROOT / "logs"
EX_MAX = 42

csv.field_size_limit(2**31 - 1)

# ─────────────────────────────────────────
# 규칙 목록: 규칙ID → (이름, 방법, 실행 코드, 규칙서 ID)
# ─────────────────────────────────────────
RULES = {
    "ID": ("식별자 검증", "앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사", "각 단계 스크립트(01~05, 11) PK 검사", "R01"),
    "TXT": ("공백·유니코드 정리", "NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`)", "utils.normalize_text", "R05(N1·N2)"),
    "NAME": ("이름 정규화", "N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식)", "utils.build_name_fields", "R05"),
    "ADDR": ("주소 정규화", "괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음", "utils.normalize_address", "R09"),
    "ADDRTYPE": ("주소 유형 분류", "정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시", "k1_beopjeong.classify_addr_type, common.place_head", "R09·R09b"),
    "COORD": ("좌표 검증·자료형 변환", "문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림", "utils.validate_and_round_coords", "R02·R03"),
    "CRS": ("좌표계 확인 수준 표시", "원천이 WGS84를 선언했는지에 따라 declared/assumed 기록", "common.place_head", "R08"),
    "K1": ("법정동코드 부여", "주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록", "k1_beopjeong.match_address", "R04a~R04c"),
    "K1X": ("원천 시군구 코드 교차 확인", "TourAPI 원천의 법정동 시도·시군구 코드를 가져와 주소 기반 K1과 비교", "common.tourapi_region_fields", "R04d"),
    "TIME": ("날짜·시간 형식 통일", "14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음", "utils.parse_time_to_iso", "R07"),
    "K5": ("분류 매핑", "원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑", "utils.get_k5_skos", "R10"),
    "FLAG": ("품질 표시 생성", "결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록", "각 단계 스크립트", "R02·R07b·R11~R13"),
    "TYPE": ("자료형 직렬화", "JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값", "04_clean_pet_tour.py", "—"),
    "ENRICH": ("원천 속성 보강", "정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회", "common.tourapi_raw_by_id", "—"),
    "SRC": ("출처 식별자 통일", "출처 표기를 고정 식별자로 기록", "각 단계 스크립트", "—"),
    "DEDUP": ("중복 판정 표시", "기존 TourAPI와 contentid를 대조한 판정을 싣는다", "06_check_tourist_spots.py → 11_clean_tourist_spots_sample.py", "R14"),
    "BJ": ("법정동 계층 파생", "코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음", "00_normalize_beopjeongdong.py", "R04"),
    "VERIFY": ("값 검증 (변경 없음)", "형식·공백 검사만 하고 값은 그대로 둠", "00_normalize_beopjeongdong.py", "—"),
    "CONST": ("고정값 기록", "검증 상태·출처를 나타내는 고정값", "각 단계 스크립트", "—"),
    "LEGACY": ("구 지역코드 복원", "정규화본 area_code가 구 지역코드 대신 법정동 코드(lDongRegnCd)로 채워진 경우 쓰지 않고, 원천 목록의 areacode·sigungucode를 그대로 기록(없으면 빈 값)", "02_clean_accessibility.raw_by_id", "—"),
    "NO_OP": ("NO_OP", "정제 불필요. 값 그대로 전달", "—", "—"),
}

P4 = "jdt-p4-clean"
REPORT_SKILL = "jdt-column-cleaning-report"

# ─────────────────────────────────────────
# 컬럼 계획: (정제 후 컬럼, 종류, 정제 전 컬럼, 규칙ID)
#   종류 map    = 정제 전 컬럼과 1:1 대응 → 변경 건수를 센다
#        derive = 정제 전 컬럼에서 새로 만든 컬럼 → 생성 건수를 센다 (변경률 대상 아님)
#        const  = 고정값
# ─────────────────────────────────────────

def head(pk, name, addr, lat, lng, cat, tel, name_rule="NO_OP", cat_kind="map", cat_rule="NO_OP", tel_kind="map", tel_rule="TXT"):
    return [
        ("content_id", "map", pk, "ID"),
        ("name", "map", name, name_rule),
        ("name_norm", "map", name, "NAME"),
        ("addr", "map", addr, "TXT"),
        ("lat", "map", lat, "COORD"),
        ("lng", "map", lng, "COORD"),
        ("area_code", "derive", addr, "K1"),
        ("category", "derive", cat, "K5"),
        ("tel", tel_kind, tel, tel_rule),
        ("name_comparison_key", "derive", name, "NAME"),
        ("name_parenthetical", "derive", name, "NAME"),
        ("name_main", "derive", name, "NAME"),
        ("name_legal_suffix", "derive", name, "NAME"),
        ("name_facility_suffix", "derive", name, "NAME"),
        ("addr_norm", "map", addr, "ADDR"),
        ("k3_addr_type", "derive", addr, "ADDRTYPE"),
        ("k3_quality_flag", "derive", addr, "ADDRTYPE"),
        ("k3_official_validation", "const", None, "CONST"),
        ("k2_status", "derive", lat, "COORD"),
        ("k2_note", "derive", lat, "COORD"),
        ("k2_crs_status", "const", None, "CRS"),
        ("routable", "derive", lat, "COORD"),
        ("k1_code_level", "derive", addr, "K1"),
        ("k1_match_status", "derive", addr, "K1"),
        ("k1_beopjeong_code", "derive", addr, "K1"),
        ("k1_sigungu_code", "derive", addr, "K1"),
        ("k1_matched_name", "derive", addr, "K1"),
        ("k1_evidence", "derive", addr, "K1"),
        ("k1_note", "derive", addr, "K1"),
        ("k1_in_gunsan", "derive", addr, "K1"),
        ("category_source", cat_kind, cat, cat_rule),
        ("k5_skos_concept_id", "derive", cat, "K5"),
        ("k5_skos_label_ko", "derive", cat, "K5"),
        ("k5_parent", "derive", cat, "K5"),
    ]


def k4(pairs):
    out = []
    for after, before in pairs:
        out += [(f"{after}_iso", "map", before, "TIME"), (f"{after}_status", "derive", before, "TIME")]
    return out


def same(cols, rule="NO_OP"):
    return [(c, "map", c, rule) for c in cols]


ACC_COLS_PLACEHOLDER = "__ACC__"
PET_FIELDS = ["pet_allowed", "acmpy_type", "acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info", "rela_poses_fclty",
              "rela_purc_prdlst", "rela_rntl_prdlst", "rela_frnsh_prdlst", "rela_acdnt_risk_mtr"]
PARKING_ATTRS = [
    ("주차장구분", "parking_division"), ("주차장유형", "parking_type"), ("주차구획수", "capacity"), ("급지구분", "grade"),
    ("부제시행구분", "rotation_rule"), ("운영요일", "open_days"), ("평일운영시작시각", "weekday_open"), ("평일운영종료시각", "weekday_close"),
    ("토요일운영시작시각", "saturday_open"), ("토요일운영종료시각", "saturday_close"), ("공휴일운영시작시각", "holiday_open"),
    ("공휴일운영종료시각", "holiday_close"), ("요금정보", "fee_type"), ("주차기본시간", "base_time_min"), ("주차기본요금", "base_fee"),
    ("추가단위시간", "add_unit_time_min"), ("추가단위요금", "add_unit_fee"), ("1일주차권요금적용시간", "day_ticket_hours"),
    ("1일주차권요금", "day_ticket_fee"), ("월정기권요금", "monthly_fee"), ("결제방법", "payment_method"), ("특기사항", "remarks"),
    ("관리기관명", "manager_name"), ("장애인전용주차구역보유여부", "disabled_parking"),
]
REGION_ENRICH = [("tourapi_ldong_regn_cd", "derive", "raw.lDongRegnCd", "ENRICH"),
                 ("tourapi_ldong_signgu_cd", "derive", "raw.lDongSignguCd", "ENRICH"),
                 ("k1_source_sigungu_check", "derive", "raw.lDongSignguCd", "K1X")]
TOUR_K4 = k4([("k4_created", "created_time"), ("k4_modified", "modified_time")])

SOURCES = [
    {
        "id": "tourapi", "title": "TourAPI 관광명소", "dict": "tourapi", "skill": P4, "stage": "01_clean_tourapi.py",
        "before": "data/filtered/gunsan/tourapi_gunsan.csv", "after": "data/clean/tour_spots.csv", "bkey": "source_id",
        "raw_json": "data/filtered/gunsan/tourapi_gunsan_source_items.json", "log": "TourAPI",
        "plan": head("source_id", "name", "address", "latitude", "longitude", "normalized_category", "raw.tel", tel_kind="derive", tel_rule="ENRICH")
        + [("tourapi_area_code", "map", "area_code", "NO_OP"), ("tourapi_sigungu_code", "map", "sigungu_code", "NO_OP")]
        + REGION_ENRICH + TOUR_K4 + same(["contenttypeid", "cat1", "cat2", "cat3"])
        + [(c, "derive", f"raw.{c}", "ENRICH") for c in ("lclsSystm1", "lclsSystm2", "lclsSystm3")]
        + same(["zipcode", "first_image", "source", "source_id"]),
        "time_pairs": [("created_time", "k4_created_iso"), ("modified_time", "k4_modified_iso")],
        "k1_before": "area_code",
    },
    {
        "id": "accessibility", "title": "Accessibility 무장애 관광정보", "dict": "accessibility", "skill": P4, "stage": "02_clean_accessibility.py",
        "before": "data/filtered/gunsan/accessibility_gunsan.csv", "after": "data/clean/accessibility.csv", "bkey": "source_id",
        "raw_json": "data/filtered/gunsan/tourapi_gunsan_source_items.json", "log": "Accessibility",
        "plan": head("source_id", "name", "address", "latitude", "longitude", "normalized_category", "tel")
        + [("tourapi_area_code", "map", "area_code", "LEGACY"), ("tourapi_sigungu_code", "map", "sigungu_code", "LEGACY")]
        + REGION_ENRICH + TOUR_K4 + same(["lclsSystm1", "lclsSystm2", "lclsSystm3", "detail_status", "source", "source_id"])
        + [ACC_COLS_PLACEHOLDER],
        "time_pairs": [("created_time", "k4_created_iso"), ("modified_time", "k4_modified_iso")],
        "k1_before": "area_code",
    },
    {
        "id": "foodservice", "title": "Foodservice 음식점·카페·제과점", "dict": "foodservice", "skill": P4, "stage": "03_clean_foodservice.py",
        "before": "data/raw/foodservice/foodservice_gunsan_raw.csv", "after": "data/clean/foodservice.csv", "bkey": "BSN_LCNS_LEDG_NO",
        "log": "Foodservice",
        "plan": head("BSN_LCNS_LEDG_NO", "BSSH_NM", "LOCP_ADDR", "SITE_Y", "SITE_X", "INDUTY_NM", "TELNO", name_rule="TXT", cat_rule="TXT")
        + [("normalized_business_type", "derive", "INDUTY_NM", "K5")]
        + k4([("k4_license_date", "PRMS_DT"), ("k4_created", "CRET_DTM"), ("k4_last_updated", "LAST_UPDT_DTM")])
        + [("k4_last_updated_bulk", "derive", "LAST_UPDT_DTM", "FLAG"), ("k4_last_updated_note", "derive", "LAST_UPDT_DTM", "FLAG"),
           ("hygiene_grade", "map", "HG_LV", "TXT"), ("pet_allowed", "map", "PET_OUTIN_YN", "TXT"), ("license_no", "map", "LCNS_NO", "TXT"),
           ("source", "const", None, "SRC"), ("source_id", "map", "BSN_LCNS_LEDG_NO", "NO_OP")],
        "time_pairs": [("PRMS_DT", "k4_license_date_iso"), ("CRET_DTM", "k4_created_iso"), ("LAST_UPDT_DTM", "k4_last_updated_iso")],
        "k1_before": None,
    },
    {
        "id": "pet_tour", "title": "Pet Tour 반려동물 동반 관광정보", "dict": "pet_tour", "skill": P4, "stage": "04_clean_pet_tour.py",
        "before": "data/normalized/tourapi_gunsan_pet_normalized.json", "after": "data/clean/pet_tour.csv", "bkey": "contentid",
        "raw_json": "data/filtered/gunsan/tourapi_gunsan_source_items.json", "log": "PetTour",
        "plan": head("contentid", "name", "address", "latitude", "longitude", "normalized_category", None, tel_kind="const", tel_rule="CONST")
        + REGION_ENRICH + [("k4_status", "const", None, "CONST"), ("pet_data_status", "map", "pet_data_status", "NO_OP"),
                           ("pet_data_note", "derive", "pet_data_status", "FLAG")]
        + same(PET_FIELDS, "TYPE") + [("source", "map", "source", "NO_OP"), ("source_id", "map", "contentid", "NO_OP")],
        "time_pairs": [], "k1_before": None,
    },
    {
        "id": "parking", "title": "군산시 주차장", "dict": "parking", "skill": P4, "stage": "05_clean_parking.py",
        "before": "data/normalized/parking_gunsan_normalized.csv", "after": "data/clean/parking.csv", "bkey": "parking_id",
        "log": "Parking",
        "plan": head("parking_id", "name", "address", "latitude", "longitude", "주차장유형", "전화번호", cat_rule="TXT")
        + [(dst, "map", src, "TXT") for src, dst in PARKING_ATTRS]
        + [("k4_data_ref_date_iso", "map", "데이터기준일자", "TIME"), ("k4_data_ref_date_status", "derive", "데이터기준일자", "TIME"),
           ("k4_hours_format_status", "derive", "평일운영시작시각", "FLAG"), ("quality_flags", "derive", "source_id", "FLAG"),
           ("source", "map", "source", "NO_OP"), ("source_id", "map", "source_id", "NO_OP"), ("source_id_unique", "derive", "source_id", "FLAG")],
        "time_pairs": [("데이터기준일자", "k4_data_ref_date_iso")], "k1_before": None,
    },
    {
        "id": "legal_dong", "title": "법정동코드", "dict": "legal_dong", "skill": P4, "stage": "00_normalize_beopjeongdong.py",
        "before": "data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv", "after": "data/normalized/beopjeongdong_normalized.csv", "bkey": "법정동코드",
        "akey": "beopjeong_code", "log": "Beopjeongdong(reference)", "reference": True,
        "plan": [("beopjeong_code", "map", "법정동코드", "ID"), ("full_name", "derive", "시도명", "BJ"), ("level", "derive", "법정동코드", "BJ"),
                 ("sido_name", "map", "시도명", "VERIFY"), ("sigungu_name", "map", "시군구명", "VERIFY"),
                 ("eupmyeondong_name", "map", "읍면동명", "VERIFY"), ("ri_name", "map", "리명", "VERIFY"),
                 ("sido_code", "derive", "법정동코드", "BJ"), ("sigungu_code", "derive", "법정동코드", "BJ"), ("parent_code", "derive", "법정동코드", "BJ"),
                 ("code_status", "const", None, "CONST"), ("code_status_basis", "const", None, "CONST"),
                 ("created_date", "map", "생성일자", "NO_OP"), ("source_order", "map", "순번", "NO_OP"),
                 ("source_row_no", "derive", "법정동코드", "BJ"), ("source_dataset", "const", None, "SRC"), ("source_version", "const", None, "SRC"),
                 ("raw_beopjeong_code", "map", "법정동코드", "NO_OP"), ("normalization_note", "const", None, "CONST")],
    },
    {
        "id": "regional_tourism", "title": "지역별 관광명소", "dict": "regional_tourism_clean", "skill": REPORT_SKILL, "stage": "11_clean_tourist_spots_sample.py",
        "before": "data/normalized/tourist_spots_all_normalized.csv", "after": "data/clean/tourist_spots_all_sample.csv", "bkey": "contentid",
        "log": None,
        "plan": head("contentid", "title", ("addr1", "addr2"), "mapy", "mapx", "contenttypeid", "tel", cat_kind="derive", cat_rule="K5")
        + [("tourapi_area_code", "map", "areacode", "NO_OP"), ("tourapi_sigungu_code", "map", "sigungucode", "NO_OP"),
           ("tourapi_ldong_regn_cd", "map", "lDongRegnCd", "NO_OP"), ("tourapi_ldong_signgu_cd", "map", "lDongSignguCd", "NO_OP"),
           ("k1_source_sigungu_check", "derive", "lDongSignguCd", "K1X")]
        + k4([("k4_created", "createdtime"), ("k4_modified", "modifiedtime")])
        + same(["contenttypeid", "cat1", "cat2", "cat3", "lclsSystm1", "lclsSystm2", "lclsSystm3", "zipcode"])
        + [("first_image", "map", "firstimage", "NO_OP"), ("first_image2", "map", "firstimage2", "NO_OP"),
           ("copyright_type", "map", "cpyrhtDivCd", "NO_OP"), ("mlevel", "map", "mlevel", "NO_OP"),
           ("registration_decision", "derive", "contentid", "DEDUP"), ("source", "map", "source", "SRC"),
           ("source_id", "map", "contentid", "NO_OP")],
        "time_pairs": [("createdtime", "k4_created_iso"), ("modifiedtime", "k4_modified_iso")],
        "k1_before": "areacode",
    },
]

QUALITY_RULES = [
    ("PK", "식별자", "비어 있지 않고 데이터셋 안에서 유일"),
    ("NAME", "이름", "비어 있지 않고 NFC·앞뒤 공백 없음·연속 공백 없음"),
    ("K1", "행정구역", "법정동코드표에 있는 10자리 코드"),
    ("K2", "좌표", "위도·경도가 모두 실수로 읽히고 국내 범위 안"),
    ("K3", "주소", "비어 있지 않고 정규화 형식(괄호·쉼표 주변 공백 정리)과 같음"),
    ("K4", "시간", "ISO-8601 형식 (YYYY-MM-DD 또는 YYYY-MM-DDTHH:MM:SS[.ffffff])"),
    ("K5", "분류", "K5 SKOS 매핑표에 있는 JDT 개념 ID (미매핑 제외)"),
]
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{1,6})?)?$")
_PHONE_TAIL = re.compile(r"\d{4}(?!.*\d{4})")
_PHONE_COLS = {"tel", "TELNO", "전화번호", "raw.tel", "phone"}


# ─────────────────────────────────────────
# 로드
# ─────────────────────────────────────────

def read_csv(path) -> list:
    with open(ROOT / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def s(v) -> str:
    return "" if v is None else str(v)


def load_before(src) -> dict:
    path = src["before"]
    if path.endswith(".json"):
        with open(ROOT / path, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        rows = read_csv(path)
    by_key = {s(r[src["bkey"]]).strip(): r for r in rows}
    if src.get("raw_json"):
        with open(ROOT / src["raw_json"], encoding="utf-8") as f:
            raw = {s(i["contentid"]): i for i in json.load(f)["items"]}
        for k, r in by_key.items():
            for field, value in raw.get(k, {}).items():
                r[f"raw.{field}"] = value
    return {"rows": len(rows), "by_key": by_key}


def before_value(row, spec) -> str:
    if spec is None:
        return ""
    if isinstance(spec, tuple):
        return " ".join(s(row.get(c)) for c in spec).strip()
    return s(row.get(spec))


def show(value: str, col) -> str:
    if value == "":
        return "(빈 값)"
    text = re.sub(r"\s*\r?\n\s*", " ⏎ ", value)
    name = col if isinstance(col, str) else ""
    if name in _PHONE_COLS:
        return _PHONE_TAIL.sub("****", text)
    return text[:EX_MAX] + "…" if len(text) > EX_MAX else text


def spec_name(spec) -> str:
    if spec is None:
        return "—"
    return " + ".join(spec) if isinstance(spec, tuple) else spec


# ─────────────────────────────────────────
# 컬럼별 결과
# ─────────────────────────────────────────

def fail_hold(col: str, after_rows: list) -> tuple:
    """(실패 건수, 보류 건수). 실패 = 규칙을 적용했지만 값을 얻지 못함, 보류 = 삭제하지 않고 표시만 한 행."""
    if not after_rows or "k2_status" not in after_rows[0]:
        return 0, 0
    c = Counter
    if col in ("lat", "lng", "k2_status", "routable"):
        st = c(r["k2_status"] for r in after_rows)
        return st["parse_error"] + st["out_of_range"], st["missing"]
    if col in ("area_code", "k1_match_status", "k1_code_level"):
        st = c(r["k1_match_status"] for r in after_rows)
        return st["UNMATCHED"] + st["AMBIGUOUS"], st["MISSING"]
    if col == "k1_beopjeong_code":
        st = c(r["k1_match_status"] for r in after_rows)
        return st["UNMATCHED"] + st["AMBIGUOUS"], st["PARTIAL"] + st["MISSING"]
    if col.startswith("k4_") and col.endswith("_iso"):
        st = c(r[col[:-4] + "_status"] for r in after_rows)
        return st["parse_error"], 0
    if col in ("category", "k5_skos_concept_id"):
        return sum(1 for r in after_rows if r["k5_skos_concept_id"] in K5_NON_MAPPED_CONCEPTS), 0
    return 0, 0


def column_results(src, before, after_rows) -> list:
    akey = src.get("akey", "content_id")
    pairs = [(before["by_key"][r[akey]], r) for r in after_rows if r[akey] in before["by_key"]]
    plan = []
    for p in src["plan"]:
        if p == ACC_COLS_PLACEHOLDER:
            plan += same([c for c in after_rows[0] if c.startswith("acc_")])
        else:
            plan.append(p)
    planned = [p[0] for p in plan]
    actual = list(after_rows[0].keys())
    if planned != actual:
        raise SystemExit(f"[오류] {src['id']}: 컬럼 계획이 실제 정제 파일과 다름. "
                         f"계획에만: {[c for c in planned if c not in actual]} / 파일에만: {[c for c in actual if c not in planned]}")

    out = []
    for order, (col, kind, spec, rule) in enumerate(plan, 1):
        name, method, executor, rule_doc = RULES[rule]
        fail, hold = fail_hold(col, after_rows)
        null_after = sum(1 for _, a in pairs if a[col] == "")
        row = {
            "dataset": src["id"], "order": order, "column": col, "kind": kind, "rule_id": rule, "rule_name": name,
            "method": method, "source_column": spec_name(spec), "executor": executor, "rule_doc": rule_doc,
            "skill": src["skill"], "stage_script": src["stage"],
            "comparable": "", "changed": "", "change_rate_pct": "", "generated": "",
            "null_before": "", "null_after": null_after, "failed": fail, "held": hold,
        }
        if kind == "map":
            values = [(before_value(b, spec), a[col]) for b, a in pairs]
            changed = [(b, a) for b, a in values if b != a]
            row.update(comparable=len(values), changed=len(changed),
                       change_rate_pct=round(100 * len(changed) / len(values), 2) if values else "",
                       null_before=sum(1 for b, _ in values if b == ""))
            ex = changed[0] if changed else next(((b, a) for b, a in values if a != ""), values[0])
            if rule == "NO_OP":
                row["category"] = "NO_OP" if not changed else "확인 필요"
                row["result"] = "NO_OP" if not changed else f"확인 필요: NO_OP인데 {len(changed):,}건 다름"
            elif changed:
                row["category"] = "값 변경"
                row["result"] = f"정제됨 ({len(changed):,}/{len(values):,}건 변경)"
            else:
                row["category"] = "검증만"
                row["result"] = "검증 통과, 값 변경 없음"
        else:
            generated = sum(1 for _, a in pairs if a[col] != "")
            row["generated"] = generated
            hit = next(((b, a) for b, a in pairs if a[col] != ""), pairs[0])
            ex = (before_value(hit[0], spec), hit[1][col])
            row["category"] = "파생·표시"
            row["result"] = (f"고정값 기록 ({generated:,}건)" if kind == "const"
                             else f"신규 생성 ({generated:,}/{len(pairs):,}건에 값)")
        extra = []
        if fail:
            extra.append(f"실패 {fail:,}")
        if hold:
            extra.append(f"보류 {hold:,}")
        if extra:
            row["result"] += " · " + ", ".join(extra)
        row["before_example"] = "(정제 전 컬럼 없음)" if spec is None else show(ex[0], spec)
        row["after_example"] = show(ex[1], col)
        row["content"] = f"[{rule}] {method}" if rule != "NO_OP" else "NO_OP — 정제 불필요, 값 그대로 전달"
        if kind != "const" and spec is not None and spec_name(spec) != col:
            row["content"] += f" (원본: {spec_name(spec)})"
        out.append(row)
    return out, len(pairs)


# ─────────────────────────────────────────
# 품질 규칙별 유효값
# ─────────────────────────────────────────

def coord_ok(lat, lng) -> bool:
    try:
        return 33.0 <= float(lat) <= 39.0 and 124.0 <= float(lng) <= 132.0
    except (TypeError, ValueError):
        return False


def name_ok(v: str) -> bool:
    return v != "" and v == normalize_text(v)


def addr_ok(v: str) -> bool:
    return v != "" and v == normalize_address(normalize_text(v))


def validity(src, before, after_rows, codes, concepts) -> dict:
    """{규칙키: (정제 전 유효, 정제 후 유효, 검사 대상 수)}. 규칙을 적용할 수 없는 키는 싣지 않는다."""
    akey = src.get("akey", "content_id")
    pairs = [(before["by_key"][r[akey]], r) for r in after_rows if r[akey] in before["by_key"]]
    n = len(pairs)
    bkeys = Counter(s(b[src["bkey"]]).strip() for b, _ in pairs)
    akeys = Counter(a[akey] for _, a in pairs)
    res = {"PK": (sum(1 for b, _ in pairs if s(b[src["bkey"]]).strip() and bkeys[s(b[src["bkey"]]).strip()] == 1),
                  sum(1 for _, a in pairs if a[akey] and akeys[a[akey]] == 1), n)}
    if src.get("reference"):
        res["K1"] = (sum(1 for b, _ in pairs if re.fullmatch(r"\d{10}", s(b["법정동코드"]))),
                     sum(1 for _, a in pairs if re.fullmatch(r"\d{10}", a["beopjeong_code"])), n)
        return res

    spec = {p[0]: p[2] for p in src["plan"] if p != ACC_COLS_PLACEHOLDER}
    res["NAME"] = (sum(1 for b, _ in pairs if name_ok(before_value(b, spec["name"]))),
                   sum(1 for _, a in pairs if name_ok(a["name_norm"])), n)
    k1_col = src.get("k1_before")
    res["K1"] = (sum(1 for b, _ in pairs if k1_col and s(b.get(k1_col)) in codes),
                 sum(1 for _, a in pairs if a["area_code"] in codes), n)
    res["K2"] = (sum(1 for b, _ in pairs if coord_ok(before_value(b, spec["lat"]), before_value(b, spec["lng"]))),
                 sum(1 for _, a in pairs if coord_ok(a["lat"], a["lng"])), n)
    res["K3"] = (sum(1 for b, _ in pairs if addr_ok(before_value(b, spec["addr"]))),
                 sum(1 for _, a in pairs if addr_ok(a["addr_norm"])), n)
    if src["time_pairs"]:
        res["K4"] = (sum(1 for b, _ in pairs for bc, _ in src["time_pairs"] if _ISO.match(s(b.get(bc)))),
                     sum(1 for _, a in pairs for _, ac in src["time_pairs"] if _ISO.match(a[ac])),
                     n * len(src["time_pairs"]))
    res["K5"] = (sum(1 for b, _ in pairs if before_value(b, spec["category_source"]) in concepts),
                 sum(1 for _, a in pairs if a["k5_skos_concept_id"] in concepts), n)
    return res


# ─────────────────────────────────────────
# 차트
# ─────────────────────────────────────────

INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
C_AFTER, C_BEFORE = "#2a78d6", "#eb6834"
CAT_COLORS = {"값 변경": "#2a78d6", "파생·표시": "#eb6834", "검증만": "#1baf7a", "NO_OP": "#eda100"}
CAT_LABEL = {"값 변경": "값이 바뀐 컬럼", "파생·표시": "새로 만든 컬럼 (파생·표시)", "검증만": "검증만 하고 값은 그대로", "NO_OP": "NO_OP"}


SHORT = {"tourapi": "TourAPI", "accessibility": "Accessibility", "foodservice": "Foodservice", "pet_tour": "Pet Tour",
         "parking": "주차장", "legal_dong": "법정동코드", "regional_tourism": "지역별 관광명소"}


def korean_font() -> str:
    """설치된 한글 글꼴 중 하나. 없으면 기본 글꼴(한글이 깨질 수 있음)."""
    from matplotlib import font_manager
    installed = {f.name for f in font_manager.fontManager.ttflist}
    return next((f for f in ("Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR") if f in installed), "sans-serif")


def setup_plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": korean_font(), "axes.unicode_minus": False,
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": INK2,
        "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
    })
    return plt


def style(ax, grid_axis="x"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / name, dpi=150, bbox_inches="tight", metadata={"Software": None})
    import matplotlib.pyplot as plt
    plt.close(fig)
    return f"charts/{name}"


def chart_a(plt, summary):
    labels = [d["title"] for d in summary][::-1]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    left = [0] * len(summary)
    for cat, color in CAT_COLORS.items():
        vals = [d["cats"].get(cat, 0) for d in summary][::-1]
        ax.barh(labels, vals, left=left, height=0.55, color=color, edgecolor=SURFACE, linewidth=2, label=CAT_LABEL[cat])
        for i, v in enumerate(vals):
            if v >= 4:
                ax.text(left[i] + v / 2, i, str(v), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        left = [a + b for a, b in zip(left, vals)]
    for i, total in enumerate(left):
        ax.text(total + 1, i, f"전체 {total}", va="center", color=INK2, fontsize=9)
    ax.set_xlim(0, max(left) * 1.12)
    ax.set_xlabel("컬럼 수")
    ax.set_title("A. 데이터셋별 정제 수행 현황 (컬럼 수)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=4, frameon=False, fontsize=9)
    style(ax)
    return save(fig, "A_columns_by_cleaning_type.png")


def chart_b_records(plt, summary):
    fig, axes = plt.subplots(1, len(summary), figsize=(14, 3.6))
    for ax, d in zip(axes, summary):
        vals = [d["rows_before"], d["rows_after"]]
        bars = ax.bar(["정제 전", "정제 후"], vals, width=0.5, color=[C_BEFORE, C_AFTER])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}", ha="center", va="bottom", fontsize=9, color=INK)
        ax.set_ylim(0, max(vals) * 1.18)
        ax.set_title(SHORT[d["id"]], fontsize=10)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0)
        if d["rows_before"] != d["rows_after"]:
            ax.text(0.5, -0.24, "차이는 서비스 범위 밖\n(폐업·업종) 제외", transform=ax.transAxes, ha="center", va="top", fontsize=8, color=MUTED)
    fig.suptitle("B-1. 데이터셋별 정제 전후 레코드 수 (패널마다 눈금이 다름)", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    return save(fig, "B1_records_before_after.png")


def chart_b_changed(plt, summary):
    labels = [d["title"] for d in summary][::-1]
    rates = [d["change_rate"] for d in summary][::-1]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.barh(labels, rates, height=0.5, color=C_AFTER)
    for i, d in enumerate(summary[::-1]):
        ax.text(rates[i] + 0.4, i, f"{rates[i]:.1f}%  ({d['changed']:,} / {d['comparable']:,}개 값)", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, max(rates) * 1.6 + 1)
    ax.set_xlabel("변경률 (%) = 변경된 값 / 비교 가능한 값")
    ax.set_title("B-2. 데이터셋별 변경된 값의 건수와 비율 (1:1 대응 컬럼 기준)")
    style(ax)
    return save(fig, "B2_changed_values.png")


def chart_d(plt, summary):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    data = summary[::-1]
    for i, d in enumerate(data):
        b, a = d["valid_before_pct"], d["valid_after_pct"]
        ax.plot([b, a], [i, i], color=AXIS, linewidth=2, zorder=1)
        ax.scatter([b], [i], s=70, color=C_BEFORE, zorder=2, edgecolor=SURFACE, linewidth=2)
        ax.scatter([a], [i], s=70, color=C_AFTER, zorder=3, edgecolor=SURFACE, linewidth=2)
        ax.text(min(a, 100) + 2, i, f"{b:.1f}% → {a:.1f}%  ({a - b:+.1f}%p)", va="center", fontsize=9, color=INK)
    ax.set_yticks(range(len(data)))
    ax.set_yticklabels([d["title"] for d in data])
    ax.set_xlim(0, 135)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("유효값 비율 (%) — 품질 규칙이 정의된 값만 집계")
    ax.set_title("D. 데이터셋별 품질 개선: 정제 전 → 정제 후 유효값 비율")
    ax.scatter([], [], s=70, color=C_BEFORE, label="정제 전")
    ax.scatter([], [], s=70, color=C_AFTER, label="정제 후")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=9)
    style(ax)
    return save(fig, "D_quality_improvement.png")


def chart_d_keys(plt, summary):
    keys = [k for k, _, _ in QUALITY_RULES]
    fig, axes = plt.subplots(2, 4, figsize=(15, 6.4), sharey=True)
    axes = axes.flatten()
    for ax, d in zip(axes, summary):
        for j, k in enumerate(keys):
            if k in d["validity"]:
                vb, va, n = d["validity"][k]
                pb, pa = 100 * vb / n, 100 * va / n
                ax.bar(j - 0.19, pb, width=0.34, color=C_BEFORE)
                ax.bar(j + 0.19, pa, width=0.34, color=C_AFTER)
                ax.text(j - 0.19, pb + 2, f"{pb:.0f}", ha="center", fontsize=7.5, color=INK2)
                ax.text(j + 0.19, pa + 2, f"{pa:.0f}", ha="center", fontsize=7.5, color=INK2)
            else:
                ax.text(j, 6, "N/A", ha="center", fontsize=8, color=MUTED)
        ax.set_xticks(range(len(keys)))
        ax.set_xticklabels(keys, fontsize=9)
        ax.set_ylim(0, 115)
        ax.set_yticks([0, 50, 100])
        ax.set_title(d["title"], fontsize=10)
        style(ax, "y")
    axes[-1].axis("off")
    axes[-1].bar([0], [0], color=C_BEFORE, label="정제 전 유효값 비율 (%)")
    axes[-1].bar([0], [0], color=C_AFTER, label="정제 후 유효값 비율 (%)")
    axes[-1].legend(loc="center", frameon=False, fontsize=10)
    fig.suptitle("C-2. 품질 규칙별 정제 전후 유효값 비율 (PK·이름·K1~K5)", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return save(fig, "C2_validity_by_rule.png")


def chart_c(plt, src, rows):
    mapped = [r for r in rows if r["kind"] == "map"]
    n = len(mapped)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, max(3.2, 0.24 * n + 1.4)), sharey=True, gridspec_kw={"width_ratios": [3, 2]})
    y = list(range(n))[::-1]
    rates = [float(r["change_rate_pct"] or 0) for r in mapped]
    ax1.barh(y, rates, height=0.6, color=C_AFTER)
    for yi, r, rate in zip(y, mapped, rates):
        ax1.text(rate + 1.5, yi, f"{r['changed']:,}건 ({rate:.1f}%)" if r["changed"] else "0", va="center", fontsize=7.5,
                 color=INK if r["changed"] else MUTED)
    ax1.set_yticks(y)
    ax1.set_yticklabels([r["column"] for r in mapped], fontsize=8)
    ax1.set_xlim(0, 135)
    ax1.set_xticks([0, 25, 50, 75, 100])
    ax1.set_xlabel("변경률 (%)")
    ax1.set_title("컬럼별 변경 건수·변경률", fontsize=10)
    ax1.set_ylim(-0.7, n - 0.3)
    style(ax1)
    nb = [int(r["null_before"]) for r in mapped]
    na = [int(r["null_after"]) for r in mapped]
    ax2.barh([v + 0.17 for v in y], nb, height=0.3, color=C_BEFORE, label="정제 전 결측")
    ax2.barh([v - 0.17 for v in y], na, height=0.3, color=C_AFTER, label="정제 후 결측")
    top = max(nb + na + [1])
    for yi, b, a in zip(y, nb, na):
        if b != a:
            ax2.text(max(a, b) + top * 0.02, yi, f"{b:,} → {a:,}", va="center", fontsize=7.5, color=INK)
    ax2.set_xlim(0, top * 1.3)
    ax2.set_xlabel("결측 건수")
    ax2.set_title("컬럼별 결측 건수 (정제 전·후)", fontsize=10)
    ax2.legend(loc="lower right", frameon=False, fontsize=8)
    style(ax2)
    fig.suptitle(f"C-1. {src['title']} — 정제 전 컬럼과 1:1 대응하는 {n}개 컬럼", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    return save(fig, f"C1_{src['id']}_columns.png")


# ─────────────────────────────────────────
# 문서
# ─────────────────────────────────────────

def md_cell(t) -> str:
    return str(t).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def inline(text: str) -> str:
    text = html.escape(str(text))
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def render_md(blocks) -> str:
    out = []
    for b in blocks:
        kind = b[0]
        if kind in ("h1", "h2", "h3"):
            out += ["#" * int(kind[1]) + " " + b[1], ""]
        elif kind == "p":
            out += [b[1], ""]
        elif kind == "ul":
            out += [f"- {i}" for i in b[1]] + [""]
        elif kind == "table":
            _, header, rows, right = b
            sep = ["---:" if i in right else "---" for i in range(len(header))]
            out += ["| " + " | ".join(md_cell(h) for h in header) + " |", "|" + "|".join(sep) + "|"]
            out += ["| " + " | ".join(md_cell(c) for c in r) + " |" for r in rows] + [""]
        elif kind == "img":
            out += [f"![{b[2]}]({b[1]})", ""]
    return "\n".join(out)


HTML_CSS = """
:root{--bg:#fbfbfa;--panel:#fff;--ink:#1f2328;--muted:#5d6570;--line:#dfe2e6;--head:#f1f3f5;--code:#eef1f4}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 "Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:26px;margin:0 0 12px}h2{font-size:21px;margin:40px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--line)}
h3{font-size:16px;margin:26px 0 8px}p,li{max-width:95ch}
code{background:var(--code);padding:1px 5px;border-radius:4px;font:13px/1.4 Consolas,"D2Coding",monospace}
.wrap{overflow-x:auto;margin:8px 0 18px;border:1px solid var(--line);border-radius:8px;background:var(--panel)}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:var(--head);font-weight:600;white-space:nowrap}td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
tbody tr:last-child td{border-bottom:0}td:first-child{white-space:nowrap}
img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px;margin:6px 0 18px;background:#fcfcfb}
@media print{.wrap{overflow:visible;border:0}table{font-size:10.5px}}
"""


def render_html(blocks, title) -> str:
    out = ['<!doctype html>', '<html lang="ko">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">', f"<title>{html.escape(title)}</title>",
           f"<style>{HTML_CSS}</style>", "</head>", "<body><main>"]
    for b in blocks:
        kind = b[0]
        if kind in ("h1", "h2", "h3"):
            out.append(f"<{kind}>{inline(b[1])}</{kind}>")
        elif kind == "p":
            out.append(f"<p>{inline(b[1])}</p>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in b[1]) + "</ul>")
        elif kind == "table":
            _, header, rows, right = b
            cls = lambda i: ' class="r"' if i in right else ""
            out.append('<div class="wrap"><table><thead><tr>' + "".join(f"<th{cls(i)}>{inline(h)}</th>" for i, h in enumerate(header))
                       + "</tr></thead><tbody>")
            out += ["<tr>" + "".join(f"<td{cls(i)}>{inline(c)}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows]
            out.append("</tbody></table></div>")
        elif kind == "img":
            data = base64.b64encode((OUT / b[1]).read_bytes()).decode("ascii")
            out.append(f'<img alt="{html.escape(b[2])}" src="data:image/png;base64,{data}">')
    out.append("</main></body></html>")
    return "\n".join(out) + "\n"


def to_csv(header, rows) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


RESULT_HEADER = ["컬럼명", "정제·전처리 내용", "정제 전 예시", "정제 후 예시", "변경 건수", "결과"]


def result_row(r) -> list:
    changed = f"{r['changed']:,}" if r["kind"] == "map" else "— (신규)"
    return [r["column"], r["content"], r["before_example"], r["after_example"], changed, r["result"]]


def pct(a, b) -> float:
    return round(100 * a / b, 2) if b else 0.0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    codes = {r["beopjeong_code"] for r in read_csv("data/normalized/beopjeongdong_normalized.csv")}
    concepts = {r["skos_concept_id"] for r in read_csv("data/metadata/k5_category_skos_map.csv")} - set(K5_NON_MAPPED_CONCEPTS)
    clean_log = {r["dataset"]: r for r in read_csv("logs/wk05_clean_log.csv")}
    validation = read_csv("logs/wk05_validation.csv")
    run_at = next(iter(clean_log.values()))["run_at"]
    version = next(iter(clean_log.values()))["script_version"]

    all_rows, summary = [], []
    for src in SOURCES:
        before = load_before(src)
        after_rows = read_csv(src["after"])
        rows, matched = column_results(src, before, after_rows)
        spec = read_csv(f"docs/data_design/column_dictionary/{src['dict']}_columns.csv")
        if [r["이름"] for r in spec] != [r["column"] for r in rows]:
            raise SystemExit(f"[오류] {src['id']}: 컬럼 명세 CSV가 정제 파일과 다름. 컬럼 사전을 먼저 재생성할 것")
        val = validity(src, before, after_rows, codes, concepts)
        mapped = [r for r in rows if r["kind"] == "map"]
        vb, va, vn = (sum(v[i] for v in val.values()) for i in range(3))
        log = clean_log.get(src["log"] or "", {})
        d = {
            "id": src["id"], "title": src["title"], "src": src, "rows": rows, "spec": spec, "validity": val,
            "rows_before": before["rows"], "rows_after": len(after_rows), "matched": matched,
            "out_of_scope": before["rows"] - matched, "log_note": log.get("note", ""),
            "columns": len(rows), "cats": Counter(r["category"] for r in rows),
            "comparable": sum(r["comparable"] for r in mapped), "changed": sum(r["changed"] for r in mapped),
            "failed_cols": sum(1 for r in rows if r["failed"]), "held": max((r["held"] for r in rows), default=0),
            "valid_before": vb, "valid_after": va, "valid_n": vn,
            "valid_before_pct": pct(vb, vn), "valid_after_pct": pct(va, vn),
        }
        d["change_rate"] = pct(d["changed"], d["comparable"])
        summary.append(d)
        all_rows += rows
        print(f"  [{src['id']}] {before['rows']:,} → {len(after_rows):,}행 | 컬럼 {len(rows)} | "
              f"변경 {d['changed']:,}/{d['comparable']:,} ({d['change_rate']}%) | 유효 {d['valid_before_pct']}% → {d['valid_after_pct']}%")

    odd = [f"{r['dataset']}.{r['column']}" for r in all_rows if r["category"] == "확인 필요"]
    if odd:
        raise SystemExit(f"[오류] NO_OP로 계획한 컬럼의 값이 다름: {odd}")

    # ── CSV ──
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    detail_cols = ["dataset", "order", "column", "kind", "category", "rule_id", "rule_name", "method", "source_column",
                   "before_example", "after_example", "comparable", "changed", "change_rate_pct", "generated",
                   "null_before", "null_after", "failed", "held", "result", "executor", "rule_doc", "stage_script", "skill"]
    files["column_cleaning_results_all.csv"] = to_csv(detail_cols, [[r[c] for c in detail_cols] for r in all_rows])
    for d in summary:
        files[f"{d['id']}_cleaning_results.csv"] = to_csv(RESULT_HEADER, [result_row(r) for r in d["rows"]])
    files["dataset_cleaning_summary.csv"] = to_csv(
        ["dataset", "title", "rows_before", "rows_after", "compared_records", "out_of_scope_records", "columns",
         "columns_value_changed", "columns_derived", "columns_verified_only", "columns_no_op",
         "comparable_values", "changed_values", "change_rate_pct",
         "quality_checked_values", "valid_before", "valid_after", "valid_before_pct", "valid_after_pct", "improvement_pp"],
        [[d["id"], d["title"], d["rows_before"], d["rows_after"], d["matched"], d["out_of_scope"], d["columns"],
          d["cats"]["값 변경"], d["cats"]["파생·표시"], d["cats"]["검증만"], d["cats"]["NO_OP"],
          d["comparable"], d["changed"], d["change_rate"], d["valid_n"], d["valid_before"], d["valid_after"],
          d["valid_before_pct"], d["valid_after_pct"], round(d["valid_after_pct"] - d["valid_before_pct"], 2)] for d in summary])
    files["quality_validity_by_key.csv"] = to_csv(
        ["dataset", "rule_key", "rule", "checked", "valid_before", "valid_after", "valid_before_pct", "valid_after_pct", "improvement_pp"],
        [[d["id"], k, desc, *( [d["validity"][k][2], d["validity"][k][0], d["validity"][k][1],
                               pct(d["validity"][k][0], d["validity"][k][2]), pct(d["validity"][k][1], d["validity"][k][2]),
                               round(pct(d["validity"][k][1], d["validity"][k][2]) - pct(d["validity"][k][0], d["validity"][k][2]), 2)]
                              if k in d["validity"] else ["N/A"] * 6)]
         for d in summary for k, _, desc in QUALITY_RULES])
    for name, data in files.items():
        (OUT / name).write_bytes(data)

    # ── 차트 ──
    plt = setup_plt()
    charts = {"A": chart_a(plt, summary), "B1": chart_b_records(plt, summary), "B2": chart_b_changed(plt, summary),
              "D": chart_d(plt, summary), "C2": chart_d_keys(plt, summary)}
    for d in summary:
        charts[f"C1_{d['id']}"] = chart_c(plt, d["src"], d["rows"])

    # ── 문서 ──
    total_cols = len(all_rows)
    cats = Counter(r["category"] for r in all_rows)
    tot_changed, tot_comp = sum(d["changed"] for d in summary), sum(d["comparable"] for d in summary)
    v_pass = Counter(v["result"] for v in validation)
    B = []
    B.append(("h1", "JDT 데이터셋별 컬럼 명세 및 정제·전처리 결과"))
    B.append(("p", f"군산시 당일여행 추천 시스템(JDT)의 수집원 {len(summary)}종, 정제 컬럼 {total_cols}개에 대한 컬럼 명세와 정제·전처리 수행 결과다. "
                   f"정제 파이프라인 {version} 실행분({run_at})의 산출물을 그대로 읽어 집계했다."))
    B.append(("ul", [
        f"컬럼 {total_cols}개 중 값이 바뀐 컬럼 **{cats['값 변경']}개**, 새로 만든 컬럼(파생·표시) **{cats['파생·표시']}개**, 검증만 한 컬럼 **{cats['검증만']}개**, NO_OP **{cats['NO_OP']}개**",
        f"정제 전 컬럼과 1:1로 비교할 수 있는 값 {tot_comp:,}개 중 **{tot_changed:,}개({pct(tot_changed, tot_comp)}%)** 가 바뀌었다",
        f"파이프라인 검증 결과: PASS {v_pass['PASS']} / FAIL {v_pass['FAIL']} / BLOCKED {v_pass['BLOCKED']} (`logs/wk05_validation.csv`)",
        "원본·정규화 파일은 수정하지 않았다. 정제 결과는 모두 별도 파일(`data/clean/` 등)이다",
    ]))
    B.append(("p", "**집계 기준**"))
    B.append(("ul", [
        "정제 전 = 정제 파이프라인이 읽는 입력 파일, 정제 후 = 정제 산출물. 같은 식별자를 가진 레코드끼리만 비교한다",
        "변경 건수 = 정제 전 컬럼과 1:1로 대응하는 컬럼에서 값이 달라진 레코드 수. 변경률 = 변경 건수 / 비교 가능한 값 수",
        "새로 만든 컬럼(법정동코드, 품질 표시 등)은 비교할 정제 전 값이 없으므로 변경 건수 대신 '신규'로 적고 생성 건수를 결과에 적는다",
        "폐업·서비스 밖 업종으로 빠진 Foodservice 12,429행은 범위 필터이지 컬럼 정제가 아니므로 변경 건수와 유효값 계산에서 뺀다",
        "유효값 비율은 아래 ⑤의 품질 규칙이 있는 값만 계산한다. 규칙이 없는 컬럼은 N/A다. 변경률은 품질 개선율이 아니다",
    ]))

    B.append(("h2", "① 수집원별 컬럼 명세"))
    B.append(("p", "각 수집원의 최신 정제 데이터셋에 실제로 있는 모든 컬럼이다. 예시는 해당 컬럼에서 처음 나오는 실제 값이고, 전화번호는 뒷자리를 가렸다. "
                   "같은 표가 Notion 가져오기용 CSV로 `docs/data_design/column_dictionary/`에 있다."))
    B.append(("table", ["수집원", "정제 데이터셋", "레코드 수", "컬럼 수", "Notion용 CSV"],
              [[d["title"], d["src"]["after"], f"{d['rows_after']:,}", d["columns"], f"{d['src']['dict']}_columns.csv"] for d in summary], {2, 3}))
    for d in summary:
        B.append(("h3", f"{d['title']} — {d['columns']}개 컬럼"))
        B.append(("table", ["이름", "한글 컬럼명", "데이터 타입/예시"], [[r["이름"], r["한글 컬럼명"], r["데이터 타입/예시"]] for r in d["spec"]], set()))

    B.append(("h2", "② Skill·Agent 목록"))
    B.append(("p", "컬럼마다 Skill을 따로 만들지 않고, Skill 하나가 여러 컬럼을 처리한다. 컬럼별로 어떤 규칙과 코드가 적용됐는지는 ③의 `[규칙ID]`와 아래 규칙표, "
                   "그리고 `column_cleaning_results_all.csv`의 `rule_id`·`executor`·`stage_script`·`skill` 컬럼으로 확인할 수 있다."))
    B.append(("table", ["Skill/Agent", "유형", "역할", "적용 데이터셋·컬럼", "실행 여부"], SKILL_ROWS(summary, run_at, version), set()))
    B.append(("p", "**규칙과 실행 코드** — ③의 `[규칙ID]`가 가리키는 내용이다."))
    used = Counter(r["rule_id"] for r in all_rows)
    B.append(("table", ["규칙ID", "규칙", "방법", "실행 코드 (scripts/clean/)", "규칙서 ID", "적용 컬럼 수"],
              [[k, v[0], v[1], v[2], v[3], used[k]] for k, v in RULES.items() if used[k]], {5}))

    B.append(("h2", "③ 컬럼별 정제 수행 결과"))
    B.append(("p", "모든 컬럼을 정제 파일의 컬럼 순서대로 실었다. 예시는 같은 레코드의 정제 전·후 값이며, 값이 바뀐 컬럼은 실제로 바뀐 레코드에서 골랐다."))
    for d in summary:
        c = d["cats"]
        B.append(("h3", f"{d['title']} — {d['columns']}개 컬럼"))
        B.append(("p", f"정제 전 `{d['src']['before']}` → 정제 후 `{d['src']['after']}` · 비교 레코드 {d['matched']:,}건 · "
                       f"값 변경 {c['값 변경']} / 신규 {c['파생·표시']} / 검증만 {c['검증만']} / NO_OP {c['NO_OP']} · "
                       f"Skill `{d['src']['skill']}` · 단계 `scripts/clean/{d['src']['stage']}`"))
        B.append(("table", RESULT_HEADER, [result_row(r) for r in d["rows"]], {4}))

    B.append(("h2", "④ 정제된 데이터셋"))
    B.append(("p", "원본과 정규화 파일은 그대로 두고 정제 결과를 별도 파일로 둔다. 파이프라인이 실행 전후 SHA-256을 비교한다 (`logs/wk05_input_sha256.csv`, 검증 V01)."))
    B.append(("table", ["수집원", "정제 전 파일", "정제 전 행 수", "정제된 사본", "정제 후 행 수", "차이"],
              [[d["title"], d["src"]["before"], f"{d['rows_before']:,}", d["src"]["after"], f"{d['rows_after']:,}",
                (f"{d['out_of_scope']:,}행은 서비스 범위 밖 (data/review/foodservice_excluded.csv). {d['log_note'].split('; 좌표')[0]}"
                 if d["out_of_scope"] else "없음")] for d in summary], {2, 4}))
    B.append(("ul", [
        "Foodservice는 좌표가 유효한 5,967건만 담은 `data/clean/foodservice_routable.csv`가 따로 있다 (같은 스키마). 좌표가 없는 8건도 `foodservice.csv`에는 남아 있다",
        "법정동코드는 장소가 아닌 참조 데이터라 `data/normalized/`에 둔다. 군산 140건은 `data/filtered/gunsan/beopjeongdong_gunsan.csv`",
        "지역별 관광명소 500건은 499건이 기존 TourAPI와 같은 contentid라 서비스 장소로 등록하지 않는다. 컬럼 정제 사본만 두고 `registration_decision`에 판정을 실었다",
        "제외·보류 행은 지우지 않고 `data/review/`에 사유와 함께 남긴다",
    ]))

    B.append(("h2", "⑤ 정제 통계 차트"))
    B.append(("h3", "A. 데이터셋별 정제 수행 현황"))
    B.append(("img", charts["A"], "데이터셋별 컬럼 수와 정제 유형"))
    B.append(("table", ["수집원", "전체 컬럼", "값이 바뀐 컬럼", "새로 만든 컬럼", "검증만", "NO_OP", "정제 수행 컬럼 (NO_OP 제외)"],
              [[d["title"], d["columns"], d["cats"]["값 변경"], d["cats"]["파생·표시"], d["cats"]["검증만"], d["cats"]["NO_OP"],
                d["columns"] - d["cats"]["NO_OP"]] for d in summary], {1, 2, 3, 4, 5, 6}))
    B.append(("h3", "B. 데이터셋별 정제 전후 비교"))
    B.append(("img", charts["B1"], "정제 전후 레코드 수"))
    B.append(("img", charts["B2"], "변경된 값의 건수와 비율"))
    B.append(("table", ["수집원", "정제 전 행", "정제 후 행", "비교 가능한 값", "변경된 값", "변경률", "정제 전 유효값", "정제 후 유효값"],
              [[d["title"], f"{d['rows_before']:,}", f"{d['rows_after']:,}", f"{d['comparable']:,}", f"{d['changed']:,}", f"{d['change_rate']}%",
                f"{d['valid_before_pct']}%", f"{d['valid_after_pct']}%"] for d in summary], {1, 2, 3, 4, 5, 6, 7}))
    B.append(("h3", "C. 컬럼별 정제 수행 결과"))
    B.append(("p", "왼쪽은 정제 전 컬럼과 1:1로 대응하는 컬럼의 변경 건수와 변경률, 오른쪽은 같은 컬럼의 정제 전·후 결측 건수다. 새로 만든 컬럼은 ③의 표에 생성 건수로 적었다."))
    for d in summary:
        B.append(("img", charts[f"C1_{d['id']}"], f"{d['title']} 컬럼별 변경률"))
    B.append(("img", charts["C2"], "품질 규칙별 정제 전후 유효값 비율"))
    B.append(("h3", "D. 데이터셋별 품질 개선"))
    B.append(("img", charts["D"], "데이터셋별 유효값 비율 변화"))
    B.append(("p", "**품질 규칙** — 유효값 비율은 이 규칙이 있는 값만 계산했다. 나머지 컬럼은 명확한 기준이 없어 N/A다."))
    B.append(("table", ["규칙", "대상", "유효 조건"], [[k, n, desc] for k, n, desc in QUALITY_RULES], set()))
    B.append(("table", ["수집원"] + [k for k, _, _ in QUALITY_RULES] + ["전체 (전 → 후)", "개선 폭"],
              [[d["title"]] + [(f"{pct(d['validity'][k][0], d['validity'][k][2]):.1f} → {pct(d['validity'][k][1], d['validity'][k][2]):.1f}"
                                if k in d["validity"] else "N/A") for k, _, _ in QUALITY_RULES]
               + [f"{d['valid_before_pct']}% → {d['valid_after_pct']}%", f"{d['valid_after_pct'] - d['valid_before_pct']:+.2f}%p"] for d in summary],
              set(range(1, 10))))
    B.append(("ul", [
        "K1·K4·K5의 정제 전 유효값이 0%에 가까운 것은 값이 틀렸다는 뜻이 아니다. 정제 전에는 표준 형식(10자리 법정동코드, ISO-8601, JDT 개념 ID)이 아니었다는 뜻이다. "
        "Foodservice·Pet Tour·주차장은 정제 전에 K1 컬럼 자체가 없다",
        "K1 유효는 '코드표에 있는 코드를 가졌다'는 뜻이며 수준(동·리/읍면/시군구)은 따지지 않는다. 동·리 수준까지 확정된 비율은 ③의 `k1_beopjeong_code` 보류 건수로 본다",
        "K2 유효는 값 범위만 본다. Foodservice와 주차장의 좌표계는 공식 확인이 안 된 상태다 (`k2_crs_status` = assumed_wgs84_unverified, 검증 B01·B02 BLOCKED)",
        "K3 유효는 문자열 형식만 본다. 공식 도로명주소 검증은 하지 않았다 (검증 B03 BLOCKED)",
        "지역별 관광명소의 K1·K3가 100%가 아닌 것은 주소가 없는 16건과 코드표에 없는 법정동명 1건 때문이다",
    ]))

    md = render_md(B)
    (OUT / "JDT_p4_cleaning_submission.md").write_bytes(md.encode("utf-8"))
    (OUT / "JDT_p4_cleaning_submission.html").write_bytes(render_html(B, "JDT 컬럼 명세 및 정제·전처리 결과").encode("utf-8"))

    # ── 자체 검증 ──
    problems = []
    for name in files:
        parsed = list(csv.reader(io.StringIO((OUT / name).read_text(encoding="utf-8-sig"), newline="")))
        if len({len(r) for r in parsed}) != 1:
            problems.append(f"{name}: 열 수 불일치")
    width = None
    for no, line in enumerate(md.split("\n"), 1):
        if line.startswith("|"):
            n = len(re.findall(r"(?<!\\)\|", line))
            width = width or n
            if n != width:
                problems.append(f"MD {no}행 열 수 불일치")
        else:
            width = None
    spec_total = sum(len(d["spec"]) for d in summary)
    if spec_total != total_cols:
        problems.append("명세 컬럼 수 ≠ 결과 컬럼 수")

    print(f"\n수집원 {len(summary)}종 / 컬럼 {total_cols}개: 값 변경 {cats['값 변경']} · 신규 {cats['파생·표시']} · 검증만 {cats['검증만']} · NO_OP {cats['NO_OP']}")
    print(f"변경된 값 {tot_changed:,} / 비교 가능 {tot_comp:,} ({pct(tot_changed, tot_comp)}%)")
    print(f"산출물: {OUT.relative_to(ROOT).as_posix()}/ (CSV {len(files)}개, PNG {len(charts)}개, md·html)")
    if problems:
        print("[실패] " + "; ".join(problems))
        return 1
    print("[통과] CSV 열 수 일정 · Markdown 표 열 수 일정 · 명세와 결과의 컬럼 수 일치 · NO_OP 컬럼 값 불변")
    return 0


def SKILL_ROWS(summary, run_at, version) -> list:
    p4 = [d for d in summary if d["src"]["skill"] == P4]
    rep = [d for d in summary if d["src"]["skill"] == REPORT_SKILL]
    return [
        [f"`{P4}`", "Skill (`.claude/skills/jdt-p4-clean/SKILL.md`)",
         "정제 파이프라인(00~08 단계) 실행, 검증(09), 규칙서·보고서 생성(10)",
         ", ".join(f"{d['title']} {d['columns']}개" for d in p4) + f" — 합계 {sum(d['columns'] for d in p4)}개 컬럼. 규칙 ID·TXT·NAME·ADDR·COORD·K1·TIME·K5·FLAG 등",
         f"파이프라인은 실행됨 (로그 {run_at}, v{version}). 이 문서를 만든 세션에서는 Skill 도구로 호출하지 않았고 그 실행 결과를 재사용했다. "
         "당시 실행이 Skill 도구 호출이었는지 직접 Python 실행이었는지는 로그로 구분할 수 없다"],
        [f"`{REPORT_SKILL}`", "Skill (`.claude/skills/jdt-column-cleaning-report/SKILL.md`)",
         "지역별 관광명소 컬럼 정제 사본 생성(11), 컬럼 명세 재생성, 컬럼별 정제 결과표·통계·차트·제출 문서 생성",
         ", ".join(f"{d['title']} {d['columns']}개" for d in rep) + " 컬럼의 정제, 그리고 전 수집원의 결과 집계",
         SKILL_REPORT_STATUS],
        ["Agent", "—", "사용하지 않음", "—", "하위 Agent를 만들거나 실행하지 않았다. 모든 처리는 위 Skill이 가리키는 Python 스크립트가 수행한다"],
    ]


# 이 Skill을 Skill 도구로 실제 호출했는지 여부. 호출 방식이 바뀌면 이 문장을 고친다.
SKILL_REPORT_STATUS = ("파일 작성함. 스크립트 3개(`11_clean_tourist_spots_sample.py`, `generate_column_dictionary.py`, `build_cleaning_results.py`)는 "
                       "직접 Python 명령으로 실행했다. Skill 도구 호출로 실행한 것이 아니다")


if __name__ == "__main__":
    sys.exit(main())
