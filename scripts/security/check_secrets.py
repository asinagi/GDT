"""
scripts/security/check_secrets.py
---------------------------------
.env 파일, 실제 API 키 값, 교안 PDF가 Git 커밋·푸시에 들어가지 않도록 막는 검사.

사용
  py -I -X utf8 scripts/security/check_secrets.py --staged             # pre-commit 훅이 실행
  py -I -X utf8 scripts/security/check_secrets.py --pre-push REMOTE URL # pre-push 훅이 실행(표준입력: ref 목록)
  py -I -X utf8 scripts/security/check_secrets.py --all                # 작업 트리와 전체 Git 이력을 점검
  py -I -X utf8 scripts/security/check_secrets.py --tree HEAD          # 지정 커밋의 추적 파일만 점검
  py -I -X utf8 scripts/security/check_secrets.py --history            # 작업 트리 없이 전체 이력 점검

막는 것
  1. 경로: .env, .env.* (단 .env.example은 허용), *.pdf (JDT_ALLOW_PDF=1일 때만 허용)
  2. 내용: 로컬 .env에 들어 있는 실제 값(원문, URL 인코딩, URL 디코딩 형태)
  3. 내용: serviceKey=… 처럼 키 이름 뒤에 숫자·문자가 섞인 20자 이상 토큰이 붙은 할당문

출력에는 비밀값을 쓰지 않는다. 파일 경로, 키 이름, 커밋 해시만 쓴다.
외부 라이브러리를 쓰지 않으므로 의존성 설치 전에도 동작한다.
"""

import os
import re
import subprocess
import sys
from urllib.parse import quote, unquote

ZERO = "0" * 40
GENERIC = re.compile(
    rb"(?i)(service_?key|api_?key|secret_?key|access_?token|auth_?token|client_?secret|password|passwd)"
    rb"[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9%+/=_\-]{20,})"
)
SKIP_GENERIC_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".gz", ".bundle", ".tar", ".pyc", ".xlsx")
GENERIC_MAX_BYTES = 5 * 1024 * 1024


_top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True)
if _top.returncode != 0:
    raise SystemExit("[오류] Git 저장소 안에서 실행하세요.")
ROOT = _top.stdout.decode("utf-8").strip()


