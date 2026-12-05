"""
scripts/ui/build_ui_data.py
---------------------------
UI-V0 화면 데이터 생성기. 사실은 data/entities.json에서 읽고, 계약/정제본은 검토 이력과 원문 근거로 읽어
브라우저가 그대로 쓰는 정적 JSON을 data/export/ui/v0/full/(6,481곳)과 data/export/ui/v0/sample/(XML·JSON-LD 표본 16곳)에 만든다.
화면 데이터 모양은 docs/ui_design/jdt-ui-handoff.md 1~4장을 따른다.

원칙
  - 장소·원천·관계·조건은 매핑어휘표 기준 canonical RDF에서 가져온다. RDF/계약 무결성 검사에 실패하면 만들지 않는다.
  - 정제본 속성(사진 주소·정보 수정일·주소 종류·주차장·음식점 속성·반려동물 안내)은 source_records의 정제 파일·행 ID로 찾되,
    정제 파일의 입력 해시(계약 매니페스트 sha256_lf)와 행 해시(clean_row_sha1)가 맞을 때만 붙인다(핸드오프 2.2).
  - 사진 이용 조건(공공누리 유형)은 정제본에 없어 정규화본에서 군산 범위로 추출한 파일의 copyright_type(원천 cpyrhtDivCd)으로 확인한다.
    같은 contentid의 사진 주소가 정제본과 같을 때만 쓰고, https 주소와 Type1·Type3가 모두 확인된 사진만 화면에 보낸다.
  - 조건 상태는 바꾸지 않는다. INDETERMINATE·NO_INFORMATION·NOT_COLLECTED를 MET으로 올리지 않고, 적용 대상이 아닌 조건은 만들지 않는다.
    관측에서 나온 판정(observed)과 관측 없이 기본 규칙으로 정한 판정(default, resolution_rule=NO_OBSERVATION)을 구별한다.
  - 동일 장소 후보(match_candidates)는 장소에 합치지 않는다. 장소마다 후보 목록으로만 보낸다.
  - 같은 입력이면 같은 바이트. 실행 시각·Git HEAD처럼 실행마다 바뀌는 값은 build.json에만 쓴다.

실행
    py -I -X utf8 scripts/ui/build_ui_data.py            # data/export/ui/v0/{full,sample}
    py -I -X utf8 scripts/ui/build_ui_data.py --out DIR  # 다른 폴더에 만들기(결정론 검사용)
검사: py -I -X utf8 scripts/ui/check_ui_data.py
"""

import argparse
import datetime
import gzip
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.jsonld import graph_data as GD  # noqa: E402

SCHEMA = "jdt-ui-v0"
SCHEMA_VERSION = "0.1.0"
EXPORT_ROOT = ROOT / "data" / "export" / "ui"
DEFAULT_OUT = EXPORT_ROOT / "v0"
COMMAND = "py -I -X utf8 scripts/ui/build_ui_data.py"
DATASETS = ("full", "sample")

# 보조 입력. 모두 저장소에 있는 파일이며 해시를 meta.json에 남긴다.
CATALOG = "data/metadata/datasets.csv"
LEGAL_DONG = "data/normalized/beopjeongdong_normalized.csv"
LEGAL_DONG_DATASET = "BEOPJEONGDONG-KR-20260630"
TOUR_IMAGE_LICENSE = "data/filtered/gunsan/tourapi_gunsan.csv"
COLUMN_DICTIONARY = "docs/data_design/column_dictionary/JDT_column_dictionary_detailed.csv"
XML_MANIFEST = "data/xml/manifest.json"
XML_SAMPLE = "data/xml/jdt_places_sample.xml"
XML_FULL = "data/xml/jdt_places_full.xml"
XML_XSD = "data/xml/schema/jdt_places.xsd"
XML_DTD = "data/xml/schema/jdt_places.dtd"
JSONLD_MANIFEST = "data/jsonld/manifest.json"
JSONLD_SAMPLE = "data/entities-draft.json"
JSONLD_FULL = "data/entities.json"
JSONLD_CONTEXT = "data/jsonld/jdt_context.jsonld"
K_METRICS = "logs/wk05_k_metrics.csv"
CHECK_LOGS = [
    ("contract", "계약 검사(S2-A)", "logs/s2a_contract/contract_check.csv", "py -I -X utf8 scripts/contract/check_contract.py"),
    ("materialization", "계약 산출물 검사(S2-B)", "logs/s2b1_contract/materialization_check.csv",
     "py -I -X utf8 scripts/contract/check_materialization.py"),
    ("p4", "P4 정제 검증", "logs/wk05_validation.csv", "py -I -X utf8 scripts/clean/09_validate.py"),
    ("xml", "XML 구조 검사(S3-A)", "logs/s3a_xml/xml_check.csv", "py -I -X utf8 scripts/xml/check_xml.py"),
    ("legacy-jsonld", "이전 S3-B 검사 기록(현재 매핑 검증과 구분)", "logs/s3b_jsonld/jsonld_check.csv", "이전 계약 그래프 검사 기록"),
]
# 품질 화면의 "보유율"과 "공식 검증률"(UI 초안 6.3: 다른 열로 둔다). 지표 이름은 logs/wk05_k_metrics.csv 그대로.
K_METRIC_PAIRS = {
    "K1": ("verified_code_any_level", "detail_beopjeongdong_identified", "동·리 수준 확정(EXACT)"),
    "K2": ("coord_present", "crs_declared_verified", "좌표계 선언 확인"),
    "K3": ("addr_present", "official_address_validated", "공식 주소 API 검증"),
}

# 무장애 28항목의 묶음. KorWithService2 detailWithTour2 응답의 필드 순서이며 각 묶음의 *etc 항목 이름
# (지체·시각·청각장애인 편의 기타, 영유아 가족 편의 기타)이 컬럼 사전에 그대로 있다. 화면 이름은 블루프린트 6.3.
ACC_GROUPS = [
    ("mobility", "이동 편의", ["parking", "route", "publictransport", "ticketoffice", "promotion", "wheelchair", "exit",
                             "elevator", "restroom", "auditorium", "room", "handicapetc"]),
    ("visual", "시각", ["braileblock", "helpdog", "guidehuman", "audioguide", "bigprint", "brailepromotion", "guidesystem",
                      "blindhandicapetc"]),
    ("hearing", "청각", ["signguide", "videoguide", "hearingroom", "hearinghandicapetc"]),
    ("infant", "영유아 동반", ["stroller", "lactationroom", "babysparechair", "infantsfamilyetc"]),
]
ACC_FIELDS = [f for _, _, items in ACC_GROUPS for f in items]
CONDITION_ORDER = ["PET_ACCOMPANY"] + [f"ACCESSIBILITY.{f}" for f in ACC_FIELDS] + ["PUBLIC_PARKING_WITHIN_300M", "OPERATING_HOURS"]
SOURCE_ORDER = ["tourapi", "accessibility", "pettour", "foodservice", "parking"]
LICENSE_LABELS = {"Type1": "공공누리 제1유형(출처표시)", "Type3": "공공누리 제3유형(출처표시·변경금지)"}
IMAGE_SOURCE_LABEL = "한국관광공사 TourAPI"

# 홈(블루프린트 6.1)이 쓰는 장소. 모두 XML·JSON-LD 표본 16곳 안에 있다.
HOME_HERO_PLACE = "P-tourapi-2605528"      # 경암동 철길마을: 히어로·앱 프레임 상세
HOME_LINKS_PLACE = "P-tourapi-129509"      # 동국사(군산): 4절 연결 다이어그램
HOME_FRAME_PLACES = ["P-tourapi-2605528", "P-tourapi-2606117", "P-tourapi-1624685", "P-tourapi-129509",
                     "P-tourapi-1034132", "P-tourapi-1305903", "P-tourapi-2568786", "P-tourapi-2569129",
                     "P-foodservice-1989001002173857"]
HOME_STATUS_EXAMPLES = [  # (상태, 장소, 조건) — 블루프린트 6.1 3절의 실제 예
    ("MET", "P-tourapi-2605528", "PET_ACCOMPANY"),
    ("NOT_MET", None, "PET_ACCOMPANY"),
    ("INDETERMINATE", "P-foodservice-1989001002173857", "PET_ACCOMPANY"),
    ("NO_INFORMATION", "P-tourapi-1034132", "PET_ACCOMPANY"),
    ("NOT_COLLECTED", "P-tourapi-129509", "PET_ACCOMPANY"),
]

# 데이터 영역 기능 등록부(핸드오프 10장 FeatureEntry). 메뉴와 라우팅은 이 표만 읽는다.
PLANNED_FEATURES = [
    {"id": "graph", "route": "/data/graph", "label": "지식그래프", "stage": "S5",
     "purpose": "공통 JSON-LD에 저장된 장소·원천 레코드·조건 판정·관계를 시각화해 연결을 따라가며 보게 됩니다.",
     "needs": ["공통 JSON-LD를 사용하는 시각화 페이지", "SHACL 형상 검증"],
     "questions": ["무장애 정보가 있는 관광지 중 300m 안 공영주차장 후보가 있는 곳"]},
    {"id": "sparql", "route": "/data/sparql", "label": "SPARQL", "stage": "S5",
     "purpose": "역량 질문을 SPARQL 질의로 묻고 결과를 원천 레코드와 함께 보게 됩니다.",
     "needs": ["SPARQL 질의 실행 환경", "역량 질문 질의 목록"],
     "questions": ["무장애 정보가 있는 관광지 중 300m 안 공영주차장 후보가 있는 곳",
                   "반려동물 동반 가능 장소에서 가까운 음식점"]},
    {"id": "reasoning", "route": "/data/reasoning", "label": "추론·질의응답", "stage": "S6",
     "purpose": "그래프의 근거를 인용해 질문에 답하고, 모르는 것은 모른다고 답하게 됩니다.",
     "needs": ["S5 지식그래프", "추론 규칙과 전제 판정 기록", "응답 형식 {answer, citations, unknowns}"],
     "questions": ["반려동물 동반 가능 장소에서 가까운 음식점"],
     "rule": "정보 없음·미수집을 \"불가\"로 답하지 않는다(UI 초안 9장)."},
]


