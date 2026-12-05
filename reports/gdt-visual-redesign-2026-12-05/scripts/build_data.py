"""재설계 뷰어 데이터 생성: 계약(data/contract)·정제본(data/clean)·현행 JSON-LD(data/entities.json)만 읽는다.

출력
  viewer/data/gdtv-data.js    window.GDTV = {...}     화면이 쓰는 모든 값
  viewer/data/gdtv-jsonld.js  window.GDTV_JSONLD = {...}  보조 패널용 JSON-LD 원문(관광 장소·후보 노드만)
  checks/data_numbers.json    화면에 나오는 숫자 전부와, 4차 최종 보고(05_FINAL_REPORT)의 값과의 대조

원칙
  - 원천에 없는 값은 만들지 않는다. 화면 계산 값(300 m 안 식음료 수, 밀도 칸)은 'screen_calc'로 표시하고
    그래프 관계가 아니라고 화면에 적는다.
  - 4차 보고서의 숫자와 다르면 멈춘다(기준을 바꾸지 않는다).

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-visual-redesign-2026-12-05/scripts/build_data.py
"""
import csv
import collections as C
import json
import math
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
csv.field_size_limit(10**9)

# 4차 최종 보고(reports/gdt-final-integrity-2026-12-05/05_FINAL_REPORT.md 5절·06_TEAM_HANDOFF.md 2절)의 값.
REFERENCE = {
    "triples": 480811, "places_graph": 6610, "places_contract": 6481, "source_records": 6796,
    "confirmed_links": 186, "confirmed_link_places": 160, "identity_candidates": 47, "nearby_parking": 8499,
    "pet_met": 4, "pet_met_all": 1, "pet_met_partial": 3, "tourapi": 330, "food": 5975, "parking": 176, "aux_barrierfree": 129,
    "tour_no_link": 170, "tour_pet_only": 88, "tour_acc_only": 46, "tour_both": 26, "pet_not_queried": 216,
    "admin_linked": 6481,
}

ACC_LABEL = {  # scripts/accessibility/02_normalize_accessibility.py 주석의 팀 표기
    "wheelchair": "휠체어 접근", "exit": "출입구", "elevator": "엘리베이터", "parking": "장애인 주차",
    "restroom": "장애인 화장실", "route": "관람로·경로", "room": "객실", "ticketoffice": "매표소",
    "promotion": "안내·홍보물", "braileblock": "점자블록", "brailepromotion": "점자안내물", "audioguide": "오디오 가이드",
    "videoguide": "영상 가이드", "signguide": "수화 안내", "guidesystem": "안내 시스템", "guidehuman": "안내원",
    "helpdog": "안내견", "blindhandicapetc": "시각장애 기타", "hearinghandicapetc": "청각장애 기타",
    "hearingroom": "청각장애인실", "auditorium": "관람석", "publictransport": "대중교통 접근", "stroller": "유모차",
    "lactationroom": "수유실", "babysparechair": "유아의자", "infantsfamilyetc": "영유아 기타", "handicapetc": "장애인 기타",
    "bigprint": "큰글자 안내",
}
FOOD_KIND = {"일반음식점": 0, "휴게음식점": 1, "제과점영업": 2}
FOOD_KIND_LABEL = ["일반음식점", "휴게음식점", "제과점"]
TOUR_TYPES = ["관광지", "음식점", "쇼핑", "숙박", "레저/스포츠", "문화시설", "행사/공연", "여행코스"]
HEX_R = 300.0      # 밀도 칸: 꼭짓점까지 300 m 정육각형(면적 약 0.234 km²)
NEAR_R = 300.0     # 화면 계산 반경(그래프의 근접 주차 후보 반경과 같게)
LAT0, LNG0 = 35.95, 126.70
MX = 111320.0 * math.cos(math.radians(LAT0))
MY = 110574.0


def rd(rel):
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def hav(a, b, c, d):
    r = 6371008.8
    p1, p2 = math.radians(a), math.radians(c)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def to_xy(lat, lng):
    return (lng - LNG0) * MX, (lat - LAT0) * MY


def to_ll(x, y):
    return round(LAT0 + y / MY, 6), round(LNG0 + x / MX, 6)


