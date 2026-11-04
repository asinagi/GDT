"""
scripts/docs/generate_column_dictionary.py
-------------------------------------------
JDT 전체 데이터셋 컬럼 명세서(Data Dictionary) 생성기.

데이터 파일을 직접 읽어 컬럼·타입·결측·고유값·실제 예시를 뽑고,
사람이 관리하는 의미 매핑(column_meanings.csv)과 합쳐 아래 산출물을 만든다.

입력 (사람이 관리; 재실행해도 덮어쓰지 않음):
  docs/data_design/column_dictionary/config/dataset_registry.json   대상 데이터셋 목록·기본정보
  docs/data_design/column_dictionary/config/column_meanings.csv     컬럼별 한글명·논리 타입·K역할·출처·검증 상태
  data/metadata/datasets.csv                                        기존 카탈로그 (라이선스·수집일 참조)

출력 (매번 재생성):
  docs/data_design/column_dictionary/JDT_column_dictionary.md
  docs/data_design/column_dictionary/JDT_column_dictionary.html
  docs/data_design/column_dictionary/JDT_column_dictionary_detailed.csv
  docs/data_design/column_dictionary/<dataset>_columns.csv          Notion 가져오기용 (이름,한글 컬럼명,데이터 타입/예시)
  docs/data_design/column_dictionary/validation_report.md
  docs/data_design/column_dictionary/config/schema_snapshot.json    다음 실행 시 컬럼 추가·삭제 탐지용

사용:
  py -I scripts/docs/generate_column_dictionary.py                 생성 + 검증
  py -I scripts/docs/generate_column_dictionary.py --check         쓰지 않고, 디스크의 산출물이 최신인지 검사
  py -I scripts/docs/generate_column_dictionary.py --add-missing   매핑에 없는 신규 컬럼을 '의미 확인 필요' 행으로 추가

검증 실패(컬럼 수 불일치 등)면 종료 코드 1.
데이터 파일은 읽기만 한다.
"""

import argparse
import csv
import html
import io
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "data_design" / "column_dictionary"
CFG_DIR = OUT_DIR / "config"
REGISTRY = CFG_DIR / "dataset_registry.json"
MEANINGS = CFG_DIR / "column_meanings.csv"
SNAPSHOT = CFG_DIR / "schema_snapshot.json"
# schema_same_as로 선언한 파일의 헤더 기록. 원본(대용량·Git 제외 파일 등)이 없을 때 스키마 대조에만 쓴다.
SAME_AS_HEADERS = CFG_DIR / "schema_same_as_headers.json"
SAME_AS_STATE = {}
CATALOG = ROOT / "data" / "metadata" / "datasets.csv"

NOTION_HEADER = ["이름", "한글 컬럼명", "데이터 타입/예시"]
DETAIL_HEADER = [
    "dataset_id", "column_order", "column_name", "korean_name",
    "physical_type", "logical_type", "example_value",
    "null_count", "null_rate", "unique_count",
    "is_primary_key", "linking_key", "source_column", "transformation",
    "description", "verification_status", "stage", "file_path",
]
MEANING_HEADER = [
    "dataset_id", "column_name", "korean_name", "logical_type",
    "is_primary_key", "linking_key", "source_column", "transformation",
    "description", "verification_status", "example_policy",
]
UNVERIFIED = "의미 확인 필요"
ALL_NULL_TEXT = "전체 결측 — 값 예시 없음"
EXAMPLE_MAX = 70
# 이보다 큰 파일은 헤더만 읽고 통계는 건너뛴다 (전국 Foodservice 약 1GB 등).
STATS_SIZE_LIMIT = 200 * 1024 * 1024
NUMERIC_LOGICAL = ("정수", "실수")
GROUP_ORDER = ["service", "reference", "upstream", "linking"]
GROUP_LABEL = {
    "service": "서비스·KG 투입 데이터셋 (최신 Clean 스키마)",
    "reference": "참조·보조 데이터셋",
    "upstream": "원천 단계 스키마 (Raw / Normalized / Filtered)",
    "linking": "연결·통합 테이블과 카탈로그",
}

csv.field_size_limit(2**31 - 1)


# ─────────────────────────────────────────
# 입력 로드
# ─────────────────────────────────────────

def load_registry() -> dict:
    with open(REGISTRY, encoding="utf-8") as f:
        return json.load(f)


def load_catalog() -> dict:
    if not CATALOG.exists():
        return {}
    with open(CATALOG, encoding="utf-8-sig", newline="") as f:
        return {r["dataset_id"]: r for r in csv.DictReader(f)}


def load_meanings() -> dict:
    """{(dataset_id, column_name): row}. 중복 키는 오류."""
    out = {}
    with open(MEANINGS, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["dataset_id"], r["column_name"])
            if key in out:
                raise SystemExit(f"[오류] column_meanings.csv 중복 키: {key}")
            out[key] = r
    return out


# ─────────────────────────────────────────
# 프로파일링
# ─────────────────────────────────────────

_INT = re.compile(r"^-?\d+$")
_FLOAT = re.compile(r"^-?\d+\.\d+$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?$")
_URL = re.compile(r"^https?://", re.I)
_TIME = re.compile(r"^\d{2}:\d{2}$")


def _pattern(value) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    s = str(value)
    if s in ("True", "False"):
        return "bool"
    if _INT.match(s):
        return "int"
    if _FLOAT.match(s):
        return "float"
    if _DATE.match(s):
        return "date"
    if _DATETIME.match(s):
        return "datetime"
    if _URL.match(s):
        return "url"
    if _TIME.match(s):
        return "time"
    return "text"


