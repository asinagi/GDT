"""생성기 결정성 검사: 조건을 바꿔 두 번 임시 폴더에 빌드하고 저장소의 현재 산출물과 바이트 단위로 비교한다.

바꾸는 조건: PYTHONHASHSEED(1 / 987654), 작업 폴더(저장소 루트 / 임시 폴더), TZ·LC_ALL·LANG(기본 / UTC·C).
실행(저장소 루트): py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/check_determinism.py
출력: checks/determinism.json · 종료 코드: 다른 파일이 있으면 1. 저장소 파일은 쓰지 않는다(--out-root 임시 폴더).
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
GEN = ROOT / "scripts/jsonld/mapping_graph.py"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(tag, env_extra, cwd):
    d = Path(tempfile.mkdtemp(prefix=f"gdt_det_{tag}_"))
    env = {**os.environ, **env_extra}
    t = time.time()
    p = subprocess.run([sys.executable, "-X", "utf8", str(GEN), "--out-root", str(d)], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    files = {f.relative_to(d).as_posix(): sha(f) for f in sorted(d.rglob("*")) if f.is_file()}
    return {"tag": tag, "returncode": p.returncode, "seconds": round(time.time() - t, 1), "conditions": {**env_extra, "cwd": "저장소 루트" if cwd == ROOT else "임시 폴더"}, "files": files,
            "tail": (p.stdout + p.stderr).strip().splitlines()[-1:] if p.returncode else []}


def main():
    a = build("a", {"PYTHONHASHSEED": "1"}, ROOT)
    b = build("b", {"PYTHONHASHSEED": "987654", "TZ": "UTC", "LC_ALL": "C", "LANG": "C"}, Path(tempfile.gettempdir()))
    names = sorted(set(a["files"]) | set(b["files"]))
    rows = []
    for n in names:
        repo = ROOT / n
        rows.append({"file": n, "build_a": a["files"].get(n, ""), "build_b": b["files"].get(n, ""), "repository": sha(repo) if repo.exists() else "(없음)"})
    for r in rows:
        r["a_equals_b"] = r["build_a"] == r["build_b"]
        r["equals_repository"] = r["build_a"] == r["repository"]
    ok = a["returncode"] == b["returncode"] == 0 and bool(rows) and all(r["a_equals_b"] and r["equals_repository"] for r in rows)
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "status": "PASS" if ok else "FAIL", "builds": [{k: v for k, v in x.items() if k != "files"} for x in (a, b)], "files": rows}
    (OUT / "checks").mkdir(exist_ok=True)
    (OUT / "checks/determinism.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(f"  {'같음' if r['a_equals_b'] and r['equals_repository'] else '다름'}  {r['file']}  a=b {r['a_equals_b']} · 저장소와 같음 {r['equals_repository']}")
    print(f"결정성: {doc['status']} · 파일 {len(rows)}개 · 빌드 {a['seconds']}초 + {b['seconds']}초")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
