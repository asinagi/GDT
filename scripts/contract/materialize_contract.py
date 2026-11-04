"""
scripts/contract/materialize_contract.py
-----------------------------------------
S2-B1: 데이터 계약(scripts/contract/jdt_contract.py)을 실제 데이터에 적용해 data/contract/에 계약 산출물을 만든다.
마이그레이션 계획 M1~M7만 수행한다. 원본·정규화·정제·매핑 파일은 읽기만 한다.

출력(data/contract/)
  M1  source_records.csv                원천 레코드(활성)
      source_records_out_of_scope.csv   군산 범위 밖으로 분리한 원천 레코드와 제외 근거
  M2  places.csv                        장소(병합 전, 기준 원천 레코드 1개당 1곳)
      place_source_links.csv            장소–원천 레코드 연결(ANCHOR, SHARED_CONTENT_ID)
      parking_id_registry.csv           주차장 ID 등록부(기존 parking_id를 자연키에 고정. 주차장 원천 레코드·장소 ID는 이 ID를 쓴다)
  M3  id_repair_log.csv                 손상 식별자 복구 기록
      repaired/place_match_candidates.repaired.csv, repaired/place_match_k1_recheck.repaired.csv
  M4  match_evaluations.csv             매칭 평가 이력(평가함·평가 안 함)
      match_candidates.csv              동일성 후보(사람 승인 전 UNDECIDED)
  M5  match_reviews.csv                 사람 검토 기록 양식(빈 표)
  M6  condition_observations.csv        원천 레코드별 조건 관측
      condition_assertions.csv          장소 단위 조건 판정(적용 대상 장소만)
      condition_coverage.csv            조건별 적용 대상·제외·상태 합계
  M7  spatial_relations.csv             주차장 근접 공간 관계
  M9  legacy/canonical_place_id_map.csv 구형 canonical_place_id → 공식 장소 대응(동일성 확정 아님, S2-B2)
      manifest.json                     계약 버전, 입력·출력 해시, 생성 방법, 건수

사용: py -I -X utf8 scripts/contract/materialize_contract.py
      --bootstrap-registry    등록부 파일이 없을 때만 현재 parking_id로 처음 만든다(이미 있으면 거부)
      --register-new-parking  정제본에 새로 생긴 주차장에 다음 번호를 주고 등록부에 추가한다(기존 행은 그대로)
등록부에 대응하지 않는 주차장 행이 있으면 멈춘다. ID를 조용히 새로 매기지 않는다.
"""

import argparse
import csv
import hashlib
import io
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402

OUT = ROOT / "data" / "contract"
REGISTRY = OUT / "parking_id_registry.csv"
COMMAND = "py -I -X utf8 scripts/contract/materialize_contract.py"
INPUTS = {
    "clean.tourapi": "data/clean/tour_spots.csv",
    "clean.accessibility": "data/clean/accessibility.csv",
    "clean.pettour": "data/clean/pet_tour.csv",
    "clean.foodservice": "data/clean/foodservice.csv",
    "clean.parking": "data/clean/parking.csv",
    "nearby": "data/mapped/parking_nearby_candidates.csv",
    "candidates": "docs/data_audit/place_match_candidates.csv",
    "recheck": "data/review/place_match_k1_recheck.csv",
    "mapping": "data/mapped/tourapi_foodservice_mapping.csv",
    "canonical": "data/mapped/canonical_places.csv",
    "pet_review": "data/review/pet_tour_review.csv",
    "scope_review": "data/review/gunsan_scope_review.csv",
    "pet_normalized": "data/normalized/tourapi_gunsan_pet_normalized.json",
    "tourapi_legacy_gunsan": "data/normalized/tourapi_gunsan_normalized.csv",
    "foodservice_raw_gunsan": "data/raw/foodservice/foodservice_gunsan_raw.csv",
}
CONDITIONS_FIXED = ["PET_ACCOMPANY", "PUBLIC_PARKING_WITHIN_300M", "OPERATING_HOURS"]
DATASET_TO_SOURCE = {"DS-TOURAPI": "tourapi", "DS-FOODSERVICE": "foodservice"}
DISTANCE_METHOD = "haversine 대원거리(R=6,371,008.8m), 정제본 lat·lng(소수 6자리) 사용"


