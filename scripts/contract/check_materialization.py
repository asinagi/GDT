"""
scripts/contract/check_materialization.py
------------------------------------------
S2-B1 계약 산출물(data/contract/) 검증. 기준을 낮춰 통과시키지 않는다.
S2-B2에서 M17(구형 장소 ID 대응표)·M18(공식 데이터 접근 로더)을 더했다.

검사(M01~M18) → logs/s2b1_contract/materialization_check.csv
종료코드: FAIL이 하나라도 있으면 1

사용: py -I -X utf8 scripts/contract/check_materialization.py
"""

import csv
import functools
import hashlib
import io
import itertools
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.contract import materialize_contract as MZ  # noqa: E402

D = ROOT / "data" / "contract"
LOG = ROOT / "logs" / "s2b1_contract"
P4_PATHS = ["data/raw", "data/normalized", "data/filtered", "data/clean", "data/review", "data/mapped",
            "docs/data_audit/place_match_candidates.csv", "logs/wk05_clean_log.csv", "logs/wk05_input_sha256.csv",
            "logs/wk05_k_metrics.csv", "logs/wk05_k1_summary.csv", "logs/wk05_areacode_fail.csv",
            "logs/wk05_validation.csv"]
results = []


def record(cid, item, ok, detail):
    results.append({"check_id": cid, "item": item, "result": "PASS" if ok else "FAIL", "detail": detail})


def rd(name):
    with open(D / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def header(name):
    with open(D / name, encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def rows_of(text):
    return list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))


def raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


data = MZ.load_inputs()
T = {name: rd(name) for name in MZ.FIELDS}
clean = {src: data[f"clean.{src}"] for src in C.SOURCES}
places = {p["place_id"]: p for p in T["places.csv"]}
src_rec = {r["source_record_key"]: r for r in T["source_records.csv"]}
links = T["place_source_links.csv"]
pmap = MZ.parking_id_map(clean["parking"], T["parking_id_registry.csv"])


@functools.lru_cache(maxsize=1)
def base_outputs():
    return MZ.build_all(data)


# M01 원천 레코드
def m01():
    bad = []
    for name, fields in MZ.FIELDS.items():
        if header(name) != fields:
            bad.append(f"{name} 헤더")
    by_src = Counter(r["source"] for r in T["source_records.csv"])
    for src, rows in clean.items():
        if by_src[src] != len(rows):
            bad.append(f"{src} {by_src[src]}≠{len(rows)}")
        recs = [r for r in T["source_records.csv"] if r["source"] == src]
        by_row = {r["content_id"]: r for r in rows}
        if {r["clean_row_id"] for r in recs} != set(by_row):
            bad.append(f"{src} 정제본 행 대응 불일치")
        for rec in recs:
            row = by_row.get(rec["clean_row_id"])
            if row is None:
                continue
            sid = pmap[row["content_id"]] if src == "parking" else row["content_id"]
            if rec["source_id"] != sid or rec["source_natural_id"] != row["source_id"] or rec["name"] != row["name"]:
                bad.append(f"값 {rec['source_record_key']}")
            if rec["clean_row_sha1"] != hashlib.sha1(json.dumps(row, ensure_ascii=False, sort_keys=True)
                                                     .encode("utf-8")).hexdigest():
                bad.append(f"행 해시 {rec['source_record_key']}")
    if len(src_rec) != len(T["source_records.csv"]):
        bad.append("원천 레코드 키 중복")
    for r in T["source_records.csv"]:
        if C.diagnose_source_id(r["source_id"], r["source"])[0] != "OK" or \
                r["source_record_key"] != C.source_record_key(r["source"], r["source_id"]):
            bad.append(f"형식 {r['source_record_key']}")
    oos = T["source_records_out_of_scope.csv"]
    linked = {l["source_record_key"] for l in links}
    for r in oos:
        if r["source_record_key"] in src_rec or r["source_record_key"] in linked:
            bad.append(f"범위 밖 레코드가 활성으로 연결됨 {r['source_record_key']}")
        if not (r["exclusion_reason"] and (ROOT / r["evidence_file"]).exists() and r["evidence_detail"]):
            bad.append(f"범위 밖 근거 누락 {r['source_record_key']}")
    record("M01", "원천 레코드 정합성", not bad,
           f"원천 레코드 {len(src_rec):,}개 {dict(sorted(by_src.items()))}; 키 중복 0; 정제본 행·값·행 해시 대조; "
           f"주차장 source_id는 등록부 ID; 식별자 문자열·형식 위반 "
           f"{sum(1 for b in bad if b.startswith('형식'))}; 범위 밖 분리 {len(oos)}건 {[r['source_record_key'] for r in oos]} "
           f"활성 연결 없음; 문제 {bad[:5]}")