def git(*args, binary=False, check=True):
    r = subprocess.run(["git", *args], capture_output=True, cwd=ROOT)
    if check and r.returncode != 0:
        raise SystemExit(f"[오류] git {' '.join(args)} 실패: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def git_ok(*args):
    return subprocess.run(["git", *args], capture_output=True, cwd=ROOT).returncode == 0


# ---------------------------------------------------------------- 규칙
def is_env_path(path):
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    return name == ".env" or (name.startswith(".env.") and name != ".env.example")


def is_blocked_pdf(path):
    return path.lower().endswith(".pdf") and os.environ.get("JDT_ALLOW_PDF") != "1"


def load_secret_values():
    """로컬 .env(와 .env.*)의 값을 읽어 {키 이름: [바이트 패턴들]}로 돌려준다. 값은 출력하지 않는다."""
    secrets = {}
    for name in sorted(os.listdir(ROOT)):
        if not is_env_path(name) or not os.path.isfile(os.path.join(ROOT, name)):
            continue
        with open(os.path.join(ROOT, name), encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.replace("export ", "").strip()
                value = value.strip().strip("\"'")
                if len(value) < 8:
                    continue
                forms = {value, quote(value, safe=""), unquote(value)}
                secrets.setdefault(key, set()).update(f.encode("utf-8") for f in forms if len(f) >= 8)
    return {k: sorted(v) for k, v in secrets.items()}


def scan_bytes(data, path, secrets):
    """내용에서 찾은 문제를 [(종류, 설명)]으로 돌려준다."""
    found = []
    for key, forms in secrets.items():
        if any(form in data for form in forms):
            found.append(("value", f"실제 키 값({key})"))
    if not path.lower().endswith(SKIP_GENERIC_EXT) and len(data) <= GENERIC_MAX_BYTES:
        for m in GENERIC.finditer(data):
            token = m.group(2)
            if re.search(rb"[0-9]", token) and re.search(rb"[A-Za-z]", token):
                found.append(("pattern", f"키 형태 할당문({m.group(1).decode('ascii', 'replace')}=…)"))
                break
    return found


def read_blobs(shas):
    """git cat-file --batch로 blob 내용을 읽는다."""
    shas = list(dict.fromkeys(shas))
    if not shas:
        return {}
    p = subprocess.run(["git", "cat-file", "--batch"], input=("\n".join(shas) + "\n").encode(),
                       capture_output=True, cwd=ROOT, check=True)
    out, i, blobs = p.stdout, 0, {}
    for sha in shas:
        nl = out.index(b"\n", i)
        header = out[i:nl].split()
        if len(header) < 3 or header[1] != b"blob":
            i = nl + 1
            continue
        size = int(header[2])
        blobs[sha] = out[nl + 1: nl + 1 + size]
        i = nl + 1 + size + 1
    return blobs


def raw_entries(raw):
    """git diff --raw -z 출력에서 (상태, 새 blob, 경로)를 뽑는다."""
    parts = raw.split(b"\0")
    entries, i = [], 0
    while i < len(parts) and parts[i]:
        meta = parts[i].decode().split()
        status = meta[4][0]
        if status in "RC":
            path = parts[i + 2].decode("utf-8")
            i += 3
        else:
            path = parts[i + 1].decode("utf-8")
            i += 2
        entries.append((status, meta[3], path))
    return entries


def report(problems, header, advice):
    if not problems:
        return 0
    print(header, file=sys.stderr)
    for where, what in problems:
        print(f"  - {what}: {where}", file=sys.stderr)
    print(advice, file=sys.stderr)
    return 1


# ---------------------------------------------------------------- 모드
def check_staged(secrets):
    entries = raw_entries(git("diff", "--cached", "--raw", "-z", "--no-renames", "--diff-filter=ACM", binary=True))
    problems = []
    for status, sha, path in entries:
        if is_env_path(path):
            problems.append((path, ".env 파일"))
        if is_blocked_pdf(path):
            problems.append((path, "PDF(교안 업로드 방지)"))
    blobs = read_blobs([sha for _, sha, _ in entries])
    for _, sha, path in entries:
        for _, what in scan_bytes(blobs.get(sha, b""), path, secrets):
            problems.append((path, what))
    return report(
        problems,
        "[차단] 이 커밋에 비밀정보나 교안 PDF가 들어갈 수 있어 커밋을 멈췄습니다.",
        "해결: git restore --staged <파일> 로 스테이징에서 빼고, 키는 .env에만 두세요.\n"
        "      공개해도 되는 PDF라면 JDT_ALLOW_PDF=1 환경변수를 설정하고 다시 커밋하세요.",
    )


def check_pre_push(remote, secrets, lines):
    problems = []
    for line in lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        local_ref, local_sha, remote_ref, remote_sha = parts
        if local_sha == ZERO:
            continue  # 원격 브랜치 삭제
        exclude = [f"--remotes={remote}"] if remote else []
        if remote_sha != ZERO and git_ok("cat-file", "-e", remote_sha):
            exclude.append(remote_sha)
        commits = git("rev-list", local_sha, "--not", *exclude).split()
        for c in commits:
            msg = git("log", "-1", "--format=%B", c, binary=True)
            for _, what in scan_bytes(msg, "COMMIT_MSG", secrets):
                problems.append((f"{c[:10]} 커밋 메시지", what))
            entries = raw_entries(git("diff-tree", "-r", "--root", "--no-commit-id", "--raw", "-z",
                                      "--no-renames", "--diff-filter=ACM", c, binary=True))
            for status, sha, path in entries:
                if is_env_path(path):
                    problems.append((f"{c[:10]} {path}", ".env 파일"))
                if is_blocked_pdf(path):
                    problems.append((f"{c[:10]} {path}", "PDF(교안 업로드 방지)"))
            blobs = read_blobs([sha for _, sha, _ in entries])
            for _, sha, path in entries:
                for _, what in scan_bytes(blobs.get(sha, b""), path, secrets):
                    problems.append((f"{c[:10]} {path}", what))
        print(f"[검사] {local_ref} -> {remote_ref}: 새 커밋 {len(commits)}개 확인", file=sys.stderr)
    return report(
        problems,
        "[차단] 푸시할 커밋에 비밀정보나 교안 PDF가 있어 푸시를 멈췄습니다.",
        "해결: 해당 커밋에서 파일·값을 제거한 뒤 다시 푸시하세요. 이미 공개된 키라면 재발급하세요.\n"
        "      훅 우회(--no-verify)는 쓰지 마세요.",
    )


def check_tree(ref, secrets):
    problems = []
    entries = git("ls-tree", "-r", "-z", ref, binary=True).split(b"\0")
    paths = []
    for entry in entries:
        if not entry:
            continue
        info, path = entry.split(b"\t", 1)
        _, kind, sha = info.decode().split()
        if kind == "blob":
            paths.append((sha, path.decode("utf-8")))
    blobs = read_blobs([sha for sha, _ in paths])
    for sha, path in paths:
        if is_env_path(path):
            problems.append((path, ".env 파일"))
        if is_blocked_pdf(path):
            problems.append((path, "PDF(교안 업로드 방지)"))
        for _, what in scan_bytes(blobs[sha], path, secrets):
            problems.append((path, what))
    print(f"[검사] {ref}: 추적 파일 {len(paths)}개, 발견 {len(problems)}건")
    return report(problems, "[차단] 추적 파일에 비밀정보나 교안 PDF가 있습니다.",
                  "이미 공개된 키는 파일 삭제와 별개로 폐기·재발급이 필요합니다.")


def check_all(secrets, include_worktree=True):
    problems = []
    # 1) 작업 트리 전체(무시된 파일 포함, .git과 .env 자체 제외)
    for dirpath, dirnames, filenames in (os.walk(ROOT) if include_worktree else []):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            if is_env_path(rel):
                continue
            size = os.path.getsize(full)
            with open(full, "rb") as f:
                if size <= 256 * 1024 * 1024:
                    data = f.read()
                    hits = scan_bytes(data, rel, secrets)
                else:  # 대용량은 값 검색만 조각 단위로
                    hits, tail = [], b""
                    for chunk in iter(lambda: f.read(64 * 1024 * 1024), b""):
                        buf = tail + chunk
                        for key, forms in secrets.items():
                            if any(form in buf for form in forms) and ("value", f"실제 키 값({key})") not in hits:
                                hits.append(("value", f"실제 키 값({key})"))
                        tail = buf[-512:]
            for kind, what in hits:
                problems.append((f"작업 트리 {rel}", what))
    # 2) 전체 Git 이력의 모든 blob
    objs = git("rev-list", "--all", "--objects").splitlines()
    path_of = {}
    for line in objs:
        sha, _, path = line.partition(" ")
        if path:
            path_of.setdefault(sha, path)
    check = subprocess.run(["git", "cat-file", "--batch-check"], input=("\n".join(path_of) + "\n").encode(),
                           capture_output=True, cwd=ROOT, check=True).stdout.decode().splitlines()
    blob_shas = [l.split()[0] for l in check if len(l.split()) >= 2 and l.split()[1] == "blob"]
    blobs = read_blobs(blob_shas)
    for sha, data in blobs.items():
        path = path_of.get(sha, "?")
        hits = scan_bytes(data, path, secrets)
        if is_env_path(path):
            hits.append(("path", ".env 파일"))
        for kind, what in hits:
            commits = git("log", "--all", "--format=%h", f"--find-object={sha}").split()
            problems.append((f"Git 이력 {path} (커밋 {', '.join(commits) or '?'})", what))
    for where, what in problems:
        print(f"  - {what}: {where}")
    print(f"검사한 키 이름: {', '.join(secrets) or '(없음: .env가 없거나 비어 있음)'}")
    print(f"발견 {len(problems)}건")
    return 1 if problems else 0


def main():
    args = sys.argv[1:]
    secrets = load_secret_values()
    if not args or args[0] not in ("--staged", "--pre-push", "--all", "--tree", "--history"):
        print(__doc__)
        return 2
    if args[0] == "--staged":
        return check_staged(secrets)
    if args[0] == "--tree":
        return check_tree(args[1] if len(args) > 1 else "HEAD", secrets)
    if args[0] == "--history":
        return check_all(secrets, include_worktree=False)
    if args[0] == "--pre-push":
        remote = args[1] if len(args) > 1 else ""
        return check_pre_push(remote, secrets, sys.stdin.read().splitlines())
    return check_all(secrets)


if __name__ == "__main__":
    sys.exit(main())
