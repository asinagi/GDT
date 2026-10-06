import json
from datetime import date
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

NORMALIZED_FILE = (
    ROOT
    / "data"
    / "normalized"
    / "foodservice_normalized.csv"
)

METADATA_FILE = (
    ROOT
    / "data"
    / "metadata"
    / "foodservice_metadata.json"
)

CATALOG_FILE = (
    ROOT
    / "docs"
    / "datasets.csv"
)

METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
CATALOG_FILE.parent.mkdir(parents=True, exist_ok=True)


if not NORMALIZED_FILE.exists():

    raise FileNotFoundError(
        "정규화 CSV가 없습니다.\n"
        "먼저 다음 파일을 실행하세요.\n"
        "py scripts\\foodservice\\02_normalize.py"
    )


df = pd.read_csv(
    NORMALIZED_FILE,
    dtype=str,
    keep_default_na=False,
    encoding="utf-8-sig",
)


today = date.today()

dataset_id = "FOODSERVICE-KR-" + today.strftime("%Y%m%d")


linking_keys = [
    "K1_name",
    "K2_address",
    "K3_latitude",
    "K4_longitude",
    "K5_category",
]

missing_counts = {}

for col in linking_keys:

    missing_counts[col] = int(
        (
            df[col].isna()
            | (df[col].astype(str).str.strip() == "")
        ).sum()
    )


coord_missing = int(
    (
        df["K3_latitude"].isna()
        | (df["K3_latitude"].astype(str).str.strip() == "")
    ).sum()
)

# 영업/폐업 분포
status_dist = {}
if "business_status" in df.columns:
    status_dist = df["business_status"].value_counts().to_dict()
    status_dist = {str(k): int(v) for k, v in status_dist.items()}

# 업종 분포
type_dist = {}
if "normalized_business_type" in df.columns:
    type_dist = df["normalized_business_type"].value_counts().to_dict()
    type_dist = {str(k): int(v) for k, v in type_dist.items()}

raw_file = "data/raw/foodservice/foodservice_raw.csv"

metadata = {

    "dataset_id":
        dataset_id,

    "title":
        "식품의약품안전처 식품접객업정보(I1200) 전국 전체 정규화 데이터",

    "description":
        "식품안전나라 식품접객업정보(I1200) 전국 전체 데이터를 "
        "프로젝트 공통 형식으로 정규화한 데이터셋. "
        "지역/영업상태/업종 필터 없음.",

    "provider":
        "식품의약품안전처 데이터활용서비스",

    "service_id":
        "I1200",

    "source_portal":
        "공공데이터포털 / 식품안전나라",

    "portal_url":
        "https://www.data.go.kr/data/15064859/openapi.do",

    "api_url":
        "https://openapi.foodsafetykorea.go.kr/",

    "api_or_file": "식품안전나라 I1200/file",

    "license":
        "이용허락범위 제한 없음",

    "retrieved_at":
        today.isoformat(),

    "raw_file":
        raw_file,

    "normalized_file":
        "data/normalized/foodservice_normalized.csv",

    "format":
        "CSV",

    "encoding":
        "UTF-8-SIG",

    "raw_row_count":
        int(len(df)),

    "normalized_row_count":
        int(len(df)),

    "primary_key":
        "source_id",

    "source_primary_key":
        "BSN_LCNS_LEDG_NO",

    "coordinate_system":
        "WGS84 (SITE_X/SITE_Y 범위 검증 후 사용; 범위 초과 시 빈 값)",

    "normalization_rules": [
        "컬럼명 통일 (source_id, name, address, latitude, longitude 등)",
        "문자열 Unicode NFC 정규화",
        "앞뒤 공백 제거 및 연속 공백 단일화",
        "업종(INDUTY_NM) → normalized_business_type 표준화 (삭제 없음)",
        "알 수 없는 업종은 other로 보존",
        "CLSBIZ_DT 유무로 business_status(active/closed) 파생 — 행 삭제 없음",
        "closed_date 원본값 보존",
        "SITE_X/SITE_Y WGS84 범위(위도 33~39, 경도 124~132) 검증 후 사용",
        "BSN_LCNS_LEDG_NO 기준 source_id 중복 제거",
        "지역/영업상태/업종 필터 없음",
    ],

    "known_missing_fields": [],

    "linking_keys":
        linking_keys,

    "linking_key_missing_count":
        missing_counts,

    "coordinate_missing_count":
        coord_missing,

    "business_status_distribution":
        status_dist,

    "business_type_distribution":
        type_dist,

    "columns":
        list(df.columns),

    "notes":
        "군산시 포함 전국 데이터. "
        "지역별/영업상태/업종별 조회는 서비스 계층에서 수행. "
        "휴게음식점은 반드시 카페만을 의미하지 않으므로 "
        "카페 여부는 향후 Google Places 등으로 보강한다. "
        "좌표가 없는 업소는 삭제하지 않고 빈 값으로 유지한다.",
}


with open(
    METADATA_FILE,
    "w",
    encoding="utf-8",
) as f:

    json.dump(
        metadata,
        f,
        ensure_ascii=False,
        indent=2,
    )


# --------------------------------------------------
# docs/datasets.csv 갱신
# 기존 FOODSERVICE-GUNSAN- 및 FOODSERVICE-KR- 행 교체
# --------------------------------------------------

catalog_row = {

    "dataset_id":
        dataset_id,

    "title":
        metadata["title"],

    "provider":
        metadata["provider"],

    "portal_url":
        metadata["portal_url"],

    "api_or_file":
        metadata["api_or_file"],

    "license":
        metadata["license"],

    "retrieved_at":
        metadata["retrieved_at"],

    "row_count":
        metadata["normalized_row_count"],

    "key_columns":
        "source_id",

    "linking_keys":
        ";".join(linking_keys),

    "notes":
        metadata["notes"],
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
        ~old["dataset_id"]
        .astype(str)
        .str.startswith("FOODSERVICE-GUNSAN-")
    ]

    old = old[
        ~old["dataset_id"]
        .astype(str)
        .str.startswith("FOODSERVICE-KR-")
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

print(
    "JSON 메타데이터:",
    METADATA_FILE,
)

print(
    "정규화 CSV:",
    NORMALIZED_FILE,
)

print(
    "데이터셋 카탈로그:",
    CATALOG_FILE,
)

print()

print(
    "정규화 행 수:",
    len(df),
)

print(
    "source_id 고유 개수:",
    df["source_id"].nunique(),
)

print(
    "좌표 결측:",
    coord_missing,
)

print(
    "연결키 결측:",
    missing_counts,
)

print()
print("영업/폐업 분포:", status_dist)
print("업종 분포:", type_dist)