# M02 장소
def m02():
    bad = []
    anchors = defaultdict(list)
    for l in links:
        if l["link_basis"] == "ANCHOR":
            anchors[l["place_id"]].append(l["source_record_key"])
    clean_by = {(src, r["content_id"]): r for src, rs in clean.items() for r in rs}
    link_count = Counter(l["place_id"] for l in links)
    for pid, p in places.items():
        if anchors.get(pid) != [p["anchor_source_record_key"]]:
            bad.append(f"기준 연결 {pid}")
        rec = src_rec[p["anchor_source_record_key"]]
        if pid != C.place_id_for(rec["source"], rec["source_id"]) or p["anchor_source"] != rec["source"]:
            bad.append(f"ID 규칙 {pid}")
        a = clean_by[(rec["source"], rec["clean_row_id"])]
        for f in ("name", "k5_skos_concept_id", "area_code", "lat", "lng", "routable"):
            if p[f] != a[f]:
                bad.append(f"{pid}.{f}")
        if int(p["source_record_count"]) != link_count[pid]:
            bad.append(f"연결 수 {pid}")
    types = Counter(p["anchor_source"] for p in places.values())
    expected = sum(len(clean[s]) for s in C.ANCHOR_PRECEDENCE)
    record("M02", "장소(병합 전) 정합성", not bad and len(places) == len(T["places.csv"]) == expected,
           f"장소 {len(places):,}곳(기대 {expected:,}) {dict(sorted(types.items()))}; place_id 중복 "
           f"{len(T['places.csv']) - len(places)}; 장소마다 기준 원천 1개; 문제 {bad[:5]}")


# M03 정확 ID 연결(현재 원천 기준)
def m03():
    tour = {r["content_id"] for r in clean["tourapi"]}
    expected = {(C.place_id_for("tourapi", i), C.source_record_key(s, i))
                for s in ("accessibility", "pettour") for i in {r["content_id"] for r in clean[s]} & tour}
    actual = {(l["place_id"], l["source_record_key"]) for l in links if l["link_basis"] == "SHARED_CONTENT_ID"}
    per = Counter(k.split(":")[0] for _, k in actual)
    legacy = [r for r in data["candidates"] if r["status"] == "CONFIRMED"]
    legacy_now = sum(1 for r in legacy if (C.place_id_for("tourapi", r["left_id"]),
                                           C.source_record_key(C.LEGACY_SOURCE_NAME[r["right_dataset"]],
                                                               r["right_id"].split(".")[0])) in actual)
    record("M03", "정확 ID 연결 최신 집계(contentid 직접 대조)", expected == actual,
           f"현재 원천 기준 {len(actual)}쌍 {dict(sorted(per.items()))}(독립 조인 {len(expected)}쌍과 "
           f"{'일치' if expected == actual else '불일치'}); 구형 후보 파일 CONFIRMED {len(legacy)}쌍 중 현재 연결에 있는 것 "
           f"{legacy_now}, 없는 것 {len(legacy) - legacy_now}(군산 범위 밖); 구형 141쌍은 2026-10-12 기준 기록이며 최신 전체 연결이 아님")


# M04 승인 없는 병합 0 · 매칭 평가 · 검토 양식
def m04():
    bad = []
    if any(l["link_basis"] not in ("ANCHOR", "SHARED_CONTENT_ID") for l in links):
        bad.append("허용되지 않은 연결 근거")
    for l in links:
        src = l["source_record_key"].split(":")[0]
        psrc = places[l["place_id"]]["anchor_source"]
        if l["link_basis"] == "ANCHOR" and src != psrc:
            bad.append(f"기준 연결 원천 불일치 {l['source_record_key']}")
        if l["link_basis"] == "SHARED_CONTENT_ID" and (src not in C.ATTRIBUTE_SOURCES or psrc != "tourapi"
                                                       or l["source_record_key"].split(":")[1] != l["place_id"].split("-", 2)[2]):
            bad.append(f"공유 contentid 연결 위반 {l['source_record_key']}")
    cands = T["match_candidates.csv"]
    linked_pairs = {(l["place_id"], l["source_record_key"]) for l in links}
    for c in cands:
        if c["identity_decision"] != "UNDECIDED" or c["review_state"] != "NOT_REVIEWED" or not C.identity_is_valid(c):
            bad.append(f"후보 확정 {c['candidate_id']}")
        if (C.place_id_for("tourapi", c["left_record"].split(":")[1]), c["right_record"]) in linked_pairs:
            bad.append(f"후보가 장소에 병합됨 {c['candidate_id']}")
        if c["legacy_mapping_status"] == "EXACT_MATCH" and (c["basis"] != "NAME_DISTANCE_HEURISTIC" or not c["legacy_status_note"]):
            bad.append(f"EXACT_MATCH 해석 {c['candidate_id']}")
    ev = {e["evaluation_id"]: e for e in T["match_evaluations.csv"]}
    food = {r["content_id"] for r in clean["tourapi"] if r["k5_skos_concept_id"] == "JDT:food"}
    if {e["subject_record"].split(":")[1] for e in ev.values()} != food:
        bad.append("평가 대상이 TourAPI 음식점과 다름")
    states = Counter((e["evaluation_state"], e["outcome"]) for e in ev.values())
    cand_eval = Counter(c["evaluation_id"] for c in cands)
    for eid, e in ev.items():
        n = cand_eval.get(eid, 0)
        if (e["outcome"] == "CANDIDATE_FOUND") != (n > 0) or n > 1:
            bad.append(f"평가-후보 불일치 {eid}")
    if header("match_reviews.csv") != C.REVIEW_FIELDS or T["match_reviews.csv"]:
        bad.append("검토 양식이 비어 있지 않거나 열이 다름")
    # 검토 기록 검증 시험(파일에 쓰지 않음)
    by_id = {c["candidate_id"]: c for c in cands}
    c0 = cands[0]
    ok_row = {"review_id": "R-test-01", "candidate_id": c0["candidate_id"], "left_record": c0["left_record"],
              "right_record": c0["right_record"], "decision": "APPROVED", "reviewer": "검토자A",
              "reviewed_at": "2026-11-03T10:00", "rationale": "현장 사진과 주소가 같음", "contract_version": C.CONTRACT_VERSION}
    probes = [
        (C.validate_review(ok_row, by_id), []),
        (bool(C.validate_review({**ok_row, "reviewer": ""}, by_id)), True),
        (bool(C.validate_review({**ok_row, "reviewer": "claude"}, by_id)), True),
        (bool(C.validate_review({**ok_row, "contract_version": "1.0.0"}, by_id)), True),
        (bool(C.validate_review({**ok_row, "right_record": "foodservice:0000000000000000"}, by_id)), True),
        (bool(C.validate_review({**ok_row, "decision": "SAME"}, by_id)), True),
        (bool(C.validate_review({**ok_row, "reviewed_at": "어제"}, by_id)), True),
        (C.apply_reviews([c0], [])[0]["identity_decision"], "UNDECIDED"),
        (C.apply_reviews([c0], [ok_row])[0]["identity_decision"], "SAME"),
        (C.identity_is_valid(C.apply_reviews([c0], [ok_row])[0]), True),
        (C.apply_reviews([c0], [ok_row, {**ok_row, "review_id": "R-test-02", "decision": "ON_HOLD",
                                         "reviewed_at": "2026-11-04"}])[0]["identity_decision"], "UNDECIDED"),
        (raises(lambda: C.apply_reviews([c0], [ok_row, ok_row])), True),
        (raises(lambda: C.apply_reviews([c0], [{**ok_row, "reviewer": "auto"}])), True),
    ]
    fails = [i for i, (got, exp) in enumerate(probes) if got != exp]
    record("M04", "승인 없는 병합 0·매칭 평가·검토 양식", not bad and not fails,
           f"연결 근거 ANCHOR·SHARED_CONTENT_ID만; 후보 {len(cands)}건 모두 UNDECIDED·NOT_REVIEWED, 장소 병합 0; "
           f"평가 {len(ev)}건 {dict(sorted(states.items()))}; 평가 안 함에 가상 후보 0; 검토 양식 빈 표; "
           f"검토 검증 시험 {len(probes) - len(fails)}/{len(probes)} 통과 {fails}; 문제 {bad[:5]}")


