"""
scripts/clean/08_metrics.py
----------------------------
정제 산출물에서 K1~K5 지표를 직접 센다. 문서의 모든 완료율은 이 로그에서 가져온다.

입력:  data/clean/*.csv, data/review/tourist_spots_all_dedup.csv,
       data/normalized/beopjeongdong_normalized.csv, data/metadata/k5_category_skos_map.csv
출력:  logs/wk05_k_metrics.csv      dataset, key, metric, numerator, denominator, rate_pct, note
       logs/wk05_k1_summary.csv     dataset × 상태 × 수준 × 근거 건수
       logs/wk05_areacode_fail.csv  상세 법정동(EXACT)을 얻지 못한 레코드 전부

서로 다른 의미의 비율을 하나로 합치지 않는다.
  K1  코드 보유율(수준 무관) ≠ 상세 법정동 식별률(EXACT)
  K2  좌표 보유율 ≠ CRS 선언 확인율
  K4  시간 속성 존재 ≠ 파싱 성공 ≠ 의미 검증

사용: py -I scripts/clean/08_metrics.py
"""

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import CRS_DECLARED, K5_NON_MAPPED_CONCEPTS, read_csv, write_csv

CLEAN = ROOT / "data" / "clean"
LOGS = ROOT / "logs"

DATASETS = [
    ("TourAPI", CLEAN / "tour_spots.csv"),
    ("Accessibility", CLEAN / "accessibility.csv"),
    ("Foodservice", CLEAN / "foodservice.csv"),
    ("PetTour", CLEAN / "pet_tour.csv"),
    ("Parking", CLEAN / "parking.csv"),
]
TOURIST_CHECK = ROOT / "data" / "review" / "tourist_spots_all_dedup.csv"

# dataset → [(시간 속성, 상태 컬럼, 의미 검증 메모)]
TIME_FIELDS = {
    "TourAPI": [("created_time", "k4_created_status", "TourAPI 등록일시"),
                ("modified_time", "k4_modified_status", "TourAPI 수정일시")],
    "Accessibility": [("created_time", "k4_created_status", "등록일시"),
                      ("modified_time", "k4_modified_status", "수정일시")],
    "Foodservice": [("PRMS_DT", "k4_license_date_status", "허가일"),
                    ("CRET_DTM", "k4_created_status", "레코드 생성시각(의미 미검증)"),
                    ("LAST_UPDT_DTM", "k4_last_updated_status", "갱신시각; 일괄 갱신 행 별도 표시")],
    "PetTour": [],
    "Parking": [("데이터기준일자", "k4_data_ref_date_status", "데이터 기준일(전 행 동일)"),
                ("운영시각 6종", "k4_hours_format_status", "HH:MM 형식 점검")],
}
LEVELS = ["ri", "dong", "eupmyeon", "sigungu", "sido"]
STATUSES = ["EXACT", "PARTIAL", "AMBIGUOUS", "UNMATCHED", "MISSING"]


def pct(n, d):
    return f"{100 * n / d:.1f}" if d else ""


