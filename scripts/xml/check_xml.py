"""
scripts/xml/check_xml.py
-------------------------
S3-A XML 검사. 정상 사례와 일부러 망가뜨린 사례를 함께 시험한다. 기준을 낮춰 통과시키지 않는다.

  logs/s3a_xml/xml_check.csv        검사 X01~X20 결과
  logs/s3a_xml/negative_cases.csv   망가뜨린 XML 사례마다 DTD·XSD·의미 검사가 막았는지(검증 범위와 한계의 근거)
종료코드: FAIL이 하나라도 있으면 1

사용: py -I -X utf8 scripts/xml/check_xml.py
"""

import copy
import csv
import hashlib
import html
import io
import json
import random
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.xml import build_xml as BX  # noqa: E402
from scripts.xml import jdt_xml as X  # noqa: E402
from scripts.xml import transform_xml as TX  # noqa: E402

LOG = ROOT / "logs" / "s3a_xml"
NSM = {"j": X.NS}
results, cases = [], []


def record(cid, item, ok, detail):
    results.append({"check_id": cid, "item": item, "result": "PASS" if ok else "FAIL", "detail": detail})


contract = CD.load()
SHA = BX.contract_manifest_sha256()
SAMPLE_BYTES = X.SAMPLE_XML.read_bytes()
FULL_BYTES = X.FULL_XML.read_bytes()


def layers(data: bytes, against=None) -> tuple:
    """(DTD 오류 목록, XSD 오류 목록, 의미 문제 목록). 구조가 깨져 되읽을 수 없으면 의미 쪽은 ['되읽기 실패']."""
    tree = X.parse(data)
    dtd, xsd = X.validate(tree, X.load_dtd()), X.validate(tree, X.load_xsd())
    try:
        sem = X.semantic_problems(X.read_tables(tree), contract if against is None else against)
    except Exception as e:  # 구조가 깨진 문서는 되읽지 못할 수 있다
        sem = [f"되읽기 실패: {type(e).__name__}"]
    return dtd, xsd, sem


def mutate(fn, base=SAMPLE_BYTES) -> bytes:
    tree = X.parse(base)
    fn(tree.getroot())
    return etree.tostring(tree, xml_declaration=True, encoding="UTF-8")


def one(root, path):
    return root.xpath(path, namespaces=NSM)[0]


# X01 실행 환경과 안전한 파서 설정
def x01():
    X.safe_parser()
    ok = etree.LXML_VERSION >= (5, 0, 0, 0) and bool(X.load_dtd()) and bool(X.load_xsd())
    record("X01", "XML 처리 환경", ok,
           f"lxml {'.'.join(map(str, etree.LXML_VERSION[:3]))}, libxml2 {'.'.join(map(str, etree.LIBXML_VERSION))}; "
           f"파서는 엔터티 치환·네트워크·DTD 자동 로드를 끈다(동작은 X14가 시험); DTD "
           f"{X.DTD_PATH.relative_to(ROOT).as_posix()}·XSD {X.XSD_PATH.relative_to(ROOT).as_posix()} 로드 성공")


# X02 파싱과 네임스페이스
def x02():
    bad = []
    for name, data in (("sample", SAMPLE_BYTES), ("full", FULL_BYTES)):
        tree = X.parse(data)
        root = tree.getroot()
        tags = Counter(etree.QName(e).namespace for e in root.iter() if isinstance(e.tag, str))
        if set(tags) != {X.NS}:
            bad.append(f"{name} 네임스페이스 {dict(tags)}")
        if root.nsmap != {None: X.NS, "xsi": X.XSI} or root.get(f"{{{X.XSI}}}schemaLocation") != X.XSD_LOCATION:
            bad.append(f"{name} 루트 선언")
        if tree.docinfo.system_url != X.DTD_SYSTEM_ID or tree.docinfo.encoding.upper() != "UTF-8":
            bad.append(f"{name} DOCTYPE·인코딩")
        if any(a for e in root.iter() if isinstance(e.tag, str) for a in e.attrib if a.startswith("{") and e is not root):
            bad.append(f"{name} 네임스페이스 붙은 속성")
    full_root = X.parse(FULL_BYTES).getroot()
    n_el = sum(1 for e in full_root.iter() if isinstance(e.tag, str))
    record("X02", "XML 파싱·네임스페이스", not bad,
           f"표본·전체 모두 파싱 성공; 모든 요소가 {X.NS}에 속함(접두어 없는 기본 네임스페이스), 루트에 xsi:schemaLocation, "
           f"DOCTYPE SYSTEM \"{X.DTD_SYSTEM_ID}\", UTF-8; 속성은 네임스페이스 없음; 전체 XML 요소 {n_el:,}개; 문제 {bad}")