# M05 조건별 분모·상태 합계
def m05():
    bad = []
    types = Counter(p["anchor_source"] for p in places.values())
    per_cond = defaultdict(Counter)
    seen = set()
    for a in T["condition_assertions.csv"]:
        key = (a["place_id"], a["condition"])
        if key in seen:
            bad.append(f"중복 {key}")
        seen.add(key)
        if not C.is_applicable(a["condition"], places[a["place_id"]]["anchor_source"]):
            bad.append(f"적용 대상 아님 {key}")
        if a["status"] not in C.CONDITION_STATUS or a["reason"] not in C.REASON_CODES:
            bad.append(f"상태·사유 {key}")
        per_cond[a["condition"]][a["status"]] += 1
    for r in T["condition_coverage.csv"]:
        rule = C.CONDITION_APPLICABILITY[C.condition_group(r["condition"])]
        applicable = sum(types[t] for t in rule["applies_to"])
        excluded = len(places) - applicable
        st = per_cond[r["condition"]]
        if int(r["applicable_places"]) != applicable or int(r["excluded_places"]) != excluded \
                or int(r["status_sum"]) != sum(st.values()) or sum(st.values()) != applicable \
                or any(int(r[s]) != st[s] for s in C.CONDITION_STATUS) or r["sum_matches_applicable"] != "Y":
            bad.append(f"분모 {r['condition']}")
    groups = Counter(C.condition_group(r["condition"]) for r in T["condition_coverage.csv"])
    pairs = defaultdict(set)
    for r in T["condition_coverage.csv"]:
        pairs[C.condition_group(r["condition"])].add((int(r["applicable_places"]), int(r["excluded_places"])))
    record("M05", "조건별 평가 분모·상태 합계", not bad,
           f"조건 {len(T['condition_coverage.csv'])}개(무장애 {groups['ACCESSIBILITY']}항목+3); 장소 단위 판정 "
           f"{len(T['condition_assertions.csv']):,}건 = 조건별 적용 대상 합계; 조건 하나당 (적용 대상, 제외) "
           f"{ {g: sorted(v) for g, v in sorted(pairs.items())} }; 제외 장소에 판정 0; 문제 {bad[:5]}")