_PATTERN_KO = {
    "bool": "True/False", "int": "정수 형태", "float": "실수 형태",
    "date": "날짜 형태(YYYY-MM-DD)", "datetime": "일시 형태", "url": "URL",
    "time": "시각 형태(HH:MM)", "text": "문자열", "object": "객체", "array": "배열",
}
_JSON_TYPE = {
    "str": "string", "bool": "boolean", "int": "number", "float": "number",
    "dict": "object", "list": "array",
}


class ColStat:
    __slots__ = ("name", "nulls", "uniq", "example", "patterns", "jtypes")

    def __init__(self, name):
        self.name = name
        self.nulls = 0
        self.uniq = set()
        self.example = None
        self.patterns = set()
        self.jtypes = set()

    def add(self, value):
        if value is None or value == "":
            self.nulls += 1
            return
        key = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)
        self.uniq.add(key)
        if self.example is None:
            self.example = value
        self.patterns.add(_pattern(value))
        self.jtypes.add(type(value).__name__)


_SCOPE_IDS = {}


def _scope_ids(path: str) -> frozenset:
    """S1-A 군산 범위 판정 파일(gunsan_scope_*.csv)에서 IN으로 판정된 contentid."""
    if path not in _SCOPE_IDS:
        with open(ROOT / path, encoding="utf-8-sig", newline="") as f:
            _SCOPE_IDS[path] = frozenset(r["contentid"] for r in csv.DictReader(f) if r["decision"] == "IN")
    return _SCOPE_IDS[path]


def _match_filter(row: dict, conds: list) -> bool:
    for c in conds:
        v = row.get(c["column"])
        v = "" if v is None else str(v)
        if c["op"] == "eq" and v != c["value"]:
            return False
        if c["op"] == "contains" and c["value"] not in v:
            return False
        if c["op"] == "in_scope" and v not in _scope_ids(c["value"]):
            return False
    return True


def read_header(path: Path) -> list:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def profile(ds: dict) -> dict:
    """데이터 파일을 한 번 훑어 컬럼 순서·통계·미리보기를 만든다."""
    path = ROOT / ds["path"]
    fmt = ds.get("format", "csv")
    conds = ds.get("gunsan_filter")
    res = {"exists": path.exists(), "columns": [], "stats": {}, "rows": None,
           "gunsan_rows": None, "preview": [], "stats_skipped": False}
    if not res["exists"]:
        return res

    if fmt == "csv":
        cols = read_header(path)
        res["columns"] = cols
        if len(set(cols)) != len(cols):
            raise SystemExit(f"[오류] 중복 컬럼명: {ds['path']}")
        if path.stat().st_size > STATS_SIZE_LIMIT:
            res["stats_skipped"] = True
            return res
        stats = {c: ColStat(c) for c in cols}
        n = g = 0
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            next(reader)
            for raw in reader:
                n += 1
                row = dict(zip(cols, raw))
                for c in cols:
                    stats[c].add(row.get(c, ""))
                if n <= 5:
                    res["preview"].append(row)
                if conds and _match_filter(row, conds):
                    g += 1
        res.update(stats=stats, rows=n, gunsan_rows=g if conds else None)
        return res

    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    records = [data] if fmt == "json_object" else data
    cols = []
    for rec in records:
        for k in rec:
            if k not in cols:
                cols.append(k)
    stats = {c: ColStat(c) for c in cols}
    g = 0
    for rec in records:
        for c in cols:
            stats[c].add(rec.get(c))
        if conds and _match_filter(rec, conds):
            g += 1
    res.update(columns=cols, stats=stats, rows=len(records),
               gunsan_rows=g if conds else None, preview=records[:5])
    return res


def physical_type(stat: ColStat, fmt: str) -> str:
    if not stat.patterns:
        return "전체 결측 (타입 판별 불가)"
    if fmt == "csv":
        pats = stat.patterns
        if pats == {"int", "float"}:
            label = "실수 형태"
        elif len(pats) == 1:
            label = _PATTERN_KO[next(iter(pats))]
        else:
            label = "문자열"
        return f"CSV 텍스트 · {label}"
    return "JSON " + "/".join(sorted({_JSON_TYPE.get(t, t) for t in stat.jtypes}))


# ─────────────────────────────────────────
# 예시값
# ─────────────────────────────────────────

_PHONE_TAIL = re.compile(r"\d{4}(?!.*\d{4})")


def format_example(value, policy: str) -> tuple:
    """(표시 문자열, 마스킹 여부). 값이 없으면 ('', False)."""
    if value is None:
        return "", False
    if policy.startswith("format_only:"):
        return policy.split(":", 1)[1], True
    if isinstance(value, dict):
        keys = list(value)
        text = "{" + ", ".join(keys[:4]) + (", …" if len(keys) > 4 else "") + f"}} (키 {len(keys)}개)"
    elif isinstance(value, list):
        text = "[" + ", ".join(str(v) for v in value[:5]) + (", …" if len(value) > 5 else "") + "]"
    elif isinstance(value, bool):
        text = "true" if value else "false"
    else:
        text = str(value)
    text = re.sub(r"\s*\r?\n\s*", " ⏎ ", text.strip())
    if policy == "mask_phone":
        return _PHONE_TAIL.sub("****", text), True
    if len(text) > EXAMPLE_MAX:
        text = text[:EXAMPLE_MAX] + "…"
    return text, False


def notion_type_cell(logical: str, example: str, masked: bool, all_null: bool) -> str:
    logical = logical or "타입 확인 필요"
    if all_null:
        return f"{logical} ({ALL_NULL_TEXT})"
    if masked:
        return f"{logical} (예: {example} · 개인정보 보호를 위해 마스킹/형식만 표기)"
    return f"{logical} (예: {example})"


