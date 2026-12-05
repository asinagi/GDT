"""서비스 화면 단위 시험(vitest)의 재현성: 체인과 같은 방식(subprocess, shell)으로 여러 번 돌려 종료 코드를 모은다.

1차 수정 때 체인 안에서 출력 없이 한 번 실패(종료 코드 4294963248)한 일이 있어 반복 실행으로 확인한다.
실행(저장소 루트): py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/repeat_web_unit.py [횟수=10]
출력: checks/web_unit_repeat.json
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    runs = []
    for i in range(n):
        t = time.time()
        p = subprocess.run(["npx", "vitest", "run"], cwd=ROOT / "web", capture_output=True, text=True, encoding="utf-8", errors="replace", shell=True)
        out = re.sub(r"\x1b\[[0-9;]*m", "", (p.stdout or "") + (p.stderr or ""))
        m = re.search(r"Tests\s+(.*)", out)
        runs.append({"run": i + 1, "returncode": p.returncode, "seconds": round(time.time() - t, 1), "tests": m.group(1).strip() if m else "", "output_chars": len(out)})
        print(runs[-1], flush=True)
    bad = [r for r in runs if r["returncode"] != 0]
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "runs": runs, "failed": len(bad), "status": "PASS" if not bad else "FAIL"}
    (OUT / "checks/web_unit_repeat.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"반복 {n}회 · 실패 {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