# M06 주차장 ID 안정성
def m06():
    bad = []
    reg = T["parking_id_registry.csv"]
    prow = clean["parking"]
    if len({r["parking_id"] for r in reg}) != len(reg) or len({(r["source_natural_id"], r["name_key"]) for r in reg}) != len(reg):
        bad.append("등록부 중복")
    if {r["parking_id"] for r in reg} != {r["content_id"] for r in prow}:
        bad.append("기존 parking_id와 등록부가 다름(재발급)")
    inc = [{"source_natural_id": r["source_id"], "name": r["name"], "address": r["addr"]} for r in prow]
    base = C.resolve_parking_ids(inc, reg)
    if any(x["resolution"] != "MATCHED" or x["parking_id"] != r["content_id"] for x, r in zip(base, prow)):
        bad.append("현재 행 대응 실패")
    base_map = {r["content_id"]: x["parking_id"] for x, r in zip(base, prow)}
    for seed in (1, 2, 3):
        rows = list(zip(prow, inc))
        random.Random(seed).shuffle(rows)
        res = C.resolve_parking_ids([i for _, i in rows], reg)
        if {r["content_id"]: x["parking_id"] for (r, _), x in zip(rows, res)} != base_map:
            bad.append(f"순서 섞기 {seed}")
    by_num = Counter(r["source_natural_id"] for r in reg)
    uniq = next(r for r in reg if by_num[r["source_natural_id"]] == 1)
    dup = next(r for r in reg if by_num[r["source_natural_id"]] == 2)
    new_row = {"source_natural_id": "999-9-999999", "name": "신설 공영주차장", "address": "전북특별자치도 군산시 가상로 1"}
    probes = [
        (C.resolve_parking_ids([new_row] + inc, reg)[0]["resolution"], "NEW"),
        ([x["parking_id"] for x in C.resolve_parking_ids([new_row] + inc, reg)[1:]] == [x["parking_id"] for x in base], True),
        (C.next_parking_ids(reg, 1), ["PARK-0177"]),
        (C.resolve_parking_ids([{"source_natural_id": uniq["source_natural_id"], "name": "이름 바뀜",
                                 "address": "주소 바뀜"}], reg)[0]["rule"], "FALLBACK_UNIQUE_NUMBER"),
        (C.resolve_parking_ids([{"source_natural_id": dup["source_natural_id"], "name": "이름 바뀜",
                                 "address": dup["address"]}], reg)[0], {"parking_id": dup["parking_id"], "resolution": "MATCHED",
                                                                        "rule": "FALLBACK_NUMBER_ADDRESS"}),
        (C.resolve_parking_ids([{"source_natural_id": dup["source_natural_id"], "name": "이름 바뀜",
                                 "address": "주소 바뀜"}], reg)[0]["resolution"], "AMBIGUOUS"),
        ([x["parking_id"] for x in C.resolve_parking_ids(inc[1:], reg)] == [x["parking_id"] for x in base[1:]], True),
    ]
    fails = [i for i, (got, exp) in enumerate(probes) if got != exp]
    pids = {p["place_id"] for p in places.values() if p["anchor_source"] == "parking"}
    if pids != {C.place_id_for("parking", r["parking_id"]) for r in reg}:
        bad.append("주차장 장소 ID가 등록부와 다름")
    primary = sum(x["rule"] == "PRIMARY_NUMBER_NAME" for x in base)

    # 끝에서 끝까지: P4가 주차장 행 순서대로 parking_id를 다시 매긴 상황(근접 후보 파일도 같은 번호로 다시 만들어진다고 본다)
    def p4_rerun(rows_in_order):
        rows = [dict(r) for r in rows_in_order]
        renum = {r["content_id"]: f"PARK-{i:04d}" for i, r in enumerate(rows, 1)}
        for r in rows:
            r["content_id"] = renum[r["content_id"]]
        nearby = [{**n, "parking_id": renum[n["parking_id"]]} for n in data["nearby"] if n["parking_id"] in renum]
        return {**data, "clean.parking": rows, "nearby": nearby}, renum

    def without_row_refs(text):
        return [{k: v for k, v in r.items() if k not in ("clean_row_id", "clean_row_sha1")} for r in rows_of(text)]

    outs = base_outputs()
    e2e = []
    order = list(prow)
    random.Random(7).shuffle(order)
    sim, renum = p4_rerun(order)
    out = MZ.build_all(sim)
    diff = [n for n in outs if n != "source_records.csv" and out[n] != outs[n]]
    if without_row_refs(out["source_records.csv"]) != without_row_refs(outs["source_records.csv"]):
        diff.append("source_records.csv")
    renumbered = sum(k != v for k, v in renum.items())
    if diff:
        e2e.append(f"재번호 후 산출물 차이 {diff}")
    new_row = {**prow[0], "content_id": "NEW-1", "source_id": "999-9-999999", "name": "신설 공영주차장",
               "addr": "전북특별자치도 군산시 가상로 1"}
    sim, _ = p4_rerun([new_row] + list(prow))
    try:
        MZ.build_all(sim)
        e2e.append("등록 전 새 행을 조용히 받아들임")
    except SystemExit:
        pass
    reg2, added = C.register_parking_rows(MZ.parking_incoming(sim["clean.parking"]), reg, "시험")
    out = MZ.build_all({**sim, "registry": reg2})
    bp = {p["place_id"]: p for p in rows_of(outs["places.csv"])}
    ap = {p["place_id"]: p for p in rows_of(out["places.csv"])}
    new_id = C.next_parking_ids(reg, 1)[0]
    if [a["parking_id"] for a in added] != [new_id] or set(ap) - set(bp) != {C.place_id_for("parking", new_id)} \
            or any(ap.get(k) != v for k, v in bp.items()) or reg2[:len(reg)] != [dict(r) for r in reg]:
        e2e.append("행 추가 후 기존 장소·등록부 변화")
    gone = C.place_id_for("parking", pmap[prow[0]["content_id"]])
    sim, _ = p4_rerun(prow[1:])
    out = MZ.build_all(sim)
    rp = {p["place_id"]: p for p in rows_of(out["places.csv"])}
    if set(bp) - set(rp) != {gone} or any(rp[k] != v for k, v in bp.items() if k != gone) \
            or out["parking_id_registry.csv"] != outs["parking_id_registry.csv"]:
        e2e.append("행 삭제 후 다른 장소·등록부 변화")
    ids = sorted(r["parking_id"] for r in reg)
    record("M06", "주차장 식별자 안정성(등록부)", not bad and not fails and not e2e,
           f"parking_id는 파일 행 순서 번호({ids[0]}~{ids[-1]})라 등록부로 고정; 등록 {len(reg)}건, 자연키(관리번호+이름) 중복 0, "
           f"기존 ID 재발급 0; 현재 행 {primary}/{len(prow)} PRIMARY 대응; 순서 3회 섞기 동일; 대응 규칙 시험 "
           f"{len(probes) - len(fails)}/{len(probes)} 통과 {fails}(신규 행·이름 변경·주소 대응·모호·행 삭제); "
           f"끝에서 끝까지 시험: P4가 {renumbered}건을 다른 번호로 다시 매겨도 산출물 동일(정제본 행 대응 열 제외), "
           f"맨 앞 행 추가는 등록 전 중단·등록 후 {new_id} 부여·기존 장소 {len(bp):,}곳 불변, 행 삭제는 그 장소만 빠지고 "
           f"등록부 유지 {e2e}; 문제 {bad[:5]}")


