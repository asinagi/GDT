"""
scripts/clean/summary.py
-------------------------
로그만 읽어 P4 결과를 40줄 안팎으로 요약한다. 데이터 파일을 직접 열어보지 않고 상태를 파악하기 위한 용도.

사용: py -I -X utf8 scripts/clean/summary.py
"""

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import read_csv

LOGS = ROOT / "logs"
PLACES = ["TourAPI", "Accessibility", "Foodservice", "PetTour", "Parking"]


def main():
    log = read_csv(LOGS / "wk05_clean_log.csv")
    metrics = {(m["dataset"], m["key"], m["metric"]): m for m in read_csv(LOGS / "wk05_k_metrics.csv")}
    validation = read_csv(LOGS / "wk05_validation.csv")
    hashes = read_csv(LOGS / "wk05_input_sha256.csv")

    def f(ds, key, metric):
        m = metrics[(ds, key, metric)]
        return f"{m['numerator']}/{m['denominator']}"

    print(f"실행 {log[0]['run_at']} v{log[0]['script_version']}")
    print("\n[건수] 입력 → 정제 / 제외")
    for r in log:
        print(f"  {r['dataset']:26} {r['input_rows']:>6} → {r['clean_rows']:>6} / {r['review_rows']:>6}  {r['note'][:110]}")

    print("\n[K1~K5] 데이터셋: K1코드보유 | K1상세(EXACT) | K2좌표유효 | K2 CRS확인 | K3상세주소 | K4속성 | K5매핑")
    for ds in PLACES:
        print(f"  {ds:14} {f(ds, 'K1', 'verified_code_any_level'):>10} | {f(ds, 'K1', 'detail_beopjeongdong_identified'):>9} | "
              f"{f(ds, 'K2', 'coord_valid_range'):>9} | {f(ds, 'K2', 'crs_declared_verified'):>9} | "
              f"{f(ds, 'K3', 'addr_detail_road_or_jibun'):>9} | {f(ds, 'K4', 'time_attribute_exists'):>9} | {f(ds, 'K5', 'skos_mapped'):>9}")

    print(f"\n[입력 불변] {sum(h['unchanged'] == 'Y' for h in hashes)}/{len(hashes)}")
    print(f"[검증] {dict(Counter(v['result'] for v in validation))}")
    for v in validation:
        if v["result"] != "PASS":
            print(f"  {v['check_id']} {v['result']} {v['item']}")


if __name__ == "__main__":
    main()
