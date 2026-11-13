"""
매핑 결과를 기반으로 canonical_places.csv 생성

canonical_place_id는 tourapi_source_id 기준 정렬로 결정론적 생성

LEGACY(S2-B2): 이 스크립트가 만든 canonical_places.csv는 사람 승인 없이 47건을 병합한 구형 산출물이다.
공식 장소 마스터는 data/contract/places.csv(scripts/contract/materialize_contract.py)다. 구형 파일은 감사·호환용으로
보존하므로, 덮어쓰지 않도록 --allow-legacy-rebuild 없이는 실행을 멈춘다.
"""

import sys
from pathlib import Path

import pandas as pd

if "--allow-legacy-rebuild" not in sys.argv[1:]:
    raise SystemExit("[중지] 구형 산출물(data/mapped/canonical_places.csv·tourapi_foodservice_mapping.csv)을 다시 만드는 "
                     "스크립트다. 공식 장소 마스터는 data/contract/places.csv이고 구형 파일은 감사용으로 보존한다. "
                     "감사 목적으로 재현할 때만 --allow-legacy-rebuild를 붙인다.")

ROOT = Path(__file__).resolve().parents[2]
MAPPING_FILE = ROOT / "data" / "mapped" / "tourapi_foodservice_mapping.csv"
TOURAPI_FILE = ROOT / "data" / "normalized" / "tourapi_gunsan_normalized.csv"
FOODSERVICE_FILE = ROOT / "data" / "normalized" / "foodservice_gunsan_normalized.csv"
OUTPUT_MAPPING = ROOT / "data" / "mapped" / "tourapi_foodservice_mapping.csv"
OUTPUT_CANONICAL = ROOT / "data" / "mapped" / "canonical_places.csv"

if not MAPPING_FILE.exists():
    raise FileNotFoundError(
        "매핑 파일이 없습니다.\n"
        "먼저 실행하세요: py scripts\\mapping\\01_map_tourapi_foodservice.py"
    )

mapping = pd.read_csv(MAPPING_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
tourapi = pd.read_csv(TOURAPI_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
foodservice = pd.read_csv(FOODSERVICE_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")

t_lookup = tourapi.set_index("source_id")
f_lookup = foodservice.set_index("source_id")

# canonical_place_id: tourapi_source_id 오름차순 정렬 → PLACE_000001 ...
mapping_sorted = mapping.sort_values("tourapi_source_id").reset_index(drop=True)
mapping_sorted["canonical_place_id"] = [
    f"PLACE_{i + 1:06d}" for i in range(len(mapping_sorted))
]

# mapping CSV에 canonical_place_id 반영 (원본 순서 유지)
mapping = mapping.merge(
    mapping_sorted[["tourapi_source_id", "canonical_place_id"]],
    on="tourapi_source_id",
    how="left",
    suffixes=("_old", ""),
)
if "canonical_place_id_old" in mapping.columns:
    mapping = mapping.drop(columns=["canonical_place_id_old"])

mapping.to_csv(OUTPUT_MAPPING, index=False, encoding="utf-8-sig")
print(f"매핑 CSV 업데이트 (canonical_place_id 추가): {OUTPUT_MAPPING}")

# ---- canonical_places 생성 ----
MATCHED = {"EXACT_MATCH", "HIGH_CONFIDENCE_MATCH", "REVIEW", "AMBIGUOUS"}

rows = []

for _, row in mapping_sorted.iterrows():
    cid = row["canonical_place_id"]
    t_sid = row["tourapi_source_id"]
    f_sid = row["foodservice_source_id"]
    status = row["match_status"]

    # TourAPI 정보 (주소가 상세하므로 canonical 대표로 사용)
    t = t_lookup.loc[t_sid] if t_sid in t_lookup.index else None

    canonical_name = t["K1_name"] if t is not None else ""
    canonical_address = t["K2_address"] if t is not None else ""
    lat = t["K3_latitude"] if t is not None else ""
    lon = t["K4_longitude"] if t is not None else ""
    category = t["K5_category"] if t is not None else "food"

    source_list = ["TOURAPI"]
    if f_sid and status in MATCHED:
        source_list.append("FOOD_SAFETY_I1200")

    rows.append(dict(
        canonical_place_id=cid,
        canonical_name=canonical_name,
        canonical_address=canonical_address,
        latitude=lat,
        longitude=lon,
        category=category,
        tourapi_source_id=t_sid,
        foodservice_source_id=f_sid if status in MATCHED else "",
        match_status=status,
        source_count=len(source_list),
        source_list=";".join(source_list),
    ))

canonical_df = pd.DataFrame(rows)
canonical_df.to_csv(OUTPUT_CANONICAL, index=False, encoding="utf-8-sig")

print(f"canonical_places 생성: {OUTPUT_CANONICAL}")
print(f"총 canonical place 수: {len(canonical_df)}")
print()
print("match_status 분포:")
print(canonical_df["match_status"].value_counts().to_string())
print()
print("source_count 분포:")
print(canonical_df["source_count"].value_counts().sort_index().to_string())