# X03 정상 XML의 DTD·XSD·의미 검사
def x03():
    out = {}
    for name, data in (("표본", SAMPLE_BYTES), ("전체", FULL_BYTES)):
        t = time.perf_counter()
        dtd, xsd, sem = layers(data)
        out[name] = (len(dtd), len(xsd), len(sem), round(time.perf_counter() - t, 1))
    record("X03", "정상 XML의 DTD·XSD·의미 검사", all(v[:3] == (0, 0, 0) for v in out.values()),
           f"(DTD 오류, XSD 오류, 의미 문제, 초) {out}")


# X04·X05 망가뜨린 XML: 층별로 막는지
NEG = []


def case(cid, desc, expect, fn):
    """expect: DTD·XSD·의미 검사 각각 막아야 하면 'F', 통과해야 하면 'P'(그 층으로는 표현할 수 없는 제약)."""
    NEG.append((cid, desc, expect, fn))


def _rename_place(root, old, new):
    one(root, f"//j:place[@id='{old}']").set("id", new)
    for e in root.xpath(f"//j:selected[@place='{old}']", namespaces=NSM):
        e.set("place", new)


def _first_place(root, ptype):
    return root.xpath(f"//j:place[@type='{ptype}']", namespaces=NSM)[0]


case("N01", "필수 속성 누락(place@anchorRecord)", "FF-", lambda r: _first_place(r, "tourapi").attrib.pop("anchorRecord"))
case("N02", "요소 순서 위반(category를 name 앞으로)", "FF-",
     lambda r: (lambda p: p.insert(0, p.find(X.q("category"))))(_first_place(r, "tourapi")))
case("N03", "선언되지 않은 요소(place 안 extra)", "FF-",
     lambda r: _first_place(r, "tourapi").append(etree.Element(X.q("extra"))))
case("N04", "조건 상태 열거형 위반(SATISFIED)", "FF-", lambda r: one(r, "//j:assertion").set("status", "SATISFIED"))
case("N05", "장소 ID 중복", "FF-",
     lambda r: r.xpath("//j:place", namespaces=NSM)[1].set("id", r.xpath("//j:place", namespaces=NSM)[0].get("id")))
case("N06", "없는 원천 레코드를 가리키는 연결", "FF-", lambda r: one(r, "//j:sourceLink").set("record", "tourapi:999999999"))
case("N07", "필수 요소 누락(sourceLinks)", "FF-",
     lambda r: (lambda p: p.remove(p.find(X.q("sourceLinks"))))(_first_place(r, "tourapi")))
case("N08", "위도 범위 밖(40.5)", "PF-", lambda r: one(r, "//j:location").set("lat", "40.5"))
case("N09", "경도 범위 밖(140.5)", "PF-", lambda r: one(r, "//j:location").set("lng", "140.5"))
case("N10", "날짜 형식 오류(recordedOn 2026-13-45)", "PF-",
     lambda r: one(r, "//j:matchEvaluation[@recordedOn]").set("recordedOn", "2026-13-45"))
case("N11", "장소 ID 패턴 위반(P-tourapi-ABC)", "PF-", lambda r: _rename_place(r, "P-tourapi-1034132", "P-tourapi-ABC"))
case("N12", "공간 관계 ID 중복(16진수 ID라 DTD ID 형을 못 씀)", "PF-",
     lambda r: r.xpath("//j:spatialRelation", namespaces=NSM)[1].set("id", one(r, "//j:spatialRelation").get("id")))
case("N13", "없는 평가 이력을 가리키는 후보", "PF-", lambda r: one(r, "//j:matchCandidate").set("evaluation", "ffffffffffffffff"))
case("N14", "근접 거리 300m 초과(350)", "PF-", lambda r: one(r, "//j:spatialRelation").set("distanceM", "350"))
case("N15", "근접 순위 범위 밖(4)", "PF-", lambda r: one(r, "//j:spatialRelation").set("rank", "4"))
case("N16", "검토 시각 형식 오류(어제)", "PF-", lambda r: one(r, "//j:matchCandidate").set("reviewedAt", "어제"))
case("N17", "한 장소에 같은 조건 판정 두 번", "PF-",
     lambda r: (lambda a: a.getparent().append(copy.deepcopy(a)))(one(r, "//j:assertion")))
case("N18", "건수 속성 불일치(places count=999)", "PPF", lambda r: one(r, "//j:places").set("count", "999"))
case("N19", "공간 관계 대상이 주차장이 아님", "PPF",
     lambda r: one(r, "//j:spatialRelation").set("object", _first_place(r, "tourapi").get("id")))
case("N20", "장소 유형과 기준 레코드 원천 불일치", "PPF", lambda r: _first_place(r, "tourapi").set("type", "foodservice"))
case("N21", "승인 기록 없는 동일성 확정(SAME)", "PPF", lambda r: one(r, "//j:matchCandidate").set("identityDecision", "SAME"))
case("N22", "좌표계 미확인 근접 주차를 MET으로 승격", "PPF",
     lambda r: one(r, "//j:assertion[@reason='PARKING_CANDIDATE_CRS_UNVERIFIED']").set("status", "MET"))
case("N23", "무장애 원문을 MET으로 승격", "PPF",
     lambda r: one(r, "//j:assertion[starts-with(@condition,'ACCESSIBILITY.')]").set("status", "MET"))
