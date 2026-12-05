"""매핑어휘표(xlsx)의 '그래프 반영'·비고·보조원천 시트를 2026-12-04 감사 근거대로 고친다.

openpyxl 일반 모드로는 이 파일이 열리지 않는다(서식 인덱스 오류). 그래서 패키지의 시트 XML에서
대상 셀만 인라인 문자열로 바꾸고 나머지 바이트(서식·열 너비·필터)는 그대로 둔다.

입력:  reports/gdt-rdf-remediation-2026-12-04/_baseline/docs/GDT_매핑어휘표.xlsx (수정 전 판본, 보존)
출력:  docs/data_design/GDT_매핑어휘표.xlsx
       reports/gdt-rdf-remediation-2026-12-04/evidence/mapping_workbook_changes.csv
실행:  py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/patch_workbook.py
같은 입력이면 같은 출력이 나온다(기준 판본에서 매번 다시 만든다).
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
REM = HERE.parent
ROOT = REM.parents[1]
SRC = REM / "_baseline" / "docs" / "GDT_매핑어휘표.xlsx"
DST = ROOT / "docs" / "data_design" / "GDT_매핑어휘표.xlsx"
LOG = REM / "evidence" / "mapping_workbook_changes.csv"
SHEET = "xl/worksheets/sheet2.xml"  # 매핑어휘표
AUDIT = "reports/gdt-jsonld-integrity-audit-2026-12-04/evidence/mapping_discrepancies.csv"

# (셀, 새 값 또는 None이면 비고 덧붙임, 덧붙일 문장, 근거, 이슈)
D1_NOTE = {  # O열 미반영 → 반영됨 (19행). 비고에는 실제 경로만 적는다(건수는 증거 CSV).
    6: "그래프: 현재 그래프에 있음 — 장소의 주소 노드(schema:PostalAddress)에 schema:postalCode. 장소에는 직접 붙이지 않음(2026-12-04 수정)",
    7: "그래프: 현재 그래프에 있음 — 장소에 schema:telephone(값 있는 행만)",
    13: "그래프: 현재 그래프에 있음 — 원천 레코드에 dcterms:created",
    14: "그래프: 현재 그래프에 있음 — 원천 레코드에 dcterms:modified",
    26: "그래프: 현재 그래프에 있음 — 원천 레코드에 dcterms:created·dcterms:modified",
    36: "그래프: 현재 그래프에 있음 — 원천 레코드에 schema:description(세 문구를 줄바꿈으로 결합, 값 있는 행만)",
    42: "그래프: 현재 그래프에 있음 — 원천 레코드 → schema:identifier → schema:PropertyValue(propertyID LCNS_NO, value)",
    47: "그래프: 현재 그래프에 있음 — 원천 레코드에 kogdt:licenseDate",
    64: "그래프: 현재 그래프에 있음 — 장소 → schema:additionalProperty → schema:PropertyValue(주차구획수)",
    66: "그래프: 현재 그래프에 있음 — 장소에 schema:isAccessibleForFree(무료·유료만)",
    71: "그래프: 현재 그래프에 있음 — 장소 → schema:amenityFeature → schema:LocationFeatureSpecification(Y·N만)",
    72: "그래프: 현재 그래프에 있음 — 데이터셋 노드에 dcterms:modified 1건. 장소에는 붙이지 않음(2026-12-04 수정: 장소의 schema:dateModified 176건 제거)",
    77: "그래프: 현재 그래프에 있음 — 행정구역 노드에 schema:name",
    78: "그래프: 현재 그래프에 있음 — 행정구역 노드에 schema:containedInPlace(시군구는 koad:isCityOf도)",
    79: "그래프: 현재 그래프에 있음 — 행정구역 노드에 dcterms:created",
    81: "그래프: 현재 그래프에 있음 — 데이터셋 노드(schema:Dataset), 원천 레코드에 dcterms:isPartOf",
    82: "그래프: 현재 그래프에 있음 — 데이터셋 노드에 schema:name",
    83: "그래프: 현재 그래프에 있음 — 데이터셋 노드 → schema:publisher → schema:Organization",
    85: "그래프: 현재 그래프에 있음 — 데이터셋 노드에 schema:url(URL 형식인 값만)",
}
EDITS = []
for row, note in D1_NOTE.items():
    EDITS.append((f"O{row}", "반영됨", None, f"{AUDIT} (xlsx_row={row}, D1)", "ISS-02"))
    EDITS.append((f"R{row}", None, note, f"{AUDIT} (xlsx_row={row}, D1)", "ISS-02"))
EDITS += [
    # 주소: 장소 → PostalAddress 노드
    ("L5", "Object Property", None, "결정 D-01(우편번호 구조)", "ISS-03"),
    ("M5", "schema:PostalAddress (주소 원문은 그 노드의 schema:name, xsd:string @ko)", None, "결정 D-01", "ISS-03"),
    ("R5", None, "그래프(2026-12-04 수정): 장소 → schema:address → schema:PostalAddress 노드. 주소 원문은 나누지 않고 그 노드의 schema:name에 그대로 둔다(도로명·번지·행정구역으로 분해하지 않음)", "결정 D-01", "ISS-03"),
    # 같은 주소 구조가 식품접객업·주차장에도 적용됐다(결정 예외 E-02: 6,610곳 전부 한 구조)
    ("L45", "Object Property", None, "결정 D-01 · 예외 E-02(주소 구조를 모든 장소에 같게)", "ISS-03"),
    ("M45", "schema:PostalAddress (주소 원문은 그 노드의 schema:name, xsd:string @ko)", None, "결정 D-01 · 예외 E-02", "ISS-03"),
    ("R45", None, "그래프(2026-12-04 수정): 장소 → schema:address → schema:PostalAddress 노드의 schema:name에 주소 원문 그대로(분해 없음, 우편번호 없음)", "결정 D-01 · 예외 E-02", "ISS-03"),
    ("L60", "Object Property", None, "결정 D-01 · 예외 E-02", "ISS-03"),
    ("M60", "schema:PostalAddress (주소 원문은 그 노드의 schema:name, xsd:string @ko)", None, "결정 D-01 · 예외 E-02", "ISS-03"),
    ("R60", None, "그래프(2026-12-04 수정): 장소 → schema:address → schema:PostalAddress 노드의 schema:name에 주소 원문 그대로(분해 없음, 우편번호 없음)", "결정 D-01 · 예외 E-02", "ISS-03"),
    # 주차장 기준일: 데이터셋 수준
    ("J72", "dcterms:modified", None, "결정 D-03(주차장 데이터 기준일) · 비고 '데이터셋 수준 값'", "ISS-07"),
    ("K72", "http://purl.org/dc/terms/modified", None, "결정 D-03", "ISS-07"),
    # 비고의 '그래프:' 문장이 실제와 달랐던 2행
    ("R25", ("그래프: 현재 그래프에 있음", "그래프: 설계 어휘(schema:amenityFeature)는 그래프에 없음. 원천 값은 조건 판정(kogdt:ConditionAssertion)으로만 반영"), None, f"{AUDIT} (xlsx_row=25, D3)", "ISS-08"),
    ("R65", ("그래프: 현재 그래프에 있음", "그래프: 설계 어휘(schema:openingHoursSpecification)는 그래프에 없음. 원천 값은 조건 판정(kogdt:ConditionAssertion, INDETERMINATE)으로만 반영"), None, f"{AUDIT} (xlsx_row=65, D3)", "ISS-08"),
    ("R35", None, "그래프(2026-12-04 확인): kogdt:conditionStatus·kogdt:qualifier만 반영. MET 판정을 schema:amenityFeature로 파생하는 경로는 구현하지 않았다(그래프에 없음) — 구현 여부는 팀 결정 대기", f"{AUDIT} (xlsx_row=35, D2)", "ISS-08"),
    ("R88", None, "그래프(2026-12-04 확인): 이 표본의 장소·원천 레코드는 그래프에 없다. 카탈로그 행에서 만든 데이터셋 노드(dataset/TOURAPI-ALL-SAMPLE-20261012) 하나만 있다", "reports/gdt-jsonld-integrity-audit-2026-12-04/evidence/mapping_79_rows.csv (xlsx_row=88)", "ISS-20"),
    # skos:notation 'JDT:' 표기(계약 코드 문자열 유지)
    ("R10", None, "참고(2026-12-04): 분류 개념의 skos:notation은 계약 코드 문자열 'JDT:…'를 그대로 쓴다. IRI 접두어가 아니다(IRI는 kogdt:…)", "reports/gdt-jsonld-integrity-audit-2026-12-04/evidence/rdf_integrity_findings.csv (RDF-14)", "ISS-12"),
]

SUPP_HEADER = ["데이터셋", "원천 파일", "원천 컬럼", "매핑 어휘", "주어 노드", "변환 규칙", "그래프 반영", "근거·주의"]
BF = "무장애 음식점(보조 원천)"
BFF = "data/disabled_restaurant_gunsan.csv"
FE = "축제(보조 원천)"
FEF = "data/festivals/gunsan_festivals.csv"
SUPP_ROWS = [
    ["이 시트는 매핑어휘표 79행에 없는 보조 원천 2종의 실제 생성 규칙을 적는다(2026-12-04 추가). 생성 코드: scripts/jsonld/mapping_graph.py add_supplementary()", "", "", "", "", "", "", ""],
    SUPP_HEADER,
    [BF, BFF, "(행 선별)", "—", "—", "영업상태에 '폐업'이 있거나 이름이 없거나 편의점·약국 등 이름 패턴이거나 좌표가 군산 사각형 밖이면 제외", "반영됨", "선별 도우미는 scripts/course/recommender.py. 243행 중 선별 수는 재검증 보고서 참조"],
    [BF, BFF, "faclInfId", "kogdt:sourceId", "원천 레코드 source/barrierfree/{id}", "그대로. 장소 IRI place/barrierfree/{id}에도 사용", "반영됨", ""],
    [BF, BFF, "faclNm", "schema:name", "장소", "그대로(@ko)", "반영됨", ""],
    [BF, BFF, "lcMnad", "schema:address → schema:PostalAddress(schema:name)", "장소 → 주소 노드", "주소 원문을 나누지 않고 주소 노드의 schema:name에 둔다", "반영됨", "우편번호 없음"],
    [BF, BFF, "faclLat·faclLng", "schema:latitude · schema:longitude · kogdt:crsStatus", "장소", "실수 변환 값 그대로(xsd:decimal). 좌표계 상태는 assumed_wgs84_unverified", "반영됨", "원천에 좌표계 선언이 없다. WGS84 확인으로 올리지 않는다"],
    [BF, BFF, "faclTyCd", "kogdt:category · rdf:type schema:FoodEstablishment", "장소", "일반음식점 → kogdt:food. '휴게음식점·제과점'·'휴게음식점·제과점 등' → kogdt:rest_or_bakery(skos:broader kogdt:food)", "반영됨", "원천 코드가 휴게음식점과 제과점을 한데 묶는다. 카페/제과 중 하나로 나누지 않는다"],
    [BF, BFF, "(데이터셋)", "schema:Dataset · dcterms:isPartOf", "dataset/BARRIERFREE-GUNSAN", "이름만. 제공 기관(publisher)은 저장소에 근거가 없어 진술하지 않음", "일부", "data/metadata/datasets.csv에 미등록(제공 기관·수집일 확인 필요)"],
    [FE, FEF, "id", "dcterms:identifier", "event/{id} (schema:Event)", "그대로", "반영됨", ""],
    [FE, FEF, "name", "schema:name", "event/{id}", "그대로(@ko)", "반영됨", "TourAPI 제목과 같음"],
    [FE, FEF, "content_id", "prov:wasDerivedFrom", "event/{id} → source/tourapi/{content_id}", "TourAPI 원천 레코드 연결", "반영됨", "이름의 출처일 뿐이다. TourAPI 항목에 행사 기간·장소 필드는 없다"],
    [FE, FEF, "start·end·desc·venue·emoji", "(진술하지 않음)", "—", "—", "제외", "CSV note 열: 'popup.html 시안'·'기간 미확인'. 공식 원천(TourAPI 행사 상세 또는 군산시 공고)을 붙인 뒤에만 진술한다. 2026-12-04 이전 그래프에는 14값이 있었고 제거했다"],
    [FE, FEF, "(축제 ↔ 장소)", "(관계 없음)", "—", "—", "제외", "행사장을 확인할 독립 근거가 없어 축제 노드와 장소 노드를 잇지 않는다"],
]


def col_letter(i):
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]


def inline(ref, text, style=None):
    s = f' s="{style}"' if style is not None else ""
    return f'<x:c r="{ref}"{s} t="inlineStr"><x:is><x:t xml:space="preserve">{escape(text)}</x:t></x:is></x:c>'


def main():
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    rows = list(wb["매핑어휘표"].iter_rows(values_only=True))
    wb.close()

    def current(ref):
        col = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".index(re.match(r"[A-Z]+", ref).group(0))
        v = rows[int(re.search(r"\d+", ref).group(0)) - 1][col]
        return "" if v is None else str(v)

    zin = zipfile.ZipFile(SRC)
    xml = zin.read(SHEET).decode("utf-8")
    log = []
    for ref, new, append, basis, issue in EDITS:
        old = current(ref)
        if isinstance(new, tuple):  # 문장 치환
            find, repl = new
            if find not in old:
                raise SystemExit(f"{ref}: 바꿀 문장이 없다")
            value = old.replace(find, repl)
            kind = "문장 교체"
        elif new is None:
            value = (old + "\n" if old else "") + append
            kind = "비고 덧붙임"
        else:
            value = new
            kind = "값 교체"
        m = re.search(r'<x:c r="%s"( s="(\d+)")?[^>]*?(?:/>|>.*?</x:c>)' % ref, xml)
        if not m:
            raise SystemExit(f"{ref}: 셀을 찾지 못했다")
        xml = xml[:m.start()] + inline(ref, value, m.group(2)) + xml[m.end():]
        row = int(re.search(r"\d+", ref).group(0))
        log.append({"sheet": "매핑어휘표", "cell": ref, "xlsx_row": row, "no": rows[row - 1][0], "dataset": rows[row - 1][1],
                    "raw_column": rows[row - 1][2], "column_name": rows[0]["ABCDEFGHIJKLMNOPQRSTUVWXYZ".index(ref[0])],
                    "change_kind": kind, "old_value": old, "new_value": value, "issue": issue, "basis": basis, "applied": "Y"})

    # 보조원천 시트(새 시트 6)
    body = []
    for r, cells in enumerate(SUPP_ROWS, 1):
        body.append(f'<x:row r="{r}">' + "".join(inline(f"{col_letter(c)}{r}", v) for c, v in enumerate(cells) if v) + "</x:row>")
    sheet6 = ('<?xml version="1.0" encoding="UTF-8" standalone="yes" ?><x:worksheet '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
              'xmlns:x="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
              f'<x:dimension ref="A1:H{len(SUPP_ROWS)}"/><x:sheetViews><x:sheetView workbookViewId="0"/></x:sheetViews>'
              '<x:sheetFormatPr defaultRowHeight="16.4"/><x:cols><x:col min="1" max="2" width="30" customWidth="1"/>'
              '<x:col min="3" max="5" width="34" customWidth="1"/><x:col min="6" max="6" width="70" customWidth="1"/>'
              '<x:col min="7" max="7" width="12" customWidth="1"/><x:col min="8" max="8" width="80" customWidth="1"/></x:cols>'
              "<x:sheetData>" + "".join(body) + "</x:sheetData></x:worksheet>")
    for r, cells in enumerate(SUPP_ROWS[2:], 3):
        log.append({"sheet": "보조원천 매핑(신규)", "cell": f"A{r}:H{r}", "xlsx_row": r, "no": "", "dataset": cells[0], "raw_column": cells[2],
                    "column_name": "(행 전체)", "change_kind": "행 추가", "old_value": "", "new_value": " | ".join(cells[3:]),
                    "issue": "ISS-06" if cells[0] == BF else "ISS-01", "basis": "scripts/jsonld/mapping_graph.py add_supplementary()", "applied": "Y"})

    tmp = DST.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == SHEET:
                data = xml.encode("utf-8")
            elif item.filename == "xl/workbook.xml":
                t = data.decode("utf-8")
                t = t.replace("</x:sheets>", '<x:sheet name="보조원천 매핑" sheetId="6" r:id="rId9"/></x:sheets>')
                data = t.encode("utf-8")
            elif item.filename == "xl/_rels/workbook.xml.rels":
                t = data.decode("utf-8")
                t = t.replace("</Relationships>", '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet6.xml"  /></Relationships>')
                data = t.encode("utf-8")
            elif item.filename == "[Content_Types].xml":
                t = data.decode("utf-8")
                t = t.replace("</Types>", '<Override PartName = "/xl/worksheets/sheet6.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
                data = t.encode("utf-8")
            zi = zipfile.ZipInfo(item.filename, date_time=(2026, 12, 4, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
        zi = zipfile.ZipInfo("xl/worksheets/sheet6.xml", date_time=(2026, 12, 4, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, sheet6.encode("utf-8"))
    tmp.replace(DST)

    # 검증: 다시 읽어 기대 값과 같은지, 다른 셀이 바뀌지 않았는지
    wb2 = openpyxl.load_workbook(DST, read_only=True, data_only=True)
    after = list(wb2["매핑어휘표"].iter_rows(values_only=True))
    supp = list(wb2["보조원천 매핑"].iter_rows(values_only=True))
    names = wb2.sheetnames
    wb2.close()
    want = {e["cell"]: e["new_value"] for e in log if e["sheet"] == "매핑어휘표"}
    diff_cells, bad = 0, []
    for r, (a, b) in enumerate(zip(rows, after), 1):
        for c, (x, y) in enumerate(zip(a, b)):
            ref = f"{col_letter(c)}{r}"
            if (x or "") != (y or ""):
                diff_cells += 1
                if want.get(ref) != (y or ""):
                    bad.append(ref)
    missing = [k for k, v in want.items() if str(after[int(re.search(r'\d+', k).group(0)) - 1]["ABCDEFGHIJKLMNOPQRSTUVWXYZ".index(k[0])] or "") != v]
    ok = not bad and not missing and len(after) == len(rows) and diff_cells == len(want) and len(supp) == len(SUPP_ROWS)
    with open(LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0].keys()))
        w.writeheader()
        w.writerows(log)
    print(f"시트 {names}")
    print(f"매핑어휘표 변경 셀 {diff_cells} (기대 {len(want)}) · 의도 밖 변경 {bad} · 미적용 {missing} · 행 수 {len(after)} · 보조원천 시트 {len(supp)}행")
    print(f"O열 '미반영'→'반영됨' {sum(1 for e in log if e['cell'].startswith('O'))}칸")
    print("수정 전 SHA-256", hashlib.sha256(SRC.read_bytes()).hexdigest())
    print("수정 후 SHA-256", hashlib.sha256(DST.read_bytes()).hexdigest())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
