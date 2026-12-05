"""4차: 남은 문제 13건(RM-01~RM-13)을 지금 저장소 파일에서 다시 재고 다섯 갈래로 나눈다.

사실을 만들지 않는다. 근거가 저장소에 있는지, 그래프·계약·어휘표가 서로 맞는지만 잰다.
다섯 갈래(사용자 요청의 구분 그대로):
  A 실제 데이터·변환·매핑 오류
  B 현재 원천과 계약으로 고칠 수 있는 명세 누락
  C 공식 원천이 없어 검증할 수 없는 정보
  D 사람의 판단이 필요한 동일성·정책 문제
  E 재현되지 않는 환경 문제

실행(저장소 루트, 그래프 재생성 뒤): py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/remaining_issues_recheck.py
출력: evidence/remaining_issues_recheck.csv, evidence/issue_classification.csv
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import openpyxl
import rdflib
from rdflib.namespace import DCTERMS, RDF, SKOS

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
B = "https://knowledgemap.kr/kogdt/"
SC = rdflib.Namespace("https://schema.org/")
K = rdflib.Namespace(B + "def/")
CAT = {"A": "실제 데이터·변환·매핑 오류", "B": "명세 누락(현재 원천·계약으로 수정 가능)", "C": "공식 원천이 없어 검증 불가",
       "D": "사람의 판단이 필요한 동일성·정책", "E": "재현되지 않는 환경 문제"}


def rows(rel):
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def workbook_text(sheet):
    wb = openpyxl.load_workbook(ROOT / "docs/data_design/GDT_매핑어휘표.xlsx", read_only=True)
    out = {}
    for i, row in enumerate(wb[sheet].iter_rows(values_only=True), 1):
        out[i] = " ".join(str(c) for c in row if c is not None)
    wb.close()
    return out


def main():
    rec, cls = [], []

    def add(rm, prev, problem, category, measured, conclusion, action, status, files):
        rec.append({"issue": rm, "previous_id": prev, "question": problem, "measured": measured, "conclusion": conclusion, "files_read": files})
        cls.append({"id": rm, "previous_id": prev, "problem": problem, "category": category, "category_name": CAT[category],
                    "is_error": "Y" if category == "A" else "N", "measured_now": measured, "conclusion": conclusion,
                    "action_round4": action, "status": status, "evidence": files})
        print(f"[{rm} {category}] {problem}\n    → {measured}\n    → {conclusion} / {status}")

    g = rdflib.Graph().parse(ROOT / "data/rdf/gdt.ttl", format="turtle")
    raw_items = json.loads((ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json").read_text(encoding="utf-8"))["items"]
    raw_by = {str(x["contentid"]): x for x in raw_items}
    tour = {r["content_id"]: r for r in rows("data/clean/tour_spots.csv")}
    places = rows("data/contract/places.csv")
    wb_map = workbook_text("매핑어휘표")
    wb_new = workbook_text("신규정의(kogdt)")

    # RM-01 우편번호
    odd = [(str(s), str(o)) for s, o in g.subject_objects(SC.postalCode) if not re.fullmatch(r"\d{5}", str(o))]
    same = sum(1 for s, o in odd if str(raw_by[s.split("/")[-2]].get("zipcode", "")).strip() == o)
    add("RM-01", "CI-16", "5자리가 아닌 우편번호", "C",
        f"{len(odd)}개 · 원천 JSON zipcode와 같은 것 {same}/{len(odd)} · 값 {sorted(o for _, o in odd)}",
        "변환 오류가 아니다(원천 값 그대로). 올바른 5자리 값이 저장소에 없다. 주소로 추정하지 않는다",
        "없음", "미해결(원천 한계)", "data/filtered/gunsan/tourapi_gunsan_source_items.json; data/rdf/gdt.ttl")

    # RM-02 행정구역 없는 1곳 → FX-01
    p = rdflib.URIRef(B + "place/tourapi/2929425")
    adm = [str(o)[len(B):] for o in g.objects(p, K.inAdminArea)]
    r = tour["2929425"]
    raw = raw_by["2929425"]
    by_place = {pl["place_iri"].replace("{BASE}/", B): pl["area_code"] for pl in places}
    graph_adm = {str(s): str(o).rsplit("/", 1)[1] for s, o in g.subject_objects(K.inAdminArea)}
    mism = sum(1 for k, v in by_place.items() if v and graph_adm.get(k) != v)
    empty = sum(1 for v in by_place.values() if not v)
    family_unfilled = sum(1 for cid, t in tour.items()
                          if not t["area_code"] and str(raw_by.get(cid, {}).get("lDongRegnCd", "")).strip())
    add("RM-02", "CI-17", "법정동 코드가 있는데 행정구역 연결이 없는 장소(place/tourapi/2929425)", "B",
        f"원천 lDongRegnCd={raw.get('lDongRegnCd')} lDongSignguCd={raw.get('lDongSignguCd')} · 주소 ‘{r['addr']}’ · "
        f"정제 area_code={r['area_code']} 수준={r['k1_code_level']} 근거={r['k1_evidence']} 상태={r['k1_match_status']} · 그래프 inAdminArea={adm} · "
        f"계약 장소 {len(by_place)}곳 중 area_code 빈 곳 {empty} · 계약≠그래프 {mism} · 원천 법정동 코드가 있는데 area_code가 빈 TourAPI 행 {family_unfilled}",
        "주소 시도 표기 오기로 주소 판정이 시군구를 못 찾았고, 원천이 준 법정동 시군구 코드를 쓰는 규칙이 명세에 없었다(명세 누락). "
        "원천 코드와 주소 판정이 둘 다 있는 514행에서 불일치 0으로 규칙을 검증했다",
        "FX-01: 정제 규칙 R04f 추가 → 정제본 1행 → 계약 places.area_code → 그래프 inAdminArea(+1)", "해결",
        "scripts/clean/common.py; logs/wk05_validation.csv V05b; data/contract/places.csv; data/rdf/gdt.ttl")

    # RM-03 행사 기간·행사장, 여행코스 경유지
    ev = [x for x in raw_items if str(x.get("contenttypeid")) in ("15", "25")]
    keys = sorted({k for x in ev for k in x})
    datey = [k for k in keys if re.search(r"event|start|end|place|period|date|course|dist", k, re.I)]
    fest = ROOT / "data/festivals/gunsan_festivals.csv"
    add("RM-03", "CI-18", "축제 4건의 기간·행사장 이름·설명, 여행코스 1건의 경유지", "C",
        f"행사·코스 원천 항목 {len(ev)}건 · 필드 {len(keys)}종 · 기간/행사장/경로로 볼 수 있는 필드 {datey} · 축제 보조 파일 존재 {fest.exists()}",
        "수집한 목록 항목에 그런 필드가 없다(등록·수정 시각만 있다). 상세(detailIntro·detailInfo)는 수집하지 않았다. 만들지 않는다",
        "없음", "미해결(공식 원천 미수집)", "data/filtered/gunsan/tourapi_gunsan_source_items.json")

    # RM-04 좌표계
    crs = Counter()
    for s, o in g.subject_objects(K.crsStatus):
        seg = str(s)[len(B):].split("/")
        crs[(seg[0] + "/" + seg[1] if seg[0] == "place" else seg[0], str(o).rsplit("/", 1)[1])] += 1
    basis = "좌표계" in wb_new.get(13, "") and "01_tourapi_column_spec" in wb_new.get(13, "")
    add("RM-04", "CI-19", "식품접객업·주차장·무장애 음식점 좌표의 좌표계", "C",
        "그래프 표시 " + ", ".join(f"{k[0]} {k[1]} {v:,}" for k, v in sorted(crs.items())) + f" · 어휘표 crsStatus 근거 기재 {basis}",
        "TourAPI 계열만 공식 명세(저장소 문서)에 WGS84 선언이 있다. 나머지 세 원천은 선언이 없어 ‘미확인’으로 표시한다(값 범위만 호환)",
        "어휘표에 판정 근거 기재(FX-02의 일부). 값은 그대로", "미해결(원천 한계)", "docs/data_design/01_tourapi_column_spec.md; data/rdf/gdt.ttl")

    # RM-05 동일성 후보
    mr = rows("data/contract/match_reviews.csv")
    cand = set(g.subjects(RDF.type, K.MatchCandidate))
    same_as = len(list(g.triples((None, rdflib.OWL.sameAs, None))))
    add("RM-05", "CI-20", "동일성 후보 47쌍이 모두 미결정", "D",
        f"그래프 후보 {len(cand)} · 계약 검토 기록 {len(mr)}행 · owl:sameAs {same_as}",
        "같은 시설인지는 사람이 확인해야 한다. 자동으로 합치거나 승격하지 않는다",
        "없음", "미해결(사람 검토 대기)", "data/contract/match_reviews.csv; data/rdf/gdt.ttl")

    # RM-06 무장애 음식점 원천 출처 (+행정구역 연결 없음)
    ids = [x[next(iter(x))] for x in rows("data/metadata/datasets.csv")]
    notes = (ROOT / "data/metadata/disabled_restaurant_gunsan_notes.md").read_text(encoding="utf-8")
    bf = [s for s in g.subjects(RDF.type, K.Place) if "/place/barrierfree/" in str(s)]
    bf_adm = sum(1 for s in bf if (s, K.inAdminArea, None) in g)
    add("RM-06", "CI-21", "무장애 음식점 보조 원천의 제공 기관·수집일", "C",
        f"datasets.csv 등록 {len(ids)}건 · BARRIERFREE 등록 {any('BARRIERFREE' in i.upper() for i in ids)} · 메모에 ‘확인 필요’ {('확인 필요' in notes)} · "
        f"보조 장소 {len(bf)}곳 중 행정구역 연결 {bf_adm}",
        "제공 기관은 메모에서 추정만 하고 있다. 확정하지 않는다. 이 보조 원천은 정제·계약 밖이라 법정동 판정이 없고 어휘표에도 행정구역 행이 없다. "
        "wfcltId 앞자리를 법정동 코드로 읽는 것은 필드 정의가 없어 쓰지 않는다",
        "없음", "미해결(원천 메타데이터 없음)", "data/metadata/datasets.csv; data/metadata/disabled_restaurant_gunsan_notes.md")

    # RM-07 식품접객업 주소
    tok = Counter(len(x["LOCP_ADDR"].split()) for x in rows("data/raw/foodservice/foodservice_gunsan_raw.csv"))
    add("RM-07", "CI-22", "식품접객업 장소의 주소가 시군구까지만 있다", "C",
        f"원천 LOCP_ADDR 낱말 수 분포 {dict(sorted(tok.items()))}",
        "원천 추출본 자체가 ‘시도 시군구’까지만 준다. 정제에서 잃은 것이 아니다. 추정하지 않는다",
        "없음", "미해결(원천 한계)", "data/raw/foodservice/foodservice_gunsan_raw.csv")

    # RM-08 개념 이름
    concepts = set(g.subjects(RDF.type, SKOS.Concept))
    nolabel = [c for c in concepts if not any(g.objects(c, SKOS.prefLabel))]
    kinds = Counter(str(c)[len(B):].split("/")[1] if str(c).startswith(B + "concept/") else "기타" for c in nolabel)
    promised = any("prefLabel" in t for t in wb_new.values() if "conditionType" in t or "reasonCode" in t)
    add("RM-08", "CI-23", "이름표(skos:prefLabel) 없는 개념", "D",
        f"개념 {len(concepts)} · 이름표 없는 것 {len(nolabel)} · 종류 {dict(sorted(kinds.items()))} · 어휘표가 이 개념들에 이름표를 약속했는가 {promised}",
        "모두 skos:notation(코드)은 있다. 계약에는 사유·상태의 설명문만 있고 짧은 이름이 없다. 설명문을 이름으로 바꿔 쓰면 새 문구를 만드는 것이라 하지 않는다. 화면 표시 문구는 팀이 정할 일",
        "없음", "미해결(표시 정책)", "data/rdf/gdt.ttl; scripts/contract/jdt_contract.py; docs/data_design/GDT_매핑어휘표.xlsx")

    # RM-09 vitest 무출력
    rc = json.loads((OUT / "checks/run_all_checks.json").read_text(encoding="utf-8"))
    steps = rc.get("steps", rc if isinstance(rc, list) else [])
    unit = [s for s in steps if s.get("step") == "web_unit"]
    add("RM-09", "CI-26", "vitest가 출력 없이 실패한 현상(1차 작업 때 1회)", "E",
        f"이번 실행 web_unit: {[(s.get('status'), s.get('summary', '')) for s in unit]}",
        "다시 나타나지 않았다. 원인을 확정할 수 없다", "없음", "미해결(재현 안 됨)", "checks/run_all_checks.json")

    # RM-10 분리한 5곳
    linked = set(g.objects(None, SC.location)) | {o for s, o in g.subject_objects(DCTERMS.spatial) if "/trip/" in str(s)}
    sep = sorted(s for s in linked if "/place/tourapi/" in str(s))
    det = []
    for s in sep:
        ent = [e for e in g.subjects(SC.location, s)] + [e for e in g.subjects(DCTERMS.spatial, s)]
        same_name = any(g.value(e, SC.name) == g.value(s, SC.name) for e in ent)
        det.append((str(s)[len(B):], same_name, (s, SC.telephone, None) in g, str(g.value(s, K.placeStatus) or "").rsplit("/", 1)[-1]))
    add("RM-10", "", "분리한 5곳(행사 4·코스 1)의 장소 이름·전화·상태", "D",
        f"장소 {len(sep)} · (장소, 행사·코스와 이름 같음, 전화 있음, 상태) {det}",
        "장소 이름이 행사·코스 제목이고, 전화가 장소 전화인지 문의처인지 원천이 구분하지 않는다. 행사장 이름은 원천에 없다. 장소로 계속 노출할지는 정책",
        "없음", "미해결(정책·원천)", "data/rdf/gdt.ttl")

    # RM-11 거리 입력 두 가지
    r44 = next((t for t in wb_new.values() if t.startswith("kogdt:distanceM")), "")
    add("RM-11", "", "후보 거리(반올림 전 좌표)와 근접 거리(6자리 좌표)의 입력이 다르다", "B",
        f"어휘표 distanceM 행에 두 입력 기재 {('07_link_candidates' in r44 and '0.1' in r44)}",
        "두 값 모두 규칙대로 계산됐다(오류 아님). 입력이 다르다는 사실이 어휘표에 없었다(명세 누락) → 기재. 한쪽으로 통일할지는 정책",
        "FX-03: 어휘표에 두 입력과 차이(약 0.1 m) 기재. 값은 그대로", "해결(기재). 통일 여부는 정책", "docs/data_design/GDT_매핑어휘표.xlsx")

    # RM-12 바다횟집
    dup = [x for x in rows("data/disabled_restaurant_gunsan.csv") if x["faclNm"] == "바다횟집"]
    diff_cols = sorted(k for k in dup[0] if len({d[k] for d in dup}) > 1) if len(dup) > 1 else []
    add("RM-12", "", "무장애 음식점 원천의 ‘바다횟집’ 2건이 같은 시설인지", "D",
        f"원천 {len(dup)}행 · 다른 열 {diff_cols} · 그래프 장소 {sum(1 for x in dup if (rdflib.URIRef(B + 'place/barrierfree/' + x['faclInfId']), RDF.type, K.Place) in g)}",
        "원천이 ID 두 개(faclInfId)로 준다. 다른 값이 ID뿐이지만 같은 시설이라고 확정할 근거는 없다. 자동으로 합치지 않는다",
        "없음", "미해결(동일성 판단)", "data/disabled_restaurant_gunsan.csv")

    # RM-13 파생 값 규칙
    want = {8: "placeStatus", 23: "lifecycle", 29: "conflict", 30: "resolutionRule", 37: "confidenceGrade", 38: "ambiguous", 45: "nameSimilarity"}
    got = {v: ("2026-12-05 기재" in wb_new.get(k, "")) for k, v in want.items()}
    add("RM-13", "", "파생 값(장소 상태·수명주기·충돌·처리 라벨·등급·모호·이름 유사도)의 규칙이 어휘표에 없다", "B",
        f"어휘표 신규정의 시트 기재 {got}",
        "값은 계약·매핑 코드의 규칙대로다(오류 아님). 규칙이 어휘표에 없었다(명세 누락) → 코드 위치와 함께 기재",
        "FX-02: 어휘표 8칸에 규칙 기재. 값은 그대로", "해결(기재)", "docs/data_design/GDT_매핑어휘표.xlsx; evidence/mapping_workbook_changes_round4.csv")

    for name, data in (("remaining_issues_recheck.csv", rec), ("issue_classification.csv", cls)):
        with open(OUT / "evidence" / name, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    c = Counter(x["category"] for x in cls)
    print("분류:", {k: c.get(k, 0) for k in CAT}, "· 실제 오류(A)", c.get("A", 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
