"""파일 보존 사고 조사: 2차 작업 중 브라우저 시험이 덮어썼다가 HEAD로 되돌린 추적 파일 39개와 다시 설치한 web/node_modules.

읽기 전용이다. 저장소의 어떤 파일도 바꾸지 않는다.
실행(저장소 루트): py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/preservation_audit.py
출력: evidence/preservation_39_files.csv · checks/preservation_audit.json
"""
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
P2 = ROOT / "reports/gdt-continuous-integrity-fix-2026-12-04"
P1 = ROOT / "reports/gdt-rdf-remediation-2026-12-04"


def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=false", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout


def status_paths(text):
    return {line[3:].strip().strip('"') for line in text.splitlines() if len(line) > 3}


def main():
    files = [f for f in git("ls-files", "docs/ui_design/review/ui_v0").splitlines() if f] + ["logs/ui_v0/ui_data_check.csv"]
    head_blob = {}
    for line in git("ls-tree", "-r", "HEAD", "--", "docs/ui_design/review/ui_v0", "logs/ui_v0/ui_data_check.csv").splitlines():
        meta, path = line.split("\t", 1)
        head_blob[path.strip('"')] = meta.split()[2]
    now_status = status_paths(git("status", "--porcelain", "-uall"))
    snaps = {
        "p2_start_status": P2 / "_start_snapshot/git_status_porcelain.txt",
        "this_round_start_status": OUT / "_start_snapshot/git_status_porcelain.txt",
    }
    snap_paths = {k: (status_paths(p.read_text(encoding="utf-8")) if p.exists() else None) for k, p in snaps.items()}
    # 1차 수정이 끝날 때 적은 '저장소에서 바뀐 파일' 목록
    p1_changed = None
    man = P1 / "evidence/sha256_manifest.csv"
    if man.exists():
        with open(man, encoding="utf-8-sig", newline="") as f:
            p1_changed = {r["path"] for r in csv.DictReader(f) if r["scope"].startswith("저장소")}
    rows = []
    for f in files:
        p = ROOT / f
        work = git("hash-object", "--", f).strip() if p.exists() else ""
        rows.append({
            "path": f, "exists": "Y" if p.exists() else "N", "head_blob": head_blob.get(f, ""), "worktree_blob": work,
            "same_as_head": "Y" if work and work == head_blob.get(f) else "N",
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "",
            "modified_now": "Y" if f in now_status else "N",
            "listed_modified_at_p2_start": "" if snap_paths["p2_start_status"] is None else ("Y" if f in snap_paths["p2_start_status"] else "N"),
            "listed_changed_at_p1_end": "" if p1_changed is None else ("Y" if f in p1_changed else "N"),
            "last_commit": git("log", "-1", "--format=%h %ad", "--date=short", "--", f).strip(),
            "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime)) if p.exists() else "",
        })
    (OUT / "evidence").mkdir(exist_ok=True)
    with open(OUT / "evidence/preservation_39_files.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    untracked_there = sorted(x for x in now_status if x.startswith(("docs/ui_design/review/ui_v0/", "logs/ui_v0/")))
    # node_modules: 잠금 파일과 설치 상태
    lock_status = git("status", "--porcelain", "--", "web/package-lock.json", "web/package.json").strip()
    npm = subprocess.run("npm ls --all --json", cwd=ROOT / "web", capture_output=True, text=True, encoding="utf-8", errors="replace", shell=True)
    try:
        tree = json.loads(npm.stdout)
        problems = tree.get("problems", [])
    except Exception:
        tree, problems = {}, ["npm ls 출력을 읽지 못함"]
    lock = json.loads((ROOT / "web/package-lock.json").read_text(encoding="utf-8"))
    locked = {k[len("node_modules/"):]: v.get("version") for k, v in lock.get("packages", {}).items() if k.startswith("node_modules/")}
    installed, diff = {}, []
    for name, ver in locked.items():
        pj = ROOT / "web/node_modules" / name / "package.json"
        if pj.exists():
            installed[name] = json.loads(pj.read_text(encoding="utf-8")).get("version")
            if installed[name] != ver:
                diff.append(f"{name}: 잠금 {ver} · 설치 {installed[name]}")
    # 잠금 파일에 있지만 이 운영체제용이 아니어서 설치되지 않는 선택 패키지는 '없음'이 정상이다
    absent = sorted(n for n in locked if n not in installed)
    absent_required = [n for n in absent if not lock["packages"]["node_modules/" + n].get("optional")]
    doc = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "files_checked": len(rows),
        "same_as_head": sum(r["same_as_head"] == "Y" for r in rows),
        "modified_now": sum(r["modified_now"] == "Y" for r in rows),
        "listed_modified_at_p2_start": sum(r["listed_modified_at_p2_start"] == "Y" for r in rows),
        "listed_changed_at_p1_end": sum(r["listed_changed_at_p1_end"] == "Y" for r in rows),
        "p2_start_status_lines": None if snap_paths["p2_start_status"] is None else len(snap_paths["p2_start_status"]),
        "untracked_files_in_those_folders_now": untracked_there,
        "node_modules": {"lockfile_or_package_json_modified": lock_status or "변경 없음", "npm_ls_problems": problems, "locked_packages": len(locked),
                         "installed_matching_lock": sum(1 for n in installed if installed[n] == locked[n]), "version_differences": diff,
                         "locked_but_not_installed": len(absent), "of_which_not_optional": absent_required},
    }
    (OUT / "checks").mkdir(exist_ok=True)
    (OUT / "checks/preservation_audit.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