# ─────────────────────────────────────────
# 명세 행 조립
# ─────────────────────────────────────────

def build_rows(ds: dict, prof: dict, meanings: dict) -> list:
    rows = []
    fmt = ds.get("format", "csv")
    for i, col in enumerate(prof["columns"], 1):
        m = meanings.get((ds["dataset_id"], col))
        stat = prof["stats"].get(col)
        if m is None:
            m = {"korean_name": UNVERIFIED, "logical_type": "", "is_primary_key": "",
                 "linking_key": "", "source_column": "", "transformation": "",
                 "description": "column_meanings.csv에 정의되지 않은 컬럼", "verification_status": UNVERIFIED,
                 "example_policy": ""}
        if stat is None:
            ptype, example, masked, all_null = "통계 생략 (대용량)", "", False, False
            nulls = rate = uniq = ""
        else:
            ptype = physical_type(stat, fmt)
            example, masked = format_example(stat.example, m.get("example_policy", ""))
            all_null = stat.example is None
            nulls = stat.nulls
            rate = f"{stat.nulls / prof['rows']:.4f}" if prof["rows"] else ""
            uniq = len(stat.uniq)
        rows.append({
            "dataset_id": ds["dataset_id"],
            "column_order": i,
            "column_name": col,
            "korean_name": m["korean_name"] or UNVERIFIED,
            "physical_type": ptype,
            "logical_type": m["logical_type"],
            "example_value": ALL_NULL_TEXT if all_null else example,
            "null_count": nulls,
            "null_rate": rate,
            "unique_count": uniq,
            "is_primary_key": "Y" if m["is_primary_key"].strip().upper() == "Y" else "N",
            "linking_key": m["linking_key"],
            "source_column": m["source_column"],
            "transformation": m["transformation"],
            "description": m["description"],
            "verification_status": m["verification_status"] or UNVERIFIED,
            "stage": ds.get("stage", ""),
            "file_path": ds["path"],
            "_notion": notion_type_cell(m["logical_type"], example, masked, all_null),
            "_raw_example": None if (masked or all_null) else stat.example if stat else None,
            "_masked": masked,
        })
    return rows


# ─────────────────────────────────────────
# 렌더링
# ─────────────────────────────────────────

def fmt_int(n) -> str:
    return "" if n in (None, "") else f"{n:,}"


def md_cell(text) -> str:
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def md_table(header: list, body: list) -> str:
    lines = ["| " + " | ".join(md_cell(h) for h in header) + " |",
             "|" + "|".join("---" for _ in header) + "|"]
    for r in body:
        lines.append("| " + " | ".join(md_cell(c) for c in r) + " |")
    return "\n".join(lines)


