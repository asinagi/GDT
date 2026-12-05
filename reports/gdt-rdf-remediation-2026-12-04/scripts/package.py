"""해시 목록을 쓰고 이 폴더를 ZIP으로 묶은 뒤, ZIP을 다시 열어 목록·무결성·해시·민감정보를 검사한다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/package.py
출력: evidence/sha256_manifest.csv · dist/gdt-rdf-remediation-2026-12-04.zip · dist/…zip.sha256 · checks/package_check.json·.md
종료 코드: 검사에 실패가 있으면 1.

ZIP에 넣지 않는 것: _baseline/(수정 전 사본, Git에서 꺼낼 수 있음) · _cache/ · __pycache__/ · dist/
"""
from __future__ import annotations

import csv
import getpass
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
NAME = OUT.name
DIST = OUT / "dist"
ZIP = DIST / f"{NAME}.zip"
EXCLUDE_DIRS = {"_baseline", "_cache", "__pycache__", "dist"}
SELF_OUTPUTS = {"evidence/sha256_manifest.csv", "checks/package_check.json", "checks/package_check.md"}
TEXT_EXT = {".md", ".csv", ".json", ".py", ".ttl", ".txt", ".cmd", ".sh", ".js", ".html", ".css"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def folder_files():
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and not (set(p.relative_to(OUT).parts[:-1]) & EXCLUDE_DIRS):
            yield p


def repo_changed():
    """이 작업으로 바뀌었거나 새로 생긴 저장소 파일(이 폴더 밖). 뷰어의 장소별 조각 파일은 폴더 단위로 센다."""
    out = subprocess.run(["git", "-c", "core.quotepath=false", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
    mine_untracked = ("data/rdf/shapes/", "scripts/jsonld/validate_shacl.py", "data/review/foodservice_scope_hold.csv", "logs/rdf_migration/shacl_report.",
                      "reports/gdt-visualization-redesign-2026-12-04/")
    files = []
    for line in out.splitlines():
        st, path = line[:2], line[3:].strip().strip('"')
        if path.startswith(f"reports/{NAME}/"):
            continue
        if st.strip() == "??" and not path.startswith(mine_untracked):
            continue  # 시작할 때 이미 있던 추적 안 된 파일(이 작업이 만든 것이 아님)
        files.append((st.strip(), path))
    return files


def main() -> int:
    DIST.mkdir(exist_ok=True)
    checks = []

    def check(cid, title, ok, measured):
        checks.append({"id": cid, "title": title, "status": "PASS" if ok else "FAIL", "measured": measured})
        print(f"  {'PASS' if ok else 'FAIL'} [{cid}] {title} — {measured}")

    # ── 1. 해시 목록 ──
    rows = []
    for p in folder_files():
        rel = p.relative_to(OUT).as_posix()
        if rel in SELF_OUTPUTS:
            continue
        rows.append({"scope": "이 폴더(ZIP에 포함)", "path": f"reports/{NAME}/{rel}", "bytes": p.stat().st_size, "sha256": sha256(p), "git_status": "새 파일"})
    shard = {}
    for st, path in repo_changed():
        p = ROOT / path
        if not p.is_file():
            continue
        if "/shards/" in path or "/data/places/" in path or "/_engine/" in path:
            d = path.rsplit("/", 1)[0] + "/"
            shard.setdefault(d, []).append(sha256(p))
            continue
        rows.append({"scope": "저장소(ZIP에 없음)", "path": path, "bytes": p.stat().st_size, "sha256": sha256(p), "git_status": {"M": "수정", "??": "새 파일"}.get(st, st)})
    for d, hs in sorted(shard.items()):
        rows.append({"scope": "저장소(ZIP에 없음)", "path": d + f"* ({len(hs)}개 파일)", "bytes": "", "sha256": hashlib.sha256("".join(sorted(hs)).encode()).hexdigest() + " (파일 해시를 정렬해 이은 값의 해시)", "git_status": "재생성"})
    with open(OUT / "evidence/sha256_manifest.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["scope", "path", "bytes", "sha256", "git_status"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"sha256_manifest.csv · {len(rows)}행")

    # ── 2. ZIP ──
    members = [p for p in folder_files() if p.relative_to(OUT).as_posix() not in {"checks/package_check.json", "checks/package_check.md"}]
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in members:
            z.write(p, f"{NAME}/{p.relative_to(OUT).as_posix()}")
    zsha = sha256(ZIP)
    (DIST / f"{NAME}.zip.sha256").write_text(f"{zsha}  {NAME}.zip\n", encoding="utf-8", newline="\n")

    # ── 3. 다시 열어 검사 ──
    with zipfile.ZipFile(ZIP) as z:
        bad = z.testzip()
        names = [i.filename for i in z.infolist()]
        check("ZIP-01", "ZIP 무결성(CRC)", bad is None, "손상 없음" if bad is None else f"손상: {bad}")
        check("ZIP-02", "ZIP 파일 수 = 넣으려던 파일 수", len(names) == len(members), f"{len(names)} / {len(members)}")
        mism = [n for n, p in zip(names, members) if hashlib.sha256(z.read(n)).hexdigest() != sha256(p)]
        check("ZIP-03", "ZIP 안의 파일 = 원본(SHA-256)", not mism, f"다른 파일 {len(mism)}")
        need = ["README.md", "00_baseline_manifest.json", "01_approved_design_decisions.md", "02_p0_p2_change_log.md", "03_after_metrics_and_validations.md",
                "04_rdf_semantic_and_shacl_report.md", "05_viewer_refresh_and_visual_qa.md", "06_DETAILED_HANDOFF_BEFORE_AFTER.md", "07_FINAL_TEAM_HANDOFF.md",
                "08_remaining_risks_and_rollback.md", "09_decision_exceptions.md", "evidence/baseline_metrics.csv", "evidence/baseline_handoff_inventory.csv",
                "evidence/before_after_comparison.csv", "evidence/mapping_workbook_changes.csv", "evidence/festival_assertions_removed.csv", "evidence/rdf_triple_delta.csv",
                "evidence/source_value_diffs.csv", "evidence/issue_resolution_register.csv", "evidence/final_verification_results.csv", "evidence/sha256_manifest.csv",
                "scripts/verify_after_remediation.py", "scripts/run_final_checks.py", "scripts/run_final_checks.cmd", "scripts/run_final_checks.sh"]
        missing = [n for n in need if f"{NAME}/{n}" not in names]
        check("ZIP-04", "요청서의 필수 파일이 모두 들어 있음", not missing, f"{len(need) - len(missing)}/{len(need)}" + (f" · 없음 {missing}" if missing else ""))
        shots = [n for n in names if "/screenshots/" in n]
        check("ZIP-05", "캡처(before·after)", any("/before/" in n for n in shots) and any("/after/" in n for n in shots),
              f"before {sum('/before/' in n for n in shots)} · after {sum('/after/' in n for n in shots)}")
        check("ZIP-06", "제외 폴더가 들어가지 않음", not [n for n in names if set(n.split("/")) & EXCLUDE_DIRS], "없음")

        # ── 4. 민감정보 ──
        user = getpass.getuser()
        home = str(Path.home())
        pats = {
            "로컬 사용자명": re.compile(re.escape(user), re.I),
            "홈 폴더 경로": re.compile(re.escape(home).replace(r"\\", r"[\\/]+"), re.I),
            "드라이브 절대경로": re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/](?:Users|JDT|Windows|Program)", re.I),
            "유닉스 홈 경로": re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+/"),
            "이메일 주소": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}(?:\.[A-Za-z]{2,})?"),
            "API 키·토큰": re.compile(r"(?i)(?:service_?key|api_?key|secret|token|password)\s*[=:]\s*['\"]?[A-Za-z0-9%+/=_-]{16,}"),
            "전화번호": re.compile(r"(?<!\d)0\d{1,2}-\d{3,4}-\d{4}(?!\d)"),
        }
        allow_email = {"noreply@anthropic.com"}
        # 그래프에 공개 사실로 들어 있는 TourAPI 관광지 대표 전화(schema:telephone)는 개인정보가 아니다 — 그 번호만 허용한다
        public_tel = set()
        for line in open(ROOT / "data/rdf/gdt.ttl", encoding="utf-8"):
            if "schema:telephone" in line:
                public_tel |= set(pats["전화번호"].findall(line))
        hits, scanned, public_tel_files = [], 0, set()
        for n in names:
            ext = Path(n).suffix.lower()
            raw = z.read(n)
            if n.endswith(".csv.gz"):
                raw = gzip.decompress(raw)
            elif ext not in TEXT_EXT:
                continue
            scanned += 1
            text = raw.decode("utf-8", errors="replace")
            for label, pat in pats.items():
                for m in pat.finditer(text):
                    if label == "이메일 주소" and (m.group(0) in allow_email or re.search(r"@[A-Z]\.", m.group(0))):
                        continue  # kogdt:술어@C.pet.type 같은 그래프 경로 표기는 이메일이 아니다
                    if label == "전화번호" and m.group(0) in public_tel:
                        public_tel_files.add(n)
                        continue
                    hits.append({"file": n, "kind": label, "sample": text[max(0, m.start() - 30):m.end() + 30].replace("\n", " ")})
                    break
        by_kind = {}
        for h in hits:
            by_kind[h["kind"]] = by_kind.get(h["kind"], 0) + 1
        check("PII-01", "ZIP 안 글 파일에 사용자명·개인 경로·이메일·키·전화번호 없음", not hits, f"글 파일 {scanned}개 검사 · 걸린 파일 {len(hits)}" + (f" {by_kind}" if hits else ""))
        # 식품접객업 대표자명·전화 컬럼의 값이 나가지 않았는지: 원천에서 값을 읽어 ZIP 글에 있는지 찾는다
        raw_fs = ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv"
        leaked, n_names = [], 0
        if raw_fs.exists():
            with open(raw_fs, encoding="utf-8-sig", newline="") as f:
                rd = csv.DictReader(f)
                cols = [c for c in (rd.fieldnames or []) if c in ("PRSDNT_NM", "TELNO")]
                vals = set()
                for r in rd:
                    for c in cols:
                        v = (r.get(c) or "").strip()
                        if (c == "TELNO" and len(re.sub(r"\D", "", v)) >= 9) or (c == "PRSDNT_NM" and len(v) >= 3):
                            vals.add(v)
            n_names = len(vals)
            blob = []
            for n in names:
                if n.endswith(".csv.gz"):
                    blob.append(gzip.decompress(z.read(n)).decode("utf-8", errors="replace"))
                elif Path(n).suffix.lower() in TEXT_EXT:
                    blob.append(z.read(n).decode("utf-8", errors="replace"))
            big = "\n".join(blob)
            tokens = set(re.findall(r"[가-힣]{3,4}|0\d{1,2}-?\d{3,4}-?\d{4}", big))
            leaked = sorted(v for v in vals if v in tokens and (v[0] == "0"))  # 전화번호만 정확 일치로 판정(3~4자 한글은 일반 낱말과 겹침)
            cols_note = f"원천 컬럼 {cols} 값 {n_names:,}종" + (" — 원천 파일에서 두 컬럼이 이미 비어 있다(나갈 값이 없음)" if not n_names else f" 중 전화번호 형태 일치 {len(leaked)}")
        else:
            cols_note = "원천 파일 없음 — 검사하지 못함"
        check("PII-02", "식품접객업 전화번호(TELNO) 값이 ZIP에 없음", raw_fs.exists() and not leaked, cols_note)
        col_mentions = sum(1 for n in names if Path(n).suffix.lower() in TEXT_EXT and re.search(rb"PRSDNT_NM", z.read(n)))
        checks.append({"id": "PII-03", "title": "대표자명 컬럼(PRSDNT_NM)", "status": "INFO",
                       "measured": f"컬럼 이름을 언급한 파일 {col_mentions}개(값이 아니라 ‘출력하지 않는 컬럼’으로서의 이름). 3~4자 이름 값은 일반 낱말과 구분할 수 없어 자동 판정하지 않음 — 재감사 스크립트는 이 컬럼을 읽지 않는다"})
        checks.append({"id": "PII-05", "title": "공개 관광지 대표 전화", "status": "INFO",
                       "measured": f"TourAPI 관광지 대표 전화 {len(public_tel)}종(그래프의 schema:telephone, 공개 데이터)이 재감사 근거 파일 {len(public_tel_files)}개에 대조 값으로 들어 있음 — 개인 연락처가 아니라 허용"})
        checks.append({"id": "PII-04", "title": "캡처 이미지", "status": "INFO", "measured": f"PNG {len(shots)}장은 글자 검사를 하지 못함. 화면은 상대 경로만 표시하며 12-03 데이터 검사가 화면 데이터에 절대경로·사용자명·대표자명·키가 없음을 확인"})

    tot = {s: sum(1 for c in checks if c["status"] == s) for s in ("PASS", "FAIL", "INFO")}
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "zip": f"reports/{NAME}/dist/{NAME}.zip", "zip_bytes": ZIP.stat().st_size, "zip_sha256": zsha,
           "files_in_zip": len(names), "excluded_dirs": sorted(EXCLUDE_DIRS), "totals": tot, "checks": checks, "pii_hits": hits[:50]}
    (OUT / "checks/package_check.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = ["# 패키지 검사 (자동 생성)", "", f"- ZIP: `{doc['zip']}` · {doc['zip_bytes']:,} B · 파일 {len(names)}개", f"- SHA-256: `{zsha}`",
             f"- 넣지 않은 폴더: {', '.join(sorted(EXCLUDE_DIRS))}", f"- 검사: PASS {tot['PASS']} · FAIL {tot['FAIL']} · INFO {tot['INFO']}", "",
             "| 검사 | 결과 | 측정 |", "|---|---|---|"]
    lines += [f"| {c['id']} {c['title']} | **{c['status']}** | {c['measured']} |" for c in checks]
    lines += ["", "이 파일과 `package_check.json`은 ZIP을 만든 뒤에 쓰므로 ZIP 안에는 없다."]
    (OUT / "checks/package_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    for h in hits[:20]:
        print("   ·", h["kind"], h["file"], "|", h["sample"][:120])
    print(f"ZIP {ZIP.stat().st_size:,} B · {len(names)}개 · sha256 {zsha}")
    print("합계:", tot)
    return 1 if tot["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
