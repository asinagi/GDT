"""GDT 시각화 재설계(2026-12-04) — 장면별 파생 데이터 생성기.

입력은 읽기만 한다. 출력:
  reports/gdt-visualization-redesign-2026-12-04/viewer/data/*.js        (뷰어가 읽는 묶음)
  reports/gdt-visualization-redesign-2026-12-04/viewer/data/places/*.js (장소별 B·C 장면 데이터, 선택할 때만 로드)
  reports/gdt-visualization-redesign-2026-12-04/data/derived/*.csv|json (차트별 파생 표 — 사람이 열어 보는 근거)
  reports/gdt-visualization-redesign-2026-12-04/data/PROVENANCE.json    (입력·출력 경로, SHA-256, 생성 시각, 명령)

계보 대조(원천→정제→계약→JSON-LD 값 비교)는 2026-12-03 빌더
reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py를 그대로 불러(엔진 자체는 2026-12-04에 새 그래프 구조에 맞춰 고쳤다)
출력 위치만 data/_engine/으로 바꿔 실행한 결과를 쓴다. 그 밖의 지표(연결 공백, 관계 확실성,
후보 비교, 매핑 예외, 제외 흐름)는 이 파일이 원천 파일에서 직접 계산한다.

실행(저장소 루트):
  py -3.12 -I -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py [--keep-engine]
"""
import csv
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent
ROOT = OUTDIR.parents[1]
VIEW = OUTDIR / "viewer" / "data"
DER = HERE / "derived"
ENGINE_DIR = HERE / "_engine"
ENGINE_SRC = ROOT / "reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py"
KST = timezone(timedelta(hours=9))
N_SHARDS = 64
SCHEMA = "gdtr-1"

EXTRA_INPUTS = {  # 이 생성기가 직접 읽는 추가 입력(엔진 입력 외)
    "detail_targets": "data/review/detail_collection_targets.csv",
    "pet_queried": "data/normalized/tourapi_gunsan_pet_normalized.json",
    "fs_excluded": "data/review/foodservice_excluded.csv",
    "k1_recheck": "data/review/place_match_k1_recheck.csv",
    "midterm_facts": "docs/presentations/midterm_2026/captures/facts_check.md",
}
SRC_LABEL = {"tourapi": "TourAPI", "accessibility": "무장애(Accessibility)", "pettour": "반려동물(PetTour)",
             "foodservice": "식품접객업(Foodservice)", "parking": "공영주차장(Parking)", "barrierfree": "무장애 음식점(보조)"}
SRC_SHORT = {"tourapi": "TourAPI", "accessibility": "무장애", "pettour": "반려동물", "foodservice": "식품접객업",
             "parking": "주차장", "barrierfree": "무장애음식점(보조)"}
WB_DS = {"TourAPI": "tourapi", "Accessibility": "accessibility", "PetTour": "pettour", "Foodservice": "foodservice",
         "Parking": "parking", "BarrierFree": "barrierfree", "Beopjeongdong": "beopjeongdong", "Catalog": "catalog"}