case("N24", "범위 밖 원천 레코드를 장소에 연결", "PPF",
     lambda r: one(r, "//j:place[@type='tourapi']/j:sourceLinks").append(
         etree.Element(X.q("sourceLink"), record="pettour:2743296", basis="SHARED_CONTENT_ID", decision="ID_RULE",
                       status="ACTIVE", evidence="시험")))
case("N25", "공식 계약과 다른 값(장소 이름 변경)", "PPF", lambda r: one(r, "//j:place/j:name").__setattr__("text", "바뀐 이름"))
case("N26", "관측이 반드시 있어야 하는 판정 삭제(음식점 반려동물)", "PPF",
     lambda r: (lambda a: a.getparent().remove(a))(
         one(r, "//j:place[@type='foodservice'][count(j:conditions/j:assertion) > 1]"
                "/j:conditions/j:assertion[@condition='PET_ACCOMPANY']")))


def x04_x05():
    rows, wrong = [], []
    for cid, desc, expect, fn in NEG:
        dtd, xsd, sem = layers(mutate(fn))
        got = ("F" if dtd else "P") + ("F" if xsd else "P") + ("F" if sem else "P")
        ok = all(e in ("-", g) for e, g in zip(expect, got)) and "F" in got
        if not ok:
            wrong.append(f"{cid} 기대 {expect} 실제 {got}")
        rows.append({"case": cid, "mutation": desc, "expected": expect, "dtd": "차단" if dtd else "통과",
                     "xsd": "차단" if xsd else "통과", "semantic": "차단" if sem else "통과",
                     "first_error": (dtd or xsd or sem or [""])[0][:160], "result": "PASS" if ok else "FAIL"})
    cases.extend(rows)
    by = Counter((r["dtd"], r["xsd"], r["semantic"]) for r in rows)
    dtd_only_limits = sum(1 for r in rows if r["dtd"] == "통과" and r["xsd"] == "차단")
    sem_only = sum(1 for r in rows if r["dtd"] == "통과" and r["xsd"] == "통과" and r["semantic"] == "차단")
    record("X04", "DTD·XSD 오류 사례 차단", not wrong,
           f"망가뜨린 표본 {len(rows)}건이 모두 기대한 층에서 막힘. DTD·XSD 둘 다 막음 "
           f"{sum(1 for r in rows if r['dtd'] == '차단' and r['xsd'] == '차단')}건, DTD는 통과하고 XSD만 막음 "
           f"{dtd_only_limits}건(범위·날짜·패턴·16진수 키·참조), DTD·XSD 모두 통과하고 의미 검사만 막음 {sem_only}건; "
           f"기대와 다른 사례 {wrong}(logs/s3a_xml/negative_cases.csv)")
    # 잘못된 좌표·상태 열거형 차단(요구 검증 5)
    coord_status = {r["case"]: r["xsd"] for r in rows if r["case"] in ("N04", "N08", "N09")}
    record("X05", "잘못된 좌표·상태 열거형 차단", set(coord_status.values()) == {"차단"},
           f"위도 범위 밖·경도 범위 밖·상태 열거형 위반을 XSD가 막음 {coord_status}")


# X06 스키마 열거형이 계약과 같은지
def x06():
    xsd = etree.parse(str(X.XSD_PATH), X.safe_parser())
    xs = "http://www.w3.org/2001/XMLSchema"

    def enum(name):
        return [e.get("value") for e in xsd.xpath(f"//xs:simpleType[@name='{name}']//xs:enumeration", namespaces={"xs": xs})]

    want = {"ConditionStatus": list(C.CONDITION_STATUS), "ReasonCode": list(C.REASON_CODES),
            "Qualifier": C.QUALIFIER_RESTRICTIVENESS["PET_ACCOMPANY"], "ConflictType": C.CONFLICT_TYPES,
            "ResolutionRule": list(C.RESOLUTION_RULES), "RelationKind": list(C.RELATION_KINDS),
            "MatchBasis": C.MATCH_BASIS, "ConfidenceGrade": C.CONFIDENCE_GRADES,
            "IdentityDecision": C.IDENTITY_DECISIONS, "DecisionSource": C.DECISION_SOURCES,
            "ReviewState": C.REVIEW_STATES, "EvaluationState": C.EVALUATION_STATES,
            "EvaluationOutcome": C.EVALUATION_OUTCOMES, "PlaceStatus": C.PLACE_LIFECYCLE,
            "RecordLifecycle": C.SOURCE_RECORD_LIFECYCLE, "K1Level": [v for v in C.K1_CODE_LEVELS if v],
            "CrsStatus": [v for v in C.K2_CRS_STATUS if v], "SourceCode": list(C.SOURCES),
            "PlaceType": C.ANCHOR_PRECEDENCE, "ConditionGroup": list(C.CONDITION_APPLICABILITY)}
    xsd_bad = {k: (sorted(enum(k)), sorted(v)) for k, v in want.items() if sorted(enum(k)) != sorted(v)}
    dtd = X.load_dtd()
    dtd_enum = {(e.name, a.name): sorted(a.values()) for e in dtd.iterelements() for a in e.iterattributes()
                if a.type == "enumeration"}
    dtd_want = {("assertion", "status"): want["ConditionStatus"], ("assertion", "reason"): want["ReasonCode"],
                ("assertion", "rule"): want["ResolutionRule"], ("assertion", "qualifier"): want["Qualifier"],
                ("sourceRecord", "source"): want["SourceCode"], ("place", "type"): want["PlaceType"],
                ("matchCandidate", "identityDecision"): want["IdentityDecision"],
                ("matchCandidate", "reviewState"): want["ReviewState"], ("place", "status"): want["PlaceStatus"]}
    dtd_bad = {k: v for k, v in dtd_want.items() if dtd_enum.get(k) != sorted(v)}
    record("X06", "스키마 열거형과 데이터 계약 일치", not xsd_bad and not dtd_bad,
           f"XSD 열거형 {len(want)}종과 DTD 열거 속성 {len(dtd_want)}종이 jdt_contract.py 정의와 같음; "
           f"다른 것 XSD {xsd_bad} DTD {dtd_bad}")


