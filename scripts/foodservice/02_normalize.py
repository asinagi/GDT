import re
import unicodedata
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT
    / "data"
    / "raw"
    / "foodservice"
    / "foodservice_gunsan_raw.csv"
)

OUTPUT_FILE = (
    ROOT
    / "data"
    / "normalized"
    / "foodservice_gunsan_normalized.csv"
)

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)


def read_csv_auto(path):

    encodings = [
        "utf-8-sig",
        "cp949",
        "euc-kr",
        "utf-8",
    ]

    last_error = None

    for encoding in encodings:

        try:

            df = pd.read_csv(
                path,
                dtype=str,
                keep_default_na=False,
                encoding=encoding,
                low_memory=False,
            )

            print(
                "원본 인코딩:",
                encoding
            )

            return df

        except UnicodeDecodeError as e:
            last_error = e

    raise RuntimeError(
        f"CSV 인코딩을 판별하지 못했습니다: {last_error}"
    )


def normalize_text(value):

    if value is None:
        return ""

    value = str(value)

    value = unicodedata.normalize(
        "NFC",
        value
    )

    value = value.strip()

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value


def normalize_name(value):

    return normalize_text(
        value
    ).replace(" ", "")


def find_column(
    df,
    candidates,
    required=True
):

    for column in candidates:

        if column in df.columns:
            return column

    if required:

        raise KeyError(
            "다음 컬럼을 찾지 못했습니다: "
            + ", ".join(candidates)
            + "\n\n실제 컬럼:\n"
            + ", ".join(df.columns)
        )

    return None


def number_or_none(value):

    value = normalize_text(value)

    if not value:
        return None

    try:
        return float(value)

    except ValueError:
        return None


def normalize_coordinates(
    site_x,
    site_y
):

    x = number_or_none(site_x)
    y = number_or_none(site_y)

    if x is None or y is None:
        return "", ""

    # X가 위도, Y가 경도인 경우
    if (
        33 <= x <= 39
        and 124 <= y <= 132
    ):
        return x, y

    # X가 경도, Y가 위도인 경우
    if (
        124 <= x <= 132
        and 33 <= y <= 39
    ):
        return y, x

    # 정상적인 WGS84 좌표가 아니면
    # 잘못 매핑하지 않고 비워 둔다.
    return "", ""


if not INPUT_FILE.exists():

    raise FileNotFoundError(
        "원본 CSV가 없습니다.\n"
        "먼저 다음 파일을 실행하세요:\n"
        "py scripts\\foodservice\\01_download_foodservice.py\n\n"
        f"예상 위치: {INPUT_FILE}"
    )


df = read_csv_auto(
    INPUT_FILE
)

print()
print(
    "원본 전체 행 수:",
    len(df)
)


# --------------------------------------------------
# 컬럼 찾기
# 코드명 / 한글명 모두 대응
# --------------------------------------------------

COL_LEDGER = find_column(
    df,
    [
        "BSN_LCNS_LEDG_NO",
        "영업대장전산키(고유값)",
        "영업대장전산키",
    ],
    required=False,
)

COL_LICENSE = find_column(
    df,
    [
        "LCNS_NO",
        "인허가 번호",
        "인허가번호",
    ],
    required=False,
)

COL_NAME = find_column(
    df,
    [
        "BSSH_NM",
        "업소명",
    ],
)

COL_TYPE = find_column(
    df,
    [
        "INDUTY_NM",
        "업종",
    ],
)

COL_ADDRESS = find_column(
    df,
    [
        "LOCP_ADDR",
        "주소",
    ],
)

COL_INSTITUTION = find_column(
    df,
    [
        "INSTT_NM",
        "기관명",
    ],
    required=False,
)

COL_PHONE = find_column(
    df,
    [
        "TELNO",
        "전화번호",
    ],
    required=False,
)

COL_HYGIENE = find_column(
    df,
    [
        "HG_LV",
        "위생등급",
    ],
    required=False,
)

COL_CLOSED = find_column(
    df,
    [
        "CLSBIZ_DT",
        "폐업일자",
    ],
    required=False,
)

COL_X = find_column(
    df,
    [
        "SITE_X",
        "위도",
    ],
    required=False,
)

COL_Y = find_column(
    df,
    [
        "SITE_Y",
        "경도",
    ],
    required=False,
)

COL_PET = find_column(
    df,
    [
        "PET_OUTIN_YN",
        "반려동물출입여부",
    ],
    required=False,
)

COL_LICENSE_DATE = find_column(
    df,
    [
        "PRMS_DT",
        "허가일자",
    ],
    required=False,
)

COL_UPDATED = find_column(
    df,
    [
        "LAST_UPDT_DTM",
        "최종수정일시",
    ],
    required=False,
)


# --------------------------------------------------
# 군산시 필터
# --------------------------------------------------

address_mask = (
    df[COL_ADDRESS]
    .astype(str)
    .str.contains(
        "군산시",
        na=False
    )
)

if COL_INSTITUTION:

    institution_mask = (
        df[COL_INSTITUTION]
        .astype(str)
        .str.contains(
            "군산시",
            na=False
        )
    )

    gunsan_mask = (
        address_mask
        | institution_mask
    )

