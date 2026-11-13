"""
scripts/contract/contract_data.py
----------------------------------
공식 데이터 계약 산출물(data/contract/)을 읽는 읽기 전용 최소 인터페이스(S2-B2).
XML·JSON-LD·RDF·UI·분석 코드는 구형 산출물(jdt_contract.LEGACY_MASTER_FILES, 정규화본의 구형 K 임시 열 등)을
직접 읽지 않고 이 모듈로 읽는다. 경로는 jdt_contract.OFFICIAL_DATA_PATHS·SUPPORT_DATA_PATHS가 정한다.

보장
  - 값은 모두 문자열이다. 식별자를 숫자로 바꾸지 않고 빈 값은 빈 문자열로 둔다(NaN·None으로 바꾸지 않음).
    조건의 미확인 상태(INDETERMINATE·NO_INFORMATION·NOT_COLLECTED)는 status 값 그대로 둔다.
  - 계약 버전: manifest.json의 contract_version이 jdt_contract.CONTRACT_VERSION과 다르면 읽지 않는다.
  - 무결성: 파일 바이트가 매니페스트 해시와 같고, 기본키가 고유하고, 표 사이 참조가 모두 이어진다.
  - 결정론: 파일에 저장된 순서 그대로 돌려주고, 그 순서가 표마다 정한 정렬 키와 맞는지 확인한다.
  - 구분: 원천 레코드·장소·매칭 후보, 조건 관측·조건 판정은 서로 다른 표로 돌려준다. 합치거나 덮어쓰지 않는다.

사용
    from scripts.contract import contract_data as CD
    data = CD.load()                              # 검사한 뒤 {표 이름: [행 dict, ...]}
    places = data["places"]
    CD.k5_concept_map("TourAPI_contenttypeid")    # 원천 분류 코드 → JDT SKOS 개념(k5_category_skos_map.csv)
검사만: py -I -X utf8 scripts/contract/contract_data.py
"""

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import jdt_contract as C  # noqa: E402

K5_SKOS_MAP = "data/metadata/k5_category_skos_map.csv"

# 표 → (기본키 열, 정렬 키). 정렬 키가 None이면 순서를 검사하지 않는다(사람이 쓰는 검토 기록, 조건 목록 순서).
TABLE_KEYS = {
    "source_records": (("source_record_key",), lambda r: (r["source_record_key"],)),
    "places": (("place_id",), lambda r: (r["place_id"],)),
    "place_source_links": (("place_id", "source_record_key"), lambda r: (r["place_id"], r["source_record_key"])),
    "parking_id_registry": (("parking_id",), lambda r: (r["parking_id"],)),
    "match_evaluations": (("evaluation_id",), lambda r: (r["subject_record"],)),
    "match_candidates": (("candidate_id",), lambda r: (r["candidate_id"],)),
    "match_reviews": (("review_id",), None),
    "condition_observations": (("observation_id",), lambda r: (r["place_id"], r["condition"], r["source_record_key"])),
    "condition_assertions": (("place_id", "condition"), lambda r: (r["place_id"],)),
    "condition_coverage": (("condition",), None),
    "spatial_relations": (("relation_id",), lambda r: (r["subject_place_id"], int(r["rank"]), r["object_place_id"])),
    "source_records_out_of_scope": (("source_record_key",), lambda r: (r["source_record_key"],)),
    "id_repair_log": (("file", "row", "column"), lambda r: (r["file"], int(r["row"]), r["column"])),
    "legacy_canonical_place_id_map": (("legacy_canonical_place_id", "source_record_key"),
                                      lambda r: (r["legacy_canonical_place_id"], r["source_record_key"])),
}


class ContractDataError(Exception):
    """계약 산출물이 버전·해시·키·참조 검사를 통과하지 못했다."""

    def __init__(self, problems):
        super().__init__(f"계약 산출물 검사 실패 {len(problems)}건: {problems[:5]}")
        self.problems = problems


def table_paths() -> dict:
    return {**C.OFFICIAL_DATA_PATHS, **C.SUPPORT_DATA_PATHS}


