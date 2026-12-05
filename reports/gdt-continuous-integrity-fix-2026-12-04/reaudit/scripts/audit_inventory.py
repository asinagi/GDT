"""스냅숏 인벤토리: 감사 대상 파일의 경로·존재·크기·행 수·SHA-256·Git 상태를 기록한다.

출력: evidence/file_manifest.csv, evidence/generator_manifest_hash_check.csv, checks/audit_inventory.json
같은 수치라도 스냅숏(기준일·파이프라인)이 다르면 다른 행으로 남기고 합산하지 않는다.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, EVID, Checks, rel, sha256, write_csv  # noqa: E402

# (경로, 역할, 스냅숏 묶음, 생성 파이프라인, 독립성 메모)
S_RAW = "S1 원천(수집 2026-10-06~10-13)"
S_NORM = "S2 정규화·군산 필터(2026-10-06~11-04)"
S_CLEAN = "S3 정제·계약(2026-12-01 재생성)"
S_WB = "S4 매핑어휘표(현행)"
S_GRAPH = "S5 전체 그래프(2026-12-01, 커밋 11d81ff)"
S_SAMPLE = "S6 JSON-LD 표본(2026-11-24)"
S_MID = "S7 중간발표·11-10 감사"
S_VIZ = "S8 시각화(12-03·12-04, S5 파생)"
S_CODE = "S9 생성·검사 코드(현행)"
INV = [
    # 원천
    ("data/filtered/gunsan/tourapi_gunsan_source_items.json", "TourAPI 군산 원천 항목(전국 원천에서 복사)", S_RAW, "scripts/filter/filter_gunsan.py", "원천 값 그대로 복사(파일 note)"),
    ("data/raw/tourapi/tourapi_all.json", "TourAPI 전국 원천(Git 제외)", S_RAW, "scripts/tourapi/02_collect_all.py", "외부 API 수집본"),
    ("data/raw/accessibility/accessibility_list.json", "무장애 목록 원천(전국)", S_RAW, "scripts/accessibility/01_collect_accessibility.py", "외부 API 수집본"),
    ("data/raw/accessibility/details", "무장애 상세 원천(폴더)", S_RAW, "scripts/accessibility/01_collect_accessibility.py", "외부 API 수집본"),
    ("data/raw/tourapi/pet/pet_tour_gunsan_raw.json", "반려동물 원천(군산 115)", S_RAW, "scripts/tourapi/06_collect_pet_tour.py", "외부 API 수집본"),
    ("data/raw/foodservice/foodservice_gunsan_raw.csv", "식품접객업 군산 원천(18,404)", S_RAW, "git 950a547 시점 01_download_foodservice.py", "정제 입력"),
    ("data/raw/foodservice/foodservice_raw.csv", "식품접객업 전국 원천(Git 제외)", S_RAW, "scripts/foodservice/01_download_foodservice.py", "외부 파일 수집본"),
    ("data/normalized/parking_gunsan_normalized.csv", "주차장 제공 정규화 파일(원시 파일 없음)", S_RAW, "외부 제공", "원천 대용(datasets.csv 메모)"),
    ("parking_gunsan_normalized.csv", "저장소 루트의 주차장 사본(미추적)", S_RAW, "알 수 없음", "data/normalized 판과 해시 비교"),
    ("data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv", "법정동 코드 원천", S_RAW, "외부 파일", ""),
    ("국토교통부_전국 법정동_20260630.csv", "저장소 루트의 법정동 사본(미추적)", S_RAW, "알 수 없음", "data/raw 판과 해시 비교"),
    ("data/disabled_restaurant_gunsan.csv", "무장애 음식점 보조 원천(원격 main)", S_RAW, "원격 main 병합", "datasets.csv 카탈로그에 없음"),
    ("data/festivals/gunsan_festivals.csv", "축제 보조 자료(원격 main)", S_RAW, "원격 main 병합", "note 열: popup.html 시안 출처"),
    ("data/metadata/datasets.csv", "데이터셋 카탈로그", S_RAW, "수기 관리", ""),
    # 정규화·필터
    ("data/filtered/gunsan/tourapi_gunsan.csv", "TourAPI 군산 정규화(330)", S_NORM, "scripts/filter/filter_gunsan.py", "정제 입력"),
    ("data/filtered/gunsan/accessibility_gunsan.csv", "무장애 군산 정규화(72)", S_NORM, "scripts/filter/filter_gunsan.py", ""),
    ("data/filtered/gunsan/foodservice_gunsan.csv", "식품접객업 주소 필터 결과(정제에 쓰지 않음)", S_NORM, "scripts/filter/filter_gunsan.py", "18,402 기록의 출처"),
    ("data/filtered/gunsan/filter_manifest.json", "군산 필터 기록", S_NORM, "scripts/filter/filter_gunsan.py", ""),
    ("data/normalized/foodservice_normalized.csv", "식품접객업 전국 정규화(Git 제외)", S_NORM, "scripts/foodservice/02_normalize.py", "필터 입력"),
    ("data/normalized/foodservice_gunsan_normalized.csv", "식품접객업 군산 정규화(10-06)", S_NORM, "scripts/foodservice/02_normalize.py(과거)", ""),
    ("data/normalized/tourapi_gunsan_pet_normalized.json", "반려동물 정규화", S_NORM, "scripts/tourapi/07_normalize_pet_tour.py", ""),
    ("data/normalized/beopjeongdong_normalized.csv", "법정동 정규화", S_NORM, "scripts/clean/00_normalize_beopjeongdong.py", "그래프 입력"),
    # 정제·계약
    ("data/clean/tour_spots.csv", "정제 TourAPI", S_CLEAN, "scripts/clean/01_clean_tourapi.py", ""),
    ("data/clean/accessibility.csv", "정제 무장애", S_CLEAN, "scripts/clean/02_clean_accessibility.py", ""),
    ("data/clean/foodservice.csv", "정제 식품접객업(5,975)", S_CLEAN, "scripts/clean/03_clean_foodservice.py", ""),
    ("data/clean/foodservice_routable.csv", "정제 식품접객업 좌표 유효", S_CLEAN, "scripts/clean/03_clean_foodservice.py", ""),
    ("data/clean/pet_tour.csv", "정제 반려동물", S_CLEAN, "scripts/clean/04_clean_pet_tour.py", ""),
    ("data/clean/parking.csv", "정제 주차장", S_CLEAN, "scripts/clean/05_clean_parking.py", ""),
    ("data/review/foodservice_excluded.csv", "식품접객업 제외 보존", S_CLEAN, "scripts/clean/03_clean_foodservice.py", ""),
    ("data/review/foodservice_coord_hold.csv", "식품접객업 좌표 보류", S_CLEAN, "scripts/clean/03_clean_foodservice.py", ""),
    ("logs/wk05_clean_log.csv", "정제 로그", S_CLEAN, "scripts/clean/run_all.py", ""),
    ("logs/wk05_input_sha256.csv", "정제 입력 해시 로그", S_CLEAN, "scripts/clean/run_all.py", ""),
    ("data/contract/places.csv", "계약 장소", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/source_records.csv", "계약 원천 레코드", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/place_source_links.csv", "계약 연결", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/condition_observations.csv", "계약 조건 관측", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/condition_assertions.csv", "계약 조건 판정", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/spatial_relations.csv", "계약 공간 관계", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/match_candidates.csv", "동일성 후보", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/match_evaluations.csv", "후보 평가 이력", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/match_reviews.csv", "후보 검토 결과", S_CLEAN, "수기 검토(현재 0행)", ""),
    ("data/contract/source_records_out_of_scope.csv", "범위 밖 원천 레코드", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/contract/parking_id_registry.csv", "주차장 ID 등록부", S_CLEAN, "scripts/contract/materialize_contract.py", ""),
    ("data/metadata/k5_category_skos_map.csv", "K5 분류 SKOS 표", S_CLEAN, "수기·정제", ""),
    # 어휘표
    ("docs/data_design/GDT_매핑어휘표.xlsx", "매핑어휘표(현행, 생성기 입력)", S_WB, "수기 관리", "namespace_config.mapping_workbook"),
    ("docs/data_design/GDT_매핑어휘표_example.org_임시주소.xlsx", "이전 판(example.org 임시주소, 미추적)", S_WB, "수기", "namespace_config: 사용하지 않음"),
    ("docs/data_design/GDT_매핑어휘표_공유_20261124.zip", "11-24 공유 묶음(미추적)", S_WB, "수기", ""),
    # 그래프
    ("data/entities.json", "전체 JSON-LD", S_GRAPH, "scripts/jsonld/mapping_graph.py", ""),
    ("data/rdf/gdt.ttl", "전체 Turtle", S_GRAPH, "scripts/jsonld/mapping_graph.py", ""),
    ("data/rdf/kogdt_ontology.ttl", "kogdt 온톨로지 선언", S_GRAPH, "scripts/jsonld/mapping_graph.py", ""),
    ("data/jsonld/jdt_context.jsonld", "JSON-LD context", S_GRAPH, "scripts/jsonld/mapping_graph.py", ""),
    ("data/jsonld/manifest.json", "생성 manifest(입력·출력 해시)", S_GRAPH, "scripts/jsonld/mapping_graph.py", ""),
    ("data/jsonld/namespace_config.json", "BASE·어휘 네임스페이스 설정", S_GRAPH, "수기(2026-12-01 승인)", ""),
    ("data/entities-draft.json", "표본 16곳 JSON-LD(현행 생성)", S_GRAPH, "scripts/jsonld/mapping_graph.py", ""),
    ("logs/rdf_migration/validation.json", "생성기 자체 검증 결과", S_GRAPH, "scripts/jsonld/validate_mapping.py", "생성기와 같은 저장소 코드(독립 아님)"),
    ("data/export/graph/manifest.json", "화면용 그래프 내보내기 manifest(Git 제외)", S_GRAPH, "scripts/ui/build_ui_data.py", ""),
    # 표본·중간
    ("docs/data_design/GDT_매핑_JSON-LD_표본.jsonld", "JSON-LD 표본(735 트리플)", S_SAMPLE, "11-24 표본 생성", "현행 그래프와 다른 스냅숏"),
    ("audit/03_rdf_knowledge_graph_audit.md", "11-10 RDF 감사(미추적)", S_MID, "이전 감사", ""),
    ("audit/01_data_cleaning_audit.md", "11-10 정제 감사(미추적)", S_MID, "이전 감사", ""),
    ("docs/presentations/midterm_2026/captures/facts_check.md", "중간발표 수치(미추적)", S_MID, "발표 준비", "438,477 트리플 기준"),
    # 시각화
    ("reports/gdt-visualization-redesign-2026-12-04/data/verification/verify_report.md", "12-04 재설계 검증 보고(67/67)", S_VIZ, "verify_redesign_data.py", "지표 재계산 — 원천 전수 대조 아님"),
    ("reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py", "12-04 화면 데이터 생성기", S_VIZ, "", ""),
    ("reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py", "12-04 독립 재계산 검증기", S_VIZ, "", ""),
    ("reports/gdt-visualization-redesign-2026-12-04/04_visual_qa_and_accuracy.md", "12-04 QA 문서", S_VIZ, "", ""),
    ("reports/gdt-visualization-redesign-2026-12-04/data/derived/sceneD2_mapping_rows.csv", "12-04 매핑 79행 분류(비교 대상)", S_VIZ, "build_redesign_data.py", ""),
    ("reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py", "12-03 계보 엔진", S_VIZ, "", "12-04 생성기가 불러 씀"),
    # 코드
    ("scripts/jsonld/mapping_graph.py", "현행 RDF 생성기", S_CODE, "", ""),
    ("scripts/jsonld/build_jsonld.py", "계약 → 노드 어댑터", S_CODE, "", ""),
    ("scripts/jsonld/validate_mapping.py", "생성기 동봉 검증", S_CODE, "", ""),
    ("scripts/jsonld/jdt_jsonld.py", "JSON-LD 공통 정의", S_CODE, "", ""),
    ("scripts/contract/jdt_contract.py", "계약 규칙", S_CODE, "", ""),
    ("scripts/clean/utils.py", "정제 변환 함수", S_CODE, "", ""),
    ("scripts/clean/03_clean_foodservice.py", "식품접객업 정제", S_CODE, "", ""),
    ("scripts/filter/filter_gunsan.py", "군산 필터", S_CODE, "", ""),
]

FIELDS = ["path", "role", "snapshot", "pipeline", "independence", "exists", "kind", "bytes", "rows_or_items",
          "sha256", "modified_local", "git_state", "git_last_commit", "note"]


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip(), r.returncode


def count_rows(p: Path):
    s = p.suffix.lower()
    try:
        if s == ".csv":
            with open(p, "rb") as f:
                n = sum(1 for _ in f)
            import csv as _csv
            with open(p, encoding="utf-8-sig", newline="") as f:
                rows = sum(1 for _ in _csv.reader(f)) - 1
            return f"{rows} rows" + ("" if rows == n - 1 else f" ({n} physical lines)")
        if s in (".json", ".jsonld"):
            if p.stat().st_size > 60_000_000:
                return ""
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, list):
                return f"{len(d)} items"
            for k in ("items", "@graph", "inputs"):
                if isinstance(d, dict) and isinstance(d.get(k), list):
                    return f"{len(d[k])} {k}"
            return "object"
        if s == ".xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            return "; ".join(f"{ws.title}:{ws.max_row}" for ws in wb.worksheets)
        if s in (".md", ".py", ".ttl"):
            with open(p, "rb") as f:
                return f"{sum(1 for _ in f)} lines"
    except Exception as e:  # noqa: BLE001
        return f"count error: {type(e).__name__}"
    return ""


def main():
    ck = Checks("audit_inventory")
    rows, missing = [], []
    for path, role, snap, pipe, indep in INV:
        p = ROOT / path
        row = {"path": path, "role": role, "snapshot": snap, "pipeline": pipe, "independence": indep}
        if not p.exists():
            row.update(exists="NOT FOUND", kind="", bytes="", rows_or_items="", sha256="", modified_local="",
                       git_state="", git_last_commit="")
            missing.append(path)
            rows.append(row)
            continue
        if p.is_dir():
            files = sorted(x for x in p.rglob("*") if x.is_file())
            import hashlib
            h = hashlib.sha256()
            for x in files:
                h.update(x.name.encode() + b"\0" + sha256(x).encode() + b"\n")
            row.update(exists="Y", kind="dir", bytes=sum(x.stat().st_size for x in files),
                       rows_or_items=f"{len(files)} files", sha256="dir:" + h.hexdigest())
        else:
            row.update(exists="Y", kind="file", bytes=p.stat().st_size, rows_or_items=count_rows(p), sha256=sha256(p))
        row["modified_local"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))
        tracked, _ = git("ls-files", "--", path)
        ignored, rc = git("check-ignore", "-q", "--", path)
        row["git_state"] = "tracked" if tracked else ("ignored" if rc == 0 else "untracked")
        if tracked:
            last, _ = git("log", "-1", "--format=%h %ad", "--date=short", "--", path)
            row["git_last_commit"] = last
            diff, _ = git("status", "--porcelain", "--", path)
            if diff:
                row["note"] = "작업 사본이 커밋과 다름: " + diff[:2]
        rows.append(row)
    write_csv(EVID / "file_manifest.csv", rows, FIELDS)
    found = sum(1 for r in rows if r["exists"] == "Y")
    ck.add("INV-01", "인벤토리 대상 파일 존재", "PASS" if not missing else "PARTIAL", len(rows), f"{found} 있음 · {len(missing)} NOT FOUND",
           evidence="evidence/file_manifest.csv", note="; ".join(missing))

    # 루트 사본과 data/ 판 비교
    by = {r["path"]: r for r in rows}
    for a, b in (("parking_gunsan_normalized.csv", "data/normalized/parking_gunsan_normalized.csv"),
                 ("국토교통부_전국 법정동_20260630.csv", "data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv")):
        if by[a]["exists"] == "Y" and by[b]["exists"] == "Y":
            same = by[a]["sha256"] == by[b]["sha256"]
            ck.add("INV-02", f"루트 사본 {a} = {b}", "PASS" if same else "INFO", 1, "같은 바이트" if same else "다른 바이트",
                   evidence="evidence/file_manifest.csv",
                   note="" if same else "생성기는 data/ 판만 읽는다(manifest inputs). 루트 사본은 그래프에 쓰이지 않음")

    # 생성 manifest의 입력·출력 해시 = 현재 파일?
    m = json.loads((ROOT / "data/jsonld/manifest.json").read_text(encoding="utf-8"))
    hrows, bad = [], []
    for kind in ("inputs", "outputs"):
        for e in m[kind]:
            p = ROOT / e["path"]
            cur = sha256(p) if p.exists() else "NOT FOUND"
            ok = cur == e["sha256"]
            hrows.append({"kind": kind, "path": e["path"], "manifest_sha256": e["sha256"], "current_sha256": cur,
                          "match": "Y" if ok else "N"})
            if not ok:
                bad.append(e["path"])
    write_csv(EVID / "generator_manifest_hash_check.csv", hrows, ["kind", "path", "manifest_sha256", "current_sha256", "match"])
    ck.add("INV-03", "생성 manifest의 입력·출력 해시 = 현재 파일", "PASS" if not bad else "FAIL", len(hrows),
           f"{len(hrows) - len(bad)}/{len(hrows)} 일치", f"{len(hrows)}/{len(hrows)}",
           "evidence/generator_manifest_hash_check.csv", "; ".join(bad[:10]))
    ck.add("INV-04", "생성 manifest 트리플 수", "INFO", "", m.get("triples"), evidence="data/jsonld/manifest.json")
    head, _ = git("rev-parse", "--short", "HEAD")
    ck.add("INV-05", "감사 시점 저장소 HEAD", "INFO", "", head, note="감사는 작업 사본을 읽는다(미추적 파일 포함 여부는 file_manifest git_state)")
    ck.save({"head": head})


if __name__ == "__main__":
    main()