else:

    gunsan_mask = address_mask


gunsan = df[
    gunsan_mask
].copy()

print(
    "군산시 데이터:",
    len(gunsan)
)


# --------------------------------------------------
# 폐업 업소 제거
# --------------------------------------------------

if COL_CLOSED:

    closed_value = (
        gunsan[COL_CLOSED]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    gunsan = gunsan[
        closed_value == ""
    ].copy()

print(
    "폐업 제외 후:",
    len(gunsan)
)


# --------------------------------------------------
# 여행 서비스에서 사용할 업종만 유지
# --------------------------------------------------

USE_TYPES = {
    "일반음식점",
    "휴게음식점",
    "제과점영업",
}

gunsan = gunsan[
    gunsan[COL_TYPE]
    .astype(str)
    .str.strip()
    .isin(USE_TYPES)
].copy()

print(
    "음식점/휴게음식점/제과점:",
    len(gunsan)
)


# --------------------------------------------------
# 정규화
# --------------------------------------------------

rows = []


for _, item in gunsan.iterrows():

    name = normalize_text(
        item.get(
            COL_NAME,
            ""
        )
    )

    address = normalize_text(
        item.get(
            COL_ADDRESS,
            ""
        )
    )

    business_type = normalize_text(
        item.get(
            COL_TYPE,
            ""
        )
    )

    normalized_name = normalize_name(
        name
    )

    normalized_address = address

    ledger_id = ""

    if COL_LEDGER:
        ledger_id = normalize_text(
            item.get(
                COL_LEDGER,
                ""
            )
        )

    license_no = ""

    if COL_LICENSE:
        license_no = normalize_text(
            item.get(
                COL_LICENSE,
                ""
            )
        )

    source_id = (
        ledger_id
        or license_no
        or f"{normalized_name}|{normalized_address}"
    )

    site_x = (
        item.get(
            COL_X,
            ""
        )
        if COL_X
        else ""
    )

    site_y = (
        item.get(
            COL_Y,
            ""
        )
        if COL_Y
        else ""
    )

    latitude, longitude = (
        normalize_coordinates(
            site_x,
            site_y
        )
    )

    phone = (
        normalize_text(
            item.get(
                COL_PHONE,
                ""
            )
        )
        if COL_PHONE
        else ""
    )

    hygiene_grade = (
        normalize_text(
            item.get(
                COL_HYGIENE,
                ""
            )
        )
        if COL_HYGIENE
        else ""
    )

    pet_allowed = (
        normalize_text(
            item.get(
                COL_PET,
                ""
            )
        ).upper()
        if COL_PET
        else ""
    )

    license_date = (
        normalize_text(
            item.get(
                COL_LICENSE_DATE,
                ""
            )
        )
        if COL_LICENSE_DATE
        else ""
    )

    last_updated = (
        normalize_text(
            item.get(
                COL_UPDATED,
                ""
            )
        )
        if COL_UPDATED
        else ""
    )

    if business_type == "일반음식점":

        normalized_business_type = (
            "restaurant"
        )

    elif business_type == "휴게음식점":

        normalized_business_type = (
            "cafe_or_snack"
        )

    elif business_type == "제과점영업":

        normalized_business_type = (
            "bakery"
        )

    else:

        normalized_business_type = (
            "food"
        )

    row = {

        "source":
            "FOOD_SAFETY_I1200",

        "source_id":
            source_id,

        "license_no":
            license_no,

        "name":
            name,

        "normalized_name":
            normalized_name,

        "address":
            address,

        "normalized_address":
            normalized_address,

        "latitude":
            latitude,

        "longitude":
            longitude,

        "business_type":
            business_type,

        "normalized_business_type":
            normalized_business_type,

        "phone":
            phone,

        "hygiene_grade":
            hygiene_grade,

        "pet_allowed":
            pet_allowed,

        "license_date":
            license_date,

        "last_updated":
            last_updated,

        # 프로젝트 공통 연결키
        "K1_name":
            normalized_name,

        "K2_address":
            normalized_address,

        "K3_latitude":
            latitude,

        "K4_longitude":
            longitude,

        "K5_category":
            "food",
    }

    rows.append(row)


result = pd.DataFrame(
    rows
)


# source_id 중복 제거
before = len(result)

result = result.drop_duplicates(
    subset=["source_id"],
    keep="last"
)

after = len(result)


result.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


print()
print("정규화 완료")
print("정규화 전:", before)
print("중복 제거 후:", after)

print()
print("업종 분포:")

print(
    result[
        "normalized_business_type"
    ].value_counts()
)

print()

print("연결키 결측치:")

for col in [
    "K1_name",
    "K2_address",
    "K3_latitude",
    "K4_longitude",
    "K5_category",
]:

    missing = (
        result[col].isna()
        | (
            result[col]
            .astype(str)
            .str.strip()
            == ""
        )
    ).sum()

    print(
        f"{col}: {missing}건"
    )


print()
print(
    "저장 위치:",
    OUTPUT_FILE
)
