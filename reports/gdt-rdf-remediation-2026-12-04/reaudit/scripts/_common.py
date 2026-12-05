"""GDT 정합성·연결성 감사 공통 도구.

독립성 원칙: 이 폴더의 스크립트는 프로젝트 코드(scripts/clean, scripts/contract, scripts/jsonld …)와
12-03·12-04 시각화 생성기·검증기를 import하지 않는다. 원천·정제·계약 파일과 RDF(Turtle·JSON-LD)를
직접 읽고, 변환 규칙은 매핑어휘표·정제 명세에 적힌 문장대로 이 폴더에서 다시 구현한다.

쓰기 범위: 이 감사 폴더(evidence/, checks/, _cache/)만. 저장소의 다른 파일은 읽기만 한다.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import os
import pickle
import platform
import re
import sys
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

AUD = Path(__file__).resolve().parents[1]
ROOT = AUD.parents[2]  # reports/<폴더>/reaudit → 저장소 루트
EVID = AUD / "evidence"
CHECKS = AUD / "checks"
CACHE = AUD / "_cache"

BASE = "https://knowledgemap.kr/kogdt/"
VOC = BASE + "def/"
SC = "https://schema.org/"
DC = "http://purl.org/dc/terms/"
PROV = "http://www.w3.org/ns/prov#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
XSD = "http://www.w3.org/2001/XMLSchema#"
OWL = "http://www.w3.org/2002/07/owl#"
KOAD = "http://vocab.datahub.kr/def/administrative-division/"
RDF_TYPE = RDF + "type"
PREFIX = {"schema": SC, "kogdt": VOC, "dcterms": DC, "prov": PROV, "skos": SKOS, "rdf": RDF, "rdfs": RDFS,
          "xsd": XSD, "owl": OWL, "koad": KOAD}

TTL = ROOT / "data/rdf/gdt.ttl"
JSONLD = ROOT / "data/entities.json"
WORKBOOK = ROOT / "docs/data_design/GDT_매핑어휘표.xlsx"

# 화면·증거에 값을 쓰지 않는 원천 열(개인정보·연락처). 값이 비어 있어도 원문을 옮기지 않는다.
PII_COLUMNS = {"PRSDNT_NM", "TELNO"}

STATUSES = ("PASS", "FAIL", "PARTIAL", "NOT_VERIFIED", "INFO")


# ───────────────────────── 파일·문자열 ─────────────────────────
def rel(path) -> str:
    """저장소 기준 상대 경로(증거에 로컬 절대 경로를 남기지 않는다)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.name


