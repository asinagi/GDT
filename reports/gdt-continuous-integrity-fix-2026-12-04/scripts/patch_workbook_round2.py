"""매핑어휘표(xlsx)의 낡은 기재를 2차 점검 근거대로 고친다(셀 단위, 나머지 바이트 보존).

입력:  reports/gdt-continuous-integrity-fix-2026-12-04/_start_snapshot/files/docs/data_design/ 의 시작 시점 어휘표(보존)
출력:  docs/data_design/GDT_매핑어휘표.xlsx, evidence/mapping_workbook_changes_round2.csv
실행:  py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/patch_workbook_round2.py
같은 입력이면 같은 출력이 나온다. openpyxl 일반 모드로는 이 파일이 열리지 않아 시트 XML의 대상 셀만 바꾼다.
"""
import csv
import hashlib
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = OUT.parents[1]
SRC = OUT / "_start_snapshot" / "files" / "docs" / "data_design" / "GDT_매핑어휘표.xlsx"
DST = ROOT / "docs" / "data_design" / "GDT_매핑어휘표.xlsx"
LOG = OUT / "evidence" / "mapping_workbook_changes_round2.csv"
SHEETS = {"읽는 법": "xl/worksheets/sheet1.xml", "매핑어휘표": "xl/worksheets/sheet2.xml", "신규정의(kogdt)": "xl/worksheets/sheet4.xml"}
COLS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CONCEPT_OLD, CONCEPT_NEW = "skos:Concept (현재 값은 문자열)", "skos:Concept (개념 IRI)"

# (시트, 셀, 찾을 문장, 바꿀 문장, 이슈, 근거)
EDITS = [
    ("매핑어휘표", "R7", "정의역: schema:telephone on schema:TouristAttraction: OK",
     "정의역: 전화번호 값이 있는 4곳은 모두 TourAPI 행사(contenttypeid 15)라 유형이 schema:Event다. schema.org가 schema:telephone에 권고하는 정의역에 Event는 없다(권고 수준, 형식 오류 아님). 행사·코스 5곳의 유형 정책과 함께 결정한다",
     "CI-06", "evidence/semantic_predicate_class_matrix.csv (schema:telephone 4행)"),
    ("매핑어휘표", "R35", "그래프(2026-12-04 확인): kogdt:conditionStatus·kogdt:qualifier만 반영. MET 판정을 schema:amenityFeature로 파생하는 경로는 구현하지 않았다(그래프에 없음) — 구현 여부는 팀 결정 대기",
     "그래프(2026-12-04 2차 수정): kogdt:conditionStatus·kogdt:qualifier 반영. MET 판정 4곳은 장소 → schema:amenityFeature → schema:LocationFeatureSpecification({장소}/feature/pet-accompany, 이름에 전구역·일부구역 유지, 값 true, prov:wasDerivedFrom으로 판정 노드 연결)으로 파생. MET가 아닌 판정은 파생하지 않는다. 4곳 중 1곳은 유형이 schema:LodgingBusiness다(schema:petsAllowed는 쓰지 않고 같은 구조로 통일)",
     "CI-01", "evidence/full_population_diff_start.csv (PET-FEATURE 20) → checks/full_population_check.json"),
    ("매핑어휘표", "M17", CONCEPT_OLD, CONCEPT_NEW, "CI-07", "그래프의 해당 속성 값은 모두 개념 IRI(검증기 enum 불변식)"),
    ("매핑어휘표", "M27", CONCEPT_OLD, CONCEPT_NEW, "CI-07", "같음"),
    ("매핑어휘표", "M35", CONCEPT_OLD + "\n" + CONCEPT_OLD, CONCEPT_NEW + "\n" + CONCEPT_NEW, "CI-07", "같음"),
    ("매핑어휘표", "M37", CONCEPT_OLD, CONCEPT_NEW, "CI-07", "같음"),
    ("신규정의(kogdt)", "N24", "ri·dong·eupmyeon·sigungu·sido", "sido·sigungu·eupmyeondong·ri (법정동 정규화 표의 level 값)",
     "CI-04", "data/normalized/beopjeongdong_normalized.csv level 열"),
    ("읽는 법", "B109", "kogdt: 용어는 아직 어휘 정의(TTL)가 없다. 라벨·정의역·치역은 다음 단계(P8)",
     "kogdt: 용어의 어휘 정의는 data/rdf/kogdt_ontology.ttl에 있다(생성기가 이 시트에서 만든다): 용어 유형(클래스·속성)과 상위 클래스·상위 속성 선언만. 라벨·정의역·치역은 아직 없다(다음 단계 P8)",
     "CI-08", "data/rdf/kogdt_ontology.ttl"),
    ("신규정의(kogdt)", "N9", "기준 원천 레코드(검토)",
     "기준 원천 레코드. 상위 속성 선언은 2차 수정에서 온톨로지에 반영(그 전에는 누락). prov:hadPrimarySource의 정의역·치역이 prov:Entity라 장소가 prov:Entity로 함의된다 — prov:wasDerivedFrom과 같은 함의이며 유지 여부는 팀 검토 대상",
     "CI-03", "evidence/full_population_diff_start.csv (ONT 3)"),
]


