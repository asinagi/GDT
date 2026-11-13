"""
scripts/clean/run_all.py
--------------------------
P4 정제 파이프라인 전체 실행.

순서
  00 법정동코드 참조 데이터 정규화 (K1 기준표)
  01 TourAPI   02 Accessibility   03 Foodservice   04 Pet Tour   05 Parking
  05a 군산 범위 상세정보 미수집 목록(API 호출 없음)
  06 추가 관광명소 500건 중복 대조 (장소 추가 없음)
  07 연결 후보 생성 (주차장 근접, 기존 매칭 후보 K1 재확인)
  08 K1~K5 지표·K1 실패 로그

산출물
  data/normalized/beopjeongdong_normalized.csv, data/filtered/gunsan/beopjeongdong_gunsan.csv
  data/clean/{tour_spots,accessibility,foodservice,foodservice_routable,pet_tour,parking}.csv
  data/review/* (detail_collection_targets.csv 포함), data/mapped/parking_nearby_candidates.csv
  logs/wk05_clean_log.csv, wk05_input_sha256.csv, wk05_k_metrics.csv,
       wk05_k1_summary.csv, wk05_areacode_fail.csv

사용: py -I -X utf8 scripts/clean/run_all.py

군산 범위(data/filtered/gunsan/)는 이 파이프라인의 입력이다. 범위를 바꿀 때는 먼저
scripts/filter/filter_gunsan.py --only tourapi,accessibility 를 실행하고 결과를 커밋한 뒤 이 파이프라인을 돌린다.
"""

import csv
import hashlib
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean import load

LOG_DIR = ROOT / "logs"
CLEAN_LOG = LOG_DIR / "wk05_clean_log.csv"
INPUT_HASH_LOG = LOG_DIR / "wk05_input_sha256.csv"
SCRIPT_VERSION = "2.0.0"

# 파이프라인이 읽기만 해야 하는 파일 (실행 전후 해시가 같아야 한다)
IMMUTABLE_INPUTS = [
    "data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv",
    "data/raw/foodservice/foodservice_gunsan_raw.csv",
    "data/raw/tourapi/tourapi_gunsan_all.json",
    "data/filtered/gunsan/tourapi_gunsan.csv",
    "data/filtered/gunsan/accessibility_gunsan.csv",
    "data/raw/accessibility/accessibility_list.json",
    "data/filtered/gunsan/tourapi_gunsan_source_items.json",
    "data/filtered/gunsan/gunsan_scope_tourapi.csv",
    "data/filtered/gunsan/gunsan_scope_accessibility.csv",
    "data/normalized/tourapi_gunsan_pet_normalized.json",
    "data/normalized/tourapi_normalized.csv",
    "data/normalized/parking_gunsan_normalized.csv",
    "data/normalized/tourist_spots_all_normalized.csv",
    "data/metadata/tourist_spots_all_metadata.json",
    "data/metadata/k5_category_skos_map.csv",
    "docs/data_audit/place_match_candidates.csv",
    "data/mapped/tourapi_foodservice_mapping.csv",
    "data/mapped/canonical_places.csv",
]

STAGES = [
    "00_normalize_beopjeongdong",
    "01_clean_tourapi",
    "02_clean_accessibility",
    "03_clean_foodservice",
    "04_clean_pet_tour",
    "05_clean_parking",
    "05a_detail_collection_targets",
    "06_check_tourist_spots",
    "07_link_candidates",
]
LOG_FIELDS = [
    "run_at", "script_version", "dataset", "input_rows", "clean_rows", "review_rows",
    "routable_rows", "pk_missing", "coord_error", "time_error", "note",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_inputs() -> dict:
    return {rel: sha256_file(ROOT / rel) for rel in IMMUTABLE_INPUTS}


def run_pipeline() -> list:
    """정제 단계만 실행하고 단계별 결과를 돌려준다(로그 파일은 쓰지 않음)."""
    results = [load(stage).main() for stage in STAGES]
    load("08_metrics").main()
    return results


def main():
    run_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    print("=" * 60)
    print(f"JDT P4 정제 파이프라인 v{SCRIPT_VERSION}  {run_at}")
    print("=" * 60)

    before = hash_inputs()
    results = run_pipeline()
    after = hash_inputs()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with open(INPUT_HASH_LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_at", "file", "sha256_before", "sha256_after", "unchanged"])
        for rel in IMMUTABLE_INPUTS:
            w.writerow([run_at, rel, before[rel], after[rel], "Y" if before[rel] == after[rel] else "N"])

    with open(CLEAN_LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in results:
            w.writerow({"run_at": run_at, "script_version": SCRIPT_VERSION,
                        **{k: r.get(k, "") for k in LOG_FIELDS[2:]}})

    changed = [rel for rel in IMMUTABLE_INPUTS if before[rel] != after[rel]]
    print("\n정제 완료 요약")
    for r in results:
        print(f"  {r['dataset']}: 입력 {r['input_rows']} → 정제 {r['clean_rows']} / 보류·제외 {r['review_rows']}")
    if changed:
        raise SystemExit(f"입력 파일이 실행 중 변경됨: {changed}")
    print(f"  입력 {len(IMMUTABLE_INPUTS)}개 파일 해시 불변 확인")


if __name__ == "__main__":
    main()
