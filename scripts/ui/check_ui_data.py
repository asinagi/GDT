"""
scripts/ui/check_ui_data.py
---------------------------
UI-V0 화면 데이터(data/export/ui/v0/{full,sample})의 의미 검사. 결과는 logs/ui_v0/ui_data_check.csv.

검사는 화면 데이터를 공식 계약 표(계약 로더)와 직접 대조한다. 화면 데이터가 계약 값을 바꾸거나(승격·병합·적용 대상 혼동)
표본 기대값(docs/ui_design/jdt-ui-handoff.md 7장)과 다르면 FAIL이다. 결정론은 생성기를 두 번 더 돌려 바이트로 비교한다.
.env는 읽지 않는다. 비밀정보는 scripts/security/check_secrets.py의 키 형태 패턴만으로 찾는다(값 대조는 커밋 훅이 한다).

실행: py -I -X utf8 scripts/ui/check_ui_data.py [--skip-determinism]
"""

import argparse
import csv
import hashlib
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import contract_data as CD  # noqa: E402
from scripts.contract import jdt_contract as C  # noqa: E402
from scripts.ui import build_ui_data as B  # noqa: E402
from scripts.jsonld import graph_data as GD  # noqa: E402

OUT = B.DEFAULT_OUT
LOG = ROOT / "logs" / "ui_v0" / "ui_data_check.csv"
NON_DECISIVE = ("INDETERMINATE", "NO_INFORMATION", "NOT_COLLECTED")


def load(ds, rel):
    return json.loads((OUT / ds / rel).read_text(encoding="utf-8"))


class Checks:
    def __init__(self):
        self.rows = []

    def add(self, cid, item, ok, detail):
        result = ok if isinstance(ok, str) else ("PASS" if ok else "FAIL")
        self.rows.append({"check_id": cid, "item": item, "result": result, "detail": detail})
        print(f"  {cid} {result:4s} {item}: {detail[:150]}")


def details(ds, ids):
    return {pid: load(ds, f"places/{pid}.json") for pid in ids}


# ───────────────────────── 표본 필터(핸드오프 4.1·7.2)를 파이썬으로 다시 계산 ─────────────────────────
def pet_any(s):
    c = s["cond"].get("PET_ACCOMPANY")
    return bool(c) and c["status"] == "MET" and c["qualifier"] in C.REQUIREMENT_LEVELS["PET_ACCOMPANY"]["ANY_AREA"]


def pet_all(s):
    c = s["cond"].get("PET_ACCOMPANY")
    return bool(c) and c["status"] == "MET" and c["qualifier"] in C.REQUIREMENT_LEVELS["PET_ACCOMPANY"]["ALL_AREAS"]


def acc_has(s, items=()):
    a = s["cond"].get("ACCESSIBILITY")
    if not a:
        return False
    ok = set(a["text_items"]) | set(a["met_items"])
    return all(i in ok for i in items) if items else bool(ok)


def park_has(s):
    c = s["cond"].get("PUBLIC_PARKING_WITHIN_300M")
    return bool(c) and (c["status"] == "MET" or (c["status"] == "INDETERMINATE" and c["reason"] == "PARKING_CANDIDATE_CRS_UNVERIFIED"))


