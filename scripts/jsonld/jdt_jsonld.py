"""
scripts/jsonld/jdt_jsonld.py
-----------------------------
S3-B JSON-LD 공통 정의와 읽기 도구. 생성기(build_jsonld.py)와 검사(check_jsonld.py)가 함께 쓴다.

2026-12-01: 현재 산출물은 사용자 승인 knowledgemap BASE와 내장 context를 사용한다.
to_graph()는 현재 로컬 context와 같은 내장 context도 허용하고 그 @base를 기본값으로 쓴다.
아래 상대 IRI/미정 BASE 설명은 기존 계약 입력 어댑터에 대한 이력이다.

IRI
  - 계약 v1.0.1 IRI 규칙(jdt_contract.IRI_TEMPLATES, iri())을 그대로 쓴다. 문서에는 `{BASE}/`를 뗀 상대 IRI 참조만 적는다
    (예: `place/tourapi/2605528`). BASE는 배포 도메인이 정해지지 않아 이번 단계에서 값을 정하지 않는다.
  - RDF로 읽을 때 처리 기준 IRI(base)로 `BASE + "/"`를 준다. 상대 참조가 그 아래로 풀려 계약 IRI와 같아진다.
    base 없이 읽으면 파일 위치(file://…)가 기준이 되어 IRI가 실행 위치마다 달라지므로 to_graph()는 base를 반드시 받는다.
  - `jdt:` 어휘 네임스페이스는 context 원본 한 곳(jdt_context.jsonld)에만 적는다. XML 네임스페이스(urn:jdt:place-data:1.0)와 다르다.

context
  - 문서의 @context는 공통 원본을 가리키는 상대 참조(CONTEXT_REF) 하나뿐이다. 읽을 때 원격으로 받지 않고 로컬 파일로 바꿔 넣는다
    (JSON-LD 문서 로더 역할). 다른 참조·문서 안 context·원격 URL은 거부한다.
  - RDF 해석 중에는 네트워크 연결을 막는다(no_network).
"""

import contextlib
import json
import re
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402

DATA_DIR = ROOT / "data"
JSONLD_DIR = DATA_DIR / "jsonld"
CONTEXT_PATH = JSONLD_DIR / "jdt_context.jsonld"
CONTEXT_REF = "jsonld/jdt_context.jsonld"  # 문서(data/) 기준 상대 참조
DRAFT_PATH = DATA_DIR / "entities-draft.json"
FULL_PATH = DATA_DIR / "entities.json"
MANIFEST_PATH = JSONLD_DIR / "manifest.json"
BASE_PLACEHOLDER = "{BASE}"
CONCEPT_PREFIX = "JDT:"  # K5 개념 ID(k5_skos_concept_id)의 접두어. IRI의 concept_name은 이 접두어를 뗀 이름
BASE_RE = re.compile(r"https?://[^/?#\s{}]+(/[^?#\s{}]*)?/")


class JsonLdPolicyError(Exception):
    """문서가 공통 context 원본 하나만 가리킨다는 규칙을 어겼다."""


def rel_iri(kind: str, **parts) -> str:
    """계약 iri()가 만든 `{BASE}/…`에서 `{BASE}/`를 뗀 상대 IRI 참조."""
    full = C.iri(kind, **parts)
    prefix = BASE_PLACEHOLDER + "/"
    if not full.startswith(prefix):
        raise ValueError(f"계약 IRI가 {prefix}로 시작하지 않음: {full}")
    return full[len(prefix):]


def record_iri(source_record_key: str) -> str:
    src, sid = source_record_key.split(":", 1)
    return rel_iri("source_record", source=src, source_id=sid)


def place_iri(place_id: str, places: dict) -> str:
    src, sid = places[place_id]["anchor_source_record_key"].split(":", 1)
    return rel_iri("place", source=src, source_id=sid)


def concept_name(concept_id: str) -> str:
    """`JDT:food` → `food`. 계약 IRI 규칙 `{BASE}/concept/{concept_name}`의 이름 조각."""
    if not concept_id.startswith(CONCEPT_PREFIX) or len(concept_id) == len(CONCEPT_PREFIX):
        raise ValueError(f"K5 개념 ID 형식 위반: {concept_id!r}")
    return concept_id[len(CONCEPT_PREFIX):]


def load_context() -> dict:
    """공통 context 원본({"@context": {...}})을 읽는다."""
    return json.loads(CONTEXT_PATH.read_bytes().decode("utf-8"))


def _nested_contexts(value, path="$"):
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "@context":
                yield path
            yield from _nested_contexts(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _nested_contexts(v, f"{path}[{i}]")


def inline_context(doc: dict, context: dict = None) -> dict:
    """문서의 @context 참조를 로컬 원본 내용으로 바꾼 사본(정적 문서 로더). 규칙 밖이면 JsonLdPolicyError."""
    ctx = load_context() if context is None else context
    inline = isinstance(doc, dict) and doc.get("@context") == ctx["@context"]
    if not isinstance(doc, dict) or (doc.get("@context") != CONTEXT_REF and not inline):
        got = doc.get("@context") if isinstance(doc, dict) else type(doc).__name__
        raise JsonLdPolicyError(f"@context는 공통 원본 참조 {CONTEXT_REF!r} 하나여야 함: {got!r}")
    body = {k: v for k, v in doc.items() if k != "@context"}
    nested = list(_nested_contexts(body))
    if nested:
        raise JsonLdPolicyError(f"문서 안에 따로 둔 @context {len(nested)}곳: {nested[:3]}")
    return {"@context": ctx["@context"], **body}


@contextlib.contextmanager
def no_network():
    """블록 안에서 소켓 연결·이름 조회를 막는다. 시도 횟수는 guard["attempts"]에 남는다."""
    guard = {"attempts": 0}
    saved = socket.socket.connect, socket.create_connection, socket.getaddrinfo

    def refuse(*args, **kwargs):
        guard["attempts"] += 1
        raise OSError("JSON-LD 해석 중 네트워크 연결 금지")

    socket.socket.connect, socket.create_connection, socket.getaddrinfo = refuse, refuse, refuse
    try:
        yield guard
    finally:
        socket.socket.connect, socket.create_connection, socket.getaddrinfo = saved


def check_base(base: str) -> None:
    """처리 기준 IRI는 절대 http(s) IRI이고 '/'로 끝나야 한다(상대 참조가 그 아래에 붙도록)."""
    if not isinstance(base, str) or not BASE_RE.fullmatch(base):
        raise ValueError(f"base는 '/'로 끝나는 절대 http(s) IRI여야 함(BASE + '/'): {base!r}")


def to_graph(source, base: str = None, context: dict = None):
    """JSON-LD 문서(경로·바이트·dict)를 rdflib 그래프로 읽는다. base를 반드시 받고, context는 로컬 원본만 쓰며 네트워크를 막는다."""
    from rdflib import Graph

    if isinstance(source, (str, Path)):
        source = Path(source).read_bytes()
    doc = json.loads(source.decode("utf-8")) if isinstance(source, bytes) else source
    expanded = inline_context(doc, context)
    base = base or expanded["@context"].get("@base")
    check_base(base)
    g = Graph()
    with no_network():
        g.parse(data=json.dumps(expanded, ensure_ascii=False), format="json-ld", base=base)
    return g