def main():
    ref_codes = {r["beopjeong_code"] for r in read_csv(ROOT / "data" / "normalized" / "beopjeongdong_normalized.csv")}
    skos_concepts = {r["skos_concept_id"] for r in read_csv(ROOT / "data" / "metadata" / "k5_category_skos_map.csv")}

    metrics, k1_summary, fail = [], [], []

    def add(ds, key, metric, n, d, note=""):
        metrics.append({"dataset": ds, "key": key, "metric": metric, "numerator": n,
                        "denominator": d, "rate_pct": pct(n, d), "note": note})

    def k1_block(ds, rows, id_col, name_col):
        n = len(rows)
        add(ds, "K1", "verified_code_any_level", sum(1 for r in rows if r["area_code"] in ref_codes), n,
            "코드표에 존재하는 10자리 코드 보유(수준 무관)")
        add(ds, "K1", "detail_beopjeongdong_identified", sum(1 for r in rows if r["k1_match_status"] == "EXACT"), n,
            "동/리 수준 확정(EXACT)")
        for lv in LEVELS:
            add(ds, "K1", f"level_{lv}", sum(1 for r in rows if r["k1_code_level"] == lv), n)
        for st in STATUSES:
            add(ds, "K1", f"status_{st}", sum(1 for r in rows if r["k1_match_status"] == st), n)
        if rows and "k1_source_sigungu_check" in rows[0]:
            comparable = [r for r in rows if r["k1_source_sigungu_check"] != "not_comparable"]
            add(ds, "K1", "source_sigungu_code_agree",
                sum(1 for r in comparable if r["k1_source_sigungu_check"] == "agree"), len(comparable),
                "TourAPI 원천 법정동 시군구 코드 vs 주소 기반 판정")
            add(ds, "K1", "sigungu_from_source_ldong_code",
                sum(1 for r in rows if r["k1_evidence"] == "source_ldong_code"), n,
                "R04f: 주소로 시군구를 못 찾아 원천 법정동 시군구 코드로 시군구만 기록(상태는 주소 판정 그대로)")
        for (st, lv, ev), c in sorted(Counter(
                (r["k1_match_status"], r["k1_code_level"], r["k1_evidence"]) for r in rows).items()):
            k1_summary.append({"dataset": ds, "k1_match_status": st, "k1_code_level": lv,
                               "k1_evidence": ev, "count": c})
        for r in rows:
            if r["k1_match_status"] != "EXACT":
                fail.append({"dataset": ds, "content_id": r[id_col], "name": r[name_col],
                             "addr": r["addr"], "k1_match_status": r["k1_match_status"],
                             "k1_code_level": r["k1_code_level"], "area_code": r["area_code"],
                             "k1_note": r["k1_note"]})

    for ds, path in DATASETS:
        rows = read_csv(path)
        n = len(rows)
        k1_block(ds, rows, "content_id", "name")
        if "k1_in_gunsan" in rows[0]:
            add(ds, "K1", "address_in_gunsan", sum(1 for r in rows if r["k1_in_gunsan"] == "Y"), n,
                "시군구 코드가 군산시(5213000000). 주소로 판정, 주소로 못 찾은 TourAPI 계열은 원천 법정동 코드(R04f)")

        add(ds, "K2", "coord_present", sum(1 for r in rows if r["k2_status"] != "missing"), n)
        add(ds, "K2", "coord_valid_range", sum(1 for r in rows if r["k2_status"] == "ok"), n,
            "위도 33~39, 경도 124~132")
        add(ds, "K2", "crs_declared_verified", sum(1 for r in rows if r["k2_crs_status"] == CRS_DECLARED), n,
            "원천 명세의 WGS84 선언 확인")
        add(ds, "K2", "routable", sum(1 for r in rows if r["routable"] == "Y"), n,
            "거리·경로 계산에 쓸 수 있는 레코드")

        add(ds, "K3", "addr_present", sum(1 for r in rows if r["addr"]), n)
        add(ds, "K3", "addr_detail_road_or_jibun",
            sum(1 for r in rows if r["k3_addr_type"] in ("road", "jibun")), n, "도로명 또는 지번까지 있는 상세주소")
        for t in ("road", "jibun", "admin_only", "sigungu_only", "unknown", "missing"):
            add(ds, "K3", f"type_{t}", sum(1 for r in rows if r["k3_addr_type"] == t), n)
        add(ds, "K3", "string_normalized", sum(1 for r in rows if r["addr"]), n, "공백·NFC·괄호 정리(문자열 정규화)")
        add(ds, "K3", "official_address_validated",
            sum(1 for r in rows if r["k3_official_validation"] == "validated"), n, "공식 주소 API 검증(인증키 없음)")
        add(ds, "K3", "quality_flagged", sum(1 for r in rows if r["k3_quality_flag"]), n, "도로명 분절 의심 등")

        fields = TIME_FIELDS[ds]
        add(ds, "K4", "time_attribute_exists", n if fields else 0, n,
            f"시간 속성 {len(fields)}종" if fields else "원천에 시간 속성 없음")
        for label, col, meaning in fields:
            present = sum(1 for r in rows if r[col] != "empty")
            add(ds, "K4", f"{label}_present", present, n, meaning)
            add(ds, "K4", f"{label}_iso8601_ok", sum(1 for r in rows if r[col] == "ok"), present,
                "분모=값이 있는 행")
        if ds == "Foodservice":
            add(ds, "K4", "LAST_UPDT_DTM_bulk_shared", sum(1 for r in rows if r["k4_last_updated_bulk"] == "Y"), n,
                "같은 일괄 갱신 시각을 공유하는 행")

        add(ds, "N", "N1N2_name_norm_differs_from_name", sum(1 for r in rows if r["name_norm"] != r["name"]), n,
            "공백·NFC 정리로 값이 달라진 이름")
        add(ds, "N", "N3_parenthetical_split", sum(1 for r in rows if r["name_parenthetical"]), n)
        add(ds, "N", "N4_legal_suffix_split", sum(1 for r in rows if r["name_legal_suffix"]), n)
        add(ds, "N", "N5_facility_suffix_split", sum(1 for r in rows if r["name_facility_suffix"]), n)
        add(ds, "N", "N6_comparison_key_present", sum(1 for r in rows if r["name_comparison_key"]), n)

        add(ds, "K5", "skos_mapped",
            sum(1 for r in rows if r["k5_skos_concept_id"] not in K5_NON_MAPPED_CONCEPTS), n,
            "JDT:unmapped·JDT:other 제외")
        add(ds, "K5", "unmapped_or_other",
            sum(1 for r in rows if r["k5_skos_concept_id"] in K5_NON_MAPPED_CONCEPTS), n)
        add(ds, "K5", "concept_in_skos_map_file",
            sum(1 for r in rows if r["k5_skos_concept_id"] in skos_concepts), n,
            "data/metadata/k5_category_skos_map.csv에 정의된 개념")

    tourist = read_csv(TOURIST_CHECK)
    k1_block("TouristSpotsAll(검증용·장소 미포함)", tourist, "contentid", "title")

    cands = read_csv(ROOT / "docs" / "data_audit" / "place_match_candidates.csv")
    exact = [c for c in cands if c["right_dataset"] == "DS-FOODSERVICE" and c["match_method"].startswith("name_exact")]
    add("Foodservice", "K2", "empirical_name_exact_pairs_within_30m",
        sum(1 for c in exact if float(c["distance_m"]) <= 30), len(exact),
        "TourAPI(WGS84)와 이름이 같은 후보 쌍의 좌표 거리; CRS 공식 확인은 아님")

    write_csv(LOGS / "wk05_k_metrics.csv", metrics)
    write_csv(LOGS / "wk05_k1_summary.csv", k1_summary)
    write_csv(LOGS / "wk05_areacode_fail.csv", fail,
              ["dataset", "content_id", "name", "addr", "k1_match_status", "k1_code_level", "area_code", "k1_note"])
    print(f"[Metrics] 지표 {len(metrics)}행 | K1 상세 미확정 레코드 {len(fail)}행")
    return {"metrics": len(metrics), "k1_fail_rows": len(fail)}


if __name__ == "__main__":
    main()
