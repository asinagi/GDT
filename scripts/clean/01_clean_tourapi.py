"""
scripts/clean/01_clean_tourapi.py
----------------------------------
TourAPI 군산 범위 정제 → data/clean/tour_spots.csv

입력:  data/filtered/gunsan/tourapi_gunsan.csv
       data/filtered/gunsan/tourapi_gunsan_source_items.json (원천 법정동 시군구 코드·전화·분류체계 참조, 읽기 전용)
출력:  data/clean/tour_spots.csv
       data/review/tour_spots_review.csv

tourapi_area_code / tourapi_sigungu_code 는 TourAPI 구 지역코드(군산=37, 2)이며 법정동코드가 아니다.
신규 레코드는 구 지역코드가 비어 있을 수 있다. 군산 범위 판정 근거는 data/filtered/gunsan/gunsan_scope_tourapi.csv에 있다.

사용: py -I scripts/clean/01_clean_tourapi.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.common import place_head, tourapi_raw_by_id, tourapi_region_fields
from scripts.clean.utils import CRS_DECLARED, parse_time_to_iso, read_csv, write_csv

INPUT = ROOT / "data" / "filtered" / "gunsan" / "tourapi_gunsan.csv"
OUTPUT = ROOT / "data" / "clean" / "tour_spots.csv"
REVIEW = ROOT / "data" / "review" / "tour_spots_review.csv"


def main():
    src_rows = read_csv(INPUT)
    raw_by_id = tourapi_raw_by_id()
    clean_rows, review_rows = [], []
    time_err = 0

    for row in src_rows:
        source_id = row.get("source_id", "").strip()
        if not source_id:
            review_rows.append({**row, "review_reason": "R01_no_pk"})
            continue

        raw = raw_by_id.get(source_id, {})
        head = place_head(
            source_id, row.get("name", ""), row.get("address", ""),
            row.get("latitude"), row.get("longitude"),
            row.get("normalized_category", ""), raw.get("tel", ""), CRS_DECLARED,
        )
        ct = parse_time_to_iso(row.get("created_time", ""))
        mt = parse_time_to_iso(row.get("modified_time", ""))
        if ct["k4_status"] != "ok" or mt["k4_status"] != "ok":
            time_err += 1

        clean_rows.append({
            **head,
            "tourapi_area_code": row.get("area_code", ""),
            "tourapi_sigungu_code": row.get("sigungu_code", ""),
            **tourapi_region_fields(source_id, head),
            "k4_created_iso": ct["k4_iso"],
            "k4_created_status": ct["k4_status"],
            "k4_modified_iso": mt["k4_iso"],
            "k4_modified_status": mt["k4_status"],
            "contenttypeid": row.get("contenttypeid", ""),
            "cat1": row.get("cat1", ""),
            "cat2": row.get("cat2", ""),
            "cat3": row.get("cat3", ""),
            "lclsSystm1": raw.get("lclsSystm1", ""),
            "lclsSystm2": raw.get("lclsSystm2", ""),
            "lclsSystm3": raw.get("lclsSystm3", ""),
            "zipcode": row.get("zipcode", ""),
            "first_image": row.get("first_image", ""),
            "source": row.get("source", "TOUR_API"),
            "source_id": source_id,
        })

    write_csv(OUTPUT, clean_rows)
    write_csv(REVIEW, review_rows, list(src_rows[0].keys()) + ["review_reason"])

    coord_err = sum(1 for r in clean_rows if r["k2_status"] != "ok")
    print(f"[TourAPI] 입력: {len(src_rows)} | 정제: {len(clean_rows)} | 보류: {len(review_rows)}")
    return {
        "dataset": "TourAPI",
        "input_rows": len(src_rows),
        "clean_rows": len(clean_rows),
        "review_rows": len(review_rows),
        "pk_missing": len(review_rows),
        "coord_error": coord_err,
        "time_error": time_err,
        "note": "",
    }


if __name__ == "__main__":
    main()