def inline(ref, text, style=None):
    s = f' s="{style}"' if style is not None else ""
    return f'<x:c r="{ref}"{s} t="inlineStr"><x:is><x:t xml:space="preserve">{escape(text)}</x:t></x:is></x:c>'


def read(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {n: list(wb[n].iter_rows(values_only=True)) for n in wb.sheetnames}
    wb.close()
    return out


def main():
    before = read(SRC)
    zin = zipfile.ZipFile(SRC)
    xml = {n: zin.read(f).decode("utf-8") for n, f in SHEETS.items()}
    log, want = [], {}
    for sheet, ref, find, repl, issue, basis in EDITS:
        col, row = COLS.index(re.match(r"[A-Z]+", ref).group(0)), int(re.search(r"\d+", ref).group(0))
        old = before[sheet][row - 1][col] or ""
        if old.count(find) != 1:
            raise SystemExit(f"{sheet} {ref}: 바꿀 문장이 정확히 한 번 있어야 한다({old.count(find)})")
        new = old.replace(find, repl)
        m = re.search(r'<x:c r="%s"( s="(\d+)")?[^>]*?(?:/>|>.*?</x:c>)' % ref, xml[sheet], re.S)
        if not m:
            raise SystemExit(f"{sheet} {ref}: 셀을 찾지 못했다")
        xml[sheet] = xml[sheet][:m.start()] + inline(ref, new, m.group(2)) + xml[sheet][m.end():]
        want[(sheet, ref)] = new
        log.append({"sheet": sheet, "cell": ref, "term_or_no": before[sheet][row - 1][0], "column_name": before[sheet][0][col],
                    "old_value": old, "new_value": new, "issue": issue, "basis": basis})
    tmp = DST.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        by_file = {f: n for n, f in SHEETS.items()}
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in by_file:
                data = xml[by_file[item.filename]].encode("utf-8")
            zi = zipfile.ZipInfo(item.filename, date_time=(2026, 12, 4, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    tmp.replace(DST)
    after = read(DST)
    changed, bad = 0, []
    for n in before:
        if len(before[n]) != len(after[n]):
            bad.append(f"{n} 행 수")
        for r, (a, b) in enumerate(zip(before[n], after[n]), 1):
            for c, (x, y) in enumerate(zip(a, b)):
                if (x or "") != (y or ""):
                    changed += 1
                    if want.get((n, f"{COLS[c]}{r}")) != y:
                        bad.append(f"{n}!{COLS[c]}{r}")
    with open(LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(log)
    ok = not bad and changed == len(want) and list(before) == list(after)
    print(f"변경 셀 {changed} (기대 {len(want)}) · 의도 밖 변경 {bad}")
    print("수정 전 SHA-256", hashlib.sha256(SRC.read_bytes()).hexdigest())
    print("수정 후 SHA-256", hashlib.sha256(DST.read_bytes()).hexdigest())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
