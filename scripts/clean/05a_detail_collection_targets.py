"""
scripts/clean/05a_detail_collection_targets.py
-----------------------------------------------
군산 범위인데 상세정보를 아직 받지 않은 장소 목록을 만든다. API를 호출하지 않는다.

입력:  data/clean/tour_spots.csv, data/clean/accessibility.csv (01·02 단계 산출물)
       data/normalized/tourapi_gunsan_pet_normalized.json (반려동물 상세 조회 결과)
출력:  data/review/detail_collection_targets.csv

대상
  Accessibility  detail_status가 fetched가 아닌 군산 무장애 장소 → KorWithService2 detailWithTour2 1회씩
  PetTour        군산 TourAPI 장소 중 반려동물 상세를 조회한 적 없는 곳 → KorService2 detailPetTour2 1회씩

이미 받은 상세(무장애 캐시, 반려동물 조회 결과)는 대상에 넣지 않는다.

사용: py -I -X utf8 scripts/clean/05a_detail_collection_targets.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import read_csv, write_csv

TOUR = ROOT / "data" / "clean" / "tour_spots.csv"
ACC = ROOT / "data" / "clean" / "accessibility.csv"
PET = ROOT / "data" / "normalized" / "tourapi_gunsan_pet_normalized.json"
OUTPUT = ROOT / "data" / "review" / "detail_collection_targets.csv"
FIELDS = ["dataset", "content_id", "name", "contenttypeid", "service", "endpoint", "api_key_env", "current_status", "reason"]


def main():
    tour = read_csv(TOUR)
    ctype = {r["content_id"]: r["contenttypeid"] for r in tour}
    rows = []
    for r in read_csv(ACC):
        if r["detail_status"] != "fetched":
            rows.append({
                "dataset": "Accessibility", "content_id": r["content_id"], "name": r["name"],
                "contenttypeid": ctype.get(r["content_id"], ""), "service": "KorWithService2",
                "endpoint": "detailWithTour2", "api_key_env": "ACCESSIBLE_TOUR_API_KEY",
                "current_status": r["detail_status"] or "unknown", "reason": "군산 범위 무장애 장소의 상세 미수집",
            })
    with open(PET, encoding="utf-8") as f:
        queried = {str(x.get("contentid") or x.get("source_id")) for x in json.load(f)}
    for r in tour:
        if r["content_id"] not in queried:
            rows.append({
                "dataset": "PetTour", "content_id": r["content_id"], "name": r["name"],
                "contenttypeid": r["contenttypeid"], "service": "KorService2", "endpoint": "detailPetTour2",
                "api_key_env": "TOUR_API_KEY", "current_status": "not_queried",
                "reason": "군산 범위 TourAPI 장소의 반려동물 상세 미조회",
            })
    rows.sort(key=lambda x: (x["dataset"], x["content_id"]))
    write_csv(OUTPUT, rows, FIELDS)
    acc_n = sum(r["dataset"] == "Accessibility" for r in rows)
    pet_n = sum(r["dataset"] == "PetTour" for r in rows)
    print(f"[DetailTargets] 무장애 상세 미수집 {acc_n}건 | 반려동물 상세 미조회 {pet_n}건 | 예상 API 호출 {len(rows)}회")
    return {
        "dataset": "DetailTargets",
        "input_rows": len(tour),
        "clean_rows": 0,
        "review_rows": len(rows),
        "pk_missing": 0, "coord_error": 0, "time_error": 0,
        "note": f"무장애상세미수집={acc_n}(detailWithTour2); 반려동물미조회={pet_n}(detailPetTour2); 예상호출={len(rows)}; API 호출 안 함",
    }


if __name__ == "__main__":
    main()
