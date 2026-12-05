"""4차(최종 정합성) 회차 독립 검사: 3차 확정 그래프(Git 0907779)와의 차이, 의미 검토 대상 분류표, 연결 재집계, 축제·출처, 우편번호, 행정구역, SHACL 형상.

독립성: 생성기·저장소 검증기·재감사 스크립트를 불러 쓰지 않는다. Turtle·계약·정제·원천 파일을 직접 읽는다.
실행(저장소 루트): py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/round4_checks.py
출력: evidence/rdf_delta.csv · evidence/semantic_predicate_class_matrix.csv · evidence/linkage_recount.csv
      evidence/postal_code_warnings.csv · checks/round4_checks.json
종료 코드: FAIL이 있으면 1. 기준 그래프는 Git 커밋 0907779에서 꺼낸다(_cache/). 꺼낼 수 없으면 차이 검사는 NOT_VERIFIED.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import rdflib
from rdflib import Literal, URIRef
from rdflib.namespace import RDF, RDFS, SKOS, XSD

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = OUT.parents[1]
EVID, CHECKS = OUT / "evidence", OUT / "checks"
BASE_REV = "0907779"  # 3차(행사·여행코스 분리)까지 검증해 커밋한 상태, 480,810 트리플
START = OUT / "_cache" / f"gdt@{BASE_REV}.ttl"
TTL = ROOT / "data/rdf/gdt.ttl"
B = "https://knowledgemap.kr/kogdt/"
K = rdflib.Namespace(B + "def/")
SC = rdflib.Namespace("https://schema.org/")
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
DCT = rdflib.Namespace("http://purl.org/dc/terms/")
PFX = {str(K): "kogdt:", str(SC): "schema:", str(PROV): "prov:", str(DCT): "dcterms:", str(RDF): "rdf:", str(RDFS): "rdfs:", str(SKOS): "skos:", str(XSD): "xsd:", B: ""}
RES = []


def cur(x):
    x = str(x)
    for k, v in PFX.items():
        if x.startswith(k):
            return v + x[len(k):]
    return x


def rows(path):
    with open(ROOT / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, data):
    with open(EVID / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def check(cid, area, title, ok, measured, expected="", evidence="", note="", status=None):
    st = status or ("PASS" if ok else "FAIL")
    RES.append({"id": cid, "area": area, "title": title, "status": st, "measured": str(measured), "expected": str(expected), "evidence": evidence, "note": note})
    print(f"  {st:<12} [{cid}] {title} — {measured}" + (f" (기대 {expected})" if expected != "" else ""), flush=True)


def obj_form(o):
    if isinstance(o, URIRef):
        return "IRI"
    return ("@" + o.language) if o.language else (cur(o.datatype) if o.datatype else "문자열")


# ───────────────────────── 1. 시작 그래프와의 차이 ─────────────────────────
def fetch_start():
    if START.exists():
        return
    START.parent.mkdir(exist_ok=True)
    r = subprocess.run(["git", "show", f"{BASE_REV}:data/rdf/gdt.ttl"], cwd=ROOT, capture_output=True)
    if r.returncode == 0:
        START.write_bytes(r.stdout)


def v_delta(g):
    print(f"1. 3차 확정 그래프(Git {BASE_REV}, 480,810) → 현재 그래프")
    fetch_start()
    if not START.exists():
        check("R2-DELTA-01", "그래프 차이", "시작 시점 그래프와 비교", False, "시작 시점 사본 없음", "", status="NOT_VERIFIED",
              note="Git 커밋 0907779를 꺼내지 못했다. evidence/rdf_delta.csv에 차이 전체가 들어 있다")
        return
    old = rdflib.Graph().parse(START, format="turtle")
    A, Bn = set(old), set(g)
    removed, added = A - Bn, Bn - A
    # 이번 회차(시작 480,810)의 의도한 변경은 정제 R04f로 시군구 코드를 얻은 장소의 행정구역 연결뿐이다.
    # 대상은 생성기가 아니라 정제본의 k1_evidence=source_ldong_code 행과 그 area_code로 고른다.
    r04f = {(B + "place/tourapi/" + r["content_id"], B + "admin/" + r["area_code"]) for r in rows("data/clean/tour_spots.csv") if r["k1_evidence"] == "source_ldong_code"}

    r04f_src = {B + "source/tourapi/" + p_.rsplit("/", 1)[1] for p_, _ in r04f}
    # 정제 행이 바뀌면 원천 레코드의 정제 행 해시도 바뀐다. 새 값은 계약 source_records.csv의 그 레코드 값과 같아야 한다.
    sha_now = {B + "source/" + r["source"] + "/" + r["source_id"]: r["clean_row_sha1"] for r in rows("data/contract/source_records.csv")}

    def cat(kind, s, p, o):
        if kind == "추가" and p == K.inAdminArea and (str(s), str(o)) in r04f:
            return "FX-01", "주소로 시군구를 못 찾은 TourAPI 장소 → 원천 법정동 시군구 코드의 행정구역(정제 R04f)"
        if p == K.cleanRowSha1 and str(s) in r04f_src:
            if kind == "추가" and str(o) == sha_now.get(str(s)):
                return "FX-01", "같은 레코드의 정제 행이 바뀌어 정제 행 해시가 바뀜(새 값 = 계약 source_records.csv)"
            if kind == "삭제" and str(o) != sha_now.get(str(s)):
                return "FX-01", "바뀌기 전 정제 행 해시(계약의 현재 값과 다름)"
        return "", "예상 밖"
    out = []
    for kind, ts in (("삭제", removed), ("추가", added)):
        for s, p, o in sorted(ts):
            iss, why = cat(kind, s, p, o)
            out.append({"change": kind, "subject": cur(s), "predicate": cur(p), "object": cur(o) if isinstance(o, URIRef) else str(o), "object_form": obj_form(o),
                        "issue_id": iss, "category": why, "intended": "Y" if iss else "N"})
    write("rdf_delta.csv", out or [{"change": "(차이 없음)", "subject": "", "predicate": "", "object": "", "object_form": "", "issue_id": "", "category": "", "intended": ""}])
    by = Counter((r["change"], r["issue_id"]) for r in out)
    check("R2-DELTA-01", "그래프 차이", "시작 → 현재 트리플 수", True,
          f"{len(A):,} → {len(Bn):,} (삭제 {len(removed)} · 추가 {len(added)} · 순증 {len(Bn) - len(A):+})", "", "evidence/rdf_delta.csv", status="INFO",
          note=" · ".join(f"{k[1]} {k[0]} {v}" for k, v in sorted(by.items())))
    bad = [r for r in out if r["intended"] == "N"]
    check("R2-DELTA-02", "그래프 차이", "의도한 수정 범주 밖의 삭제·추가", not bad, len(bad), 0, "evidence/rdf_delta.csv")
    keep = {"장소": K.Place, "원천 레코드": K.SourceRecord, "조건 판정": K.ConditionAssertion, "동일성 후보": K.MatchCandidate, "근접 관계": K.SpatialRelation,
            "주소 노드": SC.PostalAddress, "행정구역": K.AdminArea}
    diff = {n: len(set(old.subjects(RDF.type, t)) ^ set(g.subjects(RDF.type, t))) for n, t in keep.items()}
    adm_added = {(str(x), str(z)) for x, y, z in added if y == K.inAdminArea}
    check("R4-DELTA-04", "그래프 차이", "의도한 변경이 빠짐없이 들어감(R04f 대상 = 추가된 행정구역 연결, 정제 행 해시 교체는 대상 레코드에서만)",
          adm_added == r04f and len(added) == 2 * len(r04f) and len(removed) == len(r04f),
          f"R04f 대상 {len(r04f)} · 추가된 행정구역 연결 {len(adm_added)} · 추가 {len(added)} · 삭제 {len(removed)}", f"{len(r04f)} · {len(r04f)} · {2 * len(r04f)} · {len(r04f)}")
    check("R2-DELTA-03", "그래프 차이", "노드 집합 보존(유형별 IRI 집합이 시작 시점과 같음)", not any(diff.values()),
          " · ".join(f"{n} {len(set(g.subjects(RDF.type, t))):,}(차이 {diff[n]})" for n, t in keep.items()), "차이 0")


# ───────────────────────── 2. 의미 검토 대상 분류표 ─────────────────────────
def v_semantic(g):
    print("2. 의미 검토 대상(기대 정의역 밖 진술) 분류표")
    places = set(g.subjects(RDF.type, K.Place))
    nonplace_cls = {SC.Event, SC.TouristTrip}
    typed_entity = set()
    ent_cls, todo = set(), [PROV.Entity]
    while todo:
        c = todo.pop()
        if c not in ent_cls:
            ent_cls.add(c)
            todo += list(g.subjects(RDFS.subClassOf, c))
    for c in ent_cls:
        typed_entity |= set(g.subjects(RDF.type, c))

    def types(s):
        return " + ".join(sorted(cur(t) for t in g.objects(s, RDF.type))) or "(유형 없음)"

    def dataset(s):
        seg = str(s)[len(B):].split("/")
        return seg[1] if seg[0] in ("place", "source") else seg[0]
    agg = defaultdict(int)
    # (가) PROV: rdfs:domain prov:Entity인 술어의 주어가 prov:Entity(하위 포함)로 선언되지 않은 진술
    for s, o in g.subject_objects(PROV.wasDerivedFrom):
        if s in typed_entity:
            continue
        s_ = str(s)
        if s_.endswith("/feature/pet-accompany"):
            rule, scope = "PET-FEATURE(2차 수정에서 추가)", "2차 추가"
        elif s_.startswith(B + "trip/"):
            rule, scope = "TRIP(3차 분리에서 추가: 여행코스 개체의 출처)", "3차 추가"
        elif s_.startswith(B + "event/"):
            rule, scope = "FEST(보조 원천: 축제 이름의 출처)", "기존 6,633"
        elif s_.startswith(B + "place/barrierfree/"):
            rule, scope = "BF(보조 원천: 무장애 음식점)", "기존 6,633"
        else:
            rule, scope = "PLACE-LINK(계약 place_source_links → 장소의 출처)", "기존 6,633"
        agg[("prov:wasDerivedFrom", types(s), dataset(s), rule, scope, "W3C PROV-O rdfs:domain(함의, 제약 아님)",
             "합법적 모델링", "장소·축제·특징을 prov:Entity로 함의할 뿐 모순이 없다(prov:Activity와 겹침 0). 값은 계약과 전수 일치", "해당 없음(형상은 출처 연결의 존재만 요구)")] += 1
    # (나) schema.org: 행사·코스 유형 노드의 주소·좌표·전화
    for p, rule in ((SC.address, "PLACE-ADDR"), (SC.latitude, "PLACE-GEO"), (SC.longitude, "PLACE-GEO"), (SC.telephone, "TOUR-TEL")):
        for s in g.subjects(p, None):
            ts = set(g.objects(s, RDF.type))
            if s in places and ts & nonplace_cls and not ts & {SC.Place, SC.TouristAttraction, SC.LodgingBusiness, SC.FoodEstablishment, SC.Store, SC.ParkingFacility, SC.Bakery}:
                agg[(cur(p), types(s), dataset(s), rule + "(TourAPI 정제본 값 그대로)", "기존 6,633", "schema.org domainIncludes(권고, 형식 제약 아님)",
                     "재정의 필요(정책 결정)", "TourAPI 행사(15)·여행코스(25) 항목이 장소로 들어와 schema:Event·TouristTrip 유형을 받았다. 값은 원천과 일치. "
                     "장소로 둘지·유형을 바꿀지는 어휘표 ‘클래스 매핑’의 NOT_PLACE·DEFERRED 결정 사안", "PlaceShape(좌표 범위·주소 노드 구조)는 통과 — 유형 조합은 형상이 검사하지 않음")] += 1
    # (다) 이전 회차에 (나)로 집계된 19트리플: 같은 주어·술어가 지금은 schema:Place 유형의 노드에 있어 권고 정의역 안이다.
    #     대상은 그래프의 유형이 아니라 TourAPI 정제본의 contenttypeid(15·25)로 고른다. 진술 자체(값)는 그대로다.
    sep = {URIRef(B + "place/tourapi/" + r["content_id"]) for r in rows("data/clean/tour_spots.csv") if r["contenttypeid"] in ("15", "25")}
    still_out = sum(n for k, n in agg.items() if k[6].startswith("재정의 필요"))
    for p, rule in ((SC.address, "PLACE-ADDR"), (SC.latitude, "PLACE-GEO"), (SC.longitude, "PLACE-GEO"), (SC.telephone, "TOUR-TEL")):
        for s in sorted(sep):
            if any(g.objects(s, p)) and SC.Place in set(g.objects(s, RDF.type)) and not set(g.objects(s, RDF.type)) & nonplace_cls:
                agg[(cur(p), types(s), dataset(s), rule + "(TourAPI 정제본 값 그대로)", "기존 6,633", "schema.org domainIncludes(권고, 형식 제약 아님)",
                     "해소(3차 분리)", "행사·여행코스 레코드의 장소 노드가 schema:Place가 되어 권고 정의역 안이다. 값은 바뀌지 않았다. 행사·코스는 별도 개체(event/…, trip/…)",
                     "PlaceIsNotEventShape·FestivalEventShape·TouristTripShape가 유형 조합과 연결을 검사한다")] += len(list(g.objects(s, p)))
    out = [{"predicate": k[0], "subject_rdf_types": k[1], "source_dataset": k[2], "generator_rule": k[3], "scope": k[4], "triples": n, "constraint_kind": k[5],
            "classification": k[6], "reason": k[7], "project_shacl": k[8]} for k, n in sorted(agg.items(), key=lambda kv: (kv[0][4], kv[0][0], -kv[1]))]
    # 참고 행: 상위 속성 선언으로 생기는 같은 종류의 함의(명시 진술 수에는 넣지 않는다)
    n_anchor = sum(1 for s, _ in g.subject_objects(K.anchorSourceRecord) if s not in typed_entity)
    anchor_same = sum(1 for s, o in g.subject_objects(K.anchorSourceRecord) if (s, PROV.wasDerivedFrom, o) in g)
    out.append({"predicate": "kogdt:anchorSourceRecord (⊑ prov:hadPrimarySource)", "subject_rdf_types": "kogdt:Place + (schema 클래스)", "source_dataset": "tourapi·foodservice·parking·barrierfree",
                "generator_rule": "PLACE-ANCHOR + ONT(2차 수정에서 상위 속성 선언 반영)", "scope": "참고(합계 밖)", "triples": n_anchor,
                "constraint_kind": "W3C PROV-O rdfs:domain(상위 속성을 거친 함의)", "classification": "합법적 모델링",
                "reason": f"같은 주어가 이미 prov:wasDerivedFrom으로 같은 함의를 받는다. 기준 레코드가 장소의 prov:wasDerivedFrom 대상이기도 한 것 {anchor_same:,}/{n_anchor:,}", "project_shacl": "해당 없음"})
    write("semantic_predicate_class_matrix.csv", out)
    tot = Counter()
    for r in out:
        tot[(r["scope"], r["classification"])] += r["triples"]
    base = sum(v for (sc, _), v in tot.items() if sc == "기존 6,633")
    check("R2-SEM-01", "의미 검토", "기존 집계 대상의 분류 합계", base == 6633, f"{base:,} = " + " + ".join(f"{k[1]} {v:,}" for k, v in sorted(tot.items()) if k[0] == "기존 6,633"),
          "6,633", "evidence/semantic_predicate_class_matrix.csv")
    check("R3-SEM-06", "의미 검토", "이전 ‘재정의 필요’ 19트리플의 처리", still_out == 0 and tot[("기존 6,633", "해소(3차 분리)")] == 19,
          f"아직 권고 정의역 밖 {still_out} · 해소 {tot[('기존 6,633', '해소(3차 분리)')]}", "0 · 19", "evidence/semantic_predicate_class_matrix.csv")
    check("R2-SEM-02", "의미 검토", "2차·3차 수정으로 같은 기준에 더해진 진술", True, f"{sum(v for (sc, _), v in tot.items() if sc == '2차 추가')}트리플(반려동물 특징 → 판정 노드 출처 연결) · {sum(v for (sc, _), v in tot.items() if sc == '3차 추가')}트리플(여행코스 개체 → 원천 레코드)", "",
          "evidence/semantic_predicate_class_matrix.csv", status="INFO", note="같은 종류(PROV 정의역 함의). 숫자를 줄이려고 출처 연결을 빼지 않았다")
    activity = set(g.subjects(RDF.type, PROV.Activity)) | set(g.objects(None, PROV.wasGeneratedBy)) | set(g.subjects(PROV.used, None))
    entity = typed_entity | set(g.subjects(PROV.wasDerivedFrom, None)) | set(g.objects(None, PROV.wasDerivedFrom)) | set(g.subjects(K.anchorSourceRecord, None)) \
        | set(g.objects(None, K.anchorSourceRecord)) | set(g.subjects(PROV.wasGeneratedBy, None)) | set(g.objects(None, PROV.used))
    check("R2-SEM-03", "의미 검토", "형식 모순 검사: 함의된 prov:Entity ∩ prov:Activity", not (entity & activity), f"겹침 {len(entity & activity)} · Entity {len(entity):,} · Activity {len(activity)}", "겹침 0")
    dangling = [o for o in set(g.objects(None, PROV.wasDerivedFrom)) if (o, RDF.type, None) not in g]
    check("R2-SEM-04", "의미 검토", "출처 연결(prov:wasDerivedFrom)의 대상이 그래프에 유형과 함께 있음", not dangling, f"대상 {len(set(g.objects(None, PROV.wasDerivedFrom))):,} 중 없는 것 {len(dangling)}", 0)
    core = [p for p in places if not str(p).startswith(B + "place/barrierfree/")]
    # 장소의 이름·주소·좌표는 기준 레코드에서만 온다. 같은 ID로 연결된 다른 원천(무장애·반려동물)은 판정 노드의 출처이지 장소의 출처가 아니다.
    off = sum(1 for p in core if set(g.objects(p, PROV.wasDerivedFrom)) != set(g.objects(p, K.anchorSourceRecord))
              or not set(g.objects(p, PROV.wasDerivedFrom)) <= set(g.objects(p, K.hasSourceRecord)))
    check("R2-SEM-05", "의미 검토", "장소의 출처 연결 = 기준 원천 레코드 하나(연결된 레코드 안, 거짓 출처 없음)", off == 0, f"핵심 장소 {len(core):,} 중 다른 곳 {off}", 0,
          note="첫 실행에서는 ‘출처 = 연결된 레코드 전부’로 비교해 160곳이 달랐다. 생성 규칙은 ‘출처 = 기준 레코드’이고 160곳은 연결 레코드가 더 있는 곳이라 검사 기준을 바로잡았다")


# ───────────────────────── 3. 연결 재집계 ─────────────────────────
def haversine(a, b, c, d, r=6371008.8):
    p1, p2 = math.radians(a), math.radians(c)
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))


def v_linkage(g):
    print("3. 연결·후보·근접 재집계")
    links = rows("data/contract/place_source_links.csv")
    shared = [r for r in links if r["link_basis"] == "SHARED_CONTENT_ID"]
    g_shared = [(p, o) for p, o in g.subject_objects(K.hasSourceRecord) if str(o).split("/")[-2] != str(p).split("/")[-2] and "/place/" in str(p)]
    check("R2-LNK-01", "연결", "같은 contentid 연결 수·장소 수(계약 = 그래프)", len(shared) == len(g_shared) == 186 and len({r["place_id"] for r in shared}) == len({p for p, _ in g_shared}),
          f"계약 {len(shared)}건·{len({r['place_id'] for r in shared})}곳 · 그래프 {len(g_shared)}건·{len({p for p, _ in g_shared})}곳", "186건 · 160곳")
    same_id = sum(1 for p, o in g_shared if str(p).rsplit("/", 1)[1] == str(o).rsplit("/", 1)[1])
    check("R2-LNK-02", "연결", "연결된 두 쪽의 contentid가 글자 그대로 같음", same_id == len(g_shared), f"{same_id}/{len(g_shared)}", "전부")
    tour = [p for p in g.subjects(RDF.type, K.Place) if str(p).startswith(B + "place/tourapi/")]
    part = Counter()
    for p in tour:
        srcs = {str(o).split("/")[-2] for o in g.objects(p, K.hasSourceRecord)} - {"tourapi"}
        part["연결 없음" if not srcs else "반려동물만" if srcs == {"pettour"} else "무장애만" if srcs == {"accessibility"} else "둘 다"] += 1
    check("R2-LNK-03", "연결", "TourAPI 장소의 연결 구성", part == {"연결 없음": 170, "반려동물만": 88, "무장애만": 46, "둘 다": 26},
          " · ".join(f"{k} {part[k]}" for k in ("연결 없음", "반려동물만", "무장애만", "둘 다")), "170 · 88 · 46 · 26")
    cands = rows("data/contract/match_candidates.csv")
    reviews = rows("data/contract/match_reviews.csv")
    g_c = set(g.subjects(RDF.type, K.MatchCandidate))
    ev = Counter((c["basis"], c["confidence_grade"], "주소 유사도 " + ("있음" if c["address_similarity"] else "없음")) for c in cands)
    check("R2-LNK-04", "연결", "동일성 후보 47쌍: 전부 미결정·검토 기록 0", len(cands) == len(g_c) == 47 and {c["identity_decision"] for c in cands} == {"UNDECIDED"} and not reviews,
          f"계약 {len(cands)} · 그래프 {len(g_c)} · 결정 {dict(Counter(c['identity_decision'] for c in cands))} · 검토 기록 {len(reviews)}", "47 · UNDECIDED만 · 0")
    check("R2-LNK-05", "연결", "47쌍의 근거 종류(기록)", True, " · ".join(f"{'/'.join(k)} {v}" for k, v in ev.most_common()), "", "evidence/linkage_recount.csv", status="INFO",
          note="식별자 일치 근거는 없다. 이름·거리 휴리스틱만으로는 같은 장소라고 확정하지 않는다")
    sameas = len(list(g.subject_objects(rdflib.OWL.sameAs)))
    check("R2-LNK-06", "연결", "owl:sameAs", sameas == 0, sameas, 0)
    pl = {r["place_id"]: r for r in rows("data/contract/places.csv")}
    rel = rows("data/contract/spatial_relations.csv")
    bad_d = bad_r = no_coord = 0
    per = Counter()
    for r in rel:
        a, b = pl[r["subject_place_id"]], pl[r["object_place_id"]]
        per[r["subject_place_id"]] += 1
        if not (a["lat"] and b["lat"]):
            no_coord += 1
            continue
        d = haversine(float(a["lat"]), float(a["lng"]), float(b["lat"]), float(b["lng"]))
        bad_d += abs(round(d, 1) - float(r["distance_m"])) > 0.0501
        bad_r += float(r["distance_m"]) > float(r["radius_m"])
    g_rel = set(g.subjects(RDF.type, K.SpatialRelation))
    check("R2-LNK-07", "연결", "근접 주차 후보 8,499: 계약 좌표로 하버사인 재계산 = 저장 거리(0.1 m), 반경 안, 장소당 3곳 이하",
          len(rel) == len(g_rel) == 8499 and not bad_d and not bad_r and not no_coord and max(per.values()) <= 3,
          f"계약 {len(rel):,} · 그래프 {len(g_rel):,} · 거리 다름 {bad_d} · 반경 밖 {bad_r} · 좌표 없음 {no_coord} · 장소당 최대 {max(per.values())}", "8,499 · 0 · 0 · 0 · ≤3",
          note="좌표를 변환하지 않고 WGS84 도 단위로 가정한 대원거리다(R=6,371,008.8 m). 좌표계가 선언된 원천은 TourAPI뿐이라 전부 crs_unverified 후보로 둔다")
    crs = Counter(r["crs_status"] for r in rel)
    status = Counter(r["relation_status"] for r in rel)
    check("R2-LNK-08", "연결", "근접 관계의 상태·좌표계 표시", set(status) == {"CANDIDATE"} and set(crs) == {"crs_unverified"}, f"{dict(status)} · {dict(crs)}", "CANDIDATE · crs_unverified만")
    write("linkage_recount.csv", [
        {"item": "같은 contentid 연결", "value": len(shared), "detail": f"{len({r['place_id'] for r in shared})}곳", "source": "data/contract/place_source_links.csv · 그래프 kogdt:hasSourceRecord"},
        *[{"item": "TourAPI 장소 연결 구성: " + k, "value": part[k], "detail": "", "source": "그래프 kogdt:hasSourceRecord"} for k in ("연결 없음", "반려동물만", "무장애만", "둘 다")],
        *[{"item": "동일성 후보 근거: " + "/".join(k), "value": v, "detail": "UNDECIDED", "source": "data/contract/match_candidates.csv"} for k, v in ev.most_common()],
        {"item": "근접 주차 후보", "value": len(rel), "detail": f"주어 장소 {len(per):,}곳 · 장소당 최대 {max(per.values())}", "source": "data/contract/spatial_relations.csv"}])


# ───────────────────────── 4. 축제·우편번호·반려동물 ─────────────────────────
def v_facts(g):
    print("4. 근거 없는 사실·경고·새 파생의 원천 대조")
    fest = rows("data/festivals/gunsan_festivals.csv")
    events = [s for s in g.subjects(RDF.type, SC.Event) if str(s).startswith(B + "event/")]
    preds = Counter(cur(p) for e in events for p in g.predicates(e, None))
    allowed = {"rdf:type", "dcterms:identifier", "schema:name", "prov:wasDerivedFrom", "schema:location"}
    check("R2-FEST-01", "축제", "축제 노드의 술어는 유형·식별자·이름·출처뿐", set(preds) <= allowed and len(events) == len(fest), f"{len(events)}개 · {dict(preds)}", "4개 · 허용 술어만")
    vals = {r[k].strip() for r in fest for k in ("start", "end", "venue", "desc") if r[k].strip()}
    fest_ids = {r["content_id"] for r in fest}
    own_names = {r["name"] for r in rows("data/contract/source_records.csv")} | {r["name"] for r in rows("data/contract/places.csv")}
    hit, explained = [], []
    for s_, p_, o_ in g:
        if not isinstance(o_, Literal):
            continue
        x = str(o_)
        for v in vals:
            if x == v or (len(v) >= 6 and len(x) < 400 and v in x):
                # 같은 글자의 다른 사실: 축제와 무관한 장소·원천 레코드가 자기 원천에서 받은 이름
                seg = str(s_)[len(B):].split("/")
                own = p_ == SC.name and x in own_names and seg[0] in ("place", "source") and seg[-1] not in fest_ids and len(seg) == 3
                (explained if own else hit).append((cur(s_), cur(p_), x))
    check("R2-FEST-02", "축제", "화면 시안 CSV의 기간·장소·설명 값이 축제 사실로 그래프에 들어 있지 않음", not hit,
          f"시안 값 {len(vals)}개 · 축제 사실로 발견 {len(hit)} {hit[:2]} · 축제와 무관한 장소·레코드의 자기 이름에 같은 글자가 든 것 {len(explained)}건({', '.join(sorted({e[2] for e in explained}))})", "축제 사실 0",
          note="값 14개는 data/festivals/gunsan_festivals.csv에 그대로 남아 있다(공식 원천 아님). 공식 근거가 생길 때까지 그래프에 넣지 않는다")
    raw = {r["source_id"]: r["zipcode"] for r in rows("data/filtered/gunsan/tourapi_gunsan.csv")}
    out, diff = [], 0
    for a, z in g.subject_objects(SC.postalCode):
        z = str(z)
        sid = str(a).split("/")[-2]
        diff += raw.get(sid) != z
        if not (z.isdigit() and len(z) == 5):
            form = "옛 6자리(3-3) 우편번호를 붙여 쓴 형태" if z.isdigit() and len(z) == 6 else "옛 우편번호 뒤에 다른 문자가 붙음"
            out.append({"place": cur(a).rsplit("/", 1)[0], "graph_postal_code": z, "raw_zipcode": raw.get(sid, ""), "equal_to_raw": raw.get(sid) == z, "form": form,
                        "action": "원천 값 그대로 둔다. 현행 5자리 번호는 원천에 없어 만들지 않는다", "needed_evidence": "TourAPI 재수집 값 또는 우정사업본부 우편번호 조회(주소 → 5자리)"})
    write("postal_code_warnings.csv", out)
    check("R2-ZIP-01", "우편번호", "그래프의 우편번호 = TourAPI 원천 zipcode(전부)", diff == 0, f"{len(list(g.subject_objects(SC.postalCode)))}개 중 다름 {diff}", 0)
    check("R2-ZIP-02", "우편번호", "5자리가 아닌 우편번호(SHACL 경고와 같은 집합)", len(out) == 5 and all(r["equal_to_raw"] for r in out), f"{len(out)}개: " + ", ".join(r["graph_postal_code"] for r in out),
          "5개 · 원천과 같음", "evidence/postal_code_warnings.csv", status="INFO" if len(out) == 5 and all(r["equal_to_raw"] for r in out) else "FAIL",
          note="원천 품질 문제다. 5자리로 바꾸려면 공식 조회 근거가 필요하다")
    pet = {r["content_id"]: r["acmpy_type"].strip() for r in rows("data/clean/pet_tour.csv")}
    want = {B + f"place/tourapi/{k}/feature/pet-accompany": v for k, v in pet.items() if v in ("전구역 동반가능", "일부구역 동반가능")}
    got = {str(f): str(next(g.objects(f, SC.name))) for f in g.subjects(RDF.type, SC.LocationFeatureSpecification) if str(f).endswith("/feature/pet-accompany")}
    ok = set(want) == set(got) and all(("전구역" in want[k]) == ("전구역" in got[k]) and ("일부구역" in want[k]) == ("일부구역" in got[k]) for k in want)
    check("R2-PET-01", "반려동물", "파생 특징 = 원천 문구가 ‘전구역/일부구역 동반가능’인 행(범위 문구 보존)", ok, f"원천 {len(want)}행 · 그래프 {len(got)}개 · 문구 분포 {dict(Counter(pet.values()))}", "같은 집합")
    wide = [f for f in got if (URIRef(f), SC.value, Literal(True)) not in g]
    pl = {r["place_iri"].replace("{BASE}/", B): r["area_code"] for r in rows("data/contract/places.csv")}
    missing = [p for p, a in pl.items() if not a]
    graph_bad = [p for p, a in pl.items() if {str(o) for o in g.objects(URIRef(p), K.inAdminArea)} != ({B + "admin/" + a} if a else set())]
    check("R4-ADM-01", "행정구역", "핵심 장소의 행정구역: 계약 area_code = 그래프 kogdt:inAdminArea, 비어 있는 장소 0", not missing and not graph_bad,
          f"장소 {len(pl):,} · 계약에서 빈 곳 {len(missing)} · 그래프와 다른 곳 {len(graph_bad)}", "0 · 0",
          note="3차까지는 1곳(2929425, 주소 시도 표기 오기)이 비어 있었다. 4차에서 정제 R04f로 원천 법정동 시군구 코드를 기록했다")
    check("R2-PET-02", "반려동물", "원천 문구가 없는 장소에 동반 가능 특징을 만들지 않음", len(got) == len(want) and not wide, f"문구 없는 {sum(1 for v in pet.values() if not v)}행 → 특징 0", "0")


# ───────────────────────── 5. 새 SHACL 형상이 위반을 잡는지 ─────────────────────────
def v_shacl():
    print("5. 2차에서 더한 SHACL 형상의 음성 시험")
    try:
        from pyshacl import validate
    except ImportError:
        check("R2-SHACL-01", "SHACL", "pyshacl 음성 시험", False, "pyshacl 없음", "", status="NOT_VERIFIED")
        return
    shapes = rdflib.Graph().parse(ROOT / "data/rdf/shapes/gdt_shapes.ttl", format="turtle")
    head = f"""@prefix schema: <https://schema.org/> . @prefix kogdt: <{K}> . @prefix prov: <http://www.w3.org/ns/prov#> . @prefix xsd: <{XSD}> .