def html_table(header: list, body: list, cls: str = "", attrs: str = "") -> str:
    out = [f'<table class="{cls}"{(" " + attrs) if attrs else ""}>', "<thead><tr>"]
    out += [f"<th>{html.escape(str(h))}</th>" for h in header]
    out.append("</tr></thead>\n<tbody>")
    for r in body:
        out.append("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def _inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def md_to_html(md: str) -> str:
    """레지스트리의 설명 문단용 최소 변환기: 문단, '- ' 목록, 파이프 표, `code`, **bold**."""
    out, para, items, table = [], [], [], []

    def flush():
        if para:
            out.append("<p>" + "<br>".join(_inline(p) for p in para) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{_inline(i)}</li>" for i in items) + "</ul>")
            items.clear()
        if table:
            cells = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in table]
            out.append('<table class="note">\n<thead><tr>' + "".join(f"<th>{_inline(c)}</th>" for c in cells[0])
                       + "</tr></thead>\n<tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in cells[2:])
                       + "</tbody></table>")
            table.clear()

    for line in md.split("\n"):
        if line.startswith("|"):
            if para or items:
                flush()
            table.append(line)
        elif line.startswith("- "):
            if para or table:
                flush()
            items.append(line[2:])
        elif not line.strip():
            flush()
        else:
            if items or table:
                flush()
            para.append(line)
    flush()
    return "\n".join(out)


def dataset_info(ds: dict, prof: dict, catalog: dict) -> list:
    cat = catalog.get(ds.get("catalog_id", ""), {})
    rows_txt = fmt_int(prof["rows"]) + "건" if prof["rows"] is not None else ds.get("rows_note", "미집계")
    if ds.get("rows_note") and prof["rows"] is not None:
        rows_txt += f" ({ds['rows_note']})"
    gunsan = ds.get("gunsan_rows_note") or (fmt_int(prof["gunsan_rows"]) + "건" if prof["gunsan_rows"] is not None else "해당 없음")
    if ds.get("gunsan_rows_basis") and prof["gunsan_rows"] is not None:
        gunsan += f" ({ds['gunsan_rows_basis']})"
    return [
        ("제공기관", ds.get("provider") or cat.get("provider", "미확인")),
        ("단계", ds.get("stage", "")),
        ("명세 대상 파일", ds["path"]),
        ("원본(Raw) 파일", ds.get("raw_path", "—")),
        ("정규화 파일", ds.get("normalized_path", "—")),
        ("정제(Clean) 파일", ds.get("clean_path", "—")),
        ("전체 레코드 수", rows_txt),
        ("군산 레코드 수", gunsan),
        ("컬럼 수", f"{len(prof['columns'])}개"),
        ("PK", ds.get("pk", "—")),
        ("주요 연결키", ds.get("linking_keys", "—")),
        ("수집·갱신일", ds.get("retrieved_at") or cat.get("retrieved_at", "미확인")),
        ("라이선스", ds.get("license") or cat.get("license", "미확인")),
        ("원천 데이터와의 관계", ds.get("relation", "—")),
    ]


def preview_table(ds: dict, prof: dict, meanings: dict) -> tuple:
    cols = [c for c in ds.get("preview_columns", []) if c in prof["columns"]] or prof["columns"][:6]
    body = []
    for rec in prof["preview"]:
        line = []
        for c in cols:
            policy = (meanings.get((ds["dataset_id"], c)) or {}).get("example_policy", "")
            text, _ = format_example(rec.get(c), policy)
            line.append(text[:40] + "…" if len(text) > 40 else text)
        body.append(line)
    return cols, body


def spec_body(rows: list) -> list:
    return [[r["column_name"], r["korean_name"], r["_notion"]] for r in rows]


def tech_body(rows: list) -> list:
    out = []
    for r in rows:
        rate = f"{float(r['null_rate']) * 100:.1f}%" if r["null_rate"] != "" else "—"
        out.append([r["column_name"], r["physical_type"], rate, r["unique_count"],
                    "PK" if r["is_primary_key"] == "Y" else "", r["linking_key"],
                    r["source_column"], r["transformation"], r["description"], r["verification_status"]])
    return out


TECH_HEADER = ["이름", "저장 타입", "결측률", "고유값 수", "PK", "K역할", "원본 컬럼", "변환·정규화", "설명", "검증 상태"]


def summary_rows(datasets: list) -> list:
    out = []
    for ds, prof, rows in datasets:
        n = fmt_int(prof["rows"]) if prof["rows"] is not None else ds.get("rows_note", "미집계")
        out.append([ds["title"], ds.get("stage", ""), ds.get("provider_short") or ds.get("provider", ""),
                    n, len(rows), ds["path"], ds["notion_csv"]])
    return out


SUMMARY_HEADER = ["데이터셋", "단계", "원천기관", "레코드 수", "컬럼 수", "파일 경로", "Notion 가져오기 CSV"]


def render_md(reg: dict, datasets: list, catalog: dict, meanings: dict, totals: dict) -> str:
    p = ["# JDT 데이터셋 컬럼 명세서", "", reg["intro"], ""]
    p += [f"- 문서화 데이터셋: **{totals['datasets']}개** / 문서화 컬럼: **{totals['columns']}개**",
          f"- 의미 확정: **{totals['verified']}개** / 추정: **{totals['inferred']}개** / 의미 확인 필요: **{totals['unverified']}개**",
          "- 이 문서는 `scripts/docs/generate_column_dictionary.py`가 데이터 파일을 직접 읽어 생성한다. 손으로 고치지 말고 `config/column_meanings.csv`를 고친 뒤 재생성한다.", ""]
    p += ["## 전체 데이터셋 목록", ""]
    for g in GROUP_ORDER:
        sub = [d for d in datasets if d[0]["group"] == g]
        if sub:
            p += [f"**{GROUP_LABEL[g]}**", "", md_table(SUMMARY_HEADER, summary_rows(sub)), ""]
    for sec in reg.get("sections_before", []):
        p += [f"## {sec['title']}", "", sec["body"], ""]
    p += ["# 컬럼 명세하기", ""]
    for g in GROUP_ORDER:
        sub = [d for d in datasets if d[0]["group"] == g]
        if not sub:
            continue
        p += [f"# {GROUP_LABEL[g]}", ""]
        for ds, prof, rows in sub:
            p += [f"## {ds['title']}", ""]
            if ds.get("summary"):
                p += [ds["summary"], ""]
            p += ["**데이터셋 기본정보**", ""]
            p += [f"- {k}: {v}" for k, v in dataset_info(ds, prof, catalog)]
            p.append("")
            for note in ds.get("notes", []):
                p.append(f"> {note}")
            if ds.get("notes"):
                p.append("")
            if prof["preview"] and ds.get("format") != "json_object":
                cols, body = preview_table(ds, prof, meanings)
                p += ["**데이터 미리보기** (실제 상위 5행, 대표 컬럼)", "", md_table(cols, body), ""]
            p += [f"**컬럼 명세** ({len(rows)}개)", "", md_table(NOTION_HEADER, spec_body(rows)), ""]
            p += ["**기술 상세** (원본 대응·변환·결측)", "", md_table(TECH_HEADER, tech_body(rows)), ""]
    for sec in reg.get("sections_after", []):
        p += [f"## {sec['title']}", "", sec["body"], ""]
    p += ["## 문서화 제외 파일", "", md_table(["경로", "제외 사유"], [[e["path"], e["reason"]] for e in reg.get("excluded", [])]), ""]
    return "\n".join(p)


HTML_CSS = """
:root{--bg:#fbfbfa;--panel:#fff;--ink:#1f2328;--muted:#5d6570;--line:#dfe2e6;--head:#f1f3f5;--accent:#0b6e6e;--code:#eef1f4}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--panel:#1d2024;--ink:#e6e8ea;--muted:#9aa3ad;--line:#33383f;--head:#262a30;--accent:#5cc4c4;--code:#2a2f36}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 "Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:26px;margin:0 0 8px}h2{font-size:20px;margin:36px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--line)}
h3{font-size:15px;margin:20px 0 8px;color:var(--muted)}
p,li{max-width:92ch}code{background:var(--code);padding:1px 5px;border-radius:4px;font:13px/1.4 Consolas,"D2Coding",monospace}
.wrap{overflow-x:auto;margin:8px 0 16px;border:1px solid var(--line);border-radius:8px;background:var(--panel)}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:var(--head);font-weight:600;white-space:nowrap;position:sticky;top:0}
tbody tr:last-child td{border-bottom:0}
table.spec td:first-child,table.tech td:first-child{font-family:Consolas,"D2Coding",monospace;font-size:13px;white-space:nowrap}
table.spec td:nth-child(2){min-width:11em}table.tech td{min-width:7em}table.tech td:nth-child(9){min-width:22em}
details.ds{border:1px solid var(--line);border-radius:10px;background:var(--panel);margin:12px 0;padding:0 16px}
details.ds>summary{cursor:pointer;padding:13px 0;font-size:17px;font-weight:600;list-style-position:outside}
details.ds>summary small{font-weight:400;color:var(--muted);margin-left:8px;font-size:13px}
details.ds[open]>summary{border-bottom:1px solid var(--line);margin-bottom:12px}
details.sub{margin:8px 0 16px}details.sub>summary{cursor:pointer;color:var(--accent);font-weight:600}
dl.info{display:grid;grid-template-columns:11em 1fr;gap:4px 14px;margin:0 0 12px}
dl.info dt{color:var(--muted)}dl.info dd{margin:0;overflow-wrap:anywhere}
blockquote{margin:8px 0;padding:8px 12px;border-left:3px solid var(--accent);background:var(--head);border-radius:0 6px 6px 0}
.bar{display:flex;gap:8px;margin:14px 0}.bar button{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);cursor:pointer}
@media (max-width:640px){dl.info{grid-template-columns:1fr}dl.info dt{margin-top:6px}}
@media print{body{background:#fff;color:#000}.bar{display:none}.wrap{overflow:visible;border:0}th{position:static}details.ds{border:0;padding:0;break-inside:auto}table{font-size:10.5px}}
"""

HTML_JS = """
function setAll(open){document.querySelectorAll('details.ds').forEach(function(d){d.open=open})}
window.addEventListener('beforeprint',function(){document.querySelectorAll('details').forEach(function(d){d.open=true})});
"""


def render_html(reg: dict, datasets: list, catalog: dict, meanings: dict, totals: dict) -> str:
    def wrap(t):
        return f'<div class="wrap">{t}</div>'

    b = ['<!doctype html>', '<html lang="ko">', '<head>', '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>JDT 데이터셋 컬럼 명세서</title>', f"<style>{HTML_CSS}</style>", "</head>", "<body><main>",
         "<h1>JDT 데이터셋 컬럼 명세서</h1>", md_to_html(reg["intro"]),
         "<ul>"
         f"<li>문서화 데이터셋 <strong>{totals['datasets']}개</strong> · 문서화 컬럼 <strong>{totals['columns']}개</strong></li>"
         f"<li>의미 확정 <strong>{totals['verified']}개</strong> · 추정 <strong>{totals['inferred']}개</strong> · 의미 확인 필요 <strong>{totals['unverified']}개</strong></li>"
         "</ul>",
         "<h2>전체 데이터셋 목록</h2>"]
    for g in GROUP_ORDER:
        sub = [d for d in datasets if d[0]["group"] == g]
        if sub:
            b += [f"<h3>{html.escape(GROUP_LABEL[g])}</h3>", wrap(html_table(SUMMARY_HEADER, summary_rows(sub), "summary"))]
    for sec in reg.get("sections_before", []):
        b += [f"<h2>{html.escape(sec['title'])}</h2>", md_to_html(sec["body"])]
    b += ['<h2>컬럼 명세하기</h2>',
          '<div class="bar"><button type="button" onclick="setAll(true)">모두 펼치기</button>'
          '<button type="button" onclick="setAll(false)">모두 접기</button></div>']
    for g in GROUP_ORDER:
        sub = [d for d in datasets if d[0]["group"] == g]
        if not sub:
            continue
        b.append(f"<h3>{html.escape(GROUP_LABEL[g])}</h3>")
        for ds, prof, rows in sub:
            n = fmt_int(prof["rows"]) + "건" if prof["rows"] is not None else ds.get("rows_note", "")
            b += [f'<details class="ds" id="{ds["dataset_id"]}">',
                  f'<summary>{html.escape(ds["title"])}<small>{n} · {len(rows)}개 컬럼 · {html.escape(ds["path"])}</small></summary>']
            if ds.get("summary"):
                b.append(md_to_html(ds["summary"]))
            b.append("<h3>데이터셋 기본정보</h3><dl class=\"info\">"
                     + "".join(f"<dt>{html.escape(k)}</dt><dd>{html.escape(str(v))}</dd>" for k, v in dataset_info(ds, prof, catalog))
                     + "</dl>")
            for note in ds.get("notes", []):
                b.append(f"<blockquote>{_inline(note)}</blockquote>")
            if prof["preview"] and ds.get("format") != "json_object":
                cols, body = preview_table(ds, prof, meanings)
                b += ["<h3>데이터 미리보기 (실제 상위 5행, 대표 컬럼)</h3>", wrap(html_table(cols, body, "preview"))]
            b += [f"<h3>컬럼 명세 ({len(rows)}개)</h3>",
                  wrap(html_table(NOTION_HEADER, spec_body(rows), "spec", f'data-dataset="{ds["dataset_id"]}"')),
                  '<details class="sub"><summary>기술 상세 (원본 대응·변환·결측)</summary>',
                  wrap(html_table(TECH_HEADER, tech_body(rows), "tech")), "</details>", "</details>"]
    for sec in reg.get("sections_after", []):
        b += [f"<h2>{html.escape(sec['title'])}</h2>", md_to_html(sec["body"])]
    b += ["<h2>문서화 제외 파일</h2>",
          wrap(html_table(["경로", "제외 사유"], [[e["path"], e["reason"]] for e in reg.get("excluded", [])], "note")),
          f"<script>{HTML_JS}</script>", "</main></body></html>"]
    return "\n".join(b) + "\n"


def to_csv(header: list, body: list) -> str:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(body)
    return buf.getvalue()


# ─────────────────────────────────────────
# 검증
# ─────────────────────────────────────────

class _SpecCounter(HTMLParser):
    """<table class="spec" data-dataset=...> 별 tbody 행 수와 첫 셀(컬럼명)을 센다."""

    def __init__(self):
        super().__init__()
        self.current = None
        self.in_body = False
        self.cell = 0
        self.grab = False
        self.names = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self.current = a.get("data-dataset") if a.get("class") == "spec" else None
            if self.current:
                self.names[self.current] = []
        elif self.current and tag == "tbody":
            self.in_body = True
        elif self.current and self.in_body and tag == "tr":
            self.cell = 0
        elif self.current and self.in_body and tag == "td":
            self.cell += 1
            if self.cell == 1:
                self.grab = True
                self.names[self.current].append("")

    def handle_endtag(self, tag):
        if tag == "td":
            self.grab = False
        elif tag == "table":
            self.current, self.in_body = None, False

    def handle_data(self, data):
        if self.grab:
            self.names[self.current][-1] += data


def md_tables_consistent(md: str) -> list:
    """파이프 표마다 모든 행의 열 수가 헤더와 같은지 검사. 불일치 설명 목록 반환."""
    problems, width, start = [], None, 0
    for no, line in enumerate(md.split("\n"), 1):
        if line.startswith("|"):
            n = len(re.findall(r"(?<!\\)\|", line)) - 1
            if width is None:
                width, start = n, no
            elif n != width:
                problems.append(f"MD {no}행: 열 수 {n} ≠ 표 헤더({start}행) {width}")
        else:
            width = None
    return problems


def validate(reg, datasets, outputs, meanings) -> tuple:
    """(checks, problems). checks는 (항목, 통과여부, 상세) 목록."""
    checks, problems = [], []

    def check(name, ok, detail=""):
        checks.append((name, ok, detail))
        if not ok:
            problems.append(f"{name}: {detail}")

    missing = [ds["path"] for ds, prof, _ in datasets if not prof["exists"]]
    check("등록된 모든 데이터 파일 존재", not missing, ", ".join(missing))

    required = set(reg.get("required_datasets", []))
    have = {ds["dataset_id"] for ds, _, _ in datasets}
    check("필수 데이터셋(법정동코드·지역별 관광명소·주차장 포함) 누락 없음", required <= have, ", ".join(sorted(required - have)))

    bad = []
    for ds, prof, rows in datasets:
        parsed = list(csv.reader(io.StringIO(outputs[ds["notion_csv"]].lstrip("\ufeff"), newline="")))
        names = [r[0] for r in parsed[1:]]
        if parsed[0] != NOTION_HEADER or names != prof["columns"] or any(len(r) != 3 or not all(r) for r in parsed[1:]):
            bad.append(ds["notion_csv"])
    check("Notion CSV: 헤더 고정, 컬럼당 1행, 실제 파일과 순서·이름 일치, 빈 셀 없음", not bad, ", ".join(bad))

    detail = list(csv.DictReader(io.StringIO(outputs["JDT_column_dictionary_detailed.csv"].lstrip("\ufeff"), newline="")))
    total = sum(len(prof["columns"]) for _, prof, _ in datasets)
    check("상세 CSV 행 수 = 실제 컬럼 수 합계", len(detail) == total, f"{len(detail)} vs {total}")

    counter = _SpecCounter()
    counter.feed(outputs["JDT_column_dictionary.html"])
    bad = [ds["dataset_id"] for ds, prof, _ in datasets if counter.names.get(ds["dataset_id"]) != prof["columns"]]
    check("HTML 컬럼 명세 표의 행 = Notion CSV 행 (데이터셋별)", not bad, ", ".join(bad))

    md_problems = md_tables_consistent(outputs["JDT_column_dictionary.md"])
    check("Markdown 표의 열 수 일정", not md_problems, "; ".join(md_problems[:5]))

    bad = [f"{r['dataset_id']}.{r['column_name']}" for _, _, rows in datasets for r in rows if not r["korean_name"]]
    check("한글 컬럼명 공란 없음 (미확인은 '의미 확인 필요'로 표기)", not bad, ", ".join(bad[:10]))

    bad = [f"{r['dataset_id']}.{r['column_name']}" for _, _, rows in datasets for r in rows
           if r["verification_status"] != UNVERIFIED and not r["logical_type"]]
    check("논리 타입 기재 (물리 타입과 별도 컬럼)", not bad, ", ".join(bad[:10]))

    # 숫자 논리 타입은 실제 값이 전부 숫자로 읽혀야 하고, 코드·식별자류 이름은 숫자 타입이면 안 된다.
    id_like = re.compile(r"(_id$|^id$|code|Cd$|zipcode|코드|번호|(?<!row)_no$|contentid)", re.I)
    bad = []
    for ds, prof, rows in datasets:
        for r in rows:
            lt = r["logical_type"][:2]
            stat = prof["stats"].get(r["column_name"])
            if lt in NUMERIC_LOGICAL:
                if id_like.search(r["column_name"]) and "전화번호" not in r["column_name"]:
                    bad.append(f"{ds['dataset_id']}.{r['column_name']} (식별자·코드가 {lt})")
                elif (stat and stat.patterns - {"int", "float"}
                      and r["column_name"] not in ds.get("numeric_exceptions", [])):
                    # numeric_exceptions: 원천에 섞인 비정상 값을 확인하고 문서에 기록해 둔 컬럼
                    bad.append(f"{ds['dataset_id']}.{r['column_name']} (숫자 아닌 값 존재)")
    check("코드·식별자가 숫자 타입으로 표기되지 않음 / 숫자 타입은 실제 숫자", not bad, ", ".join(bad[:10]))

    bad = []
    for ds, prof, rows in datasets:
        for r in rows:
            raw, stat = r["_raw_example"], prof["stats"].get(r["column_name"])
            if raw is None or stat is None:
                continue
            key = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False, sort_keys=True)
            if key not in stat.uniq:
                bad.append(f"{ds['dataset_id']}.{r['column_name']}")
    check("예시값이 실제 데이터에 존재", not bad, ", ".join(bad[:10]))

    sensitive = re.compile(r"(tel|phone|전화|PRSDNT|대표자)", re.I)
    bad = [f"{r['dataset_id']}.{r['column_name']}" for _, _, rows in datasets for r in rows
           if sensitive.search(r["column_name"]) and r["_raw_example"] is not None]
    check("전화번호·대표자명 컬럼의 실제 값 비노출 (마스킹 또는 전체 결측)", not bad, ", ".join(bad))

    bad, by_file, by_snapshot = [], [], []
    stored = json.loads(SAME_AS_HEADERS.read_text(encoding="utf-8")) if SAME_AS_HEADERS.exists() else {}
    recorded = dict(stored)
    for ds, prof, _ in datasets:
        for other in ds.get("schema_same_as", []):
            op = ROOT / other
            if op.exists():
                header = read_header(op)
                recorded[other] = header
                by_file.append(other)
            elif other in stored:
                header = stored[other]
                by_snapshot.append(other)
            else:
                bad.append(f"{other} 없음(헤더 스냅샷도 없음)")
                continue
            if header != prof["columns"]:
                bad.append(f"{other} 헤더가 {ds['path']}와 다름" + (" (스냅샷 기준)" if other in by_snapshot else ""))
    SAME_AS_STATE.update(recorded=recorded, by_file=by_file, by_snapshot=by_snapshot)
    detail = f"원본 파일로 대조 {len(by_file)}개; 헤더 스냅샷으로 대조 {len(by_snapshot)}개"
    if by_snapshot:
        detail += (" — 스냅샷 대조는 컬럼 이름·순서만 확인한다. 원본이 없어 내용·결측률·중복은 검증하지 않음: "
                   + ", ".join(by_snapshot))
    if bad:
        detail = "; ".join(bad) + " | " + detail
    check("동일 스키마로 선언한 파일의 헤더 일치", not bad, detail)

    orphans = sorted(f"{d}.{c}" for (d, c) in meanings
                     if d in have and c not in next(p["columns"] for s, p, _ in datasets if s["dataset_id"] == d))
    unknown_ds = sorted({d for (d, _) in meanings} - have)
    check("매핑 파일에 실제로 없는 컬럼·데이터셋 없음", not orphans and not unknown_ds,
          "삭제된 컬럼: " + ", ".join(orphans[:15]) + (" / 미등록 데이터셋: " + ", ".join(unknown_ds) if unknown_ds else ""))
    return checks, problems


