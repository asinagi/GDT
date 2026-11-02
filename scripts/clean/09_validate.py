"""
scripts/clean/09_validate.py
-----------------------------
P4 정제 결과 검증. 기준을 낮춰 통과시키지 않는다. 외부 근거가 없으면 BLOCKED로 남긴다.

출력:  logs/wk05_validation.csv  (check_id, item, result, detail)
종료코드: FAIL이 하나라도 있으면 1

사용: py -I -X utf8 scripts/clean/09_validate.py
"""

import csv
import hashlib
import py_compile
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean import load
from scripts.clean.k1_beopjeong import match_address
from scripts.clean.utils import K5_NON_MAPPED_CONCEPTS, parse_time_to_iso, read_csv

CLEAN = ROOT / "data" / "clean"
REVIEW = ROOT / "data" / "review"
LOGS = ROOT / "logs"
PLACE_FILES = ["tour_spots.csv", "accessibility.csv", "foodservice.csv", "pet_tour.csv", "parking.csv"]
EXPECTED_STATUS = {"CONFIRMED": 141, "HIGH_CONFIDENCE": 40, "REVIEW": 6, "NO_MATCH": 4, "AMBIGUOUS": 1}
PROTECTED_TRACKED = ["data/raw", "data/filtered", "data/normalized", "data/mapped",
                     "docs/data_audit/place_match_candidates.csv"]
DETERMINISTIC_OUTPUTS = (
    [CLEAN / f for f in PLACE_FILES + ["foodservice_routable.csv"]]
    + sorted(REVIEW.glob("*.csv"))
    + [ROOT / "data/normalized/beopjeongdong_normalized.csv",
       ROOT / "data/filtered/gunsan/beopjeongdong_gunsan.csv",
       ROOT / "data/metadata/beopjeongdong_metadata.json",
       ROOT / "data/mapped/parking_nearby_candidates.csv",
       LOGS / "wk05_k_metrics.csv", LOGS / "wk05_k1_summary.csv", LOGS / "wk05_areacode_fail.csv"]
)
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{1,6})?)?$")

K1_CASES = [
    ("전북특별자치도 군산시 하나운1길 15 (나운동)", "EXACT", "5213014400"),
    ("전북특별자치도 군산시 소룡동 1071-3 (소룡동) 부근", "EXACT", "5213014600"),
    ("전북특별자치도 군산시 성산면 성덕리 181-1", "EXACT", "5213037021"),
    ("전북특별자치도 군산시 옥도면 선유도리 산66", "EXACT", "5213039024"),
    ("전북특별자치도 군산시 회현면 죽동 2길55, (세장리)", "EXACT", "5213032024"),
    ("전북특별자치도 군산시 내흥동1044-1", "EXACT", "5213013800"),
    ("전북특별자치도 군산시 옥도면 선유북길 37", "PARTIAL", "5213039000"),
    ("전북특별자치도 군산시 대학로 400", "PARTIAL", "5213000000"),
    ("전북특별자치도 군산시", "PARTIAL", "5213000000"),
    ("전북특별자치도 군산시 수송동 로100, (수송동, 세영리첼)", "EXACT", "5213014100"),
    ("전북특별자치도 군산시 흥남동 12-3", "UNMATCHED", "5213000000"),
    ("전북특별자치도 군산시 나운동 12-3 (수송동)", "AMBIGUOUS", "5213000000"),
    ("전북특별자치도 김제시 진봉면 새만금로 1502", "PARTIAL", "5221041000"),
    ("서울특별시 종로구 인사동10길 11 (관훈동)", "EXACT", "1111012800"),
    ("전라북도 군산시 대학로 400", "PARTIAL", "5213000000"),
    ("", "MISSING", ""),
    ("화성 어딘가 1", "UNMATCHED", ""),
]
TIME_CASES = [
    ("20261001123000", "2026-10-01T12:30:00"), ("20261001", "2026-10-01"),
    ("2024-01-17 20:38:22", "2024-01-17T20:38:22"),
    ("2024-01-17 20:38:22.174902", "2024-01-17T20:38:22.174902"),
    ("2024-01-17 20:38:22.123", "2024-01-17T20:38:22.123"),
    ("2024-01-17T20:38:22", "2024-01-17T20:38:22"), ("2024-01-17", "2024-01-17"),
    ("2024-13-40 00:00:00.1", ""), ("abc", ""), ("", ""),
]

results = []


def record(check_id, item, ok, detail, blocked=False):
    result = "BLOCKED" if blocked else ("PASS" if ok else "FAIL")
    results.append({"check_id": check_id, "item": item, "result": result, "detail": detail})


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args) -> str:
    return subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8").stdout


