"""P0~P2 수정 + 2차 점검 수정 뒤의 누적 독립 검증(기준: 1차 수정 전 Git HEAD 그래프).

1차 수정 폴더의 verify_after_remediation.py를 이어받아 2차 수정의 의도한 변경 범주(R6, A10~A12)를 더했다.

독립성: 생성기(scripts/jsonld/mapping_graph.py)·저장소 검증기·뷰어 빌더를 import하지 않는다.
        Turtle·JSON-LD·원천·정제·계약·어휘표 파일을 직접 읽어 다시 센다.
        (예외 1건: V-FS-03은 정제 스크립트 자체를 가짜 입력으로 실행해 새 규칙이 실제로 동작하는지 본다.)
기대값: 옛 수치(467,485 등)나 새 수치(480,780 등)를 고정하지 않는다. 불변식, 원천에서 다시 센 값, 수정 전 그래프와의 차이 분류로 판정한다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/verify_cumulative.py
출력: evidence/final_verification_results.csv · evidence/rdf_triple_delta.csv · evidence/festival_assertions_removed.csv
      evidence/source_value_diffs.csv · checks/verify_cumulative.json
종료 코드: FAIL이 있으면 1
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import rdflib
from rdflib import Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS, XSD

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = OUT.parents[1]
EVID = OUT / "evidence" / "cumulative"  # 1차 수정 전(Git HEAD) 기준의 누적 검증 산출물
EVID.mkdir(parents=True, exist_ok=True)
CHECKS = OUT / "checks"
BASELINE_REV = "4290341"  # 1차 수정 전 커밋
BASELINE = ROOT / "reports/gdt-rdf-remediation-2026-12-04/_baseline"  # 1차 수정 전(Git 4290341) 사본. 없으면 Git에서 _cache/로 꺼낸다
if not (BASELINE / "data/rdf/gdt.ttl").exists():
    BASELINE = OUT / "_cache" / f"baseline_{BASELINE_REV}"
    for _src, _dst in (("data/rdf/gdt.ttl", "data/rdf/gdt.ttl"), ("docs/data_design/GDT_매핑어휘표.xlsx", "docs/GDT_매핑어휘표.xlsx")):
        _f = BASELINE / _dst
        if not _f.exists():
            _r = subprocess.run(["git", "show", f"{BASELINE_REV}:{_src}"], cwd=ROOT, capture_output=True)
            if _r.returncode == 0:
                _f.parent.mkdir(parents=True, exist_ok=True)
                _f.write_bytes(_r.stdout)

BASE = "https://knowledgemap.kr/kogdt/"
K = rdflib.Namespace(BASE + "def/")
SC = rdflib.Namespace("https://schema.org/")
DCT = rdflib.Namespace("http://purl.org/dc/terms/")
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
CRS_ASSUMED = URIRef(BASE + "concept/crsStatus/assumed_wgs84_unverified")
CRS_DECLARED = URIRef(BASE + "concept/crsStatus/declared_wgs84")

F_TTL = ROOT / "data/rdf/gdt.ttl"
F_JSONLD = ROOT / "data/entities.json"
F_WB = ROOT / "docs/data_design/GDT_매핑어휘표.xlsx"
F_BF = ROOT / "data/disabled_restaurant_gunsan.csv"
F_FEST = ROOT / "data/festivals/gunsan_festivals.csv"
F_TOUR_RAW = ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json"
F_PARK = ROOT / "data/normalized/parking_gunsan_normalized.csv"
F_FS_RAW = ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv"
F_FS_CLEAN = ROOT / "data/clean/foodservice.csv"
F_FS_EXCL = ROOT / "data/review/foodservice_excluded.csv"
F_FS_HOLD = ROOT / "data/review/foodservice_scope_hold.csv"

RESULTS = []
T0 = time.time()


def short(x) -> str:
    s = str(x)
    return s.replace(BASE + "def/", "kogdt:").replace(BASE, "").replace("https://schema.org/", "schema:").replace("http://purl.org/dc/terms/", "dcterms:") \
        .replace("http://www.w3.org/ns/prov#", "prov:").replace("http://www.w3.org/2004/02/skos/core#", "skos:") \
        .replace("http://www.w3.org/1999/02/22-rdf-syntax-ns#", "rdf:").replace("http://www.w3.org/2000/01/rdf-schema#", "rdfs:")


def check(cid, area, title, ok, measured, expected, evidence="", note="", status=None):
    st = status or ("PASS" if ok else "FAIL")
    RESULTS.append({"check_id": cid, "area": area, "title": title, "status": st, "measured": str(measured), "expected": str(expected),
                    "evidence": evidence, "note": note})
    print(f"  {st:<12} [{cid}] {title} — {measured}" + (f" (기대 {expected})" if expected != "" else ""), flush=True)


def rows(path, enc="utf-8-sig"):
    with open(path, encoding=enc, newline="") as f:
        return list(csv.DictReader(f))


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def write_csv(path, data, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def nfc_ws(s) -> str:
    import unicodedata
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", str(s or "")).strip())


def places_of(g, ds):
    pre = BASE + f"place/{ds}/"
    return [s for s in set(g.subjects(RDF.type, K.Place)) if str(s).startswith(pre)]


# ───────────────────────── 1. 해석·동치 ─────────────────────────
def v_parse():
    print("1. RDF 해석·직렬화 동치")
    g = rdflib.Graph().parse(F_TTL, format="turtle")
    j = rdflib.Graph().parse(F_JSONLD, format="json-ld")
    check("V-RDF-01", "RDF", "Turtle 해석", len(g) > 0, f"{len(g):,} 트리플", "", "data/rdf/gdt.ttl")
    check("V-RDF-02", "RDF", "JSON-LD 해석(내장 context)", len(j) > 0, f"{len(j):,} 트리플", "", "data/entities.json")
    bn = sum(1 for t in g for x in t if isinstance(x, rdflib.BNode))
    a, b = set(g), set(j)
    check("V-RDF-03", "RDF", "Turtle ≡ JSON-LD(트리플 집합 동일, 빈 노드 없음)", a == b and bn == 0,
          f"Turtle에만 {len(a - b)} · JSON-LD에만 {len(b - a)} · 빈 노드 {bn}", "0 · 0 · 0")
    logged = json.loads((ROOT / "logs/rdf_migration/validation.json").read_text(encoding="utf-8"))["triples"]
    man = json.loads((ROOT / "data/jsonld/manifest.json").read_text(encoding="utf-8"))
    check("V-RDF-04", "RDF", "트리플 수: 독립 해석 = 생성 로그 = manifest", len(g) == logged == man["triples"],
          f"{len(g):,} / {logged:,} / {man['triples']:,}", "셋이 같음", "logs/rdf_migration/validation.json; data/jsonld/manifest.json")
    bad_lit = [(s, p, o) for s, p, o in g if isinstance(o, Literal) and o.datatype in (XSD.date, XSD.dateTime, XSD.decimal, XSD.integer, XSD.boolean) and o.value is None]
    check("V-RDF-05", "RDF", "자료형이 붙은 리터럴 중 형식 오류", not bad_lit, len(bad_lit), 0)
    return g, man


# ───────────────────────── 2. P0 축제 ─────────────────────────
def v_festival(g):
    print("2. P0 — 축제: 근거 없는 사실 진술 0")
    fest = rows(F_FEST)
    traw = {x["contentid"]: x for x in json.loads(F_TOUR_RAW.read_text(encoding="utf-8"))["items"]}
    banned = [SC.startDate, SC.endDate, SC.description, SC.disambiguatingDescription, SC.eventSchedule, SC.duration]
    allowed = {RDF.type, DCT.identifier, SC.name, PROV.wasDerivedFrom, SC.location}
    events = [URIRef(BASE + "event/" + r["id"]) for r in fest]
    left = [(short(e), short(p), str(o)) for e in events for p in banned for o in g.objects(e, p)]
    # 3차(2026-12-05)부터 행사는 위치를 갖는다. 금지 대상은 '시안의 행사장 문구'다: 문자열 위치와 CSV venue 값은 여전히 0이어야 한다.
    venues = {r["venue"].strip() for r in fest if r["venue"].strip()}
    left += [(short(e), "schema:location(문자열)", str(o)) for e in events for o in g.objects(e, SC.location) if not isinstance(o, URIRef)]
    left += [(short(s_), short(p_), str(o)) for s_, p_, o in g if isinstance(o, Literal) and str(o).strip() in venues
             and not (p_ == SC.name and str(s_).startswith(BASE + "place/")) and not (p_ == SC.name and str(s_).startswith(BASE + "source/"))]
    check("V-FEST-01", "P0 축제", "축제 이벤트 노드의 기간·설명·장소·이모지 진술", not left, len(left), 0, "evidence/festival_assertions_removed.csv",
          "; ".join(map(str, left[:3])))
    extra = sorted({short(p) for e in events for p in g.predicates(e, None)} - {short(p) for p in allowed})
    check("V-FEST-02", "P0 축제", "축제 노드에 남은 술어가 허용 목록(유형·식별자·이름·출처·위치)뿐", not extra, extra or "허용 목록만", "rdf:type, dcterms:identifier, schema:name, prov:wasDerivedFrom, schema:location")
    # 행사 위치의 근거: 같은 TourAPI 원천 항목(행사 유형 15)의 좌표. 원천 JSON에서 직접 읽어 장소 노드와 비교한다.
    loc_bad = []
    for r, e in zip(fest, events):
        raw = traw.get(r["content_id"])
        locs = list(g.objects(e, SC.location))
        want = URIRef(BASE + "place/tourapi/" + r["content_id"])
        ok = raw is not None and str(raw.get("contenttypeid")) == "15" and locs == [want] and (want, RDF.type, SC.Place) in g and (want, RDF.type, SC.Event) not in g
        if ok:
            lat, lng = g.value(want, SC.latitude), g.value(want, SC.longitude)
            ok = lat is not None and abs(float(lat) - float(raw["mapy"])) < 5e-7 and abs(float(lng) - float(raw["mapx"])) < 5e-7
        if not ok:
            loc_bad.append(r["id"])
    check("V-FEST-07", "P0 축제", "행사 위치 = 같은 TourAPI 원천 항목(유형 15)의 장소 노드, 좌표는 원천 mapx·mapy(6자리 반올림 안)", not loc_bad,
          f"{len(fest) - len(loc_bad)}/{len(fest)}" + (f" · 다름 {loc_bad}" if loc_bad else ""), f"{len(fest)}/{len(fest)}", "data/filtered/gunsan/tourapi_gunsan_source_items.json")
    anywhere = sum(1 for p in (SC.startDate, SC.endDate) for _ in g.triples((None, p, None)))
    check("V-FEST-03", "P0 축제", "그래프 전체의 schema:startDate·endDate", anywhere == 0, anywhere, 0)
    ok_name = ok_prov = 0
    for r, e in zip(fest, events):
        names = [str(o) for o in g.objects(e, SC.name)]
        ok_name += names == [r["name"]]
        src = URIRef(BASE + "source/tourapi/" + r["content_id"])
        ok_prov += (e, PROV.wasDerivedFrom, src) in g and (src, RDF.type, K.SourceRecord) in g and r["content_id"] in traw
    check("V-FEST-04", "P0 축제", "남긴 사실(이름·TourAPI 출처)은 원천과 일치", ok_name == ok_prov == len(fest), f"이름 {ok_name}/{len(fest)} · 출처 {ok_prov}/{len(fest)}",
          f"{len(fest)}/{len(fest)}", "data/festivals/gunsan_festivals.csv; data/filtered/gunsan/tourapi_gunsan_source_items.json")
    src_vals = sum(1 for r in fest for c in ("start", "end", "desc", "venue", "emoji") if (r.get(c) or "").strip())
    check("V-FEST-05", "P0 축제", "화면 시안 CSV에 남아 있는 값(그래프로 옮기지 않은 값)", True, f"{src_vals}값(공식 원천 아님 — 그래프에 0)", "", "data/festivals/gunsan_festivals.csv",
          "CSV는 원천 보존 대상이라 고치지 않았다. 그래프와 화면 데이터로만 내보내지 않는다", status="INFO")
    fj = ROOT / "data/export/course/v1/festivals.json"
    if fj.exists():
        fs = json.loads(fj.read_text(encoding="utf-8"))["festivals"]
        leak = [f["id"] for f in fs if f.get("start") or f.get("end") or f.get("venue") or f.get("desc")]
        check("V-FEST-06", "P0 축제", "서비스 화면용 축제 파일에 기간·장소·설명이 비어 있음", not leak, f"값이 남은 축제 {len(leak)} / {len(fs)}", 0,
              "data/export/course/v1/festivals.json (Git 제외 산출물)")
    else:
        check("V-FEST-06", "P0 축제", "서비스 화면용 축제 파일", False, "파일 없음", "", status="NOT_VERIFIED", note="npm run data를 돌리면 생긴다")


# ───────────────────────── 3. P1 주소·우편번호 ─────────────────────────
def v_address(g):
    print("3. P1 — 주소 노드·우편번호")
    places = set(g.subjects(RDF.type, K.Place))
    lit_addr = [s for s, o in g.subject_objects(SC.address) if isinstance(o, Literal)]
    check("V-ADDR-01", "P1 주소", "장소에 직접 붙은 주소 문자열", not lit_addr, len(lit_addr), 0)
    pc_subj = list(g.subjects(SC.postalCode, None))
    not_pa = [s for s in pc_subj if (s, RDF.type, SC.PostalAddress) not in g]
    check("V-ADDR-02", "P1 주소", "schema:postalCode의 주어가 모두 schema:PostalAddress", not not_pa, f"{len(pc_subj)}건 중 PostalAddress 아님 {len(not_pa)}", "0")
    on_place = [s for s in pc_subj if s in places]
    check("V-ADDR-03", "P1 주소", "장소에 직접 붙은 schema:postalCode", not on_place, len(on_place), 0)
    bad_node = []
    for p in places:
        nodes = list(g.objects(p, SC.address))
        if not nodes:
            continue
        n = nodes[0]
        if len(nodes) != 1 or str(n) != str(p) + "/address" or (n, RDF.type, SC.PostalAddress) not in g or len(list(g.objects(n, SC.name))) != 1:
            bad_node.append(p)
    with_addr = sum(1 for p in places if (p, SC.address, None) in g)
    check("V-ADDR-04", "P1 주소", "주소 노드 구조: {장소}/address · PostalAddress · schema:name 1개", not bad_node, f"주소 있는 장소 {with_addr:,} 중 구조 위반 {len(bad_node)}", "0")
    orphan = [a for a in set(g.subjects(RDF.type, SC.PostalAddress)) if len(list(g.subjects(SC.address, a))) != 1]
    check("V-ADDR-05", "P1 주소", "주소 노드는 장소 하나에만 속함", not orphan, len(orphan), 0)
    # 우편번호 원천 대조: TourAPI 원천 zipcode ↔ 주소 노드
    traw = {x["contentid"]: x for x in json.loads(F_TOUR_RAW.read_text(encoding="utf-8"))["items"]}
    diffs, n_zip = [], 0
    for p in places_of(g, "tourapi"):
        cid = str(p).rsplit("/", 1)[1]
        z = str(traw.get(cid, {}).get("zipcode") or "").strip()
        got = [str(o) for o in g.objects(URIRef(str(p) + "/address"), SC.postalCode)]
        n_zip += bool(z)
        if (z and got != [z]) or (not z and got):
            diffs.append({"check": "postalCode", "key": f"tourapi:{cid}", "source_value": z, "graph_value": "|".join(got)})
    check("V-ADDR-06", "P1 주소", "우편번호 = TourAPI 원천 zipcode(값 있는 곳만 진술)", not diffs, f"원천 값 있는 장소 {n_zip} · 불일치 {len(diffs)}", "불일치 0",
          "evidence/source_value_diffs.csv")
    # 주소 원천 대조(식품접객업·주차장·TourAPI는 정제본 addr, 무장애 음식점은 원천 lcMnad)
    exp = {}
    for ds, f in (("tourapi", "data/clean/tour_spots.csv"), ("foodservice", "data/clean/foodservice.csv"), ("parking", "data/clean/parking.csv")):
        for r in rows(ROOT / f):
            exp[BASE + f"place/{ds}/{r['content_id']}"] = r["addr"]
    for r in rows(F_BF):
        exp[BASE + f"place/barrierfree/{r['faclInfId'].strip()}"] = r["lcMnad"]
    n_cmp = 0
    for p in places:
        e = exp.get(str(p))
        if e is None:
            diffs.append({"check": "address", "key": short(p), "source_value": "(기대 주소 없음)", "graph_value": ""})
            continue
        got = [str(o) for o in g.objects(URIRef(str(p) + "/address"), SC.name)]
        n_cmp += 1
        if (e and got != [e]) or (not e and got):
            diffs.append({"check": "address", "key": short(p), "source_value": e, "graph_value": "|".join(got)})
    n_addr_bad = sum(1 for d in diffs if d["check"] == "address")
    check("V-ADDR-07", "P1 주소", "주소 노드의 schema:name = 정제 주소(무장애 음식점은 원천 lcMnad) 원문 그대로", n_addr_bad == 0, f"장소 {n_cmp:,} 대조 · 불일치 {n_addr_bad}", "불일치 0",
          "evidence/source_value_diffs.csv", "주소를 도로명·번지·행정구역으로 나누지 않았다(분해 술어 streetAddress·addressLocality 0건)")
    split = sum(1 for p in (SC.streetAddress, SC.addressLocality, SC.addressRegion) for _ in g.triples((None, p, None)))
    check("V-ADDR-08", "P1 주소", "근거 없이 분해한 주소 술어(streetAddress·addressLocality·addressRegion)", split == 0, split, 0)
    return diffs


# ───────────────────────── 4. P1 무장애 음식점 ─────────────────────────
def v_barrierfree(g, diffs):
    print("4. P1 — 무장애 음식점: 분류 21곳·좌표계 129곳")
    raw = {r["faclInfId"].strip(): r for r in rows(F_BF)}
    bf = places_of(g, "barrierfree")
    food = K.food
    merged_label = "휴게음식점·제과점"
    merged = [c for c in set(g.subjects(RDF.type, SKOS.Concept)) if any(str(o) == merged_label for o in g.objects(c, SKOS.notation))]
    check("V-BF-01", "P1 무장애 음식점", "원천 업종 ‘휴게음식점·제과점’에 해당하는 개념이 하나, 상위는 음식점(kogdt:food)",
          len(merged) == 1 and (merged[0], SKOS.broader, food) in g, [short(c) for c in merged], "개념 1개 · skos:broader kogdt:food")
    mc = merged[0] if merged else None
    cnt, bad = Counter(), []
    for p in bf:
        sid = str(p).rsplit("/", 1)[1]
        ty = nfc_ws(raw[sid]["faclTyCd"])
        want = food if ty == "일반음식점" else mc
        got = list(g.objects(p, K.category))
        cnt[ty] += 1
        if got != [want]:
            bad.append(sid)
            diffs.append({"check": "bf_category", "key": f"barrierfree:{sid}", "source_value": ty, "graph_value": "|".join(short(x) for x in got)})
    n_merged = sum(v for k, v in cnt.items() if k != "일반음식점")
    check("V-BF-02", "P1 무장애 음식점", "분류 = 원천 faclTyCd 값 그대로", not bad, f"{len(bf)}곳 중 불일치 {len(bad)} · 원천 분포 {dict(cnt)}", "불일치 0", "evidence/source_value_diffs.csv")
    guessed = [p for p in bf if any(c in (K.cafe_or_snack, K.bakery) for c in g.objects(p, K.category))]
    check("V-BF-03", "P1 무장애 음식점", "카페·제과점 중 하나로 추정 배정한 곳", not guessed, f"{len(guessed)} (원천이 둘을 묶은 {n_merged}곳 대상)", 0)
    no_crs = [p for p in bf if list(g.objects(p, K.crsStatus)) != [CRS_ASSUMED]]
    check("V-BF-04", "P1 무장애 음식점", "좌표계 상태 = assumed_wgs84_unverified(미검증 가정)", not no_crs, f"{len(bf)}곳 중 아님 {len(no_crs)}", "0")
    all_coord = [s for s in set(g.subjects(SC.latitude, None))]
    miss = [s for s in all_coord if (s, K.crsStatus, None) not in g]
    check("V-CRS-01", "P1 좌표계", "좌표가 있는데 좌표계 상태가 없는 노드", not miss, f"좌표 노드 {len(all_coord):,} 중 {len(miss)}", 0)
    promoted = [s for s in set(g.subjects(K.crsStatus, CRS_DECLARED)) if not str(s).startswith(BASE + "place/tourapi/")]
    check("V-CRS-02", "P1 좌표계", "TourAPI 밖에서 ‘WGS84 선언됨’으로 승격된 좌표", not promoted, len(promoted), 0, note="식품접객업·주차장·무장애 음식점은 원천에 좌표계 선언이 없다")
    coord_bad = 0
    for p in bf:
        sid = str(p).rsplit("/", 1)[1]
        la = [float(o) for o in g.objects(p, SC.latitude)]
        lo = [float(o) for o in g.objects(p, SC.longitude)]
        if la != [float(raw[sid]["faclLat"])] or lo != [float(raw[sid]["faclLng"])]:
            coord_bad += 1
    check("V-BF-05", "P1 무장애 음식점", "좌표 = 원천 값(반올림·보정 없음)", coord_bad == 0, f"{len(bf)}곳 중 다름 {coord_bad}", 0)
    ident = sum(1 for p in bf for sr in g.objects(p, K.hasSourceRecord) if (sr, DCT.identifier, None) in g)
    check("V-BF-06", "P2 무장애 음식점", "보조 원천 레코드·데이터셋에 식별자(dcterms:identifier)", ident == len(bf) and (URIRef(BASE + "dataset/BARRIERFREE-GUNSAN"), DCT.identifier, None) in g,
          f"레코드 {ident}/{len(bf)} · 데이터셋 {'있음' if (URIRef(BASE + 'dataset/BARRIERFREE-GUNSAN'), DCT.identifier, None) in g else '없음'}", "전부", note="SHACL 검증에서 누락이 드러나 보완")


# ───────────────────────── 5. P2 주차장 기준일 ─────────────────────────
def v_parking(g):
    print("5. P2 — 주차장 기준일은 데이터셋에")
    dm = list(g.triples((None, SC.dateModified, None)))
    check("V-PARK-01", "P2 주차장", "장소의 schema:dateModified", not dm, len(dm), 0)
    raw_dates = Counter(r.get("데이터기준일자", "").strip() for r in rows(F_PARK))
    dsn = {o for p in places_of(g, "parking") for sr in g.objects(p, K.hasSourceRecord) for o in g.objects(sr, DCT.isPartOf)}
    got = [str(o) for d in dsn for o in g.objects(d, DCT.modified)]
    dt_ok = all(o.datatype == XSD.date for d in dsn for o in g.objects(d, DCT.modified))
    check("V-PARK-02", "P2 주차장", "데이터셋 dcterms:modified = 원천 데이터기준일자(유일 값, xsd:date)", len(dsn) == 1 and len(raw_dates) == 1 and got == list(raw_dates) and dt_ok,
          f"데이터셋 {len(dsn)}개 · 그래프 {got} · 원천 값 분포 {dict(raw_dates)}", "원천 유일 값과 같음", "data/normalized/parking_gunsan_normalized.csv")
    oh = sum(1 for _ in g.triples((None, SC.openingHoursSpecification, None))) + sum(1 for _ in g.triples((None, SC.openingHours, None)))
    check("V-PARK-03", "금지 사항", "주차장 운영시간을 확정 사실(openingHours)로 진술", oh == 0, oh, 0, note="전 행 00:00~23:59 — 자리값 여부 미확인이라 조건 판정(INDETERMINATE)으로만 둔다")


# ───────────────────────── 6. 연결·동일성(보존돼야 하는 것) ─────────────────────────
def v_linkage(g):
    print("6. 연결·동일성 — 수정으로 바뀌면 안 되는 것")
    places = set(g.subjects(RDF.type, K.Place))
    check("V-LNK-01", "금지 사항", "owl:sameAs", len(list(g.triples((None, OWL.sameAs, None)))) == 0, len(list(g.triples((None, OWL.sameAs, None)))), 0)
    p2p = [(s, p, o) for s, p, o in g if s in places and o in places]
    check("V-LNK-02", "금지 사항", "장소 → 장소 직접 술어", not p2p, len(p2p), 0)
    cands = set(g.subjects(RDF.type, K.MatchCandidate))
    dec = Counter(short(o).rsplit("/", 1)[1] for c in cands for o in g.objects(c, K.identityDecision))
    rev = Counter(short(o).rsplit("/", 1)[1] for c in cands for o in g.objects(c, K.reviewState))
    mc = rows(ROOT / "data/contract/match_candidates.csv")
    mr = rows(ROOT / "data/contract/match_reviews.csv")
    check("V-LNK-03", "동일성 후보", "후보 수 = 계약 match_candidates.csv, 전부 UNDECIDED·검토 전", len(cands) == len(mc) and set(dec) == {"UNDECIDED"} and set(rev) == {"NOT_REVIEWED"},
          f"그래프 {len(cands)} · 계약 {len(mc)} · 판정 {dict(dec)} · 검토 {dict(rev)}", "같은 수 · UNDECIDED만", "data/contract/match_candidates.csv")
    check("V-LNK-04", "동일성 후보", "사람 검토 기록(확정 근거)", len(mr) == 0, f"{len(mr)}건 → 확정 동일성 0쌍", "0", "data/contract/match_reviews.csv",
          "검토 기록이 없으므로 병합·확정은 없어야 한다")
    links = [(p, sr) for p, sr in g.subject_objects(K.hasSourceRecord) if re.match(re.escape(BASE) + r"source/(accessibility|pettour)/", str(sr))]
    same_id = sum(1 for p, sr in links if str(p).rsplit("/", 1)[1] == str(sr).rsplit("/", 1)[1] and str(p).startswith(BASE + "place/tourapi/"))
    psl = [r for r in rows(ROOT / "data/contract/place_source_links.csv") if r.get("link_basis") == "SHARED_CONTENT_ID"]
    check("V-LNK-05", "확정 출처 결합", "같은 contentid 연결(무장애·반려동물 → TourAPI 장소)", len(links) == len(psl) == same_id,
          f"그래프 {len(links)} · 계약 {len(psl)} · 같은 ID {same_id} · 장소 {len({p for p, _ in links})}곳", "그래프 = 계약 = 같은 ID", "data/contract/place_source_links.csv")
    basis = Counter(short(o).rsplit("/", 1)[1] for c in cands for o in g.objects(c, K.matchBasis))
    cand_recs = {(l, r) for c in cands for l in g.objects(c, K.candidateLeft) for r in g.objects(c, K.candidateRight)}
    # 후보의 두 원천 레코드가 한 장소에 함께 묶여 있으면(= hasSourceRecord로 결합) 후보가 확정 결합처럼 쓰인 것이다.
    fused = [(l, r) for l, r in cand_recs if set(g.subjects(K.hasSourceRecord, l)) & set(g.subjects(K.hasSourceRecord, r))]
    check("V-LNK-06", "동일성 후보", "이름·거리 기반 후보는 후보 노드로만 존재(두 레코드가 한 장소로 결합되지 않음)", not fused and "SHARED_CONTENT_ID" not in basis,
          f"후보 근거 {dict(basis)} · 한 장소로 결합된 후보 {len(fused)}", "결합 0 · 근거에 SHARED_CONTENT_ID 없음",
          note="contentid 기준 확정 출처 결합(V-LNK-05)과 이름·거리 기반 후보를 섞지 않는다")
    rs = Counter(short(o).rsplit("/", 1)[1] for o in g.objects(None, K.relationStatus))
    check("V-LNK-07", "금지 사항", "근접 주차 관계 상태", set(rs) == {"CANDIDATE"}, dict(rs), "CANDIDATE만")
    st = Counter()
    for c in set(g.subjects(RDF.type, K.ConditionAssertion)):
        ct = short(next(g.objects(c, K.conditionType), "")).rsplit("/", 1)[-1]
        cs = short(next(g.objects(c, K.conditionStatus), "")).rsplit("/", 1)[-1]
        st[(ct.split(".")[0], cs)] += 1
    acc_met = sum(v for (t, s), v in st.items() if t == "ACCESSIBILITY" and s == "MET")
    pet_met_food = sum(1 for c in set(g.subjects(RDF.type, K.ConditionAssertion)) if "/place/foodservice/" in str(c) and "/condition/PET_ACCOMPANY" in str(c)
                       and (c, K.conditionStatus, URIRef(BASE + "concept/conditionStatus/MET")) in g)
    check("V-LNK-08", "금지 사항", "무장애 ‘충족(MET)’ 판정 · 식품접객업 반려동물 ‘충족’ 판정", acc_met == 0 and pet_met_food == 0, f"무장애 MET {acc_met} · 식품접객업 반려 MET {pet_met_food}", "0 · 0",
          note="원문 해석 규칙·Y/N 공식 의미가 없어 승격하지 않는다")


# ───────────────────────── 7. 식품접객업 ─────────────────────────
def v_foodservice():
    print("7. P2 — 식품접객업 포함 기준(소재지 주소 군산시)")
    key = "BSN_LCNS_LEDG_NO"
    raw = rows(F_FS_RAW)
    clean = rows(F_FS_CLEAN)
    excl = rows(F_FS_EXCL)
    hold = rows(F_FS_HOLD) if F_FS_HOLD.exists() else None
    rk = [r[key].strip() for r in raw]
    ck = {r["content_id"] for r in clean}
    ek = [r[key].strip() for r in excl]
    hk = [r[key].strip() for r in (hold or [])]
    check("V-FS-01", "P2 식품접객업", "원천 = 정제본 ∪ 제외 ∪ 주소 범위 보류(서로 겹치지 않음)", hold is not None and set(rk) == ck | set(ek) | set(hk) and not (ck & set(ek)) and not (ck & set(hk))
          and len(rk) == len(ck) + len(ek) + len(hk), f"원천 {len(rk):,} = 정제 {len(ck):,} + 제외 {len(ek):,} + 보류 {len(hk)}", "합이 원천과 같음",
          "data/review/foodservice_scope_hold.csv")
    non = [r["content_id"] for r in clean if "군산시" not in r["addr"]]
    check("V-FS-02", "P2 식품접객업", "정제본 중 소재지 주소에 군산시가 없는 행", not non, len(non), 0, "data/clean/foodservice.csv")
    raw_non = [r for r in raw if "군산시" not in (r.get("LOCP_ADDR") or "")]
    fate = Counter("폐업 제외" if (r.get("CLSBIZ_DT") or "").strip() else "보류" if r[key].strip() in hk else "정제본" if r[key].strip() in ck else "기타 제외" for r in raw_non)
    check("V-FS-02b", "P2 식품접객업", "원천 중 주소 비군산 행의 처리", "정제본" not in fate, f"{len(raw_non)}건 → {dict(fate)}", "정제본 0",
          note="현재 2건은 앞 규칙(폐업)에서 빠져 보류 파일은 0행이다")
    # 합성 행 시험: 정제 스크립트를 임시 폴더의 가짜 입력으로 실행
    try:
        spec = importlib.util.spec_from_file_location("clean03_under_test", ROOT / "scripts/clean/03_clean_foodservice.py")
        mod = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(ROOT / "scripts/clean"))
        sys.path.insert(0, str(ROOT))
        spec.loader.exec_module(mod)
        open_rows = [r for r in raw if not (r.get("CLSBIZ_DT") or "").strip() and r[key].strip() in ck][:3]
        fake = []
        for i, r in enumerate(open_rows):
            x = dict(r)
            x[key] = f"TEST{i:012d}"
            x["PRSDNT_NM"], x["TELNO"] = "", ""
            fake.append(x)
        fake[1]["LOCP_ADDR"] = "전북특별자치도 완주군"     # 기관명만 군산시인 영업 중 행을 흉내
        fake[2]["LOCP_ADDR"] = ""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            with open(td / "raw.csv", "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(fake[0].keys()))
                w.writeheader()
                w.writerows(fake)
            mod.INPUT, mod.OUTPUT, mod.ROUTABLE = td / "raw.csv", td / "clean.csv", td / "routable.csv"
            mod.EXCLUDED, mod.COORD_HOLD, mod.SCOPE_HOLD = td / "excluded.csv", td / "coord_hold.csv", td / "scope_hold.csv"
            devnull = open(os.devnull, "w", encoding="utf-8")
            old = sys.stdout
            sys.stdout = devnull
            try:
                mod.main()
            finally:
                sys.stdout = old
                devnull.close()
            c2 = [r["content_id"] for r in rows(td / "clean.csv")]
            h2 = {r[key]: r["hold_reason"] for r in rows(td / "scope_hold.csv")}
        ok = c2 == ["TEST000000000000"] and h2 == {"TEST000000000001": "SCOPE_address_not_gunsan", "TEST000000000002": "SCOPE_address_missing"}
        check("V-FS-03", "P2 식품접객업", "합성 행 시험: 주소 비군산·주소 없음 영업 중 행은 보류, 군산 행만 정제본", ok, f"정제 {c2} · 보류 {h2}", "정제 1 · 보류 2(사유 구분)",
              "scripts/clean/03_clean_foodservice.py", "임시 폴더에서 실행 — 저장소 파일은 건드리지 않음")
    except Exception as e:
        check("V-FS-03", "P2 식품접객업", "합성 행 시험", False, f"{type(e).__name__}: {e}", "", status="NOT_VERIFIED")


# ───────────────────────── 8. 어휘표·manifest ─────────────────────────
def v_workbook(g, man):
    print("8. P1/P2 — 매핑어휘표·manifest")
    import openpyxl

    def sheet(path, name):
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True)[name]
        return [list(r) for r in ws.iter_rows(values_only=True)]
    new = sheet(F_WB, "매핑어휘표")
    old = sheet(BASELINE / "docs/GDT_매핑어휘표.xlsx", "매핑어휘표") if (BASELINE / "docs/GDT_매핑어휘표.xlsx").exists() else None
    hdr = new[0]
    oc = hdr.index("그래프 반영")
    numbered = [(i, r) for i, r in enumerate(new[1:], 2) if r[0] not in (None, "")]
    dist = Counter((r[oc] or "").strip() for _, r in numbered)
    check("V-WB-01", "P1 어휘표", "번호 행 수(행을 지우거나 늘리지 않음)", old is None or len(numbered) == sum(1 for r in old[1:] if r[0] not in (None, "")),
          f"{len(numbered)}행 · O열 분포 {dict(dist)}", "수정 전과 같은 행 수")
    log = rows(ROOT / "reports/gdt-rdf-remediation-2026-12-04/evidence/mapping_workbook_changes.csv")  # 1차 수정 기록
    log += rows(ROOT / "reports/gdt-continuous-integrity-fix-2026-12-04/evidence/mapping_workbook_changes_round2.csv")  # 2차 수정 기록
    log += rows(ROOT / "reports/gdt-type-separation-2026-12-05/evidence/mapping_workbook_changes_round3.csv")  # 3차 수정 기록
    p4 = OUT / "evidence/mapping_workbook_changes_round4.csv"  # 4차(최종) 수정 기록
    log += rows(p4) if p4.exists() else []
    logged = {r["cell"] for r in log if r["sheet"] == "매핑어휘표"}
    if old is not None:
        def col(i):
            s = ""
            i += 1
            while i:
                i, m = divmod(i - 1, 26)
                s = chr(65 + m) + s
            return s
        changed = {f"{col(j)}{i + 1}" for i in range(max(len(old), len(new))) for j in range(max(len(old[0]), len(new[0])))
                   if (old[i][j] if i < len(old) and j < len(old[i]) else None) != (new[i][j] if i < len(new) and j < len(new[i]) else None)}
        check("V-WB-02", "P1 어휘표", "바뀐 셀 = 1차·2차·3차 변경 기록을 합친 것과 같음", changed == logged,
              f"실제 변경 {len(changed)}칸 · 기록 {len(logged)}칸 · 기록에 없는 변경 {sorted(changed - logged)[:5]} · 반영 안 된 기록 {sorted(logged - changed)[:5]}", "차이 없음",
              "evidence/mapping_workbook_changes.csv")
        flipped = [i for i, r in numbered if (old[i - 1][oc] or "") == "미반영" and (r[oc] or "") == "반영됨"]
        check("V-WB-03", "P1 어휘표", "O열 ‘미반영 → 반영됨’으로 고친 행", True, f"{len(flipped)}행: {flipped}", "", "evidence/mapping_workbook_changes.csv", status="INFO")
    else:
        check("V-WB-02", "P1 어휘표", "수정 전 어휘표와 셀 비교", False, "수정 전 사본(_baseline) 없음", "", status="NOT_VERIFIED")
        flipped = []
    # 고친 행이 실제로 생성돼 있는지: 그 행의 매핑 어휘(술어)가 그래프에 하나라도 있는지 독립 확인
    tc = hdr.index("매핑 어휘")
    pfx = {"schema": str(SC), "kogdt": str(K), "dcterms": str(DCT), "prov": str(PROV), "skos": str(SKOS), "koad": "http://vocab.datahub.kr/def/administrative-division/",
           "rdf": str(RDF), "owl": str(OWL)}
    preds = Counter(p for _, p, _ in g)
    types = Counter(o for _, _, o in g.triples((None, RDF.type, None)))
    none = []
    for i in flipped:
        terms = [t.split()[0] for t in str(new[i - 1][tc] or "").split("\n") if re.match(r"^[a-z]+:[A-Za-z]", t.strip()) and not t.strip().startswith("⊑")]
        n = sum(preds.get(URIRef(pfx[t.split(":")[0]] + t.split(":", 1)[1]), 0) + types.get(URIRef(pfx[t.split(":")[0]] + t.split(":", 1)[1]), 0) for t in terms if t.split(":")[0] in pfx)
        if n == 0:
            none.append(i)
    check("V-WB-04", "P1 어휘표", "‘반영됨’으로 고친 행의 어휘가 그래프에 실제로 있음", not none, f"{len(flipped)}행 중 그래프에 없는 행 {none}", "없음",
          note="행별 데이터셋 귀속·원천 값 대조는 재감사 MAP-04·MAP-05·MAP-11")
    sup = sheet(F_WB, "보조원천 매핑")
    check("V-WB-05", "P2 어휘표", "보조 원천(무장애 음식점·축제) 매핑 시트", len(sup) > 5, f"{len(sup) - 1}행", "", "docs/data_design/GDT_매핑어휘표.xlsx › 보조원천 매핑")
    wb_in = next((x for x in man.get("inputs", []) if isinstance(x, dict) and "매핑어휘표" in str(x.get("path", ""))), None) if isinstance(man.get("inputs"), list) else None
    man_txt = json.dumps(man, ensure_ascii=False)
    check("V-MAN-01", "P2 manifest", "manifest가 현재 어휘표 파일을 입력으로 기록", sha256(F_WB) in man_txt, "어휘표 SHA-256 " + sha256(F_WB)[:16] + "… " + ("있음" if sha256(F_WB) in man_txt else "없음"), "있음",
          "data/jsonld/manifest.json")
    refl = {x["row"]: x.get("graph_reflection") for x in man.get("workbook_graph_reflection", [])}
    mism = [i for i, r in numbered if (refl.get(i) or "") != (r[oc] or "")]
    check("V-MAN-02", "P2 manifest", "held_rules 폐기 · workbook_graph_reflection = 어휘표 O열", "held_rules" not in man and "review_flagged_rows" in man and not mism,
          f"held_rules {'있음' if 'held_rules' in man else '없음'} · 검토 표시 {len(man.get('review_flagged_rows', []))}행 · O열과 다른 행 {mism}", "없음 · 차이 0")
    return wb_in


# ───────────────────────── 9. 수정 전 그래프와의 차이 분류 ─────────────────────────
def v_delta(g):
    print("9. 수정 전 그래프와의 차이 — 의도한 변경만 있는지")
    f_old = BASELINE / "data/rdf/gdt.ttl"
    if not f_old.exists():
        check("V-DELTA-01", "그래프 차이", "수정 전 그래프와 비교", False, "수정 전 사본(_baseline/data/rdf/gdt.ttl) 없음", "", status="NOT_VERIFIED",
              note="압축본에는 대용량 사본이 없다. 저장소의 Git HEAD(4290341)에서 data/rdf/gdt.ttl을 꺼내 _baseline/data/rdf/gdt.ttl로 두면 재현된다")
        return
    old = rdflib.Graph().parse(f_old, format="turtle")
    A, B = set(old), set(g)
    removed, added = A - B, B - A
    places_old = set(old.subjects(RDF.type, K.Place))
    places_new = set(g.subjects(RDF.type, K.Place))
    addr_nodes = set(g.subjects(RDF.type, SC.PostalAddress))
    merged = {c for c in set(g.subjects(RDF.type, SKOS.Concept)) if any(str(o) == "휴게음식점·제과점" for o in g.objects(c, SKOS.notation))}
    FEST = (SC.startDate, SC.endDate, SC.description, SC.location, SC.disambiguatingDescription)

    # 4차(최종) FX-01: 정제 R04f로 시군구 코드를 얻은 장소. 정제본의 k1_evidence로 고른다(생성기를 거치지 않음).
    r04f = {URIRef(BASE + "place/tourapi/" + x["content_id"]): URIRef(BASE + "admin/" + x["area_code"]) for x in rows(ROOT / "data/clean/tour_spots.csv") if x["k1_evidence"] == "source_ldong_code"}
    r04f_src = {URIRef(BASE + "source/tourapi/" + str(k).rsplit("/", 1)[1]) for k in r04f}
    sha_now = {URIRef(BASE + "source/" + x["source"] + "/" + x["source_id"]): x["clean_row_sha1"] for x in rows(ROOT / "data/contract/source_records.csv")}
    sep_places = {URIRef(BASE + "place/tourapi/" + x["contentid"]) for x in json.loads(F_TOUR_RAW.read_text(encoding="utf-8"))["items"] if str(x.get("contenttypeid")) in ("15", "25")}

    def cls_removed(s, p, o):
        if str(s).startswith(BASE + "event/") and p in FEST:
            return "R1 축제의 근거 없는 사실(P0, ISS-01)"
        if s in places_old and p == SC.address and isinstance(o, Literal):
            return "R2 장소의 주소 문자열 → 주소 노드로 이동(ISS-03)"
        if s in places_old and p == SC.postalCode:
            return "R3 장소의 우편번호 → 주소 노드로 이동(ISS-03)"
        if s in places_old and p == SC.dateModified:
            return "R4 주차장 장소의 기준일 → 데이터셋으로 이동(ISS-07)"
        if str(s).startswith(BASE + "place/barrierfree/") and p == K.category:
            return "R5 무장애 음식점 분류 교체(ISS-04)"
        if str(s) in (BASE + "concept/adminLevel/dong", BASE + "concept/adminLevel/eupmyeon") and not list(g.subject_predicates(s)):
            return "R6 아무도 가리키지 않던 행정구역 수준 개념 제거(2차 CI-04)"
        if s in sep_places and p == RDF.type and o in (SC.Event, SC.TouristTrip):
            return "R7 행사·여행코스 레코드의 장소 노드에서 장소가 아닌 유형 제거(3차 TS-01)"
        if s in r04f_src and p == K.cleanRowSha1 and str(o) != sha_now.get(s):
            return "R8 정제 행이 바뀐 레코드의 이전 정제 행 해시(4차 FX-01)"
        return "예상 밖"

    def cls_added(s, p, o):
        if s in places_new and p == SC.address and o in addr_nodes:
            return "A1 장소 → 주소 노드 연결(ISS-03)"
        if s in addr_nodes and p == RDF.type and o == SC.PostalAddress:
            return "A2 주소 노드 유형 PostalAddress(ISS-03)"
        if s in addr_nodes and p == SC.name:
            return "A3 주소 노드의 주소 원문(ISS-03)"
        if s in addr_nodes and p == SC.postalCode:
            return "A4 주소 노드의 우편번호(ISS-03)"
        if str(s).startswith(BASE + "place/barrierfree/") and p == K.crsStatus:
            return "A5 무장애 음식점 좌표계 상태(ISS-05)"
        if str(s).startswith(BASE + "place/barrierfree/") and p == K.category:
            return "A6 무장애 음식점 분류 교체(ISS-04)"
        if s in merged:
            return "A7 ‘휴게음식점·제과점’ 개념 정의(ISS-04)"
        if str(s).startswith(BASE + "dataset/") and p == DCT.modified:
            return "A8 데이터셋 기준일(ISS-07)"
        if (str(s).startswith(BASE + "source/barrierfree/") or s == URIRef(BASE + "dataset/BARRIERFREE-GUNSAN")) and p == DCT.identifier:
            return "A9 보조 원천 레코드·데이터셋 식별자(SHACL 발견, ISS-06)"
        if str(s).endswith("/feature/pet-accompany") or (p == SC.amenityFeature and str(o).endswith("/feature/pet-accompany")):
            return "A10 반려동물 MET 판정 4곳의 편의 시설 특징 파생(2차 CI-01)"
        if p == RDFS.subPropertyOf and str(s).startswith(str(K)):
            return "A11 어휘표가 선언한 상위 속성(2차 CI-03)"
        if p == SKOS.broader and str(s).startswith(str(K)):
            return "A12 장소 없는 분류 개념의 상위 개념(2차 CI-02)"
        if s in sep_places and p == RDF.type and o == SC.Place:
            return "A13 그 장소 노드의 schema:Place 유형(3차 TS-01)"
        if p == SC.location and str(s).startswith(BASE + "event/") and o in sep_places:
            return "A14 행사 → 같은 레코드의 장소(3차 TS-01)"
        if str(s).startswith(BASE + "trip/tourapi/") and URIRef(BASE + "place/tourapi/" + str(s).rsplit("/", 1)[1]) in sep_places:
            return "A15 여행코스 개체(3차 TS-01)"
        if (s, p, o) == (K.Place, RDFS.subClassOf, SC.Place):
            return "A16 kogdt:Place ⊑ schema:Place 선언(3차 TS-02)"
        if p == K.inAdminArea and r04f.get(s) == o:
            return "A17 주소로 시군구를 못 찾은 장소 → 원천 법정동 시군구 코드의 행정구역(4차 FX-01, 정제 R04f)"
        if s in r04f_src and p == K.cleanRowSha1 and str(o) == sha_now.get(s):
            return "A18 그 레코드의 새 정제 행 해시 = 계약 값(4차 FX-01)"
        return "예상 밖"
    rc = Counter(cls_removed(*t) for t in removed)
    ac = Counter(cls_added(*t) for t in added)
    check("V-DELTA-01", "그래프 차이", "수정 전후 트리플 수", True, f"{len(A):,} → {len(B):,} (삭제 {len(removed):,} · 추가 {len(added):,} · 순증 {len(B) - len(A):+,})", "", "evidence/rdf_triple_delta.csv", status="INFO")
    unexpected = [("삭제", t) for t in removed if cls_removed(*t) == "예상 밖"] + [("추가", t) for t in added if cls_added(*t) == "예상 밖"]
    check("V-DELTA-02", "그래프 차이", "의도한 변경 범주 밖의 삭제·추가 트리플", not unexpected, len(unexpected), 0, "evidence/rdf_triple_delta.csv",
          "; ".join(f"{k} {short(s)} {short(p)} {short(o)[:40]}" for k, (s, p, o) in unexpected[:4]))
    # 값 보존: 옮긴 값이 그대로인지
    moved_bad = 0
    for s, p, o in removed:
        if p == SC.address and isinstance(o, Literal) and s in places_old:
            moved_bad += (URIRef(str(s) + "/address"), SC.name, o) not in g
        elif p == SC.postalCode and s in places_old:
            moved_bad += (URIRef(str(s) + "/address"), SC.postalCode, o) not in g
    check("V-DELTA-03", "그래프 차이", "옮긴 주소·우편번호 값이 글자 그대로 보존됨(언어 태그·자료형 포함)", moved_bad == 0, f"보존 안 된 값 {moved_bad}", 0)
    dm_vals = {o for s, p, o in removed if p == SC.dateModified}
    ds_vals = {o for s, p, o in added if p == DCT.modified and str(s).startswith(BASE + "dataset/")}
    check("V-DELTA-04", "그래프 차이", "장소에서 뺀 기준일 값 = 데이터셋에 넣은 값", dm_vals == ds_vals and len(dm_vals) == 1, f"장소에서 뺀 값 {sorted(map(str, dm_vals))} · 데이터셋 값 {sorted(map(str, ds_vals))}", "같은 한 값")
    drows = [{"direction": "삭제", "category": k, "triples": v} for k, v in sorted(rc.items())] + [{"direction": "추가", "category": k, "triples": v} for k, v in sorted(ac.items())]
    bp_old, bp_new = Counter(p for _, p, _ in A), Counter(p for _, p, _ in B)
    for p in sorted(set(bp_old) | set(bp_new), key=str):
        if bp_old[p] != bp_new[p]:
            drows.append({"direction": "술어별", "category": short(p), "before": bp_old[p], "after": bp_new[p], "triples": bp_new[p] - bp_old[p]})
    t_old, t_new = Counter(o for _, _, o in old.triples((None, RDF.type, None))), Counter(o for _, _, o in g.triples((None, RDF.type, None)))
    for c in sorted(set(t_old) | set(t_new), key=str):
        if t_old[c] != t_new[c]:
            drows.append({"direction": "유형별 노드", "category": short(c), "before": t_old[c], "after": t_new[c], "triples": t_new[c] - t_old[c]})
    drows.append({"direction": "합계", "category": "전체 트리플", "before": len(A), "after": len(B), "triples": len(B) - len(A)})
    write_csv(EVID / "rdf_triple_delta.csv", drows, ["direction", "category", "before", "after", "triples"])
    fest_rows = [{"event": short(s), "predicate": short(p), "removed_value": str(o), "value_kind": "IRI" if isinstance(o, URIRef) else (short(o.datatype) if o.datatype else ("@" + o.language if o.language else "plain")),
                  "before": "진술됨(출처 prov:wasDerivedFrom TourAPI 레코드로 표시)", "after": "진술 없음" if (s, p, o) not in g and not any(isinstance(x, Literal) for x in g.objects(s, p)) else "남아 있음",
                  "reason": "공식 원천 없음 — 화면 시안 CSV(data/festivals/gunsan_festivals.csv)의 값이며 TourAPI 원천 항목에는 이 필드가 없다",
                  "source_file_kept": "data/festivals/gunsan_festivals.csv (보존, 수정 안 함)"}
                 for s, p, o in sorted(removed, key=lambda t: (str(t[0]), str(t[1]))) if str(s).startswith(BASE + "event/") and p in FEST]
    write_csv(EVID / "festival_assertions_removed.csv", fest_rows, ["event", "predicate", "removed_value", "value_kind", "before", "after", "reason", "source_file_kept"])
    check("V-DELTA-05", "P0 축제", "수정 전 그래프에 있던 축제의 근거 없는 사실 → 전부 제거", all(r["after"] == "진술 없음" for r in fest_rows) and len(fest_rows) == rc.get("R1 축제의 근거 없는 사실(P0, ISS-01)", 0),
          f"수정 전 {len(fest_rows)}값 → 수정 후 남은 값 {sum(r['after'] != '진술 없음' for r in fest_rows)}", "남은 값 0", "evidence/festival_assertions_removed.csv")
    # 수정으로 바뀌면 안 되는 노드 집합
    for cid, cls, label in (("V-KEEP-01", K.Place, "장소"), ("V-KEEP-02", K.SourceRecord, "원천 레코드"), ("V-KEEP-03", K.MatchCandidate, "동일성 후보"),
                            ("V-KEEP-04", K.SpatialRelation, "근접 주차 관계"), ("V-KEEP-05", K.ConditionAssertion, "조건 판정")):
        a, b = set(old.subjects(RDF.type, cls)), set(g.subjects(RDF.type, cls))
        check(cid, "보존", f"{label} 노드 집합(IRI)이 수정 전과 같음", a == b, f"{len(a):,} → {len(b):,} · 차이 {len(a ^ b)}", "차이 0", note="IRI를 일괄 변경하지 않았다")


# ───────────────────────── 10. SHACL 형상이 실제로 위반을 잡는지 ─────────────────────────
def v_shacl():
    print("10. SHACL — 형상이 위반을 잡는지(작은 시험 그래프)")
    try:
        import pyshacl
    except ImportError:
        check("V-SHACL-01", "SHACL", "형상 음성 시험", False, "pyshacl 없음", "", status="NOT_VERIFIED")
        return
    shapes = rdflib.Graph().parse(ROOT / "data/rdf/shapes/gdt_shapes.ttl", format="turtle")
    good = f"""
    @prefix kogdt: <{BASE}def/> . @prefix schema: <https://schema.org/> . @prefix dcterms: <http://purl.org/dc/terms/> .
    @prefix xsd: <http://www.w3.org/2001/XMLSchema#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> .
    <{BASE}place/x/1> a kogdt:Place ; schema:name "가"@ko ; kogdt:hasSourceRecord <{BASE}source/x/1> ; schema:address <{BASE}place/x/1/address> ;
        schema:latitude 35.9 ; schema:longitude 126.7 ; kogdt:crsStatus <{BASE}concept/crsStatus/assumed_wgs84_unverified> .
    <{BASE}place/x/1/address> a schema:PostalAddress ; schema:name "전북 군산시"@ko ; schema:postalCode "54000" .
    <{BASE}source/x/1> a kogdt:SourceRecord ; dcterms:identifier "x:1" ; kogdt:sourceId "1" ; dcterms:isPartOf <{BASE}dataset/X> .
    <{BASE}dataset/X> a schema:Dataset ; dcterms:identifier "X" ; schema:name "X"@ko .
    """
    ok, _, _ = pyshacl.validate(rdflib.Graph().parse(data=good, format="turtle"), shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    bad_cases = {
        "장소에 우편번호 직접": f'<{BASE}place/x/1> <https://schema.org/postalCode> "54000" .',
        "장소에 주소 문자열 직접": f'<{BASE}place/x/1> <https://schema.org/address> "전북 군산시"@ko .',
        "장소에 dateModified": f'<{BASE}place/x/1> <https://schema.org/dateModified> "2026-04-17"^^<http://www.w3.org/2001/XMLSchema#date> .',
        "좌표 있는데 좌표계 상태 없음": f'<{BASE}place/x/2> a <{BASE}def/Place> ; <https://schema.org/name> "나"@ko ; <{BASE}def/hasSourceRecord> <{BASE}source/x/1> ; <https://schema.org/latitude> 35.9 ; <https://schema.org/longitude> 126.7 .',
        "owl:sameAs": f'<{BASE}place/x/1> <http://www.w3.org/2002/07/owl#sameAs> <{BASE}place/x/9> .',
        "축제 시작일": f'<{BASE}event/e> a <https://schema.org/Event> ; <https://schema.org/name> "축제"@ko ; <http://www.w3.org/ns/prov#wasDerivedFrom> <{BASE}source/x/1> ; <https://schema.org/startDate> "2026-10-09"^^<http://www.w3.org/2001/XMLSchema#date> .',
        "후보를 확정으로": f'<{BASE}candidate/c> a <{BASE}def/MatchCandidate> ; <{BASE}def/candidateLeft> <{BASE}source/x/1> ; <{BASE}def/candidateRight> <{BASE}source/x/1> ; <{BASE}def/identityDecision> <{BASE}concept/identityDecision/SAME> .',
    }
    caught = {}
    for name, extra in bad_cases.items():
        gg = rdflib.Graph().parse(data=good, format="turtle")
        gg.parse(data=extra, format="turtle")
        c, _, _ = pyshacl.validate(gg, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
        caught[name] = not c
    check("V-SHACL-01", "SHACL", "올바른 작은 그래프는 적합", ok, "적합" if ok else "부적합", "적합", "data/rdf/shapes/gdt_shapes.ttl")
    check("V-SHACL-02", "SHACL", "금지 진술 7종을 각각 넣으면 위반으로 잡힘", all(caught.values()), f"{sum(caught.values())}/{len(caught)} 잡음" + ("" if all(caught.values()) else f" · 놓침 {[k for k, v in caught.items() if not v]}"),
          f"{len(caught)}/{len(caught)}", "data/rdf/shapes/gdt_shapes.ttl", "전체 그래프 SHACL 결과는 재감사 RDF-26과 logs/rdf_migration/shacl_report.json")
    rep = ROOT / "logs/rdf_migration/shacl_report.json"
    if rep.exists():
        r = json.loads(rep.read_text(encoding="utf-8"))
        cur = sum(1 for _ in open(F_TTL, "rb")) > 0
        check("V-SHACL-03", "SHACL", "전체 그래프 SHACL 보고(저장소 검증 스크립트 결과)", r["conforms"] and r["violations"] == 0 and cur, f"적합 {r['conforms']} · 위반 {r['violations']} · 경고 {r.get('warnings', 0)} · 트리플 {r['triples']:,}",
              "위반 0", "logs/rdf_migration/shacl_report.json", "경고는 옛 6자리 우편번호 원천 값(고치지 않음)")
        return r
    check("V-SHACL-03", "SHACL", "전체 그래프 SHACL 보고", False, "보고 파일 없음", "", status="NOT_VERIFIED")


# ───────────────────────── 11. 원천 보존 ─────────────────────────
def v_raw_preserved():
    print("11. 원천 보존 — 수정 전 감사가 기록한 해시와 비교")
    man = ROOT / "reports/gdt-jsonld-integrity-audit-2026-12-04/evidence/file_manifest.csv"
    if not man.exists():
        check("V-RAW-01", "원천 보존", "수정 전 해시 기록과 비교", False, "수정 전 감사의 file_manifest.csv 없음", "", status="NOT_VERIFIED")
        return
    MODIFIED_OK = {"data/entities.json", "data/rdf/gdt.ttl", "data/jsonld/manifest.json", "data/jsonld/jdt_context.jsonld", "data/jsonld/namespace_config.json",
                   "docs/data_design/GDT_매핑어휘표.xlsx", "scripts/jsonld/mapping_graph.py", "scripts/clean/03_clean_foodservice.py", "logs/rdf_migration/validation.json",
                   "data/entities-draft.json", "data/rdf/kogdt_ontology.ttl", "data/rdf/shapes/gdt_shapes.ttl", "scripts/jsonld/validate_mapping.py", "scripts/jsonld/graph_data.py", "scripts/course/graph_places.py", "scripts/clean/09_validate.py"}
    # 4차(최종) 정제 R04f가 일부러 바꾼 파일. 수정 전 커밋(4290341) 판과 행 단위로 비교해, 바뀐 행·열이 아래로 한정될 때만 '의도한 변경'으로 센다.
    R04F_FILES = {  # 파일: (키 열, 바뀌어도 되는 키, 바뀌어도 되는 열)
        "data/clean/tour_spots.csv": ("content_id", {"2929425"}, {"area_code", "k1_code_level", "k1_sigungu_code", "k1_matched_name", "k1_evidence", "k1_note", "k1_in_gunsan"}),
        "data/contract/places.csv": ("place_id", {"P-tourapi-2929425"}, {"area_code", "k1_code_level"}),
        "data/contract/source_records.csv": ("source_record_key", {"tourapi:2929425"}, {"clean_row_sha1"}),
        "logs/wk05_input_sha256.csv": ("file", None, {"run_at"}),  # 입력 해시는 그대로, 실행 시각만
        "logs/wk05_clean_log.csv": ("dataset", None, {"run_at", "note"}),  # 건수 열은 그대로
    }

    def r04f_diff(path):
        key, keys_ok, cols_ok = R04F_FILES[path]
        old_txt = subprocess.run(["git", "show", f"{BASELINE_REV}:{path}"], cwd=ROOT, capture_output=True).stdout.decode("utf-8-sig")
        old = {x[key]: x for x in csv.DictReader(io.StringIO(old_txt))}
        new = {x[key]: x for x in rows(ROOT / path)}
        if set(old) != set(new):
            return f"행 집합이 다름({len(set(old) ^ set(new))})"
        badk = []
        for k in new:
            cols = {c for c in new[k] if new[k][c] != old[k].get(c)}
            if cols and ((keys_ok is not None and k not in keys_ok) or not cols <= cols_ok):
                badk.append(f"{k}:{sorted(cols)}")
        return "; ".join(badk[:3])

    same = changed_ok = missing = 0
    bad = []
    cmp_rows = []
    for r in rows(man):
        p = ROOT / r["path"]
        if not r.get("sha256"):
            continue
        if p.is_dir():
            continue
        if not p.exists():
            missing += 1
            cmp_rows.append({**{k: r[k] for k in ("path", "role")}, "before_sha256": r["sha256"], "after_sha256": "(파일 없음)", "result": "없음"})
            continue
        h = sha256(p)
        is_view = r["path"].startswith(("reports/gdt-visualization-redesign-2026-12-04/", "docs/data_design/GDT_매핑_보기", "reports/gdt-rdf-visualization-2026-12-03/"))
        if h == r["sha256"]:
            same += 1
            res = "같음"
        elif r["path"] in MODIFIED_OK or is_view or r["path"].startswith("data/export/"):
            changed_ok += 1
            res = "바뀜(수정 대상: 파생·생성기·어휘표·뷰어)"
        elif r["path"] in R04F_FILES:
            why = r04f_diff(r["path"])
            if why:
                bad.append(f"{r['path']}({why})")
                res = f"바뀜(예상 밖: {why})"
            else:
                changed_ok += 1
                res = "바뀜(4차 정제 R04f: 대상 행·열만, 4290341 판과 행 단위 비교)"
        elif r["path"] == "scripts/contract/jdt_contract.py":
            old_l = subprocess.run(["git", "show", f"{BASELINE_REV}:{r['path']}"], cwd=ROOT, capture_output=True).stdout.decode("utf-8").splitlines()
            new_l = p.read_text(encoding="utf-8").splitlines()
            diff_l = [b for a, b in zip(old_l, new_l) if a != b]
            if len(old_l) == len(new_l) and len(diff_l) == 1 and diff_l[0].lstrip().startswith('("area_code"'):
                changed_ok += 1
                res = "바뀜(4차: area_code 필드 설명 문구 1줄만)"
            else:
                bad.append(r["path"])
                res = "바뀜(예상 밖)"
        else:
            bad.append(r["path"])
            res = "바뀜(예상 밖)"
        cmp_rows.append({"path": r["path"], "role": r.get("role", ""), "before_sha256": r["sha256"], "after_sha256": h, "result": res})
    write_csv(EVID / "input_files_before_after_sha256.csv", cmp_rows, ["path", "role", "before_sha256", "after_sha256", "result"])
    check("V-RAW-01", "원천 보존", "수정 전 감사가 해시를 남긴 입력 파일: 원천은 바이트 그대로, 정제·계약은 4차 R04f 대상 행·열만 바뀜", not bad and not missing,
          f"같음 {same} · 수정 대상이라 바뀜 {changed_ok} · 예상 밖 변경 {len(bad)} · 없어진 파일 {missing}" + (f" · {bad[:4]}" if bad else ""), "예상 밖 0 · 없음 0",
          "evidence/input_files_before_after_sha256.csv", "기준: reports/gdt-jsonld-integrity-audit-2026-12-04/evidence/file_manifest.csv(수정 전 기록)")


# ───────────────────────── 12. 뷰어 ─────────────────────────
def v_viewer(g):
    print("12. 뷰어 — 최종 그래프를 가리키는지")

    def js(p):
        s = p.read_text(encoding="utf-8")
        return json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))
    V = ROOT / "reports/gdt-visualization-redesign-2026-12-04/viewer/data"
    meta = js(V / "meta.js")
    full = next(s for s in meta["scope"] if s["key"] == "full")
    fh = {f["path"]: f["sha256"] for f in full["files"]}
    check("V-VW-01", "뷰어(12-04)", "화면 데이터가 현재 그래프 파일로 만들어짐(해시·트리플 수)", fh.get("data/rdf/gdt.ttl") == sha256(F_TTL) and fh.get("data/entities.json") == sha256(F_JSONLD)
          and full["counts"]["triples"] == len(g), f"트리플 {full['counts']['triples']:,} · 해시 일치 {fh.get('data/rdf/gdt.ttl') == sha256(F_TTL)}", "현재 파일과 같음",
          "reports/gdt-visualization-redesign-2026-12-04/viewer/data/meta.js")
    D = js(V / "sceneD.js")
    B = js(V / "sceneB.js")
    P1 = js(V / "p1.js")
    app = (V.parent / "app.js").read_text(encoding="utf-8")
    h = D["d2"]["headline"]
    spatial = next(x for x in B["global"] if x["key"] == "spatial")["note"]
    w = {"근접 주차 ‘전부 좌표계 미검증’": "전부 좌표계 미검증" in spatial and "미검증 포함" not in spatial,
         "후보 거리 ‘원천 좌표 기준’": "원천 좌표 기준 산출값" in app,
         "‘조건 판정으로만’ 구분": h.get("condOnly", 0) >= 1 and "조건 판정으로만" in app,
         "원천 대조 범위(화면 계보 + 재감사)": h.get("auditChecked", 0) > 0 and h["unverifiedGen"] == 0,
         "식품접객업 2행 차이 원인": "서로 다른 추출본" not in P1["flow"]["note"] and "INSTT_NM" in P1["flow"]["note"],
         "기재≠실제 행": h["claim"] == 0}
    check("V-VW-02", "뷰어(12-04)", "수정 전 감사가 지적한 화면 문구·수치 갱신", all(w.values()), " · ".join(f"{k} {'O' if v else 'X'}" for k, v in w.items()), "전부 O",
          "reports/gdt-visualization-redesign-2026-12-04/viewer/")
    for vid, (name, path) in enumerate((("12-04 수치 독립 재계산", "reports/gdt-visualization-redesign-2026-12-04/data/verification/verify_results.json"),
                       ("12-04 브라우저 과업", "reports/gdt-visualization-redesign-2026-12-04/tests/results/viewer_tasks.json"),
                       ("12-03 화면 데이터 일치", "reports/gdt-rdf-visualization-2026-12-03/tests/results/data_consistency.json"),
                       ("12-03 브라우저", "reports/gdt-rdf-visualization-2026-12-03/tests/results/ui_playwright.json")), start=4):
        p = ROOT / path
        if not p.exists():
            check(f"V-VW-{vid:02d}", "뷰어", name, False, "결과 파일 없음", "", status="NOT_VERIFIED", evidence=path)
            continue
        txt = p.read_text(encoding="utf-8")
        n_fail = len(re.findall(r'"(?:ok|pass)":\s*false|"result":\s*"FAIL"', txt))
        n_pass = len(re.findall(r'"(?:ok|pass)":\s*true|"result":\s*"PASS"', txt))
        fresh = p.stat().st_mtime >= F_TTL.stat().st_mtime
        check(f"V-VW-{vid:02d}", "뷰어", f"{name} 검사 결과(그래프 재생성 뒤 실행분)", n_fail == 0 and n_pass > 0 and fresh, f"PASS {n_pass} · FAIL {n_fail} · 그래프보다 나중 실행 {fresh}", "FAIL 0", path)
    V3 = ROOT / "docs/data_design/GDT_매핑_보기_assets/data/meta.js"
    m3 = js(V3)["scopes"]["full"]
    check("V-VW-03", "뷰어(12-03)", "12-03 화면 데이터도 현재 그래프 기준", m3["triples"] == len(g), f"트리플 {m3['triples']:,}", f"{len(g):,}", "docs/data_design/GDT_매핑_보기_assets/data/meta.js")


def main():
    g, man = v_parse()
    v_festival(g)
    diffs = v_address(g)
    v_barrierfree(g, diffs)
    v_parking(g)
    v_linkage(g)
    v_foodservice()
    v_workbook(g, man)
    v_delta(g)
    v_shacl()
    v_raw_preserved()
    v_viewer(g)
    write_csv(EVID / "source_value_diffs.csv", diffs or [{"check": "(불일치 없음)", "key": "", "source_value": "", "graph_value": ""}], ["check", "key", "source_value", "graph_value"])
    write_csv(EVID / "final_verification_results.csv", RESULTS, ["check_id", "area", "title", "status", "measured", "expected", "evidence", "note"])
    tot = Counter(r["status"] for r in RESULTS)
    CHECKS.mkdir(exist_ok=True)
    (CHECKS / "verify_cumulative.json").write_text(json.dumps(
        {"script": "reports/gdt-final-integrity-2026-12-05/scripts/verify_cumulative.py", "generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
         "seconds": round(time.time() - T0, 1), "totals": dict(tot), "graph": {"ttl_sha256": sha256(F_TTL), "jsonld_sha256": sha256(F_JSONLD), "triples": len(g)},
         "env": {"python": sys.version.split()[0], "rdflib": rdflib.__version__}, "checks": RESULTS}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("\n합계:", dict(tot), f"· {round(time.time() - T0)}초")
    return 1 if tot.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
