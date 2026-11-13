"""
한국관광공사 무장애 여행 정보 정규화 스크립트.

입력:
  data/raw/accessibility/accessibility_list.json  (areaBasedList2 전체)
  data/raw/accessibility/details/{contentid}.json (detailWithTour2 개별)
  data/raw/accessibility/detail_cache.json        (수집 상태 cache)

출력:
  data/normalized/accessibility_normalized.csv

정책:
  - 지역/업종/영업상태 필터 없음
  - 무장애 정보 미보유 행도 삭제하지 않음 (null로 보존)
  - 좌표는 WGS84 확인 범위 검증 후 사용 (범위 밖이면 빈 값)
  - 텍스트 무장애 정보를 boolean으로 단순 변환하지 않음
    → 원문 필드(_raw) + 텍스트 있음 여부(_available) 같이 저장
  - 지역코드는 체계별 열에 원천 값 그대로 둔다(데이터 계약 source_region_codes)
    → area_code·sigungu_code = 구 지역코드(areacode·sigungucode), ldong_regn_cd·ldong_signgu_cd = 법정동 코드
    → 한쪽이 비어도 다른 체계의 값으로 채우지 않는다(S2-B2 전에는 법정동 코드로 채웠다)
  - K1_name~K5_category는 구형 호환 열이다(계약 LEGACY_K_COLUMNS). 새 코드는 읽지 않는다
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402

LIST_FILE = ROOT / "data" / "raw" / "accessibility" / "accessibility_list.json"
DETAILS_DIR = ROOT / "data" / "raw" / "accessibility" / "details"
CACHE_FILE = ROOT / "data" / "raw" / "accessibility" / "detail_cache.json"

OUTPUT_FILE = ROOT / "data" / "normalized" / "accessibility_normalized.csv"
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

if not LIST_FILE.exists():
    raise FileNotFoundError(
        "목록 파일이 없습니다. 먼저 01_collect_accessibility.py를 실행하세요."
    )


# ==================================================
# 유틸
# ==================================================

def nfc(value):
    if value is None:
        return ""
    value = str(value)
    value = unicodedata.normalize("NFC", value)
    value = value.strip()
    value = re.sub(r"\s+", " ", value)
    return value


def normalize_name(value):
    return nfc(value).replace(" ", "")


def coord_wgs84(val_str):
    """WGS84 범위 검증 후 float 반환. 범위 밖이면 None."""
    try:
        v = float(val_str)
    except (ValueError, TypeError):
        return None
    # 좌표 범위 검증 (한국 영역)
    if 33.0 <= v <= 39.0 or 124.0 <= v <= 132.0:
        return v
    return None


def parse_coords(mapx, mapy):
    """mapx=경도, mapy=위도로 정규화."""
    x = coord_wgs84(mapx)  # 경도 후보
    y = coord_wgs84(mapy)  # 위도 후보

    if x is None or y is None:
        return "", ""

    # mapx가 경도(124~132), mapy가 위도(33~39)인 경우
    if 124.0 <= x <= 132.0 and 33.0 <= y <= 39.0:
        return y, x  # (latitude, longitude)

    # mapx가 위도(33~39), mapy가 경도(124~132)인 경우 (드묾)
    if 33.0 <= x <= 39.0 and 124.0 <= y <= 132.0:
        return x, y

    return "", ""


# contenttypeid → 카테고리 (KorWithService2 공식 분류 동일)
CONTENT_TYPE_MAP = {
    "12": "tourist_attraction",
    "14": "cultural_facility",
    "15": "event",
    "25": "travel_course",
    "28": "leisure_sports",
    "32": "accommodation",
    "38": "shopping",
    "39": "food",
}

# detailWithTour2 접근성 필드 목록 (실제 응답 기반)
ACCESSIBILITY_FIELDS = [
    "wheelchair",      # 휠체어 접근
    "exit",            # 출입구
    "elevator",        # 엘리베이터
    "parking",         # 장애인 주차
    "restroom",        # 장애인 화장실
    "route",           # 관람로/경로
    "room",            # 객실 (숙박)
    "ticketoffice",    # 매표소
    "promotion",       # 안내/홍보물
    "braileblock",     # 점자블록
    "brailepromotion", # 점자안내물
    "audioguide",      # 오디오 가이드
    "videoguide",      # 영상 가이드
    "signguide",       # 수화 안내
    "guidesystem",     # 안내 시스템
    "guidehuman",      # 안내원
    "helpdog",         # 안내견
    "blindhandicapetc",    # 시각장애 기타
    "hearinghandicapetc",  # 청각장애 기타
    "hearingroom",     # 청각장애인실
    "auditorium",      # 관람석
    "publictransport", # 대중교통 접근
    "stroller",        # 유모차
    "lactationroom",   # 수유실
    "babysparechair",  # 유아의자
    "infantsfamilyetc",# 영유아 기타
    "handicapetc",     # 장애인 기타
    "bigprint",        # 큰글자 안내
]


# ==================================================
# 로드
# ==================================================

print("목록 파일 로드 중...")
with open(LIST_FILE, "r", encoding="utf-8") as f:
    list_data = json.load(f)

all_items = list_data["items"]
print(f"목록 건수: {len(all_items)}")

# detail cache 로드
cache = {}
if CACHE_FILE.exists():
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        cache = json.load(f)

detail_fetched = sum(1 for v in cache.values() if v == "fetched")
detail_no_data = sum(1 for v in cache.values() if v == "no_data")
print(f"상세 수집 완료: {detail_fetched}건 / 미보유: {detail_no_data}건 / 전체 cache: {len(cache)}")


# ==================================================
# 정규화
# ==================================================

rows = []

for item in all_items:
    contentid = nfc(item.get("contentid", ""))

    name = nfc(item.get("title", ""))
    normalized_name = normalize_name(name)

    addr1 = nfc(item.get("addr1", ""))
    addr2 = nfc(item.get("addr2", ""))
    address = nfc(f"{addr1} {addr2}".strip())
    normalized_address = address

    mapx = nfc(item.get("mapx", ""))
    mapy = nfc(item.get("mapy", ""))
    latitude, longitude = parse_coords(mapx, mapy)

    content_type_id = nfc(item.get("contenttypeid", ""))
    normalized_category = CONTENT_TYPE_MAP.get(content_type_id, "other")

    # 구 지역코드와 법정동 코드를 다른 열에 둔다(서로 채우지 않음)
    region = C.source_region_codes(item)

    # 신규 분류 체계 (lclsSystm1~3)
    cls1 = nfc(item.get("lclsSystm1", ""))
    cls2 = nfc(item.get("lclsSystm2", ""))
    cls3 = nfc(item.get("lclsSystm3", ""))

    row = {
        "source": "KOR_WITH_SERVICE2",
        "source_id": contentid,
        "name": name,
        "normalized_name": normalized_name,
        "address": address,
        "normalized_address": normalized_address,
        "latitude": latitude,
        "longitude": longitude,
        "contenttypeid": content_type_id,
        "cat1": nfc(item.get("cat1", "")),
        "cat2": nfc(item.get("cat2", "")),
        "cat3": nfc(item.get("cat3", "")),
        "lclsSystm1": cls1,
        "lclsSystm2": cls2,
        "lclsSystm3": cls3,
        "normalized_category": normalized_category,
        **region,
        "zipcode": nfc(item.get("zipcode", "")),
        "tel": nfc(item.get("tel", "")),
        "first_image": nfc(item.get("firstimage", "")),
        "created_time": nfc(item.get("createdtime", "")),
        "modified_time": nfc(item.get("modifiedtime", "")),
        # 무장애 상세 수집 상태
        "detail_status": cache.get(contentid, "not_collected"),
    }

    # 무장애 전용 필드 병합
    detail = {}
    if cache.get(contentid) == "fetched":
        detail_path = DETAILS_DIR / f"{contentid}.json"
        if detail_path.exists():
            with open(detail_path, "r", encoding="utf-8") as f:
                detail = json.load(f)

    for field in ACCESSIBILITY_FIELDS:
        raw_val = nfc(detail.get(field, ""))
        # 원문 보존 + 텍스트 유무로 available 파생
        row[f"acc_{field}_raw"] = raw_val
        row[f"acc_{field}_available"] = (
            True if raw_val else (False if cache.get(contentid) in ("fetched", "no_data") else None)
        )

    # 구형 호환 열(계약 LEGACY_K_COLUMNS). 공식 K1~K5와 번호 의미가 다르며 새 코드는 읽지 않는다
    row["K1_name"] = normalized_name
    row["K2_address"] = normalized_address
    row["K3_latitude"] = latitude
    row["K4_longitude"] = longitude
    row["K5_category"] = normalized_category

    rows.append(row)


df = pd.DataFrame(rows)

# source_id 중복 확인 (삭제하지 않고 보고용으로만)
dup_count = df["source_id"].duplicated(keep=False).sum()
if dup_count > 0:
    print(f"⚠ source_id 중복 {dup_count}건 — 정규화 이전/이후 건수 비교에 포함됨")

df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig",
)

print("\n=== 정규화 완료 ===")
print(f"전체 행 수: {len(df)}")
print(f"source_id 고유 수: {df['source_id'].nunique()}")
print(f"source_id 중복: {dup_count}")
print(f"\n좌표 결측: {( (df['latitude'] == '') | df['latitude'].isna() ).sum()}")
print(f"주소 결측: {( (df['normalized_address'] == '') | df['normalized_address'].isna() ).sum()}")
print(f"이름 결측: {( (df['normalized_name'] == '') | df['normalized_name'].isna() ).sum()}")

print("\n지역코드(체계별, 빈 값은 원천에 없음):")
for col in C.NORMALIZED_REGION_FIELDS:
    print(f"  {col:16s} 값 있음 {(df[col] != '').sum():,} / 빈 값 {(df[col] == '').sum():,}")

print(f"\ndetail_status 분포:")
print(df["detail_status"].value_counts().to_string())

print(f"\nnormalized_category 분포:")
print(df["normalized_category"].value_counts().to_string())

print(f"\n저장 위치: {OUTPUT_FILE}")
