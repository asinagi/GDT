"""
scripts/clean/03_clean_foodservice.py
---------------------------------------
Foodservice 군산 원시 18,404건 정제.

입력:  data/raw/foodservice/foodservice_gunsan_raw.csv
출력:  data/clean/foodservice.csv            영업 중·서비스 업종 전체 (좌표 없는 업소 포함)
       data/clean/foodservice_routable.csv   위 중 좌표가 유효한 업소 (경로·거리 계산용 subset)
       data/review/foodservice_excluded.csv  서비스 범위 밖 (폐업, 업종 밖, PK 결측, 중복 이전행)
       data/review/foodservice_coord_hold.csv 좌표 결측·이상으로 위치 계산에서 보류된 업소
       data/review/foodservice_scope_hold.csv 영업 중·서비스 업종이지만 소재지 주소로 군산시를 확인하지 못한 업소(검토 보류)

규칙:
  R01  BSN_LCNS_LEDG_NO 결측 → 보류(excluded)
  R02  좌표 결측 → 삭제하지 않음. clean에 남기고 routable=N, coord_hold에 기록
  R03  좌표 범위 이상 → 삭제하지 않음. 위와 동일
  R06  중복 PK → 마지막 레코드 유지, 이전 행은 excluded
  SCOPE_closed / SCOPE_induty → 서비스 대상 아님(excluded)
  SCOPE_address → 서비스 포함 기준은 소재지 주소(LOCP_ADDR)의 '군산시'다. 원천 추출 조건은
       '주소 또는 기관명(INSTT_NM)에 군산시'라서, 기관명만 군산시인 행이 섞일 수 있다(2026-12-04 감사 FS-14).
       그런 행은 지우지도 포함하지도 않고 scope_hold에 둔다(사람 검토 대상). 폐업·업종 밖 판정이 먼저다.

K2: SITE_X=경도, SITE_Y=위도. 값 범위는 WGS84와 호환되나 원천의 CRS 선언은 확인하지 못했다.
K3: LOCP_ADDR는 시군구까지만 제공된다(상세주소 없음).
K4: LAST_UPDT_DTM은 다수 행이 같은 일괄 갱신 시각을 공유한다 → 행별로 표시.

사용: py -I scripts/clean/03_clean_foodservice.py
"""

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.common import place_head
from scripts.clean.utils import CRS_ASSUMED, normalize_text, parse_time_to_iso, read_csv, write_csv

INPUT = ROOT / "data" / "raw" / "foodservice" / "foodservice_gunsan_raw.csv"
OUTPUT = ROOT / "data" / "clean" / "foodservice.csv"
ROUTABLE = ROOT / "data" / "clean" / "foodservice_routable.csv"
EXCLUDED = ROOT / "data" / "review" / "foodservice_excluded.csv"
COORD_HOLD = ROOT / "data" / "review" / "foodservice_coord_hold.csv"
SCOPE_HOLD = ROOT / "data" / "review" / "foodservice_scope_hold.csv"
SERVICE_AREA = "군산시"

BUSINESS_TYPE_MAP = {
    "일반음식점": "restaurant",
    "휴게음식점": "cafe_or_snack",
    "제과점영업": "bakery",
}
BULK_SHARE_THRESHOLD = 0.2