def sample_table(index):
    P = index["places"]
    names = lambda xs: sorted(s["name"] for s in xs)  # noqa: E731
    t = {}
    t["없음"] = (len(P), sum(1 for s in P if s["location"]))
    t["유형 관광지"] = len([s for s in P if s["anchor_source"] == "tourapi" and s["category"]["group"] != "food"])
    t["유형 음식점"] = len([s for s in P if s["category"]["group"] == "food"])
    t["유형 음식점, 식품접객업 제외"] = len([s for s in P if s["category"]["group"] == "food" and s["anchor_source"] != "foodservice"])
    t["유형 주차장"] = len([s for s in P if s["anchor_source"] == "parking"])
    t["지역 동 미확인만"] = len([s for s in P if s["area"]["group_code"] is None])
    t["반려동물 동반 가능만"] = names([s for s in P if pet_any(s)])
    t["반려동물 전 구역만"] = names([s for s in P if pet_all(s)])
    t["무장애 원문 있는 곳만"] = len([s for s in P if acc_has(s)])
    t["무장애 항목 접근로"] = len([s for s in P if acc_has(s, ("route",))])
    t["무장애 항목 화장실"] = len([s for s in P if acc_has(s, ("restroom",))])
    t["무장애 항목 엘리베이터"] = len([s for s in P if acc_has(s, ("elevator",))])
    t["주차 후보 있는 곳만"] = len([s for s in P if park_has(s)])
    t["반려동물+무장애"] = len([s for s in P if pet_any(s) and acc_has(s)])
    t["반려동물+무장애+주차"] = len([s for s in P if pet_any(s) and acc_has(s) and park_has(s)])
    t["반려동물만 적용 제외 주차장"] = len([s for s in P if s["anchor_source"] == "parking"])
    return t