def schema_changes(datasets) -> list:
    """직전 실행 스냅샷과 비교한 컬럼 추가·삭제 목록."""
    if not SNAPSHOT.exists():
        return ["(이전 스냅샷 없음 — 최초 실행)"]
    with open(SNAPSHOT, encoding="utf-8") as f:
        old = json.load(f)
    out = []
    for ds, prof, _ in datasets:
        did = ds["dataset_id"]
        if did not in old:
            out.append(f"신규 데이터셋: {did} ({len(prof['columns'])}개 컬럼)")
            continue
        added = [c for c in prof["columns"] if c not in old[did]]
        removed = [c for c in old[did] if c not in prof["columns"]]
        if added:
            out.append(f"{did} 추가: {', '.join(added)}")
        if removed:
            out.append(f"{did} 삭제: {', '.join(removed)}")
        if not added and not removed and old[did] != prof["columns"]:
            out.append(f"{did} 컬럼 순서 변경")
    out += [f"제거된 데이터셋: {d}" for d in old if d not in {ds["dataset_id"] for ds, _, _ in datasets}]
    return out


def render_report(datasets, checks, totals, changes, unverified_rows, inferred_rows) -> str:
    p = ["# 컬럼 명세서 검증 결과", "",
         "`scripts/docs/generate_column_dictionary.py` 실행 시 자동 작성된다.", "",
         f"- 데이터셋 {totals['datasets']}개 / 컬럼 {totals['columns']}개",
         f"- 의미 확정 {totals['verified']}개 / 추정 {totals['inferred']}개 / 의미 확인 필요 {totals['unverified']}개", "",
         "## 검증 항목", "",
         md_table(["검증 항목", "결과", "상세"], [[n, "통과" if ok else "**실패**", d if not ok else ""] for n, ok, d in checks]), "",
         "## 데이터셋별 실제 컬럼 수", "",
         md_table(["dataset_id", "파일", "레코드 수", "컬럼 수", "확정", "추정", "확인 필요"],
                  [[ds["dataset_id"], ds["path"], fmt_int(prof["rows"]) or ds.get("rows_note", ""), len(rows),
                    sum(1 for r in rows if r["verification_status"].startswith("확정")),
                    sum(1 for r in rows if r["verification_status"].startswith("추정")),
                    sum(1 for r in rows if r["verification_status"] == UNVERIFIED)] for ds, prof, rows in datasets]), "",
         "## 직전 실행 대비 스키마 변경", ""]
    p += [f"- {c}" for c in changes] or ["- 변경 없음"]
    p += ["", "## 의미 확인 필요 컬럼", ""]
    p += [md_table(["dataset_id", "컬럼", "현재 기재", "사유"], [[r["dataset_id"], r["column_name"], r["korean_name"], r["description"]] for r in unverified_rows])] if unverified_rows else ["- 없음"]
    p += ["", "## 추정으로 기재한 컬럼", ""]
    p += [md_table(["dataset_id", "컬럼", "추정 한글명", "근거·한계"], [[r["dataset_id"], r["column_name"], r["korean_name"], r["description"]] for r in inferred_rows])] if inferred_rows else ["- 없음"]
    return "\n".join(p) + "\n"


