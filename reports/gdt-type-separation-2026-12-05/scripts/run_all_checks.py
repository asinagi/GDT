"""2차 점검 수정 뒤 전체 재생성·검증을 순서대로 돌리고 결과를 한 표로 남긴다(1차 run_all_checks.py를 이어받아 단계를 더했다).

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/run_all_checks.py [--skip-generate] [--skip-web] [--only=단계,단계]
  --only=a,b       적은 단계만 다시 돌려 기존 결과 파일의 그 단계를 바꾼다. 이전 결과는 previous_attempts에 남긴다
  --skip-generate  그래프를 다시 만들지 않고 현재 파일로 검증만 한다
  --skip-web       web/ (npm) 단계를 건너뛴다
출력: checks/run_all_checks.json · checks/run_all_checks.md
종료 코드: 실패한 단계가 있으면 1. 건너뛴 단계는 SKIPPED로 적고 성공으로 세지 않는다.

순서가 중요하다: 그래프 → 저장소 검증 → 재감사(원천·어휘표) → 뷰어 재빌드(재감사 결과를 읽음) → 뷰어 검증 → 재감사 전체 → 전수 대조 → 2차 독립 검사 → 누적 검증 → 결정성.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
CHECKS = OUT / "checks"
PY = [sys.executable, "-X", "utf8"]
R = "reports/gdt-type-separation-2026-12-05"
V4 = "reports/gdt-visualization-redesign-2026-12-04"
V3 = "reports/gdt-rdf-visualization-2026-12-03"

STEPS = [
    ("generate", "그래프 재생성(RDF·JSON-LD·manifest)", PY + ["scripts/jsonld/mapping_graph.py"], ROOT, r"RDF ([\d,]+) triples"),
    ("validate_mapping", "저장소 검증기(원천 ↔ 그래프 불변식)", PY + ["scripts/jsonld/validate_mapping.py"], ROOT, r'"errors": (\[[^\]]*\])'),
    ("runtime_tests", "런타임 단위 시험", PY + ["scripts/jsonld/test_mapping_runtime.py"], ROOT, r"(Ran \d+ tests?)"),
    ("check_jsonld", "JSON-LD 구조 검사", PY + ["scripts/jsonld/check_jsonld.py"], ROOT, None),
    ("shacl", "SHACL 형상 검증(전체 그래프)", PY + ["scripts/jsonld/validate_shacl.py"], ROOT, r'("conforms": \w+).*?("violations": \d+).*?("warnings": \d+)'),
    ("clean_validate", "정제 검증(V1~)", PY + ["scripts/clean/09_validate.py"], ROOT, None),
    ("reaudit_sources", "재감사: 원천 → 정제 → RDF 값 대조", PY + [f"{R}/reaudit/scripts/audit_source_values.py"], ROOT, None),
    ("reaudit_mapping", "재감사: 어휘표 79행 ↔ RDF", PY + [f"{R}/reaudit/scripts/audit_mapping.py"], ROOT, None),
    ("viewer1203_build", "12-03 뷰어 데이터 재빌드", [sys.executable, "-I", "-X", "utf8", f"{V3}/visualization/tools/build_viz_data.py"], ROOT, r"(완료 .*)"),
    ("viewer1203_data", "12-03 뷰어 데이터 일치 검사", [sys.executable, "-I", "-X", "utf8", f"{V3}/tests/test_data_consistency.py"], ROOT, r"(합계 .*)"),
    ("viewer1203_ui", "12-03 뷰어 브라우저 검사", [sys.executable, "-I", "-X", "utf8", f"{V3}/tests/test_ui_playwright.py"], ROOT, r"(합계 .*)"),
    ("viewer1204_build", "12-04 뷰어 데이터 재빌드", PY + [f"{V4}/data/build_redesign_data.py"], ROOT, r"(완료 .*)"),
    ("viewer1204_verify", "12-04 뷰어 수치 독립 재계산", PY + [f"{V4}/data/verify_redesign_data.py"], ROOT, r"(\d+/\d+ PASS[^\n→]*)"),
    ("viewer1204_ui", "12-04 뷰어 브라우저 과업", PY + [f"{V4}/tests/test_viewer_tasks.py"], ROOT, r"(\d+/\d+ PASS[^\n]*)"),
    ("web_data", "서비스 화면 데이터 재생성(npm run data)", ["npm", "run", "data"], ROOT / "web", None),
    ("web_unit", "서비스 화면 단위 시험(vitest)", ["npx", "vitest", "run"], ROOT / "web", r"(Tests\s+.*)"),
    ("web_types", "서비스 화면 타입 검사", ["npm", "run", "typecheck"], ROOT / "web", None),
    ("reaudit_all", "재감사 전체(8개 스크립트 + 회귀 시험)", PY + [f"{R}/reaudit/scripts/run_all.py"], ROOT, r"(합계: .*)"),
    ("full_population", "전수 대조: 입력 파일에서 다시 만든 기대 트리플 = 그래프 트리플", PY + [f"{R}/scripts/full_population_check.py"], ROOT, r"(그래프 [\d,]+ · 기대 [\d,]+ · 일치 [\d,]+ · 그래프에만 \d+ · 기대에만 \d+)"),
    ("round3", "회차 독립 검사(차이 분류·의미 분류표·연결 재집계·축제·우편번호·형상)", PY + [f"{R}/scripts/round3_checks.py"], ROOT, r"(합계: .*)"),
    ("verify_cumulative", "누적 독립 검증(1차 수정 전 그래프 기준)", PY + [f"{R}/scripts/verify_cumulative.py"], ROOT, r"(합계: .*)"),
    ("crosscheck", "검증기 교차 검사(직접 작성 판독기·결함 주입 10종·분리 형상 음성 시험)", PY + [f"{R}/scripts/independent_crosscheck.py"], ROOT, r"(합계: .*)"),
    ("determinism", "생성기 결정성(조건을 바꾼 2회 빌드 = 저장소 산출물)", PY + [f"{R}/scripts/check_determinism.py"], ROOT, r"(결정성: .*)"),
]


def main() -> int:
    skip = set()
    if "--skip-generate" in sys.argv:
        skip.add("generate")
    if "--skip-web" in sys.argv or not shutil.which("npm"):
        skip |= {"web_data", "web_unit", "web_types"}
    CHECKS.mkdir(exist_ok=True)
    only = next((set(a.split("=", 1)[1].split(",")) for a in sys.argv if a.startswith("--only=")), None)
    prev = {}
    if only:
        prev = {r["step"]: r for r in json.loads((CHECKS / "run_all_checks.json").read_text(encoding="utf-8"))["steps"]}
    res, t0 = [], time.time()
    for key, title, cmd, cwd, pat in STEPS:
        if only and key not in only:
            res.append(prev[key])
            continue
        shown = " ".join(("py -3.12" if c == sys.executable else c) for c in cmd)
        if key in skip:
            res.append({"step": key, "title": title, "status": "SKIPPED", "command": shown, "seconds": 0, "summary": "건너뜀(옵션 또는 npm 없음)"})
            print(f"SKIPPED {title}", flush=True)
            continue
        t = time.time()
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(cmd[0] in ("npm", "npx")))
        out = (p.stdout or "") + (p.stderr or "")
        m = re.search(pat, out, re.S) if pat else None
        summ = " ".join(x for x in m.groups() if x) if m else (out.strip().splitlines()[-1][:200] if out.strip() else "")
        summ = re.sub(r"\x1b\[[0-9;]*m", "", summ)
        summ = re.sub(r"[A-Za-z]:\\[^\s\"']+", "(경로 생략)", summ)
        st = "PASS" if p.returncode == 0 else "FAIL"
        res.append({"step": key, "title": title, "status": st, "returncode": p.returncode, "command": shown, "cwd": "." if cwd == ROOT else cwd.relative_to(ROOT).as_posix(),
                    "seconds": round(time.time() - t, 1), "summary": summ})
        if key in prev:
            old = prev[key]
            res[-1]["previous_attempts"] = old.get("previous_attempts", []) + [{"status": old["status"], "returncode": old.get("returncode"), "summary": old["summary"]}]
        print(f"{st:<7} {title} — {summ} ({res[-1]['seconds']}s)", flush=True)
    tot = {s: sum(1 for r in res if r["status"] == s) for s in ("PASS", "FAIL", "SKIPPED")}
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "seconds": round(time.time() - t0, 1) if not only else round(sum(r["seconds"] for r in res), 1), "totals": tot, "steps": res,
           "partial_rerun": sorted(only) if only else []}
    (CHECKS / "run_all_checks.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = ["# 최종 실행 결과 (자동 생성)", "", f"- 실행: `py -3.12 -X utf8 {R}/scripts/run_all_checks.py` · {doc['generated']} · {doc['seconds']}초",
             f"- 단계: PASS {tot['PASS']} · FAIL {tot['FAIL']} · SKIPPED {tot['SKIPPED']} (건너뛴 단계는 성공으로 세지 않는다)", "",
             "| 단계 | 결과 | 요약 | 초 | 명령 |", "|---|---|---|---|---|"]
    for r in res:
        summ = " ".join(str(r["summary"]).replace("|", "/").split())[:260]
        if r.get("previous_attempts"):
            summ += " — 다시 실행함. 앞선 시도: " + ", ".join(f"{a['status']}(종료 코드 {a['returncode']})" for a in r["previous_attempts"])
        lines.append(f"| {r['title']} | **{r['status']}** | {summ} | {r['seconds']} | `{r['command']}`" + (f" (작업 폴더 {r['cwd']})" if r.get("cwd", ".") != "." else "") + " |")
    (CHECKS / "run_all_checks.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("단계 합계:", tot, f"· {doc['seconds']}초")
    return 1 if tot["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