def hex_of(lat, lng):
    x, y = to_xy(lat, lng)
    q = (math.sqrt(3) / 3 * x - y / 3) / HEX_R
    r = (2 / 3 * y) / HEX_R
    xc, zc = q, r
    yc = -xc - zc
    rx, ry, rz = round(xc), round(yc), round(zc)
    dx, dy, dz = abs(rx - xc), abs(ry - yc), abs(rz - zc)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return rx, rz


def hex_poly(q, r):
    cx = HEX_R * (math.sqrt(3) * q + math.sqrt(3) / 2 * r)
    cy = HEX_R * 1.5 * r
    pts = []
    for k in range(6):
        ang = math.radians(60 * k - 30)
        lat, lng = to_ll(cx + HEX_R * math.cos(ang), cy + HEX_R * math.sin(ang))
        pts.append([lng, lat])
    pts.append(pts[0])
    return pts


def short_area(name):
    p = "전북특별자치도 군산시"
    return name[len(p):].strip() if name.startswith(p) else ""


def main():
    t0 = time.time()
    fp = json.loads((ROOT / "reports/gdt-final-integrity-2026-12-05/checks/full_population_check.json").read_text(encoding="utf-8"))
    places = rd("data/contract/places.csv")
    P = {p["place_id"]: p for p in places}
    links = rd("data/contract/place_source_links.csv")
    spatial = rd("data/contract/spatial_relations.csv")
    cands = rd("data/contract/match_candidates.csv")
    assertions = rd("data/contract/condition_assertions.csv")
    tour_clean = {r["content_id"]: r for r in rd("data/clean/tour_spots.csv")}
    food_clean = {r["content_id"]: r for r in rd("data/clean/foodservice.csv")}
    park_clean = {r["content_id"]: r for r in rd("data/clean/parking.csv")}
    acc_clean = {r["content_id"]: r for r in rd("data/clean/accessibility.csv")}
    pet_clean = {r["content_id"]: r for r in rd("data/clean/pet_tour.csv")}
    jl = json.loads((ROOT / "data/entities.json").read_text(encoding="utf-8"))
    graph = jl["@graph"]
    nodes = {n["@id"]: n for n in graph}

    def types(n):
        t = n.get("@type", [])
        return t if isinstance(t, list) else [t]

    jl_places = [n for n in graph if "Place" in types(n)]
    jl_source_records = [n for n in graph if "SourceRecord" in types(n)]
    aux_nodes = [n for n in jl_places if n["@id"].startswith("/kogdt/place/barrierfree/")]

    # ---- 장소 ----
    tour_ids = [p["place_id"] for p in places if p["anchor_source"] == "tourapi"]
    food_ids = [p["place_id"] for p in places if p["anchor_source"] == "foodservice"]
    park_ids = [p["place_id"] for p in places if p["anchor_source"] == "parking"]

    food = []
    food_missing = 0
    for pid in food_ids:
        p = P[pid]
        if not p["lat"]:
            food_missing += 1
            continue
        cid = pid.split("-", 2)[2]
        kind = FOOD_KIND[food_clean[cid]["category_source"]]
        food.append([round(float(p["lat"]), 6), round(float(p["lng"]), 6), kind, p["name"], cid])

    park_index = {}
    parking = []
    park_missing = 0
    for pid in park_ids:
        p = P[pid]
        cid = pid.split("-", 2)[2]
        k = park_clean[cid]
        if not p["lat"]:
            park_missing += 1
            continue
        park_index[pid] = len(parking)
        parking.append({"id": cid, "name": p["name"], "lat": float(p["lat"]), "lng": float(p["lng"]),
                        "type": k["parking_type"], "cap": int(k["capacity"]) if k["capacity"].isdigit() else None,
                        "fee": k["fee_type"], "dis": k["disabled_parking"], "addr": k["addr"]})

    aux = []
    for n in aux_nodes:
        if n.get("latitude") and n.get("longitude"):
            aux.append([round(float(n["latitude"]), 6), round(float(n["longitude"]), 6), n.get("name", "")])

    # ---- 조건 판정(관광 장소) ----
    acc_items = C.defaultdict(list)
    acc_reason = C.defaultdict(C.Counter)
    pet = {}
    park_cond = {}
    hours = C.Counter()
    for a in assertions:
        pid = a["place_id"]
        if not pid.startswith("P-tourapi-"):
            continue
        cond = a["condition"]
        if cond.startswith("ACCESSIBILITY."):
            acc_reason[pid][(a["status"], a["reason"])] += 1
            if a["status"] == "INDETERMINATE":
                acc_items[pid].append(cond.split(".", 1)[1])
        elif cond == "PET_ACCOMPANY":
            pet[pid] = (a["status"], a["qualifier"], a["reason"])
        elif cond == "PUBLIC_PARKING_WITHIN_300M":
            park_cond[pid] = (a["status"], a["reason"])
        elif cond == "OPERATING_HOURS":
            hours[(a["status"], a["reason"])] += 1

    def acc_state(pid):
        c = acc_reason[pid]
        if c[("INDETERMINATE", "ACC_TEXT_PRESENT")]:
            return "text"
        if c[("NO_INFORMATION", "ACC_FIELD_EMPTY_AFTER_FETCH")]:
            return "empty"
        if c[("NOT_COLLECTED", "ACC_DETAIL_NOT_COLLECTED")]:
            return "nodetail"
        if c[("NOT_COLLECTED", "ACC_NOT_IN_SOURCE")]:
            return "notlisted"
        raise SystemExit(f"무장애 상태를 정할 수 없음: {pid} {dict(c)}")

    def pet_state(pid):
        s, q, _ = pet[pid]
        if s == "MET":
            return "met_all" if q == "ALL_AREAS" else "met_part"
        if s == "NO_INFORMATION":
            return "empty"
        if s == "NOT_COLLECTED":
            return "notqueried"
        raise SystemExit(f"반려동물 상태를 정할 수 없음: {pid} {pet[pid]}")

    shared = C.defaultdict(set)
    for l in links:
        if l["link_basis"] == "SHARED_CONTENT_ID":
            shared[l["place_id"]].add(l["source_record_key"].split(":")[0])

    near = C.defaultdict(list)
    for s in spatial:
        if s["subject_place_id"].startswith("P-tourapi-"):
            near[s["subject_place_id"]].append([park_index[s["object_place_id"]], float(s["distance_m"]), int(s["rank"])])

    cand_by_tour = C.defaultdict(list)
    for i, m in enumerate(sorted(cands, key=lambda m: (float(m["distance_m"] or 1e9), m["candidate_id"]))):
        cand_by_tour["P-tourapi-" + m["left_record"].split(":", 1)[1]].append(i)

    # ---- 밀도 칸(식품접객업) ----
    hexes = C.Counter(hex_of(f[0], f[1]) for f in food)
    hex_list = sorted(hexes.items(), key=lambda kv: (-kv[1], kv[0]))
    half = len(food) / 2
    acc_n, dense = 0, set()
    for key, n in hex_list:
        if acc_n >= half:
            break
        dense.add(key)
        acc_n += n
    hex_area_km2 = 3 * math.sqrt(3) / 2 * (HEX_R / 1000) ** 2
    hex_fc = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"n": n, "dense": key in dense},
         "geometry": {"type": "Polygon", "coordinates": [hex_poly(*key)]}} for key, n in hex_list]}

    # ---- 관광 장소 레코드 ----
    tour = []
    tour_index = {}
    for pid in tour_ids:
        p = P[pid]
        cid = pid.split("-", 2)[2]
        tc = tour_clean[cid]
        lat, lng = float(p["lat"]), float(p["lng"])
        f300 = [0, 0, 0]
        for f in food:
            if abs(f[0] - lat) < 0.004 and abs(f[1] - lng) < 0.005 and hav(lat, lng, f[0], f[1]) <= NEAR_R:
                f300[f[2]] += 1
        acc_raw = []
        for key in acc_items[pid]:
            acc_raw.append([ACC_LABEL[key], acc_clean[cid].get(f"acc_{key}_raw", "")])
        pc = pet_clean.get(cid)
        pet_info = None
        if pc and any(pc[k] for k in ("acmpy_type", "acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info")):
            pet_info = {"동반 유형": pc["acmpy_type"], "동반 가능 동물": pc["acmpy_psbl_cpam"],
                        "필요 사항": pc["acmpy_need_mtr"], "기타": pc["etc_acmpy_info"]}
            pet_info = {k: v for k, v in pet_info.items() if v}
        tour_index[pid] = len(tour)
        tour.append({
            "id": cid, "name": p["name"], "type": p["k5_skos_label_ko"], "lat": lat, "lng": lng,
            "addr": tc["addr"], "area": short_area(tc["k1_matched_name"]), "adminLevel": p["k1_code_level"],
            "acc": acc_state(pid), "accItems": acc_raw, "pet": pet_state(pid), "petInfo": pet_info,
            "linkedAcc": "accessibility" in shared[pid], "linkedPet": "pettour" in shared[pid],
            "park": sorted(near[pid], key=lambda x: x[2]), "parkCond": park_cond[pid][0],
            "cand": cand_by_tour.get(pid, []), "f300": f300, "dense": hex_of(lat, lng) in dense,
        })

    # ---- 동일 장소 후보 ----
    cand_out = []
    for m in sorted(cands, key=lambda m: (float(m["distance_m"] or 1e9), m["candidate_id"])):
        tid = "P-tourapi-" + m["left_record"].split(":", 1)[1]
        fcid = m["right_record"].split(":", 1)[1]
        fpid = "P-foodservice-" + fcid
        fp_, fc = P[fpid], food_clean[fcid]
        tp, tc = P[tid], tour_clean[tid.split("-", 2)[2]]
        cand_out.append({
            "id": m["candidate_id"], "tour": tour_index[tid], "grade": m["confidence_grade"],
            "dist": float(m["distance_m"]), "nameSim": float(m["name_similarity"] or 0), "basis": m["basis"],
            "decision": m["identity_decision"], "review": m["review_state"],
            "food": {"id": fcid, "name": fp_["name"], "addr": fc["addr"], "addrType": fc["k3_addr_type"],
                     "lat": float(fp_["lat"]), "lng": float(fp_["lng"]), "crs": fp_["k2_crs_status"],
                     "kind": fc["category_source"], "licenseDate": fc["k4_license_date_iso"],
                     "adminLevel": fp_["k1_code_level"], "adminCode": fp_["area_code"]},
            "tourSide": {"addrType": tc["k3_addr_type"], "crs": tp["k2_crs_status"], "adminLevel": tp["k1_code_level"],
                         "adminCode": tp["area_code"], "type": tp["k5_skos_label_ko"]},
            "reasons": {
                "foodAddrSigunguOnly": fc["k3_addr_type"] == "sigungu_only",
                "foodCrsUnverified": fp_["k2_crs_status"] != "declared_wgs84",
                "adminSameOnlySigungu": fp_["k1_code_level"] == "sigungu" and fp_["area_code"][:5] == tp["area_code"][:5],
            },
        })

    # ---- 보조 패널 JSON-LD ----
    def node_bundle(place_iri):
        n = nodes[place_iri]
        out = {"place": n}
        if isinstance(n.get("address"), str) and n["address"] in nodes:
            out["address"] = nodes[n["address"]]
        out["sourceRecords"] = [nodes[s] for s in (n.get("hasSourceRecord") or []) if s in nodes]
        return out

    jsonld = {}
    for t in tour:
        jsonld["tour:" + t["id"]] = node_bundle("/kogdt/place/tourapi/" + t["id"])
    mc_nodes = [n for n in graph if "MatchCandidate" in types(n)]
    for c in cand_out:
        jsonld["food:" + c["food"]["id"]] = node_bundle("/kogdt/place/foodservice/" + c["food"]["id"])
    for n in mc_nodes:
        jsonld["cand:" + n["@id"].rsplit("/", 1)[1]] = n

    # ---- 숫자 ----
    tour_set = set(tour_ids)
    acc_st = C.Counter(t["acc"] for t in tour)
    pet_st = C.Counter(t["pet"] for t in tour)
    link_combo = C.Counter((t["linkedAcc"], t["linkedPet"]) for t in tour)
    content = sum(1 for t in tour if t["acc"] == "text" or t["pet"].startswith("met"))
    linked_places = {l["place_id"] for l in links if l["link_basis"] == "SHARED_CONTENT_ID"}
    f300_total = [sum(t["f300"]) for t in tour]
    dense_tour = [t for t in tour if t["dense"]]
    out_tour = [t for t in tour if not t["dense"]]
    dense_park = sum(1 for k in parking if hex_of(k["lat"], k["lng"]) in dense)
    nums = {
        "triples": fp["graph_triples"],
        "graph_sha256_12": fp["graph_sha256"][:12],
        "places_graph": len(jl_places),
        "places_contract": len(places),
        "source_records": len(jl_source_records),
        "confirmed_links": sum(1 for l in links if l["link_basis"] == "SHARED_CONTENT_ID"),
        "confirmed_link_places": len(linked_places),
        "identity_candidates": len(cands),
        "identity_undecided": sum(1 for m in cands if m["identity_decision"] == "UNDECIDED"),
        "identity_high": sum(1 for m in cands if m["confidence_grade"] == "HIGH"),
        "identity_medium": sum(1 for m in cands if m["confidence_grade"] == "MEDIUM"),
        "identity_name_exact": sum(1 for m in cands if m["name_similarity"] == "1.0"),
        "identity_dist_median": statistics.median(float(m["distance_m"]) for m in cands),
        "identity_dist_min": min(float(m["distance_m"]) for m in cands),
        "identity_dist_max": max(float(m["distance_m"]) for m in cands),
        "identity_reasons_all3": sum(1 for c in cand_out if all(c["reasons"].values())),
        "nearby_parking": len(spatial),
        "nearby_parking_tour": sum(1 for s in spatial if s["subject_place_id"] in tour_set),
        "nearby_parking_food": sum(1 for s in spatial if s["subject_place_id"].startswith("P-foodservice-")),
        "pet_met": pet_st["met_all"] + pet_st["met_part"], "pet_met_all": pet_st["met_all"], "pet_met_partial": pet_st["met_part"],
        "pet_empty": pet_st["empty"], "pet_not_queried": pet_st["notqueried"], "pet_linked": sum(1 for t in tour if t["linkedPet"]),
        "acc_text": acc_st["text"], "acc_nodetail": acc_st["nodetail"], "acc_empty": acc_st["empty"], "acc_notlisted": acc_st["notlisted"],
        "acc_linked": sum(1 for t in tour if t["linkedAcc"]),
        "acc_text_items": sum(len(t["accItems"]) for t in tour),
        "tour_content": content,
        "tour_linked_no_content": len(linked_places & tour_set) - content,
        "tourapi": len(tour_ids), "food": len(food_ids), "parking": len(park_ids), "aux_barrierfree": len(aux_nodes),
        "food_on_map": len(food), "food_missing_coords": food_missing, "parking_on_map": len(parking), "parking_missing_coords": park_missing,
        "aux_on_map": len(aux),
        "parking_capacity_sum": sum(k["cap"] or 0 for k in parking),
        "parking_disabled_Y": sum(1 for k in parking if k["dis"] == "Y"),
        "parking_free": sum(1 for k in parking if k["fee"] == "무료"),
        "tour_no_link": link_combo[(False, False)], "tour_pet_only": link_combo[(False, True)],
        "tour_acc_only": link_combo[(True, False)], "tour_both": link_combo[(True, True)],
        "tour_parkcand": sum(1 for t in tour if t["park"]), "tour_parkcond_indeterminate": sum(1 for t in tour if t["parkCond"] == "INDETERMINATE"),
        "tour_parkcond_noinfo": sum(1 for t in tour if t["parkCond"] == "NO_INFORMATION"),
        "hours_not_collected": hours[("NOT_COLLECTED", "HOURS_NO_SOURCE_FIELD")],
        "admin_linked": sum(1 for p in places if p["area_code"]),
        "screen_calc": {
            "hex_radius_m": HEX_R, "hex_area_km2": round(hex_area_km2, 3), "hex_cells": len(hexes),
            "dense_cells": len(dense), "dense_food": acc_n, "dense_area_km2": round(len(dense) * hex_area_km2, 1),
            "dense_tour": len(dense_tour), "dense_parking": dense_park,
            "dense_tour_parkcand": sum(1 for t in dense_tour if t["park"]),
            "out_tour_parkcand": sum(1 for t in out_tour if t["park"]), "out_tour": len(out_tour),
            "tour_f300_median": statistics.median(f300_total), "tour_f300_zero": sum(1 for v in f300_total if v == 0),
            "near_radius_m": NEAR_R,
        },
    }
    mism = {k: (nums[k], v) for k, v in REFERENCE.items() if nums[k] != v}
    if mism:
        sys.exit(f"4차 최종 보고 값과 다르다(멈춤): {mism}")
    if nums["tour_parkcand"] != nums["tour_parkcond_indeterminate"]:
        sys.exit("300 m 주차 후보가 있는 관광 장소 수와 조건 판정(INDETERMINATE) 수가 다르다")
    if nums["acc_text"] + nums["acc_nodetail"] != nums["acc_linked"] or nums["pet_met"] + nums["pet_empty"] != nums["pet_linked"]:
        sys.exit("연결 수와 상태 수 합이 다르다")

    # ---- 4차 검증 결과(파일에서 읽음) ----
    run = json.loads((ROOT / "reports/gdt-final-integrity-2026-12-05/checks/run_all_checks.json").read_text(encoding="utf-8"))
    issues = rd("reports/gdt-final-integrity-2026-12-05/evidence/issue_classification.csv")
    open_issues = [r for r in issues if r["category"] != "B"]
    verify = {
        "steps": len(run["steps"]), "pass": run["totals"]["PASS"], "fail": run["totals"]["FAIL"], "skipped": run["totals"]["SKIPPED"],
        "issues_total": len(issues), "real_errors": sum(1 for r in issues if r["is_error"] == "Y"),
        "fixed_spec": sum(1 for r in issues if r["category"] == "B"), "remaining": len(open_issues),
        "remaining_by_class": dict(C.Counter(r["category"] for r in open_issues)),
        "full_population": {"graph": fp["graph_triples"], "expected": fp["expected_triples"],
                            "unexpected": fp["unexpected_in_graph"], "missing": fp["missing_from_graph"]},
    }
    if verify["remaining"] != 10 or verify["real_errors"] != 0 or verify["fail"] != 0 or verify["pass"] != 29:
        sys.exit(f"4차 검증 결과가 보고서와 다르다(멈춤): {verify}")
    nums["verify"] = verify

    data = {
        "asOf": "2026-12-05", "graphLabel": "2026-12-05 재생성 그래프(1~4차 정합성 수정 반영)",
        "nums": nums, "tourTypes": TOUR_TYPES, "foodKinds": FOOD_KIND_LABEL,
        "tour": tour, "food": food, "parking": parking, "aux": aux, "hex": hex_fc, "cands": cand_out,
    }
    vd = HERE / "viewer/data"
    vd.mkdir(parents=True, exist_ok=True)
    (vd / "gdtv-data.js").write_text("window.GDTV=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8", newline="\n")
    (vd / "gdtv-jsonld.js").write_text("window.GDTV_JSONLD=" + json.dumps(jsonld, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8", newline="\n")
    (HERE / "checks").mkdir(exist_ok=True)
    (HERE / "checks/data_numbers.json").write_text(json.dumps({
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "inputs": ["data/contract/*.csv", "data/clean/{tour_spots,foodservice,parking,accessibility,pet_tour}.csv", "data/entities.json",
                   "reports/gdt-final-integrity-2026-12-05/checks/full_population_check.json"],
        "reference_check": {k: {"computed": nums[k], "final_report": v, "same": nums[k] == v} for k, v in REFERENCE.items()},
        "numbers": nums}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for k in ("gdtv-data.js", "gdtv-jsonld.js"):
        print(k, (vd / k).stat().st_size)
    print(json.dumps({k: v for k, v in nums.items() if k not in ("screen_calc", "verify")}, ensure_ascii=False))
    print(json.dumps(nums["verify"], ensure_ascii=False))
    print(json.dumps(nums["screen_calc"], ensure_ascii=False))
    print(f"reference values: {len(REFERENCE)} same · {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
