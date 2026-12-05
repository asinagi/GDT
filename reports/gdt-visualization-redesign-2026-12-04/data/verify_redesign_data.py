#!/usr/bin/env python3
"""재설계 화면 수치의 독립 재계산 검증.

build_redesign_data.py 와 12-03 엔진(build_viz_data.py)을 import 하지 않는다.
계약 CSV · 검토 CSV · 원천 CSV · 매핑어휘표(xlsx) · Turtle(rdflib)에서 다시 세어
화면용 파생 파일(data/derived/*)과 비교한다. 원본 파일은 읽기만 한다.

실행:  python reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py
결과:  data/verification/verify_results.json · verify_report.md  (실패가 있으면 종료 코드 1)
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent
ROOT = OUTDIR.parents[1]
DER = HERE / "derived"
VER = HERE / "verification"
VIEW_DATA = OUTDIR / "viewer" / "data"
BASE = "https://knowledgemap.kr/kogdt/"

csv.field_size_limit(1 << 30)
RESULTS: list[dict] = []


def rel(p: Path) -> str:
    return p.resolve().relative_to(ROOT).as_posix()


def rows(path: str) -> list[dict]:
    with open(ROOT / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def drows(name: str) -> list[dict]:
    with open(DER / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def djson(name: str):
    return json.loads((DER / name).read_text(encoding="utf-8"))


def check(group: str, name: str, expected, actual, how: str, ok: bool | None = None):
    ok = (expected == actual) if ok is None else ok
    RESULTS.append({"group": group, "check": name, "expected": expected, "actual": actual, "ok": bool(ok), "how": how})
    print(f"  {'PASS' if ok else 'FAIL'}  [{group}] {name}: 기대 {expected} · 실제 {actual}")


def skip(group: str, name: str, why: str):
    """비교할 파일이 이 체크아웃에 없을 때. PASS로 세지 않고 SKIP으로 따로 센다."""
    RESULTS.append({"group": group, "check": name, "expected": "-", "actual": "-", "ok": None, "how": why})
    print(f"  SKIP  [{group}] {name}: {why}")


def jsvar(path: Path):
    t = path.read_text(encoding="utf-8")
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


# ───────────────────────── 장면 A ─────────────────────────
def verify_A():
    print("장면 A — 연결 공백(계약 CSV에서 다시 셈)")
    places = rows("data/contract/places.csv")
    tour = {p["place_id"] for p in places if p["anchor_source"] == "tourapi"}
    check("A", "TourAPI 장소 수(분모)", 330, len(tour), "places.csv anchor_source=tourapi")
    links = [r for r in rows("data/contract/place_source_links.csv") if r["link_basis"] == "SHARED_CONTENT_ID"]
    check("A", "같은 contentid 연결 수", 186, len(links), "place_source_links.csv link_basis=SHARED_CONTENT_ID")
    has = defaultdict(set)
    for r in links:
        has[r["place_id"]].add(r["source_record_key"].split(":")[0])
    check("A", "연결이 붙은 장소 수", 160, len(has), "SHARED_CONTENT_ID 링크의 서로 다른 place_id")
    check("A", "연결 장소가 모두 TourAPI 장소", True, set(has) <= tour, "place_id ⊂ TourAPI 330")

    def combo(pid):
        s = has.get(pid, set())
        a, p = "accessibility" in s, "pettour" in s
        return "both" if a and p else "acc" if a else "pet" if p else "none"
    mine = {pid: combo(pid) for pid in tour}
    cnt = Counter(mine.values())
    check("A", "조합(없음/반려만/무장애만/둘 다)", [170, 88, 46, 26], [cnt["none"], cnt["pet"], cnt["acc"], cnt["both"]], "장소별 연결 데이터셋 집합")

    # 화면 파생 파일과 장소 ID 단위 대조
    viz = {r["id"]: r["combo"] for r in drows("sceneA_tourapi_places.csv")}
    to_iri = lambda pid: "/kogdt/place/tourapi/" + pid.split("P-tourapi-", 1)[1]
    diff = [pid for pid in tour if viz.get(to_iri(pid)) != mine[pid]]
    check("A", "장소별 조합 ID 단위 일치(화면 CSV)", 0, len(diff), "sceneA_tourapi_places.csv combo vs 재계산")
    seg = {(r["row"], r["segment"]): int(r["count"]) for r in drows("sceneA_segments.csv")}
    check("A", "화면 세그먼트 합(조합 행)", 330, sum(v for (rw, _), v in seg.items() if rw == "combo"), "sceneA_segments.csv")

    # 상세 상태
    tgt = rows("data/review/detail_collection_targets.csv")
    acc_nc = {r["content_id"] for r in tgt if r["dataset"] == "Accessibility" and r["current_status"] == "not_collected"}
    pet_nq = {r["content_id"] for r in tgt if r["dataset"] == "PetTour" and r["current_status"] == "not_queried"}
    acc_places = {pid for pid, s in has.items() if "accessibility" in s}
    pet_places = {pid for pid, s in has.items() if "pettour" in s}
    cid = lambda pid: pid.split("P-tourapi-", 1)[1]
    check("A", "무장애 연결 장소", 72, len(acc_places), "무장애만 46 + 둘 다 26")
    check("A", "무장애 상세 미수집(연결 장소 중)", 45, sum(1 for p in acc_places if cid(p) in acc_nc), "detail_collection_targets Accessibility not_collected")
    cond = rows("data/contract/condition_assertions.csv")
    acc_text = {r["place_id"] for r in cond if r["place_id"] in tour and r["condition"].startswith("ACCESSIBILITY.")
                and r["status"] == "INDETERMINATE" and r["reason"] == "ACC_TEXT_PRESENT"}
    acc_met = {r["place_id"] for r in cond if r["place_id"] in tour and r["condition"].startswith("ACCESSIBILITY.") and r["status"] == "MET"}
    check("A", "무장애 서술 있음(판정 불가) 장소", 27, len(acc_text), "condition_assertions ACC_TEXT_PRESENT 장소 수")
    check("A", "무장애 '충족' 판정 장소", 0, len(acc_met), "condition_assertions ACCESSIBILITY.* MET")
    check("A", "무장애 상태 합 = 330", 330, (330 - len(acc_places)) + 45 + len(acc_text) + len(acc_met), "목록에 없음 + 미수집 + 서술 + 충족")
    pet = {r["place_id"]: (r["status"], r["reason"]) for r in cond if r["place_id"] in tour and r["condition"] == "PET_ACCOMPANY"}
    pc = Counter(pet.values())
    check("A", "반려동물 조회하지 않음", 216, len(pet_nq & {cid(p) for p in tour}), "detail_collection_targets PetTour not_queried ∩ TourAPI")
    check("A", "반려동물 상태(미조회/정보 없음/동반 가능)", [216, 110, 4],
          [pc[("NOT_COLLECTED", "PET_NOT_QUERIED")], pc[("NO_INFORMATION", "PET_NO_DATA")], pc[("MET", "PET_EXPLICIT_ALLOWED")]],
          "condition_assertions PET_ACCOMPANY")
    pq = json.loads((ROOT / "data/normalized/tourapi_gunsan_pet_normalized.json").read_text(encoding="utf-8"))
    q_ids = {str(x.get("contentid") or x.get("source_id")) for x in pq}
    q_tour = q_ids & {cid(p) for p in tour}
    check("A", "반려동물 조회 응답 ∩ TourAPI", 114, len(q_tour), "tourapi_gunsan_pet_normalized.json(115) ∩ TourAPI")
    check("A", "조회했으나 응답 없음(queried_absent)", 0, len(q_tour - {cid(p) for p in pet_places}), "조회 응답 − 반려 연결 장소")


# ───────────────────────── 장면 B (RDF) ─────────────────────────
PFX = {"dcterms": "http://purl.org/dc/terms/", "koad": "http://vocab.datahub.kr/def/administrative-division/",
       "kogdt": BASE + "def/", "owl": "http://www.w3.org/2002/07/owl#", "prov": "http://www.w3.org/ns/prov#",
       "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#", "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
       "schema": "https://schema.org/", "skos": "http://www.w3.org/2004/02/skos/core#", "xsd": "http://www.w3.org/2001/XMLSchema#"}


def curie(u: str) -> str:
    for k, v in sorted(PFX.items(), key=lambda kv: -len(kv[1])):
        if u.startswith(v):
            return k + ":" + u[len(v):]
    return u


def load_graph():
    import rdflib
    t0 = time.time()
    g = rdflib.Graph()
    g.parse(ROOT / "data/rdf/gdt.ttl", format="turtle")
    print(f"  rdflib 파싱 {time.time() - t0:.0f}s · 트리플 {len(g):,}")
    return g


def verify_B(g):
    import rdflib
    from rdflib.namespace import OWL, RDF
    print("장면 B — 관계 확실성(Turtle을 rdflib로 다시 셈)")
    K = rdflib.Namespace(PFX["kogdt"])
    # 기대값을 고정 수치로 두지 않는다: 생성기 검증 로그의 트리플 수와 독립 해석(rdflib) 결과를 맞춘다.
    logged = json.loads((ROOT / "logs/rdf_migration/validation.json").read_text(encoding="utf-8"))["triples"]
    check("B", "전체 트리플(생성 로그 = 독립 해석)", logged, len(g), "logs/rdf_migration/validation.json triples vs rdflib len(Graph) — data/rdf/gdt.ttl")
    n_type = lambda c: len(set(g.subjects(RDF.type, c)))
    places = set(g.subjects(RDF.type, K.Place))
    check("B", "Place 노드", 6610, len(places), "rdf:type kogdt:Place")
    check("B", "MatchCandidate", 47, n_type(K.MatchCandidate), "rdf:type kogdt:MatchCandidate")
    check("B", "SpatialRelation", 8499, n_type(K.SpatialRelation), "rdf:type kogdt:SpatialRelation")
    check("B", "ConditionAssertion", 14578, n_type(K.ConditionAssertion), "rdf:type kogdt:ConditionAssertion")
    check("B", "owl:sameAs 트리플", 0, len(list(g.triples((None, OWL.sameAs, None)))), "술어 owl:sameAs")
    p2p = [(s, p) for s, p, o in g if s in places and o in places]
    check("B", "장소→장소 직접 술어", 0, len(p2p), "주어·목적어가 모두 Place인 트리플")
    hsr = [(s, o) for s, o in g.subject_objects(K.hasSourceRecord)]
    shared = [(s, o) for s, o in hsr if re.match(BASE + r"source/(accessibility|pettour)/", str(o))]
    check("B", "hasSourceRecord 중 무장애·반려동물 레코드", 186, len(shared), "목적어 source/accessibility|pettour/")
    check("B", "그 연결이 붙은 장소", 160, len({s for s, _ in shared}), "서로 다른 주어")
    dec = Counter(str(o) for o in g.objects(None, K.identityDecision))
    check("B", "identityDecision 값", {"UNDECIDED": 47}, {k.rsplit("/", 1)[-1].rsplit("#", 1)[-1]: v for k, v in dec.items()},
          "kogdt:identityDecision 목적어 분포")
    glob = {x["key"]: x["value"] for x in djson("sceneB_global.json")["global"]}
    check("B", "화면 상단 4개 수(186·0·47·8,499)", [186, 0, 47, 8499],
          [glob.get("shared"), glob.get("identity"), glob.get("cand"), glob.get("spatial")],
          "sceneB_global.json vs 위 재계산")
    return places


# ───────────────────────── 장면 D-1 ─────────────────────────
def verify_D1():
    print("장면 D-1 — 동일 장소 후보(계약 CSV와 대조)")
    mc = rows("data/contract/match_candidates.csv")
    check("D1", "후보 수", 47, len(mc), "match_candidates.csv")
    check("D1", "판정 분포", {"UNDECIDED": 47}, dict(Counter(r["identity_decision"] for r in mc)), "identity_decision")
    check("D1", "신뢰 등급", {"HIGH": 40, "MEDIUM": 7}, dict(Counter(r["confidence_grade"] for r in mc)), "confidence_grade")
    check("D1", "검토 상태", {"NOT_REVIEWED": 47}, dict(Counter(r["review_state"] for r in mc)), "review_state")
    check("D1", "사람 검토 기록", 0, len(rows("data/contract/match_reviews.csv")), "match_reviews.csv 데이터 행")
    viz = {r["candidate"]: r for r in drows("sceneD1_candidates.csv")}
    bad = [r["candidate_id"] for r in mc if r["candidate_id"] not in viz
           or viz[r["candidate_id"]]["grade"] != r["confidence_grade"]
           or viz[r["candidate_id"]]["decision"] != r["identity_decision"]
           or float(viz[r["candidate_id"]]["distance_m_source"]) != float(r["distance_m"])]
    check("D1", "후보별 등급·판정·거리 일치(화면 CSV)", 0, len(bad), "sceneD1_candidates.csv vs match_candidates.csv(거리는 재계산하지 않은 원천 값)")
    places = {p["place_id"]: p for p in rows("data/contract/places.csv")}
    recs = {r["source_record_key"]: r for r in rows("data/contract/source_records.csv")}
    link = {}
    for r in rows("data/contract/place_source_links.csv"):
        link.setdefault(r["source_record_key"], r["place_id"])
    lv = Counter()
    crs = Counter()
    for r in mc:
        for side in ("left_record", "right_record"):
            pid = link.get(r[side])
            if pid:
                lv[(side, places[pid]["k1_code_level"])] += 1
                crs[places[pid]["k2_crs_status"]] += 1
    right_sigungu = lv[("right_record", "sigungu")]
    check("D1", "오른쪽(식품접객업) 법정동이 시군구 수준", 47, right_sigungu, "places.csv k1_code_level=sigungu")
    unver = sum(1 for r in mc if any(places[link[r[s]]]["k2_crs_status"] != "declared_wgs84" for s in ("left_record", "right_record") if r[s] in link))
    check("D1", "좌표계 미검증이 한쪽 이상", 47, unver, "places.csv k2_crs_status ≠ declared_wgs84")


# ───────────────────────── 장면 D-2 ─────────────────────────
WB_DS = {"TourAPI": "tourapi", "Accessibility": "accessibility", "PetTour": "pettour", "Foodservice": "foodservice",
         "Parking": "parking", "BarrierFree": "barrierfree", "Beopjeongdong": "beopjeongdong", "Catalog": "catalog"}


def verify_D2(g):
    import openpyxl
    from rdflib import URIRef
    from rdflib.namespace import RDF
    print("장면 D-2 — 매핑어휘표 3축(xlsx 다시 읽기 + Turtle에서 생성 트리플 독립 귀속)")
    ws = openpyxl.load_workbook(ROOT / "docs/data_design/GDT_매핑어휘표.xlsx", data_only=True, read_only=True)["매핑어휘표"]
    allr = list(ws.iter_rows(values_only=True))
    hdr = [str(x) if x is not None else "" for x in allr[0]]
    recs = []
    for i, r in enumerate(allr[1:], 2):
        d = {hdr[j]: ("" if v is None else str(v)) for j, v in enumerate(r) if j < len(hdr)}
        d["_row"] = i
        recs.append(d)
    col_rows = [d for d in recs if d["번호"]]
    title_rows = [d for d in recs if not d["번호"] and d["데이터셋"]]
    check("D2", "어휘표 컬럼 행(분모)", 79, len(col_rows), "주 시트 '번호'가 있는 행")
    check("D2", "데이터셋 제목 행(분모 제외)", 8, len(title_rows), "'번호'가 빈 행")
    gc = Counter(d["그래프 반영"] for d in col_rows)
    other = len(col_rows) - gc["반영됨"] - gc["미반영"]
    ax = {r["key"]: r for r in json.loads((DER / "sceneD2_summary.json").read_text(encoding="utf-8"))["axes"]}
    check("D2", "① 그래프 반영 기재(반영됨/미반영/기타) = 화면 축", [x[2] for x in ax["claim"]["segs"]], [gc["반영됨"], gc["미반영"], other], "어휘표 '그래프 반영' 열을 다시 셈 vs sceneD2_summary.json")
    rv = sum(1 for d in col_rows if d["검토상황"] in ("이슈사항", "값확인필요"))
    check("D2", "검토 표시 행(이슈사항·값확인필요)", 27, rv, "'검토상황' 열")

    # 생성 트리플 독립 귀속(Turtle 기준, 빌더는 JSON-LD 기준) — 같은 규칙, 다른 구현·다른 직렬화
    t0 = time.time()
    from rdflib import Namespace
    K = Namespace(PFX["kogdt"])
    PROV = Namespace(PFX["prov"])
    rx_node = re.compile("^" + re.escape(BASE) + r"(place|source)/([a-z]+)/")
    rx_src = re.compile("^" + re.escape(BASE) + r"source/([a-z]+)/")
    cond_nodes = set(g.subjects(RDF.type, K.ConditionAssertion))
    ds_cache: dict = {}

    def dss_of(s):
        if s in ds_cache:
            return ds_cache[s]
        out = set()
        u = str(s)
        m = rx_node.match(u)
        if m:
            out.add(m.group(2))
        if u.startswith(BASE + "admin/"):
            out.add("beopjeongdong")
        if u.startswith(BASE + "dataset/"):
            out.add("catalog")
        if s in cond_nodes:
            for w in g.objects(s, PROV.wasDerivedFrom):
                m2 = rx_src.match(str(w))
                if m2:
                    out.add(m2.group(1))
        ds_cache[s] = out
        return out
    # 2026-12-04 그래프 수정 반영 규칙(빌더와 같은 규칙, 다른 구현): (e) 주소 노드의 schema:name은 이름 행에 세지 않는다
    # (f) 데이터셋 노드의 dcterms:modified는 그 데이터셋에 속한 원천 레코드의 데이터셋에도 귀속한다.
    DCT = Namespace(PFX["dcterms"])
    SCH = Namespace(PFX["schema"])
    ds_members = defaultdict(set)
    for rec, dsn in g.subject_objects(DCT.isPartOf):
        m0 = rx_src.match(str(rec))
        if m0:
            ds_members[dsn].add(m0.group(1))
    rx_addr = re.compile("^" + re.escape(BASE) + r"place/[a-z]+/[^/]+/address$")
    gen = defaultdict(Counter)
    for s, p, o in g:
        if not isinstance(s, URIRef):
            continue
        dss = dss_of(s)
        if p == SCH.name and rx_addr.match(str(s)):
            continue
        if p == DCT.modified and str(s).startswith(BASE + "dataset/"):
            dss = dss | ds_members.get(s, set())
        if p == RDF.type:
            for d in dss:
                gen[d][curie(str(o))] += 1
            continue
        extra = set()
        if isinstance(o, URIRef):
            m3 = rx_src.match(str(o))
            if m3:
                extra.add(m3.group(1))
        for d in dss | extra:
            gen[d][curie(str(p))] += 1
    print(f"  생성 트리플 귀속 {time.time() - t0:.0f}s")
    viz = {int(r["xlsxRow"]): r for r in drows("sceneD2_mapping_rows.csv") if r["xlsxRow"]}
    mism, claim_rows = [], []
    for d in col_rows:
        src = next((v for k, v in WB_DS.items() if d["데이터셋"].startswith(k)), d["데이터셋"].lower())
        terms = [t.strip() for t in d["매핑 어휘"].split("\n") if re.match(r"^[a-z]+:[A-Za-z]", t.strip()) and not t.strip().startswith("⊑")]
        n = sum(gen[src][t] for t in dict.fromkeys(terms))
        v = viz.get(d["_row"])
        if v is None or int(v["triples"] or 0) != n:
            mism.append((d["_row"], n, v and v["triples"]))
        if (d["그래프 반영"] == "반영됨" and n == 0) or (d["그래프 반영"] == "미반영" and n > 0):
            claim_rows.append(d["_row"])
    check("D2", "행별 생성 트리플 수 일치(화면 CSV)", 0, len(mism), "Turtle 독립 귀속 vs sceneD2_mapping_rows.csv triples" + (f" — 불일치 {mism[:5]}" if mism else ""))
    check("D2", "② 생성됨 행 = 화면 축", next(x[2] for x in ax["gen"]["segs"] if x[0] == "yes"), sum(1 for d in col_rows if sum(gen[next((v for k, v in WB_DS.items() if d['데이터셋'].startswith(k)), d['데이터셋'].lower())][t] for t in dict.fromkeys(
        [t.strip() for t in d['매핑 어휘'].split('\n') if re.match(r'^[a-z]+:[A-Za-z]', t.strip()) and not t.strip().startswith('⊑')])) > 0), "트리플 > 0")
    check("D2", "'기재≠실제' 행(불변식: 없어야 함)", 0, len(claim_rows), "(반영됨 ∧ 0) ∨ (미반영 ∧ >0)" + (f" — 행 {claim_rows}" if claim_rows else ""))
    viz_claim = sorted(int(r["xlsxRow"]) for r in drows("sceneD2_mapping_rows.csv") if r["xlsxRow"] and "claim" in r["flags"])
    check("D2", "'기재≠실제' 행 번호 일치(화면 CSV)", sorted(claim_rows), viz_claim, "행 번호 집합")
    exc = {r["key"]: int(r["rows"]) for r in drows("sceneD2_exceptions.csv")}
    check("D2", "예외 표의 claim 행 수 = 다시 센 값", len(claim_rows), exc.get("claim"), "sceneD2_exceptions.csv")

    # 2026-12-04 수정 후: 12-03 화면과의 행 번호 비교(18행·오탐 6·누락 7)는 수정 전 스냅숏에 대한 기록이라 여기서 다시 검사하지 않는다.
    # 그 기록은 reports/gdt-jsonld-integrity-audit-2026-12-04/evidence/mapping_prior_rules_compare.csv 에 보존돼 있다.
    # 조건 판정으로만 들어간 행(설계 어휘 트리플 0 + 비고가 그렇게 밝힘)의 판정 수를 Turtle에서 다시 센다.
    viz_all = {int(r["xlsxRow"]): r for r in drows("sceneD2_mapping_rows.csv") if r["xlsxRow"]}
    n_acc = sum(1 for c in cond_nodes if "/condition/ACCESSIBILITY" in str(c)
                and not any(str(o).endswith("/ACC_DETAIL_NOT_COLLECTED") for o in g.objects(c, K.reasonCode)))
    n_hours = sum(1 for c in cond_nodes if str(c).startswith(BASE + "place/parking/") and str(c).endswith("/condition/OPERATING_HOURS"))
    cond_viz = sorted((x, int(r.get("condN") or 0)) for x, r in viz_all.items() if r["gen"] == "cond")
    cond_exp = sorted((d["_row"], n) for d in col_rows for key, n in ((("Accessibility", "detail."), n_acc), (("Parking", "운영요일"), n_hours))
                      if d["데이터셋"].startswith(key[0]) and d["원천 컬럼명"].startswith(key[1]) and "조건 판정" in d["비고"] and "으로만 반영" in d["비고"])
    check("D2", "조건 판정으로만 반영된 행과 판정 수(화면 CSV)", cond_exp, cond_viz, "ConditionAssertion을 Turtle에서 다시 셈 — 무장애 상세(미수집 제외)·주차 운영시간")
    aud = ROOT / "reports/gdt-type-separation-2026-12-05/reaudit/evidence/mapping_coverage.csv"
    if aud.exists():
        with open(aud, encoding="utf-8-sig", newline="") as f:
            cov = {int(r["mapping_row"]): r for r in csv.DictReader(f)}
        no_of = {d["_row"]: int(float(d["번호"])) for d in col_rows}
        bad = [x for x, r in viz_all.items() if r["ver"] == "audit" and not (cov.get(no_of.get(x), {}).get("source_verified") in ("VERIFIED_FULL", "VERIFIED_PARTIAL")
                                                                             and cov[no_of[x]]["mismatch_or_missing"] == "0")]
        check("D2", "'재감사에서 대조·일치' 표시 행이 재감사 증거와 맞음", [], bad, "reaudit/evidence/mapping_coverage.csv source_verified·불일치 0")
        left = [x for x, r in viz_all.items() if r["gen"] in ("yes", "cond") and r["ver"] == "none"]
        check("D2", "생성됐는데 어느 쪽 대조도 없는 행", [], left, "gen ∈ {yes, cond} ∧ ver = none")
    else:
        skip("D2", "재감사 대조 표시 확인", "재감사 증거 파일 없음")


# ───────────────────────── P1 흐름 ─────────────────────────
def verify_P1():
    print("P1 — 식품접객업 제외 흐름(원천·정제·제외 파일 키로 분할 확인)")
    raw = rows("data/raw/foodservice/foodservice_gunsan_raw.csv")
    raw_k = [r["BSN_LCNS_LEDG_NO"] for r in raw]
    check("P1", "원천 행", 18404, len(raw_k), "data/raw/foodservice/foodservice_gunsan_raw.csv")
    check("P1", "원천 키 중복 없음", len(raw_k), len(set(raw_k)), "BSN_LCNS_LEDG_NO 고유")
    inc = {r["source_id"] for r in rows("data/clean/foodservice.csv")}
    exc = rows("data/review/foodservice_excluded.csv")
    exc_k = [r["BSN_LCNS_LEDG_NO"] for r in exc]
    ec = Counter(r["excl_reason"] for r in exc)
    check("P1", "포함/폐업/업종 제외", [5975, 12051, 378], [len(inc), ec["SCOPE_closed"], ec["SCOPE_induty_not_in_service_set"]], "정제본 source_id · 제외 파일 excl_reason")
    check("P1", "포함 ∩ 제외 = ∅", 0, len(inc & set(exc_k)), "키 교집합")
    check("P1", "포함 ∪ 제외 = 원천", True, (inc | set(exc_k)) == set(raw_k), "키 합집합")
    check("P1", "제외 행 키 중복 없음", len(exc_k), len(set(exc_k)), "한 행에 사유 하나")
    ind = Counter(r["INDUTY_NM"] for r in exc if r["excl_reason"] == "SCOPE_induty_not_in_service_set")
    check("P1", "업종 제외 내역(값 분포)", [233, 89, 56], sorted(ind.values(), reverse=True), "INDUTY_NM 값별 행 수 — 이름: " + " · ".join(f"{k} {v}" for k, v in ind.most_common()))
    flow = {r["to"]: int(r["count"]) for r in drows("p1_foodservice_flow.csv")}
    check("P1", "화면 흐름 합 = 원천", 18404, sum(flow.values()), "p1_foodservice_flow.csv")


# ───────────────────────── 범위·해시 ─────────────────────────
def verify_scope():
    print("범위 — 세 스냅숏 파일 해시 재계산")
    sc = djson("scope.json")
    for s in sc["scope"]:
        for f in s.get("files", []):
            p = ROOT / f["path"]
            if not f.get("exists"):
                check("scope", f"{s['key']} · {f['path']} 없음 기록", False, p.exists(), "존재하지 않는다고 기록된 파일")
                continue
            if not p.exists():
                # 중간발표 기준 파일(audit/, docs/presentations/)은 저장소에 올리지 않은 로컬 파일이다
                skip("scope", f"{s['key']} · {f['path']} sha256", "이 체크아웃에 파일 없음(저장소 미포함 로컬 파일) — 해시 비교 불가")
                continue
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            check("scope", f"{s['key']} · {f['path']} sha256", f["sha256"][:16], h[:16], "앞 16자리 비교", ok=h == f["sha256"])


# ───────────────────────── 개인정보·보안 ─────────────────────────
def verify_privacy():
    print("개인정보·보안 — 산출물 문자열 검사(값은 출력하지 않음)")
    files = [p for p in OUTDIR.rglob("*") if p.is_file() and p.suffix in (".js", ".json", ".csv", ".md", ".html", ".css", ".py", ".txt")
             and "verification" not in p.parts and "_engine" not in p.parts]
    text = {p: p.read_text(encoding="utf-8", errors="ignore") for p in files}
    user = os.environ.get("USERNAME") or os.environ.get("USER") or Path.home().name
    hits_abs = [rel(p) for p, t in text.items() if re.search(r"[A-Za-z]:[\\/]+Users[\\/]|/home/[a-z]|/Users/[A-Za-z]", t)]
    check("privacy", "로컬 절대경로 없음", [], hits_abs, "드라이브:\\Users\\ · /home/ · /Users/ 패턴")
    hits_user = [rel(p) for p, t in text.items() if user and len(user) >= 3 and re.search(r"(?<![A-Za-z0-9])" + re.escape(user) + r"(?![A-Za-z0-9])", t, re.I)]
    check("privacy", "로컬 사용자명 없음", [], hits_user, "환경변수에서 읽은 사용자명(파일에 적지 않음)")
    data_files = [p for p in text if VIEW_DATA in p.parents or DER in p.parents]
    # 전화번호 형식 문자열: 어느 데이터셋 노드에 속하는지(직전 @id 경로)로 분류. 식품접객업(대표 전화=개인일 수 있음)은 0이어야 한다.
    owner = Counter()
    for p in data_files:
        t = text[p]
        for m in re.finditer(r"(?<!\d)0\d{1,2}-\d{3,4}-\d{4}(?!\d)", t):
            ids = re.findall(r"/kogdt/(?:place|source)/([a-z]+)/", t[max(0, m.start() - 4000):m.start()])
            owner[ids[-1] if ids else "?"] += 1
    check("privacy", "식품접객업 노드에 전화번호 형식 없음", 0, owner.get("foodservice", 0) + owner.get("?", 0),
          "0NN-NNNN-NNNN 패턴을 직전 @id 경로로 귀속 — 나머지는 JSON-LD에 이미 있는 공개 시설 연락처(schema:telephone): " + json.dumps(dict(owner), ensure_ascii=False))
    raw = rows("data/raw/foodservice/foodservice_gunsan_raw.csv")
    names = {(r.get("PRSDNT_NM") or "").strip() for r in raw}
    names = {n for n in names if len(n) >= 2}
    tels = {(r.get("TELNO") or "").strip() for r in raw}
    tels = {t for t in tels if len(re.sub(r"\D", "", t)) >= 7}
    n_hit = t_hit = 0
    for p in data_files:
        vals = set(re.findall(r'"([^"\\]{2,40})"', text[p]))
        n_hit += len(vals & names)
        t_hit += len(vals & tels)
    check("privacy", "대표자명(PRSDNT_NM) 값이 화면 데이터의 문자열 값으로 없음", 0, n_hit,
          "원천 PRSDNT_NM 값 집합 ∩ 화면 데이터 JSON 문자열 — 상호명이 우연히 같은 경우도 셈")
    check("privacy", "전화(TELNO) 값이 화면 데이터에 없음", 0, t_hit, "원천 TELNO 값 집합 ∩ 화면 데이터 문자열")
    keyish = [rel(p) for p, t in text.items() if re.search("service" + "Key=" + r"|api[_-]?key\s*[:=]\s*['\"][A-Za-z0-9%+/=]{16,}", t, re.I)]
    check("privacy", "API 키 형태 문자열 없음", [], keyish, "service·Key= 쿼리 · api_key 할당 패턴")
    env = ROOT / ".env"
    leaked = []
    if env.exists():
        for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*['\"]?([^'\"#\s]+)", line)
            if m and len(m.group(2)) >= 12:
                if any(m.group(2) in t for t in text.values()):
                    leaked.append(m.group(1))   # 이름만 기록, 값은 기록하지 않음
    check("privacy", ".env 값이 산출물에 없음", [], leaked, ".env 각 값(12자 이상)이 산출물 문자열에 있는지 — 값은 출력하지 않음")


def main():
    t0 = time.time()
    VER.mkdir(parents=True, exist_ok=True)
    verify_A()
    g = load_graph()
    verify_B(g)
    verify_D1()
    verify_D2(g)
    verify_P1()
    verify_scope()
    verify_privacy()
    n_ok = sum(r["ok"] is True for r in RESULTS)
    n_skip = sum(r["ok"] is None for r in RESULTS)
    n_run = len(RESULTS) - n_skip
    out = {"schema": "gdtr-verify-1", "ranAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "seconds": round(time.time() - t0),
           "independence": "build_redesign_data.py·12-03 엔진을 import하지 않음. 원천·계약 CSV, xlsx, Turtle(rdflib)에서 재계산 후 화면 파생 파일과 비교.",
           "pass": n_ok, "total": n_run, "skipped": n_skip, "results": RESULTS}
    (VER / "verify_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    tally = f"{n_ok}/{n_run} PASS" + (f" · SKIP {n_skip}(이 체크아웃에 없는 로컬 파일)" if n_skip else "")
    md = ["# 독립 재계산 검증 결과", "", f"- 실행: {out['ranAt']} · {out['seconds']}초 · **{tally}**",
          f"- 방법: {out['independence']}", "", "| 묶음 | 검사 | 기대 | 실제 | 결과 | 계산 방법 |", "|---|---|---|---|---|---|"]
    for r in RESULTS:
        res = "SKIP" if r["ok"] is None else ("PASS" if r["ok"] else "**FAIL**")
        md.append(f"| {r['group']} | {r['check']} | {r['expected']} | {r['actual']} | {res} | {r['how']} |")
    (VER / "verify_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n{tally} · {time.time() - t0:.0f}s → {rel(VER)}")
    return 0 if n_ok == n_run else 1


if __name__ == "__main__":
    sys.exit(main())