# ─────────────────────────────────────────
# 실행
# ─────────────────────────────────────────

def add_missing(reg, meanings):
    new = []
    for ds in reg["datasets"]:
        prof = profile(ds)
        new += [(ds["dataset_id"], c) for c in prof["columns"] if (ds["dataset_id"], c) not in meanings]
    if not new:
        print("매핑에 없는 신규 컬럼 없음")
        return
    with open(MEANINGS, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MEANING_HEADER, lineterminator="\r\n")
        for d, c in new:
            w.writerow({"dataset_id": d, "column_name": c, "korean_name": UNVERIFIED,
                        "verification_status": UNVERIFIED, "description": "신규 탐지 컬럼 — 의미 미작성"})
    print(f"매핑에 {len(new)}개 컬럼 추가 (의미 확인 필요): " + ", ".join(f"{d}.{c}" for d, c in new))


def main() -> int:
    ap = argparse.ArgumentParser(description="JDT 컬럼 명세서 생성")
    ap.add_argument("--check", action="store_true", help="쓰지 않고 디스크 산출물이 최신인지 검사")
    ap.add_argument("--add-missing", action="store_true", help="매핑에 없는 컬럼을 '의미 확인 필요'로 추가")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    reg, catalog, meanings = load_registry(), load_catalog(), load_meanings()
    if args.add_missing:
        add_missing(reg, meanings)
        meanings = load_meanings()

    datasets = []
    for ds in reg["datasets"]:
        prof = profile(ds)
        rows = build_rows(ds, prof, meanings) if prof["exists"] else []
        datasets.append((ds, prof, rows))
        state = "없음" if not prof["exists"] else f"{fmt_int(prof['rows']) or '통계 생략'}행 × {len(prof['columns'])}열"
        print(f"  [{ds['dataset_id']}] {ds['path']}: {state}")

    all_rows = [r for _, _, rows in datasets for r in rows]
    unverified_rows = [r for r in all_rows if r["verification_status"] == UNVERIFIED]
    inferred_rows = [r for r in all_rows if r["verification_status"].startswith("추정")]
    totals = {"datasets": len(datasets), "columns": len(all_rows), "unverified": len(unverified_rows),
              "inferred": len(inferred_rows),
              "verified": len(all_rows) - len(unverified_rows) - len(inferred_rows)}

    outputs = {
        "JDT_column_dictionary.md": render_md(reg, datasets, catalog, meanings, totals) + "\n",
        "JDT_column_dictionary.html": render_html(reg, datasets, catalog, meanings, totals),
        "JDT_column_dictionary_detailed.csv": "\ufeff" + to_csv(DETAIL_HEADER, [[r[h] for h in DETAIL_HEADER] for r in all_rows]),
    }
    for ds, _, rows in datasets:
        outputs[ds["notion_csv"]] = "\ufeff" + to_csv(NOTION_HEADER, spec_body(rows))

    checks, problems = validate(reg, datasets, outputs, meanings)
    changes = schema_changes(datasets)
    outputs["validation_report.md"] = render_report(datasets, checks, totals, changes, unverified_rows, inferred_rows)
    snapshot = json.dumps({ds["dataset_id"]: prof["columns"] for ds, prof, _ in datasets}, ensure_ascii=False, indent=1) + "\n"

    print(f"\n데이터셋 {totals['datasets']}개 / 컬럼 {totals['columns']}개 "
          f"(확정 {totals['verified']} · 추정 {totals['inferred']} · 확인 필요 {totals['unverified']})")
    print("스키마 변경: " + ("; ".join(changes) if changes else "없음"))
    for name, ok, detail in checks:
        print(f"  [{'통과' if ok else '실패'}] {name}" + (f" — {detail}" if not ok or name.startswith("동일 스키마") else ""))

    if args.check:
        stale = [n for n, text in outputs.items()
                 if n != "validation_report.md"
                 and (not (OUT_DIR / n).exists() or (OUT_DIR / n).read_bytes() != text.encode("utf-8"))]
        if stale:
            print("\n[실패] 디스크 산출물이 현재 데이터·매핑과 다름: " + ", ".join(stale))
        return 1 if (stale or problems) else 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (OUT_DIR / name).write_bytes(text.encode("utf-8"))
    SNAPSHOT.write_bytes(snapshot.encode("utf-8"))
    if SAME_AS_STATE.get("by_file"):
        SAME_AS_HEADERS.write_bytes((json.dumps(SAME_AS_STATE["recorded"], ensure_ascii=False, indent=1,
                                                sort_keys=True) + "\n").encode("utf-8"))
    print(f"\n산출물 {len(outputs)}개 저장: {OUT_DIR.relative_to(ROOT).as_posix()}/")
    if problems:
        print(f"[실패] 검증 실패 {len(problems)}건")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