SAMPLE_EXPECTED = {
    "없음": (16, 15), "유형 관광지": 5, "유형 음식점": 8, "유형 음식점, 식품접객업 제외": 3, "유형 주차장": 3,
    "지역 동 미확인만": 7, "반려동물 동반 가능만": sorted(["경암동 철길마을", "금강습지생태공원"]),
    "반려동물 전 구역만": ["경암동 철길마을"], "무장애 원문 있는 곳만": 4, "무장애 항목 접근로": 4, "무장애 항목 화장실": 2,
    "무장애 항목 엘리베이터": 1, "주차 후보 있는 곳만": 5, "반려동물+무장애": 2, "반려동물+무장애+주차": 0,
    "반려동물만 적용 제외 주차장": 3,
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-determinism", action="store_true", help="재생성 바이트 비교를 건너뛴다(빠른 확인용)")
    args = ap.parse_args(argv)
    ck = Checks()
    print("UI-V0 화면 데이터 검사")
    protected_before = official_hashes()
    try:
        data = GD.contract_view(CD.load())
        ck.add("U01", "계약 로더 검사·계약 버전", data is not None and CD.read_manifest()["contract_version"] == C.CONTRACT_VERSION,
               f"계약 v{C.CONTRACT_VERSION} 공식 표 검사 통과(버전·매니페스트 해시·기본키·정렬·참조)")
    except CD.ContractDataError as e:
        ck.add("U01", "계약 로더 검사·계약 버전", False, str(e))
        return finish(ck)

    meta = load("full", "meta.json")
    index = load("full", "places-index.json")
    P = index["places"]
    cm_sha = B.sha256_file(C.CONTRACT_MANIFEST)
    ck.add("U02", "데이터 버전·입력 해시 기록", meta["contract_version"] == C.CONTRACT_VERSION and meta["contract_manifest_sha256"] == cm_sha
           and all((B.sha256_lf(i["path"]) if "sha256_lf" in i else B.sha256_file(i["path"])) == i.get("sha256_lf", i.get("sha256"))
                   for i in meta["inputs"]),
           f"meta.json 계약 v{meta['contract_version']}, 매니페스트 {cm_sha[:12]}…, 입력 {len(meta['inputs'])}개 해시가 현재 파일과 같음")

    scope = Counter(s["anchor_source"] for s in P)
    exp = {"places": 6481, "tourapi": 330, "foodservice": 5975, "parking": 176}
    got = {"places": len(P), **{k: scope[k] for k in ("tourapi", "foodservice", "parking")}}
    ck.add("U03", "장소 범위 건수", got == exp and all(meta["scope"][k] == v for k, v in exp.items()), f"{got} (기대 {exp})")

    contract_ids = [p["place_id"] for p in data["places"]]
    idx_ids = [s["place_id"] for s in P]
    files = sorted(f.stem for f in (OUT / "full" / "places").glob("*.json"))
    ck.add("U04", "장소 집합 일치·병합 0", idx_ids == contract_ids and files == sorted(contract_ids),
           f"목록 {len(idx_ids):,}곳·상세 파일 {len(files):,}개가 계약 places.csv와 같은 집합·순서(합치거나 뺀 장소 없음)")

    # 조건 판정 전수 대조
    A = {(a["place_id"], a["condition"]): a for a in data["condition_assertions"]}
    O = {o["observation_id"]: o for o in data["condition_observations"]}
    det = {pid: load("full", f"places/{pid}.json") for pid in contract_ids}
    seen, bad, promoted, derived_bad, obs_bad, nonapp = 0, [], [], [], [], []
    for pid, dd in det.items():
        anchor = dd["anchor_source"]
        for cv in dd["conditions"]:
            key = (pid, cv["condition"])
            a = A.get(key)
            seen += 1
            if a is None:
                nonapp.append(key)
                continue
            same = (cv["status"], cv["reason"], cv.get("qualifier", ""), cv.get("conflict", "NONE"), cv["resolution_rule"]) == \
                   (a["status"], a["reason"], a["qualifier"], a["conflict"], a["resolution_rule"])
            if not same:
                bad.append(key)
            if a["status"] in NON_DECISIVE and cv["status"] == "MET":
                promoted.append(key)
            if (cv["derived"] == "default") != (a["resolution_rule"] == "NO_OBSERVATION"):
                derived_bad.append(key)
            ids = [i for i in a["observation_ids"].split(";") if i]
            got_obs = cv.get("observations", [])
            if [o["observation_id"] for o in got_obs] != ids or any(
                    (o["raw_value"], o["source_record_key"], o["source_field"], o["status"], o["reason"], o.get("qualifier", "")) !=
                    (O[o["observation_id"]]["raw_value"], O[o["observation_id"]]["source_record_key"], O[o["observation_id"]]["source_field"],
                     O[o["observation_id"]]["status"], O[o["observation_id"]]["reason"], O[o["observation_id"]]["qualifier"])
                    for o in got_obs):
                obs_bad.append(key)
        expected = sum(1 for c in B.CONDITION_ORDER if C.is_applicable(c, anchor))
        if len(dd["conditions"]) != expected:
            nonapp.append((pid, f"조건 수 {len(dd['conditions'])}≠{expected}"))
    ck.add("U05", "조건 판정 전수 일치", seen == len(A) and not bad, f"상세의 판정 {seen:,}건 = 계약 {len(A):,}건, 다른 값 {len(bad)}건 {bad[:3]}")
    ck.add("U06", "미확인 조건 MET 승격 0", not promoted,
           f"INDETERMINATE·NO_INFORMATION·NOT_COLLECTED → MET 0건; 화면 MET {sum(1 for d in det.values() for c in d['conditions'] if c['status']=='MET')}건 = 계약 MET {sum(1 for a in A.values() if a['status']=='MET')}건")
    ck.add("U07", "적용 대상 아닌 조건 0", not nonapp,
           f"주차장 176곳은 운영시간 1행만, 관광정보·식품접객업은 31행; 위반 {nonapp[:3]}")
    dflt = sum(1 for d in det.values() for c in d["conditions"] if c["derived"] == "default")
    ck.add("U08", "관측 판정과 기본 규칙 판정 구분", not derived_bad,
           f"default {dflt:,}건(=NO_OBSERVATION 181,053), observed {seen - dflt:,}건; 어긋남 {len(derived_bad)}")
    ck.add("U09", "관측 원문 값 무변경", not obs_bad, f"관측 {len(O):,}건의 ID·원천 레코드·필드·원문·상태가 계약과 같음; 다른 것 {obs_bad[:3]}")

    # 요약(목록) 규칙
    sum_bad = []
    for s in P:
        dd = det[s["place_id"]]
        conds = {c["condition"]: c for c in dd["conditions"]}
        pet = s["cond"].get("PET_ACCOMPANY")
        if pet and (pet["status"], pet["qualifier"], pet["reason"]) != (conds["PET_ACCOMPANY"]["status"], conds["PET_ACCOMPANY"].get("qualifier", ""), conds["PET_ACCOMPANY"]["reason"]):
            sum_bad.append((s["place_id"], "pet"))
        acc = s["cond"].get("ACCESSIBILITY")
        if acc:
            items = [conds[f"ACCESSIBILITY.{f}"] for f in B.ACC_FIELDS]
            st = Counter(c["status"] for c in items)
            exp_sum = "MET" if st["MET"] else "INDETERMINATE" if st["INDETERMINATE"] else "NO_INFORMATION" if st["NO_INFORMATION"] else "NOT_COLLECTED"
            text = [f for f, c in zip(B.ACC_FIELDS, items) if c["status"] == "INDETERMINATE" and c["reason"] == "ACC_TEXT_PRESENT"]
            if acc["summary"] != exp_sum or acc["text_items"] != text:
                sum_bad.append((s["place_id"], "acc"))
        pk = s["cond"].get("PUBLIC_PARKING_WITHIN_300M")
        if pk and pk["candidate_count"] != len(dd["nearby_parking"]):
            sum_bad.append((s["place_id"], "parking"))
        if s["anchor_source"] == "parking" and set(s["cond"]) != {"OPERATING_HOURS"}:
            sum_bad.append((s["place_id"], "parking-applicability"))
    acc_text = sum(1 for s in P if s["cond"].get("ACCESSIBILITY", {}).get("summary") == "INDETERMINATE")
    ck.add("U10", "목록 요약 규칙(핸드오프 3.3·4.1)", not sum_bad,
           f"반려동물·무장애 요약·주차 후보 수가 상세 판정과 같음. 무장애 원문 있는 곳 {acc_text}곳, 무장애 MET 0곳; 어긋남 {sum_bad[:3]}")

    # 관계·동일 장소 후보
    rel_total = sum(len(d["nearby_parking"]) for d in det.values())
    rev_total = sum(len(d["parking_of"]) for d in det.values())
    cand_ids = {c["candidate_id"] for d in det.values() for c in d["identity"]}
    decisions = Counter(c["identity_decision"] for d in det.values() for c in d["identity"])
    merged = [d["place_id"] for d in det.values() if d["place_status"] != "ACTIVE"]
    pair_ok = all(c["other_place_id"] in det and c["other_place_id"] != d["place_id"] for d in det.values() for c in d["identity"])
    ck.add("U11", "공간 관계·동일 장소 후보 미병합", rel_total == len(data["spatial_relations"]) == rev_total and len(cand_ids) == len(data["match_candidates"])
           and set(decisions) == {"UNDECIDED"} and pair_ok and not merged,
           f"근접 관계 {rel_total:,}건(역방향 {rev_total:,}건) = 계약 {len(data['spatial_relations']):,}; 후보 {len(cand_ids)}건 모두 UNDECIDED, "
           f"양쪽 장소가 각자 상세를 가짐; ACTIVE 아닌 장소 {len(merged)}")

    # 사진
    shown = [(d["place_id"], d["image"]) for d in det.values() if d["image"]]
    img_ok = all(i["url"].startswith("https://") and i["license_code"] in B.LICENSE_LABELS for _, i in shown)
    st = Counter((d["image_status"] or {}).get("status", "not_tourapi") for d in det.values())
    ck.add("U12", "사진 이용 조건(https·공공누리 유형 확인)", img_ok and len(shown) == meta["images"]["shown"],
           f"표시 {len(shown)}곳(모두 https + Type1·Type3), 사유별 {dict(sorted(st.items()))}")

    # 조건 집계
    cov = load("full", "coverage.json")
    cc = {r["condition"]: r for r in data["condition_coverage"]}
    cov_ok = all(int(cc[r["condition"]][s]) == r["counts"][s] for r in cov["conditions"] for s in C.CONDITION_STATUS) and len(cov["conditions"]) == 31
    ck.add("U13", "조건 집계 = condition_coverage.csv", cov_ok, f"조건 {len(cov['conditions'])}개의 적용 대상·상태별 건수가 계약 집계와 같음")

    # 표본
    s_index = load("sample", "places-index.json")
    s_meta = load("sample", "meta.json")
    table = sample_table(s_index)
    diffs = {k: (table[k], v) for k, v in SAMPLE_EXPECTED.items() if table[k] != v}
    ck.add("U14", "표본 16곳 필터 기대값(핸드오프 7.2)", not diffs and s_meta["scope"]["places"] == 16,
           f"없음 16·마커 15, 관광지 5, 음식점 8(식품접객업 제외 3), 주차장 3, 동 미확인 7, 반려동물 2·전 구역 1, 무장애 원문 4"
           f"(접근로 4·화장실 2·엘리베이터 1), 주차 후보 5, 복합 2→0; 다른 것 {diffs}")
    sd = details("sample", [s["place_id"] for s in s_index["places"]])
    dong = sd["P-tourapi-129509"]
    val = sd["P-foodservice-1989001002173857"]
    pk_names = [n["parking_name"] for n in dong["nearby_parking"]]
    kyung = sd["P-tourapi-2605528"]
    exp71 = [
        ("동국사 후보 1~3", pk_names == ["삼학동 1", "월명동 2", "월명동 11"] and [n["distance_m"] for n in dong["nearby_parking"]] == ["51.6", "206.9", "230.6"]),
        ("발렌타인 후보 3곳·표본 밖", len(val["nearby_parking"]) == 3 and all(n["parking_name"] is None for n in val["nearby_parking"])),
        ("발렌타인 원천 N 그대로", next(c for c in val["conditions"] if c["condition"] == "PET_ACCOMPANY")["observations"][0]["raw_value"] == "N"),
        ("경암동 조건 31행·기본 1", len(kyung["conditions"]) == 31 and sum(1 for c in kyung["conditions"] if c["derived"] == "default") == 1),
        ("충남옥 좌표 없음", sd["P-foodservice-1973001002173391"]["location"] is None),
        ("금강호 리 → 성산면", sd["P-tourapi-1624685"]["area"]["group_label"] == "성산면" and sd["P-tourapi-1624685"]["area"]["level"] == "ri"),
        ("월명동 2 지역 명산동", sd["P-parking-PARK-0162"]["area"]["label"] == "명산동"),
        ("해송 후보 HIGH 2.1m 미병합", any(c["other_place_id"] == "P-foodservice-2008001002180707" and c["confidence_grade"] == "HIGH" and c["distance_m"] == "2.1"
                                       for c in sd["P-tourapi-2569129"]["identity"])),
        ("새만금횟집 모호 후보", any(c["ambiguous"] == "Y" for c in sd["P-foodservice-2008001002180648"]["identity"])),
        ("등대로 매칭 평가 안 함", any(e["state"] == "NOT_EVALUATED" for e in sd["P-tourapi-1305903"]["evaluations"])),
    ]
    ck.add("U15", "표본 곳별 기대 표시(핸드오프 7.1)", all(ok for _, ok in exp71),
           "; ".join(f"{n} {'예' if ok else '아니오'}" for n, ok in exp71))

    fm_ok, fm_detail = True, []
    for pid in s_meta["sample_place_ids"]:
        f = load("sample", f"formats/{pid}.json")
        rows = {r["info"]: r for r in f["field_map"]}
        if len(rows) != 23 or any(r["value_check"] == "값 다름" for r in rows.values()) or not rows["장소 ID"]["xml_lines"] or not rows["장소 ID"]["jsonld_lines"]:
            fm_ok = False
            fm_detail.append(pid)
    v = load("sample", f"formats/{s_meta['sample_place_ids'][0]}.json")["meta"]["validation"]["generated"]
    ck.add("U16", "XML·JSON-LD 표현 비교 조각", fm_ok and v.get("xsd") == "PASS" and v.get("dtd") == "PASS",
           f"표본 16곳 모두 대응표 23행, '같음' 행 값 대조 불일치 0, 원본 줄 범위 있음; 이번 생성 때 표본 XML DTD {v.get('dtd')}·XSD {v.get('xsd')}; 문제 {fm_detail}")

    # 비밀정보(패턴만; .env를 읽지 않는다)
    from scripts.security import check_secrets as S
    hits = []
    for ds in B.DATASETS:
        for p in sorted((OUT / ds).rglob("*.json")):
            if S.scan_bytes(p.read_bytes(), str(p), {}):
                hits.append(str(p.relative_to(ROOT)))
    ck.add("U17", "키 형태 문자열 0", not hits, f"화면 데이터 {sum(1 for ds in B.DATASETS for _ in (OUT / ds).rglob('*.json')):,}개 파일에서 키 형태 할당문 {len(hits)}건 {hits[:3]}")

    gz = meta["places_index_bytes"]["gzip"]
    ck.add("U18", "places-index 크기(핸드오프 9.2 목표 500KB)", "PASS" if gz <= 500_000 else "WARN",
           f"원본 {meta['places_index_bytes']['raw']:,}B, gzip {gz:,}B")

    if args.skip_determinism:
        ck.add("U19", "재생성 바이트 동일", "SKIP", "--skip-determinism")
    else:
        same, detail = determinism()
        ck.add("U19", "재생성 바이트 동일(build.json 제외)", same, detail)

    protected_after = official_hashes()
    changed_inputs = sorted(p for p in protected_before.keys() | protected_after.keys()
                            if protected_before.get(p) != protected_after.get(p))
    ck.add("U20", "검사 전후 공식 데이터 SHA-256 불변", not changed_inputs,
           f"공식 입력/산출물 {len(protected_before):,}개 검사 전후 바이트 해시 비교; 변경 {changed_inputs[:5]}")
    return finish(ck)


def tree_hashes(root: Path) -> dict:
    return {str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != "build.json"}


def determinism():
    base = {ds: tree_hashes(OUT / ds) for ds in B.DATASETS}
    tmp = Path(tempfile.mkdtemp(prefix="jdt-ui-det-"))
    try:
        results = []
        for n in (1, 2):
            out = tmp / f"run{n}"
            if B.main(["--out", str(out)]) != 0:
                return False, f"재생성 {n} 실패"
            results.append({ds: tree_hashes(out / ds) for ds in B.DATASETS})
        same = all(r == base for r in results)
        n_files = sum(len(v) for v in base.values())
        return same, f"두 번 더 만든 {n_files:,}개 파일이 현재 산출물과 바이트 단위로 같음 {same}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def official_hashes():
    """Detect mutations caused by this run even in an intentionally modified worktree."""
    paths = {ROOT / "data/entities.json", ROOT / "data/entities-draft.json"}
    for directory in ("raw", "contract", "xml", "jsonld", "clean", "rdf"):
        paths.update(p for p in (ROOT / "data" / directory).rglob("*") if p.is_file())
    out = {}
    for p in sorted(paths):
        h = hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        out[p.relative_to(ROOT).as_posix()] = h.hexdigest()
    return out


def finish(ck):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check_id", "item", "result", "detail"], lineterminator="\n")
        w.writeheader()
        w.writerows(ck.rows)
    c = Counter(r["result"] for r in ck.rows)
    print(f"결과 {dict(c)} → {LOG.relative_to(ROOT)}")
    return 1 if c.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
