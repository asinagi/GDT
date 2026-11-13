"""
반려동물 동반여행 정규화 데이터 메타데이터 생성
docs/datasets.csv에 별도 행 추가
"""

import json
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
NORMALIZED_FILE = ROOT / "data" / "normalized" / "tourapi_gunsan_pet_normalized.json"
METADATA_FILE = ROOT / "data" / "metadata" / "tourapi_gunsan_pet_metadata.json"
CATALOG_FILE = ROOT / "docs" / "datasets.csv"

METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
CATALOG_FILE.parent.mkdir(parents=True, exist_ok=True)

if not NORMALIZED_FILE.exists():
    raise FileNotFoundError(
        "정규화 JSON이 없습니다.\n"
        "먼저 실행하세요: py scripts\\tourapi\\07_normalize_pet_tour.py"
    )

with open(NORMALIZED_FILE, encoding="utf-8") as f:
    records = json.load(f)

today = date.today()
dataset_id = "TOURAPI-GUNSAN-PET-" + today.strftime("%Y%m%d")

total = len(records)
avail = sum(1 for r in records if r["pet_data_status"] == "AVAILABLE")
no_dt = sum(1 for r in records if r["pet_data_status"] == "NO_DATA")
fail = sum(1 for r in records if r["pet_data_status"] == "FAILED")
allowed_true = sum(1 for r in records if r["pet_allowed"] is True)

# 연결키 결측 수
linking_keys = ["K1_name", "K2_address", "K3_latitude", "K4_longitude", "K5_category"]
missing_counts = {}
for key in linking_keys:
    missing_counts[key] = sum(1 for r in records if not r.get(key, ""))

metadata = {
    "dataset_id": dataset_id,
    "title": "한국관광공사 TourAPI 군산시 반려동물 동반여행 정보",
    "description": (
        "TourAPI KorService2/detailPetTour2를 통해 기존 군산시 관광정보(areaBasedList2) "
        "115건의 contentid별로 수집한 반려동물 동반 가능 여부 및 조건 정보. "
        "기존 TourAPI 기본정보의 supplementary 데이터셋으로, "
        "contentid를 기준으로 연결된다."
    ),
    "provider": "한국관광공사",
    "source_portal": "공공데이터포털 / TourAPI",
    "portal_url": "https://www.data.go.kr/data/15101578/openapi.do",
    "service": "KorService2",
    "endpoint": "detailPetTour2",
    "license": "이용허락범위 제한 없음",
    "retrieved_at": today.isoformat(),
    "raw_file": "data/raw/tourapi/pet/pet_tour_gunsan_raw.json",
    "normalized_file": "data/normalized/tourapi_gunsan_pet_normalized.json",
    "format": "JSON",
    "encoding": "UTF-8",
    "requested_count": total,
    "row_count": total,
    "available_count": avail,
    "no_data_count": no_dt,
    "failed_count": fail,
    "pet_allowed_true_count": allowed_true,
    "primary_key": "contentid",
    "linking_key": "contentid",
    "linked_dataset": "TOURAPI-GUNSAN-20261006",
    "normalized_fields": [
        "source", "source_id", "contentid",
        "name", "normalized_name", "address", "normalized_address",
        "latitude", "longitude", "normalized_category",
        "pet_data_status", "pet_allowed",
        "acmpy_type", "acmpy_psbl_cpam", "acmpy_need_mtr",
        "etc_acmpy_info", "etc_acmpy_info_raw",
        "rela_poses_fclty", "rela_purc_prdlst", "rela_rntl_prdlst",
        "rela_frnsh_prdlst", "rela_acdnt_risk_mtr",
        "raw_pet_fields",
        "K1_name", "K2_address", "K3_latitude", "K4_longitude", "K5_category",
    ],
    "linking_key_missing_count": missing_counts,
    "notes": (
        "pet_data_status=AVAILABLE인 경우만 실제 반려동물 정보 존재. "
        "NO_DATA는 정상 응답이나 데이터 없음(미등록). "
        "pet_allowed=null은 정보만으로 동반 가능 여부를 확정할 수 없음을 의미함. "
        "detailPetTour2는 동반 가능 장소 중심으로 등록되므로 "
        "NO_DATA가 반드시 '동반 불가'를 의미하지 않는다."
    ),
}

with open(METADATA_FILE, "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)

# ---- datasets.csv 갱신 ----
# pet 데이터는 TourAPI의 supplementary 상세정보이므로 별도 행으로 관리
# 이유: 독립적인 raw/normalized 파일 보유, 다른 row_count(available만), endpoint 분리
catalog_row = {
    "dataset_id": dataset_id,
    "title": metadata["title"],
    "provider": metadata["provider"],
    "portal_url": metadata["portal_url"],
    "api_or_file": f"TourAPI KorService2/{metadata['endpoint']}",
    "license": metadata["license"],
    "retrieved_at": metadata["retrieved_at"],
    "row_count": total,
    "key_columns": "contentid",
    "linking_keys": ";".join(linking_keys),
    "notes": (
        f"AVAILABLE={avail}, NO_DATA={no_dt}. "
        "contentid로 TOURAPI-GUNSAN 데이터셋과 연결됨."
    ),
}

new_row = pd.DataFrame([catalog_row])

if CATALOG_FILE.exists():
    old = pd.read_csv(CATALOG_FILE, encoding="utf-8-sig")
    old = old[
        ~old["dataset_id"].astype(str).str.startswith("TOURAPI-GUNSAN-PET-")
    ]
    catalog = pd.concat([old, new_row], ignore_index=True)
else:
    catalog = new_row

catalog.to_csv(CATALOG_FILE, index=False, encoding="utf-8-sig")

print("=== 메타데이터 생성 완료 ===")
print(f"JSON 메타데이터 : {METADATA_FILE}")
print(f"정규화 JSON    : {NORMALIZED_FILE}")
print(f"카탈로그 CSV   : {CATALOG_FILE}")
print()
print(f"총 건수     : {total}")
print(f"AVAILABLE   : {avail}")
print(f"NO_DATA     : {no_dt}")
print(f"FAILED      : {fail}")
print(f"pet_allowed=True : {allowed_true}")
print()
print("연결키 결측:")
for k, v in missing_counts.items():
    print(f"  {k}: {v}")
print()
print("datasets.csv 결정:")
print("  → 별도 행 추가 (이유: 독립 raw/normalized 파일, 다른 endpoint, 별도 row_count)")
