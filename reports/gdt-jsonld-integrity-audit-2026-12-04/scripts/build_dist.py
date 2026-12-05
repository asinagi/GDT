"""감사 폴더를 dist/에 압축하고, 임시 폴더에 풀어 파일 목록·SHA-256이 원본과 같은지 확인한다.

제외: _cache/(그래프 피클), dist/(자기 자신), __pycache__/, checks/dist_verification.json(이 스크립트의 결과)
대용량 원천 파일은 이 폴더에 없다(증거 CSV만 있다). 압축 뒤 개인정보·경로 검사를 다시 한다.
실행: py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/build_dist.py
"""
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

AUD = Path(__file__).resolve().parents[1]
NAME = AUD.name
OUT = AUD / "dist" / f"{NAME}.zip"
EXCLUDE_DIRS = {"_cache", "dist", "__pycache__"}
EXCLUDE_FILES = {"checks/dist_verification.json"}  # 압축 뒤에 쓰므로 압축본에 넣으면 늘 한 번 늦은 내용이 된다
# 경로 유출·비밀 검사(압축본 안 텍스트 파일 대상)
LEAK = [
    (re.compile(r"[A-Za-z]:[\\/]+Users[\\/]", re.I), "로컬 사용자 경로"),
    (re.compile(r"[A-Za-z]:[\\/]+JDT", re.I), "로컬 저장소 절대 경로"),
    (re.compile(r"AppData", re.I), "로컬 임시 경로"),
    (re.compile(r"[\w.+-]+@[\w-]+\.(?:ac\.kr|com|net|org|kr)\b"), "전자우편"),
    (re.compile(r"serviceKey=\w{10,}|api[_-]?key\s*[:=]\s*\S{10,}", re.I), "API 키"),
    (re.compile(r"PRSDNT_NM\s*[=:]\s*[^\s,|\]\)]"), "대표자명 값"),  # 열 이름 언급(어휘표 행 목록)은 제외, 키=값 형태만
]
TEXT_EXT = {".md", ".csv", ".json", ".py", ".txt"}


def sha(p_or_bytes):
    b = p_or_bytes if isinstance(p_or_bytes, bytes) else Path(p_or_bytes).read_bytes()
    return hashlib.sha256(b).hexdigest()


def files():
    for p in sorted(AUD.rglob("*")):
        rel = p.relative_to(AUD)
        if p.is_file() and not (set(rel.parts) & EXCLUDE_DIRS) and rel.as_posix() not in EXCLUDE_FILES:
            yield p, rel.as_posix()


def leak_scan(name, data):
    hits = []
    if Path(name).suffix.lower() not in TEXT_EXT:
        return hits
    text = data.decode("utf-8", errors="replace")
    for rx, label in LEAK:
        for m in rx.finditer(text):
            # 이 스크립트의 정규식 정의 자체는 제외
            if name.endswith("build_dist.py") or name.endswith("_common.py"):
                continue
            hits.append({"file": name, "kind": label, "at": m.start()})
    return hits


def main():
    OUT.parent.mkdir(exist_ok=True)
    src = {rel: sha(p) for p, rel in files()}
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p, rel in files():
            z.write(p, f"{NAME}/{rel}")
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(OUT) as z:
            bad = z.testzip()
            z.extractall(td)
        root = Path(td) / NAME
        got = {p.relative_to(root).as_posix(): sha(p) for p in root.rglob("*") if p.is_file()}
        leaks = []
        for rel in got:
            leaks += leak_scan(rel, (root / rel).read_bytes())
    missing = sorted(set(src) - set(got))
    extra = sorted(set(got) - set(src))
    differ = sorted(k for k in set(src) & set(got) if src[k] != got[k])
    excluded_present = sorted(k for k in got if set(Path(k).parts) & EXCLUDE_DIRS)
    result = {
        "zip": OUT.relative_to(AUD.parents[1]).as_posix(),
        "zip_bytes": OUT.stat().st_size,
        "zip_sha256": sha(OUT),
        "files": len(src),
        "testzip_first_bad": bad,
        "missing_after_extract": missing,
        "extra_after_extract": extra,
        "hash_differs": differ,
        "excluded_dirs_inside": excluded_present,
        "leak_hits": leaks,
        "largest": sorted(((k, (AUD / k).stat().st_size) for k in src), key=lambda x: -x[1])[:5],
    }
    result["status"] = "PASS" if not (bad or missing or extra or differ or excluded_present or leaks) else "FAIL"
    (AUD / "checks" / "dist_verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "largest"}, ensure_ascii=False, indent=1))
    print("largest:", result["largest"])
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
