import gzip
import os
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv


# --------------------------------------------------
# 경로 설정
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT / "data" / "raw" / "foodservice"
RAW_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = RAW_DIR / "foodservice_raw.csv"


# --------------------------------------------------
# API KEY
# --------------------------------------------------

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("FOOD_SAFETY_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "FOOD_SAFETY_API_KEY가 없습니다.\n"
        "D:\\JDT\\.env 파일에 다음 형식으로 추가하세요.\n"
        "FOOD_SAFETY_API_KEY=발급받은인증키"
    )


# 식품안전나라 식품접객업정보
SERVICE_ID = "I1200"

URL = (
    f"https://openapi.foodsafetykorea.go.kr/"
    f"api/{API_KEY}/{SERVICE_ID}/file"
)


# --------------------------------------------------
# CSV 인코딩 자동 판별
# --------------------------------------------------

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

            print("원본 CSV 인코딩:", encoding)

            return df

        except UnicodeDecodeError as e:
            last_error = e

    raise RuntimeError(
        f"CSV 인코딩을 판별하지 못했습니다: {last_error}"
    )


# --------------------------------------------------
# 다운로드
# --------------------------------------------------

print("식품접객업정보 전국 전체 다운로드 시작")
print("서비스:", SERVICE_ID)
print()

RETRY_DELAYS = [10, 30, 60]

response = None

for attempt, delay in enumerate(
    [0] + RETRY_DELAYS,
    start=1,
):

    if delay:
        print(f"재시도 대기 {delay}초 (시도 {attempt})...")
        time.sleep(delay)

    response = requests.get(
        URL,
        timeout=300,
        allow_redirects=True,
    )

    print("HTTP 상태:", response.status_code)

    if response.status_code != 429:
        break

    print("요청 속도 제한(429). 잠시 후 재시도합니다.")

response.raise_for_status()

content = response.content

if not content:
    raise RuntimeError("API 응답이 비어 있습니다.")


# --------------------------------------------------
# API 오류 확인
# --------------------------------------------------

preview = content[:3000].decode(
    "utf-8",
    errors="ignore",
)

if "ERROR-503" in preview:

    print()
    print("ERROR-503")
    print(
        "식품안전나라 서비스 시간 제한일 가능성이 있습니다."
    )
    print("19시 이후 다시 실행해보세요.")

    raise SystemExit(1)


if (
    "ERROR-" in preview
    or "INFO-" in preview
):

    print()
    print("API 응답에서 오류/안내 코드가 확인되었습니다.")
    print(preview[:1000])

    raise SystemExit(1)


# --------------------------------------------------
# 전국 전체 파일 저장
# --------------------------------------------------

import tempfile

with tempfile.TemporaryDirectory() as temp:

    temp_dir = Path(temp)

    # ZIP 응답
    if content[:4] == b"PK\x03\x04":

        print("ZIP 형식 응답 확인")

        zip_path = temp_dir / "foodservice.zip"
        zip_path.write_bytes(content)

        extract_dir = temp_dir / "extract"
        extract_dir.mkdir()

        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)

        csv_files = list(extract_dir.rglob("*.csv"))

        if not csv_files:

            print()
            print("압축 해제된 파일:")

            for path in extract_dir.rglob("*"):
                if path.is_file():
                    print("-", path.name)

            raise RuntimeError(
                "ZIP 파일 안에서 CSV 파일을 찾지 못했습니다."
            )

        source_csv = max(
            csv_files,
            key=lambda p: p.stat().st_size,
        )

    # gzip 응답
    elif content[:2] == b"\x1f\x8b":

        print("gzip 형식 응답 확인")

        gz_path = temp_dir / "foodservice.gz"
        gz_path.write_bytes(content)

        source_csv = temp_dir / "foodservice_all.csv"

        with gzip.open(gz_path, "rb") as gz:
            source_csv.write_bytes(gz.read())

    # CSV가 바로 반환되는 경우
    else:

        source_csv = temp_dir / "foodservice_all.csv"
        source_csv.write_bytes(content)

    # --------------------------------------------------
    # CSV 읽기 후 전국 전체 저장
    # --------------------------------------------------

    df = read_csv_auto(source_csv)

    print("전국 전체 행 수:", len(df))

    print()
    print("원본 컬럼:")
    print(list(df.columns))
    print()

    # 전국 원본 전체를 그대로 저장 (필터 없음)
    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig",
    )


print()
print("전국 식품접객업 데이터 저장 완료")
print("저장 위치:", OUTPUT_FILE)
print("전국 행 수:", len(df))
