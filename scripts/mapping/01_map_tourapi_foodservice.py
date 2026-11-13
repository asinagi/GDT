"""
TourAPI(food) ↔ 식품접객업 매핑 스크립트

주의사항:
- 식품접객업 LOCP_ADDR은 "전북특별자치도 군산시"만 있어 주소 매핑 불가
- 매핑 근거: 좌표 거리 + 이름 유사도
- 원본 CSV 변경 없음

LEGACY(S2-B2): 결과 파일 tourapi_foodservice_mapping.csv는 2026-10-06 구형 매칭 결과다. 지금은 매칭 평가 이력의 근거로만
쓰며(data/contract/match_evaluations.csv) 새 후보는 data/contract/match_candidates.csv에 UNDECIDED로 둔다.
구형 파일을 덮어쓰지 않도록 --allow-legacy-rebuild 없이는 실행을 멈춘다.
"""

import math
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from difflib import SequenceMatcher

if "--allow-legacy-rebuild" not in sys.argv[1:]:
    raise SystemExit("[중지] 구형 매칭 결과(data/mapped/tourapi_foodservice_mapping.csv)를 다시 만드는 스크립트다. "
                     "매칭 후보의 공식 경로는 data/contract/match_candidates.csv이고 구형 파일은 감사용으로 보존한다. "
                     "감사 목적으로 재현할 때만 --allow-legacy-rebuild를 붙인다.")

ROOT = Path(__file__).resolve().parents[2]
TOURAPI_FILE = ROOT / "data" / "normalized" / "tourapi_gunsan_normalized.csv"
FOODSERVICE_FILE = ROOT / "data" / "normalized" / "foodservice_gunsan_normalized.csv"
OUTPUT_FILE = ROOT / "data" / "mapped" / "tourapi_foodservice_mapping.csv"
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

# ---- 매핑 임계값 (실제 분포 확인 후 조정) ----
SEARCH_RADIUS_M = 500     # 후보 검색 반경
EXACT_DIST_M = 100        # 이름 exact + 이 이내 → EXACT_MATCH
HIGH_DIST_M = 150         # 이름 유사도 높음 + 이 이내 → HIGH_CONFIDENCE
HIGH_SIM = 0.80           # HIGH_CONFIDENCE 이름 유사도 기준
REVIEW_DIST_M = 300       # 이 이내 + 중간 이름 → REVIEW
REVIEW_SIM = 0.60         # REVIEW 이름 유사도 기준
AMBIG_SCORE_DIFF = 15     # 상위 2개 점수 차이 이 이내 → AMBIGUOUS


def haversine_m(lat1: float, lon1: float,
                lat2_arr: np.ndarray, lon2_arr: np.ndarray) -> np.ndarray:
    R = 6_371_000.0
    lat1r = math.radians(lat1)
    lat2r = np.radians(lat2_arr)
    dlat = lat2r - lat1r
    dlon = np.radians(lon2_arr) - math.radians(lon1)
    a = np.sin(dlat / 2) ** 2 + math.cos(lat1r) * np.cos(lat2r) * np.sin(dlon / 2) ** 2
    return 2.0 * R * np.arcsin(np.sqrt(a))


_LEGAL_PREFIX = re.compile(r"^\((?:유|주|재|사|재단|합자|합명|사단법인?)\)")
_BRACKET_PREFIX = re.compile(r"^\[[^\]]+\]")
_LOCATION_SUFFIX = re.compile(r"(?:군산|군산시)(?:점|본점)?$")
_BRANCH_SUFFIX = re.compile(r"(?:본점|지점|\d+호점)$")
# 숫자 없는 순수 알파벳 괄호만 제거 (TEUM, CAFE 등) — 모델명/식별자는 보존
_PAREN_ENG = re.compile(r"\([A-Za-z]{2,12}\)")
# 지역명 접두사: "군산수송반점짬뽕전문점" → "수송반점짬뽕전문점"
_LOCATION_PREFIX = re.compile(r"^(?:군산시?)")

_LATIN_ONLY = re.compile(r"^[A-Za-z0-9]+$")


def clean_for_match(name: str) -> str:
    if not name:
        return ""
    name = _LEGAL_PREFIX.sub("", name)
    name = _BRACKET_PREFIX.sub("", name)
    name = _LOCATION_SUFFIX.sub("", name)
    name = _BRANCH_SUFFIX.sub("", name)
    name = _PAREN_ENG.sub("", name)
    name = _LOCATION_PREFIX.sub("", name)
    name = unicodedata.normalize("NFC", name).strip()
    name = re.sub(r"\s+", "", name)
    return name.lower()


