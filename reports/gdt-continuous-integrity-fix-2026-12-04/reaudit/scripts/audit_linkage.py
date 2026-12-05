"""P1-B 연결성: 다섯 연결 유형을 따로 세고 섞지 않는다.

  L1 확정 원천 연결   장소 kogdt:hasSourceRecord → 기준(anchor)이 아닌 원천 레코드 (식별자 규칙)
  L2 공유 참조        장소·원천 레코드가 같은 행정구역·개념·데이터셋 노드를 가리킴(허브) — 개체 간 연결 아님
  L3 미확정 후보      kogdt:MatchCandidate (동일성 후보, 결정 UNDECIDED)
  L4 공간·조건 관계   kogdt:SpatialRelation(근접 주차장 후보), 조건 판정
  L5 확정 동일성      owl:sameAs·장소↔장소 직접 연결

동일성 후보는 병합·확정하지 않는다. 이 스크립트는 그래프를 읽기만 한다.

출력: evidence/entity_link_types.csv, evidence/match_candidates_47_review.csv, evidence/source_links_186.csv,
      evidence/connected_components.csv, evidence/spatial_relation_profile.csv, checks/audit_linkage.json
"""
from __future__ import annotations

import csv
import difflib
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (BASE, EVID, OWL, PROV, RDF_TYPE, ROOT, SC, VOC, Checks, curie, fmt_obj, haversine_m, load_graph, read_csv,  # noqa: E402
                     write_csv)

CON = ROOT / "data/contract"
HUB_PREFIX = ("concept/", "def/", "admin/", "dataset/", "organization/", "artifact/", "activity/")


def nk(s):
    s = unicodedata.normalize("NFC", s or "")
    return re.sub(r"[\s()（）·.,\-]", "", s)