# X07 전체 장소·원천·연결의 집합 일치
def x07():
    x = X.read_tables(X.parse(FULL_BYTES))
    ids = {p["place_id"] for p in x["places"]}
    want = {p["place_id"] for p in contract["places"]}
    types = Counter(p["anchor_source"] for p in x["places"])
    probs = [p for name in ("places", "source_records", "source_records_out_of_scope", "place_source_links")
             for p in X.compare_rows(name, x[name], contract[name], subset=False)]
    record("X07", "전체 장소 집합과 원천·연결 정합성", ids == want and not probs,
           f"전체 XML 장소 {len(ids):,}곳 = 공식 계약 {len(want):,}곳(집합 일치 {ids == want}) {dict(sorted(types.items()))}; "
           f"원천 레코드 {len(x['source_records']):,} + 범위 밖 {len(x['source_records_out_of_scope'])}(연결 없음), "
           f"연결 {len(x['place_source_links']):,}이 계약 행과 모든 값이 같음; 문제 {probs[:3]}")


# X08 조건 판정: 기본 판정 펼침, 승격 금지
def x08():
    x = X.read_tables(X.parse(FULL_BYTES))
    expanded = X.expand_assertions(x)
    probs = X.compare_rows("condition_assertions", expanded, contract["condition_assertions"], subset=False) + \
        X.compare_rows("condition_observations", x["condition_observations"], contract["condition_observations"], subset=False)
    sem = [p for p in X.semantic_problems(x, contract) if "승격" in p or "명시 근거" in p]
    status = Counter(a["status"] for a in expanded)
    record("X08", "조건 판정 정합성·미확인 조건 승격 0", not probs and not sem,
           f"XML의 명시 판정 {len(x['explicit_assertions']):,}건(관측 {len(x['condition_observations']):,}건 포함) + 조건 목록 "
           f"기본 판정을 펼친 결과 {len(expanded):,}건이 계약 condition_assertions와 모든 값이 같음; 상태 분포 "
           f"{dict(sorted(status.items()))}; 미확인 조건의 충족 승격 {len(sem)}; 문제 {probs[:3]}")


# X09 공간 관계·매칭 후보
def x09():
    x = X.read_tables(X.parse(FULL_BYTES))
    probs = [p for name in ("spatial_relations", "match_evaluations", "match_candidates")
             for p in X.compare_rows(name, x[name], contract[name], subset=False)]
    decided = Counter(c["identity_decision"] for c in x["match_candidates"])
    # 파이썬 수준 시험: 후보의 두 레코드를 한 장소에 연결하면 의미 검사가 막는가
    y = copy.deepcopy(x)
    c0 = y["match_candidates"][0]
    left_place = next(l["place_id"] for l in y["place_source_links"] if l["source_record_key"] == c0["left_record"])
    for l in y["place_source_links"]:
        if l["source_record_key"] == c0["right_record"]:
            l["place_id"] = left_place
    merged = [p for p in X.semantic_problems(y, None) if "병합" in p]
    record("X09", "공간 관계·매칭 후보 정합성, 무단 확정 0", not probs and set(decided) == {"UNDECIDED"} and bool(merged),
           f"공간 관계 {len(x['spatial_relations']):,}건(공통 속성 펼침 후 근거 문장까지), 평가 {len(x['match_evaluations'])}건, "
           f"후보 {len(x['match_candidates'])}건이 계약과 같음; 동일성 결정 {dict(decided)}; 후보 두 레코드를 한 장소에 묶는 "
           f"시험은 의미 검사가 막음 {bool(merged)}; 문제 {probs[:3]}")


