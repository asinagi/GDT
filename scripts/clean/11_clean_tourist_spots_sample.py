"""
scripts/clean/11_clean_tourist_spots_sample.py
-----------------------------------------------
추가 입수한 지역별 관광명소 500건(tourist_spots_all_normalized.csv)의 컬럼 정제 사본을 만든다.

입력:  data/normalized/tourist_spots_all_normalized.csv   (읽기 전용)
       data/review/tourist_spots_all_dedup.csv            (06 단계의 행별 중복 판정)
출력:  data/clean/tourist_spots_all_sample.csv

다른 장소 데이터와 같은 규칙(common.place_head)으로 컬럼만 정제한다.
이 파일은 서비스 장소로 등록하지 않는다. 500건 중 499건이 기존 TourAPI와 같은 contentid이므로
`registration_decision`에 06 단계 판정을 그대로 싣고, 08 지표·09 검증의 장소 집계에는 넣지 않는다.

run_all.py에는 포함되어 있지 않다. 06 단계 실행 뒤에 따로 실행한다.

사용: py -I -X utf8 scripts/clean/11_clean_tourist_spots_sample.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.common import place_head
from scripts.clean.utils import CRS_DECLARED, parse_time_to_iso, read_csv, write_csv

INPUT = ROOT / "data" / "normalized" / "tourist_spots_all_normalized.csv"
DEDUP = ROOT / "data" / "review" / "tourist_spots_all_dedup.csv"
OUTPUT = ROOT / "data" / "clean" / "tourist_spots_all_sample.csv"

# scripts/tourapi/03_normalize.py 의 CONTENT_TYPE_MAP 과 같은 대응
CONTENT_TYPE_MAP = {
    "12": "tourist_attraction", "14": "cultural_facility", "15": "event", "25": "travel_course",
    "28": "leisure_sports", "32": "accommodation", "38": "shopping", "39": "food",
}


def main():
    src_rows = read_csv(INPUT)
    decisions = {r["contentid"]: r["decision"] for r in read_csv(DEDUP)}

    clean_rows = []
    time_err = 0
    for row in src_rows:
        cid = row["contentid"].strip()
        head = place_head(
            cid, row["title"], f"{row['addr1']} {row['addr2']}", row["mapy"], row["mapx"],
            CONTENT_TYPE_MAP.get(row["contenttypeid"], "other"), row["tel"], CRS_DECLARED,
        )
        source5 = row["lDongRegnCd"] + row["lDongSignguCd"] if row["lDongRegnCd"] and row["lDongSignguCd"] else ""
        addr5 = head["k1_sigungu_code"][:5]
        check = "not_comparable" if not source5 or not addr5 else "agree" if source5 == addr5 else "disagree"

        ct = parse_time_to_iso(row["createdtime"])
        mt = parse_time_to_iso(row["modifiedtime"])
        if ct["k4_status"] != "ok" or mt["k4_status"] != "ok":
            time_err += 1

        clean_rows.append({
            **head,
            "tourapi_area_code": row["areacode"],
            "tourapi_sigungu_code": row["sigungucode"],
            "tourapi_ldong_regn_cd": row["lDongRegnCd"],
            "tourapi_ldong_signgu_cd": row["lDongSignguCd"],
            "k1_source_sigungu_check": check,
            "k4_created_iso": ct["k4_iso"],
            "k4_created_status": ct["k4_status"],
            "k4_modified_iso": mt["k4_iso"],
            "k4_modified_status": mt["k4_status"],
            "contenttypeid": row["contenttypeid"],
            "cat1": row["cat1"],
            "cat2": row["cat2"],
            "cat3": row["cat3"],
            "lclsSystm1": row["lclsSystm1"],
            "lclsSystm2": row["lclsSystm2"],
            "lclsSystm3": row["lclsSystm3"],
            "zipcode": row["zipcode"],
            "first_image": row["firstimage"],
            "first_image2": row["firstimage2"],
            "copyright_type": row["cpyrhtDivCd"],
            "mlevel": row["mlevel"],
            "registration_decision": decisions.get(cid, ""),
            "source": "TOUR_API",
            "source_id": cid,
        })

    write_csv(OUTPUT, clean_rows)
    coord_err = sum(1 for r in clean_rows if r["k2_status"] != "ok")
    print(f"[TouristSpotsSample] 입력: {len(src_rows)} | 정제 사본: {len(clean_rows)} | "
          f"좌표 오류: {coord_err} | 시간 변환 실패: {time_err} (장소 미등록)")
    return {
        "dataset": "TouristSpotsAll(clean copy)",
        "input_rows": len(src_rows),
        "clean_rows": len(clean_rows),
        "review_rows": 0,
        "pk_missing": sum(1 for r in clean_rows if not r["content_id"]),
        "coord_error": coord_err,
        "time_error": time_err,
        "note": "컬럼 정제 사본; 장소 미등록",
    }


if __name__ == "__main__":
    main()