def read_rows(path: Path) -> list:
    """CSV를 행 dict 목록으로 읽는다. 값은 모두 문자열이고 빈 값은 빈 문자열이다."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_manifest(root: Path = ROOT) -> dict:
    with open(root / C.CONTRACT_MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def load(root: Path = ROOT, verify: bool = True) -> dict:
    """공식 표와 감사·호환 표를 읽는다. verify=True면 검사에 실패할 때 ContractDataError를 던진다."""
    data = {name: read_rows(root / rel) for name, rel in table_paths().items()}
    if verify:
        problems = check(data, root)
        if problems:
            raise ContractDataError(problems)
    return data


def check(data: dict, root: Path = ROOT) -> list:
    """계약 버전, 매니페스트 해시, 기본키, 정렬 순서, 표 사이 참조를 검사해 문제 목록을 돌려준다."""
    problems = []
    manifest = read_manifest(root)
    if manifest.get("contract_version") != C.CONTRACT_VERSION:
        problems.append(f"계약 버전 불일치: 산출물 {manifest.get('contract_version')} / 코드 {C.CONTRACT_VERSION}")
    recorded = {o["path"]: o["sha256"] for o in manifest.get("outputs", [])}
    for rel in table_paths().values():
        if recorded.get(rel) != hashlib.sha256((root / rel).read_bytes()).hexdigest():
            problems.append(f"매니페스트 해시 불일치: {rel}")
    for name, rows in data.items():
        pk, order = TABLE_KEYS[name]
        keys = [tuple(r[c] for c in pk) for r in rows]
        if len(set(keys)) != len(keys):
            problems.append(f"기본키 중복: {name}")
        if order and any(order(a) > order(b) for a, b in zip(rows, rows[1:])):
            problems.append(f"정렬 순서 위반: {name}")
    return problems + reference_problems(data)


def reference_problems(d: dict) -> list:
    """표 사이 참조와 상태 어휘. 원천 레코드·장소·후보, 관측·판정을 서로 섞지 않았는지도 본다."""
    out = []
    records = {r["source_record_key"] for r in d["source_records"]}
    places = {p["place_id"]: p for p in d["places"]}
    links = {(l["place_id"], l["source_record_key"]) for l in d["place_source_links"]}
    evaluations = {e["evaluation_id"] for e in d["match_evaluations"]}
    candidates = {c["candidate_id"]: c for c in d["match_candidates"]}
    observations = {o["observation_id"]: o for o in d["condition_observations"]}

    def need(ok, what):
        if not ok:
            out.append(what)

    for p in places.values():
        need((p["place_id"], p["anchor_source_record_key"]) in links, f"장소의 기준 레코드 연결 없음 {p['place_id']}")
    for l in d["place_source_links"]:
        need(l["place_id"] in places and l["source_record_key"] in records, f"연결 참조 {l['place_id']}·{l['source_record_key']}")
        need(l["link_basis"] in ("ANCHOR", "SHARED_CONTENT_ID"), f"승인 근거 없는 연결 {l['place_id']}·{l['link_basis']}")
    for e in d["match_evaluations"]:
        need(e["subject_record"] in records, f"평가 대상 참조 {e['evaluation_id']}")
    for c in candidates.values():
        need(c["left_record"] in records and c["right_record"] in records and c["evaluation_id"] in evaluations,
             f"후보 참조 {c['candidate_id']}")
        need(C.identity_is_valid(c), f"후보 동일성 결정 근거 {c['candidate_id']}")
    for r in d["match_reviews"]:
        need(not C.validate_review(r, candidates), f"검토 기록 {r.get('review_id')}")
    for o in observations.values():
        need((o["place_id"], o["source_record_key"]) in links, f"관측의 장소·원천 연결 없음 {o['observation_id']}")
        need(o["status"] in C.CONDITION_STATUS and o["reason"] in C.REASON_CODES, f"관측 상태·사유 {o['observation_id']}")
    for a in d["condition_assertions"]:
        p = places.get(a["place_id"])
        need(p is not None and C.is_applicable(a["condition"], p["anchor_source"]), f"판정 대상 {a['place_id']}·{a['condition']}")
        need(a["status"] in C.CONDITION_STATUS and a["reason"] in C.REASON_CODES, f"판정 상태·사유 {a['place_id']}·{a['condition']}")
        ids = [i for i in a["observation_ids"].split(";") if i]
        need(all(i in observations and observations[i]["place_id"] == a["place_id"]
                 and observations[i]["condition"] == a["condition"] for i in ids), f"판정 근거 관측 {a['place_id']}·{a['condition']}")
    for s in d["spatial_relations"]:
        need(s["subject_place_id"] in places and s["object_place_id"] in places, f"공간 관계 참조 {s['relation_id']}")
    for r in d["source_records_out_of_scope"]:
        need(r["source_record_key"] not in records, f"범위 밖 레코드가 활성 레코드에 있음 {r['source_record_key']}")
    for m in d["legacy_canonical_place_id_map"]:
        need(m["place_id"] in places and m["source_record_key"] in records
             and (m["place_id"], m["source_record_key"]) in links, f"구형 ID 대응 참조 {m['legacy_canonical_place_id']}")
        need(not m["candidate_id"] or m["candidate_id"] in candidates, f"구형 ID 대응 후보 {m['legacy_canonical_place_id']}")
    return out


def k5_concept_map(source_vocab: str, root: Path = ROOT) -> dict:
    """원천 분류 체계(source_vocab)의 코드 → JDT SKOS 개념 ID. 매핑표에 없는 체계면 KeyError.
    Foodservice 정규화본의 구형 K5 값 food는 업종을 구분하지 않으므로 이 표로 바꾸지 않는다(Foodservice_INDUTY_NM을 쓴다)."""
    rows = [r for r in read_rows(root / K5_SKOS_MAP) if r["source_vocab"] == source_vocab]
    if not rows:
        raise KeyError(f"SKOS 매핑표에 없는 분류 체계: {source_vocab}")
    return {r["source_code"]: r["skos_concept_id"] for r in rows}


def main():
    try:
        data = load()
    except ContractDataError as e:
        for p in e.problems[:20]:
            print(f"  {p}")
        print(f"[실패] 계약 산출물 검사 실패 {len(e.problems)}건")
        return 1
    print(f"계약 v{C.CONTRACT_VERSION} 산출물 검사 통과")
    for name, rows in data.items():
        kind = "공식" if name in C.OFFICIAL_DATA_PATHS else "감사·호환"
        print(f"  {kind:5s} {name:32s} {len(rows):>8,}행  {table_paths()[name]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