@prefix c: <{B}concept/> .\n"""
    place = """<{b}place/tourapi/1> a kogdt:Place, schema:TouristAttraction ; schema:name "가"@ko ; kogdt:hasSourceRecord <{b}source/tourapi/1> ; kogdt:hasCondition <{b}place/tourapi/1/condition/PET_ACCOMPANY> {extra} .
<{b}source/tourapi/1> a kogdt:SourceRecord ; <http://purl.org/dc/terms/identifier> "tourapi:1" ; kogdt:sourceId "1" ; <http://purl.org/dc/terms/isPartOf> <{b}dataset/x> .
<{b}dataset/x> a schema:Dataset ; <http://purl.org/dc/terms/identifier> "x" ; schema:name "x"@ko .
<{b}place/tourapi/1/condition/PET_ACCOMPANY> a kogdt:ConditionAssertion ; kogdt:conditionType <{b}concept/conditionType/PET_ACCOMPANY> ; kogdt:conditionStatus <{b}concept/conditionStatus/{st}> ; kogdt:reasonCode <{b}concept/reasonCode/X> .\n"""
    feat = """<{b}place/tourapi/1/feature/pet-accompany> a schema:LocationFeatureSpecification ; schema:name "반려동물 동반 가능(전구역)"@ko ; schema:value {val} ; prov:wasDerivedFrom <{b}place/tourapi/1/condition/PET_ACCOMPANY> .\n"""
    link = "; schema:amenityFeature <{b}place/tourapi/1/feature/pet-accompany>".format(b=B)
    cases = [("정상(MET + 특징)", place.format(b=B, extra=link, st="MET") + feat.format(b=B, val="true"), True),
             ("MET가 아닌데 특징이 있음", place.format(b=B, extra=link, st="NO_INFORMATION") + feat.format(b=B, val="true"), False),
             ("MET인데 특징이 없음", place.format(b=B, extra="", st="MET"), False),
             ("특징 값이 false", place.format(b=B, extra=link, st="MET") + feat.format(b=B, val="false"), False),
             ("특징 값이 문자열", place.format(b=B, extra=link, st="MET") + feat.format(b=B, val='"Y"'), False)]
    res = []
    for name, ttl, want in cases:
        data = rdflib.Graph().parse(data=head + ttl, format="turtle")
        conforms, rep, _ = validate(data, shacl_graph=shapes, inference="none", advanced=True)
        viol = len(list(rep.subjects(RDF.type, rdflib.Namespace("http://www.w3.org/ns/shacl#").ValidationResult)))
        res.append((name, conforms == want, conforms, viol))
    check("R2-SHACL-01", "SHACL", "새 형상(편의 시설 특징·반려동물 MET) 음성 시험 5종", all(r[1] for r in res), " · ".join(f"{n}: {'적합' if c else f'위반 {v}'}" for n, _, c, v in res),
          "정상만 적합, 나머지 4종은 위반", "data/rdf/shapes/gdt_shapes.ttl")


def main() -> int:
    t0 = time.time()
    g = rdflib.Graph().parse(TTL, format="turtle")
    print(f"그래프 {len(g):,} 트리플")
    v_delta(g)
    v_semantic(g)
    v_linkage(g)
    v_facts(g)
    v_shacl()
    tot = Counter(r["status"] for r in RES)
    CHECKS.mkdir(exist_ok=True)
    (CHECKS / "round4_checks.json").write_text(json.dumps({"script": "scripts/round4_checks.py", "baseline": f"git {BASE_REV}:data/rdf/gdt.ttl", "generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "graph_triples": len(g),
        "graph_sha256": hashlib.sha256(TTL.read_bytes()).hexdigest(), "totals": tot, "seconds": round(time.time() - t0, 1), "checks": RES}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    print(f"\n합계: {dict(tot)} · {round(time.time() - t0)}초")
    return 1 if tot["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
