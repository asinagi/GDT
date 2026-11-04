"""
매핑 및 canonical places 검증 리포트

LEGACY(S2-B2): 구형 산출물(tourapi_foodservice_mapping.csv·canonical_places.csv) 자체를 검증만 한다.
공식 장소 마스터는 data/contract/places.csv, 매칭 후보는 data/contract/match_candidates.csv다.
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
MAPPING_FILE = ROOT / "data" / "mapped" / "tourapi_foodservice_mapping.csv"
CANONICAL_FILE = ROOT / "data" / "mapped" / "canonical_places.csv"
TOURAPI_FILE = ROOT / "data" / "normalized" / "tourapi_gunsan_normalized.csv"
FOODSERVICE_FILE = ROOT / "data" / "normalized" / "foodservice_gunsan_normalized.csv"

for f in [MAPPING_FILE, CANONICAL_FILE]:
    if not f.exists():
        raise FileNotFoundError(
            f"파일이 없습니다: {f}\n"
            "먼저 01, 02 스크립트를 실행하세요."
        )

mapping = pd.read_csv(MAPPING_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
canonical = pd.read_csv(CANONICAL_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
tourapi = pd.read_csv(TOURAPI_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
foodservice = pd.read_csv(FOODSERVICE_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")

# 음식점 판정: 원천 분류 코드(contenttypeid)를 SKOS 매핑표로 해석한다(정규화본 구형 K 임시 열의 영문 라벨을 비교하지 않음)
tourapi_concept = tourapi["contenttypeid"].map(CD.k5_concept_map("TourAPI_contenttypeid"))
tourapi_food = tourapi[tourapi_concept == "JDT:food"]

print("=" * 60)
print("기본 통계")
print("=" * 60)
print(f"TourAPI 전체 행 수         : {len(tourapi)}")
print(f"TourAPI food 행 수         : {len(tourapi_food)}")
print(f"Foodservice 전체 행 수     : {len(foodservice)}")
print()

status_counts = mapping["match_status"].value_counts()
total = len(mapping)
matched = total - status_counts.get("NO_MATCH", 0)

print("매핑 상태별 건수")
print("-" * 30)
for s in ["EXACT_MATCH", "HIGH_CONFIDENCE_MATCH", "REVIEW", "AMBIGUOUS", "NO_MATCH"]:
    n = status_counts.get(s, 0)
    print(f"  {s:<25}: {n}")
print(f"  {'합계':<25}: {total}")
print()

print(f"매핑률 (NO_MATCH 제외)     : {matched}/{total} = {matched/total:.1%}")
print()

# 1:N / N:1 체크
fs_sids = mapping[mapping["foodservice_source_id"] != ""]["foodservice_source_id"]
fs_dup = fs_sids.value_counts()
n_to_1 = (fs_dup > 1).sum()
print(f"N:1 후보 (동일 foodservice → 복수 TourAPI): {n_to_1}")
print(f"1:N 후보 (TourAPI 1건 → 복수 foodservice):  0  (단일 best match 방식)")
print()

# 중복 확인
print(f"tourapi_source_id 중복: {mapping['tourapi_source_id'].duplicated().sum()}")
print(f"canonical_place_id 중복: {canonical['canonical_place_id'].duplicated().sum()}")
fs_matched = mapping[mapping["foodservice_source_id"] != ""]
print(f"foodservice_source_id 중복(매핑 내): {fs_matched['foodservice_source_id'].duplicated().sum()}")
print()
print(f"canonical places 총 수: {len(canonical)}")
print()

# ---- 상태별 대표 샘플 ----
DISPLAY_COLS = [
    "canonical_place_id", "tourapi_name", "foodservice_name",
    "distance_m", "name_similarity", "match_status", "match_score", "match_reason",
]

for status in ["EXACT_MATCH", "HIGH_CONFIDENCE_MATCH", "REVIEW", "AMBIGUOUS", "NO_MATCH"]:
    subset = mapping[mapping["match_status"] == status]
    if subset.empty:
        print(f"[{status}] 해당 없음")
        continue

    n = min(3, len(subset))
    print(f"[{status}] {len(subset)}건 중 {n}건 샘플")
    print("-" * 80)
    sample = subset.head(n)[DISPLAY_COLS]
    print(sample.to_string(index=False))
    print()

# ---- 거리 분포 (매핑된 건) ----
matched_df = mapping[
    (mapping["distance_m"] != "") & (mapping["match_status"] != "NO_MATCH")
].copy()
matched_df["distance_m"] = matched_df["distance_m"].astype(float)

if not matched_df.empty:
    print("=== 거리 분포 (매핑 성공 건, 좌표 있는 것) ===")
    bins = [0, 20, 50, 100, 150, 300, 500, float("inf")]
    labels = ["<20m", "20-50m", "50-100m", "100-150m", "150-300m", "300-500m", ">=500m"]
    matched_df["dist_bin"] = pd.cut(
        matched_df["distance_m"], bins=bins, labels=labels, right=False
    )
    print(matched_df["dist_bin"].value_counts().sort_index().to_string())
    print()
    print("거리 기술통계:")
    print(matched_df["distance_m"].describe().round(1).to_string())
    print()

# ---- 이름 유사도 분포 ----
sim_df = mapping[mapping["name_similarity"] != ""].copy()
sim_df["name_similarity"] = sim_df["name_similarity"].astype(float)
if not sim_df.empty:
    print("=== 이름 유사도 분포 (매핑 시도 건) ===")
    sim_bins = [0, 0.6, 0.7, 0.8, 0.9, 1.0, 1.01]
    sim_labels = ["<0.60", "0.60-0.70", "0.70-0.80", "0.80-0.90", "0.90-1.00", "1.00"]
    sim_df["sim_bin"] = pd.cut(
        sim_df["name_similarity"], bins=sim_bins, labels=sim_labels, right=False
    )
    print(sim_df["sim_bin"].value_counts().sort_index().to_string())
    print()