def main():
    clean = {f: read_csv(CLEAN / f) for f in PLACE_FILES}
    ref = read_csv(ROOT / "data/normalized/beopjeongdong_normalized.csv")
    ref_codes = {r["beopjeong_code"] for r in ref}
    metrics = {(m["dataset"], m["key"], m["metric"]): m for m in read_csv(LOGS / "wk05_k_metrics.csv")}
    log = {r["dataset"]: r for r in read_csv(LOGS / "wk05_clean_log.csv")}

    # V01 원본 불변
    hashes = read_csv(LOGS / "wk05_input_sha256.csv")
    modified = [l for l in git("status", "--porcelain", "--", *PROTECTED_TRACKED).splitlines()
                if not l.startswith("??")]
    record("V01", "Raw·입력 파일 SHA-256 불변",
           all(h["unchanged"] == "Y" for h in hashes) and not modified,
           f"실행 전후 해시 동일 {sum(h['unchanged'] == 'Y' for h in hashes)}/{len(hashes)}; "
           f"git 추적 원본·정규화·매핑 변경 {len(modified)}건")

    # V02 법정동코드 형식·원본 일치
    with open(ROOT / "data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv", encoding="utf-8-sig", newline="") as f:
        raw_codes = [r["법정동코드"] for r in csv.DictReader(f)]
    record("V02", "법정동코드 10자리·원본 일치",
           all(len(c) == 10 and c.isdigit() for c in ref_codes) and sorted(raw_codes) == sorted(ref_codes)
           and len(raw_codes) == len(ref_codes),
           f"정규화 {len(ref)}행, 고유 {len(ref_codes)}, 원본 {len(raw_codes)}행; 군산 "
           f"{sum(1 for r in ref if r['sigungu_name'] == '군산시' and r['sido_name'] == '전북특별자치도')}행")

    # V03 현존·폐지 구분
    record("V03", "현존·폐지 코드 구분", False,
           f"원천에 폐지여부 컬럼이 없어 폐지 코드 이력을 확인할 수 없음. code_status={dict(Counter(r['code_status'] for r in ref))}",
           blocked=True)

    # V04 구 군산 코드 제거
    legacy_cells = sum(1 for rows in clean.values() for r in rows for v in r.values() if v.startswith("4513"))
    legacy_src = [p.name for p in (ROOT / "scripts/clean").glob("*.py")
                  if p.name != "09_validate.py" and re.search(r'=\s*"4513000000"', p.read_text(encoding="utf-8"))]
    record("V04", "구 전라북도 군산 코드(4513…) 제거",
           legacy_cells == 0 and not legacy_src and not any(c.startswith("45") for c in ref_codes),
           f"정제 셀 {legacy_cells}건, 코드 대입 스크립트 {legacy_src}, 코드표 45계열 "
           f"{sum(1 for c in ref_codes if c.startswith('45'))}건")

    # V05 K1 판정 정합
    bad_code = sum(1 for rows in clean.values() for r in rows if r["area_code"] and r["area_code"] not in ref_codes)
    bad_exact = sum(1 for rows in clean.values() for r in rows
                    if (r["k1_match_status"] == "EXACT") != bool(r["k1_beopjeong_code"])
                    or (r["k1_match_status"] == "EXACT" and r["k1_code_level"] not in ("ri", "dong")))
    case_fail = [a for a, st, code in K1_CASES
                 if (match_address(a)["k1_match_status"], match_address(a)["area_code"]) != (st, code)]
    record("V05", "K1 매칭 수준·성공률 산출",
           bad_code == 0 and bad_exact == 0 and not case_fail,
           f"코드표에 없는 area_code {bad_code}건; EXACT↔상세코드 불일치 {bad_exact}건; "
           f"매처 단위시험 {len(K1_CASES) - len(case_fail)}/{len(K1_CASES)} 통과 {case_fail}")

    # V06 K2 지표 분리
    fs_crs = int(metrics[("Foodservice", "K2", "crs_declared_verified")]["numerator"])
    routable_ok = all((r["routable"] == "Y") == (r["k2_status"] == "ok") for rows in clean.values() for r in rows)
    out_range = sum(1 for rows in clean.values() for r in rows if r["routable"] == "Y"
                    and not (33 <= float(r["lat"]) <= 39 and 124 <= float(r["lng"]) <= 132))
    record("V06", "K2 좌표 보유율과 CRS 확인율 분리",
           fs_crs == 0 and routable_ok and out_range == 0
           and all((ds, "K2", m) in metrics for ds in log if ds in ("TourAPI", "Foodservice", "Parking")
                   for m in ("coord_present", "crs_declared_verified")),
           f"Foodservice CRS 선언 확인 {fs_crs}건(미확인이므로 0이어야 함); routable 범위 밖 {out_range}건")

    # V07 K3
    fail_rows = read_csv(LOGS / "wk05_areacode_fail.csv")
    place_non_exact = sum(1 for rows in clean.values() for r in rows if r["k1_match_status"] != "EXACT")
    untyped = sum(1 for rows in clean.values() for r in rows if not r["k3_addr_type"])
    record("V07", "K3 주소 정규화·실패 로그",
           untyped == 0 and sum(1 for r in fail_rows if not r["dataset"].startswith("TouristSpotsAll")) == place_non_exact,
           f"주소 유형 미분류 {untyped}건; K1 상세 미확정 로그 {len(fail_rows)}행(장소 {place_non_exact})")

    # V08 K4
    fs = clean["foodservice.csv"]
    raw_fs = {r["BSN_LCNS_LEDG_NO"]: r for r in read_csv(ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv")}
    updt_err = sum(1 for r in fs if r["k4_last_updated_status"] != "ok")
    lossy = sum(1 for r in fs if r["k4_last_updated_iso"] != raw_fs[r["content_id"]]["LAST_UPDT_DTM"].replace(" ", "T"))
    bad_iso = sum(1 for rows in clean.values() for r in rows for k, v in r.items()
                  if k.startswith("k4_") and k.endswith("_iso") and v and not ISO.match(v))
    tz = sum(1 for rows in clean.values() for r in rows for k, v in r.items()
             if k.startswith("k4_") and k.endswith("_iso") and re.search(r"(Z|[+-]\d{2}:\d{2})$", v))
    time_fail = [v for v, exp in TIME_CASES if parse_time_to_iso(v)["k4_iso"] != exp]
    record("V08", "K4 Foodservice 날짜 파싱 수정",
           updt_err == 0 and lossy == 0 and bad_iso == 0 and tz == 0 and not time_fail,
           f"LAST_UPDT_DTM 실패 {updt_err}/{len(fs)}(수정 전 5,967/5,967); 원본과 값 불일치 {lossy}건; "
           f"ISO 형식 위반 {bad_iso}건; 임의 시간대 {tz}건; 파서 회귀시험 {len(TIME_CASES) - len(time_fail)}/{len(TIME_CASES)}")

    # V09 K5
    concepts = {r["skos_concept_id"] for r in read_csv(ROOT / "data/metadata/k5_category_skos_map.csv")}
    unmapped = sum(1 for rows in clean.values() for r in rows if r["k5_skos_concept_id"] in K5_NON_MAPPED_CONCEPTS)
    undefined = sum(1 for rows in clean.values() for r in rows if r["k5_skos_concept_id"] not in concepts)
    total = sum(len(rows) for rows in clean.values())
    record("V09", "K5 실제 분류 매핑", unmapped == 0 and undefined == 0,
           f"미매핑(JDT:unmapped/other) {unmapped}/{total}; 매핑표에 없는 개념 {undefined}건")

    # V10 Foodservice 좌표 결측 보존
    excluded = read_csv(REVIEW / "foodservice_excluded.csv")
    hold = read_csv(REVIEW / "foodservice_coord_hold.csv")
    routable = read_csv(CLEAN / "foodservice_routable.csv")
    fs_ids = {r["content_id"] for r in fs}
    record("V10", "Foodservice 좌표 결측 업소 보존",
           len(raw_fs) == len(fs) + len(excluded) and len(fs) - len(routable) == len(hold)
           and all(h["BSN_LCNS_LEDG_NO"] in fs_ids for h in hold),
           f"원시 {len(raw_fs)} = 정제 {len(fs)} + 범위 밖 {len(excluded)}; 위치계산 가능 {len(routable)}; "
           f"좌표 보류 {len(hold)}건 전부 정제 결과에 존재")

    # V11 관광명소 500건 중복
    dedup = read_csv(REVIEW / "tourist_spots_all_dedup.csv")
    dc = Counter(r["decision"] for r in dedup)
    src_ids = {r["source_id"] for r in read_csv(ROOT / "data/filtered/gunsan/tourapi_gunsan.csv")}
    record("V11", "추가 관광명소 중복 검증",
           len(dedup) == 500 and dc["NEW_GUNSAN"] == 0
           and {r["content_id"] for r in clean["tour_spots.csv"]} == src_ids,
           f"{dict(dc)}; tour_spots 식별자 집합은 기존 군산 115건과 동일(신규 등록 없음)")

    # V12 주차장
    pk = clean["parking.csv"]
    record("V12", "주차장 PK·주소·좌표·분류",
           len({r["content_id"] for r in pk}) == len(pk) == 176 and all(r["addr"] for r in pk)
           and all(r["category"].startswith("JDT:parking_") for r in pk),
           f"{len(pk)}행, PK 고유 {len({r['content_id'] for r in pk})}; 좌표 유효 "
           f"{sum(r['routable'] == 'Y' for r in pk)}; 관리번호 중복 행 {sum(r['source_id_unique'] == 'N' for r in pk)}")

    # V13 기존 매칭 무단 승격 방지
    cand = Counter(r["status"] for r in read_csv(ROOT / "docs/data_audit/place_match_candidates.csv"))
    recheck = read_csv(REVIEW / "place_match_k1_recheck.csv")
    cand_changed = git("status", "--porcelain", "--", "docs/data_audit/place_match_candidates.csv").strip()
    nearby = read_csv(ROOT / "data/mapped/parking_nearby_candidates.csv")
    record("V13", "기존 192건 매칭 상태 보존",
           dict(cand) == EXPECTED_STATUS and not cand_changed
           and Counter(r["status"] for r in recheck) == cand
           and all(r["relation_status"] == "CANDIDATE" for r in nearby),
           f"{dict(cand)}; 원본 파일 git 변경 없음; 주차장 근접 {len(nearby)}행 전부 CANDIDATE")

    # V14 건수 정합
    mismatch = [ds for ds in ("TourAPI", "Accessibility", "Foodservice", "PetTour", "Parking")
                if int(log[ds]["input_rows"]) != int(log[ds]["clean_rows"]) + int(log[ds]["review_rows"])]
    record("V14", "전체 건수 정합(입력=정제+제외)", not mismatch,
           "; ".join(f"{ds} {log[ds]['input_rows']}={log[ds]['clean_rows']}+{log[ds]['review_rows']}"
                     for ds in ("TourAPI", "Accessibility", "Foodservice", "PetTour", "Parking")))

    # V15 결정론
    before = {p: sha(p) for p in DETERMINISTIC_OUTPUTS}
    load("run_all").run_pipeline()
    diff = [p.name for p in DETERMINISTIC_OUTPUTS if sha(p) != before[p]]
    record("V15", "동일 입력 재실행 결정론", not diff,
           f"산출물 {len(before)}개 재실행 후 해시 동일 {len(before) - len(diff)}개 {diff}")

    # V16 회귀
    compile_fail = []
    scripts = sorted((ROOT / "scripts").rglob("*.py"))
    for p in scripts:
        try:
            py_compile.compile(str(p), doraise=True, cfile=str(ROOT / "logs" / "_compile_check.pyc"))
        except py_compile.PyCompileError:
            compile_fail.append(p.name)
    (ROOT / "logs" / "_compile_check.pyc").unlink(missing_ok=True)
    reg = {}
    for rel in ("scripts/mapping/03_validate_mapping.py", "scripts/accessibility/04_validate_accessibility.py"):
        try:
            reg[rel] = subprocess.run([sys.executable, "-X", "utf8", rel], cwd=ROOT, capture_output=True,
                                      timeout=600).returncode
        except subprocess.TimeoutExpired:
            reg[rel] = "timeout"
    protected_after = [l for l in git("status", "--porcelain", "--", *PROTECTED_TRACKED).splitlines()
                       if not l.startswith("??")]
    record("V16", "기존 수집·정규화·매핑 회귀",
           not compile_fail and all(v == 0 for v in reg.values()) and not protected_after,
           f"스크립트 {len(scripts)}개 컴파일 실패 {compile_fail}; 기존 검증기 종료코드 {reg}; "
           f"기존 산출물 변경 {len(protected_after)}건")

    # 외부 근거가 필요한 항목
    record("B01", "Foodservice 좌표계 공식 확인", False,
           "원천(식품안전나라) CRS 선언 문서 미확보. 값 범위와 이름 일치 쌍 거리로만 정합 확인", blocked=True)
    record("B02", "주차장 좌표계 공식 확인", False,
           "입력 파일·메타데이터에 CRS 선언 없음. 원시 파일과 표준데이터 명세 확인 필요", blocked=True)
    record("B03", "공식 도로명주소 검증(K3)", False, "주소 API 인증키 없음(.env에 관광·식품안전 키만 존재)", blocked=True)
    record("B04", "도로명만 있는 주소의 상세 법정동(K1)", False,
           "도로명→법정동은 주소 API 또는 경계 데이터가 있어야 확정 가능", blocked=True)

    with open(LOGS / "wk05_validation.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check_id", "item", "result", "detail"])
        w.writeheader()
        w.writerows(results)

    summary = Counter(r["result"] for r in results)
    for r in results:
        print(f"{r['check_id']} {r['result']:8} {r['item']} — {r['detail']}")
    print(f"\n합계: {dict(summary)}")
    return 1 if summary["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