def name_sim(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    base = SequenceMatcher(None, a, b).ratio()
    # 포함 관계 보강: 한쪽이 다른쪽의 부분 문자열이고 의미 있는 길이면 REVIEW 기준 이상 보장
    if len(a) >= 3 and len(b) >= 3 and (a in b or b in a):
        shorter = min(len(a), len(b))
        longer = max(len(a), len(b))
        if shorter / longer >= 0.35:
            return max(base, 0.65)
    return base


def dist_score(dist_m: float) -> float:
    if dist_m < 20:
        return 100
    elif dist_m < 50:
        return 90
    elif dist_m < 100:
        return 75
    elif dist_m < 150:
        return 60
    elif dist_m < 300:
        return 40
    elif dist_m < 500:
        return 20
    return 0


def total_score(dist_m: float, n_sim: float, exact: bool) -> float:
    n = 100.0 if exact else n_sim * 100.0
    d = dist_score(dist_m)
    return round(0.55 * n + 0.45 * d, 1)


# ---- 데이터 로드 ----
print("데이터 로드 중...")
tourapi = pd.read_csv(TOURAPI_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
foodservice = pd.read_csv(FOODSERVICE_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")

tourapi_food = tourapi[tourapi["K5_category"] == "food"].copy().reset_index(drop=True)
print(f"TourAPI 전체: {len(tourapi)}, food: {len(tourapi_food)}")
print(f"Foodservice 전체: {len(foodservice)}")
print()

fs_coord = foodservice[
    (foodservice["K3_latitude"] != "") & (foodservice["K4_longitude"] != "")
].copy().reset_index(drop=True)
fs_nocoord = foodservice[
    (foodservice["K3_latitude"] == "") | (foodservice["K4_longitude"] == "")
].copy().reset_index(drop=True)

print(f"Foodservice 좌표 있음: {len(fs_coord)}, 없음: {len(fs_nocoord)}")
print()

# 좌표 배열 (vectorized Haversine용)
fs_lats = fs_coord["K3_latitude"].astype(float).values
fs_lons = fs_coord["K4_longitude"].astype(float).values

# 이름 사전 정규화
tourapi_food["_clean"] = tourapi_food["K1_name"].apply(clean_for_match)
fs_coord["_clean"] = fs_coord["K1_name"].apply(clean_for_match)
fs_nocoord["_clean"] = fs_nocoord["K1_name"].apply(clean_for_match)

print("매핑 진행 중...")
results = []

for _, t in tourapi_food.iterrows():
    t_sid = t["source_id"]
    t_name = t["K1_name"]
    t_clean = t["_clean"]
    t_lat_s = t["K3_latitude"]
    t_lon_s = t["K4_longitude"]
    t_addr = t["K2_address"]

    candidates = []

    # 좌표 기반 후보 검색
    if t_lat_s and t_lon_s:
        t_lat = float(t_lat_s)
        t_lon = float(t_lon_s)

        dists = haversine_m(t_lat, t_lon, fs_lats, fs_lons)
        near_idx = np.where(dists <= SEARCH_RADIUS_M)[0]

        for i in near_idx:
            fr = fs_coord.iloc[i]
            d = float(dists[i])
            f_clean = fr["_clean"]
            sim = name_sim(t_clean, f_clean)
            exact = bool(t_clean and t_clean == f_clean)
            sc = total_score(d, sim, exact)
            candidates.append(dict(
                foodservice_source_id=fr["source_id"],
                foodservice_name=fr["K1_name"],
                foodservice_address=fr["K2_address"],
                distance_m=round(d, 1),
                name_similarity=round(sim, 4),
                name_exact=exact,
                score=sc,
            ))

    # 좌표 없는 foodservice: 이름 유사도만
    for _, fr in fs_nocoord.iterrows():
        f_clean = fr["_clean"]
        sim = name_sim(t_clean, f_clean)
        if sim >= REVIEW_SIM:
            exact = bool(t_clean and t_clean == f_clean)
            sc = total_score(9999.0, sim, exact)
            candidates.append(dict(
                foodservice_source_id=fr["source_id"],
                foodservice_name=fr["K1_name"],
                foodservice_address=fr["K2_address"],
                distance_m=None,
                name_similarity=round(sim, 4),
                name_exact=exact,
                score=sc,
            ))

    # ---- 분류 ----
    if not candidates:
        results.append(dict(
            canonical_place_id="",
            tourapi_source_id=t_sid,
            foodservice_source_id="",
            tourapi_name=t_name,
            foodservice_name="",
            tourapi_address=t_addr,
            foodservice_address="",
            distance_m="",
            name_similarity="",
            address_similarity="",
            match_status="NO_MATCH",
            match_score=0,
            match_reason="no_candidate_within_500m",
        ))
        continue

    candidates.sort(key=lambda x: -x["score"])
    best = candidates[0]
    b_d = best["distance_m"] if best["distance_m"] is not None else 9999.0
    b_sim = best["name_similarity"]
    b_exact = best["name_exact"]
    b_sc = best["score"]

    # AMBIGUOUS: 상위 2개가 비슷하고, 두 번째도 같은 이름이거나 첫 번째가 exact match가 아닐 때만
    ambiguous = (
        len(candidates) >= 2
        and b_sc - candidates[1]["score"] < AMBIG_SCORE_DIFF
        and candidates[1]["score"] >= 40
        and (not b_exact or candidates[1]["name_exact"])
    )

    if b_exact and b_d <= EXACT_DIST_M:
        status = "EXACT_MATCH"
        reason = f"name_exact+distance_{b_d:.0f}m"
    elif b_exact and b_d <= REVIEW_DIST_M:
        status = "HIGH_CONFIDENCE_MATCH"
        reason = f"name_exact+distance_{b_d:.0f}m"
    elif b_sim >= HIGH_SIM and b_d <= HIGH_DIST_M:
        status = "HIGH_CONFIDENCE_MATCH"
        reason = f"name_sim_{b_sim:.2f}+distance_{b_d:.0f}m"
    elif b_sim >= REVIEW_SIM and b_d <= REVIEW_DIST_M:
        status = "REVIEW"
        reason = f"name_sim_{b_sim:.2f}+distance_{b_d:.0f}m"
    else:
        status = "NO_MATCH"
        reason = f"best_score_{b_sc:.0f}_below_threshold(sim={b_sim:.2f},dist={b_d:.0f}m)"

    # Latin 전용 이름 + 매우 근접 → 한자 표기 가능성으로 REVIEW
    if status == "NO_MATCH" and _LATIN_ONLY.match(t_clean) and candidates:
        b_d2 = candidates[0]["distance_m"] if candidates[0]["distance_m"] is not None else 9999.0
        if b_d2 <= 10:
            status = "REVIEW"
            reason = f"proximity_latin_name:dist_{b_d2:.0f}m+possible_transliteration({candidates[0]['foodservice_name']})"

    if ambiguous and status != "NO_MATCH":
        status = "AMBIGUOUS"
        reason += f"+ambiguous(2nd_score={candidates[1]['score']:.0f},name={candidates[1]['foodservice_name']})"

    matched = status != "NO_MATCH"
    results.append(dict(
        canonical_place_id="",
        tourapi_source_id=t_sid,
        foodservice_source_id=best["foodservice_source_id"] if matched else "",
        tourapi_name=t_name,
        foodservice_name=best["foodservice_name"] if matched else "",
        tourapi_address=t_addr,
        foodservice_address=best["foodservice_address"] if matched else "",
        distance_m=best["distance_m"] if matched else "",
        name_similarity=b_sim if matched else "",
        address_similarity="",
        match_status=status,
        match_score=b_sc if matched else 0,
        match_reason=reason,
    ))


result_df = pd.DataFrame(results)

# 1:N 체크 (동일 foodservice가 여러 TourAPI에 매핑)
fs_sid_counts = (
    result_df[result_df["foodservice_source_id"] != ""]["foodservice_source_id"]
    .value_counts()
)
n_to_1 = (fs_sid_counts > 1).sum()

print("=== 매핑 결과 ===")
status_counts = result_df["match_status"].value_counts()
print(status_counts.to_string())
print()
print(f"TourAPI food {len(tourapi_food)}건 중 매핑률: "
      f"{(len(tourapi_food) - status_counts.get('NO_MATCH', 0)) / len(tourapi_food):.1%}")
print(f"N:1 후보(동일 foodservice 복수 매핑): {n_to_1}건")
print()
print(f"저장: {OUTPUT_FILE}")

result_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
