"""GDT 최종 정합성 확정(2026-12-05 4차): 전체 재생성·검증을 순서대로 돌리고 결과를 한 표로 남긴다(1~3차 실행기를 이어받아 단계를 더했다).

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/run_all_checks.py [--skip-generate] [--skip-web] [--only=단계,단계]
  --only=a,b       적은 단계만 다시 돌려 기존 결과 파일의 그 단계를 바꾼다. 이전 결과는 previous_attempts에 남긴다
  --skip-generate  그래프를 다시 만들지 않고 현재 파일로 검증만 한다
  --skip-web       web/ (npm) 단계를 건너뛴다
출력: checks/run_all_checks.json · checks/run_all_checks.md
종료 코드: 실패한 단계가 있으면 1. 건너뛴 단계는 SKIPPED로 적고 성공으로 세지 않는다.

단계 판정(4차에서 엄격하게 바꿈): 종료 코드 0만으로 PASS라 하지 않는다. 종료 코드가 0이어도 출력에
  ‘합계’의 FAIL 수 > 0 · ‘FAIL’로 시작하는 검사 줄 · unittest ‘FAILED’ · ‘n/m PASS’에서 n≠m · SHACL 위반 > 0 또는 conforms false
  · 전수 대조의 ‘그래프에만/기대에만’ > 0 이 있으면 FAIL이다. 3차까지의 실행기는 종료 코드만 봤고, 재감사 스크립트 일부는 내부 FAIL이 있어도 0으로 끝났다.
각 단계의 전체 출력은 _cache/step_logs/<단계>.log에 남긴다(Git 제외, 경로·사용자명 포함 가능).

순서가 중요하다: 정제 검증 → 계약 검사 → 그래프 → 저장소 검증 → 재감사(원천·어휘표) → 뷰어 재빌드(재감사 결과를 읽음) → 뷰어 검증 → 재감사 전체 → 전수 대조
→ 회차 독립 검사(3차 확정 커밋 기준) → 누적 검증(1차 수정 전 커밋 기준) → 교차 검사 → 별도 작성자 원천 대조 → 결정성.
정제(scripts/clean/run_all.py)와 계약 재생성(materialize_contract.py)은 이 실행기가 돌리지 않는다. 그 산출물은 커밋되어 있어야 한다(스킬 jdt-p4-clean 절차).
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
R = "reports/gdt-final-integrity-2026-12-05"
V4 = "reports/gdt-visualization-redesign-2026-12-04"
V3 = "reports/gdt-rdf-visualization-2026-12-03"

STEPS = [
    ("clean_validate", "정제 검증(V01~V21, V05b 포함)", PY + ["-I", "scripts/clean/09_validate.py"], ROOT, r"(합계: .*)"),
    ("contract_materialization", "계약 산출물 검사(M01~M18)", PY + ["-I", "scripts/contract/check_materialization.py"], ROOT, r"(합계: .*)"),
    ("contract_check", "계약 검사", PY + ["-I", "scripts/contract/check_contract.py"], ROOT, r"(합계: .*)"),
    ("xml_build", "계약 → XML 재생성(S3-A, 계약 해시 기록)", PY + ["-I", "scripts/xml/build_xml.py"], ROOT, None),
    ("xml_transform", "XML → CSV·HTML 변환(S3-A)", PY + ["-I", "scripts/xml/transform_xml.py"], ROOT, None),
    ("xml_check", "XML 구조·의미 검사(DTD·XSD·되읽기·계약 왕복)", PY + ["-I", "scripts/xml/check_xml.py"], ROOT, r"(합계: .*)"),
    ("generate", "그래프 재생성(RDF·JSON-LD·manifest)", PY + ["scripts/jsonld/mapping_graph.py"], ROOT, r"RDF ([\d,]+) triples"),
    ("validate_mapping", "저장소 검증기(원천 ↔ 그래프 불변식)", PY + ["scripts/jsonld/validate_mapping.py"], ROOT, r'"errors": (\[[^\]]*\])'),
    ("runtime_tests", "런타임 단위 시험", PY + ["scripts/jsonld/test_mapping_runtime.py"], ROOT, r"(Ran \d+ tests?)"),
    ("check_jsonld", "JSON-LD 구조 검사", PY + ["scripts/jsonld/check_jsonld.py"], ROOT, None),
    ("shacl", "SHACL 형상 검증(전체 그래프)", PY + ["scripts/jsonld/validate_shacl.py"], ROOT, r'("conforms": \w+).*?("violations": \d+).*?("warnings": \d+)'),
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
    ("round4", "회차 독립 검사(3차 확정 커밋 0907779 대비 차이·의미 분류표·연결 재집계·축제·우편번호·행정구역·형상)", PY + [f"{R}/scripts/round4_checks.py"], ROOT, r"(합계: .*)"),
    ("verify_cumulative", "누적 독립 검증(1차 수정 전 그래프 기준)", PY + [f"{R}/scripts/verify_cumulative.py"], ROOT, r"(합계: .*)"),
    ("independent_raw", "별도 작성자의 원천 → 그래프 대조(생성기·정제·계약을 읽지 않음)", PY + [f"{R}/independent_audit/independent_raw_audit.py"], ROOT, r"(wrote .*)"),
    ("crosscheck", "검증기 교차 검사(직접 작성 판독기·결함 주입 10종·분리 형상 음성 시험)", PY + [f"{R}/scripts/independent_crosscheck.py"], ROOT, r"(합계: .*)"),
    ("determinism", "생성기 결정성(조건을 바꾼 2회 빌드 = 저장소 산출물)", PY + [f"{R}/scripts/check_determinism.py"], ROOT, r"(결정성: .*)"),
]


def strict_failure(out: str, key: str = "") -> str:
    """종료 코드와 별개로, 출력이 스스로 밝힌 실패를 찾는다. 없으면 빈 문자열.
    전수 대조의 ‘그래프에만/기대에만’ 규칙은 전수 대조 단계에만 쓴다. 교차 검사는 결함을 일부러 넣고 그 차이를 ‘→ 잡음’으로 출력하므로
    그 줄은 실패가 아니다(교차 검사 자신의 합계·FAIL 줄은 그대로 본다)."""
    why = []
    for m in re.finditer(r"['\"]FAIL['\"]\s*:\s*(\d+)", out):
        if int(m.group(1)) > 0:
            why.append(f"합계 FAIL {m.group(1)}")
    for m in re.finditer(r"합계[^\n]*?\bFAIL (\d+)", out):
        if int(m.group(1)) > 0:
            why.append(f"합계 FAIL {m.group(1)}")
    lines = [ln.strip() for ln in out.splitlines() if re.match(r"^\s*FAIL\b", ln)]
    if lines:
        why.append(f"FAIL 줄 {len(lines)}: {lines[0][:80]}")
    if re.search(r"^FAILED \(", out, re.M):
        why.append("unittest FAILED")
    for m in re.finditer(r"(\d+)/(\d+) PASS", out):
        if m.group(1) != m.group(2):
            why.append(f"{m.group(0)}")
    if re.search(r'"conforms":\s*false', out) or any(int(v) > 0 for v in re.findall(r'"violations":\s*(\d+)', out)):
        why.append("SHACL 위반")
    for m in re.finditer(r"그래프에만 (\d+) · 기대에만 (\d+)", out if key in ("", "full_population") else ""):
        if m.group(1) != "0" or m.group(2) != "0":
            why.append(m.group(0))
    return "; ".join(dict.fromkeys(why))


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
        logd = OUT / "_cache" / "step_logs"
        logd.mkdir(parents=True, exist_ok=True)
        (logd / f"{key}.log").write_text(out, encoding="utf-8")
        sf = strict_failure(out, key)
        st = "PASS" if p.returncode == 0 and not sf else "FAIL"
        res.append({"step": key, "title": title, "status": st, "returncode": p.returncode, "command": shown, "cwd": "." if cwd == ROOT else cwd.relative_to(ROOT).as_posix(),
                    "seconds": round(time.time() - t, 1), "summary": summ, "output_says_fail": sf})
        if key in prev:
            old = prev[key]
            res[-1]["previous_attempts"] = old.get("previous_attempts", []) + [{"status": old["status"], "returncode": old.get("returncode"), "summary": old["summary"]}]
        print(f"{st:<7} {title} — {summ} ({res[-1]['seconds']}s)", flush=True)
    tot = {s: sum(1 for r in res if r["status"] == s) for s in ("PASS", "FAIL", "SKIPPED")}
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "seconds": round(time.time() - t0, 1) if not only else round(sum(r["seconds"] for r in res), 1), "totals": tot, "steps": res,
           "partial_rerun": sorted(only) if only else []}
    (CHECKS / "run_all_checks.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = ["# 최종 실행 결과 (자동 생성)", "", f"- 실행: `py -3.12 -X utf8 {R}/scripts/run_all_checks.py` · {doc['generated']} · {doc['seconds']}초",
             f"- 단계: PASS {tot['PASS']} · FAIL {tot['FAIL']} · SKIPPED {tot['SKIPPED']} (건너뛴 단계는 성공으로 세지 않는다)",
             "- 판정: 종료 코드 0이고 출력에 실패 표시(합계 FAIL>0, FAIL 줄, unittest FAILED, n/m PASS의 n≠m, SHACL 위반, 전수 대조 차이)가 없을 때만 PASS", "",
             "| 단계 | 결과 | 요약 | 초 | 명령 |", "|---|---|---|---|---|"]
    for r in res:
        summ = " ".join(str(r["summary"]).replace("|", "/").split())[:260]
        if r.get("output_says_fail"):
            summ += f" — 출력의 실패 표시: {r['output_says_fail']}"
        if r.get("previous_attempts"):
            summ += " — 다시 실행함. 앞선 시도: " + ", ".join(f"{a['status']}(종료 코드 {a['returncode']})" for a in r["previous_attempts"])
        lines.append(f"| {r['title']} | **{r['status']}** | {summ} | {r['seconds']} | `{r['command']}`" + (f" (작업 폴더 {r['cwd']})" if r.get("cwd", ".") != "." else "") + " |")
    (CHECKS / "run_all_checks.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("단계 합계:", tot, f"· {doc['seconds']}초")
    return 1 if tot["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
