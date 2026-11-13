"""
scripts/contract/check_contract.py
-----------------------------------
JDT 데이터 계약 v1 검사. 기존 데이터·파이프라인을 바꾸지 않고, 계약 위반과 구형 표현을 찾아 기록한다.

출력(logs/s2a_contract/)
  contract_check.csv           검사 결과(check_id, item, result, detail)
                               result: PASS / FAIL / LEGACY(기존 산출물의 계약 위반을 기록만 함, S2-B 이관)
  legacy_k_inventory.csv       구형 K1_name~K5_category 사용 위치와 실제 의미
  id_repair_plan.csv           손상 식별자와 복구 제안(원천 대조 결과)
  match_status_mapping.csv     기존 매칭 상태를 새 모델로 바꾼 결과(기존 파일은 그대로)
  place_source_link_preview.csv  원천 레코드 → 장소 ID 미리보기(S2-B 입력 후보)
  condition_summary.csv        조건 상태 분포(데이터셋 × 조건 × 상태 × 사유)

종료코드: FAIL이 하나라도 있으면 1. LEGACY는 실패로 세지 않지만 숨기지 않는다.

사용: py -I -X utf8 scripts/contract/check_contract.py
"""

import csv
import hashlib
import io
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402

OUT = ROOT / "logs" / "s2a_contract"
CLEAN = ROOT / "data" / "clean"
DOC = ROOT / "docs" / "data_design" / "13_data_contract_v1.md"
results = []


def record(cid, item, result, detail):
    results.append({"check_id": cid, "item": item, "result": result, "detail": detail})


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_bytes(("﻿" + buf.getvalue()).encode("utf-8"))


def tracked(pattern):
    out = subprocess.run(["git", "ls-files", "-z", pattern], cwd=ROOT, capture_output=True).stdout.decode("utf-8")
    return [p for p in out.split("\0") if p]


