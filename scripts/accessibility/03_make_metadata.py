import json
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

NORMALIZED_FILE = ROOT / "data" / "normalized" / "accessibility_normalized.csv"
MANIFEST_FILE = ROOT / "data" / "raw" / "accessibility" / "accessibility_manifest.json"
METADATA_FILE = ROOT / "data" / "metadata" / "accessibility_metadata.json"
CATALOG_FILE = ROOT / "docs" / "datasets.csv"

METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)

if not NORMALIZED_FILE.exists():
    raise FileNotFoundError(
        "정규화 CSV가 없습니다. 먼저 02_normalize_accessibility.py를 실행하세요."
    )

df = pd.read_csv(
    NORMALIZED_FILE,
    dtype=str,
    keep_default_na=False,
    encoding="utf-8-sig",
)

# dataset_id·retrieved_at은 원천 수집 정보다. 메타데이터를 다시 만들어도 실행 날짜로 바꾸지 않는다.
previous = {}
if METADATA_FILE.exists():
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        previous = json.load(f)
today = date.today()
retrieved_at = previous.get("retrieved_at", today.isoformat())
dataset_id = previous.get("dataset_id", "ACCESSIBILITY-KR-" + retrieved_at.replace("-", ""))

# 결측 집계는 표준 열로 한다(정규화본의 구형 K 임시 열은 이 열들의 복사본, 계약 LEGACY_K_COLUMNS)
linking_keys = ["normalized_name", "normalized_address", "latitude", "longitude", "normalized_category"]

missing_counts = {}
for col in linking_keys:
    missing_counts[col] = int(
        (df[col].isna() | (df[col].astype(str).str.strip() == "")).sum()
    )

coord_missing = missing_counts.get("latitude", 0)

# 카테고리 분포
cat_dist = {}
if "normalized_category" in df.columns:
    cat_dist = df["normalized_category"].value_counts().to_dict()
    cat_dist = {str(k): int(v) for k, v in cat_dist.items()}

# 무장애 상세 수집 상태 분포
detail_dist = {}
if "detail_status" in df.columns:
    detail_dist = df["detail_status"].value_counts().to_dict()
    detail_dist = {str(k): int(v) for k, v in detail_dist.items()}

# 지역 분포 (상위 20). 구 지역코드와 법정동 시도 코드는 다른 체계라 따로 센다. 빈 값은 원천에 없음
def top20(col):
    values = df.loc[df[col] != "", col]
    return {str(k): int(v) for k, v in values.value_counts().head(20).items()}


area_dist = top20("area_code")
ldong_dist = top20("ldong_regn_cd")
region_empty = {col: int((df[col] == "").sum())
                for col in ("area_code", "sigungu_code", "ldong_regn_cd", "ldong_signgu_cd")}

# manifest 로드
manifest = {}
if MANIFEST_FILE.exists():
    with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
        manifest = json.load(f)

# 무장애 정보 가용 건수
acc_available = int(
    detail_dist.get("fetched", 0)
)
acc_no_data = int(
    detail_dist.get("no_data", 0)
)
acc_pending = int(
    detail_dist.get("not_collected", 0)
)

