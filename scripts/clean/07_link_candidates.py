"""
scripts/clean/07_link_candidates.py
------------------------------------
정제 결과로 연결 '후보'만 만든다. 어떤 관계도 확정하지 않으며, 기존 매칭 상태를 바꾸지 않는다.

입력:  data/clean/*.csv, docs/data_audit/place_match_candidates.csv (읽기 전용)
출력:  data/mapped/parking_nearby_candidates.csv
         장소(관광지·음식점)별 반경 300m 이내 가까운 주차장 최대 3곳.
         가까움 ≠ 전용 주차장. relation_status는 전부 CANDIDATE.
       data/review/place_match_k1_recheck.csv
         기존 연결 후보 192건에 양쪽 K1 코드와 거리 신뢰 수준을 붙인 조회용 사본.
         status 컬럼은 원본 값 그대로다.

사용: py -I scripts/clean/07_link_candidates.py
"""

import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import CRS_DECLARED, read_csv, write_csv

CLEAN = ROOT / "data" / "clean"
CANDIDATES = ROOT / "docs" / "data_audit" / "place_match_candidates.csv"
NEARBY = ROOT / "data" / "mapped" / "parking_nearby_candidates.csv"
RECHECK = ROOT / "data" / "review" / "place_match_k1_recheck.csv"

RADIUS_M = 300
TOP_N = 3
DATASET_FILES = {
    "DS-TOURAPI": "tour_spots.csv",
    "DS-ACCESSIBILITY": "accessibility.csv",
    "DS-PET": "pet_tour.csv",
    "DS-FOODSERVICE": "foodservice.csv",
}


def haversine_m(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
    return 6371008.8 * 2 * math.asin(math.sqrt(a))


def distance_confidence(*crs) -> str:
    return "crs_declared_both" if all(c == CRS_DECLARED for c in crs) else "crs_unverified"


def nearby_parking(parking: list) -> tuple:
    lots = [(float(p["lat"]), float(p["lng"]), p) for p in parking if p["routable"] == "Y"]
    out, with_any = [], Counter()
    for dataset, fname in (("DS-TOURAPI", "tour_spots.csv"), ("DS-FOODSERVICE", "foodservice.csv")):
        for place in read_csv(CLEAN / fname):
            if place["routable"] != "Y":
                continue
            lat, lng = float(place["lat"]), float(place["lng"])
            dists = ((haversine_m(lat, lng, a, b), p) for a, b, p in lots)
            near = sorted(
                ((d, p) for d, p in dists if d <= RADIUS_M),
                key=lambda x: (x[0], x[1]["content_id"]),
            )[:TOP_N]
            if near:
                with_any[dataset] += 1
            for rank, (d, p) in enumerate(near, start=1):
                out.append({
                    "place_dataset": dataset,
                    "place_id": place["content_id"],
                    "place_name": place["name"],
                    "parking_id": p["content_id"],
                    "parking_name": p["name"],
                    "distance_m": f"{d:.1f}",
                    "rank": rank,
                    "relation_type": "NEARBY_PARKING",
                    "relation_status": "CANDIDATE",
                    "distance_confidence": distance_confidence(place["k2_crs_status"], p["k2_crs_status"]),
                    "same_k1_code": "Y" if place["k1_beopjeong_code"] and place["k1_beopjeong_code"] == p["k1_beopjeong_code"] else "",
                    "parking_type": p["parking_type"],
                    "parking_capacity": p["capacity"],
                    "parking_fee_type": p["fee_type"],
                    "parking_disabled": p["disabled_parking"],
                    "note": "직선거리 기준 후보; 전용·이용 가능 여부 미확인",
                })
    return out, with_any


def recheck_matches() -> list:
    by_dataset = {ds: {r["content_id"]: r for r in read_csv(CLEAN / f)} for ds, f in DATASET_FILES.items()}
    out = []
    for c in read_csv(CANDIDATES):
        left = by_dataset.get(c["left_dataset"], {}).get(c["left_id"].split(".")[0], {})
        right = by_dataset.get(c["right_dataset"], {}).get(c["right_id"].split(".")[0], {})
        lc, rc = left.get("area_code", ""), right.get("area_code", "")
        ll, rl = left.get("k1_code_level", ""), right.get("k1_code_level", "")
        if not left or not right:
            agreement = "not_comparable"
        elif "sigungu" in (ll, rl) or "sido" in (ll, rl):
            agreement = "same_sigungu_only" if left["k1_sigungu_code"] == right["k1_sigungu_code"] else "different_sigungu"
        else:
            agreement = "same_code" if lc == rc else "different_code"
        out.append({
            **c,
            "left_area_code": lc, "left_k1_level": ll,
            "right_area_code": rc, "right_k1_level": rl,
            "k1_agreement": agreement,
            "distance_confidence": (
                "id_match_no_distance" if c["match_method"] == "contentid_exact"
                else distance_confidence(left.get("k2_crs_status", ""), right.get("k2_crs_status", ""))
            ),
            "status_changed": "N",
        })
    return out


def main():
    parking = read_csv(CLEAN / "parking.csv")
    nearby, with_any = nearby_parking(parking)
    write_csv(NEARBY, nearby)
    recheck = recheck_matches()
    write_csv(RECHECK, recheck)

    agreement = Counter((r["status"], r["k1_agreement"]) for r in recheck)
    print(f"[Links] 주차장 근접 후보 {len(nearby)}행 | 기존 후보 재확인 {len(recheck)}행")
    return {
        "dataset": "LinkCandidates",
        "input_rows": len(recheck),
        "clean_rows": 0,
        "review_rows": len(nearby),
        "pk_missing": 0, "coord_error": 0, "time_error": 0,
        "note": (
            f"근접주차후보={len(nearby)}(반경{RADIUS_M}m,최대{TOP_N}); "
            f"후보보유_관광지={with_any['DS-TOURAPI']}; 후보보유_음식점={with_any['DS-FOODSERVICE']}; "
            f"K1재확인={ {f'{s}/{a}': n for (s, a), n in sorted(agreement.items())} }"
        ),
    }


if __name__ == "__main__":
    main()
