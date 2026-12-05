"""P0-B 원천값 → 정제값 → RDF 전수 대조.

단위: 정제본(서비스 범위)에 든 모든 레코드 × 매핑. 두 단계를 따로 판정한다.
  stage1 원천 → 정제: 매핑어휘표 '변환 규칙'을 이 스크립트에서 다시 구현해 원천 값을 변환한 결과와 정제 값 비교
  stage2 정제 → RDF : 정제 값이 기대 술어·자료형/언어로 RDF에 있는지(없어야 할 때 없는지)
행 번호는 영구 식별자로 쓰지 않는다. 원천 키(contentid·BSN_LCNS_LEDG_NO·parking_id·법정동코드·dataset_id)로 잇는다.

출력: evidence/source_value_checks_all.csv.gz (전 대조 행), evidence/source_value_checks.csv (불일치·미검증 전부 + 검사별 일치 예 3건),
      evidence/source_check_coverage.csv (검사별 분모·결과), evidence/mapping_coverage.csv (어휘표 행별), checks/audit_source_values.json
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (BASE, DC, EVID, PROV, RDF_TYPE, ROOT, SC, SKOS, VOC, WORKBOOK, XSD, Checks, curie, dt_or_lang,  # noqa: E402
                     fmt_obj, haversine_m, load_graph, nfc_ws, read_csv, rel, short, write_csv, write_csv_gz)

F_TOUR_RAW = ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json"
F_ACC_RAW = ROOT / "data/raw/accessibility/accessibility_list.json"
D_ACC_DETAIL = ROOT / "data/raw/accessibility/details"
F_PET_RAW = ROOT / "data/raw/tourapi/pet/pet_tour_gunsan_raw.json"
F_FOOD_RAW = ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv"
F_PARK_RAW = ROOT / "data/normalized/parking_gunsan_normalized.csv"
F_BEOP_RAW = ROOT / "data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv"
F_BEOP_NORM = ROOT / "data/normalized/beopjeongdong_normalized.csv"
F_CATALOG = ROOT / "data/metadata/datasets.csv"
F_BF = ROOT / "data/disabled_restaurant_gunsan.csv"
F_FEST = ROOT / "data/festivals/gunsan_festivals.csv"
CLEAN = {"tourapi": ROOT / "data/clean/tour_spots.csv", "accessibility": ROOT / "data/clean/accessibility.csv",
         "pettour": ROOT / "data/clean/pet_tour.csv", "foodservice": ROOT / "data/clean/foodservice.csv",
         "parking": ROOT / "data/clean/parking.csv"}
CON = ROOT / "data/contract"

FIELDS = ["check_id", "mapping_row", "dataset", "raw_file", "raw_line_or_key", "raw_column", "raw_value", "normalized_column",
          "normalized_value", "transform_rule_id", "rdf_subject_iri", "rdf_predicate", "rdf_object", "datatype_or_lang",
          "stage1_raw_to_clean", "stage2_clean_to_rdf", "outcome", "mismatch_reason", "evidence_path"]
RULES = {
    "R-ID": "같은 문자열(앞뒤 공백 없음)",
    "R-NFC": "N1·N2: NFC, 앞뒤 공백 제거, 연속 공백 1칸",
    "R-ADDR12": "addr1·addr2를 각각 N1·N2 후 한 칸으로 결합, 다시 N1·N2",
    "R-COORD6": "실수 해석 → 소수 6자리 반올림(반올림 방식 두 가지 중 하나와 같으면 일치), 위경도 뒤바뀜이면 교환, RDF는 정제 문자열 그대로 xsd:decimal",
    "R-DT14": "YYYYMMDDhhmmss → YYYY-MM-DDThh:mm:ss, xsd:dateTime",
    "R-D8": "YYYYMMDD → YYYY-MM-DD, xsd:date",
    "R-DISO": "YYYY-MM-DD 그대로, xsd:date",
    "R-K5": "원천 분류 → K5 개념(어휘표 '클래스 매핑' 원천 분류 열) → kogdt:category",
    "R-CLASS": "K5 개념 → schema 클래스(어휘표 '클래스 매핑' 제안 schema 클래스 열) → rdf:type",
    "R-CRS": "TourAPI는 원천 WGS84 선언 → declared_wgs84, 그 밖은 선언 미확인 → assumed_wgs84_unverified(좌표가 있을 때만)",
    "R-ADMIN": "정제 area_code → kogdt:inAdminArea admin/{code}. 원천 쪽은 독립 재도출: 정제 명세 R04a~c대로 주소에서 법정동을 다시 판정해 코드가 같은지 본다(audit_admin_rederive.py). 주소로 시군구를 못 찾은 TourAPI 행은 원천 항목의 법정동 시군구 코드로 시군구만(R04f)",
    "R-LINK": "같은 contentid의 TourAPI 장소가 kogdt:hasSourceRecord로 이 레코드를 가리킴(ID_RULE)",
    "R-HTML": "HTML 태그 제거(<br>은 줄바꿈), 줄마다 앞뒤 공백 제거, NFC",
    "R-JOIN": "acmpy_psbl_cpam·acmpy_need_mtr·etc_acmpy_info 중 값 있는 것을 줄바꿈으로 결합 → schema:description@ko",
    "R-BOOL-FEE": "무료 → true, 유료 → false, 그 밖 → 진술 없음",
    "R-BOOL-YN": "Y → true, N → false, 그 밖 → 진술 없음",
    "R-NNI": "숫자만이면 xsd:nonNegativeInteger, 아니면 진술 없음",
    "R-PV": "중간 노드(schema:PropertyValue·LocationFeatureSpecification)에 값을 둔다",
    "R-PARENT": "법정동코드 자릿수 구조: 리→읍면동(앞 8+00), 읍면동→시군구(앞 5+00000), 시군구→시도(앞 2+00000000)",
    "R-COND": "관측 raw_value = 원천 필드 값(R-HTML), RDF 판정(상태·사유·한정·충돌·규칙·관측수·관측ID) = 계약 판정",
    "R-SHA1": "sha1(json.dumps(정제 행, ensure_ascii=False, sort_keys=True)) = kogdt:cleanRowSha1",
    "R-HAV": "하버사인(R=6,371,008.8 m)으로 두 장소 좌표 거리 재계산, 0.1 m 반올림 허용(±0.051)",
    "R-SEL-BF": "보조 원천 선별(recommender.py: 폐업·이름 없음·편의점/약국 등 이름 패턴·군산 사각형 밖 제외) 재현",
    "R-UNSOURCED": "공식 원천에 없는 값: 출처 열(note)이 화면 시안을 가리킴",
}

EV: list = []
# 원천 → 정제 값을 다시 만들지 못하고 타당성만 본 검사(법정동 판정 알고리즘은 재구현하지 않음)
PLAUSIBILITY_ONLY: set = set()  # 2차 점검: T-ADMIN은 독립 재도출 값 비교로 바꿨다(audit_admin_rederive.derive)
META: dict = {}


def meta(cid, row, ds, desc, rule):
    META[cid] = {"mapping_row": row, "dataset": ds, "description": desc, "rule": rule}


def put(cid, *, ds, raw_file="", key="", raw_col="", raw_val="", norm_col="", norm_val="", rule="", subj="", pred="",
        obj=None, s1="NA", s2="NA", outcome=None, reason="", evidence=""):
    m = META[cid]
    if outcome is None:
        if s2 in ("MISSING_IN_RDF", "UNEXPECTED_IN_RDF", "MISMATCH"):
            outcome = s2
        elif s1 == "MISMATCH":
            outcome = "MISMATCH_RAW_CLEAN"
        elif s2 == "OMITTED_OK":
            outcome = "OMITTED_OK"
        elif s2 == "NOT_VERIFIED" or s1 == "NOT_VERIFIED":
            outcome = "NOT_VERIFIED"
        else:
            outcome = "MATCH"
    EV.append({"check_id": cid, "mapping_row": m["mapping_row"], "dataset": ds, "raw_file": rel(raw_file) if raw_file else "",
               "raw_line_or_key": key, "raw_column": raw_col, "raw_value": short(raw_val, 160), "normalized_column": norm_col,
               "normalized_value": short(norm_val, 160), "transform_rule_id": rule or m["rule"], "rdf_subject_iri": curie(subj) if subj else "",
               "rdf_predicate": curie(pred) if pred else "", "rdf_object": fmt_obj(obj) if isinstance(obj, tuple) else (obj or ""),
               "datatype_or_lang": dt_or_lang(obj) if isinstance(obj, tuple) else "", "stage1_raw_to_clean": s1,
               "stage2_clean_to_rdf": s2, "outcome": outcome, "mismatch_reason": reason, "evidence_path": evidence})


def s2_literal(g, subj, pred, expected, form):
    """form: ('lang','ko') | ('dt', XSD…) | ('plain',). 반환 (판정, 대표 객체, 사유)."""
    objs = g.objs(subj, pred)
    if expected in ("", None):
        return ("OMITTED_OK", None, "") if not objs else ("UNEXPECTED_IN_RDF", objs[0], "정제 값이 비었는데 RDF에 값")
    if not objs:
        return "MISSING_IN_RDF", None, "정제 값이 있는데 RDF에 없음"
    hit = [o for o in objs if o[0] == "L" and o[1] == expected]
    if not hit:
        return "MISMATCH", objs[0], f"값 다름(RDF {len(objs)}개)"
    o = hit[0]
    want = {"lang": ("L", o[1], "", form[1] if len(form) > 1 else ""), "dt": ("L", o[1], form[1] if len(form) > 1 else "", ""),
            "plain": ("L", o[1], "", "")}[form[0]]
    if (o[2], o[3]) != (want[2], want[3]):
        return "MISMATCH", o, f"자료형/언어 다름: {dt_or_lang(o)}"
    return ("MATCH", o, "" if len(objs) == 1 else f"다중값 {len(objs)}")


def s2_addr(g, place, expected):
    """2026-12-04 수정 후 구조: 장소 → schema:address → {장소}/address(schema:PostalAddress) → schema:name(전체 주소).
    장소에 주소 리터럴이 직접 붙어 있으면 오류. 반환 (판정, 대표 객체, 사유, 주소 노드)."""
    objs = g.objs(place, SC + "address")
    node = place + "/address"
    if any(o[0] == "L" for o in objs):
        return "UNEXPECTED_IN_RDF", objs[0], "장소에 주소 리터럴이 직접 붙음(PostalAddress 노드여야 함)", node
    if expected in ("", None):
        return (("OMITTED_OK", None, "", node) if not objs else ("UNEXPECTED_IN_RDF", objs[0], "정제 값이 비었는데 주소 노드", node))
    if objs != [("I", node)]:
        return "MISSING_IN_RDF" if not objs else "MISMATCH", (objs[0] if objs else None), "schema:address가 {장소}/address 노드 하나가 아님", node
    if (SC + "PostalAddress") not in g.types.get(node, set()):
        return "MISMATCH", ("I", node), "주소 노드가 schema:PostalAddress가 아님", node
    s, o, why = s2_literal(g, node, SC + "name", expected, ("lang", "ko"))
    return s, o, why, node


def s2_iri(g, subj, pred, expected_iri):
    objs = g.objs(subj, pred)
    if not expected_iri:
        return ("OMITTED_OK", None, "") if not objs else ("UNEXPECTED_IN_RDF", objs[0], "정제 값이 비었는데 RDF에 값")
    if not objs:
        return "MISSING_IN_RDF", None, "RDF에 없음"
    if ("I", expected_iri) in objs:
        return "MATCH", ("I", expected_iri), ""
    return "MISMATCH", objs[0], "다른 IRI"


def cmp1(expected, clean):
    return "MATCH" if (expected or "") == (clean or "") else "MISMATCH"


def round6(raw):
    """두 반올림 방식 결과를 돌려준다(부동소수 round, Decimal 반올림)."""
    f = float(raw)
    a = round(f, 6)
    b = float(Decimal(str(raw).strip()).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))
    return a, b


def coord_s1(raw_lat, raw_lng, clean_lat, clean_lng):
    """(stage1 lat, stage1 lng, 메모)."""
    if not str(raw_lat or "").strip() or not str(raw_lng or "").strip():
        ok = not clean_lat and not clean_lng
        return ("MATCH" if ok else "MISMATCH"), ("MATCH" if ok else "MISMATCH"), "원천 좌표 결측"
    try:
        la, lo = float(raw_lat), float(raw_lng)
    except ValueError:
        return "MISMATCH", "MISMATCH", "원천 좌표 해석 불가"
    note = ""
    if 33 <= lo <= 39 and 124 <= la <= 132:
        raw_lat, raw_lng = raw_lng, raw_lat
        note = "위경도 뒤바뀜(정제 규칙: 교환)"
    if not (33 <= float(raw_lat) <= 39 and 124 <= float(raw_lng) <= 132):
        ok = not clean_lat and not clean_lng
        return ("MATCH" if ok else "MISMATCH"), ("MATCH" if ok else "MISMATCH"), "국내 범위 밖 → 정제 좌표 비움"
    out = []
    for raw, cl in ((raw_lat, clean_lat), (raw_lng, clean_lng)):
        if not cl:
            out.append("MISMATCH")
            continue
        a, b = round6(raw)
        out.append("MATCH" if abs(float(cl) - a) < 1e-9 or abs(float(cl) - b) < 1e-9 else "MISMATCH")
    return out[0], out[1], note


def dt14(v):
    v = (v or "").strip()
    return f"{v[0:4]}-{v[4:6]}-{v[6:8]}T{v[8:10]}:{v[10:12]}:{v[12:14]}" if re.fullmatch(r"\d{14}", v) else ""


def d8(v):
    v = (v or "").strip()
    return f"{v[0:4]}-{v[4:6]}-{v[6:8]}" if re.fullmatch(r"\d{8}", v) else ""


def strip_html(v):
    v = re.sub(r"(?i)<br\s*/?>", "\n", v or "")
    v = re.sub(r"<[^>]+>", "", v)
    lines = [nfc_ws(x) for x in v.replace("\r", "").split("\n")]
    return "\n".join(x for x in lines if x)


def class_map():
    import openpyxl
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True, read_only=True)
    concept_class, tour_ct, food_ind, park_type = {}, {}, {}, {}
    for r in wb["클래스 매핑"].iter_rows(min_row=3, max_row=14, values_only=True):
        concept = str(r[0]).split(":", 1)[1]
        concept_class[concept] = str(r[4]).split(":", 1)[1]
        src = str(r[3] or "")
        m = re.search(r"TourAPI (?:contenttypeid )?(\d+)", src)
        if m:
            tour_ct[m.group(1)] = concept
        m = re.search(r"식품접객업 (\S+)", src)
        if m:
            food_ind[m.group(1)] = concept
        m = re.search(r"주차장유형 (\S+)", src)
        if m:
            park_type[m.group(1)] = concept
    return concept_class, tour_ct, food_ind, park_type


def main():
    ck = Checks("audit_source_values")
    g = load_graph()
    concept_class, tour_ct, food_ind, park_type = class_map()
    clean = {ds: {r["content_id"]: r for r in read_csv(p)} for ds, p in CLEAN.items()}
    clean_rows_list = {ds: read_csv(p) for ds, p in CLEAN.items()}
    beop = {r["beopjeong_code"]: r for r in read_csv(F_BEOP_NORM)}
    import audit_admin_rederive as _adm
    _tbl = _adm.build_table()
    global ADMIN_DERIVE, ADMIN_SGG
    ADMIN_DERIVE = lambda addr: _adm.derive(addr, *_tbl)  # noqa: E731
    ADMIN_SGG = _tbl[0]["beopjeong_code"]
    P = lambda ds, i: f"{BASE}place/{ds}/{i}"  # noqa: E731
    R = lambda ds, i: f"{BASE}source/{ds}/{i}"  # noqa: E731

    # ───────── TourAPI ─────────
    titems = json.loads(F_TOUR_RAW.read_text(encoding="utf-8"))["items"]
    traw = {x["contentid"]: x for x in titems}
    for cid, d in (("T-ID", "contentid → kogdt:sourceId"), ("T-NAME-P", "title → 장소 schema:name"), ("T-NAME-R", "title → 원천 레코드 schema:name"),
                   ("T-ADDR", "addr1+addr2 → schema:address"), ("T-ZIP", "zipcode → schema:postalCode"), ("T-TEL", "tel → schema:telephone"),
                   ("T-LAT", "mapy → schema:latitude"), ("T-LNG", "mapx → schema:longitude"), ("T-ADMIN", "주소 판정 → kogdt:inAdminArea"),
                   ("T-CAT", "contenttypeid → kogdt:category"), ("T-CLASS", "contenttypeid → rdf:type schema 클래스"),
                   ("T-CREATED", "createdtime → dcterms:created"), ("T-MODIFIED", "modifiedtime → dcterms:modified"), ("T-CRS", "좌표 판정 → kogdt:crsStatus")):
        row = {"T-ID": 1, "T-NAME-P": 2, "T-NAME-R": 2, "T-ADDR": 3, "T-ZIP": 4, "T-TEL": 5, "T-LAT": 6, "T-LNG": 6, "T-ADMIN": 7, "T-CAT": 8,
               "T-CLASS": 8, "T-CREATED": 11, "T-MODIFIED": 12, "T-CRS": 15}[cid]
        rule = {"T-ID": "R-ID", "T-NAME-P": "R-NFC", "T-NAME-R": "R-NFC", "T-ADDR": "R-ADDR12", "T-ZIP": "R-ID", "T-TEL": "R-NFC", "T-LAT": "R-COORD6",
                "T-LNG": "R-COORD6", "T-ADMIN": "R-ADMIN", "T-CAT": "R-K5", "T-CLASS": "R-CLASS", "T-CREATED": "R-DT14", "T-MODIFIED": "R-DT14",
                "T-CRS": "R-CRS"}[cid]
        meta(cid, row, "tourapi", d, rule)
    for cid, c in clean["tourapi"].items():
        x = traw.get(cid)
        p, r = P("tourapi", cid), R("tourapi", cid)
        if x is None:
            for k in ("T-ID",):
                put(k, ds="tourapi", raw_file=F_TOUR_RAW, key=cid, s1="NOT_VERIFIED", s2="NOT_VERIFIED", reason="원천 항목 없음")
            continue
        base = dict(ds="tourapi", raw_file=F_TOUR_RAW, key=f"contentid={cid}")
        s, o, why = s2_literal(g, r, VOC + "sourceId", c["content_id"], ("plain",))
        put("T-ID", **base, raw_col="contentid", raw_val=x["contentid"], norm_col="content_id", norm_val=c["content_id"], subj=r,
            pred=VOC + "sourceId", obj=o, s1=cmp1(x["contentid"], c["content_id"]), s2=s, reason=why)
        e = nfc_ws(x.get("title"))
        for k, subj in (("T-NAME-P", p), ("T-NAME-R", r)):
            s, o, why = s2_literal(g, subj, SC + "name", c["name"], ("lang", "ko"))
            put(k, **base, raw_col="title", raw_val=x.get("title"), norm_col="name", norm_val=c["name"], subj=subj, pred=SC + "name", obj=o,
                s1=cmp1(e, c["name"]), s2=s, reason=why)
        e = nfc_ws((nfc_ws(x.get("addr1")) + " " + nfc_ws(x.get("addr2"))).strip())
        s, o, why, an = s2_addr(g, p, c["addr"])
        put("T-ADDR", **base, raw_col="addr1+addr2", raw_val=f"{x.get('addr1', '')} | {x.get('addr2', '')}", norm_col="addr", norm_val=c["addr"],
            subj=an, pred=SC + "name", obj=o, s1=cmp1(e, c["addr"]), s2=s, reason=why)
        z = str(x.get("zipcode") or "").strip()
        s, o, why = s2_literal(g, an, SC + "postalCode", c.get("zipcode", ""), ("plain",))
        if g.objs(p, SC + "postalCode"):
            s, why = "UNEXPECTED_IN_RDF", "우편번호가 장소에 직접 붙음(PostalAddress 노드에만 있어야 함)"
        put("T-ZIP", **base, raw_col="zipcode", raw_val=z, norm_col="zipcode", norm_val=c.get("zipcode", ""), subj=an, pred=SC + "postalCode",
            obj=o, s1=cmp1(z, c.get("zipcode", "")), s2=s, reason=why)
        e = nfc_ws(x.get("tel"))
        s, o, why = s2_literal(g, p, SC + "telephone", c["tel"], ("plain",))
        put("T-TEL", **base, raw_col="tel", raw_val=x.get("tel"), norm_col="tel", norm_val=c["tel"], subj=p, pred=SC + "telephone", obj=o,
            s1=cmp1(e, c["tel"]), s2=s, reason=why)
        la1, lo1, note = coord_s1(x.get("mapy"), x.get("mapx"), c["lat"], c["lng"])
        for k, raw_col, rv, cl, pr, s1 in (("T-LAT", "mapy", x.get("mapy"), c["lat"], SC + "latitude", la1),
                                           ("T-LNG", "mapx", x.get("mapx"), c["lng"], SC + "longitude", lo1)):
            s, o, why = s2_literal(g, p, pr, cl, ("dt", XSD + "decimal"))
            put(k, **base, raw_col=raw_col, raw_val=rv, norm_col=pr.rsplit("/", 1)[1][:3], norm_val=cl, subj=p, pred=pr, obj=o, s1=s1, s2=s,
                reason="; ".join(x_ for x_ in (why, note) if x_))
        # 법정동(부분 재현)
        code = c.get("area_code", "")
        s, o, why = s2_iri(g, p, VOC + "inAdminArea", f"{BASE}admin/{code}" if code else "")
        plaus, pnote = "NOT_VERIFIED", ""
        b = beop.get(code)
        if True:
            d_code, d_level, d_why = ADMIN_DERIVE(c["addr"])
            # 정제 R04f(4차): 주소로 시군구를 못 찾은 TourAPI 행은 원천 항목 자신의 lDongRegnCd+lDongSignguCd가 군산시이면 시군구 코드만.
            # 원천 값은 정제본이 아니라 원천 항목(x)에서 직접 읽는다.
            src5 = str(x.get("lDongRegnCd") or "").strip() + str(x.get("lDongSignguCd") or "").strip()
            if not d_code and d_why in ("시도 미확인", "시군구 미확인", "주소 결측") and src5 == ADMIN_SGG[:5]:
                d_code, d_level, d_why = ADMIN_SGG, "sigungu", f"R04f 원천 법정동 시군구 코드 {src5}, 주소: {d_why}"
            plaus = "MATCH" if d_code == code else "MISMATCH"
            pnote = f"독립 재도출 {d_code or '코드 없음'}({d_level or '-'}, {d_why})"
        elif not code:
            plaus, pnote = "MATCH", "정제 area_code 없음"
        elif not b:
            plaus, pnote = "MISMATCH", "법정동 표에 없는 코드"
        elif not code.startswith("52130"):
            plaus, pnote = "MISMATCH", "군산(52130) 밖 코드"
        elif b["level"] in ("sigungu",):
            plaus, pnote = "MATCH", "시군구 수준(동 판정 불가 → 시군구로 둠)"
        else:
            names = [b.get("eupmyeondong_name", ""), b.get("ri_name", "")]
            names = [n for n in names if n]
            hit = [n for n in names if n in (c["addr"] or "")]
            alt = re.sub(r"(동|리|면|읍)$", "", names[-1]) if names else ""
            plaus = "MATCH" if hit else "NOT_VERIFIED"
            pnote = f"주소에 '{'/'.join(hit)}' 있음" if hit else f"주소에 동·리 이름 없음(도로명 주소 판정 등 재현 못 함: {'/'.join(names)})"
        put("T-ADMIN", **base, raw_col="(addr → 법정동)", raw_val=c["addr"], norm_col="area_code", norm_val=code, subj=p, pred=VOC + "inAdminArea",
            obj=o, s1=plaus, s2=s, reason="; ".join(z_ for z_ in (why, pnote) if z_))
        ct = str(x.get("contenttypeid") or "")
        concept = tour_ct.get(ct, "")
        cc = (c.get("k5_skos_concept_id") or "").split(":", 1)[-1]
        s, o, why = s2_iri(g, p, VOC + "category", VOC + cc if cc else "")
        put("T-CAT", **base, raw_col="contenttypeid", raw_val=ct, norm_col="k5_skos_concept_id", norm_val=c.get("k5_skos_concept_id"),
            subj=p, pred=VOC + "category", obj=o, s1=cmp1(concept, cc), s2=s, reason=why)
        cls = concept_class.get(cc, "")
        if ct in ("15", "25"):
            # 2026-12-05 분리: 원천 유형이 행사(15)·여행코스(25)인 레코드는 장소 노드와 행사·코스 개체가 따로 있어야 한다.
            # 장소 노드는 schema:Place만, 어휘표의 클래스(schema:Event·TouristTrip)는 같은 레코드에서 나온 별도 개체에만 있어야 일치로 본다.
            link = SC + "location" if ct == "15" else DC + "spatial"
            ents = [e for e, ts in g.types.items() if (SC + cls) in ts and ("I", p) in g.objs(e, link) and ("I", r) in g.objs(e, PROV + "wasDerivedFrom")]
            ptypes = g.types.get(p, set())
            has = (SC + "Place") in ptypes and (SC + cls) not in ptypes and len(ents) == 1
            put("T-CLASS", **base, raw_col="contenttypeid", raw_val=ct, norm_col="(K5 → schema: 별도 개체)", norm_val=cls + " + 장소 노드 Place", subj=p, pred=RDF_TYPE,
                obj=("I", SC + "Place"), s1=cmp1(concept, cc), s2="MATCH" if has else "MISSING_IN_RDF",
                reason=f"장소 노드 유형 {sorted(t.rsplit('/', 1)[1] for t in ptypes)} · 같은 레코드의 {cls} 개체 {len(ents)}개")
        else:
            has = (SC + cls) in g.types.get(p, set())
            put("T-CLASS", **base, raw_col="contenttypeid", raw_val=ct, norm_col="(K5 → schema)", norm_val=cls, subj=p, pred=RDF_TYPE,
                obj=("I", SC + cls), s1=cmp1(concept, cc), s2="MATCH" if has else "MISSING_IN_RDF")
        for k, rc, nc, pr in (("T-CREATED", "createdtime", "k4_created_iso", DC + "created"), ("T-MODIFIED", "modifiedtime", "k4_modified_iso", DC + "modified")):
            e = dt14(x.get(rc))
            s, o, why = s2_literal(g, r, pr, c.get(nc, ""), ("dt", XSD + "dateTime"))
            put(k, **base, raw_col=rc, raw_val=x.get(rc), norm_col=nc, norm_val=c.get(nc), subj=r, pred=pr, obj=o, s1=cmp1(e, c.get(nc, "")), s2=s, reason=why)
        exp = "declared_wgs84" if c["lat"] else ""
        s, o, why = s2_iri(g, p, VOC + "crsStatus", f"{BASE}concept/crsStatus/{c['k2_crs_status']}" if c["k2_crs_status"] else "")
        put("T-CRS", **base, raw_col="(WGS84 선언)", raw_val="TourAPI 명세 WGS84", norm_col="k2_crs_status", norm_val=c["k2_crs_status"], subj=p,
            pred=VOC + "crsStatus", obj=o, s1=cmp1(exp, c["k2_crs_status"]), s2=s, reason=why)
    out_scope = sorted(set(traw) - set(clean["tourapi"]))
    meta("T-SCOPE", 1, "tourapi", "원천에 있으나 정제 범위 밖 TourAPI 항목이 그래프에 없어야 함", "R-ID")
    for cid in out_scope:
        present = g.is_subject(P("tourapi", cid)) or g.is_subject(R("tourapi", cid))
        put("T-SCOPE", ds="tourapi", raw_file=F_TOUR_RAW, key=f"contentid={cid}", raw_col="contentid", raw_val=cid, subj=P("tourapi", cid),
            s1="MATCH", s2="UNEXPECTED_IN_RDF" if present else "OMITTED_OK", reason="범위 밖(data/review/gunsan_scope_review.csv)")

    # ───────── Accessibility ─────────
    araw = {x["contentid"]: x for x in json.loads(F_ACC_RAW.read_text(encoding="utf-8"))["items"]}
    meta("A-LINK", 20, "accessibility", "contentid → TourAPI 장소 kogdt:hasSourceRecord", "R-LINK")
    meta("A-NAME", 21, "accessibility", "title → 원천 레코드 schema:name", "R-NFC")
    meta("A-CREATED", 23, "accessibility", "createdtime → dcterms:created", "R-DT14")
    meta("A-MODIFIED", 23, "accessibility", "modifiedtime → dcterms:modified", "R-DT14")
    meta("A-DETAIL", 24, "accessibility", "상세 수집 여부 → 무장애 판정 kogdt:reasonCode", "R-COND")
    cond_by_place = defaultdict(list)
    for s_, o in g.pidx[RDF_TYPE]:
        if o == ("I", VOC + "ConditionAssertion"):
            cond_by_place[s_.split("/condition/")[0]].append(s_)

    def reason_of(cs):
        x = g.iris(cs, VOC + "reasonCode")
        return x[0].rsplit("/", 1)[1] if x else ""

    def status_of(cs):
        x = g.iris(cs, VOC + "conditionStatus")
        return x[0].rsplit("/", 1)[1] if x else ""

    for cid, c in clean["accessibility"].items():
        x = araw.get(cid, {})
        r = R("accessibility", cid)
        base = dict(ds="accessibility", raw_file=F_ACC_RAW, key=f"contentid={cid}")
        tp = P("tourapi", cid)
        linked = ("I", r) in g.objs(tp, VOC + "hasSourceRecord")
        put("A-LINK", **base, raw_col="contentid", raw_val=x.get("contentid", ""), norm_col="content_id", norm_val=cid, subj=tp,
            pred=VOC + "hasSourceRecord", obj=("I", r), s1="MATCH" if cid in traw else "MISMATCH",
            s2="MATCH" if linked else "MISSING_IN_RDF", reason="" if cid in traw else "같은 contentid TourAPI 원천 없음")
        s, o, why = s2_literal(g, r, SC + "name", c["name"], ("lang", "ko"))
        put("A-NAME", **base, raw_col="title", raw_val=x.get("title"), norm_col="name", norm_val=c["name"], subj=r, pred=SC + "name", obj=o,
            s1=cmp1(nfc_ws(x.get("title")), c["name"]) if x else "NOT_VERIFIED", s2=s, reason=why)
        for k, rc, nc, pr in (("A-CREATED", "createdtime", "k4_created_iso", DC + "created"), ("A-MODIFIED", "modifiedtime", "k4_modified_iso", DC + "modified")):
            s, o, why = s2_literal(g, r, pr, c.get(nc, ""), ("dt", XSD + "dateTime"))
            put(k, **base, raw_col=rc, raw_val=x.get(rc), norm_col=nc, norm_val=c.get(nc), subj=r, pred=pr, obj=o,
                s1=cmp1(dt14(x.get(rc)), c.get(nc, "")) if x else "NOT_VERIFIED", s2=s, reason=why)
        fetched = (D_ACC_DETAIL / f"{cid}.json").exists()
        exp = "fetched" if fetched else "not_collected"
        acc_conds = [cs for cs in cond_by_place.get(tp, []) if "/condition/ACCESSIBILITY." in cs]
        reasons = Counter(reason_of(cs) for cs in acc_conds)
        if exp == "not_collected":
            ok = acc_conds and set(reasons) == {"ACC_DETAIL_NOT_COLLECTED"}
        else:
            ok = acc_conds and "ACC_DETAIL_NOT_COLLECTED" not in reasons
        put("A-DETAIL", ds="accessibility", raw_file=D_ACC_DETAIL, key=f"contentid={cid}", raw_col="details/{id}.json 존재",
            raw_val="있음" if fetched else "없음", norm_col="detail_status", norm_val=c.get("detail_status"), subj=tp, pred=VOC + "reasonCode",
            obj=("L", ",".join(f"{k}×{v}" for k, v in reasons.items()), "", ""), s1=cmp1(exp, c.get("detail_status")),
            s2="MATCH" if ok else "MISMATCH", reason=f"무장애 판정 {len(acc_conds)}건")

    # ───────── 조건 관측·판정(무장애 상세 22, 반려동물 31·33, 식품접객업 44, 주차장 59, 공간 관측) ─────────
    obs = read_csv(CON / "condition_observations.csv")
    ca = {(a["place_id"], a["condition"]): a for a in read_csv(CON / "condition_assertions.csv") if a["observation_count"] != "0"}
    places_c = {p_["place_id"]: p_ for p_ in read_csv(CON / "places.csv")}
    praw = {}
    for x in json.loads(F_PET_RAW.read_text(encoding="utf-8"))["items"]:
        r_ = x.get("raw")
        if isinstance(r_, str):  # 원천 파일에 파이썬 dict 표기 문자열로 저장됨 — 그대로 해석만 한다
            r_ = ast.literal_eval(r_) if r_.strip().startswith("{") else {}
        praw[x["contentid"]] = {**x, "raw": r_ or {}}
    fraw, fline = {}, {}
    import csv as _csv
    with open(F_FOOD_RAW, encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(_csv.DictReader(f), start=2):
            fraw[row["BSN_LCNS_LEDG_NO"]] = row
            fline[row["BSN_LCNS_LEDG_NO"]] = i
    kraw = {r_["parking_id"]: r_ for r_ in read_csv(F_PARK_RAW)}
    detail_cache = {}
    meta("A-OBS", 22, "accessibility", "무장애 상세 원문 → 관측 raw_value → kogdt:ConditionAssertion(상태·사유)", "R-COND")
    meta("P-TYPE", 31, "pettour", "acmpyTypeCd → 반려동물 판정 상태·한정", "R-COND")
    meta("P-STATUS", 33, "pettour", "조회 결과 status → 반려동물 판정 사유", "R-COND")
    meta("F-PET", 44, "foodservice", "PET_OUTIN_YN → 반려동물 판정", "R-COND")
    meta("K-HOURS", 59, "parking", "운영시각 → 운영시간 판정", "R-COND")
    meta("X-PARKOBS", "(범위 밖)", "tourapi·foodservice", "근접 주차장 후보 수 → 공영주차장 300m 판정(계약 계산값)", "R-COND")
    PET_TYPE_RULE = {"전구역 동반가능": ("MET", "ALL_AREAS"), "일부구역 동반가능": ("MET", "PARTIAL_AREAS")}
    for ob in obs:
        src, sid = ob["source_record_key"].split(":", 1)
        pl = places_c[ob["place_id"]]
        psrc, pid_ = pl["anchor_source_record_key"].split(":", 1)
        cs = f"{BASE}place/{psrc}/{pid_}/condition/{ob['condition']}"
        a = ca.get((ob["place_id"], ob["condition"]))
        gs, gr = status_of(cs), reason_of(cs)
        gq = g.iris(cs, VOC + "qualifier")
        gq = gq[0].rsplit("/", 1)[1] if gq else ""
        gids = sorted(o_[1] for o_ in g.lits(cs, VOC + "observationId"))
        gder = sorted(g.iris(cs, PROV + "wasDerivedFrom"))
        s2 = "MATCH"
        why = []
        if not g.is_subject(cs):
            s2, why = "MISSING_IN_RDF", ["판정 노드 없음"]
        else:
            if a and (gs, gr, gq) != (a["status"], a["reason"], a["qualifier"]):
                s2 = "MISMATCH"
                why.append(f"RDF {gs}/{gr}/{gq} ≠ 계약 {a['status']}/{a['reason']}/{a['qualifier']}")
            if ob["observation_id"] not in gids:
                s2 = "MISMATCH"
                why.append("관측 ID 없음")
            if R(src, sid) not in gder:
                s2 = "MISMATCH"
                why.append("prov:wasDerivedFrom이 관측 원천 레코드를 가리키지 않음")
        fld, rv, s1, raw_file, key = ob["source_field"], ob["raw_value"], "NA", "", ob["source_record_key"]
        if src == "accessibility" and fld.startswith("acc_"):
            cid = "A-OBS"
            k = fld[4:-4]
            if sid not in detail_cache:
                fp = D_ACC_DETAIL / f"{sid}.json"
                detail_cache[sid] = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else None
            dd = detail_cache[sid]
            raw_file = D_ACC_DETAIL / f"{sid}.json"
            if dd is None:
                s1, why = "NOT_VERIFIED", why + ["상세 원천 파일 없음"]
                raw_val = ""
            else:
                raw_val = dd.get(k, "")
                if raw_val == rv or strip_html(raw_val) == rv:
                    s1 = "MATCH"
                elif nfc_ws(strip_html(raw_val)) == nfc_ws(rv) or nfc_ws(raw_val) == rv:
                    s1 = "MATCH"
                    why = why + ["원천 줄바꿈이 N1·N2(연속 공백 1칸)로 공백이 됨 — 허용 변환, 다만 줄 구분 정보는 관측값에서 사라짐"]
                else:
                    s1 = "MISMATCH"
                exp_status = "INDETERMINATE" if strip_html(raw_val) else "NO_INFORMATION"
                if a and a["status"] != exp_status:
                    s2, why = "MISMATCH", why + [f"원천 {'텍스트 있음' if exp_status == 'INDETERMINATE' else '빈 값'} → 기대 {exp_status}, 계약 {a['status']}"]
            put(cid, ds="accessibility", raw_file=raw_file, key=key, raw_col=f"detail.{k}", raw_val=raw_val, norm_col=fld, norm_val=rv,
                subj=cs, pred=VOC + "conditionStatus", obj=("L", f"{gs}/{gr}", "", ""), s1=s1, s2=s2, reason="; ".join(why))
        elif src == "accessibility":
            continue  # detail_status 관측은 A-DETAIL에서 장소 단위로 본다
        elif src == "pettour":
            x = praw.get(sid, {})
            if fld == "acmpy_type":
                raw_val = (x.get("raw") or {}).get("acmpyTypeCd", "")
                s1 = cmp1(strip_html(raw_val), rv)
                exp = PET_TYPE_RULE.get(rv)
                if exp and (gs, gq) != exp:
                    s2, why = "MISMATCH", why + [f"기대 {exp}"]
                put("P-TYPE", ds="pettour", raw_file=F_PET_RAW, key=key, raw_col="acmpyTypeCd", raw_val=raw_val, norm_col=fld, norm_val=rv,
                    subj=cs, pred=VOC + "conditionStatus", obj=("L", f"{gs}/{gr}/{gq}", "", ""), s1=s1, s2=s2, reason="; ".join(why))
            else:
                raw_val = x.get("status", "")
                s1 = cmp1(raw_val, rv)
                put("P-STATUS", ds="pettour", raw_file=F_PET_RAW, key=key, raw_col="status", raw_val=raw_val, norm_col=fld, norm_val=rv,
                    subj=cs, pred=VOC + "reasonCode", obj=("L", f"{gs}/{gr}", "", ""), s1=s1, s2=s2, reason="; ".join(why))
        elif src == "foodservice" and fld == "pet_allowed":
            x = fraw.get(sid, {})
            raw_val = x.get("PET_OUTIN_YN", "")
            s1 = cmp1(nfc_ws(raw_val), rv)
            exp_status = "INDETERMINATE" if rv in ("Y", "N") else "NO_INFORMATION"
            if gs != exp_status:
                s2, why = "MISMATCH", why + [f"기대 {exp_status}(Y/N 의미 미확인)"]
            put("F-PET", ds="foodservice", raw_file=F_FOOD_RAW, key=f"line {fline.get(sid)} · BSN_LCNS_LEDG_NO={sid}", raw_col="PET_OUTIN_YN",
                raw_val=raw_val, norm_col=fld, norm_val=rv, subj=cs, pred=VOC + "conditionStatus", obj=("L", f"{gs}/{gr}", "", ""), s1=s1, s2=s2,
                reason="; ".join(why))
        elif src == "parking":
            x = kraw.get(sid, {})
            cols = ["평일운영시작시각", "평일운영종료시각", "토요일운영시작시각", "토요일운영종료시각", "공휴일운영시작시각", "공휴일운영종료시각"]
            vals = [x.get(k_, "") for k_ in cols]
            s1 = "MATCH" if len(set(vals)) and rv == f"{vals[0]}~{vals[1]}" and vals[0::2] == [vals[0]] * 3 and vals[1::2] == [vals[1]] * 3 else (
                "NOT_VERIFIED" if not x else "MISMATCH")
            put("K-HOURS", ds="parking", raw_file=F_PARK_RAW, key=f"parking_id={sid}", raw_col="운영시각 6열", raw_val="|".join(vals), norm_col=fld,
                norm_val=rv, subj=cs, pred=VOC + "conditionStatus", obj=("L", f"{gs}/{gr}", "", ""), s1=s1, s2=s2, reason="; ".join(why) or
                ("평일·토·공휴일 같은 값이면 한 구간으로 요약" if s1 == "MATCH" else "요약 규칙 재현 실패"))
        else:
            put("X-PARKOBS", ds=src, key=key, raw_col=fld, raw_val=rv, norm_col=fld, norm_val=rv, subj=cs, pred=VOC + "conditionStatus",
                obj=("L", f"{gs}/{gr}", "", ""), s1="NA", s2=s2, reason="; ".join(why) or "원천 값이 아닌 계약 계산값(근접 후보 수) — 원천 대조 대상 아님")
    # RDF에 있으나 관측이 없는 판정(판정 노드 수 일치)
    meta("COND-COUNT", "(범위 밖)", "all", "RDF 판정 노드 = 계약 명시 판정(관측 1건 이상)", "R-COND")
    g_conds = sum(len(v) for v in cond_by_place.values())
    put("COND-COUNT", ds="all", key="ConditionAssertion", norm_col="condition_assertions(observation_count≥1)", norm_val=str(len(ca)),
        obj=("L", str(g_conds), "", ""), s1="NA", s2="MATCH" if g_conds == len(ca) else "MISMATCH")

    # ───────── PetTour 연결·설명 ─────────
    meta("P-LINK", 30, "pettour", "contentid → TourAPI 장소 kogdt:hasSourceRecord", "R-LINK")
    meta("P-DESC", 32, "pettour", "acmpyPsblCpam·acmpyNeedMtr·etcAcmpyInfo → schema:description", "R-JOIN")
    meta("P-NAME", "(어휘표 없음)", "pettour", "반려동물 원천 레코드 schema:name(원천에 제목 없음 — TourAPI 제목)", "R-NFC")
    for cid, c in clean["pettour"].items():
        x = praw.get(cid, {})
        rr = x.get("raw") or {}
        r = R("pettour", cid)
        tp = P("tourapi", cid)
        put("P-LINK", ds="pettour", raw_file=F_PET_RAW, key=f"contentid={cid}", raw_col="contentid", raw_val=x.get("contentid", ""),
            norm_col="content_id", norm_val=cid, subj=tp, pred=VOC + "hasSourceRecord", obj=("I", r),
            s1="MATCH" if cid in traw else "MISMATCH", s2="MATCH" if ("I", r) in g.objs(tp, VOC + "hasSourceRecord") else "MISSING_IN_RDF")
        parts_raw = [strip_html(rr.get(k, "")) for k in ("acmpyPsblCpam", "acmpyNeedMtr", "etcAcmpyInfo")]
        parts_clean = [c.get(k, "") for k in ("acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info")]
        exp = "\n".join(v for v in parts_clean if v)
        s, o, why = s2_literal(g, r, SC + "description", exp, ("lang", "ko"))
        put("P-DESC", ds="pettour", raw_file=F_PET_RAW, key=f"contentid={cid}", raw_col="acmpyPsblCpam|acmpyNeedMtr|etcAcmpyInfo",
            raw_val=" | ".join(rr.get(k, "") for k in ("acmpyPsblCpam", "acmpyNeedMtr", "etcAcmpyInfo")), norm_col="(결합)", norm_val=exp,
            subj=r, pred=SC + "description", obj=o, s1="MATCH" if parts_raw == parts_clean else "MISMATCH", s2=s, reason=why)
        s, o, why = s2_literal(g, r, SC + "name", c["name"], ("lang", "ko"))
        tt = nfc_ws(traw.get(cid, {}).get("title"))
        put("P-NAME", ds="pettour", raw_file=F_TOUR_RAW, key=f"contentid={cid}", raw_col="(TourAPI title)", raw_val=traw.get(cid, {}).get("title", ""),
            norm_col="name", norm_val=c["name"], subj=r, pred=SC + "name", obj=o, s1=cmp1(tt, c["name"]) if cid in traw else "NOT_VERIFIED",
            s2=s, reason="; ".join(z for z in (why, "반려동물 원천에는 제목이 없어 TourAPI 제목과 대조") if z))

    # ───────── Foodservice ─────────
    for cid, row, d, rule in (("F-ID", 36, "BSN_LCNS_LEDG_NO → kogdt:sourceId", "R-ID"), ("F-LCNS", 37, "LCNS_NO → schema:identifier → PropertyValue", "R-PV"),
                              ("F-NAME-P", 38, "BSSH_NM → 장소 schema:name", "R-NFC"), ("F-NAME-R", 38, "BSSH_NM → 원천 레코드 schema:name", "R-NFC"),
                              ("F-CAT", 39, "INDUTY_NM → kogdt:category", "R-K5"), ("F-CLASS", 39, "INDUTY_NM → rdf:type", "R-CLASS"),
                              ("F-ADDR", 40, "LOCP_ADDR → schema:address", "R-NFC"), ("F-LAT", 41, "SITE_Y → schema:latitude", "R-COORD6"),
                              ("F-LNG", 41, "SITE_X → schema:longitude", "R-COORD6"), ("F-LDATE", 42, "PRMS_DT → kogdt:licenseDate", "R-D8"),
                              ("F-CRS", "(어휘표 없음)", "좌표 → kogdt:crsStatus(선언 미확인)", "R-CRS")):
        meta(cid, row, "foodservice", d, rule)
    for cid, c in clean["foodservice"].items():
        x = fraw.get(cid)
        p, r = P("foodservice", cid), R("foodservice", cid)
        base = dict(ds="foodservice", raw_file=F_FOOD_RAW, key=f"line {fline.get(cid)} · BSN_LCNS_LEDG_NO={cid}")
        if x is None:
            put("F-ID", **base, s1="NOT_VERIFIED", s2="NOT_VERIFIED", reason="원천 행 없음")
            continue
        s, o, why = s2_literal(g, r, VOC + "sourceId", cid, ("plain",))
        put("F-ID", **base, raw_col="BSN_LCNS_LEDG_NO", raw_val=x["BSN_LCNS_LEDG_NO"], norm_col="content_id", norm_val=cid, subj=r, pred=VOC + "sourceId",
            obj=o, s1=cmp1(x["BSN_LCNS_LEDG_NO"].strip(), cid), s2=s, reason=why)
        pv = r + "/identifier/LCNS_NO"
        lic = c.get("license_no", "")
        linked = ("I", pv) in g.objs(r, SC + "identifier")
        s, o, why = s2_literal(g, pv, SC + "value", lic, ("plain",))
        if lic and not linked:
            s, why = "MISSING_IN_RDF", "schema:identifier 연결 없음"
        if lic and ("L", "LCNS_NO", "", "") not in g.objs(pv, SC + "propertyID"):
            s, why = "MISMATCH", "propertyID 없음"
        put("F-LCNS", **base, raw_col="LCNS_NO", raw_val=x["LCNS_NO"], norm_col="license_no", norm_val=lic, subj=pv, pred=SC + "value", obj=o,
            s1=cmp1(nfc_ws(x["LCNS_NO"]), lic), s2=s, reason=why)
        for k, subj in (("F-NAME-P", p), ("F-NAME-R", r)):
            s, o, why = s2_literal(g, subj, SC + "name", c["name"], ("lang", "ko"))
            put(k, **base, raw_col="BSSH_NM", raw_val=x["BSSH_NM"], norm_col="name", norm_val=c["name"], subj=subj, pred=SC + "name", obj=o,
                s1=cmp1(nfc_ws(x["BSSH_NM"]), c["name"]), s2=s, reason=why)
        concept = food_ind.get(x["INDUTY_NM"].strip(), "")
        cc = (c.get("k5_skos_concept_id") or "").split(":", 1)[-1]
        s, o, why = s2_iri(g, p, VOC + "category", VOC + cc if cc else "")
        put("F-CAT", **base, raw_col="INDUTY_NM", raw_val=x["INDUTY_NM"], norm_col="k5_skos_concept_id", norm_val=c.get("k5_skos_concept_id"),
            subj=p, pred=VOC + "category", obj=o, s1=cmp1(concept, cc), s2=s, reason=why)
        cls = concept_class.get(cc, "")
        put("F-CLASS", **base, raw_col="INDUTY_NM", raw_val=x["INDUTY_NM"], norm_col="(K5 → schema)", norm_val=cls, subj=p, pred=RDF_TYPE,
            obj=("I", SC + cls), s1=cmp1(concept, cc), s2="MATCH" if (SC + cls) in g.types.get(p, set()) else "MISSING_IN_RDF")
        s, o, why, an = s2_addr(g, p, c["addr"])
        put("F-ADDR", **base, raw_col="LOCP_ADDR", raw_val=x["LOCP_ADDR"], norm_col="addr", norm_val=c["addr"], subj=an, pred=SC + "name", obj=o,
            s1=cmp1(nfc_ws(x["LOCP_ADDR"]), c["addr"]), s2=s, reason=why)
        la1, lo1, note = coord_s1(x["SITE_Y"], x["SITE_X"], c["lat"], c["lng"])
        for k, rc, cl, pr, s1 in (("F-LAT", "SITE_Y", c["lat"], SC + "latitude", la1), ("F-LNG", "SITE_X", c["lng"], SC + "longitude", lo1)):
            s, o, why = s2_literal(g, p, pr, cl, ("dt", XSD + "decimal"))
            put(k, **base, raw_col=rc, raw_val=x[rc], norm_col=pr.rsplit("/", 1)[1][:3], norm_val=cl, subj=p, pred=pr, obj=o, s1=s1, s2=s,
                reason="; ".join(z for z in (why, note) if z))
        s, o, why = s2_literal(g, r, VOC + "licenseDate", c.get("k4_license_date_iso", ""), ("dt", XSD + "date"))
        put("F-LDATE", **base, raw_col="PRMS_DT", raw_val=x["PRMS_DT"], norm_col="k4_license_date_iso", norm_val=c.get("k4_license_date_iso"), subj=r,
            pred=VOC + "licenseDate", obj=o, s1=cmp1(d8(x["PRMS_DT"]), c.get("k4_license_date_iso", "")), s2=s, reason=why)
        exp = "assumed_wgs84_unverified" if c["lat"] else ""
        s, o, why = s2_iri(g, p, VOC + "crsStatus", f"{BASE}concept/crsStatus/{c['k2_crs_status']}" if c["k2_crs_status"] else "")
        put("F-CRS", **base, raw_col="(좌표계 선언 없음)", raw_val="", norm_col="k2_crs_status", norm_val=c["k2_crs_status"], subj=p,
            pred=VOC + "crsStatus", obj=o, s1=cmp1(exp, c["k2_crs_status"]), s2=s, reason=why)

    # ───────── Parking ─────────
    for cid, row, d, rule in (("K-ID", 51, "parking_id → kogdt:sourceId", "R-ID"), ("K-NID", 52, "주차장관리번호 → kogdt:sourceNaturalId", "R-ID"),
                              ("K-NAME", 53, "주차장명 → schema:name", "R-NFC"), ("K-ADDR", 54, "소재지주소 → schema:address", "R-NFC"),
                              ("K-LAT", 55, "위도 → schema:latitude", "R-COORD6"), ("K-LNG", 55, "경도 → schema:longitude", "R-COORD6"),
                              ("K-CAT", 56, "주차장유형 → kogdt:category", "R-K5"), ("K-CLASS", 56, "주차장유형 → rdf:type", "R-CLASS"),
                              ("K-CAP", 58, "주차구획수 → schema:additionalProperty → PropertyValue", "R-NNI"),
                              ("K-FEE", 60, "요금정보 → schema:isAccessibleForFree", "R-BOOL-FEE"),
                              ("K-DIS", 65, "장애인전용주차구역보유여부 → schema:amenityFeature → LocationFeatureSpecification", "R-BOOL-YN"),
                              ("K-DATE", 66, "데이터기준일자 → schema:dateModified", "R-DISO"), ("K-CRS", "(어휘표 없음)", "좌표 → kogdt:crsStatus", "R-CRS")):
        meta(cid, row, "parking", d, rule)
    for cid, c in clean["parking"].items():
        x = kraw.get(cid)
        p, r = P("parking", cid), R("parking", cid)
        base = dict(ds="parking", raw_file=F_PARK_RAW, key=f"parking_id={cid}")
        if x is None:
            put("K-ID", **base, s1="NOT_VERIFIED", s2="NOT_VERIFIED", reason="제공 파일에 행 없음")
            continue
        s, o, why = s2_literal(g, r, VOC + "sourceId", cid, ("plain",))
        put("K-ID", **base, raw_col="parking_id", raw_val=x["parking_id"], norm_col="content_id", norm_val=cid, subj=r, pred=VOC + "sourceId", obj=o,
            s1=cmp1(x["parking_id"], cid), s2=s, reason=why)
        s, o, why = s2_literal(g, r, VOC + "sourceNaturalId", c.get("source_id", ""), ("plain",))
        put("K-NID", **base, raw_col="source_id(주차장관리번호)", raw_val=x["source_id"], norm_col="source_id", norm_val=c.get("source_id"), subj=r,
            pred=VOC + "sourceNaturalId", obj=o, s1=cmp1(x["source_id"].strip(), c.get("source_id", "")), s2=s, reason=why)
        s, o, why = s2_literal(g, p, SC + "name", c["name"], ("lang", "ko"))
        put("K-NAME", **base, raw_col="name(주차장명)", raw_val=x["name"], norm_col="name", norm_val=c["name"], subj=p, pred=SC + "name", obj=o,
            s1=cmp1(nfc_ws(x["name"]), c["name"]), s2=s, reason=why)
        s, o, why, an = s2_addr(g, p, c["addr"])
        put("K-ADDR", **base, raw_col="address(소재지주소)", raw_val=x["address"], norm_col="addr", norm_val=c["addr"], subj=an, pred=SC + "name",
            obj=o, s1=cmp1(nfc_ws(x["address"]), c["addr"]), s2=s, reason=why)
        la1, lo1, note = coord_s1(x["latitude"], x["longitude"], c["lat"], c["lng"])
        for k, rc, cl, pr, s1 in (("K-LAT", "latitude", c["lat"], SC + "latitude", la1), ("K-LNG", "longitude", c["lng"], SC + "longitude", lo1)):
            s, o, why = s2_literal(g, p, pr, cl, ("dt", XSD + "decimal"))
            put(k, **base, raw_col=rc, raw_val=x[rc], norm_col=pr.rsplit("/", 1)[1][:3], norm_val=cl, subj=p, pred=pr, obj=o, s1=s1, s2=s,
                reason="; ".join(z for z in (why, note) if z))
        concept = park_type.get(nfc_ws(x.get("주차장유형")), "")
        cc = (c.get("k5_skos_concept_id") or "").split(":", 1)[-1]
        s, o, why = s2_iri(g, p, VOC + "category", VOC + cc if cc else "")
        put("K-CAT", **base, raw_col="주차장유형", raw_val=x.get("주차장유형"), norm_col="k5_skos_concept_id", norm_val=c.get("k5_skos_concept_id"),
            subj=p, pred=VOC + "category", obj=o, s1=cmp1(concept, cc), s2=s, reason=why)
        cls = concept_class.get(cc, "")
        put("K-CLASS", **base, raw_col="주차장유형", raw_val=x.get("주차장유형"), norm_col="(K5 → schema)", norm_val=cls, subj=p, pred=RDF_TYPE,
            obj=("I", SC + cls), s1=cmp1(concept, cc), s2="MATCH" if (SC + cls) in g.types.get(p, set()) else "MISSING_IN_RDF")
        cap = c.get("capacity", "")
        pv = p + "/property/capacity"
        exp = cap if cap.isdigit() else ""
        s, o, why = s2_literal(g, pv, SC + "value", exp, ("dt", XSD + "nonNegativeInteger"))
        if exp and ("I", pv) not in g.objs(p, SC + "additionalProperty"):
            s, why = "MISSING_IN_RDF", "additionalProperty 연결 없음"
        put("K-CAP", **base, raw_col="주차구획수", raw_val=x.get("주차구획수"), norm_col="capacity", norm_val=cap, subj=pv, pred=SC + "value", obj=o,
            s1=cmp1(nfc_ws(x.get("주차구획수")), cap), s2=s, reason=why)
        fee = c.get("fee_type", "")
        exp = {"무료": "true", "유료": "false"}.get(fee, "")
        s, o, why = s2_literal(g, p, SC + "isAccessibleForFree", exp, ("dt", XSD + "boolean"))
        put("K-FEE", **base, raw_col="요금정보", raw_val=x.get("요금정보"), norm_col="fee_type", norm_val=fee, subj=p, pred=SC + "isAccessibleForFree",
            obj=o, s1=cmp1(nfc_ws(x.get("요금정보")), fee), s2=s, reason=why)
        dp = c.get("disabled_parking", "")
        fi = p + "/feature/disabled-parking"
        exp = {"Y": "true", "N": "false"}.get(dp, "")
        s, o, why = s2_literal(g, fi, SC + "value", exp, ("dt", XSD + "boolean"))
        if exp and ("I", fi) not in g.objs(p, SC + "amenityFeature"):
            s, why = "MISSING_IN_RDF", "amenityFeature 연결 없음"
        put("K-DIS", **base, raw_col="장애인전용주차구역보유여부", raw_val=x.get("장애인전용주차구역보유여부"), norm_col="disabled_parking", norm_val=dp,
            subj=fi, pred=SC + "value", obj=o, s1=cmp1(nfc_ws(x.get("장애인전용주차구역보유여부")), dp), s2=s, reason=why)
        # 수정 후: 기준일은 장소가 아니라 이 레코드가 속한 데이터셋의 dcterms:modified(xsd:date)로만 진술한다.
        dss = g.iris(r, DC + "isPartOf")
        dsn = dss[0] if len(dss) == 1 else ""
        s, o, why = s2_literal(g, dsn, DC + "modified", c.get("k4_data_ref_date_iso", ""), ("dt", XSD + "date")) if dsn else ("MISSING_IN_RDF", None, "원천 레코드의 데이터셋이 하나가 아님")
        if g.objs(p, SC + "dateModified"):
            s, why = "UNEXPECTED_IN_RDF", "데이터 기준일이 장소의 schema:dateModified로 남아 있음"
        put("K-DATE", **base, raw_col="데이터기준일자", raw_val=x.get("데이터기준일자"), norm_col="k4_data_ref_date_iso", norm_val=c.get("k4_data_ref_date_iso"),
            subj=dsn, pred=DC + "modified", obj=o, s1=cmp1(nfc_ws(x.get("데이터기준일자")), c.get("k4_data_ref_date_iso", "")), s2=s, reason=why)
        exp = "assumed_wgs84_unverified" if c["lat"] else ""
        s, o, why = s2_iri(g, p, VOC + "crsStatus", f"{BASE}concept/crsStatus/{c['k2_crs_status']}" if c["k2_crs_status"] else "")
        put("K-CRS", **base, raw_col="(좌표계 선언 없음)", norm_col="k2_crs_status", norm_val=c["k2_crs_status"], subj=p, pred=VOC + "crsStatus",
            obj=o, s1=cmp1(exp, c["k2_crs_status"]), s2=s, reason=why)

    # ───────── 법정동 ─────────
    braw = {}
    with open(F_BEOP_RAW, encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(_csv.DictReader(f), start=2):
            braw[row["법정동코드"].strip()] = (i, row)
    for cid, row, d, rule in (("B-CODE", 69, "법정동코드 → kogdt:AdminArea admin/{code} · dcterms:identifier", "R-ID"),
                              ("B-NAME", 70, "시도·시군구·읍면동·리명 → schema:name", "R-NFC"),
                              ("B-PARENT", 71, "코드 구조 → schema:containedInPlace", "R-PARENT"), ("B-CREATED", 72, "생성일자 → dcterms:created", "R-DISO")):
        meta(cid, row, "beopjeongdong", d, rule)
    admins = sorted(s_ for s_ in g.spo if s_.startswith(BASE + "admin/"))
    for a_iri in admins:
        code = a_iri.rsplit("/", 1)[1]
        line, x = braw.get(code, (None, None))
        n = beop.get(code, {})
        base = dict(ds="beopjeongdong", raw_file=F_BEOP_RAW, key=f"line {line} · 법정동코드={code}")
        if x is None:
            put("B-CODE", **base, raw_col="법정동코드", s1="NOT_VERIFIED", s2="NOT_VERIFIED", reason="원천 표에 없음")
            continue
        s, o, why = s2_literal(g, a_iri, DC + "identifier", n.get("beopjeong_code", ""), ("plain",))
        put("B-CODE", **base, raw_col="법정동코드", raw_val=code, norm_col="beopjeong_code", norm_val=n.get("beopjeong_code"), subj=a_iri,
            pred=DC + "identifier", obj=o, s1=cmp1(code, n.get("beopjeong_code", "")), s2=s, reason=why)
        e = nfc_ws(" ".join(v for v in (x.get("시도명"), x.get("시군구명"), x.get("읍면동명"), x.get("리명")) if v and v.strip()))
        s, o, why = s2_literal(g, a_iri, SC + "name", n.get("full_name", ""), ("lang", "ko"))
        put("B-NAME", **base, raw_col="시도명·시군구명·읍면동명·리명", raw_val=e, norm_col="full_name", norm_val=n.get("full_name"), subj=a_iri,
            pred=SC + "name", obj=o, s1=cmp1(e, n.get("full_name", "")), s2=s, reason=why)
        if code.endswith("00000000"):
            par = ""
        elif code.endswith("00000"):
            par = code[:2] + "00000000"
        elif code.endswith("00"):
            par = code[:5] + "00000"
        else:
            par = code[:8] + "00"
        s, o, why = s2_iri(g, a_iri, SC + "containedInPlace", f"{BASE}admin/{n.get('parent_code')}" if n.get("parent_code") else "")
        put("B-PARENT", **base, raw_col="(코드 구조)", raw_val=par, norm_col="parent_code", norm_val=n.get("parent_code"), subj=a_iri,
            pred=SC + "containedInPlace", obj=o, s1=cmp1(par, n.get("parent_code", "")), s2=s, reason=why)
        rv = (x.get("생성일자") or "").strip()
        e = rv if re.fullmatch(r"\d{4}-\d{2}-\d{2}", rv) else d8(rv)
        s, o, why = s2_literal(g, a_iri, DC + "created", n.get("created_date", ""), ("dt", XSD + "date"))
        put("B-CREATED", **base, raw_col="생성일자", raw_val=rv, norm_col="created_date", norm_val=n.get("created_date"), subj=a_iri,
            pred=DC + "created", obj=o, s1=cmp1(e, n.get("created_date", "")), s2=s, reason=why)

    # ───────── 카탈로그 ─────────
    for cid, row, d, rule in (("C-ID", 73, "dataset_id → dataset/{id} dcterms:identifier", "R-ID"), ("C-TITLE", 74, "title → schema:name", "R-NFC"),
                              ("C-PUB", 75, "provider → schema:publisher → Organization schema:name", "R-NFC"),
                              ("C-URL", 77, "portal_url → schema:url(xsd:anyURI, URL 형식일 때만)", "R-ID"),
                              ("C-PARTOF", 73, "원천 레코드 dcterms:isPartOf = 계약 dataset_id", "R-ID")):
        meta(cid, row, "catalog", d, rule)
    with open(F_CATALOG, encoding="utf-8-sig", newline="") as f:
        cat = list(_csv.DictReader(f))
    for i, x in enumerate(cat, start=2):
        ds_iri = f"{BASE}dataset/{x['dataset_id']}"
        base = dict(ds="catalog", raw_file=F_CATALOG, key=f"line {i} · dataset_id={x['dataset_id']}")
        s, o, why = s2_literal(g, ds_iri, DC + "identifier", x["dataset_id"], ("plain",))
        put("C-ID", **base, raw_col="dataset_id", raw_val=x["dataset_id"], norm_col="dataset_id", norm_val=x["dataset_id"], subj=ds_iri,
            pred=DC + "identifier", obj=o, s1="MATCH", s2=s, reason=why)
        s, o, why = s2_literal(g, ds_iri, SC + "name", x["title"], ("lang", "ko"))
        put("C-TITLE", **base, raw_col="title", raw_val=x["title"], norm_col="title", norm_val=x["title"], subj=ds_iri, pred=SC + "name", obj=o,
            s1="MATCH", s2=s, reason=why)
        org = f"{BASE}organization/" + hashlib.sha256(x["provider"].encode()).hexdigest()[:16]
        s, o, why = s2_iri(g, ds_iri, SC + "publisher", org)
        if s == "MATCH":
            s, o, why = s2_literal(g, org, SC + "name", x["provider"], ("lang", "ko"))
        put("C-PUB", **base, raw_col="provider", raw_val=x["provider"], norm_col="provider", norm_val=x["provider"], subj=org, pred=SC + "name",
            obj=o, s1="MATCH", s2=s, reason=why)
        url = x.get("portal_url", "")
        exp = url if re.fullmatch(r"https?://[^\s]+", url) else ""
        s, o, why = s2_literal(g, ds_iri, SC + "url", exp, ("dt", XSD + "anyURI"))
        put("C-URL", **base, raw_col="portal_url", raw_val=url, norm_col="portal_url", norm_val=exp, subj=ds_iri, pred=SC + "url", obj=o,
            s1="MATCH", s2=s, reason=why or ("" if exp else "URL 형식 아님 → 진술 안 함"))

    # ───────── 원천 레코드 공통(정제 행 결속) ─────────
    for cid, d, rule in (("SR-ROWID", "kogdt:cleanRowId = 정제 행 content_id", "R-ID"), ("SR-SHA1", "kogdt:cleanRowSha1 = 정제 행 해시", "R-SHA1"),
                         ("SR-NID", "kogdt:sourceNaturalId = 계약 source_natural_id", "R-ID"), ("SR-ART", "prov:wasDerivedFrom = 정제 파일 산출물", "R-ID")):
        meta(cid, "(어휘표 없음)", "all", d, rule)
    for rec in read_csv(CON / "source_records.csv"):
        r = R(rec["source"], rec["source_id"])
        crow = clean[rec["source"]].get(rec["clean_row_id"])
        base = dict(ds=rec["source"], raw_file=ROOT / rec["clean_file"], key=f"{rec['source_record_key']}")
        s, o, why = s2_literal(g, r, VOC + "cleanRowId", rec["clean_row_id"], ("plain",))
        put("SR-ROWID", **base, raw_col="content_id", raw_val=crow["content_id"] if crow else "", norm_col="clean_row_id", norm_val=rec["clean_row_id"],
            subj=r, pred=VOC + "cleanRowId", obj=o, s1="MATCH" if crow else "MISMATCH", s2=s, reason=why or ("" if crow else "정제 행 없음"))
        h = hashlib.sha1(json.dumps(crow, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest() if crow else ""
        s, o, why = s2_literal(g, r, VOC + "cleanRowSha1", rec["clean_row_sha1"], ("plain",))
        put("SR-SHA1", **base, raw_col="(정제 행 전체)", raw_val=h, norm_col="clean_row_sha1", norm_val=rec["clean_row_sha1"], subj=r,
            pred=VOC + "cleanRowSha1", obj=o, s1=cmp1(h, rec["clean_row_sha1"]), s2=s, reason=why)
        s, o, why = s2_literal(g, r, VOC + "sourceNaturalId", rec["source_natural_id"], ("plain",))
        put("SR-NID", **base, norm_col="source_natural_id", norm_val=rec["source_natural_id"], subj=r, pred=VOC + "sourceNaturalId", obj=o,
            s2=s, reason=why)
        art = f"{BASE}artifact/{rec['clean_file']}"
        put("SR-ART", **base, norm_col="clean_file", norm_val=rec["clean_file"], subj=r, pred=PROV + "wasDerivedFrom", obj=("I", art),
            s2="MATCH" if ("I", art) in g.objs(r, PROV + "wasDerivedFrom") else "MISSING_IN_RDF")
        part = f"{BASE}dataset/{rec['dataset_id']}"
        put("C-PARTOF", ds=rec["source"], raw_file=CON / "source_records.csv", key=rec["source_record_key"], norm_col="dataset_id",
            norm_val=rec["dataset_id"], subj=r, pred=DC + "isPartOf", obj=("I", part),
            s2="MATCH" if g.objs(r, DC + "isPartOf") == [("I", part)] else "MISMATCH")

    # ───────── 어휘표 밖: 무장애 음식점 보조 원천 ─────────
    for cid, d, rule in (("OUT-BF-SEL", "보조 원천 243행 중 그래프에 넣을 행 선별", "R-SEL-BF"), ("OUT-BF-NAME", "faclNm → schema:name", "R-NFC"),
                         ("OUT-BF-ADDR", "lcMnad → schema:address", "R-NFC"), ("OUT-BF-LAT", "faclLat → schema:latitude", "R-ID"),
                         ("OUT-BF-LNG", "faclLng → schema:longitude", "R-ID"), ("OUT-BF-CAT", "faclTyCd → kogdt:category(원천 업종 값 그대로)", "R-K5"),
                         ("OUT-BF-CRS", "좌표계 상태", "R-CRS")):
        meta(cid, "(어휘표 없음)", "barrierfree", d, rule)
    junk = re.compile(r"(근린생활|근,생|약품|약국|의원|병원|^GS25|^CU|세븐일레븐|이마트24|미니스톱|빌딩|일반음식점|휴게음식점|소매점|상가|^\d+$)")
    g_bf = {s_.rsplit("/", 1)[1] for s_ in g.subjects_of_type(VOC + "Place") if s_.startswith(BASE + "place/barrierfree/")}
    with open(F_BF, encoding="utf-8-sig", newline="") as f:
        bfrows = list(enumerate(_csv.DictReader(f), start=2))
    for i, x in bfrows:
        sid = x["faclInfId"].strip()
        name, st = nfc_ws(x["faclNm"]), x["salStaNm"]
        try:
            la, lo = float(x["faclLat"]), float(x["faclLng"])
            okc = 35.60 <= la <= 36.10 and 126.10 <= lo <= 126.95
        except ValueError:
            la = lo = None
            okc = False
        keep = not ("폐업" in st or not name or junk.search(name) or not okc)
        why = "폐업" if "폐업" in st else "이름 없음" if not name else f"이름 패턴 제외({junk.search(name).group(0)})" if junk.search(name) else "군산 사각형 밖" if not okc else ""
        p = P("barrierfree", sid)
        inG = sid in g_bf
        put("OUT-BF-SEL", ds="barrierfree", raw_file=F_BF, key=f"line {i} · faclInfId={sid}", raw_col="faclNm·salStaNm·좌표", raw_val=x["faclNm"],
            norm_col="(재현 선별)", norm_val="포함" if keep else f"제외: {why}", subj=p, pred=RDF_TYPE, obj=("I", VOC + "Place") if inG else None,
            s1="NA", s2="MATCH" if keep == inG else ("UNEXPECTED_IN_RDF" if inG else "MISSING_IN_RDF"),
            reason="" if keep == inG else "선별 재현 결과와 그래프가 다름")
        if not inG:
            continue
        base = dict(ds="barrierfree", raw_file=F_BF, key=f"line {i} · faclInfId={sid}")
        s, o, w = s2_literal(g, p, SC + "name", x["faclNm"], ("lang", "ko"))
        put("OUT-BF-NAME", **base, raw_col="faclNm", raw_val=x["faclNm"], norm_col="(정제 단계 없음)", norm_val=x["faclNm"], subj=p, pred=SC + "name",
            obj=o, s2=s, reason=w)
        s, o, w, an = s2_addr(g, p, x["lcMnad"])
        put("OUT-BF-ADDR", **base, raw_col="lcMnad", raw_val=x["lcMnad"], norm_val=x["lcMnad"], subj=an, pred=SC + "name", obj=o, s2=s, reason=w)
        for k, rc, pr, val in (("OUT-BF-LAT", "faclLat", SC + "latitude", la), ("OUT-BF-LNG", "faclLng", SC + "longitude", lo)):
            s, o, w = s2_literal(g, p, pr, str(val), ("dt", XSD + "decimal"))
            put(k, **base, raw_col=rc, raw_val=x[rc], norm_val=str(val), subj=p, pred=pr, obj=o, s2=s,
                reason="; ".join(z for z in (w, "원천 문자열을 실수로 바꿔 다시 쓴 값(반올림 규칙 없음)" if str(val) != x[rc].strip() else "") if z))
        # 승인된 결정(§2): 원천 업종 값대로. 일반음식점 → 일반음식점 개념, '휴게음식점·제과점(등)' → 원천이 합쳐 둔 범주 그대로
        # (카페·제과점 어느 한쪽으로 추정하지 않는다). 두 번째 개념은 원천 표기와 같은 skos:notation을 가진 개념이어야 한다.
        ty = nfc_ws(x["faclTyCd"])
        if ty == "일반음식점":
            exp_iri = VOC + (food_ind.get("일반음식점") or "")
        else:
            want = ty[:-2].strip() if ty.endswith(" 등") else ty
            cands = [s_ for s_ in g.subjects_of_type(SKOS + "Concept") if any(o_[1] == want for o_ in g.lits(s_, SKOS + "notation"))]
            exp_iri = cands[0] if len(cands) == 1 else ""
        s, o, w = s2_iri(g, p, VOC + "category", exp_iri)
        cur = g.objs(p, VOC + "category")
        if len(cur) != 1:
            s, w = "MISMATCH", f"분류가 {len(cur)}개"
        put("OUT-BF-CAT", **base, raw_col="faclTyCd", raw_val=x["faclTyCd"], norm_col="(원천 업종 값 그대로)", norm_val=exp_iri.replace(VOC, "kogdt:"), subj=p,
            pred=VOC + "category", obj=cur[0] if cur else None, s2=s,
            reason="" if s == "MATCH" else f"원천 업종 '{x['faclTyCd']}'와 그래프 분류가 다름: {w}")
        # 좌표계: 원천에 좌표계 선언이 없다 → 그래프가 '미검증 가정'이라고 밝혔는지만 확인한다(확인됨으로 승격하면 오류).
        s, o, w = s2_iri(g, p, VOC + "crsStatus", BASE + "concept/crsStatus/assumed_wgs84_unverified")
        put("OUT-BF-CRS", **base, raw_col="(좌표계 선언 없음)", norm_col="(미검증 가정 표시)", norm_val="assumed_wgs84_unverified", subj=p,
            pred=VOC + "crsStatus", obj=o, s2=s, reason=w or "원천 좌표계 근거 없음 — 그래프가 미검증 가정으로 표시")

    # ───────── 어휘표 밖: 축제 ─────────
    for cid, d, rule in (("OUT-FEST-NAME", "축제 name → schema:name(TourAPI 제목과 대조)", "R-NFC"),
                         ("OUT-FEST-PROV", "축제 → prov:wasDerivedFrom TourAPI 원천 레코드", "R-ID"),
                         ("OUT-FEST-LOC", "축제 → schema:location = 같은 TourAPI 레코드(유형 15)의 장소 노드", "R-ID"),
                         ("OUT-FEST-FACT", "start·end·desc·venue·emoji는 공식 원천이 없어 진술하지 않는다(schema:startDate·endDate·description·location·disambiguatingDescription 부재 확인)", "R-UNSOURCED")):
        meta(cid, "(어휘표 없음)", "festivals", d, rule)
    with open(F_FEST, encoding="utf-8-sig", newline="") as f:
        fest = list(enumerate(_csv.DictReader(f), start=2))
    for i, x in fest:
        e = f"{BASE}event/{x['id']}"
        base = dict(ds="festivals", raw_file=F_FEST, key=f"line {i} · id={x['id']}")
        tt = traw.get(x["content_id"], {}).get("title", "")
        s, o, w = s2_literal(g, e, SC + "name", x["name"], ("lang", "ko"))
        put("OUT-FEST-NAME", **base, raw_col="name", raw_val=x["name"], norm_col="(TourAPI title)", norm_val=tt, subj=e, pred=SC + "name", obj=o,
            s1=cmp1(nfc_ws(tt), nfc_ws(x["name"])) if tt else "NOT_VERIFIED", s2=s, reason=w)
        src = R("tourapi", x["content_id"])
        put("OUT-FEST-PROV", **base, raw_col="content_id", raw_val=x["content_id"], subj=e, pred=PROV + "wasDerivedFrom", obj=("I", src),
            s1="MATCH" if tt else "MISMATCH", s2="MATCH" if ("I", src) in g.objs(e, PROV + "wasDerivedFrom") else "MISSING_IN_RDF",
            reason="TourAPI 원천 항목에는 행사 기간·설명·장소 필드가 없다 — 아래 사실들의 출처가 아님")
        rawx = traw.get(x["content_id"], {})
        want = ("I", P("tourapi", x["content_id"]))
        locs = g.objs(e, SC + "location")
        put("OUT-FEST-LOC", **base, raw_col="content_id (contenttypeid·mapy·mapx)", raw_val=f"{rawx.get('contenttypeid', '')} · {rawx.get('mapy', '')} · {rawx.get('mapx', '')}",
            norm_col="(같은 레코드의 장소 노드)", norm_val=want[1], subj=e, pred=SC + "location", obj=locs[0] if locs else None,
            s1="MATCH" if str(rawx.get("contenttypeid", "")) == "15" else "MISMATCH", s2="MATCH" if locs == [want] else ("MISSING_IN_RDF" if not locs else "MISMATCH"),
            reason="행사 위치의 근거는 CSV venue 열이 아니라 TourAPI 원천 항목의 주소·좌표로 만든 장소 노드")
        for col, pr in (("start", SC + "startDate"), ("end", SC + "endDate"), ("desc", SC + "description"), ("venue", SC + "location"),
                        ("emoji", SC + "disambiguatingDescription")):
            objs = g.objs(e, pr)
            if col == "venue":
                # 2026-12-05부터 행사는 같은 TourAPI 레코드의 장소 노드를 위치로 가리킨다(OUT-FEST-LOC이 따로 확인).
                # 여기서 금지하는 것은 시안의 행사장 문구다: 문자열 위치, 그리고 그 장소 노드가 아닌 다른 대상.
                objs = [o for o in objs if o != ("I", P("tourapi", x["content_id"]))]
            # 화면 시안 CSV의 값은 공식 원천이 아니다 → 값이 있든 없든 그래프에는 없어야 한다.
            put("OUT-FEST-FACT", **base, raw_col=col, raw_val=x.get(col, ""), norm_col="note", norm_val=x.get("note", ""), subj=e, pred=pr,
                obj=objs[0] if objs else None, s1="NA", s2="OMITTED_OK" if not objs else "UNEXPECTED_IN_RDF",
                outcome="OMITTED_OK" if not objs else "UNSOURCED_FACT",
                reason=("공식 원천 없음 → 진술하지 않음(일정 미확인)" if not objs else "공식 원천 없는 값이 그래프에 남아 있음") + (": " + x["note"] if x.get("note") else ""))

    # ───────── 공간 관계(거리 재계산) ─────────
    meta("REL-DIST", "(어휘표 없음)", "spatial", "kogdt:distanceM = 하버사인 재계산(두 장소 RDF 좌표)", "R-HAV")
    meta("REL-RADIUS", "(어휘표 없음)", "spatial", "거리 ≤ kogdt:radiusM", "R-HAV")
    meta("REL-RANK", "(어휘표 없음)", "spatial", "주어 장소별 rank = 거리 순위", "R-HAV")
    by_subj = defaultdict(list)
    for rel_iri in g.subjects_of_type(VOC + "SpatialRelation"):
        sp = g.iris(rel_iri, VOC + "relationSubject")
        op = g.iris(rel_iri, VOC + "relationObject")
        dm = g.lits(rel_iri, VOC + "distanceM")
        rad = g.lits(rel_iri, VOC + "radiusM")
        rk = g.lits(rel_iri, VOC + "rank")
        if not (sp and op and dm):
            put("REL-DIST", ds="spatial", key=curie(rel_iri), subj=rel_iri, s2="MISSING_IN_RDF", reason="양 끝·거리 없음")
            continue
        sp, op = sp[0], op[0]
        try:
            a = (float(g.lits(sp, SC + "latitude")[0][1]), float(g.lits(sp, SC + "longitude")[0][1]))
            b = (float(g.lits(op, SC + "latitude")[0][1]), float(g.lits(op, SC + "longitude")[0][1]))
        except IndexError:
            put("REL-DIST", ds="spatial", key=curie(rel_iri), subj=rel_iri, s2="NOT_VERIFIED", reason="양 끝 좌표 없음")
            continue
        h = haversine_m(*a, *b)
        d = float(dm[0][1])
        put("REL-DIST", ds="spatial", key=curie(rel_iri), raw_col="(양 끝 좌표)", raw_val=f"{a}→{b}", norm_col="하버사인(m)", norm_val=f"{h:.3f}",
            subj=rel_iri, pred=VOC + "distanceM", obj=dm[0], s2="MATCH" if abs(h - d) <= 0.051 else "MISMATCH",
            reason="" if abs(h - d) <= 0.051 else f"차이 {h - d:+.3f} m")
        if rad:
            put("REL-RADIUS", ds="spatial", key=curie(rel_iri), norm_col="radiusM", norm_val=rad[0][1], subj=rel_iri, pred=VOC + "distanceM", obj=dm[0],
                s2="MATCH" if d <= float(rad[0][1]) else "MISMATCH")
        by_subj[sp].append((d, int(rk[0][1]) if rk else -1, rel_iri))
    for sp, lst in by_subj.items():
        by_rank = sorted(lst, key=lambda t: t[1])
        ranks = [t[1] for t in by_rank]
        dists = [t[0] for t in by_rank]
        ok = ranks == list(range(1, len(ranks) + 1)) and all(dists[i] <= dists[i + 1] for i in range(len(dists) - 1))
        tie = len(set(dists)) < len(dists)
        put("REL-RANK", ds="spatial", key=curie(sp), norm_col="rank 순(거리 m)", norm_val=",".join(f"{r_}:{d_}" for r_, d_ in zip(ranks, dists)),
            subj=sp, pred=VOC + "rank", s2="MATCH" if ok else "MISMATCH",
            reason=("" if not tie else "같은 거리 동률 — 순위는 다른 기준으로 정해짐(허용)") if ok else "rank가 1부터 연속이 아니거나 더 높은 rank의 거리가 더 짧음")

    # ───────── 집계 ─────────
    cov = defaultdict(Counter)
    for e_ in EV:
        cov[e_["check_id"]][e_["outcome"]] += 1
    OUTS = ["MATCH", "OMITTED_OK", "MISMATCH", "MISMATCH_RAW_CLEAN", "MISSING_IN_RDF", "UNEXPECTED_IN_RDF", "UNSOURCED_FACT", "NOT_VERIFIED"]
    crow = []
    for cid, m in META.items():
        c = cov[cid]
        tot = sum(c.values())
        bad = c["MISMATCH"] + c["MISMATCH_RAW_CLEAN"] + c["MISSING_IN_RDF"] + c["UNEXPECTED_IN_RDF"] + c["UNSOURCED_FACT"]
        status = "NOT_VERIFIED" if tot == 0 else "FAIL" if bad else ("PARTIAL" if c["NOT_VERIFIED"] else "PASS")
        if cid in PLAUSIBILITY_ONLY and status == "PASS":
            status = "PARTIAL"  # 값 대조가 아니라 타당성 확인만 한 검사
        crow.append({"check_id": cid, "mapping_row": m["mapping_row"], "dataset": m["dataset"], "description": m["description"],
                     "transform_rule_id": m["rule"], "transform_rule": RULES.get(m["rule"], ""), "compared": tot,
                     **{o.lower(): c[o] for o in OUTS}, "status": status})
    write_csv(EVID / "source_check_coverage.csv", crow, list(crow[0].keys()))
    # 어휘표 행별
    mrow = defaultdict(lambda: {"checks": [], "compared": 0, "match": 0, "omitted_ok": 0, "bad": 0, "not_verified": 0, "unsourced": 0})
    for r_ in crow:
        if isinstance(r_["mapping_row"], int):
            m = mrow[r_["mapping_row"]]
            m["checks"].append(f"{r_['check_id']}:{r_['status']}")
            m["compared"] += r_["compared"]
            m["match"] += r_["match"]
            m["omitted_ok"] += r_["omitted_ok"]
            m["bad"] += r_["mismatch"] + r_["mismatch_raw_clean"] + r_["missing_in_rdf"] + r_["unexpected_in_rdf"]
            m["not_verified"] += r_["not_verified"]
    mr = []
    for row in sorted(mrow):
        m = mrow[row]
        st = "FAILED" if m["bad"] else ("VERIFIED_PARTIAL" if m["not_verified"] or any(c_.endswith(":PARTIAL") for c_ in m["checks"]) else "VERIFIED_FULL")
        mr.append({"mapping_row": row, "checks": " ".join(m["checks"]), "compared": m["compared"], "match": m["match"], "omitted_ok": m["omitted_ok"],
                   "mismatch_or_missing": m["bad"], "not_verified": m["not_verified"], "source_verified": st})
    write_csv(EVID / "mapping_coverage.csv", mr, list(mr[0].keys()))
    write_csv_gz(EVID / "source_value_checks_all.csv.gz", EV, FIELDS)
    shown, keep = Counter(), []
    for e_ in EV:
        if e_["outcome"] in ("MATCH", "OMITTED_OK"):
            if shown[e_["check_id"]] < 3:
                shown[e_["check_id"]] += 1
                keep.append(e_)
        else:
            keep.append(e_)
    write_csv(EVID / "source_value_checks.csv", keep, FIELDS)

    total = Counter(e_["outcome"] for e_ in EV)
    ck.add("SRC-00", "원천값 대조 행 수(전체)", "INFO", "", f"{len(EV):,} 행 · " + ", ".join(f"{k} {v:,}" for k, v in total.most_common()),
           evidence="evidence/source_value_checks_all.csv.gz")
    for r_ in crow:
        ck.add(r_["check_id"], f"[행 {r_['mapping_row']}] {r_['description']}", r_["status"], r_["compared"],
               ", ".join(f"{o} {r_[o.lower()]}" for o in OUTS if r_[o.lower()]), evidence="evidence/source_check_coverage.csv")
    ck.save({"rules": RULES})


if __name__ == "__main__":
    main()
