"""
scripts/clean/02_clean_accessibility.py
-----------------------------------------
Accessibility 군산 범위 정제 → data/clean/accessibility.csv

입력:  data/filtered/gunsan/accessibility_gunsan.csv
출력:  data/clean/accessibility.csv
       data/review/accessibility_review.csv

tourapi_area_code / tourapi_sigungu_code 는 원천(accessibility_list.json)의 구 지역코드(areacode, sigungucode)다.
정규화본 area_code는 S2-B2 전까지 구 지역코드가 비면 법정동 코드(lDongRegnCd)로 채워져 있었다. 지금은 구 지역코드만 담지만,
정제는 계속 원천 값을 직접 읽는다(두 값은 같다).

acc_* 무장애 세부 속성은 모두 그대로 보존한다. 상세 미수집 레코드는 detail_status=not_collected 그대로 둔다(값을 채우지 않는다).

사용: py -I scripts/clean/02_clean_accessibility.py
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.common import place_head, tourapi_region_fields
from scripts.clean.utils import CRS_DECLARED, parse_time_to_iso, read_csv, write_csv

INPUT = ROOT / "data" / "filtered" / "gunsan" / "accessibility_gunsan.csv"
OUTPUT = ROOT / "data" / "clean" / "accessibility.csv"
REVIEW = ROOT / "data" / "review" / "accessibility_review.csv"
RAW_LIST = ROOT / "data" / "raw" / "accessibility" / "accessibility_list.json"


@lru_cache(maxsize=1)
def raw_by_id() -> dict:
    with open(RAW_LIST, encoding="utf-8-sig") as f:
        return {str(i["contentid"]): i for i in json.load(f)["items"]}


def main():
    src_rows = read_csv(INPUT)
    acc_cols = [c for c in src_rows[0].keys() if c.startswith("acc_")]
    clean_rows, review_rows = [], []
    time_err = 0

    for row in src_rows:
        source_id = row.get("source_id", "").strip()
        if not source_id:
            review_rows.append({**row, "review_reason": "R01_no_pk"})
            continue

        head = place_head(
            source_id, row.get("name", ""), row.get("address", ""),
            row.get("latitude"), row.get("longitude"),
            row.get("normalized_category", ""), row.get("tel", ""), CRS_DECLARED,
        )
        ct = parse_time_to_iso(row.get("created_time", ""))
        mt = parse_time_to_iso(row.get("modified_time", ""))
        if ct["k4_status"] != "ok" or mt["k4_status"] != "ok":
            time_err += 1

        clean_rows.append({
            **head,
            "tourapi_area_code": str(raw_by_id().get(source_id, {}).get("areacode") or ""),
            "tourapi_sigungu_code": str(raw_by_id().get(source_id, {}).get("sigungucode") or ""),
            **tourapi_region_fields(source_id, head),
            "k4_created_iso": ct["k4_iso"],
            "k4_created_status": ct["k4_status"],
            "k4_modified_iso": mt["k4_iso"],
            "k4_modified_status": mt["k4_status"],
            "lclsSystm1": row.get("lclsSystm1", ""),
            "lclsSystm2": row.get("lclsSystm2", ""),
            "lclsSystm3": row.get("lclsSystm3", ""),
            "detail_status": row.get("detail_status", ""),
            "source": row.get("source", "KOR_WITH_SERVICE2"),
            "source_id": source_id,
            **{c: row.get(c, "") for c in acc_cols},
        })

    write_csv(OUTPUT, clean_rows)
    write_csv(REVIEW, review_rows, list(src_rows[0].keys()) + ["review_reason"])

    print(f"[Accessibility] 입력: {len(src_rows)} | 정제: {len(clean_rows)} | 보류: {len(review_rows)}")
    return {
        "dataset": "Accessibility",
        "input_rows": len(src_rows),
        "clean_rows": len(clean_rows),
        "review_rows": len(review_rows),
        "pk_missing": len(review_rows),
        "coord_error": sum(1 for r in clean_rows if r["k2_status"] != "ok"),
        "time_error": time_err,
        "note": "",
    }


if __name__ == "__main__":
    main()
