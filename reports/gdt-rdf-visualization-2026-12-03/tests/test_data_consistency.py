"""화면 데이터(meta/index/matrix/candidates/shards)를 원천 파일·rdflib 독립 해석과 대조한다.

빌더 코드를 재사용하지 않고 따로 센다. 입력 파일은 읽기만 한다.
실행(저장소 루트):  py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_data_consistency.py
결과: tests/results/data_consistency.json, data_consistency.log
"""
import csv
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
ASSETS = ROOT / "docs/data_design/GDT_매핑_보기_assets"
RES = HERE / "results"
RES.mkdir(exist_ok=True)
results = []


def check(name, ok, detail=""):
    results.append({"test": name, "result": "PASS" if ok else "FAIL", "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (" — " + detail if detail else ""), flush=True)


def load_js(path, var):
    text = path.read_text(encoding="utf-8")
    prefix = "window." + var + "="
    assert text.startswith(prefix)
    return json.loads(text[len(prefix):].rstrip().rstrip(";"))


def load_shards():
    out = {}
    for p in sorted((ASSETS / "data/shards").glob("s*.js")):
        t = p.read_text(encoding="utf-8")
        m = re.match(r"GDTV_SHARD\((\d+),(.*)\);\s*$", t, re.S)
        out.update(json.loads(m.group(2)))
    return out


def main():
    t0 = time.time()
    meta = load_js(ASSETS / "data/meta.js", "GDTV_META")
    index = load_js(ASSETS / "data/index.js", "GDTV_INDEX")
    matrix = load_js(ASSETS / "data/matrix.js", "GDTV_MATRIX")
    cands = load_js(ASSETS / "data/candidates.js", "GDTV_CANDS")
    full = meta["scopes"]["full"]

    import rdflib
    from rdflib import RDF, URIRef, Namespace
    KG = Namespace("https://knowledgemap.kr/kogdt/def/")
    OWL_SAMEAS = URIRef("http://www.w3.org/2002/07/owl#sameAs")

    # 1. JSON-LD·Turtle 독립 해석
    gj = rdflib.Graph().parse(ROOT / "data/entities.json", format="json-ld")
    check("JSON-LD 트리플 수 = 화면 표시", len(gj) == full["triples"], f"rdflib {len(gj):,} / 화면 {full['triples']:,}")
    gt = rdflib.Graph().parse(ROOT / "data/rdf/gdt.ttl", format="turtle")
    same = len(gt) == len(gj) and all(t in gt for t in gj)
    check("Turtle과 JSON-LD가 같은 그래프", same, f"ttl {len(gt):,} · jsonld {len(gj):,} (빈 노드 없음 → 트리플 집합 비교)")
    del gt
    logged = json.loads((ROOT / "logs/rdf_migration/validation.json").read_text(encoding="utf-8"))["triples"]
    check("생성 로그 validation.json 트리플 수와 일치", logged == len(gj), f"log {logged:,}")

    types = Counter(str(o) for o in gj.objects(None, RDF.type))
    check("SpatialRelation 수", types[str(KG.SpatialRelation)] == full["spatialRelations"], f"{types[str(KG.SpatialRelation)]:,}")
    check("MatchCandidate 수", types[str(KG.MatchCandidate)] == full["matchCandidates"], f"{types[str(KG.MatchCandidate)]}")
    check("ConditionAssertion 수", types[str(KG.ConditionAssertion)] == full["conditionAssertions"], f"{types[str(KG.ConditionAssertion)]:,}")
    places = set(gj.subjects(RDF.type, KG.Place))
    check("Place 수 = 목록 행 수", len(places) == full["placesTotal"] == len(index["rows"]), f"rdflib {len(places):,} · 화면 {full['placesTotal']:,} · 목록 {len(index['rows']):,}")
    by_src = Counter(str(p).split("/")[5] for p in places)  # https://knowledgemap.kr/kogdt/place/{src}/…
    check("원천별 Place 수", dict(by_src) == full["placesBySrc"], json.dumps(dict(by_src)))
    iri_rel = [(s, p, o) for s, p, o in gj if isinstance(o, URIRef) and p != RDF.type]
    check("노드 간 IRI 관계 수(rdf:type 제외)", len(iri_rel) == full["iriRelations"], f"{len(iri_rel):,}")
    type_triples = sum(1 for _ in gj.triples((None, RDF.type, None)))
    check("rdf:type 트리플 수", type_triples == full["typeTriples"], f"{type_triples:,}")
    pp = sum(1 for s, p, o in gj if s in places and o in places)
    check("장소→장소 직접 술어 수", pp == full["directPlaceToPlace"], f"{pp}")
    for pred, key in ((KG.hasSourceRecord, "kogdt:hasSourceRecord"), (KG.category, "kogdt:category"), (KG.inAdminArea, "kogdt:inAdminArea"),
                      (KG.candidateLeft, "kogdt:candidateLeft"), (KG.relationSubject, "kogdt:relationSubject")):
        n = sum(1 for _ in gj.triples((None, pred, None)))
        check(f"술어 {key} 건수", n == full["relByPred"].get(key), f"{n:,}")
    sameas = sum(1 for _ in gj.triples((None, OWL_SAMEAS, None)))
    check("owl:sameAs 0건(자동 확정 없음)", sameas == 0, f"{sameas}")

    # 2. 표본 범위는 별도 해석
    gs = rdflib.Graph().parse(ROOT / "docs/data_design/GDT_매핑_JSON-LD_표본.jsonld", format="json-ld")
    s = meta["scopes"]["sample"]
    iri_s = [t for t in gs if isinstance(t[2], URIRef) and t[1] != RDF.type]
    check("표본 트리플 수(별도 모집단)", len(gs) == s["triples"] == 735, f"{len(gs)}")
    check("표본 IRI 관계 수", len(iri_s) == s["iriRelations"] == 159, f"{len(iri_s)}")
    check("표본 장소 21곳이 모두 현행 그래프에 존재", all(any(r[0] == i for r in index["rows"]) for i in s["ids"]) and len(s["ids"]) == 21, "")

    # 3. 동일성 후보: 미결정이 확정으로 바뀌지 않음
    dec = {str(c): str(gj.value(c, KG.identityDecision)).rsplit("/", 1)[-1] for c in gj.subjects(RDF.type, KG.MatchCandidate)}
    shown = {"https://knowledgemap.kr" + c["id"]: c["decision"] for c in cands["rows"]}
    check("후보 판정값 = JSON-LD 원문", dec == shown, f"{Counter(dec.values())}")
    check("CONFIRMED 후보 0건", "CONFIRMED" not in shown.values(), "")
    mc = {r["candidate_id"]: r for r in csv.DictReader(open(ROOT / "data/contract/match_candidates.csv", encoding="utf-8-sig"))}
    dist_ok = all(str(mc[c["identifier"]]["distance_m"]) == str(c["distanceM"]) for c in cands["rows"])
    check("후보 거리 = 계약 표 distance_m(재계산 안 함)", dist_ok, "")
    galbi = [c for c in cands["rows"] if c["left"]["sourceId"] == "2568281"]
    check("대표 후보 갈비스토리 2.2m UNDECIDED", len(galbi) == 1 and galbi[0]["distanceM"] == "2.2" and galbi[0]["decision"] == "UNDECIDED"
          and galbi[0]["right"]["crs"] == "assumed_wgs84_unverified", "")

    # 4. 매트릭스: 설계 축 분모·분자
    import openpyxl
    wb = openpyxl.load_workbook(ROOT / "docs/data_design/GDT_매핑어휘표.xlsx", read_only=True, data_only=True)
    rows = [r for r in list(wb["매핑어휘표"].iter_rows(values_only=True))[1:] if r[16] and r[16] != "DS_URI"]
    rv = Counter(r[16] for r in rows)
    mrows = [r for r in matrix["rows"] if not r["isTitle"] and not r["outOfWorkbook"]]
    check("어휘표 컬럼 행 79 = 매트릭스 행", len(rows) == len(mrows) == 79, f"{len(rows)}")
    check("검토상황 분포 동일", rv == Counter(r["review"] for r in mrows), json.dumps(dict(rv), ensure_ascii=False))
    checked = [r for r in mrows if r["measured"]["check"] and r["measured"]["check"]["n"]]
    check("대조 연결 행 + 미검증 행 = 79", len(checked) + (79 - len(checked)) == 79 and 0 < len(checked) < 79, f"대조 {len(checked)} · 미검증 {79 - len(checked)}")

    # 5. 계보: 대표 사례 3+1건을 원천 파일에서 직접 다시 읽어 대조
    shards = load_shards()
    specs = meta["lineageSpecs"]
    jl = json.loads((ROOT / "data/entities.json").read_text(encoding="utf-8"))
    G = {n["@id"]: n for n in jl["@graph"]}

    def lane(pid, spec_id):
        for l in shards[pid]["lineage"]:
            if specs[l[0]]["id"] == spec_id:
                return l
        return None
    raw_fs = {r["BSN_LCNS_LEDG_NO"]: r for r in csv.DictReader(open(ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv", encoding="utf-8-sig"))}
    fs_id = "2010001002181158"
    r = raw_fs[fs_id]
    pid = "/kogdt/place/foodservice/" + fs_id
    rid = "/kogdt/source/foodservice/" + fs_id
    l = lane(pid, "foodservice.name")
    check("사례1 Foodservice 갈비스토리 BSSH_NM→schema:name", l and l[2] == r["BSSH_NM"] and l[7] == G[pid]["name"] and l[11] == "PASS", f"{r['BSSH_NM']} → {G[pid]['name']}")
    l = lane(pid, "foodservice.address")
    check("사례1 LOCP_ADDR→schema:address", l and l[2] == r["LOCP_ADDR"] and l[7] == G[G[pid]["address"]]["name"]
          and G[G[pid]["address"]]["@type"] == "schema:PostalAddress", f"{r['LOCP_ADDR']} (2026-12-04: 주소는 PostalAddress 노드의 schema:name)")
    l = lane(pid, "foodservice.licenseDate")
    exp = f"{r['PRMS_DT'][:4]}-{r['PRMS_DT'][4:6]}-{r['PRMS_DT'][6:8]}"
    check("사례1 PRMS_DT→kogdt:licenseDate", l and l[2] == r["PRMS_DT"] and l[7] == G[rid]["licenseDate"] == exp and l[8] == "R", f"{r['PRMS_DT']} → {G[rid]['licenseDate']}")
    items = json.loads((ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json").read_text(encoding="utf-8"))["items"]
    it = next(x for x in items if x["contentid"] == "2568281")
    pid2 = "/kogdt/place/tourapi/2568281"
    l = lane(pid2, "tourapi.name")
    check("사례2 TourAPI 갈비스토리 title→schema:name", l and l[2] == it["title"] and l[7] == G[pid2]["name"], it["title"])
    l = lane(pid2, "accessibility.name")
    check("사례2 같은 contentid 무장애 레코드 계보 포함", l is not None and l[12] == "/kogdt/source/accessibility/2568281", "")
    pet = json.loads((ROOT / "data/raw/tourapi/pet/pet_tour_gunsan_raw.json").read_text(encoding="utf-8"))["items"]
    pr = next(x for x in pet if x["contentid"] == "2605528")["raw"]
    pid3 = "/kogdt/place/tourapi/2605528"
    l = lane(pid3, "pettour.description")
    expd = "\n".join(x for x in (pr["acmpyPsblCpam"], pr["acmpyNeedMtr"], pr["etcAcmpyInfo"]) if x)
    check("사례3 경암동 철길마을 반려동물 안내 → schema:description", l and l[2] == expd and l[7] == G["/kogdt/source/pettour/2605528"]["schema:description"]["@value"], "")
    park = {r_["parking_id"]: r_ for r_ in csv.DictReader(open(ROOT / "data/normalized/parking_gunsan_normalized.csv", encoding="utf-8-sig"))}
    pid4 = "/kogdt/place/parking/PARK-0040"
    l = lane(pid4, "parking.capacity")
    cap = G[pid4 + "/property/capacity"]["schema:value"]
    check("사례4 주차장 PARK-0040 주차구획수 → PropertyValue", l and l[2] == park["PARK-0040"]["주차구획수"] and l[7] == (cap["@value"] if isinstance(cap, dict) else cap), park["PARK-0040"]["주차구획수"])
    totals = Counter()
    for v in meta["lineageTotals"].values():
        totals.update(v)
    lane_count = sum(len(v["lineage"]) for v in shards.values())
    check("계보 판정 합계 = 샤드의 계보 줄 수", sum(totals.values()) == lane_count, f"{lane_count:,} 줄 · {dict(totals)}")

    # 6. 개인정보·절대경로 노출 검사
    bad = []
    user = re.escape(os.environ.get("USERNAME") or os.environ.get("USER") or Path.home().name)  # 실행한 계정명(소스에 적지 않음)
    patterns = [r"[A-Za-z]:\\\\", r"C:/Users", user,r"\"PRSDNT_NM\"\s*:\s*\"[^\"]+\"", r"\"TELNO\"\s*:\s*\"[^\"]+\"", r"serviceKey", r"apikey"]  # 값이 있는 대표자명·전화만 실패
    files = list(ASSETS.rglob("*.js")) + list(ASSETS.rglob("*.css")) + [ROOT / "docs/data_design/GDT_매핑_보기.html"]
    for p in files:
        t = p.read_text(encoding="utf-8")
        for pat in patterns:
            if re.search(pat, t, re.I):
                bad.append(f"{p.name}:{pat}")
    check("화면 파일에 절대경로·사용자명·대표자명·API 키 없음", not bad, ", ".join(bad[:10]))
    prov = (HERE.parent / "DATA_PROVENANCE.json").read_text(encoding="utf-8")
    check("DATA_PROVENANCE.json에 절대경로 없음", not re.search(r"[A-Za-z]:\\\\|C:/Users|" + user, prov), "")

    out = {"ranAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": round(time.time() - t0, 1),
           "pass": sum(r["result"] == "PASS" for r in results), "fail": sum(r["result"] == "FAIL" for r in results), "results": results}
    (RES / "data_consistency.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n합계 PASS {out['pass']} · FAIL {out['fail']} · {out['seconds']}s")
    return 1 if out["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
