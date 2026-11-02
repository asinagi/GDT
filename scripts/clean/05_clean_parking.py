"""
scripts/clean/05_clean_parking.py
----------------------------------
군산시 공영주차장 176건 정제 → data/clean/parking.csv

입력:  data/normalized/parking_gunsan_normalized.csv
       (사용자가 제공한 정규화 파일. 원시 파일은 프로젝트에 없어 원본 대조 불가)
출력:  data/clean/parking.csv
       data/review/parking_review.csv   품질 표시가 붙은 행 (정제 결과에도 그대로 남김)

주차장은 관광지·음식점의 속성이 아니라 독립 시설 개체다.
원천에 없는 값(요금, 실시간 주차 대수 등)은 만들지 않는다.

  content_id = parking_id   입력 파일의 대리키(유일)
  source_id  = 주차장관리번호 4개 번호가 서로 다른 주차장 2곳씩에 중복 부여되어 PK로 쓸 수 없다

사용: py -I scripts/clean/05_clean_parking.py
"""

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.common import place_head
from scripts.clean.utils import CRS_ASSUMED, normalize_text, parse_time_to_iso, read_csv, write_csv

INPUT = ROOT / "data" / "normalized" / "parking_gunsan_normalized.csv"
OUTPUT = ROOT / "data" / "clean" / "parking.csv"
REVIEW = ROOT / "data" / "review" / "parking_review.csv"

# 원천(한글) 컬럼 → 정제 컬럼
ATTRS = [
    ("주차장구분", "parking_division"), ("주차장유형", "parking_type"),
    ("주차구획수", "capacity"), ("급지구분", "grade"), ("부제시행구분", "rotation_rule"),
    ("운영요일", "open_days"),
    ("평일운영시작시각", "weekday_open"), ("평일운영종료시각", "weekday_close"),
    ("토요일운영시작시각", "saturday_open"), ("토요일운영종료시각", "saturday_close"),
    ("공휴일운영시작시각", "holiday_open"), ("공휴일운영종료시각", "holiday_close"),
    ("요금정보", "fee_type"), ("주차기본시간", "base_time_min"), ("주차기본요금", "base_fee"),
    ("추가단위시간", "add_unit_time_min"), ("추가단위요금", "add_unit_fee"),
    ("1일주차권요금적용시간", "day_ticket_hours"), ("1일주차권요금", "day_ticket_fee"),
    ("월정기권요금", "monthly_fee"), ("결제방법", "payment_method"), ("특기사항", "remarks"),
    ("관리기관명", "manager_name"), ("장애인전용주차구역보유여부", "disabled_parking"),
]
TIME_COLS = ["weekday_open", "weekday_close", "saturday_open", "saturday_close",
             "holiday_open", "holiday_close"]
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def main():
    src_rows = read_csv(INPUT)
    id_counts = Counter(r["source_id"] for r in src_rows)
    loc_counts = Counter((r["address"], r["latitude"], r["longitude"]) for r in src_rows)
    pk_counts = Counter(r["parking_id"] for r in src_rows)

    clean_rows, review_rows = [], []
    time_err = 0
    for row in src_rows:
        pid = row["parking_id"].strip()
        if not pid or pk_counts[pid] > 1:
            review_rows.append({"content_id": pid, "name": row["name"], "review_reason": "R01_pk_missing_or_dup"})
            continue

        head = place_head(
            pid, row["name"], row["address"], row["latitude"], row["longitude"],
            normalize_text(row["주차장유형"]), row["전화번호"], CRS_ASSUMED,
        )
        attrs = {dst: normalize_text(row[src]) for src, dst in ATTRS}
        ref = parse_time_to_iso(row["데이터기준일자"])
        hours_ok = all(_HHMM.match(attrs[c]) for c in TIME_COLS)
        if ref["k4_status"] != "ok" or not hours_ok:
            time_err += 1

        flags = []
        if id_counts[row["source_id"]] > 1:
            flags.append("source_id_collision")
        if loc_counts[(row["address"], row["latitude"], row["longitude"])] > 1:
            flags.append("same_address_and_coord_as_other_lot")
        if head["k2_status"] != "ok":
            flags.append(f"coord_{head['k2_status']}")
        if attrs["fee_type"] == "유료" and not attrs["base_fee"]:
            flags.append("paid_but_fee_missing")
        if attrs["disabled_parking"] not in ("Y", "N"):
            flags.append("disabled_parking_unknown")
        if not attrs["capacity"].isdigit() or int(attrs["capacity"]) <= 0:
            flags.append("capacity_invalid")
        if head["k3_quality_flag"]:
            flags.append(head["k3_quality_flag"])

        clean_row = {
            **head,
            **attrs,
            "k4_data_ref_date_iso": ref["k4_iso"],
            "k4_data_ref_date_status": ref["k4_status"],
            "k4_hours_format_status": "ok" if hours_ok else "invalid",
            "quality_flags": ";".join(flags),
            "source": row["source"],
            "source_id": row["source_id"],
            "source_id_unique": "N" if id_counts[row["source_id"]] > 1 else "Y",
        }
        clean_rows.append(clean_row)
        if flags:
            review_rows.append({
                "content_id": pid, "source_id": row["source_id"], "name": row["name"],
                "addr": head["addr"], "review_reason": ";".join(flags), "kept_in_clean": "Y",
            })

    write_csv(OUTPUT, clean_rows)
    write_csv(REVIEW, review_rows,
              ["content_id", "source_id", "name", "addr", "review_reason", "kept_in_clean"])

    flag_counts = Counter(f for r in clean_rows for f in r["quality_flags"].split(";") if f)
    print(f"[Parking] 입력: {len(src_rows)} | 정제: {len(clean_rows)} | 품질표시 행: {len(review_rows)}")
    return {
        "dataset": "Parking",
        "input_rows": len(src_rows),
        "clean_rows": len(clean_rows),
        "review_rows": len(src_rows) - len(clean_rows),
        "pk_missing": len(src_rows) - len(clean_rows),
        "coord_error": sum(1 for r in clean_rows if r["k2_status"] != "ok"),
        "time_error": time_err,
        "routable_rows": sum(1 for r in clean_rows if r["routable"] == "Y"),
        "note": "; ".join(f"{k}={v}" for k, v in sorted(flag_counts.items())),
    }


if __name__ == "__main__":
    main()