def num_eq(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-9
    except ValueError:
        return a == b


# ───────────────────────── 데이터 적재 ─────────────────────────
CLEAN_FILES = {src: s["clean"] for src, s in C.SOURCES.items()}
clean = {src: read_csv(CLEAN / f) for src, f in CLEAN_FILES.items()}
nearby = read_csv(ROOT / "data/mapped/parking_nearby_candidates.csv")
candidates = read_csv(ROOT / "docs/data_audit/place_match_candidates.csv")
mapping = read_csv(ROOT / "data/mapped/tourapi_foodservice_mapping.csv")
canonical = read_csv(ROOT / "data/mapped/canonical_places.csv")
recheck = read_csv(ROOT / "data/review/place_match_k1_recheck.csv")
known_ids = {src: {r["content_id"] for r in rows} for src, rows in clean.items()}
# 원천 식별자 집합(정제 범위 밖 원천까지): 손상 식별자 대조용
known_ids_wide = {k: set(v) for k, v in known_ids.items()}
for r in read_csv(ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv"):
    known_ids_wide["foodservice"].add(r["BSN_LCNS_LEDG_NO"])
with open(ROOT / "data/normalized/tourapi_gunsan_pet_normalized.json", encoding="utf-8") as f:
    known_ids_wide["pettour"] |= {str(x.get("contentid")) for x in json.load(f)}
for r in read_csv(ROOT / "data/normalized/tourapi_gunsan_normalized.csv"):
    known_ids_wide["tourapi"].add(r["source_id"])
for r in read_csv(ROOT / "data/filtered/gunsan/accessibility_gunsan.csv"):
    known_ids_wide["accessibility"].add(r["source_id"])


# ───────────────────────── C01 구형 연결키 의미 ─────────────────────────
def c01_legacy_k():
    inv, unresolved = [], []
    files = [p for p in tracked("data/*.csv") if not p.startswith("data/raw/")]
    for path in files:
        rows = read_csv(ROOT / path)
        if not rows or "K1_name" not in rows[0]:
            continue
        cols = rows[0].keys()
        for k in C.LEGACY_K_COLUMNS:
            if k not in cols:
                continue
            vals = [r[k] for r in rows]
            if k == "K1_name":
                ref = "normalized_name" if "normalized_name" in cols else "title"
                ok = all(a == r[ref] for a, r in zip(vals, rows))
                meaning = f"= {ref}"
            elif k == "K2_address":
                ok = all(a == (r["address"] if "address" in cols else f"{r['addr1']} {r['addr2']}".strip())
                         for a, r in zip(vals, rows))
                meaning = "= address" if "address" in cols else "= addr1 + addr2"
            elif k in ("K3_latitude", "K4_longitude"):
                ref = ("latitude" if k == "K3_latitude" else "longitude") if "latitude" in cols else \
                      ("mapy" if k == "K3_latitude" else "mapx")
                ok = all(num_eq(a, r[ref]) for a, r in zip(vals, rows) if a or r[ref])
                meaning = f"= {ref}(수치)"
            else:
                if "normalized_category" in cols and all(a == r["normalized_category"] for a, r in zip(vals, rows)):
                    meaning, ok = "normalized_category_label", True
                elif "contenttypeid" in cols and all(a == r["contenttypeid"] for a, r in zip(vals, rows)):
                    meaning, ok = "contenttypeid_code", True
                elif set(vals) <= {"food", ""}:
                    meaning, ok = "coarse_food_only", True
                else:
                    meaning, ok = "미등록 의미", False
            if not ok:
                unresolved.append(f"{path}:{k}")
            inv.append({"file": path, "column": k, "standard_field": C.LEGACY_K_COLUMNS[k]["standard"],
                        "official_key": C.LEGACY_K_COLUMNS[k]["official_key"] or "(연결키 아님)",
                        "observed_meaning": meaning, "rows": len(rows), "resolved": "Y" if ok else "N"})
    code_users = sorted({p for p in tracked("scripts/*.py")
                         if p != "scripts/contract/jdt_contract.py" and p != "scripts/contract/check_contract.py"
                         and re.search(r"K[1-5]_(name|address|latitude|longitude|category)",
                                       (ROOT / p).read_text(encoding="utf-8"))})
    write_csv(OUT / "legacy_k_inventory.csv", inv,
              ["file", "column", "standard_field", "official_key", "observed_meaning", "rows", "resolved"])
    k5 = Counter(r["observed_meaning"] for r in inv if r["column"] == "K5_category")
    clean_legacy = [p for p in CLEAN_FILES.values() if "K1_name" in read_csv(CLEAN / p)[0]]
    record("C01", "K1~K5 의미 충돌 탐지(구형 컬럼의 실제 의미 확인)",
           "PASS" if not unresolved and not clean_legacy else "FAIL",
           f"구형 컬럼 사용 {len(inv)}건({len({r['file'] for r in inv})}개 파일) 모두 표준 필드에 대응 "
           f"{'확인' if not unresolved else '실패 ' + str(unresolved)}; 정제 계층의 구형 이름 {len(clean_legacy)}개; "
           f"충돌: 같은 이름 K5_category가 {len(k5)}가지 의미 {dict(sorted(k5.items()))}, 구형 K2·K3·K4 번호가 공식 K3·K2·K2와 어긋남; "
           f"구형 이름을 쓰는 스크립트 {len(code_users)}개(분류와 통제는 C14)")
    return code_users


# ───────────────────────── C02 표준 필드 자료형·NULL ─────────────────────────
def c02_fields():
    bad, legacy_bool = [], Counter()
    for src, rows in clean.items():
        cols = rows[0].keys()
        for field, key, dtype, _, _ in C.STANDARD_FIELDS:
            targets = [c for c in cols if re.fullmatch(field.replace("*", ".+"), c)] if "*" in field else \
                      ([field] if field in cols else [])
            for col in targets:
                n = sum(1 for r in rows if not C.check_field(dtype, r[col]))
                if n:
                    bad.append(f"{src}.{col} {n}건")
        for r in rows:
            for c, v in r.items():
                if v in C.NULL_TOKENS:
                    bad.append(f"{src}.{c} NULL 문자열 '{v}'")
                    break
        for c in cols:
            if c.endswith("_available") or c == "pet_allowed" or c == "routable":
                for v in {r[c] for r in rows}:
                    try:
                        if C.to_bool(v) != v:
                            legacy_bool[f"{src}.{c if not c.startswith('acc_') else 'acc_*_available'}={v}"] += 1
                    except ValueError:
                        bad.append(f"{src}.{c} 불리언 해석 불가 '{v}'")
    record("C02", "표준 필드 자료형·NULL 정책", "PASS" if not bad else "FAIL",
           f"정제본 5개 × 표준 필드 {len(C.STANDARD_FIELDS)}종 위반 {len(bad)} {bad[:5]}; NULL 문자열 0; "
           f"구형 불리언 표기(호환 계층 to_bool로 읽음) {sorted(legacy_bool)}")


# ───────────────────────── C03 원천 지역코드와 법정동코드 구분 ─────────────────────────
def c03_region_codes():
    bad = []
    for src, rows in clean.items():
        for r in rows:
            if "tourapi_area_code" in r and r["tourapi_area_code"] and r.get("tourapi_ldong_regn_cd") \
                    and (r["tourapi_area_code"], r.get("tourapi_sigungu_code")) == \
                    (r["tourapi_ldong_regn_cd"], r.get("tourapi_ldong_signgu_cd")):
                bad.append(f"{src}:{r['content_id']} 구 지역코드 칸에 법정동 코드")
    record("C03", "원천 지역코드와 법정동코드 구분(정제 계층)", "PASS" if not bad else "FAIL",
           f"정제본에서 구 지역코드 칸에 법정동 코드가 든 행 {len(bad)} {bad[:3]}; area_code는 C02에서 10자리 검사")

    # C03L 정규화 계층(S2-B2 M8에서 수정): 체계별 열이 원천 값 그대로이고 서로 채우지 않았는지, 다시 만든 데이터로 확인
    with open(ROOT / "data/raw/accessibility/accessibility_list.json", encoding="utf-8-sig") as f:
        raw = {str(i["contentid"]): i for i in json.load(f)["items"]}
    norm = read_csv(ROOT / "data/normalized/accessibility_normalized.csv")
    filt = read_csv(ROOT / "data/filtered/gunsan/accessibility_gunsan.csv")
    fields = list(C.NORMALIZED_REGION_FIELDS)
    no_cols = sorted({c for rows in (norm, filt) for c in fields if c not in rows[0]})
    mixed = not_raw = 0
    if not no_cols:
        for r in norm:
            item = raw.get(r["source_id"], {})
            if not str(item.get("areacode") or "") and r["area_code"] \
                    and r["area_code"] == str(item.get("lDongRegnCd") or ""):
                mixed += 1
            not_raw += C.source_region_codes(item) != {c: r[c] for c in fields} if item else 1
    norm_by = {r["source_id"]: r for r in norm}
    filt_diff = [] if no_cols else [r["source_id"] for r in filt if {c: r[c] for c in fields} != {c: norm_by[r["source_id"]][c] for c in fields}]
    script = (ROOT / "scripts/accessibility/02_normalize_accessibility.py").read_text(encoding="utf-8")
    code_ok = "C.source_region_codes(item)" in script and "lDongRegnCd" not in script and "lDongSignguCd" not in script
    probes = [
        (C.source_region_codes({"areacode": "", "sigungucode": "", "lDongRegnCd": "52", "lDongSignguCd": "130"}),
         {"area_code": "", "sigungu_code": "", "ldong_regn_cd": "52", "ldong_signgu_cd": "130"}),
        (C.source_region_codes({"areacode": "37", "sigungucode": "2", "lDongRegnCd": "52", "lDongSignguCd": "130"}),
         {"area_code": "37", "sigungu_code": "2", "ldong_regn_cd": "52", "ldong_signgu_cd": "130"}),
        (C.source_region_codes({"areacode": None, "lDongRegnCd": " 52 "}),
         {"area_code": "", "sigungu_code": "", "ldong_regn_cd": "52", "ldong_signgu_cd": ""}),
    ]
    probe_fail = [i for i, (got, exp) in enumerate(probes) if got != exp]
    empty = {c: sum(r[c] == "" for r in norm) for c in fields} if not no_cols else {}
    odd_format = Counter(r["ldong_regn_cd"] for r in norm
                         if not no_cols and not C.FIELD_CHECKERS["ldong_regn"](r["ldong_regn_cd"]))
    ok = not no_cols and mixed == 0 and not_raw == 0 and not filt_diff and code_ok and not probe_fail
    record("C03L", "정규화 계층의 지역코드 체계 분리(S2-B2 M8에서 수정)", "PASS" if ok else "FAIL",
           f"accessibility_normalized.csv {len(norm):,}행: 열 누락 {no_cols}; 구 지역코드 칸의 법정동 코드 혼용 {mixed}"
           f"(수정 전 5,637); 체계별 열 4개가 원천 값과 다른 행 {not_raw}; 빈 값 {empty}은 원천에 없는 값 그대로; "
           f"2자리가 아닌 원천 법정동 시도 코드 {dict(sorted(odd_format.items()))}는 원천 값 그대로 보존(세종 5자리 코드); "
           f"군산 필터본 {len(filt)}행 중 정규화본과 지역코드가 다른 행 {len(filt_diff)}; "
           f"정규화 스크립트가 계약 source_region_codes를 쓰고 원천 법정동 키를 직접 읽지 않음 {code_ok}; "
           f"합성 시험 {len(probes) - len(probe_fail)}/{len(probes)} 통과 {probe_fail}")


# ───────────────────────── C04 식별자 손상 ─────────────────────────
DATASET_COL = {"left_id": "left_dataset", "right_id": "right_dataset"}
FIXED_SOURCE = {"tourapi_source_id": "tourapi", "foodservice_source_id": "foodservice", "content_id": None,
                "place_id": None, "parking_id": "parking"}


def c04_ids():
    plan, counts = [], Counter()
    targets = ["docs/data_audit/place_match_candidates.csv", "data/review/place_match_k1_recheck.csv",
               "data/mapped/tourapi_foodservice_mapping.csv", "data/mapped/canonical_places.csv",
               "data/mapped/parking_nearby_candidates.csv"] + [f"data/clean/{f}" for f in CLEAN_FILES.values()]
    for path in targets:
        rows = read_csv(ROOT / path)
        for i, r in enumerate(rows):
            for col, v in r.items():
                src = None
                if col in DATASET_COL:
                    src = C.LEGACY_SOURCE_NAME.get(r[DATASET_COL[col]])
                elif col in ("tourapi_source_id", "foodservice_source_id"):
                    src = FIXED_SOURCE[col]
                    if v == "":
                        continue
                elif col == "content_id" and path.startswith("data/clean/"):
                    src = next(s for s, f in CLEAN_FILES.items() if path.endswith(f))
                elif col == "place_id" and path.endswith("parking_nearby_candidates.csv"):
                    src = C.LEGACY_SOURCE_NAME.get(r["place_dataset"])
                elif col == "parking_id" and path.endswith("parking_nearby_candidates.csv"):
                    src = "parking"
                if not src:
                    continue
                if v == "" and col == "right_id" and r.get("status") == "NO_MATCH":
                    counts["EMPTY_NO_MATCH"] += 1
                    continue
                kind, fix = C.diagnose_source_id(v, src, known_ids_wide[src])
                counts[kind] += 1
                if kind != "OK":
                    plan.append({"file": path, "row": i + 2, "column": col, "source": src, "raw_value": v,
                                 "damage": kind, "proposed_value": fix,
                                 "verified_against": "원천 식별자 집합" if fix else ""})
    write_csv(OUT / "id_repair_plan.csv", plan,
              ["file", "row", "column", "source", "raw_value", "damage", "proposed_value", "verified_against"])
    unresolved = [p for p in plan if p["damage"] != "FLOAT_SUFFIX_REPAIRABLE"]
    record("C04", "원천 식별자 손상 검사", "PASS" if not unresolved else "FAIL",
           f"검사한 식별자 {sum(counts.values()):,}개: {dict(sorted(counts.items()))}; 복구 가능('x.0' → 원천에 있는 정수부) "
           f"{counts['FLOAT_SUFFIX_REPAIRABLE']}건은 id_repair_plan.csv에 기록(기존 파일은 수정 안 함); "
           f"복구 불가 {len(unresolved)} {[(p['file'], p['raw_value']) for p in unresolved[:3]]}")


# ───────────────────────── C05 원천 레코드 키·장소 ID ─────────────────────────
def build_links(order_seed=None):
    rows = []
    for src, recs in clean.items():
        recs = list(recs)
        if order_seed is not None:
            random.Random(order_seed).shuffle(recs)
        for r in recs:
            anchor_src, anchor_id = C.anchor_for(src, r["content_id"])
            rows.append({"place_id": C.place_id_for(anchor_src, anchor_id),
                         "source_record_key": C.source_record_key(src, r["content_id"]),
                         "link_basis": "ANCHOR" if anchor_src == src else "SHARED_CONTENT_ID",
                         "place_iri": C.iri("place", source=anchor_src, source_id=anchor_id),
                         "source_record_iri": C.iri("source_record", source=src, source_id=r["content_id"])})
    return sorted(rows, key=lambda x: (x["place_id"], x["source_record_key"]))


def c05_ids():
    links = build_links()
    shuffled = build_links(order_seed=7)
    places = {l["place_id"] for l in links}
    anchors = Counter(l["place_id"] for l in links if l["link_basis"] == "ANCHOR")
    orphans = [l for l in links if l["link_basis"] == "SHARED_CONTENT_ID" and anchors.get(l["place_id"]) != 1]
    dup_keys = len(links) - len({l["source_record_key"] for l in links})
    iri_ok = len({l["place_iri"] for l in links}) == len(places) and all(" " not in l["place_iri"] for l in links)
    write_csv(OUT / "place_source_link_preview.csv", links,
              ["place_id", "source_record_key", "link_basis", "place_iri", "source_record_iri"])
    legacy_ids = Counter(re.sub(r"\d+$", "N", r["canonical_place_id"]) for r in canonical)
    shared = Counter(l["source_record_key"].split(":")[0] for l in links if l["link_basis"] == "SHARED_CONTENT_ID")
    ok = links == shuffled and not orphans and dup_keys == 0 and all(v == 1 for v in anchors.values()) and iri_ok
    record("C05", "원천 레코드 키·장소 ID 결정론·고유성", "PASS" if ok else "FAIL",
           f"원천 레코드 {len(links):,}개 → 장소 {len(places):,}개(기준 원천 {dict(sorted(Counter(p.split('-')[1] for p in places).items()))}); "
           f"현재 원천 기준 공유 contentid 연결 {sum(shared.values())}쌍 {dict(sorted(shared.items()))}"
           f"(S2-A 문서의 141쌍은 2026-10-12 구형 후보 파일 기준); "
           f"보조 원천(무장애·반려동물) 연결 중 기준 장소 없음 {len(orphans)}; 키 중복 {dup_keys}; 입력 순서 섞어도 동일 "
           f"{'예' if links == shuffled else '아니오'}; IRI 고유·공백 없음 {'예' if iri_ok else '아니오'}; "
           f"기존 canonical_place_id {dict(legacy_ids)}는 순번이라 재사용하지 않음(호환 열로만 보존)")
    return links


# ───────────────────────── C06·C07 매칭 상태 ─────────────────────────
def key_or_blank(src, v):
    kind, fix = C.diagnose_source_id(v, src, known_ids_wide[src])
    val = fix if kind in ("OK", "FLOAT_SUFFIX_REPAIRABLE") else ""
    return C.source_record_key(src, val) if val else ""


def c06_c07_status():
    out, errors = [], []
    for path, rows in (("docs/data_audit/place_match_candidates.csv", candidates),):
        for r in rows:
            try:
                m = C.map_legacy_status(r["status"], r["match_method"])
            except (KeyError, ValueError) as e:
                errors.append(f"{path}:{r['left_id']} {e}")
                continue
            lk = key_or_blank(C.LEGACY_SOURCE_NAME[r["left_dataset"]], r["left_id"])
            rk = key_or_blank(C.LEGACY_SOURCE_NAME[r["right_dataset"]], r["right_id"]) if r["right_id"] else ""
            out.append({"source_file": path, "left_record": lk, "right_record": rk,
                        "candidate_id": C.pair_id(lk, rk or "NONE", m["relation_kind"]), "match_method": r["match_method"],
                        "legacy_confidence": r["confidence"], **m})
    for r in mapping:
        try:
            m = C.map_legacy_status(r["match_status"], r["match_reason"])
        except (KeyError, ValueError) as e:
            errors.append(f"mapping:{r['tourapi_source_id']} {e}")
            continue
        lk = key_or_blank("tourapi", r["tourapi_source_id"])
        rk = key_or_blank("foodservice", r["foodservice_source_id"]) if r["foodservice_source_id"] else ""
        out.append({"source_file": "data/mapped/tourapi_foodservice_mapping.csv", "left_record": lk, "right_record": rk,
                    "candidate_id": C.pair_id(lk, rk or "NONE", m["relation_kind"]), "match_method": r["match_reason"],
                    "legacy_confidence": r["match_score"], **m})
    evaluated = {r["tourapi_source_id"] for r in mapping}
    new_food = sorted(r["content_id"] for r in clean["tourapi"]
                      if r["k5_skos_concept_id"] == "JDT:food" and r["content_id"] not in evaluated)
    for cid in new_food:
        lk = C.source_record_key("tourapi", cid)
        out.append({"source_file": "(평가 안 함)", "left_record": lk, "right_record": "",
                    "candidate_id": C.pair_id(lk, "NONE", "NOT_EVALUATED"), "match_method": "",
                    "legacy_confidence": "", "relation_kind": "", "basis": "NONE", "confidence_grade": "NONE",
                    "ambiguous": "N", "identity_decision": "UNDECIDED", "decision_source": "NONE",
                    "review_state": "NOT_REVIEWED", "reviewer": "", "reviewed_at": "", "legacy_status": "NOT_EVALUATED"})
    for r in nearby:
        try:
            C.map_legacy_status(r["relation_status"])
        except KeyError as e:
            errors.append(f"nearby {e}")
    fields = ["source_file", "left_record", "right_record", "candidate_id", "match_method", "legacy_confidence",
              "legacy_status", "relation_kind", "basis", "confidence_grade", "ambiguous", "identity_decision",
              "decision_source", "review_state", "reviewer", "reviewed_at"]
    write_csv(OUT / "match_status_mapping.csv", out, fields)

    # 같은 TourAPI 음식점에 대해 두 파일의 새 모델이 같은가
    by_cand = {r["left_record"]: r for r in out if r["source_file"].endswith("place_match_candidates.csv")
               and r["right_record"].startswith(("foodservice:", "")) and r["legacy_status"] != "CONFIRMED"}
    by_map = {r["left_record"]: r for r in out if r["source_file"].endswith("tourapi_foodservice_mapping.csv")}
    fields_cmp = ("relation_kind", "confidence_grade", "ambiguous", "identity_decision", "right_record")
    mismatch = [k for k in by_map if k in by_cand and any(by_map[k][f] != by_cand[k][f] for f in fields_cmp)]
    statuses = Counter(r["legacy_status"] for r in out)
    record("C06", "매칭 상태 매핑(구형 → 새 모델)", "PASS" if not errors and not mismatch and len(by_map) == len(mapping) else "FAIL",
           f"매핑 오류 {len(errors)} {errors[:3]}; 변환 {dict(sorted(statuses.items()))}; 주차장 근접 {len(nearby):,}행은 SPATIAL_NEARBY; "
           f"같은 51개 음식점에서 후보 파일(HIGH_CONFIDENCE 등)과 매핑 파일(EXACT_MATCH 등)의 새 모델 불일치 {len(mismatch)} {mismatch[:3]}; "
           f"신규 음식점 {len(new_food)}곳은 NOT_EVALUATED")

    invalid = [r for r in out if not C.identity_is_valid(r)]
    weak_same = [r for r in out if r["legacy_status"] in ("REVIEW", "AMBIGUOUS", "HIGH_CONFIDENCE", "EXACT_MATCH",
                                                          "HIGH_CONFIDENCE_MATCH") and r["identity_decision"] != "UNDECIDED"]
    probe = C.map_legacy_status("REVIEW")
    t1 = C.identity_is_valid({**probe, "identity_decision": "SAME"})  # 승인 없이 확정 시도
    t2 = C.identity_is_valid({**probe, "identity_decision": "SAME", "decision_source": "HUMAN_REVIEW",
                              "review_state": "APPROVED", "reviewer": "", "reviewed_at": "2026-11-02"})
    t3 = C.identity_is_valid({**probe, "identity_decision": "SAME", "decision_source": "HUMAN_REVIEW",
                              "review_state": "APPROVED", "reviewer": "reviewer-a", "reviewed_at": "2026-11-02"})
    t4 = C.identity_is_valid({**C.map_legacy_status("EXACT_MATCH"), "identity_decision": "SAME", "decision_source": "ID_RULE"})
    ok = not invalid and not weak_same and t1 is False and t2 is False and t3 is True and t4 is False
    record("C07", "REVIEW·AMBIGUOUS·휴리스틱의 승인 없는 확정 금지", "PASS" if ok else "FAIL",
           f"새 모델에서 규칙 위반 {len(invalid)}; 휴리스틱 출신 확정 {len(weak_same)}; 시험: 승인 없는 SAME 거부 {not t1}, "
           f"검토자 없는 승인 거부 {not t2}, 검토자·시각 있는 승인 허용 {t3}, EXACT_MATCH를 식별자 규칙으로 확정 거부 {not t4}")
    c07l_legacy_master()
    return out


# ───────────────────────── C07L 구형 장소 마스터 격리(S2-B2 M9) ─────────────────────────
LEGACY_FILE_PATTERN = re.compile("|".join(re.escape(Path(f).name) for f in C.LEGACY_MASTER_FILES))


def scan_code(pattern) -> dict:
    """scripts/ 아래 모든 .py(커밋 전 새 파일 포함)에서 pattern이 나온 파일 → 횟수."""
    hits = {}
    for p in sorted(ROOT.glob("scripts/**/*.py")):
        n = len(pattern.findall(p.read_text(encoding="utf-8")))
        if n:
            hits[p.relative_to(ROOT).as_posix()] = n
    return hits


def c07l_legacy_master():
    d = ROOT / "data/contract"
    places = read_csv(d / "places.csv")
    links = read_csv(d / "place_source_links.csv")
    cands = read_csv(d / "match_candidates.csv")
    reviews = read_csv(d / "match_reviews.csv")
    legacy_map = read_csv(d / "legacy/canonical_place_id_map.csv")
    # (a) 공식 장소 마스터의 미승인 병합: 장소마다 기준 레코드 하나, 연결은 식별자 규칙뿐, 후보 두 레코드가 한 장소에 묶이지 않음
    anchors = Counter(l["place_id"] for l in links if l["link_basis"] == "ANCHOR")
    not_one_anchor = sorted({p["place_id"] for p in places if anchors.get(p["place_id"]) != 1})
    not_id_rule = [l["source_record_key"] for l in links
                   if l["link_basis"] not in ("ANCHOR", "SHARED_CONTENT_ID") or l["decision_source"] != "ID_RULE"]
    place_of = defaultdict(set)
    for l in links:
        place_of[l["source_record_key"]].add(l["place_id"])
    co_linked = [c["candidate_id"] for c in cands if place_of[c["left_record"]] & place_of[c["right_record"]]]
    by_id = {c["candidate_id"]: c for c in cands}
    approved = {r["candidate_id"] for r in reviews if r["decision"] == "APPROVED" and not C.validate_review(r, by_id)}
    same_without_review = [c["candidate_id"] for c in cands if c["identity_decision"] == "SAME" and c["candidate_id"] not in approved]
    unapproved = len(not_one_anchor) + len(not_id_rule) + len(co_linked) + len(same_without_review)
    # (b) 코드: 구형 파일을 참조하는 코드가 등록된 역할 안에만 있고, 공식 접근 로더는 참조하지 않음
    hits = scan_code(LEGACY_FILE_PATTERN)
    unregistered = sorted(set(hits) - set(C.LEGACY_MASTER_REFERENCES))
    not_referencing = sorted(set(C.LEGACY_MASTER_REFERENCES) - set(hits))
    roles = Counter(C.LEGACY_MASTER_REFERENCES[p] for p in hits if p in C.LEGACY_MASTER_REFERENCES)
    loader_clean = "scripts/contract/contract_data.py" not in hits
    guards = {p: "--allow-legacy-rebuild" in (ROOT / p).read_text(encoding="utf-8")
              for p, role in C.LEGACY_MASTER_REFERENCES.items() if role == "LEGACY_PRODUCER"}
    # (c) 구형 파일 보존과 과거 위반(통과 여부와 별도로 보고)
    preserved = {f: subprocess.run(["git", "diff", "--quiet", C.LEGACY_ARTIFACTS[f]["first_commit"], "--", f],
                                   cwd=ROOT).returncode == 0 for f in C.LEGACY_MASTER_FILES}
    merged = [r for r in canonical if r["source_count"] == "2"]
    weak = Counter(r["match_status"] for r in merged)
    map_ids = {m["legacy_canonical_place_id"] for m in legacy_map}
    map_ok = map_ids == {r["canonical_place_id"] for r in canonical} \
        and all(m["identity_decision"] in ("", "UNDECIDED") for m in legacy_map)
    ok = unapproved == 0 and not unregistered and loader_clean and all(guards.values()) and map_ok
    record("C07L", "구형 장소 마스터 격리, 공식 장소 마스터의 미승인 병합 0(S2-B2 M9)", "PASS" if ok else "FAIL",
           f"공식 장소 마스터(data/contract/places.csv) {len(places):,}곳: 기준 레코드가 하나가 아닌 장소 {len(not_one_anchor)}, "
           f"식별자 규칙이 아닌 연결 {len(not_id_rule)}, 후보 두 레코드가 한 장소에 묶임 {len(co_linked)}, 검토 없는 SAME "
           f"{len(same_without_review)} → 미승인 병합 {unapproved}; 구형 파일 참조 코드 {len(hits)}개 역할 {dict(sorted(roles.items()))}, "
           f"미등록 {unregistered}, 공식 로더의 참조 없음 {loader_clean}, 생성기 실행 가드 {sum(guards.values())}/{len(guards)}; "
           f"구형 ID 대응표 {len(map_ids)}개 ID·동일성 확정 0 {map_ok}; [별도 보고] 구형 파일 보존(첫 커밋 이후 변경 없음) "
           f"{preserved}, canonical_places.csv의 과거 미승인 병합 {len(merged)}건 {dict(sorted(weak.items()))}은 감사 기록으로 남김; "
           f"등록됐지만 참조하지 않는 코드 {not_referencing}")


# ───────────────────────── C08·C09 조건 상태 ─────────────────────────
ACC_FEATURES = sorted(c[4:-4] for c in clean["accessibility"][0] if c.startswith("acc_") and c.endswith("_raw"))


def derive_conditions(order_seed=None):
    acc = {r["content_id"]: r for r in clean["accessibility"]}
    pet = {r["content_id"]: r for r in clean["pettour"]}
    near = defaultdict(list)
    for n in nearby:
        near[(C.LEGACY_SOURCE_NAME[n["place_dataset"]], n["place_id"])].append(n)
    rows = []
    for src in ("tourapi", "foodservice", "parking"):
        recs = list(clean[src])
        if order_seed is not None:
            random.Random(order_seed).shuffle(recs)
        for r in recs:
            pid = C.place_id_for(src, r["content_id"])
            conds = []
            for feat in ACC_FEATURES:
                a = acc.get(r["content_id"]) if src == "tourapi" else None
                conds.append((f"ACCESSIBILITY.{feat}", C.accessibility_condition(a, feat)))
            if src == "tourapi":
                conds.append(("PET_ACCOMPANY", C.tourapi_pet_condition(pet.get(r["content_id"]))))
            elif src == "foodservice":
                conds.append(("PET_ACCOMPANY", C.foodservice_pet_condition(r)))
            if src != "parking":
                conds.append(("PUBLIC_PARKING_WITHIN_300M", C.parking_condition(r, src, near.get((src, r["content_id"]), []))))
            conds.append(("OPERATING_HOURS", C.hours_condition(src, r)))
            for ctype, c in conds:
                if C.is_applicable(ctype, src):  # v1.0.1: 적용 대상이 아닌 장소에는 판정을 만들지 않는다
                    rows.append({"place_id": pid, "source": src, "condition": ctype, **c})
    return sorted(rows, key=lambda x: (x["place_id"], x["condition"]))


def c08_c09_conditions():
    rows = derive_conditions()
    viol = []
    for r in rows:
        if r["status"] == "MET" and r["reason"] not in ("PET_EXPLICIT_ALLOWED", "PARKING_CANDIDATE_CRS_DECLARED"):
            viol.append(("명시 근거 없는 MET", r["place_id"], r["condition"]))
        if r["reason"] == "PET_NO_DATA" and r["status"] in ("NOT_MET", "MET"):
            viol.append(("NO_DATA 승격", r["place_id"]))
        if r["condition"].startswith("ACCESSIBILITY") and r["status"] in ("MET", "NOT_MET"):
            viol.append(("무장애 원문 미해석인데 판정", r["place_id"], r["condition"]))
        if r["reason"] == "PET_SOURCE_MEANING_UNVERIFIED" and r["status"] != "INDETERMINATE":
            viol.append(("PET_OUTIN_YN 판정", r["place_id"]))
        if r["condition"] == "PUBLIC_PARKING_WITHIN_300M" and r["reason"] == "PARKING_CANDIDATE_CRS_UNVERIFIED" and r["status"] == "MET":
            viol.append(("좌표계 미확인 근접을 충족 처리", r["place_id"]))
        if r["condition"] == "OPERATING_HOURS" and "modified" in r["source_field"]:
            viol.append(("수정 시각을 운영시간으로 사용", r["place_id"]))
        if C.satisfies_required(r["status"]) and r["status"] != "MET":
            viol.append(("필수조건 오판", r["place_id"]))
    # 합성 시험: 원천 값별 기대 상태
    acc_probe = {"content_id": "1", "detail_status": "fetched", "acc_parking_raw": "장애인 주차장 있음"}
    probes = [
        (C.accessibility_condition(acc_probe, "parking")["status"], "INDETERMINATE"),
        (C.accessibility_condition({**acc_probe, "acc_parking_raw": ""}, "parking")["status"], "NO_INFORMATION"),
        (C.accessibility_condition({**acc_probe, "detail_status": "not_collected"}, "parking")["status"], "NOT_COLLECTED"),
        (C.accessibility_condition(None, "parking")["status"], "NOT_COLLECTED"),
        (C.tourapi_pet_condition({"content_id": "1", "pet_data_status": "NO_DATA", "acmpy_type": ""})["status"], "NO_INFORMATION"),
        (C.tourapi_pet_condition({"content_id": "1", "pet_data_status": "AVAILABLE", "acmpy_type": "전구역 동반가능"})["status"], "MET"),
        (C.tourapi_pet_condition({"content_id": "1", "pet_data_status": "AVAILABLE", "acmpy_type": "동반불가"})["status"], "NOT_MET"),
        (C.tourapi_pet_condition(None)["status"], "NOT_COLLECTED"),
        (C.foodservice_pet_condition({"content_id": "2008001002180781", "pet_allowed": "N"})["status"], "INDETERMINATE"),
        (C.foodservice_pet_condition({"content_id": "2008001002180781", "pet_allowed": "Y"})["status"], "INDETERMINATE"),
        (C.parking_condition({"content_id": "1", "routable": "Y"}, "tourapi",
                             [{"distance_m": "120", "distance_confidence": "crs_unverified"}])["status"], "INDETERMINATE"),
        (C.parking_condition({"content_id": "1", "routable": "Y"}, "tourapi", [])["status"], "NO_INFORMATION"),
        (C.hours_condition("tourapi", {"content_id": "1", "k4_modified_iso": "2025-07-11T10:00:57"})["status"], "NOT_COLLECTED"),
        (all(not C.satisfies_required(s) for s in C.CONDITION_STATUS if s != "MET"), True),
    ]
    probe_fail = [i for i, (got, exp) in enumerate(probes) if got != exp]
    dist = Counter(r["status"] for r in rows)
    record("C08", "미확인 조건의 TRUE 승격 금지", "PASS" if not viol and not probe_fail else "FAIL",
           f"장소×조건 {len(rows):,}건 위반 {len(viol)} {viol[:3]}; 합성 시험 {len(probes) - len(probe_fail)}/{len(probes)} 통과 "
           f"{probe_fail}; 상태 분포 {dict(sorted(dist.items()))}")

    per_place = Counter((r["place_id"], r["condition"]) for r in rows)
    dup = sum(1 for v in per_place.values() if v != 1)
    places = {r["place_id"] for r in rows}
    names = [f"ACCESSIBILITY.{f}" for f in ACC_FEATURES] + ["PET_ACCOMPANY", "PUBLIC_PARKING_WITHIN_300M", "OPERATING_HOURS"]
    expected = {src: sum(C.is_applicable(n, src) for n in names) for src in C.ANCHOR_PRECEDENCE}
    n_conds = Counter(r["place_id"] for r in rows)
    src_of = {r["place_id"]: r["source"] for r in rows}
    incomplete = [p for p, n in n_conds.items() if n != expected[src_of[p]]]
    missing_places = sum(len(clean[s]) for s in C.ANCHOR_PRECEDENCE) - len(places)
    denominators = {g: sum(len(clean[s]) for s in rule["applies_to"]) for g, rule in C.CONDITION_APPLICABILITY.items()}
    no_evidence = [r for r in rows if r["status"] != "NOT_COLLECTED" and not r["source_record_key"]]
    summary = Counter((r["source"], r["condition"].split(".")[0], r["status"], r["reason"]) for r in rows)
    write_csv(OUT / "condition_summary.csv",
              [{"source": s, "condition": c, "status": st, "reason": rs, "count": n} for (s, c, st, rs), n in sorted(summary.items())],
              ["source", "condition", "status", "reason", "count"])
    ok = not dup and not incomplete and not no_evidence and missing_places == 0
    record("C09", "조건 상태 완전성·근거 기록(적용 대상 기준)", "PASS" if ok else "FAIL",
           f"장소 {len(places):,}곳 × 적용 조건(장소 유형별 {expected}); 조건 묶음별 적용 대상 {denominators}; "
           f"적용 대상이 아닌 장소는 판정하지 않음(v1.0.1); 중복 {dup}; 누락 {len(incomplete)}; 판정 없는 장소 {missing_places}; "
           f"미수집이 아닌데 근거 원천 레코드 없음 {len(no_evidence)}")
    return rows


# ───────────────────────── C10 결정론 ─────────────────────────
def digest(rows):
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def c10_determinism(links, matches, conds):
    again = (build_links(order_seed=3), c06_rerun(), derive_conditions(order_seed=11))
    same = [digest(links) == digest(again[0]), digest(matches) == digest(again[1]), digest(conds) == digest(again[2])]
    record("C10", "동일 입력 결정론(입력 순서 섞어 재계산)", "PASS" if all(same) else "FAIL",
           f"장소 연결·매칭 상태·조건 상태 해시 동일 {same}")


def c06_rerun():
    saved = list(results)
    out = c06_c07_status()
    results[:] = saved
    return out


# ───────────────────────── C11 문서 일치 ─────────────────────────
def c11_doc():
    if not DOC.exists():
        record("C11", "계약 문서와 코드 일치", "FAIL", f"{DOC.relative_to(ROOT)} 없음")
        return
    text = DOC.read_text(encoding="utf-8")
    names = (list(C.CONDITION_STATUS) + list(C.REASON_CODES) + list(C.RELATION_KINDS) + C.MATCH_BASIS
             + C.IDENTITY_DECISIONS + C.DECISION_SOURCES + C.REVIEW_STATES + list(C.LEGACY_STATUS_MAP)
             + list(C.LEGACY_K_COLUMNS) + list(C.K4_TIME_SEMANTICS) + list(C.SOURCES) + C.PLACE_LIFECYCLE
             + list(C.KG_CLASSES) + list(C.KG_PROPERTIES) + C.CONFIDENCE_GRADES + C.ID_DAMAGE
             + [f for f, *_ in C.STANDARD_FIELDS]
             # v1.0.1
             + list(C.CONDITION_APPLICABILITY) + list(C.RESOLUTION_RULES) + C.CONFLICT_TYPES
             + [lvl for levels in C.REQUIREMENT_LEVELS.values() for lvl in levels]
             + [q for qs in C.QUALIFIER_RESTRICTIVENESS.values() for q in qs]
             + C.EVALUATION_STATES + C.EVALUATION_OUTCOMES + C.REVIEW_FIELDS + C.PARKING_REGISTRY_FIELDS
             + C.PARKING_MATCH_RULES + C.PARKING_RESOLUTION + C.REGISTRY_STATUSES + C.SOURCE_RECORD_LIFECYCLE
             # S2-B2
             + list(C.NORMALIZED_REGION_FIELDS) + list(C.OFFICIAL_DATA_PATHS) + list(C.SUPPORT_DATA_PATHS)
             + list(C.LEGACY_REFERENCE_ROLES) + list(C.LEGACY_ID_CORRESPONDENCE)
             + list(C.LEGACY_MASTER_REFERENCES) + list(C.LEGACY_K_CODE_USAGE))
    missing = sorted({n for n in names if f"`{n}`" not in text})
    versions = [f"v{v}" for v, *_ in C.CONTRACT_CHANGELOG]
    ver = f"v{C.CONTRACT_VERSION}" in text and all(v in text for v in versions)
    record("C11", "계약 문서와 코드 일치", "PASS" if not missing and ver else "FAIL",
           f"코드 정의 {len(set(names))}개 중 문서에 없는 것 {len(missing)} {missing[:8]}; 버전 표기 {'있음' if ver else '없음'}"
           f"(변경 이력 {versions})")


# ───────────────────────── C12 호환 계층 ─────────────────────────
def c12_compat():
    by_id = {r["content_id"]: r for r in clean["tourapi"]}
    norm = [r for r in read_csv(ROOT / "data/filtered/gunsan/tourapi_gunsan.csv") if r["source_id"] in by_id]
    bad = []
    for r in norm:
        c = by_id[r["source_id"]]
        legacy = {C.LEGACY_K_COLUMNS[k]["standard"]: r[k] for k in C.LEGACY_K_COLUMNS}
        if c["lat"] and round(float(legacy["lat"]), 6) != float(c["lat"]):
            bad.append((r["source_id"], "lat"))
        if c["lng"] and round(float(legacy["lng"]), 6) != float(c["lng"]):
            bad.append((r["source_id"], "lng"))
        if " ".join(legacy["addr"].split()) != " ".join(c["addr"].split()):
            bad.append((r["source_id"], "addr"))
    bools = [C.to_bool(v) for v in ("True", "False", "Y", "N", "")] == ["Y", "N", "Y", "N", ""]
    try:
        C.to_bool("maybe")
        rejects = False
    except ValueError:
        rejects = True
    record("C12", "구형 계약 호환 계층", "PASS" if not bad and bools and rejects else "FAIL",
           f"구형 K2_address·K3_latitude·K4_longitude → 표준 addr·lat·lng 대응 {len(norm)}행 불일치 {len(bad)} {bad[:3]}; "
           f"구형 불리언 True/False → Y/N {bools}; 해석 불가 값 거부 {rejects}")


# ───────────────────────── C13 시간 의미 ─────────────────────────
def c13_time():
    names = {"tourapi": "TourAPI", "accessibility": "Accessibility", "foodservice": "Foodservice",
             "parking": "Parking", "pettour": "PetTour"}
    unregistered, hours_from_content = [], []
    for src, rows in clean.items():
        sem = C.K4_FIELD_SEMANTICS[names[src]]
        for col in rows[0]:
            if col.startswith("k4_") and col.endswith("_iso") and col not in sem:
                unregistered.append(f"{src}.{col}")
        for col, s in sem.items():
            if s == "OPERATING_HOURS" and not col.endswith(("_open", "_close")):
                hours_from_content.append(f"{src}.{col}")
    record("C13", "K4 시간 속성 의미 등록", "PASS" if not unregistered and not hours_from_content else "FAIL",
           f"의미 미등록 시간 필드 {unregistered}; 운영시간으로 등록된 콘텐츠 시각 {hours_from_content}; "
           f"의미 종류 {len(C.K4_TIME_SEMANTICS)}개")


# ───────────────────────── C14 구형 K 이름 사용 통제(S2-B2 M10) ─────────────────────────
LEGACY_K_PATTERN = re.compile(r"K[1-5]_(?:name|address|latitude|longitude|category)")


def c14_legacy_k_code():
    hits = scan_code(LEGACY_K_PATTERN)
    usage = C.LEGACY_K_CODE_USAGE
    unregistered = sorted(set(hits) - set(usage))
    class_a_left = {p: hits[p] for p, (cls, _) in usage.items() if cls == "A" and p in hits}
    by_class = Counter(usage[p][0] for p in hits if p in usage)
    no_longer = sorted(p for p, (cls, _) in usage.items() if cls != "A" and p not in hits)
    rows = [{"file": p, "class": usage[p][0] if p in usage else "UNREGISTERED", "occurrences": hits.get(p, 0),
             "class_meaning": C.LEGACY_CODE_CLASSES.get(usage[p][0], "") if p in usage else "등록되지 않은 새 코드",
             "status": usage[p][1] if p in usage else ""} for p in sorted(set(hits) | set(usage))]
    write_csv(OUT / "legacy_k_code_usage.csv", rows, ["file", "class", "occurrences", "class_meaning", "status"])
    ok = not unregistered and not class_a_left
    record("C14", "구형 K 이름을 쓰는 코드의 분류와 통제(S2-B2 M10)", "PASS" if ok else "FAIL",
           f"구형 이름을 쓰는 코드 {len(hits)}개 분류 {dict(sorted(by_class.items()))}; 현재 실행 코드(A) "
           f"{sum(cls == 'A' for cls, _ in usage.values())}개는 표준 열로 바꿔 남은 구형 이름 {sum(class_a_left.values())} "
           f"{class_a_left}; 미등록 새 코드 {unregistered}; B는 호환 계층으로 유지, C는 실행 금지 기록"
           f"(logs/s2a_contract/legacy_k_code_usage.csv); 등록됐지만 이제 구형 이름이 없는 코드 {no_longer}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c01_legacy_k()
    c02_fields()
    c03_region_codes()
    c04_ids()
    links = c05_ids()
    matches = c06_c07_status()
    conds = c08_c09_conditions()
    c10_determinism(links, matches, conds)
    c11_doc()
    c12_compat()
    c13_time()
    c14_legacy_k_code()
    write_csv(OUT / "contract_check.csv", results, ["check_id", "item", "result", "detail"])
    for r in results:
        print(f"{r['check_id']:5} {r['result']:7} {r['item']} — {r['detail']}")
    summary = Counter(r["result"] for r in results)
    print(f"\n계약 v{C.CONTRACT_VERSION} 검사 합계: {dict(summary)}")
    return 1 if summary["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
