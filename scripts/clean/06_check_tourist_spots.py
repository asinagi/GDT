"""
scripts/clean/06_check_tourist_spots.py
----------------------------------------
추가 입수한 tourist_spots_all_normalized.csv(500건)를 기존 TourAPI 전국 데이터와 대조한다.

입력:  data/normalized/tourist_spots_all_normalized.csv
       data/normalized/tourapi_normalized.csv (기존 전국 49,613건)
출력:  data/review/tourist_spots_all_dedup.csv  (500건 전부, 행별 판정)

판정
  DUPLICATE_OF_TOURAPI  기존 TourAPI에 같은 contentid 존재 → 새 장소로 등록하지 않음
  NEW_OUT_OF_SCOPE      기존에 없지만 군산이 아님 → 서비스 대상 아님
  NEW_GUNSAN            기존에 없는 군산 장소 → 검토 필요

이 스크립트는 장소 정제 결과(data/clean)에 아무것도 추가하지 않는다.

사용: py -I scripts/clean/06_check_tourist_spots.py
"""

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.k1_beopjeong import match_address
from scripts.clean.utils import (
    K1_GUNSAN_SIGUNGU_CODE, normalize_address, read_csv, write_csv,
)

INPUT = ROOT / "data" / "normalized" / "tourist_spots_all_normalized.csv"
TOURAPI_ALL = ROOT / "data" / "normalized" / "tourapi_normalized.csv"
OUTPUT = ROOT / "data" / "review" / "tourist_spots_all_dedup.csv"

COMPARE = [("title", "name"), ("mapx", "longitude"), ("mapy", "latitude"),
           ("contenttypeid", "contenttypeid"), ("cat3", "cat3"),
           ("areacode", "area_code"), ("sigungucode", "sigungu_code"),
           ("modifiedtime", "modified_time"), ("firstimage", "first_image")]


def main():
    rows = read_csv(INPUT)
    existing = {r["source_id"]: r for r in read_csv(TOURAPI_ALL)}

    out = []
    for r in rows:
        addr = normalize_address(f"{r['addr1']} {r['addr2']}")
        k1 = match_address(addr)
        source5 = r["lDongRegnCd"] + r["lDongSignguCd"] if r["lDongRegnCd"] and r["lDongSignguCd"] else ""
        if not source5 or not k1["k1_sigungu_code"]:
            check = "not_comparable"
        else:
            check = "agree" if source5 == k1["k1_sigungu_code"][:5] else "disagree"

        in_gunsan = (
            (r["areacode"] == "37" and r["sigungucode"] == "2")
            or k1["k1_sigungu_code"] == K1_GUNSAN_SIGUNGU_CODE
            or source5 == K1_GUNSAN_SIGUNGU_CODE[:5]
        )
        old = existing.get(r["contentid"])
        if old:
            decision = "DUPLICATE_OF_TOURAPI"
            diffs = [a for a, b in COMPARE if r[a] != old[b]]
            if addr != normalize_address(old["address"]):
                diffs.append("address")
        else:
            decision = "NEW_GUNSAN" if in_gunsan else "NEW_OUT_OF_SCOPE"
            diffs = []

        out.append({
            "contentid": r["contentid"],
            "title": r["title"],
            "addr": addr,
            "decision": decision,
            "in_gunsan": "Y" if in_gunsan else "N",
            "changed_attributes_vs_existing": ";".join(diffs),
            "modifiedtime": r["modifiedtime"],
            "existing_modified_time": old["modified_time"] if old else "",
            "lDongRegnCd": r["lDongRegnCd"],
            "lDongSignguCd": r["lDongSignguCd"],
            "area_code": k1["area_code"],
            "k1_code_level": k1["k1_code_level"],
            "k1_match_status": k1["k1_match_status"],
            "k1_matched_name": k1["k1_matched_name"],
            "k1_evidence": k1["k1_evidence"],
            "k1_note": k1["k1_note"],
            "k1_source_sigungu_check": check,
        })

    write_csv(OUTPUT, out)

    decisions = Counter(o["decision"] for o in out)
    status = Counter(o["k1_match_status"] for o in out)
    check = Counter(o["k1_source_sigungu_check"] for o in out)
    changed = sum(1 for o in out if o["changed_attributes_vs_existing"])
    gunsan = sum(1 for o in out if o["in_gunsan"] == "Y")
    print(f"[TouristSpots500] {dict(decisions)} | 군산 {gunsan} | 속성 변경 {changed}")
    return {
        "dataset": "TouristSpotsAll(check)",
        "input_rows": len(rows),
        "clean_rows": 0,
        "review_rows": len(out),
        "pk_missing": sum(1 for r in rows if not r["contentid"].strip()),
        "coord_error": 0,
        "time_error": 0,
        "note": (
            f"중복={decisions['DUPLICATE_OF_TOURAPI']}; 신규(군산외)={decisions['NEW_OUT_OF_SCOPE']}; "
            f"신규(군산)={decisions['NEW_GUNSAN']}; 군산행={gunsan}; 기존대비속성변경={changed}; "
            f"K1={dict(status)}; 원천시군구코드대조={dict(check)}; 장소 정제결과에 미추가"
        ),
    }


if __name__ == "__main__":
    main()
