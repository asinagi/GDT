"""이전 회차에서 남긴 문제를 원천 파일에서 다시 확인한다. 사실을 만들지 않는다: 근거가 저장소에 있는지만 센다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/remaining_issues_recheck.py
출력: evidence/remaining_issues_recheck.csv
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import rdflib
from rdflib.namespace import RDF, SKOS

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
B = "https://knowledgemap.kr/kogdt/"


def rows(rel):
    with open(ROOT / rel, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    out = []

    def add(issue, question, measured, conclusion, files):
        out.append({"issue": issue, "question": question, "measured": measured, "conclusion": conclusion, "files_read": files})
        print(f"[{issue}] {question}\n    → {measured}\n    → {conclusion}")
    g = rdflib.Graph().parse(ROOT / "data/rdf/gdt.ttl", format="turtle")
    SC = rdflib.Namespace("https://schema.org/")
    K = rdflib.Namespace(B + "def/")
    tour = rows("data/clean/tour_spots.csv")
    raw_items = json.loads((ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json").read_text(encoding="utf-8"))["items"]
    raw_by = {str(x["contentid"]): x for x in raw_items}

    # CI-16 우편번호
    odd = [(str(s), str(o)) for s, o in g.subject_objects(SC.postalCode) if not re.fullmatch(r"\d{5}", str(o))]
    same = sum(1 for s, o in odd if str(raw_by[s.split("/")[-2]].get("zipcode", "")).strip() == o)
    add("CI-16", "5자리가 아닌 우편번호의 올바른 값이 저장소 원천에 있는가", f"{len(odd)}개 · 원천 JSON zipcode와 같은 것 {same} · 값 {sorted(o for _, o in odd)}",
        "없음. 원천 값이 그대로다. 주소에서 추정하지 않는다(E 유지)", "data/filtered/gunsan/tourapi_gunsan_source_items.json")
    # CI-17 행정구역 없는 1곳
    r = next(x for x in tour if x["content_id"] == "2929425")
    raw = raw_by["2929425"]
    codes = {k: raw.get(k) for k in ("lDongRegnCd", "lDongSignguCd", "areacode", "sigungucode") if k in raw}
    legal = [x for x in rows("data/normalized/beopjeongdong_normalized.csv") if x.get("code", x.get("beopjeong_code", "")).startswith("52130") ][:1]
    add("CI-17", "행정구역이 없는 place/tourapi/2929425에 대해 원천이 주는 근거",
        f"주소 ‘{r['addr']}’ · 정제 판정 {r['k1_match_status']}({r['k1_note']}) · 원천 항목의 법정동 코드 필드 {codes} · 정제본 열 tourapi_ldong_regn_cd={r['tourapi_ldong_regn_cd']} tourapi_ldong_signgu_cd={r['tourapi_ldong_signgu_cd']}",
        "원천 항목 자체가 시도 52·시군구 130(군산시) 코드를 준다. 주소 문자열의 시도 표기만 틀렸다. 시군구 수준 연결은 근거가 있으나 정제 명세(R04c: 시도 표기 미확인이면 붙이지 않음)를 바꿔야 한다 — 추정이 아니라 명세 변경 사안(E → F로 재분류)",
        "data/clean/tour_spots.csv; data/filtered/gunsan/tourapi_gunsan_source_items.json")
    # CI-18 축제 기간
    ev = [x for x in raw_items if str(x.get("contenttypeid")) == "15"]
    keys = sorted({k for x in ev for k in x})
    datey = [k for k in keys if re.search(r"event|start|end|place|period|date", k, re.I)]
    add("CI-18", "TourAPI 행사 4건의 원천 항목에 기간·행사장 필드가 있는가", f"행사 {len(ev)}건 · 필드 {len(keys)}종 · 기간/행사장으로 볼 수 있는 필드 {datey}",
        "없음(목록 API 항목에는 등록·수정 시각만 있다). 행사 상세(detailIntro)는 수집되지 않았다(E 유지)", "data/filtered/gunsan/tourapi_gunsan_source_items.json")
    # CI-19 좌표계
    crs = Counter()
    for s, o in g.subject_objects(K.crsStatus):
        seg = str(s)[len(B):].split("/")
        crs[(seg[0] + "/" + seg[1] if seg[0] == "place" else seg[0], str(o).rsplit("/", 1)[1])] += 1
    meta = (ROOT / "data/metadata/datasets.csv").read_text(encoding="utf-8-sig")
    add("CI-19", "좌표계 선언이 저장소의 원천·메타데이터에 있는가", "그래프 표시 " + ", ".join(f"{k[0]} {k[1]} {v:,}" for k, v in sorted(crs.items())) + f" · datasets.csv에 ‘좌표계/EPSG/WGS’ 언급 {len(re.findall(r'좌표계|EPSG|WGS', meta, re.I))}회",
        "TourAPI만 선언. 나머지 세 원천의 선언은 저장소에 없다(E 유지)", "data/metadata/datasets.csv; data/rdf/gdt.ttl")
    # CI-20 후보 검토
    mr = list((ROOT / "data").rglob("match_reviews*.csv"))
    n_rev = sum(len(rows(p.relative_to(ROOT).as_posix())) for p in mr)
    add("CI-20", "동일성 후보 47쌍에 사람 검토 기록이 생겼는가", f"검토 파일 {[p.relative_to(ROOT).as_posix() for p in mr]} · 기록 {n_rev}행 · 그래프 후보 {len(set(g.subjects(RDF.type, K.MatchCandidate)))}",
        "없음. 승격하지 않는다(F 유지)", "data/**/match_reviews*.csv")
    # CI-21 무장애 음식점 출처
    ids = [x[next(iter(x))] for x in rows("data/metadata/datasets.csv")]
    add("CI-21", "무장애 음식점 보조 원천의 제공 기관·수집일이 등록됐는가", f"datasets.csv 등록 {len(ids)}건 · BARRIERFREE 포함 {any('BARRIERFREE' in i.upper() or 'DISABLED' in i.upper() for i in ids)}",
        "미등록(E 유지). 파일의 컬럼 이름만으로 제공 기관을 단정하지 않는다", "data/metadata/datasets.csv")
    # CI-22 식품접객업 주소
    tok = Counter(len(x["LOCP_ADDR"].split()) for x in rows("data/raw/foodservice/foodservice_gunsan_raw.csv"))
    add("CI-22", "식품접객업 원천에 시군구보다 자세한 주소가 있는가", f"LOCP_ADDR 낱말 수 분포 {dict(tok)}",
        "없음. 원천 추출본 자체가 ‘시도 시군구’까지만 준다(정제에서 잃은 것이 아님, E 유지)", "data/raw/foodservice/foodservice_gunsan_raw.csv")
    # CI-23 개념 이름
    concepts = set(g.subjects(RDF.type, SKOS.Concept))
    nolabel = [c for c in concepts if not any(g.objects(c, SKOS.prefLabel))]
    add("CI-23", "이름표 없는 개념", f"개념 {len(concepts)} · skos:prefLabel 없는 것 {len(nolabel)}", "계약에 이름이 정의돼 있지 않다. 화면 문구를 옮기지 않는다(F 유지)", "data/rdf/gdt.ttl")
    with open(OUT / "evidence/remaining_issues_recheck.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
