"""
scripts/clean/04_clean_pet_tour.py
------------------------------------
Pet Tour 군산 115건 정제 → data/clean/pet_tour.csv

입력:  data/normalized/tourapi_gunsan_pet_normalized.json
출력:  data/clean/pet_tour.csv
       data/review/pet_tour_review.csv

원천에 시간 속성이 없다(K4 해당 없음). 주소·좌표는 TourAPI에서 복사된 값이다.
NO_DATA는 '동반 불가'가 아니라 '정보 미등록'이다.

사용: py -I scripts/clean/04_clean_pet_tour.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.common import place_head, tourapi_region_fields
from scripts.clean.utils import CRS_DECLARED, write_csv

INPUT = ROOT / "data" / "normalized" / "tourapi_gunsan_pet_normalized.json"
OUTPUT = ROOT / "data" / "clean" / "pet_tour.csv"
REVIEW = ROOT / "data" / "review" / "pet_tour_review.csv"

PET_FIELDS = [
    "pet_allowed", "acmpy_type", "acmpy_psbl_cpam", "acmpy_need_mtr",
    "etc_acmpy_info", "rela_poses_fclty", "rela_purc_prdlst", "rela_rntl_prdlst",
    "rela_frnsh_prdlst", "rela_acdnt_risk_mtr",
]


def main():
    with open(INPUT, encoding="utf-8") as f:
        src_records = json.load(f)

    clean_rows, review_rows = [], []
    for rec in src_records:
        source_id = str(rec.get("contentid") or rec.get("source_id") or "").strip()
        if not source_id:
            review_rows.append({"review_reason": "R01_no_pk", "name": rec.get("name", "")})
            continue

        head = place_head(
            source_id, str(rec.get("name") or ""), str(rec.get("address") or ""),
            rec.get("latitude"), rec.get("longitude"),
            str(rec.get("normalized_category") or ""), "", CRS_DECLARED,
        )
        pet_status = str(rec.get("pet_data_status") or "")
        clean_rows.append({
            **head,
            **tourapi_region_fields(source_id, head),
            "k4_status": "no_time_field",
            "pet_data_status": pet_status,
            "pet_data_note": "NO_DATA는 동반 불가 확정이 아님; 미확인 상태" if pet_status == "NO_DATA" else "",
            **{k: "" if rec.get(k) is None else str(rec.get(k)) for k in PET_FIELDS},
            "source": str(rec.get("source") or "TOUR_API"),
            "source_id": source_id,
        })

    write_csv(OUTPUT, clean_rows)
    write_csv(REVIEW, review_rows, ["review_reason", "name"])

    print(f"[Pet Tour] 입력: {len(src_records)} | 정제: {len(clean_rows)} | 보류: {len(review_rows)}")
    return {
        "dataset": "PetTour",
        "input_rows": len(src_records),
        "clean_rows": len(clean_rows),
        "review_rows": len(review_rows),
        "pk_missing": len(review_rows),
        "coord_error": sum(1 for r in clean_rows if r["k2_status"] != "ok"),
        "time_error": 0,
        "note": "원천에 시간 속성 없음",
    }


if __name__ == "__main__":
    main()