def main():
    src_rows = read_csv(INPUT)
    raw_cols = list(src_rows[0].keys())
    excluded = []
    scope_hold = []
    kept = {}
    counts = Counter()

    for row in src_rows:
        raw_id = str(row.get("BSN_LCNS_LEDG_NO", "")).strip()
        if not raw_id:
            counts["no_pk"] += 1
            excluded.append({**row, "excl_reason": "R01_no_pk"})
        elif str(row.get("CLSBIZ_DT", "")).strip():
            counts["closed"] += 1
            excluded.append({**row, "excl_reason": "SCOPE_closed"})
        elif normalize_text(row.get("INDUTY_NM", "")) not in BUSINESS_TYPE_MAP:
            counts["scope"] += 1
            excluded.append({**row, "excl_reason": "SCOPE_induty_not_in_service_set"})
        elif SERVICE_AREA not in normalize_text(row.get("LOCP_ADDR", "")):
            counts["address_hold"] += 1
            reason = "SCOPE_address_missing" if not normalize_text(row.get("LOCP_ADDR", "")) else "SCOPE_address_not_gunsan"
            scope_hold.append({**row, "hold_reason": reason, "kept_in_clean": "N"})
        else:
            if raw_id in kept:
                counts["dup"] += 1
                excluded.append({**kept[raw_id], "excl_reason": "R06_dup_earlier"})
            kept[raw_id] = row

    updt_counter = Counter(r.get("LAST_UPDT_DTM", "") for r in kept.values())
    bulk_value, bulk_count = updt_counter.most_common(1)[0]
    if bulk_count / len(kept) < BULK_SHARE_THRESHOLD:
        bulk_value = None

    clean_rows, hold_rows = [], []
    time_err = 0
    for raw_id, row in kept.items():
        induty = normalize_text(row.get("INDUTY_NM", ""))
        head = place_head(
            raw_id, normalize_text(row.get("BSSH_NM", "")), row.get("LOCP_ADDR", ""),
            row.get("SITE_Y"), row.get("SITE_X"),   # lat=SITE_Y, lng=SITE_X
            BUSINESS_TYPE_MAP[induty], row.get("TELNO", ""), CRS_ASSUMED,
        )
        head["category_source"] = induty

        prms = parse_time_to_iso(row.get("PRMS_DT", ""))
        cret = parse_time_to_iso(row.get("CRET_DTM", ""))
        updt = parse_time_to_iso(row.get("LAST_UPDT_DTM", ""))
        if "parse_error" in (prms["k4_status"], cret["k4_status"], updt["k4_status"]):
            time_err += 1
        is_bulk = bulk_value is not None and row.get("LAST_UPDT_DTM", "") == bulk_value

        clean_row = {
            **head,
            "normalized_business_type": BUSINESS_TYPE_MAP[induty],
            "k4_license_date_iso": prms["k4_iso"],
            "k4_license_date_status": prms["k4_status"],
            "k4_created_iso": cret["k4_iso"],
            "k4_created_status": cret["k4_status"],
            "k4_last_updated_iso": updt["k4_iso"],
            "k4_last_updated_status": updt["k4_status"],
            "k4_last_updated_bulk": "Y" if is_bulk else "N",
            "k4_last_updated_note": (
                "다수 업소가 공유하는 일괄 갱신 시각; 개별 업소 수정일로 해석 금지" if is_bulk
                else "원천 레코드 갱신 시각(의미는 원천 문서로 미검증)"
            ),
            "hygiene_grade": normalize_text(row.get("HG_LV", "")),
            "pet_allowed": normalize_text(row.get("PET_OUTIN_YN", "")),
            "license_no": normalize_text(row.get("LCNS_NO", "")),
            "source": "FOOD_SAFETY_I1200",
            "source_id": raw_id,
        }
        clean_rows.append(clean_row)
        if head["k2_status"] != "ok":
            reason = "R02_no_coord" if head["k2_status"] == "missing" else f"R03_coord_{head['k2_status']}"
            hold_rows.append({**row, "hold_reason": reason, "kept_in_clean": "Y"})

    routable = [r for r in clean_rows if r["routable"] == "Y"]
    write_csv(OUTPUT, clean_rows)
    write_csv(ROUTABLE, routable, list(clean_rows[0].keys()))
    write_csv(EXCLUDED, excluded, raw_cols + ["excl_reason"])
    write_csv(COORD_HOLD, hold_rows, raw_cols + ["hold_reason", "kept_in_clean"])
    write_csv(SCOPE_HOLD, scope_hold, raw_cols + ["hold_reason", "kept_in_clean"])

    no_coord = sum(1 for r in clean_rows if r["k2_status"] == "missing")
    bad_coord = len(hold_rows) - no_coord
    print(f"[Foodservice] 원시: {len(src_rows)} | 정제(활성): {len(clean_rows)} | "
          f"위치계산 가능: {len(routable)} | 범위 밖: {len(excluded)} | 좌표 보류: {len(hold_rows)} | "
          f"주소 범위 보류: {len(scope_hold)}")

    return {
        "dataset": "Foodservice",
        "input_rows": len(src_rows),
        "clean_rows": len(clean_rows),
        "review_rows": len(excluded),
        "pk_missing": counts["no_pk"],
        "coord_error": len(hold_rows),
        "time_error": time_err,
        "routable_rows": len(routable),
        "note": (
            f"폐업제외={counts['closed']}; 업종스코프밖={counts['scope']}; 중복={counts['dup']}; "
            f"주소범위보류={counts['address_hold']}; "
            f"좌표결측(보존·보류)={no_coord}; 좌표이상(보존·보류)={bad_coord}; "
            f"위치계산가능={len(routable)}; 일괄갱신시각행={bulk_count if bulk_value else 0}"
        ),
    }


if __name__ == "__main__":
    main()