metadata = {
    "dataset_id": dataset_id,

    "title": "한국관광공사 무장애 여행 정보 (KorWithService2) 전국 정규화 데이터",

    "description":
        "한국관광공사 KorWithService2/areaBasedList2에서 수집한 전국 무장애 "
        "여행지 정보와 detailWithTour2 무장애 편의시설 상세 정보를 정규화한 데이터셋. "
        "지역/업종 필터 없음. 무장애 정보 미보유 행도 보존.",

    "provider": "한국관광공사",

    "source_portal": "공공데이터포털",

    "portal_url": "https://www.data.go.kr/data/15101897/openapi.do",

    "api_or_file": "OpenAPI",

    "api_service": "KorWithService2",

    "endpoints_used": [
        "KorWithService2/areaBasedList2 (전국 목록)",
        "KorWithService2/detailWithTour2 (무장애 상세, contentid별)",
    ],

    "license": "이용허락범위 제한 없음",

    "retrieved_at": retrieved_at,

    "raw_file": "data/raw/accessibility/accessibility_list.json",

    "raw_details_dir": "data/raw/accessibility/details/",

    "normalized_file": "data/normalized/accessibility_normalized.csv",

    "format": "CSV",

    "encoding": "UTF-8-SIG",

    "raw_row_count": len(df),

    "normalized_row_count": len(df),

    "unique_source_id": int(df["source_id"].nunique()),

    "duplicate_source_id": int(
        df["source_id"].duplicated(keep=False).sum()
    ),

    "primary_key": "source_id",

    "source_primary_key": "contentid",

    "coordinate_system": "WGS84 (mapx=경도, mapy=위도; 범위 33~39°N, 124~132°E 검증)",

    "detail_collection_status": {
        "total_list": manifest.get("list_total", len(df)),
        "detail_fetched": acc_available,
        "detail_no_data": acc_no_data,
        "detail_pending": acc_pending,
        "note": "detailWithTour2는 contentid별 개별 호출. 개발계정 1,000회/일 제한으로 분할 수집. "
                "01_collect_accessibility.py 재실행 시 checkpoint/resume로 이어서 수집.",
    },

    "normalization_rules": [
        "문자열 Unicode NFC 정규화",
        "앞뒤 공백 및 연속 공백 정리",
        "contenttypeid → normalized_category 매핑 (삭제 없음)",
        "mapx/mapy WGS84 범위 검증 (124~132°E, 33~39°N)",
        "무장애 텍스트 정보: acc_*_raw(원문) + acc_*_available(유무) 분리 저장",
        "acc_*_available = True(텍스트 있음) / False(수집됐으나 빈 값) / None(미수집)",
        "지역코드는 체계별 열에 원천 값 그대로: area_code·sigungu_code = 구 지역코드(areacode·sigungucode), "
        "ldong_regn_cd·ldong_signgu_cd = 법정동 코드. 한쪽이 비어도 다른 체계 값으로 채우지 않음(2026-11-03 S2-B2)",
        "지역/업종/영업상태 필터 없음",
        "좌표 결측 행 삭제 없음",
    ],

    "coordinate_missing_count": coord_missing,

    "missing_counts": missing_counts,

    "category_distribution": cat_dist,

    "area_distribution_top20": area_dist,

    "ldong_regn_distribution_top20": ldong_dist,

    "region_code_empty_counts": region_empty,

    "detail_status_distribution": detail_dist,

    "known_missing_fields": [
        f"areacode/sigungucode — {region_empty['area_code']:,}건 비어 있음(원천에 없음). "
        f"법정동 코드는 ldong_regn_cd·ldong_signgu_cd에 따로 있음(빈 값 {region_empty['ldong_regn_cd']:,}건)"
    ],

    "notes": (
        "무장애 상세(detailWithTour2) 미수집 건은 acc_*_available=None으로 표시. "
        "01_collect_accessibility.py 재실행 시 자동으로 이어받아 수집. "
        "군산시 포함 전국 데이터. 군산 범위는 scripts/filter/filter_gunsan.py가 법정동 코드·주소·구 지역코드로 판정."
    ),

    "linked_dataset": "TOURAPI-KR-* (contentid 공유 가능 — 서비스 계층에서 조인)",

    "columns": list(df.columns),
}

with open(METADATA_FILE, "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)


# --------------------------------------------------
# docs/datasets.csv 갱신 (기존 ACCESSIBILITY-KR- 행 교체)
# --------------------------------------------------

catalog_row = {
    "dataset_id": dataset_id,
    "title": metadata["title"],
    "provider": metadata["provider"],
    "portal_url": metadata["portal_url"],
    "api_or_file": "OpenAPI: KorWithService2",
    "license": metadata["license"],
    "retrieved_at": metadata["retrieved_at"],
    "row_count": metadata["normalized_row_count"],
    "key_columns": "source_id",
    "linking_keys": "K1;K2;K3;K4;K5",
    "notes": metadata["notes"],
}

new_row = pd.DataFrame([catalog_row])

if CATALOG_FILE.exists():
    old = pd.read_csv(
        CATALOG_FILE,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )
    old = old[
        ~old["dataset_id"].astype(str).str.match(r"^ACCESSIBILITY-KR-\d{8}$")
    ]
    catalog = pd.concat([old, new_row], ignore_index=True)
else:
    catalog = new_row

catalog.to_csv(CATALOG_FILE, index=False, encoding="utf-8-sig")

print("메타데이터 생성 완료")
print("JSON 메타데이터:", METADATA_FILE)
print("데이터셋 카탈로그:", CATALOG_FILE)
print()
print("정규화 행 수:", len(df))
print("source_id 고유:", df["source_id"].nunique())
print("좌표 결측:", coord_missing)
print("무장애 상세 수집:", acc_available)
print("무장애 상세 미보유:", acc_no_data)
print("무장애 상세 미수집:", acc_pending)