def sha256(path, chunk=1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def read_csv(path) -> list:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_csv_rows_with_line(path):
    """(물리 데이터 행 번호(머리글=1), dict) — 원천 행을 가리킬 때 쓴다. 행 번호는 영구 식별자가 아니다."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        for i, row in enumerate(r, start=2):
            yield i, row


def write_csv(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: guard(v) for k, v in r.items()})


def write_csv_gz(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: guard(v) for k, v in r.items()})


_ABS = re.compile(r"[A-Za-z]:[\\/]+(Users|JDT)|/home/|/Users/", re.I)


def guard(v):
    """증거에 로컬 절대 경로가 섞이지 않게 막는다."""
    if isinstance(v, str) and _ABS.search(v):
        raise ValueError("absolute local path leaked into evidence: " + v[:40])
    return v


def nfc_ws(v) -> str:
    """정제 명세 N1·N2(매핑어휘표 '변환 규칙'): 유니코드 NFC, 앞뒤 공백 제거, 연속 공백 1칸."""
    if v is None:
        return ""
    v = unicodedata.normalize("NFC", str(v)).strip()
    return re.sub(r"\s+", " ", v)


def short(v, n=120) -> str:
    v = "" if v is None else str(v)
    v = v.replace("\r", "\\r").replace("\n", "\\n")
    return v if len(v) <= n else v[: n - 1] + "…"


def curie(iri: str) -> str:
    for k, ns in sorted(PREFIX.items(), key=lambda kv: -len(kv[1])):
        if iri.startswith(ns):
            return f"{k}:{iri[len(ns):]}"
    if iri.startswith(BASE):
        return "<" + iri[len(BASE):] + ">"
    return iri


def expand(c: str) -> str:
    c = c.strip()
    if ":" in c and not c.startswith("http"):
        pre, local = c.split(":", 1)
        if pre in PREFIX:
            return PREFIX[pre] + local
    return c


def haversine_m(lat1, lng1, lat2, lng2, r=6371008.8) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ───────────────────────── RDF 색인 ─────────────────────────
def _term(o):
    from rdflib import BNode, Literal
    if isinstance(o, Literal):
        return ("L", str(o), str(o.datatype) if o.datatype else "", o.language or "")
    if isinstance(o, BNode):
        return ("B", str(o))
    return ("I", str(o))


def load_graph(verbose=True):
    """data/rdf/gdt.ttl을 rdflib로 해석해 (s, p, o) 튜플로 둔다. 같은 파일 해시면 _cache/의 결과를 다시 쓴다.

    캐시는 해석 결과를 저장만 한다(값을 바꾸지 않음). 파일이 바뀌면 해시가 달라져 새로 해석한다.
    """
    key = sha256(TTL)
    CACHE.mkdir(exist_ok=True)
    cache = CACHE / f"gdt_ttl_{key[:16]}.pkl"
    t0 = time.time()
    if cache.exists():
        triples = pickle.loads(cache.read_bytes())
        how = "cache"
    else:
        from rdflib import Graph
        g = Graph()
        g.parse(TTL, format="turtle")
        triples = [(str(s), str(p), _term(o)) for s, p, o in g]
        cache.write_bytes(pickle.dumps(triples, protocol=pickle.HIGHEST_PROTOCOL))
        how = "rdflib parse"
    if verbose:
        print(f"  graph: {len(triples):,} triples ({how}, {time.time() - t0:.0f}s, ttl sha256 {key[:12]}…)", flush=True)
    return G(triples, key)


class G:
    """읽기 전용 색인. o는 ('I', iri) · ('L', lexical, datatype, lang) · ('B', id)."""

    def __init__(self, triples, ttl_sha=""):
        self.triples = triples
        self.ttl_sha = ttl_sha
        self.spo = defaultdict(lambda: defaultdict(list))
        self.types = defaultdict(set)
        self.pidx = defaultdict(list)
        self.rev = defaultdict(list)
        for s, p, o in triples:
            self.spo[s][p].append(o)
            self.pidx[p].append((s, o))
            if o[0] == "I":
                self.rev[o[1]].append((s, p))
                if p == RDF_TYPE:
                    self.types[s].add(o[1])

    def objs(self, s, p):
        return self.spo.get(s, {}).get(p, [])

    def lits(self, s, p):
        return [o for o in self.objs(s, p) if o[0] == "L"]

    def iris(self, s, p):
        return [o[1] for o in self.objs(s, p) if o[0] == "I"]

    def subjects_of_type(self, t):
        return [s for s, o in self.pidx[RDF_TYPE] if o == ("I", t)]

    def is_subject(self, iri):
        return iri in self.spo


def fmt_obj(o) -> str:
    if o is None:
        return ""
    if o[0] == "I":
        return curie(o[1])
    if o[0] == "L":
        suffix = f"@{o[3]}" if o[3] else (f"^^{curie(o[2])}" if o[2] else "")
        return f'"{short(o[1], 80)}"{suffix}'
    return "_:" + o[1]


def dt_or_lang(o) -> str:
    if not o or o[0] != "L":
        return "IRI" if o and o[0] == "I" else ""
    return f"@{o[3]}" if o[3] else (curie(o[2]) if o[2] else "xsd:string(plain)")


# ───────────────────────── 검사 기록 ─────────────────────────
class Checks:
    def __init__(self, name):
        self.name = name
        self.items = []
        self.t0 = time.time()

    def add(self, cid, title, status, denominator="", measured="", expected="", evidence="", note=""):
        if status not in STATUSES:
            raise ValueError(status)
        self.items.append({"id": cid, "title": title, "status": status, "denominator": str(denominator),
                           "measured": str(measured), "expected": str(expected), "evidence": evidence, "note": note})
        mark = {"PASS": "PASS", "FAIL": "FAIL", "PARTIAL": "PART", "NOT_VERIFIED": "N/V ", "INFO": "INFO"}[status]
        print(f"  {mark} [{cid}] {title} — {measured}" + (f" (기대 {expected})" if expected not in ("", None) else ""), flush=True)

    def save(self, extra=None):
        CHECKS.mkdir(parents=True, exist_ok=True)
        out = {"script": f"scripts/{self.name}.py",
               "command": f"py -3.12 -X utf8 reports/{AUD.name}/scripts/{self.name}.py",
               "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "seconds": round(time.time() - self.t0, 1),
               "environment": env_info(), "checks": self.items}
        if extra:
            out.update(extra)
        (CHECKS / f"{self.name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        return out


def env_info():
    info = {"python": sys.version.split()[0], "platform": platform.system() + " " + platform.release()}
    for mod in ("rdflib", "openpyxl"):
        try:
            info[mod] = __import__(mod).__version__
        except Exception:  # noqa: BLE001
            info[mod] = "not installed"
    return info


def load_check(name):
    p = CHECKS / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, indent=1, default=str)
    guard(text) if len(text) < 2_000_000 else None
    path.write_text(text, encoding="utf-8")


# ───────────────────────── 원천 판별(데이터셋 귀속) ─────────────────────────
DATASETS = ("tourapi", "accessibility", "pettour", "foodservice", "parking", "barrierfree")
_PATH_DS = re.compile(r"^(?:place|source|condition)/([a-z]+)/")


def iri_dataset(iri: str) -> str:
    """IRI 경로로 원천 데이터셋을 정한다. place/{ds}/…, source/{ds}/…만 원천에 귀속한다.
    condition/{ds}/…의 {ds}는 장소의 기준 원천이지 관측 원천이 아니므로 여기서 귀속하지 않는다."""
    if not iri.startswith(BASE):
        return ""
    m = re.match(r"^(place|source)/([a-z]+)/", iri[len(BASE):])
    return m.group(2) if m else ""