def log(*a):
    print(datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rd(rel):
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_js(p: Path):
    t = p.read_text(encoding="utf-8")
    return json.loads(t[t.index("=") + 1:].rstrip().rstrip(";"))


def write_js(rel, var, data):
    p = VIEW / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("window." + var + "=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def write_csv(name, rows, fields):
    with open(DER / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_json(name, data):
    (DER / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def tail(s):
    return str(s).rsplit("/", 1)[-1]


def pct(a, b, d=1):
    return round(100 * a / b, d) if b else 0.0


# ───────────────────────── 1. 계보 엔진 실행 ─────────────────────────
def run_engine():
    spec = importlib.util.spec_from_file_location("gdtv_engine", ENGINE_SRC)
    eng = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(eng)
    eng.OUT = ENGINE_DIR          # 출력 위치만 바꾼다(엔진 파일은 수정하지 않음)
    eng.REPORT_DIR = ENGINE_DIR
    if ENGINE_DIR.exists():
        shutil.rmtree(ENGINE_DIR)
    eng.main()
    return eng


def main():
    t0 = time.time()
    keep_engine = "--keep-engine" in sys.argv
    for d in (VIEW, DER):
        d.mkdir(parents=True, exist_ok=True)
    if (VIEW / "places").exists():
        shutil.rmtree(VIEW / "places")
    (VIEW / "places").mkdir(parents=True)

    log("① 계보 엔진(2026-12-03 빌더, 수정 없음) 실행 → data/_engine/")
    eng = run_engine()
    E = {n: load_js(ENGINE_DIR / n) for n in ("meta.js", "index.js", "matrix.js", "candidates.js")}
    meta_e, idx_e, mx_e, cand_e = E["meta.js"], E["index.js"], E["matrix.js"], E["candidates.js"]
    shards_e = {}
    for p in sorted((ENGINE_DIR / "shards").glob("s*.js")):
        t = p.read_text(encoding="utf-8")
        shards_e.update(json.loads(t[t.index(",") + 1:t.rindex(")")]))
    engine_prov = json.loads((ENGINE_DIR / "DATA_PROVENANCE.json").read_text(encoding="utf-8"))

    log("② JSON-LD·계약·정제·검토 파일 읽기")
    doc = json.loads((ROOT / "data/entities.json").read_text(encoding="utf-8"))
    ctx = eng.Ctx(doc["@context"])
    G = {n["@id"]: n for n in doc["@graph"]}
    places = [n for n in doc["@graph"] if "Place" in eng.types_of(n)]
    place_ids = {n["@id"] for n in places}

    def label_of(iri):
        n = G.get(iri)
        if not n:
            return tail(iri)
        v = n.get("prefLabel") or n.get("skos:prefLabel") or n.get("name") or n.get("schema:name")
        return eng.lit(v) if v else (n.get("notation") or tail(iri))

    def cat_iri(p):
        return eng.ref(p.get("category"))   # 분류 개념 노드의 @id(예: kogdt:food) 그대로

    # 계약 표
    links = rd("data/contract/place_source_links.csv")
    link_rows = defaultdict(list)          # place_id → [(행번호, row)]
    for i, r in enumerate(links, 1):
        link_rows[r["place_id"]].append((i, r))
    places_csv = rd("data/contract/places.csv")
    pid_of_iri = {r["place_iri"].replace("{BASE}", "/kogdt"): r["place_id"] for r in places_csv}
    places_row = {r["place_id"]: (i, r) for i, r in enumerate(places_csv, 1)}
    sample_ids = set(meta_e["scopes"]["sample"]["ids"])
    idx_cols = idx_e["cols"]
    INDEX = {r[0]: dict(zip(idx_cols, r)) for r in idx_e["rows"]}

    # 조건 판정
    conds_by_place = defaultdict(list)
    for n in doc["@graph"]:
        if n.get("@type") == "ConditionAssertion":
            pid = n["@id"].split("/condition/")[0]
            conds_by_place[pid].append((tail(n["conditionType"]), tail(n["conditionStatus"]), tail(n["reasonCode"]), n["@id"]))

    # ───────────────────────── 장면 A: 연결 공백 ─────────────────────────
    log("③ 장면 A — 연결 공백·보완 정보 상태")
    tour_places = sorted([p for p in places if p["@id"].startswith("/kogdt/place/tourapi/")], key=lambda p: p["@id"])
    pet_queried = {str(x.get("contentid") or x.get("source_id")) for x in
                   json.loads((ROOT / EXTRA_INPUTS["pet_queried"]).read_text(encoding="utf-8"))}
    targets = rd(EXTRA_INPUTS["detail_targets"])
    tgt_pet = {r["content_id"] for r in targets if r["dataset"] == "PetTour"}
    tgt_acc = {r["content_id"] for r in targets if r["dataset"] == "Accessibility"}
    acc_clean = {r["content_id"]: r for r in rd("data/clean/accessibility.csv")}
    pet_clean = {r["content_id"]: r for r in rd("data/clean/pet_tour.csv")}
    tour_clean = {r["content_id"]: r for r in rd("data/clean/tour_spots.csv")}
    shared_links = [r for r in links if r["link_basis"] == "SHARED_CONTENT_ID"]

    A_rows, anomalies = [], []
    for p in tour_places:
        pid, cid = p["@id"], tail(p["@id"])
        recs = [eng.ref(x) for x in eng.as_list(p.get("hasSourceRecord"))]
        has_acc = any("/source/accessibility/" in r for r in recs)
        has_pet = any("/source/pettour/" in r for r in recs)
        combo = {(False, False): "none", (False, True): "pet", (True, False): "acc", (True, True): "both"}[(has_acc, has_pet)]
        cs = conds_by_place.get(pid, [])
        acc_st = [s for (t, s, _, _) in cs if t.startswith("ACCESSIBILITY.")]
        acc_text_items = sorted(t.split(".", 1)[1] for (t, s, _, _) in cs if t.startswith("ACCESSIBILITY.") and s in ("INDETERMINATE", "MET"))
        if not has_acc:
            acc_state = "absent"
            if acc_st:
                anomalies.append(f"{pid}: 무장애 레코드 없는데 무장애 조건 {len(acc_st)}건")
        elif acc_st and all(s == "NOT_COLLECTED" for s in acc_st):
            acc_state = "not_collected"
        elif "MET" in acc_st:
            acc_state = "met"
        elif "INDETERMINATE" in acc_st:
            acc_state = "text"
        else:
            acc_state = "fetched_empty"
        pet_c = [s for (t, s, _, _) in cs if t == "PET_ACCOMPANY"]
        if not has_pet:
            pet_state = "not_queried" if cid not in pet_queried else "queried_absent"
        elif pet_c == ["MET"]:
            pet_state = "allowed"
        elif pet_c == ["NO_INFORMATION"]:
            pet_state = "no_data"
        else:
            pet_state = "other"
            anomalies.append(f"{pid}: 반려 조건 {pet_c}")
        tc = tour_clean.get(cid, {})
        A_rows.append({
            "id": pid, "contentid": cid, "name": eng.lit(p.get("name")),
            "type": label_of(cat_iri(p)), "contenttypeid": tc.get("contenttypeid", ""),
            "combo": combo, "acc": acc_state, "pet": pet_state, "accTextItems": len(acc_text_items),
            "accItems": ";".join(acc_text_items),
            "accDetailStatus": acc_clean.get(cid, {}).get("detail_status", ""),
            "petDataStatus": pet_clean.get(cid, {}).get("pet_data_status", ""),
            "inPetTargets": cid in tgt_pet, "inAccTargets": cid in tgt_acc,
        })
    nT = len(A_rows)
    combo_n = Counter(r["combo"] for r in A_rows)
    acc_n = Counter(r["acc"] for r in A_rows)
    pet_n = Counter(r["pet"] for r in A_rows)
    # 교차 확인: 계약 표의 SHARED_CONTENT_ID 행과 JSON-LD hasSourceRecord가 같은 집합인지
    shared_by_src = defaultdict(set)
    for r in shared_links:
        shared_by_src[r["source_record_key"].split(":")[0]].add(r["place_id"])
    acc_places_contract = {pid_of_iri.get(r["id"]) for r in A_rows if r["combo"] in ("acc", "both")}
    pet_places_contract = {pid_of_iri.get(r["id"]) for r in A_rows if r["combo"] in ("pet", "both")}
    A_checks = [
        ["조합 4개 합 = TourAPI 장소 수", sum(combo_n.values()) == nT, f"{dict(combo_n)} 합 {sum(combo_n.values())} / {nT}"],
        ["무장애 연결 장소 = 계약 SHARED_CONTENT_ID(accessibility)", acc_places_contract == shared_by_src["accessibility"],
         f"JSON-LD {len(acc_places_contract)} · 계약 {len(shared_by_src['accessibility'])}"],
        ["반려 연결 장소 = 계약 SHARED_CONTENT_ID(pettour)", pet_places_contract == shared_by_src["pettour"],
         f"JSON-LD {len(pet_places_contract)} · 계약 {len(shared_by_src['pettour'])}"],
        ["반려 미조회 = detail_collection_targets.csv PetTour 행", {r["contentid"] for r in A_rows if r["pet"] == "not_queried"} == tgt_pet,
         f"{pet_n['not_queried']} · 대상 파일 {len(tgt_pet)}"],
        ["무장애 상세 미수집 = detail_collection_targets.csv Accessibility 행", {r["contentid"] for r in A_rows if r["acc"] == "not_collected"} == tgt_acc,
         f"{acc_n['not_collected']} · 대상 파일 {len(tgt_acc)}"],
        ["무장애 상세 수집(fetched) = 조건 판정에 NOT_COLLECTED 없는 무장애 장소",
         {r["contentid"] for r in A_rows if r["acc"] in ("fetched_empty", "text", "met")} == {k for k, v in acc_clean.items() if v["detail_status"] == "fetched"},
         f"{acc_n['fetched_empty'] + acc_n['text'] + acc_n['met']} · 정제본 fetched {sum(v['detail_status'] == 'fetched' for v in acc_clean.values())}"],
        ["반려 동반 가능(MET) = 정제본 pet_data_status AVAILABLE", {r["contentid"] for r in A_rows if r["pet"] == "allowed"} == {k for k, v in pet_clean.items() if v["pet_data_status"] == "AVAILABLE"},
         f"{pet_n['allowed']} · 정제본 AVAILABLE {sum(v['pet_data_status'] == 'AVAILABLE' for v in pet_clean.values())}"],
        ["원천 레코드 연결 186건 → 장소 수", len(shared_links) == 186, f"SHARED_CONTENT_ID 행 {len(shared_links)} → 장소 {len({r['place_id'] for r in shared_links})}"],
        ["이상 사례 없음", not anomalies, "; ".join(anomalies[:5])],
    ]
    by_type = defaultdict(Counter)
    for r in A_rows:
        by_type[r["type"]][r["combo"]] += 1
    type_rows = sorted(([t, sum(c.values()), c["none"], c["pet"], c["acc"], c["both"]] for t, c in by_type.items()),
                       key=lambda x: (-x[2] / x[1], -x[1]))
    n_linked = nT - combo_n["none"]
    places_with_shared = len({r["place_id"] for r in shared_links})
    sceneA = {
        "question": "어느 관광지에 무장애·반려동물 보완 정보가 있으며, 어디가 비어 있는가?",
        "denominator": {"n": nT, "label": "TourAPI 장소(Place, /kogdt/place/tourapi/*)", "scope": "full"},
        "headline": {
            "noneN": combo_n["none"], "nonePct": pct(combo_n["none"], nT), "bothN": combo_n["both"],
            "linkedN": n_linked, "petAllowed": pet_n["allowed"], "accText": acc_n["text"], "accMet": acc_n["met"],
            "petNotQueried": pet_n["not_queried"], "accNotCollected": acc_n["not_collected"],
        },
        "rows": [
            {"key": "combo", "label": "연결 조합", "sub": "같은 contentid로 연결된 보완 원천",
             "segs": [["none", "연결 없음", combo_n["none"]], ["pet", "반려동물만", combo_n["pet"]],
                      ["acc", "무장애만", combo_n["acc"]], ["both", "둘 다", combo_n["both"]]]},
            {"key": "acc", "label": "무장애 정보", "sub": "연결 → 상세 수집 → 내용",
             "segs": [["absent", "무장애 목록에 없음", acc_n["absent"]], ["not_collected", "목록에 있음 · 상세 미수집", acc_n["not_collected"]],
                      ["fetched_empty", "상세 수집 · 항목 모두 빈 값", acc_n["fetched_empty"]], ["text", "상세에 서술 있음(판정 불가)", acc_n["text"]],
                      ["met", "충족 명시", acc_n["met"]]]},
            {"key": "pet", "label": "반려동물 정보", "sub": "조회 → 응답 → 내용",
             "segs": [["not_queried", "조회하지 않음", pet_n["not_queried"]], ["queried_absent", "조회 · 응답 없음", pet_n["queried_absent"]],
                      ["no_data", "조회 · 동반 정보 없음", pet_n["no_data"]], ["allowed", "동반 가능 명시", pet_n["allowed"]]]},
        ],
        "segMeaning": {
            "none": "같은 contentid의 무장애·반려동물 원천 레코드가 하나도 없다(이름·좌표 후보는 세지 않음)",
            "pet": "반려동물(PetTour) 레코드만 같은 contentid로 연결", "acc": "무장애(Accessibility) 레코드만 같은 contentid로 연결",
            "both": "두 보완 원천이 모두 같은 contentid로 연결",
            "absent": "KorWithService2 전국 무장애 목록(data/raw/accessibility/accessibility_list.json)에 이 contentid가 없다 — 원천에 없는 공백",
            "not_collected": "무장애 목록에는 있으나 상세(detailWithTour2)를 받지 않았다 — 조건 판정 28항목 모두 NOT_COLLECTED. 수집 공백",
            "fetched_empty": "상세를 받았지만 28개 항목이 모두 비어 있다 — 조건 판정 NO_INFORMATION",
            "text": "상세에 서술 문구가 있으나 충족 여부로 판정할 수 없다 — 조건 판정 INDETERMINATE(ACC_TEXT_PRESENT)",
            "met": "어느 항목이든 충족(MET)으로 판정",
            "not_queried": "반려동물 상세(detailPetTour2)를 조회한 적이 없다 — 데이터가 없는 것이 아니라 미수집. data/review/detail_collection_targets.csv",
            "queried_absent": "조회했으나 레코드가 만들어지지 않음",
            "no_data": "조회했으나 동반 정보가 비어 있다 — PET_ACCOMPANY NO_INFORMATION(PET_NO_DATA)",
            "allowed": "동반 가능이 명시됨 — PET_ACCOMPANY MET(PET_EXPLICIT_ALLOWED)",
        },
        "gapKind": {"none": "link", "absent": "source", "not_collected": "collect", "not_queried": "collect", "queried_absent": "source",
                    "fetched_empty": "empty", "no_data": "empty", "text": "text", "met": "met", "allowed": "met",
                    "pet": "link1", "acc": "link1", "both": "link2"},
        "byType": {"cols": ["type", "n", "none", "pet", "acc", "both"], "rows": type_rows},
        "linkNote": {"records": len(shared_links), "acc": len([r for r in shared_links if r["source_record_key"].startswith("accessibility:")]),
                     "pet": len([r for r in shared_links if r["source_record_key"].startswith("pettour:")]),
                     "places": places_with_shared, "both": combo_n["both"]},
        "places": {"cols": ["id", "name", "type", "combo", "acc", "pet", "accTextItems"],
                   "rows": [[r["id"], r["name"], r["type"], r["combo"], r["acc"], r["pet"], r["accTextItems"]] for r in A_rows]},
        "checks": A_checks,
        "sources": ["data/entities.json (hasSourceRecord · ConditionAssertion)", "data/contract/place_source_links.csv (link_basis=SHARED_CONTENT_ID)",
                    "data/review/detail_collection_targets.csv", "data/normalized/tourapi_gunsan_pet_normalized.json",
                    "data/clean/accessibility.csv (detail_status)", "data/clean/pet_tour.csv (pet_data_status)"],
    }
    for row_ in sceneA["rows"]:
        row_["segs"] = [s_ + [pct(s_[2], nT)] for s_ in row_["segs"]]
    sceneA["byType"]["rows"] = [r_ + [pct(r_[2], r_[1])] for r_ in type_rows]
    sceneA["byType"]["cols"] = sceneA["byType"]["cols"] + ["nonePct"]
    write_csv("sceneA_tourapi_places.csv", A_rows, list(A_rows[0].keys()))
    write_csv("sceneA_segments.csv", [{"row": r["key"], "segment": s[0], "label": s[1], "count": s[2], "pct_of_330": pct(s[2], nT)}
                                      for r in sceneA["rows"] for s in r["segs"]], ["row", "segment", "label", "count", "pct_of_330"])
    write_csv("sceneA_by_type.csv", [dict(zip(sceneA["byType"]["cols"], r)) for r in sceneA["byType"]["rows"]], sceneA["byType"]["cols"])

    # ───────────────────────── 장면 B·C: 장소별 ─────────────────────────
    log("④ 장면 B·C — 장소별 관계(레인)·계보")
    specs_e = meta_e["lineageSpecs"]
    desc_e = meta_e["lineageDesc"]
    spec_wb = {}
    for i, r in enumerate(mx_e["rows"]):
        for sid in ((r.get("measured") or {}).get("check") or {}).get("specs", []):
            spec_wb.setdefault(sid, i)
    k1 = {}
    for r in rd(EXTRA_INPUTS["k1_recheck"]):
        k1[(r["left_id"].removesuffix(".0"), r["right_id"].removesuffix(".0"))] = r
    cand_by_place = defaultdict(list)
    for c in cand_e["rows"]:
        cand_by_place[c["left"]["place"]].append((c, "left"))
        cand_by_place[c["right"]["place"]].append((c, "right"))

    # 표본 JSON-LD 값(장소·레코드 IRI별 술어 → 값) — 다른 스냅샷으로 따로 표시
    import rdflib
    sg = rdflib.Graph()
    sg.parse(ROOT / "docs/data_design/GDT_매핑_JSON-LD_표본.jsonld", format="json-ld")
    sample_vals = defaultdict(lambda: defaultdict(list))
    for s, p_, o in sg:
        if isinstance(s, rdflib.URIRef) and isinstance(o, rdflib.Literal):
            sample_vals[str(s).replace(ctx.base, "/kogdt/")][ctx.curie(str(p_))].append(str(o))

    shard_data = defaultdict(dict)
    lin_status_total = Counter()
    for p in places:
        pid = p["@id"]
        src = pid.split("/")[3]
        ix = INDEX.get(pid, {})
        e = shards_e.get(pid, {})
        cpid = pid_of_iri.get(pid)
        # 원천 레코드(확정 연결)
        recs = []
        for (rowno, lr) in link_rows.get(cpid, []):
            skey = lr["source_record_key"]
            rsrc, rsid = skey.split(":", 1)
            riri = f"/kogdt/source/{rsrc}/{rsid}"
            rn = G.get(riri, {})
            recs.append({"iri": riri, "src": rsrc, "srcLabel": SRC_SHORT.get(rsrc, rsrc), "name": eng.lit(rn.get("name")),
                         "dataset": eng.ref(rn.get("dcterms:isPartOf")), "basis": lr["link_basis"], "decision": lr["decision_source"],
                         "status": lr["link_status"], "evidence": lr["evidence"], "linkRow": rowno,
                         "cleanFile": (eng.as_list(rn.get("wasDerivedFrom")) or [""])[0].replace("/kogdt/artifact/", ""),
                         "cleanRowId": rn.get("cleanRowId")})
        recs.sort(key=lambda r: (r["basis"] != "ANCHOR", r["src"]))
        # 분류·행정
        ci = cat_iri(p)
        ai = eng.ref(p.get("inAdminArea"))
        an = G.get(ai, {}) if ai else {}
        crs = tail(eng.ref(p.get("crsStatus")) or "") if p.get("crsStatus") else None
        # 후보
        cands = []
        for c, side in cand_by_place.get(pid, []):
            me, other = (c["left"], c["right"]) if side == "left" else (c["right"], c["left"])
            cands.append({"iri": c["id"], "grade": c["grade"], "decision": c["decision"], "review": c["reviewState"],
                          "basis": c["basis"], "distanceM": c["distanceM"], "nameSim": c["nameSimilarity"], "via": me["record"],
                          "otherRecord": other["record"], "otherPlace": other["place"], "otherName": other["placeName"],
                          "otherSrc": other["src"], "pred": "kogdt:candidateLeft" if side == "left" else "kogdt:candidateRight",
                          "otherPred": "kogdt:candidateRight" if side == "left" else "kogdt:candidateLeft", "inSample": c.get("inSample")})
        # 공간 근접 후보
        sp = e.get("spatial", [])
        sp_out = [s for s in sp if s[1] == "out"]
        sp_in = [s for s in sp if s[1] == "in"]
        conv = lambda s: {"other": s[0], "otherName": INDEX.get(s[0], {}).get("name", ""), "iri": s[2], "dist": s[3],
                          "rank": s[4], "status": s[5], "crs": s[6]}
        spatial = {"total": e.get("spatialTotal", 0), "outN": sum(1 for s in sp if s[1] == "out"), "inN": sum(1 for s in sp if s[1] == "in"),
                   "out": [conv(s) for s in sp_out[:3]], "in": [conv(s) for s in sp_in[:5]]}
        # 조건 판정 묶음
        cs = conds_by_place.get(pid, [])
        cond_groups = defaultdict(list)
        for (t, s, rc, iri) in cs:
            cond_groups[s].append([t, rc])
        # 계보(장면 C)
        lanes = []
        sid = pid.split("/", 4)[4]
        for l in e.get("lineage", []):
            si, raw_row, raw_v, clean_row, clean_v, con_row, con_v, j_v, s1, s2, s3, overall, node, di = l
            # 압축: 노드 IRI는 장소 기준 상대 표기(~ = 이 장소, @src = 같은 ID의 원천 레코드), 값은 앞 단계와 같으면 1
            if node is None:
                pass
            elif node.startswith(pid):
                node = "~" + node[len(pid):]
            elif re.fullmatch(r"/kogdt/source/[a-z]+/" + re.escape(sid) + r"(/.*)?", node):
                node = "@" + node.split("/")[3] + node[len("/kogdt/source/" + node.split("/")[3] + "/" + sid):]
            vals, prev = [], None
            for v in (raw_v, clean_v, con_v, j_v):
                vals.append(1 if (isinstance(v, str) and v == prev) else v)
                if v is not None:
                    prev = v
            lanes.append([si, raw_row, vals[0], clean_row, vals[1], con_row, vals[2], vals[3], s1, s2, s3, overall, node, di])
            lin_status_total[overall] += 1
        nodes_for_c = {pid: p}
        for r in recs:
            if r["iri"] in G:
                nodes_for_c[r["iri"]] = G[r["iri"]]
        smp = None
        if pid in sample_ids:
            smp = {niri: {k: v for k, v in sample_vals.get(niri, {}).items()} for niri in nodes_for_c if niri in sample_vals}
        rel_counts = {"records": len(recs), "recordsShared": sum(1 for r in recs if r["basis"] == "SHARED_CONTENT_ID"),
                      "cands": len(cands), "spatialOut": spatial["outN"], "spatialIn": spatial["inN"], "conds": len(cs),
                      "condMet": len(cond_groups.get("MET", []))}
        rec_name = eng.lit(p.get("name"))
        shard_data[int(hashlib.md5(pid.encode()).hexdigest()[:6], 16) % N_SHARDS][pid] = {
            "p": {"id": pid, "name": rec_name, "src": src, "srcLabel": SRC_SHORT.get(src, src),
                  "cls": [t for t in eng.types_of(p) if t != "Place"], "inSample": pid in sample_ids,
                  "cat": {"iri": ci, "label": label_of(ci) if ci else None},
                  "admin": {"iri": ai, "name": eng.lit(an.get("name")) if an else None, "level": tail(eng.ref(an.get("adminLevel")) or "") if an else None},
                  "crs": crs, "contractRow": places_row.get(cpid, (None,))[0], "placeId": cpid},
            "rec": recs, "cand": cands, "sp": spatial, "cond": dict(cond_groups), "n": rel_counts,
            "lin": lanes, "json": nodes_for_c, "sample": smp,
        }
    for k, d in shard_data.items():
        (VIEW / "places" / f"p{k:02d}.js").write_text(
            "GDTR_PLACES(" + str(k) + "," + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ");\n", encoding="utf-8")

    # 검색 색인(장면 공통 선택)
    index_rows = []
    for p in sorted(places, key=lambda x: x["@id"]):
        pid = p["@id"]
        ix = INDEX.get(pid, {})
        index_rows.append([pid, ix.get("name") or eng.lit(p.get("name")), pid.split("/")[3], ix.get("catLabel", ""),
                           1 if pid in sample_ids else 0, int(hashlib.md5(pid.encode()).hexdigest()[:6], 16) % N_SHARDS,
                           ix.get("nCand", 0)])

    # 장면 B 전체 수치(분모가 다른 수치를 섞지 않도록 따로 둔다)
    full = meta_e["scopes"]["full"]
    sameas = sum(1 for n in doc["@graph"] for k in n if k in ("owl:sameAs", "sameAs"))
    sceneB = {
        "question": "이 장소는 무엇과, 어떤 확실성으로 연결되는가?",
        "global": [
            {"key": "shared", "label": "다른 데이터셋 원천 레코드와의 확정 연결", "value": len(shared_links), "unit": "건(원천 레코드)",
             "note": f"같은 contentid(ID 규칙) · 무장애 {sceneA['linkNote']['acc']} + 반려 {sceneA['linkNote']['pet']} → 장소 {places_with_shared}곳",
             "style": "confirmed"},
            {"key": "identity", "label": "서로 다른 Place 간 확정 동일성", "value": sameas, "unit": "건", "note": "owl:sameAs 0 · 병합 0 · 장소→장소 직접 술어 " + str(full.get("directPlaceToPlace", 0)),
             "style": "zero"},
            {"key": "cand", "label": "동일 장소 후보(미결정)", "value": len(cand_e["rows"]), "unit": "쌍",
             "note": f"모두 UNDECIDED · 사람 검토 {cand_e.get('reviewsRows', 0)}건", "style": "candidate"},
            {"key": "spatial", "label": "근접 주차 후보", "value": sum(1 for n in doc["@graph"] if n.get("@type") == "SpatialRelation"), "unit": "건",
             "note": "반경 300m 직선거리 후보 · 이용 가능 여부 미확인 · 전부 좌표계 미검증(crs_unverified)", "style": "spatial"},
        ],
        "lanes": [
            {"key": "ref", "label": "분류·행정구역 참조", "note": "공통 허브 — 같은 허브를 가리켜도 장소끼리 연결된 것이 아님"},
            {"key": "place", "label": "장소", "note": "kogdt:Place"},
            {"key": "rec", "label": "원천 레코드", "note": "kogdt:hasSourceRecord — 확정(ID 규칙)"},
            {"key": "cand", "label": "후보", "note": "동일성 후보(MatchCandidate) · 근접 후보(SpatialRelation)"},
            {"key": "far", "label": "2단계(펼친 경우)", "note": "후보 반대편의 원천 레코드·장소"},
        ],
        "relStyle": {
            "confirmed": {"label": "확정 원천 연결", "pred": "kogdt:hasSourceRecord"},
            "ref": {"label": "분류·행정 참조", "pred": "kogdt:category · kogdt:inAdminArea"},
            "identity": {"label": "동일 장소 후보(미결정)", "pred": "kogdt:candidateLeft/Right"},
            "spatial": {"label": "근접 후보", "pred": "kogdt:relationSubject/Object"},
            "condition": {"label": "조건 판정", "pred": "kogdt:hasCondition"},
        },
    }
    write_json("sceneB_global.json", sceneB)

    # 장면 C 계보 명세표
    spec_table = []
    for s in specs_e:
        wi = spec_wb.get(s["id"])
        wr = mx_e["rows"][wi] if wi is not None else None
        rk = s["raw"][0] if s.get("raw") else None
        spec_table.append({
            "id": s["id"], "src": s["src"], "label": s["label"], "node": s["node"], "term": s["term"],
            "rawFile": meta_e["rawFiles"].get(rk) if rk else None, "rawCol": s["raw"][1] if s.get("raw") else None,
            "rawKey": meta_e["rawKeyCol"].get(rk) if rk else None, "rawRef": meta_e["rawRefKind"].get(rk) if rk else None,
            "rawNote": (s.get("raw_note") or "") or meta_e["rawNotes"].get(rk, "") if rk else "",
            "cleanFile": meta_e["cleanFiles"].get(s["src"]), "cleanCol": s.get("clean"),
            "contract": s.get("contract"), "rules": s.get("rules"), "code": s.get("code"),
            "wb": None if not wr else {"xlsxRow": wr["xlsxRow"], "ds": wr["ds"], "raw": wr["raw"], "terms": wr["terms"], "range": wr["range"],
                                       "review": wr["review"], "wbGraph": wr["wbGraph"], "rule": wr["rule"], "out": wr["outOfWorkbook"], "row": wi},
            "totals": meta_e["lineageTotals"].get(s["id"], {}),
        })
    write_csv("sceneC_lineage_specs.csv", [{**{k: v for k, v in s.items() if k not in ("wb", "rules", "totals", "contract")},
                                            "wb_xlsx_row": (s["wb"] or {}).get("xlsxRow"), "wb_review": (s["wb"] or {}).get("review"),
                                            "totals": json.dumps(s["totals"], ensure_ascii=False)} for s in spec_table],
              ["id", "src", "label", "node", "term", "rawFile", "rawCol", "rawKey", "cleanFile", "cleanCol", "code", "wb_xlsx_row", "wb_review", "totals"])

    # ───────────────────────── 장면 D-1: 후보 비교 ─────────────────────────
    log("⑤ 장면 D-1 — 동일 장소 후보 비교")
    LEVEL_KO = {"dong": "읍면동", "sigungu": "시군구", "sido": "시도", "": "없음", None: "없음"}
    ADDR_KO = {"road": "도로명", "jibun": "지번", "sigungu_only": "시군구만", "": "?"}
    D1 = []
    for c in cand_e["rows"]:
        L, R = c["left"], c["right"]
        k1r = k1.get((L["sourceId"], R["sourceId"])) or {}
        crs_ok = L["crs"] == "declared_wgs84" and R["crs"] == "declared_wgs84"
        rows = []

        def row(key, label, lv, rv, rel, why):
            rows.append({"key": key, "label": label, "l": lv, "r": rv, "rel": rel, "why": why})
        row("name", "이름(비교 키)", L["nameKey"], R["nameKey"], "same" if L["nameKey"] == R["nameKey"] else "diff",
            f"이름 유사도 {c['nameSimilarity']} (원천 산출)")
        row("id", "원천 식별자", f"{L['dataset']} contentid {L['sourceId']}", f"{R['dataset']} 인허가 관리번호 {R['sourceId']}", "na",
            "서로 다른 식별 체계 — 공유 키가 없어 ID로 같은 곳임을 입증할 수 없음")
        row("category", "분류", L["category"], R["category"], "same" if L["category"] == R["category"] else "diff",
            f"원천 분류: {L['categorySource']} / {R['categorySource']}")
        l_prec, r_prec = ADDR_KO.get(L["addrType"], L["addrType"]), ADDR_KO.get(R["addrType"], R["addrType"])
        addr_na = "sigungu_only" in (L["addrType"], R["addrType"])
        row("address", "주소", L["addr"], R["addr"], "na" if addr_na else ("same" if L["addr"] == R["addr"] else "diff"),
            f"정밀도 {l_prec} / {r_prec}" + (" — 한쪽이 시군구 수준이라 주소로 대조 불가" if addr_na else ""))
        lvl_na = "sigungu" in (L["areaLevel"], R["areaLevel"])
        same_sgg = (L["areaCode"] or "")[:5] == (R["areaCode"] or "")[:5]
        row("admin", "법정동 코드", f"{L['areaCode']} ({LEVEL_KO.get(L['areaLevel'], L['areaLevel'])})", f"{R['areaCode']} ({LEVEL_KO.get(R['areaLevel'], R['areaLevel'])})",
            "na" if lvl_na else ("same" if L["areaCode"] == R["areaCode"] else "diff"),
            ("시군구까지만 같음(" + (L["areaCode"] or "")[:5] + ")" if lvl_na and same_sgg else "") +
            (f" · K1 재확인: {k1r.get('k1_agreement')}" if k1r else ""))
        row("distance", "좌표 간 거리", c["distanceM"] + " m", "", "na" if not crs_ok else "same",
            ("원천 산출값(재계산 안 함) — 좌표계 미검증 레코드가 있어 추정치" if not crs_ok else "원천 산출값(재계산 안 함)"))
        row("crs", "좌표계 상태", L["crs"], R["crs"], "same" if crs_ok else "na",
            "둘 다 WGS84 선언" if crs_ok else "한쪽 이상이 WGS84로 가정됐을 뿐 검증되지 않음")
        row("license", "인허가일", L.get("licenseDate") or "(없음)", R.get("licenseDate") or "(없음)",
            "na" if not (L.get("licenseDate") and R.get("licenseDate")) else ("same" if L["licenseDate"] == R["licenseDate"] else "diff"),
            "한쪽 원천에만 있는 항목")
        row("review", "사람 검토", c["reviewState"], "", "na", f"match_reviews.csv 기록 {cand_e.get('reviewsRows', 0)}건")
        # 핵심 차이 3개(우선순위 규칙: 화면 규칙이며 데이터가 아님)
        prio = ["address", "crs", "admin", "id", "category", "name", "license"]
        key_rows = [r for k in prio for r in rows if r["key"] == k and r["rel"] in ("na", "diff")][:3]
        EVID = {"address": "Foodservice 상세 주소(도로명·지번) 확보 후 주소 대조",
                "crs": "좌표계(EPSG) 확인 후 거리 다시 산출",
                "admin": "읍면동 수준 법정동 코드로 비교",
                "id": "사업자등록번호·인허가번호 등 공유 식별자 대조",
                "category": "분류 차이가 업종 변경인지 확인",
                "name": "상호 변경·동명 업소 여부 확인",
                "license": "인허가 대장과 관광정보 등록일 대조"}
        needed = [EVID[r["key"]] for r in key_rows] + ["사람 검토 기록(match_reviews.csv)에 판정·근거 남기기"]
        D1.append({"id": c["id"], "identifier": c["identifier"], "grade": c["grade"], "decision": c["decision"],
                   "decisionSource": c["decisionSource"], "review": c["reviewState"], "basis": c["basis"], "ambiguous": c["ambiguous"],
                   "distanceM": c["distanceM"], "nameSim": c["nameSimilarity"], "inSample": c.get("inSample"),
                   "left": {k: L.get(k) for k in ("record", "dataset", "src", "sourceId", "place", "placeName", "rawFile", "rawRow", "rawName", "cleanFile")},
                   "right": {k: R.get(k) for k in ("record", "dataset", "src", "sourceId", "place", "placeName", "rawFile", "rawRow", "rawName", "cleanFile")},
                   "rows": rows, "keyDiffs": [r["key"] for r in key_rows], "needed": needed, "jsonld": c["jsonld"],
                   "contractRow": c["contractRow"], "legacy": c.get("legacy"), "k1": {k: k1r.get(k) for k in ("k1_agreement", "status", "distance_confidence")} if k1r else None})
    D1.sort(key=lambda x: ({"HIGH": 0, "MEDIUM": 1}.get(x["grade"], 2), float(x["distanceM"] or 0)))
    d1_sum = {"n": len(D1), "decision": dict(Counter(x["decision"] for x in D1)), "grade": dict(Counter(x["grade"] for x in D1)),
              "review": dict(Counter(x["review"] for x in D1)), "crsUnverified": sum(1 for x in D1 if any(r["key"] == "crs" and r["rel"] == "na" for r in x["rows"])),
              "addrNA": sum(1 for x in D1 if any(r["key"] == "address" and r["rel"] == "na" for r in x["rows"])),
              "adminNA": sum(1 for x in D1 if any(r["key"] == "admin" and r["rel"] == "na" for r in x["rows"])),
              "sampleN": sum(1 for x in D1 if x["inSample"])}
    write_csv("sceneD1_candidates.csv", [{"candidate": x["identifier"], "grade": x["grade"], "decision": x["decision"], "review": x["review"],
                                          "distance_m_source": x["distanceM"], "name_similarity": x["nameSim"], "left": x["left"]["record"],
                                          "right": x["right"]["record"], "key_diffs": ";".join(x["keyDiffs"]),
                                          **{f"rel_{r['key']}": r["rel"] for r in x["rows"]}} for x in D1],
              ["candidate", "grade", "decision", "review", "distance_m_source", "name_similarity", "left", "right", "key_diffs"] +
              [f"rel_{r['key']}" for r in D1[0]["rows"]])

    # ───────────────────────── 장면 D-2: 매핑 예외 ─────────────────────────
    log("⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축)")
    # 실제 JSON-LD의 (데이터셋, 술어) → 값 종류 분포
    # 생성 측정 규칙(이 화면): 트리플을 데이터셋에 귀속하는 근거 = (a) 주어 IRI 경로 place/{ds}/·source/{ds}/
    # (b) 행정구역 노드 → beopjeongdong, 데이터셋 노드 → catalog (c) 장소·원천 레코드가 아닌 파생 노드(조건 판정 등)는
    # wasDerivedFrom이 가리키는 원천 레코드의 데이터셋(관계 노드 SpatialRelation·MatchCandidate는 제외) (d) 목적어가 source/{ds}/인 관계 트리플은 그 데이터셋에도 귀속.
    # 2026-12-04 그래프 수정 반영: (e) 주소 노드({장소}/address)의 schema:name은 주소 원문이므로 '이름' 행에 세지 않는다(주소 행은 장소의 schema:address로 센다)
    # (f) 데이터셋 노드의 dcterms:modified(데이터 기준일)는 그 데이터셋에 속한 원천 레코드의 데이터셋에도 귀속한다.
    ds_of_dataset = defaultdict(set)
    for n in doc["@graph"]:
        m0 = re.match(r"^/kogdt/source/([a-z]+)/", n.get("@id", ""))
        if m0 and n.get("dcterms:isPartOf"):
            ds_of_dataset[str(eng.ref(n["dcterms:isPartOf"]))].add(m0.group(1))
    gen_n = defaultdict(Counter)          # ds → 술어·클래스 CURIE → 트리플 수
    actual_dt = defaultdict(Counter)      # (ds, 노드 종류, 술어) → 값 종류
    for n in doc["@graph"]:
        nid = n.get("@id", "")
        tys = eng.types_of(n)
        dss = set()
        m_ = re.match(r"^/kogdt/(place|source)/([a-z]+)/[^/]+", nid)
        if m_:
            dss.add(m_.group(2))
        if nid.startswith("/kogdt/admin/"):
            dss.add("beopjeongdong")
        if nid.startswith("/kogdt/dataset/"):
            dss.add("catalog")
        if "ConditionAssertion" in tys:   # 조건 판정만: 장소 경로 + 판정 근거가 된 원천 레코드의 데이터셋
            for w in eng.as_list(n.get("wasDerivedFrom")):
                m2 = re.match(r"^/kogdt/source/([a-z]+)/", str(eng.ref(w)))
                if m2:
                    dss.add(m2.group(1))
        kind_node = re.sub(r"^/kogdt/(place|source)/[a-z]+/[^/]+", "", nid) if m_ else "(other)"
        kind_node = re.sub(r"/condition/.*", "/condition/*", kind_node)
        for t_ in tys:
            for d_ in dss:
                gen_n[d_][ctx.curie(ctx.expand(t_))] += 1
        for k, v in n.items():
            if k in ("@id", "@type"):
                continue
            pred, tp, lang = ctx.key_info(k)
            pc = ctx.curie(pred)
            for x in eng.as_list(v):
                extra = set()
                if (isinstance(x, dict) and "@id" in x) or tp in ("@id", "@vocab"):
                    kind = "IRI"
                    m3 = re.match(r"^/kogdt/source/([a-z]+)/", str(eng.ref(x)))
                    if m3:
                        extra.add(m3.group(1))
                else:
                    d = ctx.describe(k, x)
                    kind = d.get("datatype") or ("@" + d["lang"] if d.get("lang") else "plain")
                if kind_node == "/address" and pc == "schema:name":
                    extra, cnt_dss = set(), set()          # (e)
                elif nid.startswith("/kogdt/dataset/") and pc == "dcterms:modified":
                    cnt_dss = dss | ds_of_dataset.get(nid, set())   # (f)
                else:
                    cnt_dss = dss
                for d_ in cnt_dss | extra:
                    gen_n[d_][pc] += 1
                for d_ in dss:
                    actual_dt[(d_, kind_node, pc)][kind] += 1
    XSD_OK = {"xsd:string": {"xsd:string", "@ko", "plain"}}
    rows_all = [r for r in mx_e["rows"] if not r["isTitle"]]
    wb_rows = [r for r in rows_all if not r["outOfWorkbook"]]
    out_rows = [r for r in rows_all if r["outOfWorkbook"]]
    clean_cache = {}

    def clean_nonempty(src, col):
        f = meta_e["cleanFiles"].get(src)
        if not f or not col or "+" in col or " " in col:
            return None
        if f not in clean_cache:
            clean_cache[f] = rd(f)
        rows_ = clean_cache[f]
        if not rows_ or col not in rows_[0]:
            return None
        return sum(1 for r in rows_ if (r.get(col) or "").strip()), len(rows_)

    # 설계 어휘는 없지만 원천 값이 조건 판정(kogdt:ConditionAssertion)으로만 들어간 행: 어휘표 비고가 그렇게 밝힌 행에 한해 판정 수를 센다.
    COND_ROWS = {("Accessibility", "detail."): lambda t, st, rs, pid: t.startswith("ACCESSIBILITY") and rs != "ACC_DETAIL_NOT_COLLECTED",
                 ("Parking", "운영요일"): lambda t, st, rs, pid: t == "OPERATING_HOURS" and "/place/parking/" in pid}

    def cond_count(ds, raw_col, note):
        if not ("조건 판정" in (note or "") and "으로만 반영" in (note or "")):
            return 0
        for (d0, r0), f in COND_ROWS.items():
            if ds.startswith(d0) and (raw_col or "").startswith(r0):
                return sum(1 for pid, cs in conds_by_place.items() for (t, st, rs, _) in cs if f(t, st, rs, pid))
        return 0

    # 독립 재감사(2026-12-04 수정 후)의 어휘표 행별 원천 대조 결과. 파일이 없으면 화면 자체 계보 대조만 쓴다.
    AUDIT_COV = ROOT / "reports/gdt-type-separation-2026-12-05/reaudit/evidence/mapping_coverage.csv"
    audit_cov = {int(x["mapping_row"]): x for x in rd(str(AUDIT_COV.relative_to(ROOT)).replace("\\", "/"))} if AUDIT_COV.exists() else {}

    D2 = []
    for i, r in enumerate(mx_e["rows"]):
        if r["isTitle"]:
            continue
        ms = r.get("measured") or {}
        src = next((v for k, v in WB_DS.items() if r["ds"].startswith(k)), r["ds"].lower())
        term_list = [t.strip() for t in (r["terms"] or "").split("\n")
                     if re.match(r"^[a-z]+:[A-Za-z]", t.strip() or "") and not t.strip().startswith("⊑")]
        triples = sum(gen_n.get(src, {}).get(t, 0) for t in dict.fromkeys(term_list))
        chk = ms.get("check") or {}
        cc = chk.get("counts", {})
        n_chk = sum(cc.values())
        if n_chk == 0:
            ver = "none"
        elif cc.get("MISMATCH"):
            ver = "fail"
        elif cc.get("PARTIAL") or cc.get("NOT_TRACEABLE"):
            ver = "partial"
        elif set(cc) <= {"PASS", "EMPTY"}:
            ver = "pass"
        else:
            ver = "partial"
        cond_n = cond_count(r["ds"], r["raw"], r["note"]) if triples == 0 else 0
        gen = "yes" if triples > 0 else ("cond" if cond_n else "no")
        # 화면 계보 대조가 없는 행은 독립 재감사 결과를 따로 표시한다(화면 대조와 합치지 않는다).
        try:
            av = None if r["outOfWorkbook"] else audit_cov.get(int(r["no"]))
        except (TypeError, ValueError):
            av = None
        audit = None
        if av:
            audit = {"status": av["source_verified"], "compared": int(av["compared"]), "bad": int(av["mismatch_or_missing"]), "checks": av["checks"]}
            if ver == "none" and gen in ("yes", "cond") and av["source_verified"] in ("VERIFIED_FULL", "VERIFIED_PARTIAL") and int(av["mismatch_or_missing"]) == 0:
                ver = "audit"
        claim = r["wbGraph"] or ""
        claim_n = "claimed" if claim == "반영됨" else ("not_claimed" if claim == "미반영" else "other")
        flags = []
        if (claim == "미반영" and triples > 0) or (claim == "반영됨" and triples == 0):
            flags.append("claim")
        if gen == "yes" and ver == "none":
            flags.append("unverified")
        if ver == "partial":
            flags.append("partial")
        if ver == "fail":
            flags.append("fail")
        # 자료형: terms·range를 줄 단위로 짝지어 xsd 치역만 비교
        dt_issues = []
        terms = [t.strip() for t in (r["terms"] or "").split("\n")]
        ranges = [t.strip() for t in (r["range"] or "").split("\n")]
        if len(terms) == len(ranges):
            for t, rg in zip(terms, ranges):
                exp = re.findall(r"xsd:\w+", rg)
                if not exp or not t or t.startswith("⊑") or t in ("—", "-"):
                    continue
                groups = {kn: c for (d_, kn, pc), c in actual_dt.items() if d_ == src and pc == t}
                if not groups:
                    continue
                ok = set()
                for x in exp:
                    ok |= XSD_OK.get(x, {x})
                if "@ko" in rg:
                    ok |= {"@ko"}
                if re.match(r"^(schema|kogdt|skos|prov|dcterms):[A-Z]", rg):
                    ok = {"IRI"}   # 치역이 클래스(노드)로 적힌 행: 값은 IRI여야 하고, 괄호 안 xsd는 그 노드 안쪽 값의 자료형 설명
                # 노드 종류별로 따로 본다: 어느 한 종류라도 치역과 맞으면 그 종류가 이 행의 구현으로 본다
                if not any(set(c) <= ok for c in groups.values()):
                    dt_issues.append({"term": t, "expected": rg, "actual": {kn or "(장소·레코드 본 노드)": dict(c) for kn, c in groups.items()}})
        if dt_issues:
            flags.append("datatype")
        ne = clean_nonempty(src, r["clean"])
        if ne and ne[1] and ne[0] / ne[1] < 0.5 and r["review"] != "제외":
            flags.append("sparse")
        if r["review"] in ("이슈사항", "값확인필요"):
            flags.append("review")
        if r["outOfWorkbook"]:
            flags.append("outside")
        lanes_n = n_chk
        D2.append({"i": i, "xlsxRow": r["xlsxRow"], "no": r["no"], "ds": r["ds"], "raw": r["raw"], "desc": r["desc"], "clean": r["clean"],
                   "terms": r["terms"], "range": r["range"], "rule": r["rule"], "review": r["review"], "wbGraph": claim, "claim": claim_n,
                   "gen": gen, "triples": triples, "condN": cond_n, "audit": audit, "ver": ver, "checkCounts": cc, "specs": chk.get("specs", []), "flags": flags,
                   "dt": dt_issues, "nonEmpty": list(ne) if ne else None, "out": r["outOfWorkbook"], "note": r["note"],
                   "rawExists": ms.get("rawExists"), "cleanExists": ms.get("cleanExists"),
                   "examples": chk.get("examples", {})})
    wbD2 = [x for x in D2 if not x["out"]]
    FLAG_INFO = [
        ("unverified", "JSON-LD에 생성됐으나 원천 대조 없음", "사실이 만들어졌지만 화면 계보 대조와 독립 재감사 어느 쪽에서도 원천과 맞춰 보지 않았다"),
        ("claim", "어휘표 '그래프 반영' 기재 ≠ 실제", "어휘표 기재(반영됨/미반영)가 현행 JSON-LD와 다르다"),
        ("partial", "원천 대조가 부분 검증에 그침", "재현하지 않은 규칙(법정동 판정 등)이 포함된 대조"),
        ("datatype", "자료형이 어휘표 치역과 다름", "어휘표 치역의 xsd 자료형과 실제 리터럴 자료형이 다르다"),
        ("sparse", "정제 컬럼의 절반 이상이 빈 값", "정제본에서 이 컬럼이 비어 있는 행이 50% 이상"),
        ("review", "어휘표에 '이슈사항·값확인필요'로 표시", "설계 측이 스스로 남긴 검토 표시"),
        ("outside", "구현됐으나 어휘표에 행이 없음", "생성 코드에는 있으나 매핑어휘표 이 데이터셋 행에 없다"),
        ("fail", "원천 대조 불일치", "원천값과 JSON-LD 값이 다르다"),
    ]
    exc = []
    for key, label, meaning in FLAG_INFO:
        rs = [x for x in D2 if key in x["flags"]]
        exc.append({"key": key, "label": label, "meaning": meaning, "rows": len(rs),
                    "impact": sum(x["triples"] for x in rs), "rowIdx": [x["i"] for x in sorted(rs, key=lambda x: -x["triples"])]})
    exc.sort(key=lambda x: (-x["impact"], -x["rows"]))
    axes = [
        {"key": "claim", "label": "① 어휘표 '그래프 반영' 기재", "segs": [[k, lab, sum(1 for x in wbD2 if x["claim"] == k)] for k, lab in
                                                                    (("claimed", "반영됨"), ("not_claimed", "미반영"), ("other", "기타(—·비고 참조·빈칸)"))]},
        {"key": "gen", "label": "② JSON-LD 생성(해당 데이터셋 트리플)", "segs": [[k, lab, sum(1 for x in wbD2 if x["gen"] == k)] for k, lab in
                                                                       (("yes", "생성됨"), ("cond", "설계 어휘 없음(조건 판정으로만)"), ("no", "트리플 없음"))]},
        {"key": "ver", "label": "③ 원천 사실 대조", "segs": [[k, lab, sum(1 for x in wbD2 if x["ver"] == k)] for k, lab in
                                                        (("pass", "PASS(화면 계보 대조)"), ("audit", "재감사에서 대조·일치"), ("partial", "부분 검증"), ("fail", "불일치"),
                                                         ("none", "대조 없음(미검증)"))]},
    ]
    for ax in axes:
        ax["segs"] = [s_ + [pct(s_[2], len(wbD2))] for s_ in ax["segs"]]
    sceneD2 = {"question": "어휘표와 실제 JSON-LD는 어디서 다르며, 무엇부터 검토해야 하는가?",
               "denominator": {"wbRows": len(wbD2), "outRows": len(out_rows), "titleRows": sum(1 for r in mx_e["rows"] if r["isTitle"])},
               "axes": axes, "exceptions": exc, "rows": D2,
               "headline": {"claim": next(e["rows"] for e in exc if e["key"] == "claim"), "unverifiedGen": next(e["rows"] for e in exc if e["key"] == "unverified"),
                            "datatype": next(e["rows"] for e in exc if e["key"] == "datatype"), "fail": next(e["rows"] for e in exc if e["key"] == "fail"),
                            "checked": sum(1 for x in wbD2 if x["ver"] not in ("none", "audit")), "auditChecked": sum(1 for x in wbD2 if x["ver"] == "audit"),
                            "condOnly": sum(1 for x in wbD2 if x["gen"] == "cond"), "generated": sum(1 for x in wbD2 if x["gen"] == "yes"),
                            "auditSource": str(AUDIT_COV.relative_to(ROOT)).replace("\\", "/") if audit_cov else None, "wbRows": len(wbD2),
                            "unverifiedImpact": next(e["impact"] for e in exc if e["key"] == "unverified"),
                            "none": sum(1 for x in wbD2 if x["ver"] == "none")}}
    write_csv("sceneD2_mapping_rows.csv", [{**{k: x[k] for k in ("xlsxRow", "ds", "raw", "terms", "review", "wbGraph", "gen", "triples", "condN", "ver")},
                                            "flags": ";".join(x["flags"]), "out_of_workbook": x["out"]} for x in D2],
              ["xlsxRow", "ds", "raw", "terms", "review", "wbGraph", "gen", "triples", "condN", "ver", "flags", "out_of_workbook"])
    write_csv("sceneD2_exceptions.csv", [{k: e[k] for k in ("key", "label", "rows", "impact")} for e in exc], ["key", "label", "rows", "impact"])

    # ───────────────────────── P1: 제외 흐름 · 품질 매트릭스 ─────────────────────────
    log("⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질 매트릭스")
    raw_fs = rd("data/raw/foodservice/foodservice_gunsan_raw.csv")
    R_ids = [r["BSN_LCNS_LEDG_NO"] for r in raw_fs]
    C_ids = [r["source_id"] for r in rd("data/clean/foodservice.csv")]
    ex = rd(EXTRA_INPUTS["fs_excluded"])
    X = defaultdict(list)
    for r in ex:
        X[r["excl_reason"]].append(r["BSN_LCNS_LEDG_NO"])
    fs_places = {tail(p["@id"]) for p in places if p["@id"].startswith("/kogdt/place/foodservice/")}
    parts = [set(C_ids)] + [set(v) for v in X.values()]
    disjoint = sum(len(s) for s in parts) == len(set().union(*parts))
    complete = set().union(*parts) == set(R_ids)
    flow_checks = [
        ["원천 키 BSN_LCNS_LEDG_NO 중복 없음", len(set(R_ids)) == len(R_ids), f"{len(set(R_ids))}/{len(R_ids)}"],
        ["포함·제외 집합이 서로 겹치지 않음", disjoint, ""],
        ["포함 ∪ 제외 = 원천 전체", complete, f"{len(set().union(*parts))} / {len(set(R_ids))}"],
        ["포함 = JSON-LD Foodservice Place", set(C_ids) == fs_places, f"{len(fs_places)}"],
        ["제외 파일 안에서 키 중복 없음(한 행 = 사유 하나)", len({r["BSN_LCNS_LEDG_NO"] for r in ex}) == len(ex), f"{len(ex)}행"],
    ]
    REASON_KO = {"SCOPE_closed": "폐업(CLSBIZ_DT 있음)", "SCOPE_induty_not_in_service_set": "서비스 업종 아님"}
    induty = Counter(r["INDUTY_NM"] for r in ex if r["excl_reason"] == "SCOPE_induty_not_in_service_set")
    p1 = {"flow": {"source": {"label": "식품접객업 군산 원천", "n": len(R_ids), "file": "data/raw/foodservice/foodservice_gunsan_raw.csv"},
                   "parts": [{"key": "included", "label": "서비스 포함 → Place", "n": len(set(C_ids)), "file": "data/clean/foodservice.csv → data/contract/places.csv → data/entities.json"}] +
                            [{"key": k, "label": REASON_KO.get(k, k), "n": len(v), "file": "data/review/foodservice_excluded.csv (보존, 삭제 아님)",
                              "detail": dict(induty.most_common()) if k == "SCOPE_induty_not_in_service_set" else None} for k, v in sorted(X.items(), key=lambda kv: -len(kv[1]))],
                   "pct": {k: pct(len(v), len(R_ids)) for k, v in list(X.items()) + [("included", set(C_ids))]},
                   "checks": flow_checks, "ruleOrder": "scripts/clean/03_clean_foodservice.py — 폐업 판정이 먼저, 그다음 업종 판정(한 행에 사유 하나)",
                   "note": "필터 기록의 18,402와 2행 차이는 원인이 확인됐다: 원천 추출은 소재지 주소 또는 인허가 기관명(INSTT_NM)에 군산시, 필터 기록은 주소만. "
                           "그 2건(주소 성남시 수정구·완주군)은 모두 폐업이라 포함 5,975에 영향이 없다. 2026-12-04부터 정제 규칙이 주소에 군산시가 없는 행을 보류 파일로 보낸다(현재 0행)"}}
    # 품질 매트릭스: 데이터셋 × 검증 수준
    Q = []
    for src in ("tourapi", "accessibility", "pettour", "foodservice", "parking", "barrierfree"):
        st = Counter()
        for s in spec_table:
            if s["src"] == src:
                st.update(s["totals"])
        n_wb = [x for x in wbD2 if WB_DS.get(x["ds"]) == src]
        n_places = sum(1 for p in places if p["@id"].startswith(f"/kogdt/place/{src}/"))
        n_recs = sum(1 for n in doc["@graph"] if n.get("@id", "").startswith(f"/kogdt/source/{src}/"))
        crs = Counter(tail(eng.ref(p.get("crsStatus")) or "(없음)") if p.get("crsStatus") else "(없음)" for p in places if p["@id"].startswith(f"/kogdt/place/{src}/"))
        Q.append({"src": src, "label": SRC_LABEL[src], "places": n_places, "records": n_recs,
                  "lanes": dict(st), "wbRows": len(n_wb), "wbUnverified": sum(1 for x in n_wb if x["ver"] == "none"), "crs": dict(crs)})
    p1["quality"] = Q
    p1["parse"] = {"triples": full["triples"], "logged": full.get("triplesLogged"), "illTyped": 0,
                   "note": "파싱 PASS는 문법·자료형 형식이 맞다는 뜻일 뿐, 값이 원천과 같다는 의미 정확도 PASS가 아니다"}
    write_csv("p1_foodservice_flow.csv", [{"stage_from": "원천 18,404", "to": x["label"], "count": x["n"], "file": x["file"]} for x in p1["flow"]["parts"]],
              ["stage_from", "to", "count", "file"])
    write_json("p1_quality_matrix.json", Q)

    # ───────────────────────── 범위(스냅샷) 표 ─────────────────────────
    log("⑧ 데이터 범위 표")
    def fmeta(rel):
        p = ROOT / rel
        if not p.exists():
            return {"path": rel, "exists": False}
        return {"path": rel, "exists": True, "bytes": p.stat().st_size, "sha256": sha256(p),
                "modified": datetime.fromtimestamp(p.stat().st_mtime, KST).isoformat(timespec="seconds")}
    sm = meta_e["scopes"]["sample"]
    mid = meta_e["scopes"]["midterm"]
    scope = [
        {"key": "full", "label": "현행 전체 그래프", "role": "이 화면의 모든 차트", "asOf": "2026-12-04 재생성(P0~P2 수정 반영) · 미커밋 작업본, 기준 커밋 4290341",
         "files": [fmeta("data/entities.json"), fmeta("data/rdf/gdt.ttl")],
         "counts": {"triples": full["triples"], "places": full["placesTotal"], "iriRelations": full["iriRelations"], "candidates": len(cand_e["rows"]),
                    "sharedLinks": len(shared_links)},
         "verification": "rdflib 재해석(JSON-LD = Turtle 트리플 집합 동일) · 생성 로그 validation.json과 일치 · 이 폴더 verify 스크립트로 재계산"},
        {"key": "sample", "label": "표본 21곳", "role": "장면 C의 '표본 값'(접힘)과 D-1 '표본 후보' 표시에만", "asOf": sm.get("asOf"),
         "files": [fmeta(sm["file"])],
         "counts": {"triples": sm.get("triples"), "places": len(sm["ids"]), "iriRelations": sm.get("iriRelations"), "candidates": sm.get("candidates")},
         "verification": "rdflib 재해석. 다른 스냅샷(11-24) — 현행 수치와 합산·비교하지 않음"},
        {"key": "midterm", "label": "중간발표·감사 기록", "role": "차트에 쓰지 않음(범위 표에만)", "asOf": mid.get("asOf"),
         "files": [fmeta(mid["source"]), fmeta(EXTRA_INPUTS["midterm_facts"])],
         "counts": {"triples": mid.get("triples"), "places": mid.get("places"), "sharedLinks": mid.get("sharedContentIdLinks"), "candidates": mid.get("matchCandidates")},
         "verification": "기록값만 있음 — 당시 그래프 파일이 남아 있지 않아 재계산 불가. 중간발표 PPT 파일은 저장소에 없음"},
    ]
    iri_note = {"base": ctx.base, "hostsFull": "knowledgemap.kr(장소·어휘) · schema.org · w3.org · purl.org · vocab.datahub.kr · data.go.kr(출처 URL)",
                "excluded": "docs/data_design/GDT_매핑어휘표_example.org_임시주소.xlsx — example.org 임시 주소본, 사용하지 않음",
                "localhost": "없음"}

    # ───────────────────────── 메타·출력 ─────────────────────────
    log("⑨ 출력 쓰기")
    now = datetime.now(KST).isoformat(timespec="seconds")
    meta = {"schema": SCHEMA, "generatedAt": now, "builder": "reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py",
            "engine": {"file": ENGINE_SRC.relative_to(ROOT).as_posix(), "sha256": sha256(ENGINE_SRC), "note": "엔진 파일을 그대로 불러 출력 위치만 data/_engine/으로 바꿔 실행(엔진은 2026-12-04에 주소·우편번호·기준일 대조 명세를 고친 판)"},
            "scope": scope, "iri": iri_note, "specs": spec_table, "desc": desc_e, "stepCodes": meta_e["stepCodes"],
            "laneCols": ["spec", "rawRow", "raw", "cleanRow", "clean", "contractRow", "contract", "jsonld", "s1", "s2", "s3", "overall", "node", "desc"],
            "keymap": {k: [ctx.curie(ctx.key_info(k)[0]), ctx.key_info(k)[1] if ctx.key_info(k)[1] in ("@id", "@vocab") else
                           (ctx.curie(ctx.key_info(k)[1]) if ctx.key_info(k)[1] else None), ctx.key_info(k)[2]]
                       for k in sorted({k for n in doc["@graph"] for k in n if not k.startswith("@")})},
            "nShards": N_SHARDS, "linTotals": dict(lin_status_total), "srcLabel": SRC_LABEL, "srcShort": SRC_SHORT,
            "privacyExcluded": ["PRSDNT_NM", "TELNO"],
            "rep": {"place": "/kogdt/place/tourapi/2568281", "lineage": ["/kogdt/place/foodservice/2010001002181158", "foodservice.name"],
                    "cand": "/kogdt/candidate/7c7a1c970c0563dc"}}
    write_js("meta.js", "GDTR_META", meta)
    write_js("index.js", "GDTR_INDEX", {"cols": ["id", "name", "src", "cat", "sample", "shard", "nCand"], "rows": index_rows})
    write_js("sceneA.js", "GDTR_A", sceneA)
    write_js("sceneB.js", "GDTR_B", sceneB)
    write_js("sceneD.js", "GDTR_D", {"d1": {"question": "왜 이 두 레코드를 같은 장소로 확정하지 못했는가?", "summary": d1_sum, "rows": D1,
                                            "reviewsRows": cand_e.get("reviewsRows", 0)}, "d2": sceneD2})
    write_js("p1.js", "GDTR_P1", p1)
    write_json("scope.json", {"scope": scope, "iri": iri_note})
    write_json("sceneA_summary.json", {k: sceneA[k] for k in ("question", "denominator", "headline", "rows", "linkNote", "checks")})
    write_json("sceneD1_summary.json", d1_sum)
    write_json("sceneD2_summary.json", {k: sceneD2[k] for k in ("question", "denominator", "axes", "exceptions", "headline")})

    # PROVENANCE
    inputs = []
    for item in engine_prov.get("inputs", []):
        inputs.append({**item, "usedBy": "엔진(계보·색인)과 이 생성기"})
    for k, rel in EXTRA_INPUTS.items():
        inputs.append({**fmeta(rel), "usedBy": "이 생성기"})
    outs = []
    for p in sorted(list(VIEW.rglob("*.js")) + list(DER.glob("*"))):
        outs.append({"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": sha256(p)})
    prov = {"generatedAt": now, "builder": meta["builder"], "builderSha256": sha256(Path(__file__)), "engine": meta["engine"],
            "command": "py -3.12 -I -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py",
            "inputs": inputs, "outputs": outs, "notFound": engine_prov.get("notFound", []),
            "engineOutputs": [{"path": o["path"].replace("docs/data_design/GDT_매핑_보기_assets/data", "data/_engine"), "sha256": o.get("sha256")}
                              for o in engine_prov.get("outputs", [])][:8],
            "readOnly": "입력 파일은 읽기만 했다. 쓰기는 viewer/data/, data/derived/, data/PROVENANCE.json, (임시) data/_engine/"}
    (HERE / "PROVENANCE.json").write_text(json.dumps(prov, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not keep_engine:
        shutil.rmtree(ENGINE_DIR, ignore_errors=True)
    size = sum(p.stat().st_size for p in VIEW.rglob("*.js"))
    log(f"완료 {time.time() - t0:.0f}s · TourAPI {nT} · 장소 {len(places)} · 후보 {len(D1)} · 매핑 행 {len(D2)} · 뷰어 데이터 {size / 1e6:.1f} MB")
    bad = [c for c in A_checks + flow_checks if not c[1]]
    if bad:
        log("확인 실패:", bad)
        sys.exit(2)


if __name__ == "__main__":
    main()