# X10 표본 XML
def x10():
    x = X.read_tables(X.parse(SAMPLE_BYTES))
    sem = X.semantic_problems(x, contract)
    sel = Counter(r for _, r in x["selection"])
    record("X10", "표본 XML 선정·닫힘", not sem and len(x["selection"]) == len(x["places"]),
           f"장소 {len(x['places'])}곳(선정 이유 {len(x['selection'])}개), 원천 레코드 {len(x['source_records'])} + 범위 밖 "
           f"{len(x['source_records_out_of_scope'])}, 명시 판정 {len(x['explicit_assertions'])}, 공간 관계 "
           f"{len(x['spatial_relations'])}, 후보 {len(x['match_candidates'])}; 고른 장소의 연결·관측·판정을 빠짐없이, "
           f"양 끝이 표본 안인 관계만 담음; 의미 문제 {sem[:3]}")


# X11 XML → CSV·HTML 변환 정합성
class RowParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self._td, self._buf, self._in_row = [], -1, [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tr" and "data-id" in a:
            self.rows.append({"id": a["data-id"], "type": a.get("data-type"), "cells": []})
            self._in_row, self._td = True, -1
        elif tag == "td" and self._in_row:
            self._td += 1
            self._buf = []

    def handle_endtag(self, tag):
        if tag == "td" and self._in_row and self._td >= 0:
            self.rows[-1]["cells"].append("".join(self._buf))
        if tag == "tr":
            self._in_row = False

    def handle_data(self, data):
        if self._in_row and self._td >= 0:
            self._buf.append(data)


def x11():
    bad = []
    full = X.read_tables(X.parse(FULL_BYTES))
    sample = X.read_tables(X.parse(SAMPLE_BYTES))
    built = TX.build_exports(full, sample)
    for path, data in built.items():
        if not path.exists() or path.read_bytes() != data:
            bad.append(f"디스크와 다름 {path.name}")
    for name in ("places.csv", "place_source_links.csv"):
        if (X.EXPORT_DIR / name).read_bytes() != (ROOT / "data/contract" / name).read_bytes():
            bad.append(f"{name}이 계약 파일과 바이트가 다름")
    page = (X.EXPORT_DIR / "places.html").read_text(encoding="utf-8")
    rp = RowParser()
    rp.feed(page)
    html_ids = [r["id"] for r in rp.rows]
    names = {p["place_id"]: p["name"] for p in full["places"]}
    link_n = Counter(l["place_id"] for l in full["place_source_links"])
    if html_ids != [p["place_id"] for p in full["places"]]:
        bad.append("HTML 행의 장소 ID 순서·집합")
    if any(r["cells"][1] != names[r["id"]] or r["cells"][6] != str(link_n[r["id"]]) for r in rp.rows):
        bad.append("HTML 이름·원천 수")
    if page.count("<script") != 1:
        bad.append("HTML에 스크립트가 하나가 아님")
    special = [n for n in names.values() if any(ch in n for ch in "&<>\"'")]
    record("X11", "XML → CSV·HTML 변환 정합성", not bad,
           f"places.csv·place_source_links.csv가 계약 파일과 바이트 단위로 같음(왕복 손실 0); HTML 행 {len(html_ids):,}개가 "
           f"XML 장소 순서·ID와 같고 이름·원천 수가 같음; 특수문자 이름 {len(special)}곳이 HTML에서 이스케이프된 뒤 같은 "
           f"문자열로 되읽힘; 스크립트 태그 1개(검색용); 문제 {bad}")


# X12 이스케이프·한글·빈 값 왕복(일부러 만든 값)
def x12():
    bad = []
    selection = BX.select_sample(contract)
    d = copy.deepcopy(BX.subset(contract, {pid for pid, _ in selection}))
    tricky = "<script>alert(\"x\")</script> & '작은따옴표' \"큰따옴표\" 한글 ①"
    p0 = d["places"][0]
    p0["name"] = tricky
    p0["addr"] = "군산시 A&B로 1 <2층>"
    o0 = next(o for o in d["condition_observations"] if o["raw_value"] == "")
    o1 = next(o for o in d["condition_observations"] if o["raw_value"] != "")
    o1["raw_value"] = "A&B <tag> \"q\" '따옴표' & &amp;"
    data = BX.document_bytes(d, "sample", SHA, selection)
    dtd, xsd, sem = layers(data, against=d)
    if dtd or xsd or sem:
        bad.append(f"검증 실패 {dtd[:1]} {xsd[:1]} {sem[:2]}")
    if b"<script>" in data or b"&lt;script&gt;" not in data:
        bad.append("XML 이스케이프")
    x = X.read_tables(X.parse(data))
    xp = {p["place_id"]: p for p in x["places"]}
    xo = {o["observation_id"]: o for o in x["condition_observations"]}
    if xp[p0["place_id"]]["name"] != tricky or xp[p0["place_id"]]["addr"] != p0["addr"]:
        bad.append("XML 왕복 후 이름·주소")
    if xo[o0["observation_id"]]["raw_value"] != "" or xo[o1["observation_id"]]["raw_value"] != o1["raw_value"]:
        bad.append("XML 왕복 후 빈 값·특수문자 원문")
    csv_text = TX.export_csv(x)["places.csv"]
    back = {r["place_id"]: r for r in csv.DictReader(io.StringIO(csv_text.lstrip("﻿")))}
    if back[p0["place_id"]]["name"] != tricky:
        bad.append("CSV 왕복")
    page = TX.render_html(x)
    rp = RowParser()
    rp.feed(page)
    if page.count("<script") != 1 or html.escape(tricky, quote=True) not in page:
        bad.append("HTML 이스케이프")
    if next(r for r in rp.rows if r["id"] == p0["place_id"])["cells"][1] != tricky:
        bad.append("HTML 되읽기")
    record("X12", "한글·특수문자·빈 값의 XML·HTML 이스케이프", not bad,
           f"이름에 스크립트 태그·&·따옴표·한글을, 주소에 &·꺾쇠를, 관측 원문에 &amp; 같은 문자열을 넣어 XML을 만듦: "
           f"DTD·XSD·의미 검사 통과, XML에는 &lt;script&gt;로 기록, 되읽은 값·CSV·HTML 텍스트가 원래 문자열과 같음, "
           f"빈 원문은 빈 값으로 유지, HTML에 데이터 스크립트가 실행 가능한 형태로 들어가지 않음; 문제 {bad}")


# X13 결정론
def x13():
    built = BX.build_all(contract, SHA)
    disk = {p: p.read_bytes() for p in built}
    same_disk = all(built[p] == disk[p] for p in built)
    man_same = X.XML_MANIFEST.read_bytes() == BX.manifest(built, SHA).encode("utf-8")
    shuffled = {}
    for seed in (3, 11):
        d = {k: list(v) for k, v in contract.items()}
        for v in d.values():
            random.Random(seed).shuffle(v)
        shuffled[seed] = BX.build_all(d, SHA) == built
    record("X13", "반복 실행·입력 순서 변경 후 결정론", same_disk and man_same and all(shuffled.values()),
           f"다시 만든 XML 2개가 디스크와 바이트 단위로 같음 {same_disk}, manifest.json 같음 {man_same}; "
           f"입력 표의 행 순서를 섞어 다시 만들어도 같음 {shuffled}")


# X14 외부 엔터티·네트워크 차단
class Hits(socketserver.BaseRequestHandler):
    count = 0

    def handle(self):
        Hits.count += 1
        self.request.recv(1024)
        self.request.sendall(b"HTTP/1.0 200 OK\r\nContent-Type: application/xml-dtd\r\n\r\n<!ENTITY x \"net\">")


def x14():
    bad = []
    server = socketserver.TCPServer(("127.0.0.1", 0), Hits)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    secret_file = Path(tempfile.mkdtemp()) / "secret.txt"
    secret_file.write_text("SECRET-CONTENT", encoding="utf-8")
    docs = {
        "외부 파일 엔터티(XXE)": f'<!DOCTYPE jdtData [<!ENTITY x SYSTEM "{secret_file.as_uri()}">]>'
                             f'<jdtData xmlns="{X.NS}">&x;</jdtData>',
        "내부 엔터티 폭탄": '<!DOCTYPE z [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">'
                      '<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;">]><z>&c;</z>',
        "네트워크 외부 DTD": f'<!DOCTYPE jdtData SYSTEM "http://127.0.0.1:{port}/evil.dtd"><jdtData xmlns="{X.NS}"/>',
        "네트워크 매개변수 엔터티": f'<!DOCTYPE z [<!ENTITY % p SYSTEM "http://127.0.0.1:{port}/p.dtd"> %p;]><z/>',
    }
    blocked = {}
    for name, doc in docs.items():
        data = doc.encode("utf-8")
        try:
            X.parse(data)
            blocked[name] = "통과(문제)"
            bad.append(name)
        except (X.UnsafeXmlError, etree.XMLSyntaxError) as e:
            blocked[name] = "거부"
        raw = etree.fromstring(data, X.safe_parser())
        if "SECRET-CONTENT" in etree.tostring(raw, encoding="unicode") or len(etree.tostring(raw)) > 2000:
            bad.append(f"{name} 치환됨")
    safe_hits = Hits.count
    # 대조군: 보호를 끈 파서는 실제로 네트워크에 접속한다(시험이 의미 있는지 확인)
    try:
        etree.fromstring(docs["네트워크 외부 DTD"].encode("utf-8"),
                         etree.XMLParser(load_dtd=True, no_network=False, resolve_entities=True))
    except etree.XMLSyntaxError:
        pass
    control_hits = Hits.count - safe_hits
    server.shutdown()
    server.server_close()
    real_ok = all(X.policy_problems(X.parse(d), d) == [] for d in (SAMPLE_BYTES, FULL_BYTES))
    record("X14", "외부 엔터티·네트워크 참조 차단", not bad and safe_hits == 0 and control_hits > 0 and real_ok,
           f"{blocked}; 안전한 파서로 읽을 때 로컬 시험 서버 접속 {safe_hits}회(대조군: 보호를 끈 파서는 {control_hits}회 접속); "
           f"파일 내용·엔터티 치환 0; 우리 XML 2개는 정책 통과 {real_ok}; 문제 {bad}")


# X15 공식 계약 데이터 변경 0
def x15():
    st = subprocess.run(["git", "status", "--porcelain", "--", "data/contract"], cwd=ROOT, capture_output=True,
                        text=True, encoding="utf-8").stdout.strip()
    roots = {X.parse(d).getroot().get("contractManifestSha256") for d in (SAMPLE_BYTES, FULL_BYTES)}
    loader_ok = bool(CD.load())
    record("X15", "공식 계약 데이터 변경 0", not st and roots == {SHA} and loader_ok,
           f"data/contract git 변경 {st.splitlines()[:3]}; XML 루트의 계약 매니페스트 SHA-256 {sorted(roots)[0][:12]}…가 현재 "
           f"매니페스트와 같음 {roots == {SHA}}; 공식 로더 검사 통과 {loader_ok}")


# X16 계약·마이그레이션 회귀
def x16():
    out = {}
    for name, script, log in (("계약 검사", "scripts/contract/check_contract.py", "logs/s2a_contract/contract_check.csv"),
                              ("산출물 검사", "scripts/contract/check_materialization.py",
                               "logs/s2b1_contract/materialization_check.csv")):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", script], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8")
        with open(ROOT / log, encoding="utf-8-sig", newline="") as f:
            res = Counter(x["result"] for x in csv.DictReader(f))
        out[name] = (r.returncode, dict(sorted(res.items())))
    record("X16", "계약·마이그레이션 회귀 오류 0", all(rc == 0 and "FAIL" not in res for rc, res in out.values()), f"{out}")