# ───────────────────────── 입출력 ─────────────────────────
def read_csv(rel):
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_text(fields, rows) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n", extrasaction="raise")
    w.writeheader()
    w.writerows(rows)
    return "﻿" + buf.getvalue()


def csv_rows(text: str) -> int:
    """CSV 행 수(셀 안 줄바꿈을 고려)."""
    return sum(1 for _ in csv.reader(io.StringIO(text.lstrip("\ufeff")))) - 1


def sha256_lf(path: Path) -> str:
    """줄바꿈을 LF로 맞춘 내용 해시. 체크아웃 환경(CRLF/LF)과 무관하게 같은 값을 준다."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_inputs() -> dict:
    data = {k: read_csv(v) for k, v in INPUTS.items() if v.endswith(".csv")}
    with open(ROOT / INPUTS["pet_normalized"], encoding="utf-8") as f:
        data["pet_normalized"] = json.load(f)
    data["registry"] = read_csv(REGISTRY.relative_to(ROOT).as_posix()) if REGISTRY.exists() else None
    return data


def known_id_sets(data) -> dict:
    """손상 식별자 대조용 원천 식별자 집합과 그 근거 파일."""
    sets = {
        "tourapi": ({r["content_id"] for r in data["clean.tourapi"]} | {r["source_id"] for r in data["tourapi_legacy_gunsan"]},
                    "정제본 tour_spots.csv + 구 군산 정규화본 tourapi_gunsan_normalized.csv"),
        "accessibility": ({r["content_id"] for r in data["clean.accessibility"]}, "정제본 accessibility.csv"),
        "pettour": ({str(x.get("contentid")) for x in data["pet_normalized"]},
                    "반려동물 조회 결과 tourapi_gunsan_pet_normalized.json"),
        "foodservice": ({r["BSN_LCNS_LEDG_NO"] for r in data["foodservice_raw_gunsan"]},
                        "군산 원천 foodservice_gunsan_raw.csv의 BSN_LCNS_LEDG_NO"),
        "parking": ({r["content_id"] for r in data["clean.parking"]}, "정제본 parking.csv"),
    }
    return sets


def shuffled(rows, seed, salt):
    rows = list(rows)
    if seed is not None:
        random.Random(f"{seed}|{salt}").shuffle(rows)
    return rows


# ───────────────────────── 주차장 ID 등록부 ─────────────────────────
def bootstrap_registry(parking_rows) -> list:
    reg = []
    for r in parking_rows:
        reg.append({"parking_id": r["content_id"], "source_natural_id": C.normalize_source_id(r["source_id"]),
                    "name_key": C.text_key(r["name"]), "address_key": C.text_key(r["addr"]),
                    "name": r["name"], "address": r["addr"], "registry_status": "ACTIVE",
                    "registered_from": "data/normalized/parking_gunsan_normalized.csv(데이터기준일자 2026-04-17)",
                    "registration_rule": "BOOTSTRAP_EXISTING_ID: 2026-11-03 등록부 생성 때 기존 parking_id를 그대로 고정"})
    return sorted(reg, key=lambda x: x["parking_id"])


def parking_id_map(parking_rows, registry) -> dict:
    """P4 정제본의 parking_id → 등록부 ID. 모두 MATCHED여야 한다(NEW·AMBIGUOUS는 등록 절차가 필요)."""
    res = C.resolve_parking_ids(parking_incoming(parking_rows), registry)
    bad = [(r["content_id"], x["resolution"]) for r, x in zip(parking_rows, res) if x["resolution"] != "MATCHED"]
    if bad:
        raise SystemExit(f"주차장 등록부에 대응하지 않는 행: {bad[:5]} — 새 행이면 --register-new-parking, "
                         f"모호하면 등록부를 사람이 확인한다")
    return {r["content_id"]: x["parking_id"] for r, x in zip(parking_rows, res)}


def parking_incoming(parking_rows) -> list:
    return [{"source_natural_id": r["source_id"], "name": r["name"], "address": r["addr"]} for r in parking_rows]


def record_id(src, row, pmap) -> str:
    """원천 레코드 식별자. 주차장은 정제본의 행 순서 번호 대신 등록부 ID를 쓴다."""
    return pmap[row["content_id"]] if src == "parking" else row["content_id"]


# ───────────────────────── M1·M2 원천 레코드·장소 ─────────────────────────
def clean_rows(data, seed):
    return {src: shuffled(data[f"clean.{src}"], seed, src) for src in C.SOURCES}


def build_source_records(data, pmap, seed=None):
    rows = []
    for src, recs in clean_rows(data, seed).items():
        for r in recs:
            sid = record_id(src, r, pmap)
            kind, _ = C.diagnose_source_id(sid, src)
            if kind != "OK":
                raise SystemExit(f"정제본 식별자 형식 위반: {src} {sid} {kind}")
            rows.append({"source_record_key": C.source_record_key(src, sid), "source": src,
                         "source_id": sid, "dataset_id": C.SOURCES[src]["dataset_id"],
                         "source_natural_id": r["source_id"], "clean_file": f"data/clean/{C.SOURCES[src]['clean']}",
                         "clean_row_id": r["content_id"], "lifecycle": "PRESENT", "name": r["name"],
                         "clean_row_sha1": hashlib.sha1(json.dumps(r, ensure_ascii=False, sort_keys=True)
                                                        .encode("utf-8")).hexdigest()})
    rows.sort(key=lambda x: x["source_record_key"])
    oos = []
    for r in data["pet_review"]:
        if r.get("review_reason") == "SCOPE_out_of_gunsan":
            oos.append({"source_record_key": C.source_record_key("pettour", r["content_id"]), "source": "pettour",
                        "source_id": r["content_id"], "dataset_id": C.SOURCES["pettour"]["dataset_id"],
                        "lifecycle": "OUT_OF_SCOPE", "name": r["name"], "exclusion_reason": r["review_reason"],
                        "evidence_file": INPUTS["pet_review"],
                        "evidence_detail": f"조회 결과 pet_data_status={r.get('pet_data_status', '')}; 연결 대상 TourAPI 장소가 군산 범위 밖"})
    for r in data["scope_review"]:
        src = {"TourAPI": "tourapi", "Accessibility": "accessibility"}[r["dataset"]]
        oos.append({"source_record_key": C.source_record_key(src, r["contentid"]), "source": src,
                    "source_id": r["contentid"], "dataset_id": C.SOURCES[src]["dataset_id"],
                    "lifecycle": "OUT_OF_SCOPE", "name": r["title"], "exclusion_reason": "GUNSAN_SCOPE_CONFLICT",
                    "evidence_file": INPUTS["scope_review"], "evidence_detail": r["reason"]})
    oos.sort(key=lambda x: x["source_record_key"])
    return rows, oos


def build_places_and_links(data, pmap, seed=None):
    recs = clean_rows(data, seed)
    places, links = [], []
    for src in C.ANCHOR_PRECEDENCE:
        for r in recs[src]:
            sid = record_id(src, r, pmap)
            pid = C.place_id_for(src, sid)
            places.append({"place_id": pid, "anchor_source_record_key": C.source_record_key(src, sid),
                           "anchor_source": src, "place_status": "ACTIVE", "name": r["name"],
                           "k5_skos_concept_id": r["k5_skos_concept_id"], "k5_skos_label_ko": r["k5_skos_label_ko"],
                           "area_code": r["area_code"], "k1_code_level": r["k1_code_level"], "addr": r["addr"],
                           "lat": r["lat"], "lng": r["lng"], "routable": r["routable"], "k2_crs_status": r["k2_crs_status"],
                           "place_iri": C.iri("place", source=src, source_id=sid)})
            links.append({"place_id": pid, "source_record_key": C.source_record_key(src, sid),
                          "link_basis": "ANCHOR", "decision_source": "ID_RULE", "link_status": "ACTIVE",
                          "evidence": "기준 원천 레코드"})
    place_ids = {p["place_id"] for p in places}
    orphans = []
    for src, anchor in C.ATTRIBUTE_SOURCES.items():
        for r in recs[src]:
            a_src, a_id = C.anchor_for(src, r["content_id"])
            pid = C.place_id_for(a_src, a_id)
            key = C.source_record_key(src, r["content_id"])
            if pid not in place_ids:
                orphans.append(key)
                continue
            links.append({"place_id": pid, "source_record_key": key, "link_basis": "SHARED_CONTENT_ID",
                          "decision_source": "ID_RULE", "link_status": "ACTIVE",
                          "evidence": f"{anchor} contentid {a_id}와 같은 식별자"})
    counts = Counter(l["place_id"] for l in links)
    for p in places:
        p["source_record_count"] = counts[p["place_id"]]
    places.sort(key=lambda x: x["place_id"])
    links.sort(key=lambda x: (x["place_id"], x["source_record_key"]))
    return places, links, orphans


# ───────────────────────── M3 식별자 복구 ─────────────────────────
ID_COLUMNS = {"left_id": "left_dataset", "right_id": "right_dataset"}


def build_id_repairs(data):
    sets = known_id_sets(data)
    log, copies = [], {}
    for key in ("candidates", "recheck"):
        rel = INPUTS[key]
        out_rows = []
        for i, r in enumerate(data[key]):
            row = dict(r)
            for col, ds_col in ID_COLUMNS.items():
                src = C.LEGACY_SOURCE_NAME.get(r[ds_col])
                if not src:
                    raise SystemExit(f"알 수 없는 데이터셋 이름: {r[ds_col]}")
                v = r[col]
                if v == "" and col == "right_id" and r.get("status") == "NO_MATCH":
                    continue
                ids, evidence = sets[src]
                kind, fix = C.diagnose_source_id(v, src, ids)
                if kind == "OK":
                    continue
                status = "REPAIRED" if kind == "FLOAT_SUFFIX_REPAIRABLE" else "UNRESOLVED"
                if status == "REPAIRED":
                    row[col] = fix
                log.append({"file": rel, "row": i + 2, "column": col, "source": src, "raw_value": v,
                            "repaired_value": fix if status == "REPAIRED" else "", "damage": kind, "status": status,
                            "evidence": f"정수부가 {evidence}에 있음" if status == "REPAIRED" else "원천 식별자와 일치하지 않음"})
            out_rows.append(row)
        copies[key] = (list(data[key][0].keys()), out_rows)
    log.sort(key=lambda x: (x["file"], x["row"], x["column"]))
    return log, copies


# ───────────────────────── M4 매칭 평가·후보 ─────────────────────────
def build_matching(data, repaired_candidates, seed=None):
    tour = clean_rows(data, seed)["tourapi"]
    mapping = {r["tourapi_source_id"]: r for r in shuffled(data["mapping"], seed, "mapping")}
    canon = {(r["tourapi_source_id"], r["foodservice_source_id"]): r["canonical_place_id"] for r in data["canonical"]}
    cand_by_pair = {}
    for r in repaired_candidates:
        if r["right_dataset"] == "DS-FOODSERVICE":
            cand_by_pair[(r["left_id"], r["right_id"])] = r
            cand_by_pair.setdefault((r["left_id"], "*"), r)
    evaluations, candidates = [], []
    src_map = C.LEGACY_ARTIFACTS["data/mapped/tourapi_foodservice_mapping.csv"]
    for t in tour:
        if t["k5_skos_concept_id"] != "JDT:food":
            continue
        subject = C.source_record_key("tourapi", t["content_id"])
        eid = C.evaluation_id(subject, "foodservice")
        m = mapping.get(t["content_id"])
        if m is None:
            evaluations.append({"evaluation_id": eid, "subject_record": subject, "target_source": "foodservice",
                                "evaluation_state": "NOT_EVALUATED", "outcome": "", "candidate_count_recorded": "",
                                "method": "", "legacy_mapping_status": "", "legacy_candidate_status": "",
                                "legacy_source": "", "legacy_recorded_on": "",
                                "note": "S1-A 범위 복구로 추가된 음식점. 휴리스틱 매칭을 실행하지 않음"})
            continue
        fs_id = m["foodservice_source_id"]
        c_row = cand_by_pair.get((t["content_id"], fs_id)) if fs_id else cand_by_pair.get((t["content_id"], "*"))
        if c_row is None:
            raise SystemExit(f"후보 파일에 없는 매핑 행: {t['content_id']}")
        model = C.map_legacy_status(c_row["status"], c_row["match_method"])
        if m["match_status"] in C.LEGACY_STATUS_MAP:
            m_model = C.map_legacy_status(m["match_status"], m["match_reason"])
            for f in ("relation_kind", "confidence_grade", "ambiguous", "identity_decision"):
                if m_model[f] != model[f]:
                    raise SystemExit(f"두 구형 파일의 상태가 새 모델에서 다름: {t['content_id']} {f}")
        outcome = "CANDIDATE_FOUND" if fs_id else "NO_CANDIDATE"
        note = ("구형 파일 기준 2순위 후보가 같은 점수였으나 그 후보는 기록되지 않음" if model["ambiguous"] == "Y" else "")
        evaluations.append({"evaluation_id": eid, "subject_record": subject, "target_source": "foodservice",
                            "evaluation_state": "EVALUATED", "outcome": outcome,
                            "candidate_count_recorded": "1" if fs_id else "0", "method": m["match_reason"],
                            "legacy_mapping_status": m["match_status"], "legacy_candidate_status": c_row["status"],
                            "legacy_source": f"{INPUTS['mapping']}; {INPUTS['candidates']}",
                            "legacy_recorded_on": src_map["date"], "note": note})
        if not fs_id:
            continue
        right = C.source_record_key("foodservice", fs_id)
        candidates.append({
            "candidate_id": C.pair_id(subject, right, "IDENTITY_CANDIDATE"), "evaluation_id": eid,
            "left_record": subject, "right_record": right, **{k: model[k] for k in (
                "relation_kind", "basis", "confidence_grade", "ambiguous", "identity_decision", "decision_source",
                "review_state", "reviewer", "reviewed_at")},
            "distance_m": m["distance_m"], "name_similarity": m["name_similarity"],
            "address_similarity": m["address_similarity"], "legacy_score": m["match_score"],
            "legacy_mapping_status": m["match_status"], "legacy_candidate_status": c_row["status"],
            "legacy_method": c_row["match_method"],
            "legacy_status_note": C.LEGACY_STATUS_NOTES.get(m["match_status"], C.LEGACY_STATUS_NOTES.get(c_row["status"], "")),
            "legacy_canonical_place_id": canon.get((t["content_id"], fs_id), "")})
    evaluations.sort(key=lambda x: x["subject_record"])
    candidates.sort(key=lambda x: x["candidate_id"])
    return evaluations, candidates


# ───────────────────────── M6 조건 ─────────────────────────
def accessibility_features(data):
    return sorted(c[4:-4] for c in data["clean.accessibility"][0] if c.startswith("acc_") and c.endswith("_raw"))


def condition_names(data):
    return [f"ACCESSIBILITY.{f}" for f in accessibility_features(data)] + CONDITIONS_FIXED


def build_conditions(data, pmap, places, links, seed=None):
    recs = clean_rows(data, seed)
    by_key = {C.source_record_key(src, record_id(src, r, pmap)): (src, r) for src, rs in recs.items() for r in rs}
    place_of = {l["source_record_key"]: l["place_id"] for l in links}
    nearby = defaultdict(list)
    for n in shuffled(data["nearby"], seed, "nearby"):
        nearby[C.place_id_for(DATASET_TO_SOURCE[n["place_dataset"]], n["place_id"])].append(n)
    feats = accessibility_features(data)
    obs = []

    def add(place_id, cond, source_key, c):
        obs.append({"observation_id": C.observation_id(place_id, cond, source_key), "place_id": place_id,
                    "condition": cond, "source_record_key": source_key, "source_field": c["source_field"],
                    "raw_value": c["raw_value"], "status": c["status"], "reason": c["reason"], "qualifier": c["qualifier"]})

    for key, (src, r) in by_key.items():
        pid = place_of[key]
        if src == "accessibility":
            for f in feats:
                add(pid, f"ACCESSIBILITY.{f}", key, C.accessibility_condition(r, f))
        elif src == "pettour":
            add(pid, "PET_ACCOMPANY", key, C.tourapi_pet_condition(r))
        elif src == "foodservice":
            add(pid, "PET_ACCOMPANY", key, C.foodservice_pet_condition(r))
        elif src == "parking":
            add(pid, "OPERATING_HOURS", key, C.hours_condition("parking", r))
        if src in ("tourapi", "foodservice") and r["routable"] == "Y":
            c = C.parking_condition(r, src, nearby.get(pid, []))
            c["source_field"] = "spatial_relations(parking_nearby_candidates.csv)"
            add(pid, "PUBLIC_PARKING_WITHIN_300M", key, c)
    obs.sort(key=lambda o: (o["place_id"], o["condition"], o["source_record_key"]))

    obs_by = defaultdict(list)
    for o in obs:
        obs_by[(o["place_id"], o["condition"])].append(o)
    names = condition_names(data)
    assertions, coverage_counts = [], defaultdict(Counter)
    for p in places:
        for cond in names:
            if not C.is_applicable(cond, p["anchor_source"]):
                continue
            o = obs_by.get((p["place_id"], cond), [])
            reason = C.NO_OBSERVATION_REASON.get((C.condition_group(cond), p["anchor_source"]), "")
            if not o and not reason:
                raise SystemExit(f"관측도 사유도 없는 조건: {p['place_id']} {cond}")
            res = C.resolve_condition(o, reason)
            assertions.append({"place_id": p["place_id"], "condition": cond, **res})
            coverage_counts[cond][res["status"]] += 1
    place_types = Counter(p["anchor_source"] for p in places)
    coverage = []
    for cond in names:
        rule = C.CONDITION_APPLICABILITY[C.condition_group(cond)]
        applicable = sum(place_types[t] for t in rule["applies_to"])
        excluded = sum(n for t, n in place_types.items() if t not in rule["applies_to"])
        st = coverage_counts[cond]
        coverage.append({"condition": cond, "applies_to": ";".join(rule["applies_to"]),
                         "applicable_places": applicable,
                         **{f"applicable_{t}": place_types[t] if t in rule["applies_to"] else 0 for t in C.ANCHOR_PRECEDENCE},
                         "excluded_places": excluded,
                         "excluded_reason": "; ".join(f"{t}: {why}" for t, why in rule["excluded"].items()),
                         **{s: st[s] for s in C.CONDITION_STATUS},
                         "status_sum": sum(st.values()), "sum_matches_applicable": "Y" if sum(st.values()) == applicable else "N"})
    return obs, assertions, coverage


# ───────────────────────── M7 공간 관계 ─────────────────────────
def build_spatial(data, pmap, seed=None):
    rels = []
    producer = C.LEGACY_ARTIFACTS["data/mapped/parking_nearby_candidates.csv"]["producer"]
    for n in shuffled(data["nearby"], seed, "nearby"):
        src = DATASET_TO_SOURCE[n["place_dataset"]]
        subject_key = C.source_record_key(src, n["place_id"])
        object_key = C.source_record_key("parking", pmap[n["parking_id"]])
        model = C.map_legacy_status(n["relation_status"])
        rels.append({"relation_id": C.pair_id(subject_key, object_key, "SPATIAL_NEARBY"),
                     "subject_place_id": C.place_id_for(src, n["place_id"]),
                     "object_place_id": C.place_id_for("parking", pmap[n["parking_id"]]),
                     "relation_kind": model["relation_kind"], "relation_type": n["relation_type"],
                     "relation_status": n["relation_status"], "distance_m": n["distance_m"],
                     "distance_method": DISTANCE_METHOD, "radius_m": C.PARKING_RADIUS_M, "rank": n["rank"],
                     "crs_status": n["distance_confidence"], "source_file": INPUTS["nearby"], "producer": producer,
                     "evidence": f"반경 {C.PARKING_RADIUS_M}m 안 공영주차장 중 직선거리 {n['rank']}위(장소당 최대 3곳). 전용·이용 가능 여부 미확인"})
    rels.sort(key=lambda x: (x["subject_place_id"], int(x["rank"]), x["object_place_id"]))
    return rels


# ───────────────────────── M9 구형 장소 ID 대응 ─────────────────────────
def build_legacy_id_map(data, candidates):
    """구형 canonical_place_id → 공식 장소. 구형 파일이 합친 두 레코드는 두 장소로 두고 후보 상태를 함께 적는다."""
    pair = {(c["left_record"], c["right_record"]): c for c in candidates}
    rows = []
    for r in data["canonical"]:
        sides = [("tourapi", r["tourapi_source_id"])] + ([("foodservice", r["foodservice_source_id"])]
                                                          if r["foodservice_source_id"] else [])
        keys = [C.source_record_key(src, sid) for src, sid in sides]
        merged = len(keys) == 2
        cand = pair.get(tuple(keys)) if merged else None
        if merged and cand is None:
            raise SystemExit(f"구형 병합에 대응하는 후보가 없음: {r['canonical_place_id']}")
        for (src, sid), key in zip(sides, keys):
            rows.append({"legacy_canonical_place_id": r["canonical_place_id"], "legacy_match_status": r["match_status"],
                         "legacy_source_count": r["source_count"], "source_record_key": key,
                         "place_id": C.place_id_for(src, sid),
                         "correspondence": "MERGED_WITHOUT_APPROVAL" if merged else "SINGLE_RECORD",
                         "candidate_id": cand["candidate_id"] if cand else "",
                         "identity_decision": cand["identity_decision"] if cand else "",
                         "note": ("구형 파일이 사람 승인 없이 합친 두 레코드. 공식 장소 마스터에서는 두 장소이며 같은 장소로 확정하지 않는다"
                                  if merged else "구형 장소가 원천 레코드 하나만 가리킴")})
    rows.sort(key=lambda x: (x["legacy_canonical_place_id"], x["source_record_key"]))
    return rows


# ───────────────────────── 전체 ─────────────────────────
FIELDS = {
    "source_records.csv": ["source_record_key", "source", "source_id", "dataset_id", "source_natural_id", "clean_file",
                           "clean_row_id", "lifecycle", "name", "clean_row_sha1"],
    "source_records_out_of_scope.csv": ["source_record_key", "source", "source_id", "dataset_id", "lifecycle", "name",
                                        "exclusion_reason", "evidence_file", "evidence_detail"],
    "places.csv": ["place_id", "anchor_source_record_key", "anchor_source", "place_status", "name", "k5_skos_concept_id",
                   "k5_skos_label_ko", "area_code", "k1_code_level", "addr", "lat", "lng", "routable", "k2_crs_status",
                   "place_iri", "source_record_count"],
    "place_source_links.csv": ["place_id", "source_record_key", "link_basis", "decision_source", "link_status", "evidence"],
    "parking_id_registry.csv": C.PARKING_REGISTRY_FIELDS,
    "id_repair_log.csv": ["file", "row", "column", "source", "raw_value", "repaired_value", "damage", "status", "evidence"],
    "match_evaluations.csv": ["evaluation_id", "subject_record", "target_source", "evaluation_state", "outcome",
                              "candidate_count_recorded", "method", "legacy_mapping_status", "legacy_candidate_status",
                              "legacy_source", "legacy_recorded_on", "note"],
    "match_candidates.csv": ["candidate_id", "evaluation_id", "left_record", "right_record", "relation_kind", "basis",
                             "confidence_grade", "ambiguous", "identity_decision", "decision_source", "review_state",
                             "reviewer", "reviewed_at", "distance_m", "name_similarity", "address_similarity",
                             "legacy_score", "legacy_mapping_status", "legacy_candidate_status", "legacy_method",
                             "legacy_status_note", "legacy_canonical_place_id"],
    "match_reviews.csv": C.REVIEW_FIELDS,
    "condition_observations.csv": ["observation_id", "place_id", "condition", "source_record_key", "source_field",
                                   "raw_value", "status", "reason", "qualifier"],
    "condition_assertions.csv": ["place_id", "condition", "status", "reason", "qualifier", "conflict", "resolution_rule",
                                 "observation_count", "observation_ids"],
    "condition_coverage.csv": ["condition", "applies_to", "applicable_places", "applicable_tourapi",
                               "applicable_foodservice", "applicable_parking", "excluded_places", "excluded_reason",
                               "MET", "NOT_MET", "INDETERMINATE", "NO_INFORMATION", "NOT_COLLECTED", "status_sum",
                               "sum_matches_applicable"],
    "spatial_relations.csv": ["relation_id", "subject_place_id", "object_place_id", "relation_kind", "relation_type",
                              "relation_status", "distance_m", "distance_method", "radius_m", "rank", "crs_status",
                              "source_file", "producer", "evidence"],
    "legacy/canonical_place_id_map.csv": ["legacy_canonical_place_id", "legacy_match_status", "legacy_source_count",
                                          "source_record_key", "place_id", "correspondence", "candidate_id",
                                          "identity_decision", "note"],
}


def build_all(data, seed=None) -> dict:
    """모든 산출물을 메모리에서 만든다. {상대 경로: CSV 문자열}."""
    registry = data["registry"]
    if registry is None:
        raise SystemExit("주차장 ID 등록부가 없다. 처음 한 번만 --bootstrap-registry로 만든다")
    pmap = parking_id_map(data["clean.parking"], registry)
    src_rows, oos = build_source_records(data, pmap, seed)
    places, links, orphans = build_places_and_links(data, pmap, seed)
    if orphans:
        raise SystemExit(f"기준 장소가 없는 보조 원천 레코드: {orphans[:5]}")
    repair_log, copies = build_id_repairs(data)
    evaluations, candidates = build_matching(data, copies["candidates"][1], seed)
    obs, assertions, coverage = build_conditions(data, pmap, places, links, seed)
    spatial = build_spatial(data, pmap, seed)
    tables = {"source_records.csv": src_rows, "source_records_out_of_scope.csv": oos, "places.csv": places,
              "place_source_links.csv": links, "parking_id_registry.csv": registry, "id_repair_log.csv": repair_log,
              "match_evaluations.csv": evaluations, "match_candidates.csv": candidates, "match_reviews.csv": [],
              "condition_observations.csv": obs, "condition_assertions.csv": assertions,
              "condition_coverage.csv": coverage, "spatial_relations.csv": spatial,
              "legacy/canonical_place_id_map.csv": build_legacy_id_map(data, candidates)}
    out = {name: csv_text(FIELDS[name], rows) for name, rows in tables.items()}
    out["repaired/place_match_candidates.repaired.csv"] = csv_text(*copies["candidates"])
    out["repaired/place_match_k1_recheck.repaired.csv"] = csv_text(*copies["recheck"])
    return out


def manifest(outputs: dict) -> str:
    inputs = []
    for key, rel in sorted(INPUTS.items(), key=lambda x: x[1]):
        p = ROOT / rel
        rows = None if rel.endswith(".json") else len(read_csv(rel))
        inputs.append({"path": rel, "sha256_lf": sha256_lf(p), "rows": rows})
    outs = []
    for name, text in sorted(outputs.items()):
        data = text.encode("utf-8")
        outs.append({"path": f"data/contract/{name}", "sha256": hashlib.sha256(data).hexdigest(),
                     "rows": csv_rows(text)})
    m = {"contract_version": C.CONTRACT_VERSION, "contract_definition": "scripts/contract/jdt_contract.py",
         "contract_document": "docs/data_design/13_data_contract_v1.md",
         "generated_by": "scripts/contract/materialize_contract.py", "command": COMMAND,
         "migration_steps": ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M9"],
         "notes": ["입력 해시는 줄바꿈을 LF로 맞춘 내용 해시(sha256_lf)다.",
                   "출력은 LF·UTF-8(BOM)로 쓰며 .gitattributes에서 줄바꿈 변환을 끈다.",
                   "실행 시각은 기록하지 않는다(같은 입력이면 같은 매니페스트)."],
         "inputs": inputs, "outputs": outs}
    return json.dumps(m, ensure_ascii=False, indent=1) + "\n"


def main():
    ap = argparse.ArgumentParser(description="S2-B1 데이터 계약 산출물 생성")
    ap.add_argument("--bootstrap-registry", action="store_true")
    ap.add_argument("--register-new-parking", action="store_true")
    args = ap.parse_args()
    data = load_inputs()
    if args.bootstrap_registry:
        if data["registry"] is not None:
            raise SystemExit("등록부가 이미 있다. 기존 ID를 다시 매기지 않는다")
        data["registry"] = bootstrap_registry(data["clean.parking"])
        print(f"주차장 ID 등록부를 처음 만든다: {len(data['registry'])}건")
    if args.register_new_parking:
        if data["registry"] is None:
            raise SystemExit("등록부가 없다. 먼저 --bootstrap-registry")
        try:
            data["registry"], added = C.register_parking_rows(
                parking_incoming(data["clean.parking"]), data["registry"], INPUTS["clean.parking"])
        except ValueError as e:
            raise SystemExit(str(e))
        print(f"등록부에 추가: {[(a['parking_id'], a['source_natural_id'], a['name']) for a in added]}")
    outputs = build_all(data)
    for name, text in outputs.items():
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_bytes(text.encode("utf-8"))
    (OUT / "manifest.json").write_bytes(manifest(outputs).encode("utf-8"))
    for name, text in sorted(outputs.items()):
        print(f"  {name:48s} {csv_rows(text):>8,}행")
    print(f"계약 v{C.CONTRACT_VERSION} 산출물 {len(outputs)}개 + manifest.json → data/contract/")


if __name__ == "__main__":
    main()
