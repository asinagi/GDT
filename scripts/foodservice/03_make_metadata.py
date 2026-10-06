import json
from datetime import date
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

NORMALIZED_FILE = (
    ROOT
    / "data"
    / "normalized"
    / "foodservice_gunsan_normalized.csv"
)

METADATA_FILE = (
    ROOT
    / "data"
    / "metadata"
    / "foodservice_gunsan_metadata.json"
)

CATALOG_FILE = (
    ROOT
    / "docs"
    / "datasets.csv"
)

METADATA_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

CATALOG_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)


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

dataset_id = (
    "FOODSERVICE-GUNSAN-"
    + today.strftime("%Y%m%d")
)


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
            | (
                df[col]
                .astype(str)
                .str.strip()
                == ""
            )
        ).sum()
    )


metadata = {

    "dataset_id":
        dataset_id,

    "title":
        "식품접객업정보 군산시 음식점·카페 정규화 데이터",

    "description":
        "식품안전나라 식품접객업정보(I1200)에서 "
        "군산시에 위치한 영업 중인 일반음식점, "
        "휴게음식점, 제과점영업 데이터를 추출하여 "
        "프로젝트 공통 형식으로 정규화한 데이터셋",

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

    "license":
        "이용허락범위 제한 없음",

    "retrieved_at":
        today.isoformat(),

    "raw_file":
        "data/raw/foodservice/foodservice_gunsan_raw.csv",

    "instance_file":
        "data/normalized/foodservice_gunsan_normalized.csv",

    "format":
        "CSV",

    "encoding":
        "UTF-8-SIG",

    "row_count":
        int(len(df)),

    "unique_count":
        int(
            df["source_id"].nunique()
        ),

    "primary_key":
        "source_id",

    "source_primary_key":
        "BSN_LCNS_LEDG_NO",

    "filter_rules": [
        "주소 또는 기관명에 군산시 포함",
        "폐업일자가 없는 영업 중 업소",
        "일반음식점",
        "휴게음식점",
        "제과점영업",
    ],

    "linking_keys":
        linking_keys,

    "linking_key_missing_count":
        missing_counts,

    "columns":
        list(df.columns),

    "notes":
        "휴게음식점은 반드시 카페만을 의미하지 않으므로 "
        "카페 여부는 향후 Google Places 등으로 보강한다. "
        "좌표가 없는 업소는 삭제하지 않고 빈 값으로 유지한다."
}


with open(
    METADATA_FILE,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        metadata,
        f,
        ensure_ascii=False,
        indent=2
    )


# --------------------------------------------------
# docs/datasets.csv 갱신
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
        "식품안전나라 I1200/file",

    "license":
        metadata["license"],

    "retrieved_at":
        metadata["retrieved_at"],

    "row_count":
        metadata["row_count"],

    "key_columns":
        "source_id",

    "linking_keys":
        ";".join(linking_keys),

    "notes":
        metadata["notes"],
}


new_row = pd.DataFrame(
    [catalog_row]
)


if CATALOG_FILE.exists():

    old = pd.read_csv(
        CATALOG_FILE,
        encoding="utf-8-sig",
    )

    # 이전 Foodservice 기록은 교체
    old = old[
        ~old[
            "dataset_id"
        ].astype(str).str.startswith(
            "FOODSERVICE-GUNSAN-"
        )
    ]

    catalog = pd.concat(
        [
            old,
            new_row,
        ],
        ignore_index=True,
    )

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
    METADATA_FILE
)

print(
    "인스턴스 CSV:",
    NORMALIZED_FILE
)

print(
    "데이터셋 카탈로그:",
    CATALOG_FILE
)

print()

print(
    "인스턴스 행 수:",
    len(df)
)

print(
    "source_id 고유 개수:",
    df["source_id"].nunique()
)

print(
    "연결키 결측:",
    missing_counts
)