# X17 비밀정보
def x17():
    from scripts.security import check_secrets as S
    secrets = S.load_secret_values()
    hits = [f"{p.relative_to(ROOT).as_posix()}: {what}" for p in sorted((ROOT / "data/xml").rglob("*")) if p.is_file()
            for _, what in S.scan_bytes(p.read_bytes(), p.name, secrets)]
    record("X17", "신규 비밀정보 노출 0", not hits,
           f"data/xml 파일에서 로컬 .env 값({len(secrets)}개 키)·키 형태 문자열 발견 {len(hits)} {hits[:3]}")


# X18 선행 결함 1: 무장애 좌표 검사의 경도 누락
def x18():
    cols = ["source_id", "name", "normalized_name", "address", "normalized_address", "latitude", "longitude",
            "normalized_category", "area_code", "ldong_regn_cd", "detail_status"]
    rows = [("1", "정상", "35.98", "126.71"), ("2", "위도 범위 밖", "40.5", "126.71"), ("3", "경도 범위 밖", "35.98", "140.5"),
            ("4", "경도 없음", "35.98", ""), ("5", "위도 없음", "", "126.71"), ("6", "좌표 없음", "", "")]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "acc.csv"
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for sid, label, lat, lng in rows:
                w.writerow([sid, label, label, "군산시 시험로 1", "군산시 시험로 1", lat, lng, "food", "37", "52", "fetched"])
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", "scripts/accessibility/04_validate_accessibility.py",
                            "--input", str(path)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    line = next((l for l in r.stdout.splitlines() if l.startswith("[좌표 검사]")), "")
    complete = r.stdout.split("[정상 샘플 5건]")[1].split("[좌표 검사]")[0] if "[정상 샘플 5건]" in r.stdout else ""
    want = "[좌표 검사] 정상 1건, 문제 경도 범위 밖 1건, 경도 없음 1건, 위도 범위 밖 1건, 위도 없음 1건, 좌표 없음 1건"
    complete_ids = sorted({tok for tok in complete.split() if tok in {"1", "2", "3", "4", "5", "6"}})
    real = subprocess.run([sys.executable, "-I", "-X", "utf8", "scripts/accessibility/04_validate_accessibility.py"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    real_line = next((l for l in real.stdout.splitlines() if l.startswith("[좌표 검사]")), "")
    ok = r.returncode == 0 and line == want and complete_ids == ["1"] and real.returncode == 0
    record("X18", "선행 결함 1: 무장애 좌표 검사의 경도 누락", ok,
           f"원인: 정상 샘플 조건이 없는 구형 경도 열 이름을 잘못 적은 오타 때문에 조건식 전체가 위도만 보았고(S2-B2에서 표준 열로 "
           f"바꿔 해소), 결측 샘플 조건은 경도를 아예 보지 않았다. 지금은 위도·경도를 각각 값 유무와 범위로 본다. 시험 6행: "
           f"{line!r}; 정상 샘플에 정상 행만 {complete_ids}; 실제 전국 정규화본 9,629행: {real_line!r}")


# X19 선행 결함 2: 컬럼 명세의 군산 무장애 건수
def x19():
    reg = json.loads((ROOT / "docs/data_design/column_dictionary/config/dataset_registry.json").read_text(encoding="utf-8"))
    ds = {d["dataset_id"]: d for d in reg["datasets"]}
    md = (ROOT / "docs/data_design/column_dictionary/JDT_column_dictionary.md").read_text(encoding="utf-8")
    counts = {}
    for did, scope_file, filtered in (("accessibility_normalized", "gunsan_scope_accessibility.csv", "accessibility_gunsan.csv"),
                                      ("tourapi_normalized", "gunsan_scope_tourapi.csv", "tourapi_gunsan.csv")):
        f = ds[did]["gunsan_filter"]
        with open(ROOT / "data/filtered/gunsan" / scope_file, encoding="utf-8-sig", newline="") as fh:
            ins = sum(1 for r in csv.DictReader(fh) if r["decision"] == "IN")
        with open(ROOT / "data/filtered/gunsan" / filtered, encoding="utf-8-sig", newline="") as fh:
            n_filtered = sum(1 for _ in csv.DictReader(fh))
        counts[did] = (f[0]["op"], ins, n_filtered)
    acc_line = f"- 군산 레코드 수: {counts['accessibility_normalized'][1]}건 (S1-A 군산 범위 판정 IN 기준"
    tour_line = f"- 군산 레코드 수: {counts['tourapi_normalized'][1]}건 (S1-A 군산 범위 판정 IN 기준"
    ok = all(op == "in_scope" and ins == n for op, ins, n in counts.values()) and acc_line in md and tour_line in md \
        and "- 군산 레코드 수: 26건" not in md and counts["accessibility_normalized"][1] == 72
    record("X19", "선행 결함 2: 컬럼 명세의 군산 무장애 건수", ok,
           f"원인: 명세 생성기가 전국 정규화본의 군산 건수를 S1-A 이전 규칙(구 지역코드 37·2)으로 셌다(무장애 26, TourAPI 115). "
           f"범위 판정 파일의 IN 집합으로 세도록 바꿈. (필터 방식, 범위 판정 IN, 군산 필터본 행 수) {counts}; 명세 문서 "
           f"무장애 72건·TourAPI 330건, 전국 9,629·49,613과 기준을 함께 표기; 26건 표기 남음 {'- 군산 레코드 수: 26건' in md}")


# X20 크기·시간·메모리
PEAK = """
import ctypes, sys, time
from ctypes import wintypes
sys.path.insert(0, r"{root}")
t = time.perf_counter()
{body}
class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]
k32 = ctypes.WinDLL("kernel32")
k32.GetCurrentProcess.restype = wintypes.HANDLE
k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
m = PMC(); m.cb = ctypes.sizeof(PMC)
if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(m), m.cb):
    raise SystemExit("메모리 정보 조회 실패")
print(round(m.PeakWorkingSetSize / 2**20), round(time.perf_counter() - t, 1))
"""


def measure(body):
    if sys.platform != "win32":
        return None
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", PEAK.format(root=ROOT, body=body)], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    return tuple(r.stdout.split()) if r.returncode == 0 else ("측정 실패", r.stderr[-200:])


def x20():
    sizes = {p.relative_to(ROOT).as_posix(): p.stat().st_size for p in sorted((ROOT / "data/xml").rglob("*")) if p.is_file()}
    build = measure("from scripts.contract import contract_data as CD\nfrom scripts.xml import build_xml as BX\n"
                    "d = CD.load(); BX.document_bytes(d, 'full', BX.contract_manifest_sha256())")
    validate = measure("from scripts.xml import jdt_xml as X\ntr = X.parse(X.FULL_XML)\n"
                       "assert not X.validate(tr, X.load_dtd()) and not X.validate(tr, X.load_xsd())")
    full = sizes["data/xml/jdt_places_full.xml"]
    record("X20", "파일 크기·실행 시간·메모리", full < 50 * 2**20,
           f"파일 크기(바이트) {sizes}; 전체 XML 직렬화 (최대 작업 메모리 MB, 초) {build}(계약 표 적재 포함); "
           f"전체 XML 파싱+DTD+XSD (MB, 초) {validate}; 관측 없는 판정 181,053건을 조건 목록 기본값으로 표현해 "
           f"판정 요소를 195,631개에서 14,578개로 줄임")


def main():
    LOG.mkdir(parents=True, exist_ok=True)
    for fn in (x01, x02, x03, x04_x05, x06, x07, x08, x09, x10, x11, x12, x13, x14, x15, x16, x17, x18, x19, x20):
        fn()
    with open(LOG / "xml_check.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check_id", "item", "result", "detail"], lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(results, key=lambda r: r["check_id"]))
    with open(LOG / "negative_cases.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["case", "mutation", "expected", "dtd", "xsd", "semantic", "first_error", "result"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(cases)
    for r in sorted(results, key=lambda r: r["check_id"]):
        print(f"{r['check_id']} {r['result']:4} {r['item']} — {r['detail']}")
    summary = Counter(r["result"] for r in results)
    print(f"\nS3-A XML 검사 합계: {dict(sorted(summary.items()))}")
    return 1 if summary["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