class UIDataError(Exception):
    """화면 데이터를 만들 수 없다(입력 해시·참조·의미 규칙 위반)."""


# ───────────────────────── 공용 ─────────────────────────
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(rel: str) -> str:
    return sha256_bytes((ROOT / rel).read_bytes())


def sha256_lf(rel: str) -> str:
    """계약 매니페스트와 같은 방식(줄바꿈을 LF로 맞춘 내용 해시)."""
    return sha256_bytes((ROOT / rel).read_bytes().replace(b"\r\n", b"\n"))


def read_csv(rel: str) -> list:
    return CD.read_rows(ROOT / rel)


def row_sha1(row: dict) -> str:
    """계약 생성기(materialize_contract.py M1)와 같은 정제본 행 해시."""
    return hashlib.sha1(json.dumps(row, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def need(ok, message):
    if not ok:
        raise UIDataError(message)


def dumps(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def first_by_count(values) -> str:
    """가장 많은 값. 같으면 이름순 앞(결정적)."""
    return sorted(Counter(values).items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def git_head() -> dict:
    def run(*args):
        r = subprocess.run(["git", *args], capture_output=True, cwd=ROOT)
        return r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else ""
    return {"head": run("rev-parse", "HEAD"), "branch": run("rev-parse", "--abbrev-ref", "HEAD")}


# ───────────────────────── 입력 읽기 ─────────────────────────
def load_context() -> dict:
    """계약 로더로 공식 표를 읽고 보조 입력의 해시·참조를 확인한다."""
    data = GD.contract_view(CD.load())  # 사실은 canonical RDF; 계약 CSV는 검토 이력·원문 근거
    manifest = CD.read_manifest()
    need(manifest.get("contract_version") == C.CONTRACT_VERSION, "계약 버전 불일치")
    ctx = {"data": data, "manifest": manifest, "contract_manifest_sha256": sha256_file(C.CONTRACT_MANIFEST)}
    inputs = [{"path": C.CONTRACT_MANIFEST, "sha256": ctx["contract_manifest_sha256"],
               "role": "공식 계약 산출물 매니페스트(계약 v%s, 공식 표 11개·감사 표 3개의 바이트 해시)" % C.CONTRACT_VERSION}]

    # 정제본: 계약 입력 해시가 같은 파일만, 행 해시가 같은 행만 쓴다.
    lf = {i["path"]: i["sha256_lf"] for i in manifest["inputs"]}
    clean = {}
    for rel in sorted({r["clean_file"] for r in data["source_records"]}):
        got = sha256_lf(rel)
        need(lf.get(rel) == got, f"정제본 입력 해시가 계약 매니페스트와 다름: {rel}")
        idx = {}
        for r in read_csv(rel):
            need(r["content_id"] not in idx, f"정제본 행 ID 중복: {rel} {r['content_id']}")
            idx[r["content_id"]] = r
        clean[rel] = idx
        inputs.append({"path": rel, "sha256_lf": got, "role": "정제본(계약 입력). source_records의 행 ID·행 해시로 되짚는다"})
    rec_rows = {}
    for sr in data["source_records"]:
        row = clean[sr["clean_file"]].get(sr["clean_row_id"])
        need(row is not None and row_sha1(row) == sr["clean_row_sha1"], f"정제본 행 해시 불일치: {sr['source_record_key']}")
        record_iri = GD.load().base + "source/" + sr["source_record_key"].replace(":", "/", 1)
        rec_rows[sr["source_record_key"]] = GD.load().clean_overlay(record_iri, row)
    ctx["rec_rows"] = rec_rows

    # 데이터셋 카탈로그(핸드오프 1.1)
    catalog = read_csv(CATALOG)
    ctx["catalog"] = catalog
    ctx["catalog_by_id"] = {c["dataset_id"]: c for c in catalog}
    inputs.append({"path": CATALOG, "sha256": sha256_file(CATALOG), "role": "데이터셋 카탈로그(7행)"})
    for s in C.SOURCES.values():
        need(s["dataset_id"] in ctx["catalog_by_id"], f"카탈로그에 없는 원천 데이터셋 {s['dataset_id']}")

    # K5 분류(계약 로더의 경로 상수)
    cats = {}
    for r in CD.read_rows(ROOT / CD.K5_SKOS_MAP):
        info = (r["skos_label_ko"], r["parent_concept"])
        need(cats.get(r["skos_concept_id"], info) == info, f"K5 개념 라벨·상위가 행마다 다름 {r['skos_concept_id']}")
        cats[r["skos_concept_id"]] = info
    ctx["categories"] = cats
    inputs.append({"path": CD.K5_SKOS_MAP, "sha256": sha256_file(CD.K5_SKOS_MAP), "role": "K5 분류 개념·상위 개념(계약 로더 경로)"})

    # 법정동 이름(K1 참조 데이터)
    ld = {}
    for r in read_csv(LEGAL_DONG):
        need(r["source_dataset"] == LEGAL_DONG_DATASET, f"법정동 표의 출처 데이터셋이 다름: {r['source_dataset']}")
        ld[r["beopjeong_code"]] = r
    ctx["legal_dong"] = ld
    inputs.append({"path": LEGAL_DONG, "sha256": sha256_file(LEGAL_DONG), "role": f"법정동 이름({LEGAL_DONG_DATASET})"})

    # 사진 이용 조건
    lic = {}
    for r in read_csv(TOUR_IMAGE_LICENSE):
        need(r["source_id"] not in lic, f"사진 이용 조건 파일의 contentid 중복 {r['source_id']}")
        lic[r["source_id"]] = r
    ctx["image_license"] = lic
    inputs.append({"path": TOUR_IMAGE_LICENSE, "sha256": sha256_file(TOUR_IMAGE_LICENSE),
                   "role": "사진 공공누리 유형(copyright_type ← cpyrhtDivCd). 정제본에 없어 같은 contentid·같은 사진 주소일 때만 쓴다"})

    # 무장애 항목 이름(컬럼 사전)
    dictionary = read_csv(COLUMN_DICTIONARY)
    ctx["column_dictionary"] = dictionary
    acc_names = {}
    for r in dictionary:
        m = re.fullmatch(r"acc_(\w+)_raw", r["column_name"])
        if r["dataset_id"] == "accessibility" and m:
            acc_names[m.group(1)] = (r["korean_name"].split(" — ")[0].strip(), r["verification_status"])
    need(sorted(acc_names) == sorted(ACC_FIELDS), f"무장애 항목 이름이 28개와 다름: {sorted(set(ACC_FIELDS) ^ set(acc_names))}")
    ctx["acc_names"] = acc_names
    inputs.append({"path": COLUMN_DICTIONARY, "sha256": sha256_file(COLUMN_DICTIONARY),
                   "role": "컬럼 사전(무장애 항목 이름, 컬럼 명세 화면)"})

    # 검사 로그(품질·검증 화면)
    logs = []
    for lid, title, rel, cmd in CHECK_LOGS:
        rows = read_csv(rel)
        logs.append({"id": lid, "title": title, "path": rel, "sha256": sha256_file(rel), "command": cmd,
                     "rows": [{k: r.get(k, "") for k in ("check_id", "item", "result", "detail")} for r in rows]})
        inputs.append({"path": rel, "sha256": logs[-1]["sha256"], "role": f"검사 로그: {title}(기록된 결과)"})
    ctx["check_logs"] = logs
    ctx["k_metrics"] = read_csv(K_METRICS)
    inputs.append({"path": K_METRICS, "sha256": sha256_file(K_METRICS), "role": "K1~K5 지표(P4 정제 기록)"})

    # XML·JSON-LD 표본과 매니페스트
    xm = json.loads((ROOT / XML_MANIFEST).read_text(encoding="utf-8"))
    need(xm["input_sha256"] == ctx["contract_manifest_sha256"], "XML 매니페스트의 계약 해시가 현재 계약과 다름")
    xml_out = {o["path"]: o["sha256"] for o in xm["outputs"] + xm["schemas"]}
    for rel in (XML_SAMPLE, XML_FULL, XML_XSD, XML_DTD):
        need(xml_out.get(rel) == sha256_file(rel), f"XML 산출물 해시가 매니페스트와 다름: {rel}")
    jm = json.loads((ROOT / JSONLD_MANIFEST).read_text(encoding="utf-8"))
    mapping_validation = jm.get("validation", {})
    need(jm.get("schema") == "gdt-mapping-rdf-v1" and not mapping_validation.get("errors", ["missing"]),
         "매핑어휘표 RDF 생성 검증이 통과하지 않음")
    ctx["check_logs"].append({"id": "jsonld", "title": "현재 매핑어휘표 RDF 생성 검증", "path": JSONLD_MANIFEST,
                             "sha256": sha256_file(JSONLD_MANIFEST), "command": "py -3.12 -I -X utf8 scripts/jsonld/check_jsonld.py",
                             "rows": [{"check_id": "MAP01", "item": "원천·매핑·IRI·자료형 전수 대조", "result": "PASS",
                                       "detail": json.dumps(mapping_validation, ensure_ascii=False)}]})
    need(jm["inputs"][0]["sha256"] == ctx["contract_manifest_sha256"], "JSON-LD 매니페스트의 계약 해시가 현재 계약과 다름")
    jl_out = {o["path"]: o["sha256"] for o in jm["outputs"]}
    for rel in (JSONLD_SAMPLE, JSONLD_FULL):
        need(jl_out.get(rel) == sha256_file(rel), f"JSON-LD 산출물 해시가 매니페스트와 다름: {rel}")
    ctx["xml_manifest"], ctx["jsonld_manifest"] = xm, jm
    for rel, role in ((XML_MANIFEST, "XML 매니페스트(S3-A)"), (XML_SAMPLE, "XML 표본 16곳(표현 비교)"),
                      (XML_XSD, "XML 스키마(XSD)"), (XML_DTD, "XML 스키마(DTD)"), (JSONLD_MANIFEST, "JSON-LD 매니페스트(S3-B)"),
                      (JSONLD_SAMPLE, "매핑어휘표 JSON-LD 표본 16곳(표현 비교)"), (JSONLD_CONTEXT, "JSON-LD context 원본"),
                      (JSONLD_FULL, "프로젝트 공통 사실 원본: 매핑어휘표 기준 JSON-LD"),
                      ("data/jsonld/namespace_config.json", "사용자 승인 네임스페이스 설정"),
                      ("docs/data_design/GDT_매핑어휘표.xlsx", "기준 매핑어휘표")):
        inputs.append({"path": rel, "sha256": sha256_file(rel), "role": role})
    ctx["inputs"] = inputs

    index_contract(ctx)
    ctx["formats_src"] = load_format_sources(ctx)
    ctx["sample_ids"] = ctx["formats_src"]["sample_ids"]
    for pid in ctx["sample_ids"]:
        need(pid in ctx["places_by_id"], f"표본 장소가 공식 장소에 없음 {pid}")
    return ctx


def index_contract(ctx):
    d = ctx["data"]
    ctx["places_by_id"] = {p["place_id"]: p for p in d["places"]}
    ctx["record_by_key"] = {r["source_record_key"]: r for r in d["source_records"]}
    links_by_place, place_by_record = defaultdict(list), {}
    for l in d["place_source_links"]:
        links_by_place[l["place_id"]].append(l)
        need(l["source_record_key"] not in place_by_record, f"원천 레코드가 두 장소에 연결됨 {l['source_record_key']}")
        place_by_record[l["source_record_key"]] = l["place_id"]
    ctx["links_by_place"], ctx["place_by_record"] = links_by_place, place_by_record
    assertions = defaultdict(dict)
    for a in d["condition_assertions"]:
        assertions[a["place_id"]][a["condition"]] = a
    ctx["assertions"] = assertions
    ctx["obs_by_id"] = {o["observation_id"]: o for o in d["condition_observations"]}
    by_subject, by_object = defaultdict(list), defaultdict(list)
    for s in d["spatial_relations"]:
        by_subject[s["subject_place_id"]].append(s)
        by_object[s["object_place_id"]].append(s)
    ctx["spatial_by_subject"], ctx["spatial_by_object"] = by_subject, by_object
    consts = {}
    for k in ("relation_kind", "relation_type", "relation_status", "radius_m", "distance_method", "producer", "source_file"):
        vals = {s[k] for s in d["spatial_relations"]}
        need(len(vals) == 1, f"공간 관계의 {k} 값이 하나가 아님: {sorted(vals)[:3]}")
        consts[k] = vals.pop()
    ctx["relation_constants"] = consts
    ev = defaultdict(set)
    for s in d["spatial_relations"]:
        ev[s["rank"]].add(s["evidence"])
    need(all(len(v) == 1 for v in ev.values()), "공간 관계 근거 문장이 순위마다 하나가 아님")
    ctx["relation_evidence_by_rank"] = {r: v.pop() for r, v in sorted(ev.items())}
    cand_by_record = defaultdict(list)
    for c in d["match_candidates"]:
        cand_by_record[c["left_record"]].append(c)
        cand_by_record[c["right_record"]].append(c)
    ctx["cand_by_record"] = cand_by_record
    eval_by_record = defaultdict(list)
    for e in d["match_evaluations"]:
        eval_by_record[e["subject_record"]].append(e)
    ctx["eval_by_record"] = eval_by_record


# ───────────────────────── 장소 하나의 화면 데이터 ─────────────────────────
def concept_group(concept, parent):
    """유형 묶음(핸드오프 4.1): 음식점 묶음(JDT:food와 그 하위), 주차장 묶음(JDT:parking 하위), 나머지는 관광지."""
    if concept == "JDT:food" or parent == "JDT:food":
        return "food"
    if concept == "JDT:parking" or parent == "JDT:parking":
        return "parking"
    return "tour"


def category_info(ctx, p):
    concept = p["k5_skos_concept_id"]
    need(concept in ctx["categories"], f"K5 매핑표에 없는 개념 {concept}")
    label, parent = ctx["categories"][concept]
    need(label == p["k5_skos_label_ko"], f"분류 라벨이 매핑표와 다름 {p['place_id']}")
    group = concept_group(concept, parent)
    need((group == "parking") == (p["anchor_source"] == "parking"), f"주차장 분류와 기준 원천이 맞지 않음 {p['place_id']}")
    need(group != "tour" or p["anchor_source"] == "tourapi", f"관광지 묶음인데 기준 원천이 TourAPI가 아님 {p['place_id']}")
    return {"concept": concept, "label": label, "group": group}


def area_info(ctx, p):
    code, level = p["area_code"], p["k1_code_level"]
    out = {"code": code, "level": level, "group_code": None, "label": None, "group_label": None}
    if level in ("ri", "dong", "eupmyeon"):
        ld = ctx["legal_dong"]
        need(code in ld and code[:8] + "00" in ld, f"법정동 표에 없는 코드 {p['place_id']} {code}")
        row, grow = ld[code], ld[code[:8] + "00"]
        need(row["level"] == ("ri" if level == "ri" else "eupmyeondong"), f"법정동 수준이 다름 {code}")
        need(grow["level"] == "eupmyeondong", f"읍·면·동 묶음 코드가 아님 {code[:8]}")
        out.update(group_code=code[:8], group_label=grow["eupmyeondong_name"],
                   label=f"{row['eupmyeondong_name']} {row['ri_name']}" if level == "ri" else row["eupmyeondong_name"])
    else:
        need(level in ("sigungu", "sido", ""), f"알 수 없는 K1 수준 {level}")
    return out


def location_info(p):
    if p["routable"] != "Y":
        need(p["routable"] == "N", f"routable 값 {p['routable']}")
        return None
    lat, lng = float(p["lat"]), float(p["lng"])
    need(33 <= lat <= 39 and 124 <= lng <= 132, f"좌표 범위 밖 {p['place_id']}")
    need(p["k2_crs_status"] in ("declared_wgs84", "assumed_wgs84_unverified"), f"좌표계 상태 {p['place_id']}")
    return {"lat": p["lat"], "lng": p["lng"], "crs": p["k2_crs_status"]}


def place_records(ctx, pid):
    """장소에 연결된 원천 레코드 키. 기준 원천 먼저, 나머지는 원천 순서."""
    links = ctx["links_by_place"][pid]
    return sorted((l["source_record_key"] for l in links),
                  key=lambda k: (0 if any(l["link_basis"] == "ANCHOR" and l["source_record_key"] == k for l in links) else 1,
                                 SOURCE_ORDER.index(k.split(":")[0]), k))


def acc_summary(items):
    """무장애 28항목의 화면 요약(핸드오프 3.3). 계약 판정이 아니라 카드·필터용 요약이다."""
    text = [f for f, a in items if a["status"] == "INDETERMINATE" and a["reason"] == "ACC_TEXT_PRESENT"]
    indet = [f for f, a in items if a["status"] == "INDETERMINATE"]
    met = [f for f, a in items if a["status"] == "MET"]
    not_met = [f for f, a in items if a["status"] == "NOT_MET"]
    noinfo = [a["reason"] for f, a in items if a["status"] == "NO_INFORMATION"]
    notcol = [a["reason"] for f, a in items if a["status"] == "NOT_COLLECTED"]
    if met:
        summary, reason = "MET", first_by_count(a["reason"] for f, a in items if a["status"] == "MET")
    elif indet:
        summary, reason = "INDETERMINATE", first_by_count(a["reason"] for f, a in items if a["status"] == "INDETERMINATE")
    elif noinfo:
        summary, reason = "NO_INFORMATION", first_by_count(noinfo)
    else:
        summary, reason = "NOT_COLLECTED", first_by_count(notcol)
    return {"summary": summary, "reason": reason, "text_items": text, "met_items": met, "not_met_items": not_met,
            "no_information_count": len(noinfo), "not_collected_count": len(notcol)}


def image_info(ctx, p):
    """사진: 정제본 사진 주소 + 이용 조건. https와 공공누리 유형이 모두 확인된 것만 보낸다."""
    if p["anchor_source"] != "tourapi":
        return None, None
    row = ctx["rec_rows"][p["anchor_source_record_key"]]
    url = row["first_image"]
    lic = ctx["image_license"].get(row["content_id"])
    need(lic is not None, f"사진 이용 조건 파일에 없는 contentid {row['content_id']}")
    need(lic["first_image"] == url, f"사진 주소가 정제본과 다름 {row['content_id']}")
    code = lic["copyright_type"]
    if not url:
        return None, {"status": "no_image", "original_url": None, "license_code": code or None}
    if code not in LICENSE_LABELS:
        return None, {"status": "license_unknown", "original_url": url, "license_code": code or None}
    if not url.startswith("https://"):
        return None, {"status": "http_only", "original_url": url, "license_code": code}
    image = {"url": url, "license_code": code, "license_label": LICENSE_LABELS[code], "source_label": IMAGE_SOURCE_LABEL}
    return image, {"status": "ok", "original_url": url, "license_code": code}


def place_summary(ctx, p):
    pid = p["place_id"]
    A = ctx["assertions"][pid]
    applicable = {c for c in A}
    for c in applicable:
        need(C.is_applicable(c, p["anchor_source"]), f"적용 대상 아닌 판정 {pid} {c}")
    expected = {c for c in CONDITION_ORDER if C.is_applicable(c, p["anchor_source"])}
    need(applicable == expected, f"적용 대상 조건이 빠지거나 남음 {pid}: {sorted(applicable ^ expected)}")
    anchor_row = ctx["rec_rows"][p["anchor_source_record_key"]]
    cond = {}
    if "PET_ACCOMPANY" in A:
        a = A["PET_ACCOMPANY"]
        cond["PET_ACCOMPANY"] = {"status": a["status"], "qualifier": a["qualifier"], "reason": a["reason"]}
    acc = [(f, A[f"ACCESSIBILITY.{f}"]) for f in ACC_FIELDS if f"ACCESSIBILITY.{f}" in A]
    if acc:
        need(len(acc) == 28, f"무장애 항목 수 {pid} {len(acc)}")
        cond["ACCESSIBILITY"] = acc_summary(acc)
    if "PUBLIC_PARKING_WITHIN_300M" in A:
        a = A["PUBLIC_PARKING_WITHIN_300M"]
        n = len(ctx["spatial_by_subject"][pid])
        need((n > 0) == (a["status"] in ("MET", "INDETERMINATE")), f"근접 주차 판정과 관계 수가 맞지 않음 {pid}")
        cond["PUBLIC_PARKING_WITHIN_300M"] = {"status": a["status"], "reason": a["reason"], "candidate_count": n}
    else:
        need(not ctx["spatial_by_subject"][pid], f"적용 대상 아닌 장소에 근접 관계 {pid}")
    a = A["OPERATING_HOURS"]
    cond["OPERATING_HOURS"] = {"status": a["status"], "reason": a["reason"]}
    records = place_records(ctx, pid)
    image, _ = image_info(ctx, p)
    summary = {
        "place_id": pid,
        "name": p["name"],
        "name_key": anchor_row["name_comparison_key"],
        "anchor_source": p["anchor_source"],
        "category": category_info(ctx, p),
        "area": area_info(ctx, p),
        "address": {"text": p["addr"], "type": anchor_row["k3_addr_type"]},
        "location": location_info(p),
        "sources": sorted({k.split(":")[0] for k in records}, key=SOURCE_ORDER.index),
        "cond": cond,
        "image_thumb": image["url"] if image else None,
        "identity_candidate_count": len({c["candidate_id"] for k in records for c in ctx["cand_by_record"][k]}),
    }
    if p["anchor_source"] == "parking":
        summary["parking_of_count"] = len(ctx["spatial_by_object"][pid])
    return summary


def condition_view(ctx, a):
    """ConditionView(핸드오프 2.3). 크기를 줄이려고 기본값은 뺀다: qualifier ""·conflict "NONE"·관측 없음.
    화면은 빠진 값을 각각 ""·"NONE"·[]로 읽는다. 관측 수는 observations의 길이다."""
    ids = [i for i in a["observation_ids"].split(";") if i]
    obs = [ctx["obs_by_id"][i] for i in ids]
    derived = "default" if a["resolution_rule"] == "NO_OBSERVATION" else "observed"
    need((derived == "default") == (not obs) and int(a["observation_count"]) == len(obs),
         f"관측 수와 해소 규칙이 맞지 않음 {a['place_id']} {a['condition']}")
    view = {"condition": a["condition"], "status": a["status"], "reason": a["reason"],
            "resolution_rule": a["resolution_rule"], "derived": derived}
    if a["qualifier"]:
        view["qualifier"] = a["qualifier"]
    if a["conflict"] != "NONE":
        view["conflict"] = a["conflict"]
    if obs:
        view["observations"] = []
        for o in obs:
            ov = {k: o[k] for k in ("observation_id", "source_record_key", "source_field", "raw_value", "status", "reason")}
            if o["qualifier"]:
                ov["qualifier"] = o["qualifier"]
            view["observations"].append(ov)
    return view


def license_status(text: str) -> str:
    return "unconfirmed" if ("미기재" in text or "확인 필요" in text) else "stated"


def place_detail(ctx, p, summary, scope_ids):
    pid = p["place_id"]
    A = ctx["assertions"][pid]
    anchor_row = ctx["rec_rows"][p["anchor_source_record_key"]]
    pl = ctx["places_by_id"]

    def place_label(other_id):
        if other_id not in scope_ids:
            return None
        o = pl[other_id]
        return {"name": o["name"], "category": o["k5_skos_label_ko"], "address": o["addr"], "anchor_source": o["anchor_source"]}

    records = place_records(ctx, pid)
    links = {l["source_record_key"]: l for l in ctx["links_by_place"][pid]}
    source_records = []
    for key in records:
        sr, l = ctx["record_by_key"][key], links[key]
        cat = ctx["catalog_by_id"][sr["dataset_id"]]
        source_records.append({
            "source_record_key": key, "source": sr["source"], "dataset_id": sr["dataset_id"], "dataset_title": cat["title"],
            "provider": cat["provider"], "license": cat["license"], "license_status": license_status(cat["license"]),
            "retrieved_at": cat["retrieved_at"], "source_id": sr["source_id"], "source_natural_id": sr["source_natural_id"],
            "clean_file": sr["clean_file"], "clean_row_id": sr["clean_row_id"], "clean_row_sha1": sr["clean_row_sha1"],
            "row_hash_verified": True, "lifecycle": sr["lifecycle"], "name": sr["name"],
            "link_basis": l["link_basis"], "decision_source": l["decision_source"], "link_status": l["link_status"],
            "evidence": l["evidence"]})

    conditions = [condition_view(ctx, A[c]) for c in CONDITION_ORDER if c in A]

    nearby = []
    for s in sorted(ctx["spatial_by_subject"][pid], key=lambda s: (int(s["rank"]), s["object_place_id"])):
        o = place_label(s["object_place_id"])
        # 표 전체에서 같은 값(relation_kind·type·status·radius_m·distance_method·producer·source_file)은
        # meta.json relation_constants에 한 번만 둔다(생성 때 모든 행이 같은지 확인).
        nearby.append({"relation_id": s["relation_id"], "parking_place_id": s["object_place_id"],
                       "parking_name": o["name"] if o else None, "parking_category": o["category"] if o else None,
                       "parking_address": o["address"] if o else None, "rank": int(s["rank"]), "distance_m": s["distance_m"],
                       "crs_status": s["crs_status"], "evidence": s["evidence"]})
    parking_of = []
    for s in sorted(ctx["spatial_by_object"][pid], key=lambda s: (s["subject_place_id"], int(s["rank"]))):
        o = place_label(s["subject_place_id"])
        parking_of.append({"relation_id": s["relation_id"], "place_id": s["subject_place_id"],
                           "place_name": o["name"] if o else None, "place_category": o["category"] if o else None,
                           "rank": int(s["rank"]), "distance_m": s["distance_m"], "crs_status": s["crs_status"]})

    identity = []
    cands = {c["candidate_id"]: c for k in records for c in ctx["cand_by_record"][k]}
    for cid in sorted(cands):
        c = cands[cid]
        this_rec = c["left_record"] if c["left_record"] in records else c["right_record"]
        other_rec = c["right_record"] if this_rec == c["left_record"] else c["left_record"]
        other_pid = ctx["place_by_record"][other_rec]
        need(other_pid != pid, f"후보 두 레코드가 같은 장소에 있음 {cid}")
        o = place_label(other_pid)
        identity.append({"candidate_id": cid, "evaluation_id": c["evaluation_id"], "this_record": this_rec,
                         "other_record": other_rec, "other_place_id": other_pid, "other_name": o["name"] if o else None,
                         "other_source": other_rec.split(":")[0], "relation_kind": c["relation_kind"], "basis": c["basis"],
                         "confidence_grade": c["confidence_grade"], "ambiguous": c["ambiguous"],
                         "identity_decision": c["identity_decision"], "decision_source": c["decision_source"],
                         "review_state": c["review_state"], "distance_m": c["distance_m"],
                         "name_similarity": c["name_similarity"], "address_similarity": c["address_similarity"],
                         "legacy_status": c["legacy_mapping_status"], "legacy_candidate_status": c["legacy_candidate_status"],
                         "legacy_method": c["legacy_method"], "legacy_note": c["legacy_status_note"]})
    evaluations = [{"evaluation_id": e["evaluation_id"], "subject_record": e["subject_record"],
                    "target_source": e["target_source"], "state": e["evaluation_state"], "outcome": e["outcome"],
                    "candidate_count_recorded": e["candidate_count_recorded"], "method": e["method"], "note": e["note"],
                    "legacy_mapping_status": e["legacy_mapping_status"], "legacy_recorded_on": e["legacy_recorded_on"]}
                   for k in records for e in ctx["eval_by_record"][k]]

    image, image_status = image_info(ctx, p)
    updated_at = None
    if p["anchor_source"] == "tourapi" and anchor_row["k4_modified_status"] == "ok" and anchor_row["k4_modified_iso"]:
        updated_at = {"value": anchor_row["k4_modified_iso"], "semantics": C.K4_FIELD_SEMANTICS["TourAPI"]["k4_modified_iso"],
                      "field": "k4_modified_iso"}
    parking_attrs = food_attrs = pet_detail = None
    if p["anchor_source"] == "parking":
        r = anchor_row
        parking_attrs = {k: r[k] for k in ("parking_type", "parking_division", "capacity", "fee_type", "base_time_min", "base_fee",
                                           "add_unit_time_min", "add_unit_fee", "disabled_parking", "manager_name", "open_days")}
        parking_attrs["data_reference_date"] = r["k4_data_ref_date_iso"]
        parking_attrs["data_reference_semantics"] = C.K4_FIELD_SEMANTICS["Parking"]["k4_data_ref_date_iso"]
    if p["anchor_source"] == "foodservice":
        r = anchor_row
        food_attrs = {"business_type": r["category_source"], "license_date": r["k4_license_date_iso"],
                      "license_date_semantics": C.K4_FIELD_SEMANTICS["Foodservice"]["k4_license_date_iso"],
                      "hygiene_grade": r["hygiene_grade"]}
    pet_key = next((k for k in records if k.startswith("pettour:")), None)
    if pet_key:
        r = ctx["rec_rows"][pet_key]
        pet_detail = {"source_record_key": pet_key, "pet_data_status": r["pet_data_status"]}
        for k in ("acmpy_type", "acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info"):
            if r[k]:
                pet_detail[k] = r[k]

    fs = ctx["formats_src"]
    detail = dict(summary)
    detail.update({
        "iri": p["place_iri"],
        "place_status": p["place_status"],
        "source_record_count": int(p["source_record_count"]),
        "source_records": source_records,
        "conditions": conditions,
        "nearby_parking": nearby,
        "parking_of": parking_of,
        "identity": identity,
        "evaluations": evaluations,
        "image": image,
        "image_status": image_status,
        "updated_at": updated_at,
        "verification": {"crs_status": p["k2_crs_status"], "addr_type": anchor_row["k3_addr_type"],
                         "addr_validation": anchor_row["k3_official_validation"], "area_level": p["k1_code_level"],
                         "k1_match_status": anchor_row["k1_match_status"]},
        "parking_attrs": parking_attrs,
        "food_attrs": food_attrs,
        "pet_detail": pet_detail,
        "sample": {"selected": True, "reason": fs["reasons"][pid]} if pid in fs["reasons"] else None,
        "formats": {"xml": pid in fs["fragments"], "jsonld": pid in fs["fragments"]},
    })
    need(len(source_records) == int(p["source_record_count"]), f"원천 레코드 수 {pid}")
    return detail


# ───────────────────────── XML·JSON-LD 표본 조각(표현 비교) ─────────────────────────
def element_span(lines, el, localname):
    """lxml 요소의 원본 줄 범위(1부터, 양끝 포함). 생성기(build_xml.py)의 들여쓰기 출력을 그대로 따른다."""
    s = el.sourceline
    first = lines[s - 1]
    stripped = first.strip()
    if stripped.endswith("/>") or stripped.endswith(f"</{localname}>"):
        return (s, s)
    indent = first[: len(first) - len(first.lstrip(" "))]
    for i in range(s, len(lines)):
        if lines[i] == f"{indent}</{localname}>":
            return (s, i + 1)
    raise UIDataError(f"XML 요소 끝 줄을 찾지 못함 {localname} {s}")


def json_spans(lines, indent):
    """같은 들여쓰기의 '{' … '}' 객체 줄 범위 목록."""
    out, i = [], 0
    while i < len(lines):
        if lines[i] == indent + "{":
            j = next(k for k in range(i + 1, len(lines)) if lines[k] in (indent + "}", indent + "},"))
            out.append((i + 1, j + 1))
            i = j + 1
        else:
            i += 1
    return out


def json_key_span(lines, span, key, indent):
    """객체 span 안에서 들여쓰기가 indent인 키의 줄 범위(값이 배열·객체면 닫는 줄까지)."""
    prefix = f'{indent}"{key}": '
    for i in range(span[0] - 1, span[1]):
        if lines[i].startswith(prefix):
            rest = lines[i][len(prefix):]
            if rest in ("[", "{"):
                close = {"[": "]", "{": "}"}[rest]
                j = next(k for k in range(i + 1, span[1]) if lines[k] in (indent + close, indent + close + ","))
                return (i + 1, j + 1)
            return (i + 1, i + 1)
    return None


def load_format_sources(ctx):
    from scripts.ui.mapped_formats import load_sources
    return load_sources(ctx)


def legacy_load_format_sources(ctx):
    """XML·JSON-LD 표본을 읽고 장소마다 원본 줄 조각과 필드 대응표를 만든다."""
    from lxml import etree  # requirements.txt: lxml==6.1.3

    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    xml_text = (ROOT / XML_SAMPLE).read_text(encoding="utf-8")
    xlines = xml_text.split("\n")
    root = etree.fromstring(xml_text.encode("utf-8"), parser)
    NS = "{urn:jdt:place-data:1.0}"
    L = lambda e: etree.QName(e).localname  # noqa: E731
    need(root.get("contractManifestSha256") == ctx["contract_manifest_sha256"], "XML 표본의 계약 해시가 현재 계약과 다름")

    # 이번 생성 때 다시 검증한다(lxml, 네트워크·엔터티 해석 끔). 검사 로그(X03·J20)도 함께 보인다.
    validation = {"dtd": None, "xsd": None}
    try:
        xsd = etree.XMLSchema(etree.parse(str(ROOT / XML_XSD), parser))
        validation["xsd"] = "PASS" if xsd.validate(root) else "FAIL"
        dtd = etree.DTD(str(ROOT / XML_DTD))
        validation["dtd"] = "PASS" if dtd.validate(root) else "FAIL"
    except (etree.XMLSchemaParseError, etree.DTDParseError, OSError) as e:  # 검증기를 못 만들면 '미연결'로 둔다
        validation["error"] = type(e).__name__

    selected = [(e.get("place"), e.text or "", e.sourceline) for e in root.iter(NS + "selected")]
    sample_ids = sorted(pid for pid, _, _ in selected)
    reasons = {pid: text for pid, text, _ in selected}
    jm = jsonld_selection()
    need(sorted(jm) == sample_ids, "XML 표본과 JSON-LD 표본의 장소가 다름")

    records_el = {e.get("id"): e for e in root.iter(NS + "sourceRecord")}
    places_el = {e.get("id"): e for e in root.iter(NS + "place")}
    catalog_el = {e.get("name"): e for e in root.iter(NS + "condition") if e.getparent() is not None and L(e.getparent()) == "conditionCatalog"}
    spatial_group = next(root.iter(NS + "spatialRelations"))
    spatial_el = list(root.iter(NS + "spatialRelation"))
    eval_el = list(root.iter(NS + "matchEvaluation"))
    cand_el = list(root.iter(NS + "matchCandidate"))

    jtext = (ROOT / JSONLD_SAMPLE).read_text(encoding="utf-8")
    jlines = jtext.split("\n")
    jdoc = json.loads(jtext)
    graph = jdoc["@graph"]
    spans = json_spans(jlines, "    ")
    need(len(spans) == len(graph), "JSON-LD 노드 줄 범위 수가 노드 수와 다름")
    node_span = {}
    for node, sp in zip(graph, spans):
        body = "\n".join(jlines[sp[0] - 1: sp[1]]).rstrip(",")
        need(json.loads(body) == node, f"JSON-LD 노드 줄 범위가 내용과 다름 {node.get('@id')}")
        node_span[node["@id"]] = sp
    nodes = {n["@id"]: n for n in graph}

    fragments, field_maps = {}, {}
    for pid in sample_ids:
        pe = places_el[pid]
        recs = [sl.get("record") for sl in pe.iter(NS + "sourceLink")]
        xs = {"root": [(3, 3)], "selected": [], "place": [element_span(xlines, pe, "place")], "records": [], "catalog": [],
              "spatial": [], "evaluations": [], "candidates": []}
        xs["selected"] = [(ln, ln) for p_, _, ln in selected if p_ == pid]
        for k in recs:
            xs["records"].append(element_span(xlines, records_el[k], "sourceRecord"))
        defaulted = [a for a in ctx["assertions"][pid].values() if a["resolution_rule"] == "NO_OBSERVATION"]
        if defaulted:
            pick = "OPERATING_HOURS" if any(a["condition"] == "OPERATING_HOURS" for a in defaulted) else sorted(a["condition"] for a in defaulted)[0]
            xs["catalog"].append(element_span(xlines, catalog_el[pick], "condition"))
        rel = [e for e in spatial_el if pid in (e.get("subject"), e.get("object"))]
        if rel:
            xs["spatial"].append((spatial_group.sourceline, spatial_group.sourceline))
            xs["spatial"] += [element_span(xlines, e, "spatialRelation") for e in rel]
        xs["evaluations"] = [element_span(xlines, e, "matchEvaluation") for e in eval_el if e.get("subject") in recs]
        xs["candidates"] = [element_span(xlines, e, "matchCandidate") for e in cand_el
                            if e.get("left") in recs or e.get("right") in recs]
        all_x = sorted({sp for v in xs.values() for sp in v})
        xml_snippets = [{"start": a, "end": b, "text": "\n".join(xlines[a - 1: b])} for a, b in all_x]

        # 장소 노드와 그 노드가 가리키는 노드
        pnode = next(n for n in graph if n.get("@type") == "Place" and n.get("identifier") == pid)
        piri = pnode["@id"]
        rec_iris = set(pnode.get("hasSourceRecord", []))
        rel_nodes = [n for n in graph if n.get("@type") == "SpatialRelation" and piri in (n.get("relationSubject"), n.get("relationObject"))]
        cand_nodes = [n for n in graph if n.get("@type") == "MatchCandidate"
                      and (n.get("candidateLeft") in rec_iris or n.get("candidateRight") in rec_iris)]
        act = sorted({n["wasGeneratedBy"] for n in rel_nodes if isinstance(n.get("wasGeneratedBy"), str)})
        want = [piri] + sorted(rec_iris) + [pnode["inAdminArea"], pnode["category"]] + [n["@id"] for n in rel_nodes] \
            + [n["@id"] for n in cand_nodes] + [a for a in act if a in nodes]
        js = {"header": [(1, 3)], "place": [node_span[piri]],
              "records": [node_span[i] for i in sorted(rec_iris)],
              "admin": [node_span[pnode["inAdminArea"]]], "concept": [node_span[pnode["category"]]],
              "spatial": [node_span[n["@id"]] for n in rel_nodes] + [node_span[a] for a in act if a in node_span],
              "candidates": [node_span[n["@id"]] for n in cand_nodes]}
        need(all(i in node_span for i in want), f"JSON-LD 관련 노드 줄 범위 없음 {pid}")
        all_j = sorted({sp for v in js.values() for sp in v})
        jsonld_snippets = [{"start": a, "end": b, "text": "\n".join(jlines[a - 1: b])} for a, b in all_j]

        field_maps[pid] = field_map(pe, pnode, xlines, jlines, xs, js, NS)
        fragments[pid] = {"xml": xml_snippets, "jsonld": jsonld_snippets}

    return {"sample_ids": sample_ids, "reasons": reasons, "fragments": fragments, "field_maps": field_maps,
            "validation": validation, "xml_root": {"contractVersion": root.get("contractVersion"),
                                                   "contractManifestSha256": root.get("contractManifestSha256"),
                                                   "scope": root.get("scope"), "namespace": "urn:jdt:place-data:1.0"},
            "jsonld_context": jdoc["@context"]}


def jsonld_selection():
    jm = json.loads((ROOT / JSONLD_MANIFEST).read_text(encoding="utf-8"))
    sel = next(o for o in jm["outputs"] if o["path"] == JSONLD_SAMPLE)["selection"]
    return [s["place_id"] for s in sel]


def xml_line(xlines, span, pattern):
    """span 안에서 pattern이 처음 나오는 줄."""
    for i in range(span[0] - 1, span[1]):
        if pattern in xlines[i]:
            return [(i + 1, i + 1)]
    return []


def xml_child_span(xlines, span, localname):
    start = next((i for i in range(span[0] - 1, span[1]) if xlines[i].lstrip().startswith(f"<{localname}")), None)
    if start is None:
        return []
    line = xlines[start]
    if line.strip().endswith("/>") or line.strip().endswith(f"</{localname}>"):
        return [(start + 1, start + 1)]
    indent = line[: len(line) - len(line.lstrip(" "))]
    end = next(i for i in range(start + 1, span[1]) if xlines[i] == f"{indent}</{localname}>")
    return [(start + 1, end + 1)]


def field_map(pe, pnode, xlines, jlines, xs, js, NS):  # noqa: N803
    """핸드오프 5.7 대응표. 줄 범위는 원본 파일의 줄 번호다. '같음' 행은 값을 직접 대조한다."""
    pspan, jspan = xs["place"][0], js["place"][0]
    jk = lambda key: [s] if (s := json_key_span(jlines, jspan, key, "      ")) else []  # noqa: E731
    loc = pe.find(NS + "location")
    x_obs_text = [(e.sourceline, e.sourceline) for e in pe.iter(NS + "observation") if (e.text or "").strip()]
    j_obs = []
    for i in range(jspan[0] - 1, jspan[1]):
        if jlines[i].strip().startswith('"observationId"'):
            j_obs.append((i + 1, i + 1))
    x_assert = {(a.get("condition"), a.get("status"), a.get("reason"), a.get("qualifier") or "", a.get("conflict"), a.get("rule"))
                for a in pe.iter(NS + "assertion")}
    j_assert = {(c["conditionType"], c["conditionStatus"], c["reasonCode"], c.get("qualifier", ""), c["conflict"], c["resolutionRule"])
                for c in pnode.get("hasCondition", [])}
    name_el = pe.find(NS + "name")
    addr_el = pe.find(NS + "address")
    rows = [
        ("장소 ID", "place/@id", "identifier", "같음", xml_line(xlines, pspan, "<place id="), jk("identifier"),
         pe.get("id") == pnode.get("identifier")),
        ("장소 IRI", "place/@iri", "@id(상대 IRI)", "표현 다름", xml_line(xlines, pspan, "<place id="), [(jspan[0] + 1, jspan[0] + 1)], None),
        ("장소 상태", "place/@status", "placeStatus", "같음", xml_line(xlines, pspan, "<place id="), jk("placeStatus"),
         pe.get("status") == pnode.get("placeStatus")),
        ("기준 원천", "place/@type, @anchorRecord", "anchorSourceRecord", "표현 다름", xml_line(xlines, pspan, "<place id="),
         jk("anchorSourceRecord"), None),
        ("이름", "name", "name(@language ko)", "같음", xml_child_span(xlines, pspan, "name"), jk("name"),
         (name_el.text or "") == pnode.get("name")),
        ("분류", "category/@concept + 본문 라벨", "category → Concept notation·prefLabel", "표현 다름",
         xml_child_span(xlines, pspan, "category"), jk("category") + js["concept"], None),
        ("주소", "address", "address", "같음", xml_child_span(xlines, pspan, "address"), jk("address"),
         (addr_el.text if addr_el is not None else None) == pnode.get("address")),
        ("행정구역", "region/@code·@level", "inAdminArea → AdminArea identifier·adminLevel", "표현 다름",
         xml_child_span(xlines, pspan, "region"), jk("inAdminArea") + js["admin"], None),
        ("좌표", "location/@lat·@lng", "latitude·longitude", "같음", xml_child_span(xlines, pspan, "location"),
         jk("latitude") + jk("longitude"),
         (loc is None and "latitude" not in pnode) or (loc is not None and loc.get("lat") == pnode.get("latitude")
                                                      and loc.get("lng") == pnode.get("longitude"))),
        ("좌표계 상태", "location/@crs", "crsStatus", "같음", xml_child_span(xlines, pspan, "location"), jk("crsStatus"),
         (loc is None and "crsStatus" not in pnode) or (loc is not None and loc.get("crs") == pnode.get("crsStatus"))),
        ("위치 계산 가능", "없음(location 유무로만)", "routable", "JSON-LD에만", [], jk("routable"), None),
        ("원천 연결", "sourceLink/@record·@basis·@decision·@evidence", "hasSourceRecord", "XML이 더 많음",
         xml_child_span(xlines, pspan, "sourceLinks"), jk("hasSourceRecord"), None),
        ("원천 레코드", "sourceRecord/@lifecycle·@cleanRowSha1, name", "SourceRecord datasetId·cleanFile·cleanRowId·cleanRowSha1·sourceNaturalId·lifecycle",
         "표현 다름", xs["records"], js["records"], None),
        ("조건 판정", "assertion/@condition·@status·@reason·@qualifier·@conflict·@rule",
         "ConditionAssertion conditionType·conditionStatus·reasonCode·qualifier·conflict·resolutionRule·observationCount", "같음",
         xml_child_span(xlines, pspan, "conditions"), jk("hasCondition"), x_assert == j_assert),
        ("조건 원문 값", "observation 본문·@field", "observationId만", "XML에만", x_obs_text[:40], j_obs[:40], None),
        ("기본 판정", "conditionCatalog/condition/appliesTo@defaultStatus", "없음", "XML에만", xs["catalog"], [], None),
        ("출처", "observation/@record, sourceLink/@record", "wasDerivedFrom", "표현 다름",
         xml_child_span(xlines, pspan, "sourceLinks"), jk("wasDerivedFrom"), None),
        ("근처 주차장", "spatialRelation/@subject·@object·@distanceM·@rank·@crs + 묶음 속성",
         "SpatialRelation(+ evidence, radiusM, wasGeneratedBy → Activity)", "표현 다름", xs["spatial"], js["spatial"], None),
        ("동일 장소 후보", "matchCandidate + scores + legacy", "MatchCandidate(distanceM, nameSimilarity)", "XML이 더 많음",
         xs["candidates"], js["candidates"], None),
        ("매칭 평가", "matchEvaluation", "없음", "XML에만", xs["evaluations"], [], None),
        ("범위 밖 레코드", "sourceRecord@lifecycle=\"OUT_OF_SCOPE\" + exclusion", "없음", "XML에만", [], [], None),
        ("계약 버전", "루트 @contractVersion·@contractManifestSha256", "없음", "XML에만", xs["root"], [], None),
        ("표본 선정 이유", "sampleSelection/selected", "없음", "XML에만", xs["selected"], [], None),
    ]
    out = []
    for info, xp, jp, cmp_, xl, jl, check in rows:
        out.append({"info": info, "xml": xp, "jsonld": jp, "compare": cmp_,
                    "xml_lines": [list(s) for s in xl], "jsonld_lines": [list(s) for s in jl],
                    "value_check": None if check is None else ("같은 값" if check else "값 다름")})
    return out


# ───────────────────────── 데이터 묶음 하나(full·sample) ─────────────────────────
def build_dataset(ctx, dataset):
    d = ctx["data"]
    scope_ids = set(ctx["sample_ids"]) if dataset == "sample" else set(ctx["places_by_id"])
    places = [p for p in d["places"] if p["place_id"] in scope_ids]
    files = {}

    summaries = [place_summary(ctx, p) for p in places]
    by_id = {s["place_id"]: s for s in summaries}
    files["places-index.json"] = {"schema": SCHEMA, "dataset": dataset, "count": len(summaries), "places": summaries}
    details = {}
    for p in places:
        det = place_detail(ctx, p, by_id[p["place_id"]], scope_ids)
        details[p["place_id"]] = det
        files[f"places/{p['place_id']}.json"] = det

    # 데이터셋
    rec_count = Counter(r["dataset_id"] for r in d["source_records"])
    gunsan_legal = sum(1 for c, r in ctx["legal_dong"].items() if r["sigungu_code"] == "52130")
    ds_rows = []
    for c in ctx["catalog"]:
        did = c["dataset_id"]
        if did in rec_count:
            gc, basis = rec_count[did], "공식 원천 레코드 수(data/contract/source_records.csv)"
        elif did == LEGAL_DONG_DATASET:
            gc, basis = gunsan_legal, "군산시 법정동 코드 수(시군구 코드 52130, 정규화본)"
        else:
            gc, basis = None, "장소로 등록하지 않은 검증용 표본"
        m = re.search(r"https?://[^\s(;]+", c["portal_url"])
        ds_rows.append({**c, "gunsan_count": gc, "gunsan_count_basis": basis, "license_status": license_status(c["license"]),
                        "portal_href": m.group(0) if m else None,
                        "portal_status": "unconfirmed" if "미확인" in c["portal_url"] else "stated",
                        "place_registered": did in rec_count})
    files["datasets.json"] = {"schema": SCHEMA, "rows": ds_rows}

    # 연결 관계(데이터 → 연결 관계)
    def pname(pid):
        return ctx["places_by_id"][pid]["name"] if pid in scope_ids else None
    shared = [l for l in d["place_source_links"] if l["link_basis"] == "SHARED_CONTENT_ID" and l["place_id"] in scope_ids]
    files["links/source-links.json"] = {"schema": SCHEMA, "rows": [
        {"place_id": l["place_id"], "place_name": pname(l["place_id"]), "source_record_key": l["source_record_key"],
         "source": l["source_record_key"].split(":")[0], "record_name": ctx["record_by_key"][l["source_record_key"]]["name"],
         "link_basis": l["link_basis"], "decision_source": l["decision_source"], "link_status": l["link_status"],
         "evidence": l["evidence"]} for l in shared]}
    cand_rows = []
    for c in d["match_candidates"]:
        lp, rp = ctx["place_by_record"][c["left_record"]], ctx["place_by_record"][c["right_record"]]
        if lp not in scope_ids and rp not in scope_ids:
            continue
        cand_rows.append({**{k: c[k] for k in c}, "left_place_id": lp, "left_name": pname(lp), "right_place_id": rp,
                          "right_name": pname(rp)})
    files["links/identity-candidates.json"] = {"schema": SCHEMA, "rows": cand_rows}
    eval_rows = []
    for e in d["match_evaluations"]:
        sp = ctx["place_by_record"][e["subject_record"]]
        if sp in scope_ids:
            eval_rows.append({**{k: e[k] for k in e}, "subject_place_id": sp, "subject_name": pname(sp)})
    files["links/evaluations.json"] = {"schema": SCHEMA, "rows": eval_rows}
    near_rows = [{"relation_id": s["relation_id"], "subject_place_id": s["subject_place_id"], "subject_name": pname(s["subject_place_id"]),
                  "object_place_id": s["object_place_id"], "object_name": pname(s["object_place_id"]), "rank": int(s["rank"]),
                  "distance_m": s["distance_m"], "crs_status": s["crs_status"]}
                 for s in d["spatial_relations"] if s["subject_place_id"] in scope_ids]
    files["links/parking-nearby.json"] = {"schema": SCHEMA, "rows": near_rows, "constants": ctx["relation_constants"],
                                          "evidence_by_rank": ctx["relation_evidence_by_rank"]}

    # 조건 집계: 판정에서 다시 세고, 전체 묶음이면 계약의 condition_coverage.csv와 대조한다.
    cov_rows = []
    contract_cov = {r["condition"]: r for r in d["condition_coverage"]}
    for cond in [r["condition"] for r in d["condition_coverage"]]:
        appl = [p for p in places if C.is_applicable(cond, p["anchor_source"])]
        counts = Counter(ctx["assertions"][p["place_id"]][cond]["status"] for p in appl)
        row = {"condition": cond, "group": C.condition_group(cond),
               "item": cond.split(".", 1)[1] if "." in cond else None,
               "applies_to": contract_cov[cond]["applies_to"],
               "applicable_places": len(appl),
               "applicable_by_source": {s: sum(1 for p in appl if p["anchor_source"] == s) for s in ("tourapi", "foodservice", "parking")},
               "excluded_places": len(places) - len(appl), "excluded_reason": contract_cov[cond]["excluded_reason"],
               "counts": {s: counts.get(s, 0) for s in C.CONDITION_STATUS}}
        if dataset == "full":
            cc = contract_cov[cond]
            need(int(cc["applicable_places"]) == row["applicable_places"] and int(cc["excluded_places"]) == row["excluded_places"]
                 and all(int(cc[s]) == row["counts"][s] for s in C.CONDITION_STATUS),
                 f"조건 집계가 계약 condition_coverage.csv와 다름 {cond}")
        cov_rows.append(row)
    place_level = {}
    for key, getter in (("PET_ACCOMPANY", lambda s: s["cond"].get("PET_ACCOMPANY", {}).get("status")),
                        ("ACCESSIBILITY", lambda s: s["cond"].get("ACCESSIBILITY", {}).get("summary")),
                        ("PUBLIC_PARKING_WITHIN_300M", lambda s: s["cond"].get("PUBLIC_PARKING_WITHIN_300M", {}).get("status")),
                        ("OPERATING_HOURS", lambda s: s["cond"].get("OPERATING_HOURS", {}).get("status"))):
        vals = [getter(s) for s in summaries]
        applicable = [v for v in vals if v]
        place_level[key] = {"applicable_places": len(applicable), "excluded_places": len(vals) - len(applicable),
                            "counts": {s: sum(1 for v in applicable if v == s) for s in C.CONDITION_STATUS}}
    pet_q = Counter(s["cond"]["PET_ACCOMPANY"]["qualifier"] for s in summaries
                    if s["cond"].get("PET_ACCOMPANY", {}).get("status") == "MET")
    files["coverage.json"] = {"schema": SCHEMA, "dataset": dataset, "conditions": cov_rows, "place_level": place_level,
                              "pet_met_qualifiers": dict(sorted(pet_q.items())),
                              "source": "data/contract/condition_assertions.csv(장소 단위 판정) · 전체 묶음은 condition_coverage.csv와 대조"}

    # 컬럼 명세, 품질·검증
    files["columns.json"] = {"schema": SCHEMA, "source": COLUMN_DICTIONARY, "rows": [
        {k: r[k] for k in ("dataset_id", "column_order", "column_name", "korean_name", "logical_type", "null_rate", "unique_count",
                           "linking_key", "source_column", "transformation", "description", "verification_status", "stage",
                           "file_path")} for r in ctx["column_dictionary"]]}
    km = ctx["k_metrics"]
    pairs = []
    for dsn in sorted({r["dataset"] for r in km}):
        for key, (hold, check, check_label) in K_METRIC_PAIRS.items():
            h = next((r for r in km if r["dataset"] == dsn and r["key"] == key and r["metric"] == hold), None)
            v = next((r for r in km if r["dataset"] == dsn and r["key"] == key and r["metric"] == check), None)
            if h or v:
                pairs.append({"dataset": dsn, "key": key, "holding": h, "validation": v, "validation_label": check_label})
    files["quality.json"] = {"schema": SCHEMA, "logs": ctx["check_logs"], "k_metric_pairs": pairs, "k_metrics": km,
                             "k_metrics_path": K_METRICS}

    # 표현 비교
    fs = ctx["formats_src"]
    fmt_ids = [pid for pid in fs["sample_ids"] if pid in scope_ids]
    files["formats/index.json"] = {"schema": SCHEMA, "places": [
        {"place_id": pid, "name": ctx["places_by_id"][pid]["name"], "reason": fs["reasons"][pid]} for pid in fmt_ids]}
    meta_fmt = {"xml_file": XML_SAMPLE, "xml_sha256": sha256_file(XML_SAMPLE), "xml_contract_version": fs["xml_root"]["contractVersion"],
                "xml_manifest_sha256": fs["xml_root"]["contractManifestSha256"], "xml_namespace": fs["xml_root"]["namespace"],
                "xsd": XML_XSD, "dtd": XML_DTD, "jsonld_file": JSONLD_SAMPLE, "jsonld_sha256": sha256_file(JSONLD_SAMPLE),
                # The canonical JSON-LD embeds its context as an object (since 11d81ff). The screen shows a label, never the object.
                "jsonld_context": fs["jsonld_context"] if isinstance(fs["jsonld_context"], str) else "문서에 포함(같은 내용: " + JSONLD_CONTEXT + ")",
                "jsonld_context_protected": isinstance(fs["jsonld_context"], dict) and fs["jsonld_context"].get("@protected") is True,
                "jsonld_context_file": JSONLD_CONTEXT,
                "validation": {"generated": fs["validation"],
                               "logs": [{"check_id": r["check_id"], "result": r["result"], "item": r["item"], "detail": r["detail"],
                                         "log": lg["path"]}
                                        for lg in ctx["check_logs"] for r in lg["rows"]
                                        if (lg["id"], r["check_id"]) in (("xml", "X03"), ("jsonld", "MAP01"))]}}
    for pid in fmt_ids:
        files[f"formats/{pid}.json"] = {"schema": SCHEMA, "place_id": pid, "name": ctx["places_by_id"][pid]["name"],
                                        "xml": fs["fragments"][pid]["xml"], "jsonld": fs["fragments"][pid]["jsonld"],
                                        "field_map": fs["field_maps"][pid], "meta": meta_fmt}

    # 홈
    def ex(status, pid, cond):
        if pid is None:
            return {"status": status, "place_id": None, "count": place_level[cond]["counts"][status]}
        det = details[pid]
        cv = next(c for c in det["conditions"] if c["condition"] == cond)
        need(cv["status"] == status, f"홈 상태 예의 실제 상태가 다름 {pid} {cond}")
        return {"status": status, "place_id": pid, "name": det["name"], "condition": cond, "reason": cv["reason"],
                "qualifier": cv.get("qualifier", ""),
                "raw_values": [o["raw_value"] for o in cv.get("observations", []) if o["raw_value"]]}
    home = {"schema": SCHEMA, "hero": details[HOME_HERO_PLACE], "links_place": details[HOME_LINKS_PLACE],
            "frame": [by_id[pid] for pid in HOME_FRAME_PLACES],
            "status_examples": [ex(*e) for e in HOME_STATUS_EXAMPLES]}
    files["home.json"] = home

    # 메타
    cat_count = Counter(s["category"]["concept"] for s in summaries)
    categories = [{"concept": cid, "label": lab, "parent": par, "group": concept_group(cid, par), "count": cat_count[cid]}
                  for cid, (lab, par) in sorted(ctx["categories"].items()) if cat_count.get(cid)]
    area_count = Counter(s["area"]["group_code"] for s in summaries)
    areas = [{"code8": g, "label": next(s["area"]["group_label"] for s in summaries if s["area"]["group_code"] == g), "count": n}
             for g, n in sorted(area_count.items(), key=lambda kv: (kv[0] is None, kv[0] or "")) if g]
    scope = Counter(p["anchor_source"] for p in places)
    full_scope = Counter(p["anchor_source"] for p in d["places"])
    features = [
        {"id": "datasets", "route": "/data/datasets", "label": "데이터셋", "status": "live", "stage": None, "needs": []},
        {"id": "links", "route": "/data/links", "label": "연결 관계", "status": "live", "stage": None, "needs": []},
        {"id": "formats", "route": "/data/formats", "label": "표현 비교", "status": "live", "stage": None, "needs": []},
        {"id": "coverage", "route": "/data/coverage", "label": "조건 집계", "status": "live", "stage": None,
         "needs": [], "source": "data/contract/condition_coverage.csv"},
        {"id": "columns", "route": "/data/columns", "label": "컬럼 명세", "status": "live", "stage": None,
         "needs": [], "source": COLUMN_DICTIONARY},
        {"id": "quality", "route": "/data/quality", "label": "품질·검증", "status": "live", "stage": None,
         "needs": [], "source": "; ".join([lg[2] for lg in CHECK_LOGS] + [K_METRICS])},
    ] + [{"status": "planned", **f, "model": {"classes": C.KG_CLASSES,
                                               "properties": {k: list(v) for k, v in C.KG_PROPERTIES.items()},
                                               "rules": C.KG_RULES}} for f in PLANNED_FEATURES]
    meta = {
        "schema": SCHEMA, "schema_version": SCHEMA_VERSION, "dataset": dataset,
        "contract_version": C.CONTRACT_VERSION, "contract_manifest_sha256": ctx["contract_manifest_sha256"],
        "scope": {"places": len(places), "tourapi": scope.get("tourapi", 0), "foodservice": scope.get("foodservice", 0),
                  "parking": scope.get("parking", 0),
                  "source_records": sum(len(ctx["links_by_place"][p["place_id"]]) for p in places),
                  "with_location": sum(1 for s in summaries if s["location"])},
        "full_scope": {"places": len(d["places"]), "tourapi": full_scope["tourapi"], "foodservice": full_scope["foodservice"],
                       "parking": full_scope["parking"]},
        "condition_denominators": {k: v["applicable_places"] for k, v in place_level.items()},
        "status_counts": {k: v["counts"] for k, v in place_level.items()},
        "retrieved_at": {s: ctx["catalog_by_id"][C.SOURCES[s]["dataset_id"]]["retrieved_at"] for s in SOURCE_ORDER},
        "sources": {s: {"dataset_id": C.SOURCES[s]["dataset_id"], "clean": "data/clean/" + C.SOURCES[s]["clean"]} for s in SOURCE_ORDER},
        "categories": categories,
        "areas": areas,
        "area_unknown_count": area_count.get(None, 0),
        "acc_groups": [{"id": gid, "label": glab, "items": [{"field": f, "label": ctx["acc_names"][f][0],
                                                             "verification": ctx["acc_names"][f][1]} for f in items]}
                       for gid, glab, items in ACC_GROUPS],
        "features": features,
        "sample_place_ids": ctx["sample_ids"],
        "relation_constants": ctx["relation_constants"],
        "relation_evidence_by_rank": ctx["relation_evidence_by_rank"],
        # 근거 펼침의 "사유를 쉬운 말로"는 계약 정의(jdt_contract.py)의 설명을 그대로 쓴다.
        "reason_codes": C.REASON_CODES,
        "resolution_rules": C.RESOLUTION_RULES,
        "condition_status": C.CONDITION_STATUS,
        "images": {"shown": sum(1 for s in summaries if s["image_thumb"]),
                   "status_counts": dict(sorted(Counter((det["image_status"] or {}).get("status", "not_tourapi")
                                                        for det in details.values()).items()))},
        "inputs": ctx["inputs"],
        "notes": [
            "장소·조건·관계의 사실 원본은 data/entities.json(매핑어휘표 RDF)이다. 계약·정제 CSV는 원문 근거와 검토 이력으로만 사용한다.",
            "derived=default는 관측이 없어 계약의 기본 규칙(resolution_rule=NO_OBSERVATION)으로 정한 판정이다.",
            "무장애 요약(summary)은 화면 표시용이다. 계약 판정은 항목별 ACCESSIBILITY.<항목>이다.",
            "사진은 https 주소이고 공공누리 유형(Type1·Type3)이 확인된 것만 보낸다. 나머지는 image=null, image_status에 사유.",
            "생성 시각·Git HEAD는 build.json에 둔다. 이 파일은 같은 입력이면 같은 바이트다.",
        ],
    }
    files["meta.json"] = meta
    return files


def write_dataset(files: dict, target: Path) -> dict:
    """한 묶음을 임시 폴더에 쓰고 바꿔 넣는다. 파일별 해시로 output_digest를 만든다."""
    target = target.resolve()
    tmp = target.with_name(target.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    digests = []
    sizes = {}
    meta = files.pop("meta.json")
    for rel in sorted(files):
        b = dumps(files[rel])
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
        digests.append(f"{rel}\t{sha256_bytes(b)}")
        sizes[rel] = len(b)
    meta["output_files"] = len(digests) + 1
    meta["output_digest"] = sha256_bytes("\n".join(digests).encode("utf-8"))
    idx = dumps(files["places-index.json"])
    meta["places_index_bytes"] = {"raw": len(idx), "gzip": len(gzip.compress(idx, compresslevel=9, mtime=0))}
    (tmp / "meta.json").write_bytes(dumps(meta))
    if target.exists():
        shutil.rmtree(target)
    tmp.rename(target)
    return {"files": meta["output_files"], "digest": meta["output_digest"], "index_bytes": meta["places_index_bytes"],
            "bytes": sum(sizes.values())}


def main(argv=None):
    ap = argparse.ArgumentParser(description="UI-V0 화면 데이터 생성")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="출력 폴더(기본 data/export/ui/v0)")
    args = ap.parse_args(argv)
    out = args.out.resolve()
    if out == DEFAULT_OUT.resolve():
        need(str(out).startswith(str(EXPORT_ROOT.resolve())), "출력 경로 확인 실패")
    try:
        ctx = load_context()
        built = {ds: build_dataset(ctx, ds) for ds in DATASETS}
    except (UIDataError, CD.ContractDataError) as e:
        print(f"[실패] 화면 데이터를 만들지 않았습니다: {e}")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    stats = {}
    for ds, files in built.items():
        stats[ds] = write_dataset(files, out / ds)
    build = {"schema": SCHEMA, "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "command": COMMAND, "generator": "scripts/ui/build_ui_data.py", "git": git_head(),
             "python": platform.python_version(), "datasets": stats,
             "note": "실행할 때마다 바뀌는 값만 둔다. 화면 데이터의 내용은 각 묶음의 meta.json output_digest로 비교한다."}
    for ds in DATASETS:
        (out / ds / "build.json").write_bytes(dumps(build))
    for ds, s in stats.items():
        print(f"  {ds:6s} 파일 {s['files']:>5,}개  {s['bytes'] / 1e6:6.1f}MB  places-index {s['index_bytes']['raw'] / 1e3:,.0f}KB"
              f"(gzip {s['index_bytes']['gzip'] / 1e3:,.0f}KB)  digest {s['digest'][:12]}")
    print(f"계약 v{C.CONTRACT_VERSION} → {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