# M07 공간 관계
def haversine(lat1, lng1, lat2, lng2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 6371008.8 * 2 * math.asin(math.sqrt(a))


def m07():
    bad = []
    rels = T["spatial_relations.csv"]
    if len(rels) != len(data["nearby"]) or len({r["relation_id"] for r in rels}) != len(rels):
        bad.append("건수·ID")
    ranks = defaultdict(list)
    maxdiff = 0.0
    for r in rels:
        s, o = places.get(r["subject_place_id"]), places.get(r["object_place_id"])
        if not s or not o or o["anchor_source"] != "parking" or s["anchor_source"] == "parking":
            bad.append(f"참조 {r['relation_id']}")
            continue
        if r["relation_kind"] != "SPATIAL_NEARBY" or r["relation_status"] != "CANDIDATE" or float(r["distance_m"]) > float(r["radius_m"]):
            bad.append(f"종류·거리 {r['relation_id']}")
        d = haversine(float(s["lat"]), float(s["lng"]), float(o["lat"]), float(o["lng"]))
        maxdiff = max(maxdiff, abs(d - float(r["distance_m"])))
        ranks[r["subject_place_id"]].append(int(r["rank"]))
        for f in ("distance_method", "crs_status", "source_file", "producer", "evidence"):
            if not r[f]:
                bad.append(f"근거 {r['relation_id']}.{f}")
    if any(sorted(v) != list(range(1, len(v) + 1)) or len(v) > 3 for v in ranks.values()):
        bad.append("순위")
    if maxdiff > 0.051:
        bad.append(f"거리 재계산 차이 {maxdiff:.3f}m")
    record("M07", "공간 관계 정합성", not bad,
           f"관계 {len(rels):,}건(근접 후보 파일 {len(data['nearby']):,}행과 같음), 대상은 모두 주차장 장소, SPATIAL_NEARBY·CANDIDATE; "
           f"300m 이내; 장소당 순위 1~3; 좌표로 다시 잰 거리와 최대 차이 {maxdiff:.3f}m(소수 1자리 반올림 범위); "
           f"동일성·전용 주차장 관계 0; 문제 {bad[:5]}")


# M08 근거 누락 0 · M09 참조 무결성
def m08_m09():
    miss, fk = [], []
    obs = {o["observation_id"]: o for o in T["condition_observations.csv"]}
    link_pairs = {(l["place_id"], l["source_record_key"]) for l in links}
    for o in obs.values():
        if not o["source_record_key"] or not o["source_field"]:
            miss.append(f"관측 {o['observation_id']}")
        if o["place_id"] not in places or o["source_record_key"] not in src_rec \
                or (o["place_id"], o["source_record_key"]) not in link_pairs:
            fk.append(f"관측 {o['observation_id']}")
    no_obs_reasons = set(C.NO_OBSERVATION_REASON.values())
    for a in T["condition_assertions.csv"]:
        ids = [i for i in a["observation_ids"].split(";") if i]
        if a["place_id"] not in places:
            fk.append(f"판정 {a['place_id']}")
        if int(a["observation_count"]) != len(ids):
            miss.append(f"판정 관측 수 {a['place_id']} {a['condition']}")
        if a["status"] != "NOT_COLLECTED" and not ids:
            miss.append(f"근거 없는 판정 {a['place_id']} {a['condition']}")
        if not ids and a["reason"] not in no_obs_reasons:
            miss.append(f"관측 없음 사유 {a['place_id']} {a['condition']}")
        for i in ids:
            o = obs.get(i)
            if not o or o["place_id"] != a["place_id"] or o["condition"] != a["condition"]:
                fk.append(f"판정→관측 {i}")
    for l in links:
        if l["place_id"] not in places or l["source_record_key"] not in src_rec:
            fk.append(f"연결 {l['source_record_key']}")
        if not l["evidence"]:
            miss.append(f"연결 근거 {l['source_record_key']}")
    ev = {e["evaluation_id"]: e for e in T["match_evaluations.csv"]}
    for c in T["match_candidates.csv"]:
        if c["left_record"] not in src_rec or c["right_record"] not in src_rec or c["evaluation_id"] not in ev:
            fk.append(f"후보 {c['candidate_id']}")
        if not c["legacy_method"]:
            miss.append(f"후보 근거 {c['candidate_id']}")
    for e in ev.values():
        if e["subject_record"] not in src_rec:
            fk.append(f"평가 {e['evaluation_id']}")
        if e["evaluation_state"] == "EVALUATED" and not (e["legacy_source"] and e["method"]):
            miss.append(f"평가 근거 {e['evaluation_id']}")
    for r in T["id_repair_log.csv"]:
        if not r["evidence"]:
            miss.append(f"복구 근거 {r['row']}")
    record("M08", "원천별 근거 누락 0", not miss,
           f"관측 {len(obs):,}건·판정 {len(T['condition_assertions.csv']):,}건·연결·후보·평가·복구·공간 관계 근거 누락 {len(miss)} {miss[:5]}")
    record("M09", "고아 참조·잘못된 외래키 0", not fk,
           f"장소·원천 레코드·관측·평가·후보 사이 참조 위반 {len(fk)} {fk[:5]}(공간 관계 참조는 M07)")


# M10·M11 재실행·순서 결정론
def m10_m11():
    base = base_outputs()
    disk_diff = [n for n, text in base.items() if (D / n).read_bytes() != text.encode("utf-8")]
    man_same = (D / "manifest.json").read_bytes() == MZ.manifest(base).encode("utf-8")
    record("M10", "동일 입력 재실행 결과 일치", not disk_diff and man_same,
           f"다시 만든 산출물 {len(base)}개 중 디스크와 다른 것 {disk_diff}; manifest.json {'동일' if man_same else '다름'}")
    diffs = {}
    for seed in (3, 11):
        alt = MZ.build_all(data, seed=seed)
        diffs[seed] = [n for n in base if alt[n] != base[n]]
    record("M11", "입력 순서 변경 후 결정론", not any(diffs.values()),
           f"입력 행 순서를 두 번 섞어 다시 만든 결과 차이 {diffs}")


# M12 기존 P4 산출물 변경 0
def m12():
    st = subprocess.run(["git", "-c", "core.quotepath=false", "status", "--porcelain", "--", *P4_PATHS], cwd=ROOT,
                        capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()
    man = json.loads((D / "manifest.json").read_text(encoding="utf-8"))
    stale = [i["path"] for i in man["inputs"] if MZ.sha256_lf(ROOT / i["path"]) != i["sha256_lf"]]
    record("M12", "기존 P4 산출물 변경 0", not st and not stale,
           f"P4 원본·정규화·필터·정제·검토·매핑·로그 변경 {len(st)} {st[:5]}; 매니페스트 입력 해시 불일치 {stale}")


# M13 계약 검사 회귀
def m13():
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", "scripts/contract/check_contract.py"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    with open(ROOT / "logs/s2a_contract/contract_check.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    res = Counter(x["result"] for x in rows)
    record("M13", "계약 검사 회귀 오류 0", r.returncode == 0 and res["FAIL"] == 0,
           f"check_contract.py 종료코드 {r.returncode}; 결과 {dict(sorted(res.items()))}; "
           f"FAIL {[x['check_id'] for x in rows if x['result'] == 'FAIL']}; "
           f"LEGACY {[x['check_id'] for x in rows if x['result'] == 'LEGACY']}")


# M14 비밀정보
def m14():
    from scripts.security import check_secrets as S
    secrets = S.load_secret_values()
    hits = []
    for p in sorted(D.rglob("*")):
        if p.is_file():
            for _, what in S.scan_bytes(p.read_bytes(), p.name, secrets):
                hits.append(f"{p.relative_to(ROOT).as_posix()}: {what}")
    record("M14", "신규 비밀정보 노출 0", not hits,
           f"data/contract 파일에서 로컬 .env 값({len(secrets)}개 키)·키 형태 문자열 발견 {len(hits)} {hits[:3]}")


# M15 조건 의미 규칙
def m15():
    bad = []
    a_rows = T["condition_assertions.csv"]
    for a in a_rows:
        g = C.condition_group(a["condition"])
        if g == "ACCESSIBILITY" and a["status"] in ("MET", "NOT_MET"):
            bad.append(f"무장애 판정 {a['place_id']}")
        if g == "PUBLIC_PARKING_WITHIN_300M" and a["status"] == "MET" and a["reason"] != "PARKING_CANDIDATE_CRS_DECLARED":
            bad.append(f"주차 승격 {a['place_id']}")
        if a["reason"] == "PET_NO_DATA" and a["status"] != "NO_INFORMATION":
            bad.append(f"NO_DATA {a['place_id']}")
        if a["reason"] == "PET_SOURCE_MEANING_UNVERIFIED" and a["status"] != "INDETERMINATE":
            bad.append(f"PET_OUTIN_YN {a['place_id']}")
        if g == "PET_ACCOMPANY" and a["status"] == "MET" and a["qualifier"] not in ("ALL_AREAS", "PARTIAL_AREAS"):
            bad.append(f"반려동물 qualifier {a['place_id']}")
    for o in T["condition_observations.csv"]:
        if o["condition"] == "OPERATING_HOURS" and o["source_field"].startswith("k4_"):
            bad.append(f"수정 시각을 운영시간으로 {o['place_id']}")
    pet = [a for a in a_rows if a["condition"] == "PET_ACCOMPANY"]
    any_area = sum(C.satisfies_requirement(a, "PET_ACCOMPANY", "ANY_AREA") for a in pet)
    all_areas = sum(C.satisfies_requirement(a, "PET_ACCOMPANY", "ALL_AREAS") for a in pet)
    try:
        C.satisfies_requirement({"status": "MET", "qualifier": "ALL_AREAS"}, "PET_ACCOMPANY")
        level_required = False
    except ValueError:
        level_required = True
    o = lambda i, s, r, q="": {"observation_id": i, "condition": "PET_ACCOMPANY", "status": s, "reason": r, "qualifier": q}
    met_all, met_part = o("a", "MET", "PET_EXPLICIT_ALLOWED", "ALL_AREAS"), o("b", "MET", "PET_EXPLICIT_ALLOWED", "PARTIAL_AREAS")
    not_met, indet, noinfo = o("c", "NOT_MET", "PET_EXPLICIT_NOT_ALLOWED"), o("d", "INDETERMINATE", "PET_SOURCE_MEANING_UNVERIFIED"), o("e", "NO_INFORMATION", "PET_NO_DATA")
    R = C.resolve_condition
    probes = [
        ((R([met_all, not_met], "")["status"], R([met_all, not_met], "")["conflict"]), ("INDETERMINATE", "STATUS")),
        ((R([met_all, met_part], "")["qualifier"], R([met_all, met_part], "")["conflict"]), ("PARTIAL_AREAS", "QUALIFIER")),
        (R([indet, met_all, noinfo], "")["status"], "MET"),
        (R([noinfo, indet], "")["status"], "INDETERMINATE"),
        (R([], "PET_NOT_QUERIED")["status"], "NOT_COLLECTED"),
        (len({json.dumps(R(list(p), ""), sort_keys=True) for p in itertools.permutations([met_part, met_all, indet, noinfo])}), 1),
        (len({json.dumps(R(list(p), ""), sort_keys=True) for p in itertools.permutations([met_all, not_met, noinfo])}), 1),
        (C.satisfies_requirement({"status": "MET", "qualifier": "PARTIAL_AREAS"}, "PET_ACCOMPANY", "ALL_AREAS"), False),
    ]
    fails = [i for i, (got, exp) in enumerate(probes) if got != exp]
    multi = Counter(len([i for i in a["observation_ids"].split(";") if i]) for a in a_rows)
    record("M15", "조건 의미 규칙(승격 금지·요구 수준·충돌 해소)", not bad and not fails and level_required,
           f"위반 {len(bad)} {bad[:3]}; 반려동물 필수 조건 만족 ANY_AREA {any_area}곳·ALL_AREAS {all_areas}곳(일부구역은 전 구역 요구를 만족하지 않음); "
           f"요구 수준 미지정 거부 {level_required}; 충돌 해소 시험 {len(probes) - len(fails)}/{len(probes)} 통과 {fails}; "
           f"현재 장소×조건당 관측 수 분포 {dict(sorted(multi.items()))}(복수 원천 충돌 0)")


# M16 조건 판정의 독립 재유도 일치
def m16():
    from scripts.contract import check_contract as CC
    derived = {}
    for r in CC.derive_conditions():
        pid = r["place_id"]
        if r["source"] == "parking":
            pid = C.place_id_for("parking", pmap[pid.split("-", 2)[2]])
        derived[(pid, r["condition"])] = (r["status"], r["reason"], r["qualifier"])
    mat = {(a["place_id"], a["condition"]): (a["status"], a["reason"], a["qualifier"]) for a in T["condition_assertions.csv"]}
    diff = sorted(k for k in derived.keys() | mat.keys() if derived.get(k) != mat.get(k))
    record("M16", "조건 판정의 독립 재유도 일치", not diff,
           f"관측→판정 경로(materialize_contract)와 장소별 직접 유도(check_contract.derive_conditions) 비교 "
           f"{len(mat):,}건 대 {len(derived):,}건, 상태·사유·한정어 차이 {len(diff)} {diff[:3]}")


# M17 구형 장소 ID 대응표(S2-B2 M9)
def m17():
    bad = []
    rows = T["legacy/canonical_place_id_map.csv"]
    canon = data["canonical"]
    cands = {c["candidate_id"]: c for c in T["match_candidates.csv"]}
    link_pairs = {(l["place_id"], l["source_record_key"]) for l in links}
    by_legacy = defaultdict(list)
    for r in rows:
        by_legacy[r["legacy_canonical_place_id"]].append(r)
        if (r["place_id"], r["source_record_key"]) not in link_pairs or r["correspondence"] not in C.LEGACY_ID_CORRESPONDENCE:
            bad.append(f"참조·대응 종류 {r['legacy_canonical_place_id']}")
    for c in canon:
        got = by_legacy.get(c["canonical_place_id"], [])
        n = int(c["source_count"])
        if len(got) != n or len({g["place_id"] for g in got}) != n:
            bad.append(f"레코드 수 {c['canonical_place_id']}")
        if n == 2:
            ids = {g["candidate_id"] for g in got}
            cid = next(iter(ids))
            if len(ids) != 1 or cid not in cands or cands[cid]["identity_decision"] != "UNDECIDED" \
                    or any(g["correspondence"] != "MERGED_WITHOUT_APPROVAL" or g["identity_decision"] != "UNDECIDED" for g in got):
                bad.append(f"병합 후보 {c['canonical_place_id']}")
    legacy_ids = {c["canonical_place_id"] for c in canon}
    reused = sorted(p for p in places if p in legacy_ids or p.startswith("PLACE_"))
    kinds = Counter(r["correspondence"] for r in rows)
    record("M17", "구형 장소 ID 대응표(동일성 확정 아님)", not bad and not reused and set(by_legacy) == legacy_ids,
           f"구형 canonical_place_id {len(legacy_ids)}개 → 공식 장소 대응 {len(rows)}행 {dict(sorted(kinds.items()))}; "
           f"구형 병합 {sum(c['source_count'] == '2' for c in canon)}건은 두 장소로 남고 후보 UNDECIDED; "
           f"공식 장소 ID로 구형 ID 재사용 {len(reused)}; 문제 {bad[:5]}")


# M18 공식 데이터 접근 로더(S2-B2)
def m18():
    from scripts.contract import contract_data as CD
    loaded = CD.load()
    non_str = sum(1 for rows in loaded.values() for r in rows for v in r.values() if not isinstance(v, str))
    same_order = all(loaded[n] == rd(Path(p).relative_to("data/contract").as_posix())
                     for n, p in CD.table_paths().items())

    def broken(mutate, expect):
        """임시 사본을 망가뜨려 로더가 거부하는지, 문제 목록에 expect가 있는지."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(D, root / "data/contract")
            mutate(root)
            try:
                CD.load(root=root)
                return False
            except CD.ContractDataError as e:
                return any(expect in p for p in e.problems)

    def edit_manifest(root, fn):
        m = json.loads((root / C.CONTRACT_MANIFEST).read_text(encoding="utf-8"))
        fn(m)
        (root / C.CONTRACT_MANIFEST).write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")

    def rewrite(root, rel, fn, fix_hash):
        p = root / rel
        lines = p.read_bytes().decode("utf-8").split("\n")
        p.write_bytes("\n".join(fn(lines)).encode("utf-8"))
        if fix_hash:
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            edit_manifest(root, lambda m: [o.update(sha256=digest) for o in m["outputs"] if o["path"] == rel])

    places_rel = C.OFFICIAL_DATA_PATHS["places"]
    cand_rel = C.OFFICIAL_DATA_PATHS["match_candidates"]
    probes = {
        "계약 버전 불일치": broken(lambda r: edit_manifest(r, lambda m: m.update(contract_version="0.0.0")), "계약 버전 불일치"),
        "파일 변조": broken(lambda r: rewrite(r, places_rel, lambda ls: ls[:1] + ls[2:], False), "매니페스트 해시 불일치"),
        "참조 끊김": broken(lambda r: rewrite(r, places_rel, lambda ls: ls[:1] + ls[2:], True), "연결 참조"),
        "기본키 중복": broken(lambda r: rewrite(r, cand_rel, lambda ls: ls[:2] + ls[1:], True), "기본키 중복: match_candidates"),
        "정렬 위반": broken(lambda r: rewrite(r, places_rel, lambda ls: [ls[0], ls[2], ls[1]] + ls[3:], True),
                        "정렬 순서 위반: places"),
    }
    k5 = CD.k5_concept_map("TourAPI_contenttypeid")
    fs = CD.k5_concept_map("Foodservice_INDUTY_NM")
    try:
        CD.k5_concept_map("없는_체계")
        unknown_rejected = False
    except KeyError:
        unknown_rejected = True
    k5_ok = k5.get("39") == "JDT:food" and fs.get("휴게음식점") == "JDT:cafe_or_snack" and unknown_rejected
    official = set(C.OFFICIAL_DATA_PATHS)
    separated = {"source_records", "places", "match_candidates", "condition_observations", "condition_assertions"} <= official
    record("M18", "공식 데이터 접근 로더(contract_data.py)", non_str == 0 and same_order and all(probes.values()) and k5_ok and separated,
           f"공식 표 {len(official)}개·감사·호환 표 {len(C.SUPPORT_DATA_PATHS)}개를 검사 후 읽음 "
           f"{ {n: len(v) for n, v in loaded.items() if n in ('source_records', 'places', 'match_candidates', 'condition_observations', 'condition_assertions')} }; "
           f"문자열 아닌 값 {non_str}, 파일 순서 그대로 {same_order}; 원천·장소·후보, 관측·판정을 다른 표로 구분 {separated}; "
           f"망가뜨린 사본 거부 {sum(probes.values())}/{len(probes)} {probes}; K5 원천 코드표 해석(TourAPI 39→JDT:food, "
           f"휴게음식점→JDT:cafe_or_snack, 없는 체계 거부) {k5_ok}")


def main():
    LOG.mkdir(parents=True, exist_ok=True)
    for fn in (m01, m02, m03, m04, m05, m06, m07, m08_m09, m10_m11, m12, m13, m14, m15, m16, m17, m18):
        fn()
    with open(LOG / "materialization_check.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check_id", "item", "result", "detail"], lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(results, key=lambda r: r["check_id"]))
    for r in sorted(results, key=lambda r: r["check_id"]):
        print(f"{r['check_id']} {r['result']:4} {r['item']} — {r['detail']}")
    summary = Counter(r["result"] for r in results)
    print(f"\nS2-B1 계약 산출물 검사(v{C.CONTRACT_VERSION}) 합계: {dict(sorted(summary.items()))}")
    return 1 if summary["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