def main():
    ck = Checks("audit_linkage")
    g = load_graph()
    places = g.subjects_of_type(VOC + "Place")
    pset = set(places)
    pds = lambda s: s[len(BASE):].split("/")[1]  # noqa: E731
    rows_lt = []

    # ── L1 확정 원천 연결 ──
    links, per_place = [], defaultdict(list)
    for p in places:
        ds, pid = s_ds_id = p[len(BASE):].split("/")[1:3]
        for r in g.iris(p, VOC + "hasSourceRecord"):
            rds, rid = r[len(BASE):].split("/")[1:3]
            if (rds, rid) == (ds, pid):
                continue
            links.append((p, r, rds, rid))
            per_place[p].append(rds)
    contract = {(x["place_id"], x["source_record_key"]): x for x in read_csv(CON / "place_source_links.csv")}
    places_c = {x["place_id"]: x for x in read_csv(CON / "places.csv")}
    iri2pid = {x["place_iri"].replace("{BASE}/", BASE): x["place_id"] for x in places_c.values()}
    tour = {x["content_id"]: x for x in read_csv(ROOT / "data/clean/tour_spots.csv")}
    acc = {x["content_id"]: x for x in read_csv(ROOT / "data/clean/accessibility.csv")}
    lrows = []
    for p, r, rds, rid in links:
        pid = p.rsplit("/", 1)[1]
        cpid = iri2pid.get(p, "")
        c = contract.get((cpid, f"{rds}:{rid}"), {})
        tname = g.lits(p, SC + "name")[0][1] if g.lits(p, SC + "name") else ""
        rname = g.lits(r, SC + "name")[0][1] if g.lits(r, SC + "name") else ""
        lrows.append({"place_iri": curie(p), "source_record_iri": curie(r), "source": rds, "id_rule_same_id": rid == pid,
                      "contract_link_basis": c.get("link_basis", ""), "contract_decision_source": c.get("decision_source", ""),
                      "contract_link_status": c.get("link_status", ""), "place_name": tname, "record_name": rname,
                      "name_equal_nfc": nk(tname) == nk(rname),
                      "record_name_origin": "반려동물 원천에 제목 없음 — TourAPI 제목을 씀(이름 대조는 근거가 못 됨)" if rds == "pettour" else "무장애 원천 title"})
    write_csv(EVID / "source_links_186.csv", lrows, list(lrows[0].keys()))
    tplaces = [p for p in places if pds(p) == "tourapi"]
    combo = Counter()
    for p in tplaces:
        s = set(per_place.get(p, []))
        combo["둘 다" if s == {"accessibility", "pettour"} else "반려동물만" if s == {"pettour"} else "무장애만" if s == {"accessibility"} else "없음" if not s else str(sorted(s))] += 1
    n_links, n_lp = len(links), len(per_place)
    idr = sum(r["id_rule_same_id"] for r in lrows)
    cb = Counter((r["contract_link_basis"], r["contract_decision_source"]) for r in lrows)
    ck.add("LNK-01", "확정 원천 연결(기준 아닌 hasSourceRecord) 수 / 장소 수", "PASS" if (n_links, n_lp) == (186, 160) else "FAIL", f"장소 {len(places)}",
           f"{n_links} 연결 / {n_lp} 장소 (무장애 {sum(1 for x in links if x[2] == 'accessibility')}, 반려동물 {sum(1 for x in links if x[2] == 'pettour')})",
           "186 / 160", "evidence/source_links_186.csv")
    ck.add("LNK-02", "TourAPI 330곳 연결 조합", "PASS" if (combo["없음"], combo["반려동물만"], combo["무장애만"], combo["둘 다"]) == (170, 88, 46, 26) else "FAIL", 330,
           f"없음 {combo['없음']} · 반려동물만 {combo['반려동물만']} · 무장애만 {combo['무장애만']} · 둘 다 {combo['둘 다']}", "170/88/46/26",
           "evidence/source_links_186.csv")
    ck.add("LNK-03", "연결 근거 = 같은 contentid(ID_RULE)", "PASS" if idr == n_links else "FAIL", n_links, f"{idr} · 계약 근거 {dict(cb)}", n_links,
           "evidence/source_links_186.csv", "서비스가 달라도 같은 contentid는 같은 장소라는 가정(어휘표 1행 비고) 위의 연결이다")
    accn = [r for r in lrows if r["source"] == "accessibility"]
    ck.add("LNK-04", "무장애 연결 72건의 이름 일치(보조 근거)", "PASS" if all(r["name_equal_nfc"] for r in accn) else "PARTIAL", len(accn),
           sum(r["name_equal_nfc"] for r in accn), len(accn), "evidence/source_links_186.csv", "반려동물 114건은 원천에 이름이 없어 이름 대조 불가")
    rows_lt.append({"link_type": "L1 확정 원천 연결", "predicate": "kogdt:hasSourceRecord(기준 레코드 제외)", "count": n_links,
                    "endpoints": f"TourAPI 장소 {n_lp}곳 → 무장애·반려동물 원천 레코드", "decision": "확정(식별자 규칙 ID_RULE)",
                    "is_identity": "아님(같은 장소의 다른 원천 레코드)", "evidence": "evidence/source_links_186.csv"})

    # ── L2 공유 참조 ──
    shared = []
    for pred in (VOC + "inAdminArea", VOC + "category", VOC + "crsStatus", "http://purl.org/dc/terms/isPartOf", PROV + "wasDerivedFrom"):
        edges = [(s, o) for s, o in g.pidx[pred] if o[0] == "I"]
        tgt = Counter(o[1] for s, o in edges)
        if not edges:
            continue
        top = tgt.most_common(1)[0]
        shared.append((pred, len(edges), len(tgt), top))
        rows_lt.append({"link_type": "L2 공유 참조(허브)", "predicate": curie(pred), "count": len(edges),
                        "endpoints": f"대상 노드 {len(tgt)}개 · 최대 진입 {top[1]}({curie(top[0])})", "decision": "해당 없음",
                        "is_identity": "아님 — 같은 행정구역·분류·데이터셋을 가리킬 뿐 개체 간 관계가 아님", "evidence": "evidence/entity_link_types.csv"})

    # ── L3 동일성 후보 ──
    cands = g.subjects_of_type(VOC + "MatchCandidate")
    mc = {x["candidate_id"]: x for x in read_csv(CON / "match_candidates.csv")}
    reviews = read_csv(CON / "match_reviews.csv")
    rev_by = Counter(x.get("candidate_id", "") for x in reviews)
    left_cnt = Counter(g.iris(c, VOC + "candidateLeft")[0] for c in cands)
    right_cnt = Counter(g.iris(c, VOC + "candidateRight")[0] for c in cands)

    def place_of(rec):
        ps = [s for s, p in g.rev.get(rec, []) if p == VOC + "hasSourceRecord" and s in pset]
        return ps[0] if ps else ""

    def lit(s, p):
        x = g.lits(s, p)
        return x[0][1] if x else ""

    def iri1(s, p):
        x = g.iris(s, p)
        return x[0] if x else ""

    beop = {x["beopjeong_code"]: x for x in read_csv(ROOT / "data/normalized/beopjeongdong_normalized.csv")}
    import json as _json
    traw = {x["contentid"]: x for x in _json.loads((ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json").read_text(encoding="utf-8"))["items"]}
    with open(ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv", encoding="utf-8-sig", newline="") as f:
        fraw = {r["BSN_LCNS_LEDG_NO"]: (r["SITE_Y"], r["SITE_X"]) for r in csv.DictReader(f)}
    fs_by_name = defaultdict(list)
    for p in places:
        if pds(p) == "foodservice":
            fs_by_name[nk(lit(p, SC + "name"))].append(p)
    crow = []
    for c in sorted(cands):
        cid = lit(c, "http://purl.org/dc/terms/identifier")
        L, R_ = iri1(c, VOC + "candidateLeft"), iri1(c, VOC + "candidateRight")
        pl, pr_ = place_of(L), place_of(R_)
        ln, rn = lit(pl, SC + "name"), lit(pr_, SC + "name")
        la, ra = lit(pl, SC + "address"), lit(pr_, SC + "address")
        try:
            d = haversine_m(float(lit(pl, SC + "latitude")), float(lit(pl, SC + "longitude")), float(lit(pr_, SC + "latitude")), float(lit(pr_, SC + "longitude")))
        except ValueError:
            d = None
        ds_ = float(lit(c, VOC + "distanceM") or "nan")
        try:
            lid, rid_ = L.rsplit("/", 1)[1], R_.rsplit("/", 1)[1]
            d_raw = haversine_m(float(traw[lid]["mapy"]), float(traw[lid]["mapx"]), float(fraw[rid_][0]), float(fraw[rid_][1]))
        except (KeyError, ValueError):
            d_raw = None
        same_name = fs_by_name.get(nk(ln), [])
        try:
            same_name_500 = sum(1 for q in same_name if haversine_m(float(lit(pl, SC + "latitude")), float(lit(pl, SC + "longitude")),
                                                                    float(lit(q, SC + "latitude")), float(lit(q, SC + "longitude"))) <= 500)
        except ValueError:
            same_name_500 = ""
        lc, rc = iri1(pl, VOC + "crsStatus").rsplit("/", 1)[-1], iri1(pr_, VOC + "crsStatus").rsplit("/", 1)[-1]
        lad, rad = iri1(pl, VOC + "inAdminArea").rsplit("/", 1)[-1], iri1(pr_, VOC + "inAdminArea").rsplit("/", 1)[-1]
        llev, rlev = beop.get(lad, {}).get("level", ""), beop.get(rad, {}).get("level", "")
        addr_prec_r = "시군구까지(동·도로명·번지 없음)" if re.fullmatch(r"\S+ \S+시", ra or "") or (ra or "").strip() in ("전북특별자치도 군산시",) else "상세 주소"
        c_ = mc.get(cid, {})
        reason_addr = addr_prec_r.startswith("시군구") or not c_.get("address_similarity")
        reason_crs = "unverified" in lc or "unverified" in rc
        reason_admin = llev != rlev or rlev == "sigungu"
        sim = difflib.SequenceMatcher(None, nk(ln), nk(rn)).ratio()
        amb_recomp = left_cnt[L] > 1 or right_cnt[R_] > 1
        crow.append({
            "candidate_id": cid, "candidate_iri": curie(c), "left_record": curie(L), "right_record": curie(R_), "left_place": curie(pl), "right_place": curie(pr_),
            "generation_basis": iri1(c, VOC + "matchBasis").rsplit("/", 1)[-1], "legacy_method": c_.get("legacy_method", ""),
            "left_name": ln, "right_name": rn, "name_similarity_stored": lit(c, VOC + "nameSimilarity"), "name_similarity_recomputed": round(sim, 3),
            "name_equal_normalized": nk(ln) == nk(rn),
            "distance_stored_m": ds_, "distance_raw_coords_m": round(d_raw, 3) if d_raw is not None else "",
            "distance_raw_rounded_equals_stored": (round(d_raw, 1) == ds_) if d_raw is not None else "",
            "distance_rdf_coords_m": round(d, 3) if d is not None else "", "distance_diff_m": round(d - ds_, 3) if d is not None else "",
            "left_crs": lc, "right_crs": rc, "left_address": la, "right_address": ra, "right_address_precision": addr_prec_r,
            "address_similarity_stored": c_.get("address_similarity", ""),
            "left_admin": lad, "left_admin_level": llev, "right_admin": rad, "right_admin_level": rlev,
            "admin_match_level": "동 수준 비교 불가(한쪽이 시군구 수준)" if "sigungu" in (llev, rlev) else ("같은 법정동" if lad == rad else "다른 법정동"),
            "left_category": iri1(pl, VOC + "category").rsplit("/", 1)[-1], "right_category": iri1(pr_, VOC + "category").rsplit("/", 1)[-1],
            "confidence_grade": iri1(c, VOC + "confidenceGrade").rsplit("/", 1)[-1], "ambiguous_stored": lit(c, VOC + "ambiguous"),
            "ambiguous_recomputed(한쪽이 다른 후보에도 나옴)": amb_recomp,
            "fs_places_same_name_total": len(same_name), "fs_places_same_name_within_500m": same_name_500,
            "legacy_method": c_.get("legacy_method", ""),
            "identity_decision": iri1(c, VOC + "identityDecision").rsplit("/", 1)[-1], "review_state": iri1(c, VOC + "reviewState").rsplit("/", 1)[-1],
            "decision_source": iri1(c, VOC + "decisionSource").rsplit("/", 1)[-1], "reviews_in_contract": rev_by.get(cid, 0),
            "reason1_address_not_comparable": reason_addr, "reason2_crs_unverified": reason_crs, "reason3_admin_not_comparable": reason_admin,
            "all_three_reasons": reason_addr and reason_crs and reason_admin,
            "sameAs_between_places": any(o == ("I", pr_) for o in g.objs(pl, OWL + "sameAs")) or any(o == ("I", pl) for o in g.objs(pr_, OWL + "sameAs")),
            "places_distinct": bool(pl and pr_ and pl != pr_),
            "audit_note": "병합·확정하지 않음. 이름·거리 휴리스틱만 있고 식별자·주소·법정동 근거가 없다",
        })
    write_csv(EVID / "match_candidates_47_review.csv", crow, list(crow[0].keys()))
    und = Counter(r["identity_decision"] for r in crow)
    ck.add("LNK-05", "동일성 후보 수·결정", "PASS" if len(crow) == 47 and und == {"UNDECIDED": 47} else "FAIL", 47, f"{len(crow)} · {dict(und)}", "47 · UNDECIDED 47",
           "evidence/match_candidates_47_review.csv")
    dd = [abs(r["distance_diff_m"]) for r in crow if r["distance_diff_m"] != ""]
    eq_raw = sum(1 for r in crow if r["distance_raw_rounded_equals_stored"] is True)
    ck.add("LNK-06", "후보 거리 재계산 — 원천 좌표(반올림 전) 하버사인을 0.1 m로 반올림 = 저장값", "PASS" if eq_raw == len(crow) else "FAIL", len(crow), eq_raw, len(crow),
           "evidence/match_candidates_47_review.csv")
    # 허용 상한을 반올림 규칙에서 유도한다(임의 임계값을 쓰지 않는다).
    #   좌표 소수 6자리 반올림 → 축마다 최대 0.5e-6도. 한 점의 위치 오차 ≤ sqrt(위도² + 경도²), 두 점이므로 2배.
    #   경도 1도의 길이는 cos(위도)에 비례 — SHACL 좌표 범위의 가장 남쪽(33도)을 써서 넉넉하게 잡는다.
    #   여기에 저장 거리의 0.1 m 반올림(±0.05 m)을 더한다.
    deg_m = math.pi / 180 * 6371008.8
    bound = 2 * math.hypot(0.5e-6 * deg_m, 0.5e-6 * deg_m * math.cos(math.radians(33.0))) + 0.05
    over = sum(1 for x in dd if x > bound)
    ck.add("LNK-06b", "같은 후보 거리를 RDF 좌표(소수 6자리)로 재계산 — 차이가 반올림 오차 상한 안", "PASS" if dd and not over else "FAIL", len(crow),
           f"최대 차 {max(dd):.3f} m · 상한 {bound:.3f} m 초과 {over}건", f"≤ {bound:.3f} m", "evidence/match_candidates_47_review.csv",
           "후보 거리는 원천 좌표로 계산해 0.1 m로 반올림한 값이고 그래프 좌표는 소수 6자리 반올림 값이라 두 값이 조금 다르다. "
           "상한 = 2×(한 점의 6자리 반올림 최대 오차) + 0.05 m. 좌표는 변환 없이 WGS84 도 단위로 가정한 하버사인(R=6,371,008.8 m)이다 — 좌표계 자체는 TourAPI만 선언돼 있다")
    sims = [(float(r["name_similarity_stored"]), r["name_similarity_recomputed"]) for r in crow]
    ck.add("LNK-07", "이름 유사도(저장값 vs 이 감사 재계산)", "INFO", len(crow),
           f"저장 1.0 {sum(1 for a, b in sims if a == 1.0)} · 재계산 1.0 {sum(1 for a, b in sims if b == 1.0)} · 정규화 이름 같음 {sum(r['name_equal_normalized'] for r in crow)}",
           evidence="evidence/match_candidates_47_review.csv", note="재계산은 이 감사의 SequenceMatcher(공백·괄호 제거) — 원래 계산식이 아님")
    three = Counter((r["reason1_address_not_comparable"], r["reason2_crs_unverified"], r["reason3_admin_not_comparable"]) for r in crow)
    ck.add("LNK-08", "미확정 세 이유(주소 비교 불가·좌표계 미확인·법정동 비교 불가)가 47쌍 모두에 해당", "PASS" if sum(r["all_three_reasons"] for r in crow) == 47 else "PARTIAL",
           47, f"셋 다 {sum(r['all_three_reasons'] for r in crow)} · 조합 {dict(three)}", 47, "evidence/match_candidates_47_review.csv")
    ck.add("LNK-09", "검토 이력·결정 근거", "PASS" if all(r["reviews_in_contract"] == 0 and r["decision_source"] == "NONE" for r in crow) else "FAIL", 47,
           f"검토 기록 {sum(r['reviews_in_contract'] for r in crow)} · match_reviews.csv 행 {len(reviews)} · decision_source {dict(Counter(r['decision_source'] for r in crow))}",
           "검토 0 · NONE", "evidence/match_candidates_47_review.csv", "검토 안 된 상태가 정상 기록됨 — 확정 근거 없음")
    amb = sum(str(r["ambiguous_stored"]).lower() == "true" for r in crow)
    amb2 = sum(r["ambiguous_recomputed(한쪽이 다른 후보에도 나옴)"] for r in crow)
    amb_rows = [r for r in crow if str(r["ambiguous_stored"]).lower() == "true"]
    ck.add("LNK-10", "ambiguous 표시 근거", "INFO", 47,
           f"저장 true {amb} · 47쌍 안에서 한쪽이 겹치는 후보 {amb2} · true인 후보: "
           + "; ".join(f"{r['candidate_id']} 같은 이름 식품접객업 {r['fs_places_same_name_total']}곳(500 m 안 {r['fs_places_same_name_within_500m']}) · {r['legacy_method']}" for r in amb_rows),
           evidence="evidence/match_candidates_47_review.csv",
           note="ambiguous는 47쌍 목록이 아니라 이전 매칭의 2순위 후보(legacy_method '2nd_score=100')에서 왔다 — 2순위 후보 목록은 계약에 없어 원래 판단을 재현할 수 없다")
    gr = Counter(r["confidence_grade"] for r in crow)
    rows_lt.append({"link_type": "L3 미확정 동일성 후보", "predicate": "kogdt:MatchCandidate(candidateLeft·candidateRight)", "count": len(crow),
                    "endpoints": "TourAPI 원천 레코드 ↔ 식품접객업 원천 레코드 (장소 노드끼리 직접 잇지 않음)", "decision": f"UNDECIDED {und['UNDECIDED']} · 등급 {dict(gr)}",
                    "is_identity": "아님 — 후보일 뿐", "evidence": "evidence/match_candidates_47_review.csv"})

    # ── L4 공간·조건 ──
    rels = g.subjects_of_type(VOC + "SpatialRelation")
    rstat = Counter((iri1(r, VOC + "relationType").rsplit("/", 1)[-1], iri1(r, VOC + "relationStatus").rsplit("/", 1)[-1], iri1(r, VOC + "crsStatus").rsplit("/", 1)[-1])
                    for r in rels)
    subj_ds = Counter(pds(iri1(r, VOC + "relationSubject")) for r in rels)
    obj_ds = Counter(pds(iri1(r, VOC + "relationObject")) for r in rels)
    n_by_place = Counter(iri1(r, VOC + "relationSubject") for r in rels)
    min_dist = {}
    for r in rels:
        sp = iri1(r, VOC + "relationSubject")
        d_ = float(lit(r, VOC + "distanceM"))
        min_dist[sp] = min(d_, min_dist.get(sp, d_))
    ev_bad = 0
    for r in rels:
        rk = lit(r, VOC + "rank")
        ev = lit(r, VOC + "evidence")
        m = re.search(r"(\d+)위", ev)
        if m and m.group(1) != rk:
            ev_bad += 1
    # 조건 PUBLIC_PARKING_WITHIN_300M과 관계 수 정합
    cons = Counter()
    obs = {(x["place_id"], x["condition"]): x for x in read_csv(CON / "condition_observations.csv")}
    for s in g.subjects_of_type(VOC + "ConditionAssertion"):
        if "/condition/PUBLIC_PARKING_WITHIN_300M" not in s:
            continue
        p = s.split("/condition/")[0]
        st = iri1(s, VOC + "conditionStatus").rsplit("/", 1)[-1]
        rsn = iri1(s, VOC + "reasonCode").rsplit("/", 1)[-1]
        o = obs.get((iri2pid.get(p, ""), "PUBLIC_PARKING_WITHIN_300M"), {})
        rv = str(o.get("raw_value", ""))
        m_n = re.match(r"\s*(\d+)", rv)
        m_d = re.search(r"최단\s*([\d.]+)\s*m", rv)
        n_rel = n_by_place.get(p, 0)
        dmin = min_dist.get(p)
        ok_n = m_n is not None and int(m_n.group(1)) == n_rel
        ok_d = (m_d is None and dmin is None) or (m_d is not None and dmin is not None and abs(float(m_d.group(1)) - dmin) <= 0.051)
        cons[(st, rsn, "관계 있음" if n_rel else "관계 없음",
              "관측 후보 수=관계 수" if ok_n else f"후보 수 불일치({rv[:20]} vs {n_rel})",
              "최단거리=최소 distanceM" if ok_d else "최단거리 불일치")] += 1
    sp_rows = [{"metric": "relationType/status/crs", "value": f"{k}", "count": v} for k, v in rstat.items()]
    sp_rows += [{"metric": "주어 장소 데이터셋", "value": k, "count": v} for k, v in subj_ds.items()]
    sp_rows += [{"metric": "목적 장소 데이터셋", "value": k, "count": v} for k, v in obj_ds.items()]
    sp_rows += [{"metric": "장소당 관계 수", "value": k, "count": v} for k, v in sorted(Counter(n_by_place.values()).items())]
    sp_rows += [{"metric": "조건 PUBLIC_PARKING_WITHIN_300M 상태·사유·관계·관측", "value": " / ".join(k), "count": v} for k, v in cons.most_common()]
    sp_rows += [{"metric": "evidence 문구의 'N위'와 rank 불일치", "value": "", "count": ev_bad}]
    write_csv(EVID / "spatial_relation_profile.csv", sp_rows, ["metric", "value", "count"])
    ck.add("LNK-11", "공간 관계 수·상태", "PASS" if len(rels) == 8499 and all(k[1] == "CANDIDATE" for k in rstat) else "FAIL", 8499,
           f"{len(rels)} · {dict(rstat)} · 주어 {dict(subj_ds)} · 목적 {dict(obj_ds)}", "8,499 · 전부 CANDIDATE", "evidence/spatial_relation_profile.csv")
    ck.add("LNK-12", "관계 evidence 문구의 순위가 rank와 같음", "PASS" if ev_bad == 0 else "FAIL", len(rels), f"불일치 {ev_bad}", 0, "evidence/spatial_relation_profile.csv",
           "문구가 ‘직선거리 1위’로 고정이면 rank 2·3 관계에서 틀린 진술이 된다")
    bad_cons = sum(v for k, v in cons.items() if not (k[3].startswith("관측 후보 수=") and k[4].startswith("최단거리=")))
    ck.add("LNK-13", "300m 공영주차장 조건의 관측값 = 그 장소의 공간 관계 수", "PASS" if bad_cons == 0 else "FAIL", sum(cons.values()), f"불일치 {bad_cons} · {dict(cons)}", 0,
           "evidence/spatial_relation_profile.csv")
    rows_lt.append({"link_type": "L4 공간 관계(근접 주차장 후보)", "predicate": "kogdt:SpatialRelation(relationSubject·relationObject)", "count": len(rels),
                    "endpoints": f"주어 장소 {len(n_by_place)}곳 → 공영주차장", "decision": "CANDIDATE(좌표계 미확인)", "is_identity": "아님 — 근접 후보",
                    "evidence": "evidence/spatial_relation_profile.csv"})
    ncond = len(g.subjects_of_type(VOC + "ConditionAssertion"))
    rows_lt.append({"link_type": "L4 조건 판정", "predicate": "kogdt:ConditionAssertion(장소 경로 아래 노드, prov:wasDerivedFrom 원천)", "count": ncond,
                    "endpoints": "장소 1곳 ↔ 원천 레코드 1~2개", "decision": "MET는 반려동물 4건뿐(RDF-29)", "is_identity": "아님", "evidence": "evidence/rdf_integrity_findings.csv"})

    # ── L5 확정 동일성 ──
    same = len(g.pidx.get(OWL + "sameAs", []))
    direct = Counter()
    for p in places:
        for pp, os in g.spo[p].items():
            for o in os:
                if o[0] == "I" and o[1] in pset and o[1] != p:
                    direct[curie(pp)] += 1
    ck.add("LNK-14", "owl:sameAs·장소↔장소 직접 연결", "PASS" if same == 0 and not direct else "FAIL", f"장소 {len(places)}", f"sameAs {same} · 직접 {sum(direct.values())} {dict(direct)}",
           "0 · 0", "evidence/entity_link_types.csv", "0은 ‘연결 없음’이 아니라 ‘확정 동일성 없음’ — 장소 사이 관계는 후보·공간 관계 노드를 거친다")
    rows_lt.append({"link_type": "L5 확정 동일성", "predicate": "owl:sameAs · 장소→장소 직접 술어", "count": same + sum(direct.values()), "endpoints": "", "decision": "없음",
                    "is_identity": "해당 없음", "evidence": "evidence/entity_link_types.csv"})
    write_csv(EVID / "entity_link_types.csv", rows_lt, ["link_type", "predicate", "count", "endpoints", "decision", "is_identity", "evidence"])

    # ── 연결 요소 ──
    def is_hub(iri):
        if not iri.startswith(BASE):
            return True
        return iri[len(BASE):].startswith(HUB_PREFIX)

    def components(include_hubs, kinds):
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for s, pmap in g.spo.items():
            if not s.startswith(BASE):
                continue
            for p, os in pmap.items():
                if p == RDF_TYPE:
                    continue
                if kinds and p not in kinds:
                    continue
                for o in os:
                    if o[0] != "I":
                        continue
                    if not include_hubs and (is_hub(o[1]) or is_hub(s)):
                        continue
                    union(s, o[1])
        for p in places:
            find(p)
        comp = defaultdict(set)
        for p in places:
            comp[find(p)].add(p)
        return comp

    cc_rows = []
    ENTITY = {VOC + "hasSourceRecord", VOC + "candidateLeft", VOC + "candidateRight", VOC + "relationSubject", VOC + "relationObject", OWL + "sameAs"}
    for label, hubs, kinds in (("허브 포함(모든 IRI 연결)", True, None), ("허브 제외(행정구역·개념·데이터셋·산출물 노드 제외)", False, None),
                               ("개체 연결만(원천 연결·후보·공간 관계)", False, ENTITY)):
        comp = components(hubs, kinds)
        multi = [c for c in comp.values() if len(c) > 1]
        sizes = Counter(len(c) for c in comp.values())
        big = max(comp.values(), key=len)
        mix = Counter(tuple(sorted({pds(x) for x in c})) for c in multi)
        cc_rows.append({"view": label, "places": len(places), "components_with_places": len(comp), "isolated_places": sizes.get(1, 0),
                        "components_with_2plus_places": len(multi), "largest_component_places": len(big),
                        "size_distribution": "; ".join(f"{k}곳×{v}" for k, v in sorted(sizes.items())[:12]) + (" …" if len(sizes) > 12 else ""),
                        "dataset_mix_of_multi": "; ".join(f"{'+'.join(k)} {v}" for k, v in mix.most_common(6))})
    write_csv(EVID / "connected_components.csv", cc_rows, list(cc_rows[0].keys()))
    for i, r in enumerate(cc_rows, start=15):
        ck.add(f"LNK-{i}", f"연결 요소 — {r['view']}", "INFO", f"장소 {r['places']}",
               f"요소 {r['components_with_places']} · 고립 장소 {r['isolated_places']} · 2곳 이상 요소 {r['components_with_2plus_places']} · 최대 {r['largest_component_places']}곳",
               evidence="evidence/connected_components.csv", note=r["dataset_mix_of_multi"])
    ck.save()


if __name__ == "__main__":
    main()
