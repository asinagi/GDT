import json
from datetime import date
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

NORMALIZED_FILE = (
    ROOT / "data" / "normalized" / "tourapi_normalized.csv"
)

METADATA_DIR = ROOT / "data" / "metadata"
METADATA_FILE = METADATA_DIR / "tourapi_metadata.json"

CATALOG_FILE = ROOT / "docs" / "datasets.csv"

METADATA_DIR.mkdir(parents=True, exist_ok=True)
CATALOG_FILE.parent.mkdir(parents=True, exist_ok=True)


if not NORMALIZED_FILE.exists():
    raise FileNotFoundError(
        f"정규화 CSV가 없습니다.\n"
        f"먼저 03_normalize.py를 실행하세요.\n"
        f"예상 경로: {NORMALIZED_FILE}"
    )

df = pd.read_csv(
    NORMALIZED_FILE,
    dtype=str,
    keep_default_na=False,
    encoding="utf-8-sig",
)

row_count = len(df)
unique_count = df["source_id"].nunique()

linking_keys = [
    "K1_name",
    "K2_address",
    "K3_latitude",
    "K4_longitude",
    "K5_category",
]

missing_linking_keys = {}

for col in linking_keys:
    if col in df.columns:
        missing = (
            df[col].isna()
            | (df[col].astype(str).str.strip() == "")
        ).sum()

        missing_linking_keys[col] = int(missing)

today = date.today()

dataset_id = "TOURAPI-KR-" + today.strftime("%Y%m%d")

# 지역별 분포 (참고용 통계 — 필터링 용도 아님)
area_dist = {}
if "area_code" in df.columns:
    area_dist = df["area_code"].value_counts().to_dict()
    area_dist = {str(k): int(v) for k, v in area_dist.items()}

# 카테고리 분포
cat_dist = {}
if "normalized_category" in df.columns:
    cat_dist = df["normalized_category"].value_counts().to_dict()
    cat_dist = {str(k): int(v) for k, v in cat_dist.items()}

# 좌표 결측
coord_missing = int(
    (
        df["K3_latitude"].isna()
        | (df["K3_latitude"].astype(str).str.strip() == "")
    ).sum()
)

metadata = {
    "dataset_id": dataset_id,

    "title": "한국관광공사 TourAPI 전국 관광정보",

    "description":
        "한국관광공사 TourAPI KorService2/areaBasedList2에서 "
        "수집한 전국 관광정보를 프로젝트 공통 규칙에 따라 "
        "정규화한 데이터셋. 지역/업종 필터 없음.",

    "provider": "한국관광공사",

    "source_portal": "공공데이터포털",

    "portal_url":
        "https://www.data.go.kr/data/15101578/openapi.do",

    "api_or_file": "OpenAPI",

    "api": {
        "service": "KorService2",
        "endpoint": "areaBasedList2",
        "scope": "전국 전체 (areaCode/sigunguCode 미지정)",
    },

    "license":
        "이용허락범위 제한 없음; "
        "이미지는 공공누리 1유형/3유형 등 개별 조건 확인",

    "retrieved_at": today.isoformat(),

    "raw_file": "data/raw/tourapi/tourapi_all.json",

    "normalized_file":
        "data/normalized/tourapi_normalized.csv",

    "format": "CSV",

    "encoding": "UTF-8-SIG",

    "raw_row_count": row_count,

    "normalized_row_count": row_count,

    "primary_key": "source_id",

    "source_primary_key": "contentid",

    "coordinate_system": "WGS84 (TourAPI 제공값 그대로 사용)",

    "normalization_rules": [
        "컬럼명 통일 (source_id, name, address, latitude, longitude 등)",
        "문자열 Unicode NFC 정규화",
        "앞뒤 공백 제거 및 연속 공백 단일화",
        "contenttypeid → normalized_category 표준화 (삭제 없음)",
        "미등록 카테고리는 other로 보존",
        "원본 제공 좌표값 그대로 사용 (WGS84 확인됨)",
        "contentid 기준 중복 제거 (API 페이지 중복 수집분만)",
        "지역/업종/영업상태 필터 없음",
    ],

    "known_missing_fields": [],

    "linking_keys": linking_keys,

    "linking_key_missing_count": missing_linking_keys,

    "coordinate_missing_count": coord_missing,

    "category_distribution": cat_dist,

    "area_distribution_sample": dict(
        list(area_dist.items())[:20]
    ),

    "columns": list(df.columns),

    "notes":
        f"정규화 인스턴스 {row_count}건. "
        f"source_id 고유값 {unique_count}건. "
        "군산시 포함 전국 데이터. "
        "지역별 조회는 area_code/sigungu_code 컬럼으로 서비스 계층에서 수행.",
}


with open(METADATA_FILE, "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)


# --------------------------------------------------
# docs/datasets.csv 갱신
# 기존 TOURAPI-GUNSAN- 행은 교체
# --------------------------------------------------

catalog_row = {
    "dataset_id": dataset_id,
    "title": metadata["title"],
    "provider": metadata["provider"],
    "portal_url": metadata["portal_url"],
    "api_or_file": "OpenAPI: KorService2/areaBasedList2",
    "license": metadata["license"],
    "retrieved_at": metadata["retrieved_at"],
    "row_count": row_count,
    "key_columns": metadata["primary_key"],
    "linking_keys": ";".join(linking_keys),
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

    # 기존 전국 TourAPI 항목만 교체 (PET 등 다른 파생 항목은 유지)
    old = old[
        ~old["dataset_id"]
        .astype(str)
        .str.match(r"^TOURAPI-GUNSAN-\d{8}$")
    ]

    old = old[
        ~old["dataset_id"]
        .astype(str)
        .str.match(r"^TOURAPI-KR-\d{8}$")
    ]

    catalog = pd.concat([old, new_row], ignore_index=True)

else:

    catalog = new_row


catalog.to_csv(
    CATALOG_FILE,
    index=False,
    encoding="utf-8-sig",
)


print("메타데이터 생성 완료")
print("JSON 메타데이터:", METADATA_FILE)
print("정규화 CSV:", NORMALIZED_FILE)
print("데이터셋 카탈로그:", CATALOG_FILE)
print()
print("인스턴스 행 수:", row_count)
print("source_id 고유 개수:", unique_count)
print("좌표 결측:", coord_missing)
print("연결키 결측:", missing_linking_keys)
