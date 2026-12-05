"""매핑어휘표(xlsx)를 행사·여행코스 분리(2026-12-05)에 맞춘다. 셀 단위로 고치고 '보조원천 매핑' 시트에 6행을 더한다.

입력:  reports/gdt-type-separation-2026-12-05/_start_snapshot/GDT_매핑어휘표.xlsx (이 작업 시작 시점, 보존)
출력:  docs/data_design/GDT_매핑어휘표.xlsx, evidence/mapping_workbook_changes_round3.csv
실행:  py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/patch_workbook_round3.py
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

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
SRC = OUT / "_start_snapshot" / "GDT_매핑어휘표.xlsx"
DST = ROOT / "docs" / "data_design" / "GDT_매핑어휘표.xlsx"
LOG = OUT / "evidence" / "mapping_workbook_changes_round3.csv"
SHEETS = {"읽는 법": "xl/worksheets/sheet1.xml", "매핑어휘표": "xl/worksheets/sheet2.xml", "클래스 매핑": "xl/worksheets/sheet3.xml",
          "신규정의(kogdt)": "xl/worksheets/sheet4.xml", "보조원천 매핑": "xl/worksheets/sheet6.xml"}
COLS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
B = "TS-01"  # 이슈 번호(evidence/issue_register.csv)

# (시트, 셀, 방식, 찾을 문장 또는 None, 새 문장, 근거)   방식: replace(셀 안에서 한 번 치환) · append(끝에 덧붙임) · set(셀 전체)
EDITS = [
    ("클래스 매핑", "N5", "append", None,
     "\n2026-12-05 분리: 이 클래스는 행사 개체(event/…)에만 단다. 같은 TourAPI 레코드의 주소·좌표는 장소 노드(place/tourapi/{id}, schema:Place)에 두고 행사 → schema:location → 장소로 잇는다.",
     "data/clean/tour_spots.csv contenttypeid 15 (4행)"),
    ("클래스 매핑", "N6", "append", None,
     "\n2026-12-05 분리: 이 클래스는 여행코스 개체(trip/tourapi/{id})에만 단다. 레코드의 주소·좌표는 장소 노드(place/tourapi/{id}, schema:Place)에 두고 여행코스 → dcterms:spatial → 장소로 잇는다. 경유지 목록은 수집하지 않아 schema:itinerary는 진술하지 않는다.",
     "data/clean/tour_spots.csv contenttypeid 25 (1행)"),
    ("클래스 매핑", "E20", "set", None, "상위 클래스 선언", "분리 후 kogdt:Place 6,610곳의 schema 유형이 모두 schema:Place 하위(K열 Y)"),
    ("클래스 매핑", "F20", "set", None, "SUBCLASS", "같음"),
    ("클래스 매핑", "I20", "set", None, "rdfs:subClassOf", "같음"),
    ("클래스 매핑", "J20", "append", None,
     "\n2026-12-05: 그 5곳을 행사·여행코스 개체로 분리했다. 장소 노드는 schema:Place로 남고 kogdt:Place ⊑ schema:Place를 선언한다.", "data/rdf/kogdt_ontology.ttl"),
    ("클래스 매핑", "A29", "set", None,
     "2026-12-05: kogdt:Place ⊑ schema:Place를 선언했다. 행사 4건(schema:Event)과 여행코스 1건(schema:TouristTrip)을 장소 노드와 다른 개체로 분리해, kogdt:Place 노드는 모두 schema:Place 하위 유형만 갖는다.",
     "data/rdf/kogdt_ontology.ttl"),
    ("클래스 매핑", "A16", "append", None,
     " · 2026-12-05: 이 표의 장소 수는 핵심 3원천 6,481곳 기준이다. 보조 원천(무장애 음식점 129곳: kogdt:food 108, kogdt:rest_or_bakery 21)은 ‘보조원천 매핑’ 시트에 있다.",
     "data/rdf/gdt.ttl"),
    ("신규정의(kogdt)", "I2", "set", None, "kogdt로 신규정의 + 표준 상위 클래스 선언", "다른 SUBCLASS 행과 같은 표기"),
    ("신규정의(kogdt)", "J2", "set", None, "SUBCLASS", "생성기가 이 값을 읽어 온톨로지에 선언한다"),
    ("신규정의(kogdt)", "M2", "set", None, "rdfs:subClassOf", "같음"),
    ("신규정의(kogdt)", "N2", "append", None,
     "\n2026-12-05: 그 5곳을 행사·여행코스 개체로 분리했고 선언했다. 장소 노드의 schema 유형 rdf:type은 그대로 함께 단다.", "data/rdf/kogdt_ontology.ttl"),
    ("매핑어휘표", "R7", "replace",
     "정의역: 전화번호 값이 있는 4곳은 모두 TourAPI 행사(contenttypeid 15)라 유형이 schema:Event다. schema.org가 schema:telephone에 권고하는 정의역에 Event는 없다(권고 수준, 형식 오류 아님). 행사·코스 5곳의 유형 정책과 함께 결정한다",
     "정의역: 전화번호 값이 있는 4곳은 모두 TourAPI 행사(contenttypeid 15) 레코드의 장소 노드다. 2026-12-05 분리 뒤 이 노드의 유형은 schema:Place라 schema:telephone의 권고 정의역 안이다. 값은 원천 tel 그대로이고, 원천은 이것이 장소 전화인지 행사 문의처인지 구분하지 않는다",
     "evidence/semantic_predicate_class_matrix.csv"),
    ("보조원천 매핑", "A1", "replace", "보조 원천 2종의 실제 생성 규칙을 적는다(2026-12-04 추가)",
     "보조 원천 2종과 TourAPI 행사·여행코스 분리 개체의 실제 생성 규칙을 적는다(2026-12-04 추가, 2026-12-05 갱신)", "scripts/jsonld/mapping_graph.py add_supplementary()"),
    ("보조원천 매핑", "H12", "replace", "TourAPI 항목에 행사 기간·장소 필드는 없다",
     "TourAPI 목록 항목에 행사 기간·행사장 이름 필드는 없다(주소·좌표는 있다 → 14행)", "data/clean/tour_spots.csv 열 목록"),
    ("보조원천 매핑", "C14", "set", None, "content_id (같은 TourAPI 레코드의 addr1·mapx·mapy로 만든 장소)", "data/clean/tour_spots.csv contenttypeid 15"),
    ("보조원천 매핑", "D14", "set", None, "schema:location", "schema.org Event.location의 치역에 Place가 있다"),
    ("보조원천 매핑", "E14", "set", None, "event/{id} → place/tourapi/{content_id}", "같은 레코드"),
    ("보조원천 매핑", "F14", "set", None, "행사 개체가 같은 TourAPI 레코드의 장소 노드를 가리킨다. 장소 노드의 유형은 schema:Place(schema:Event를 달지 않는다)", "scripts/jsonld/mapping_graph.py"),
    ("보조원천 매핑", "G14", "set", None, "반영됨", "data/rdf/gdt.ttl"),
    ("보조원천 매핑", "H14", "set", None,
     "2026-12-05 분리. 위치의 근거는 CSV의 venue 열(시안)이 아니라 TourAPI 레코드의 주소·좌표다. 행사장 이름(TourAPI 행사 상세 eventplace)은 수집하지 않아 진술하지 않는다. 장소 노드의 이름은 레코드 제목(행사 이름) 그대로다",
     "data/festivals/gunsan_festivals.csv note 열"),
]
# ── 독립 감사(independent_audit/)가 짚은 낡은 기재 ──
ROUND = "\n반올림 방식(2026-12-05 확인): 이진 부동소수 값을 6자리로 반올림한다. 원천 값의 7번째 자리가 정확히 5이면 십진 반올림과 0.000001° 다를 수 있다({})"
STALE = "독립 감사 independent_audit/results.json"
EDITS += [
    ("클래스 매핑", "G5", "set", None, "클래스는 맞지만 schema:Place 하위가 아님 → 별도 개체(event/…)에만 단다. 장소 노드는 schema:Place", STALE),
    ("클래스 매핑", "G6", "set", None, "클래스는 맞지만 schema:Place 하위가 아님 → 별도 개체(trip/…)에만 단다. 장소 노드는 schema:Place", STALE),
    ("매핑어휘표", "R46", "append", None, ROUND.format("식품접객업 좌표 1,157값 중 588값이 내림"), STALE),
    ("매핑어휘표", "R61", "append", None, ROUND.format("주차장 좌표 12값 중 5값이 내림"), STALE),
    ("매핑어휘표", "R47", "replace", "그래프에는 아직 없음", "‘그래프에는 아직 없음’은 2026-11 감사 시점의 기록이고 지금은 아래 ‘그래프:’ 문장대로 있다(5,975값)", STALE),
    ("매핑어휘표", "R76", "replace", "장소가 쓰는 코드만 노드",
     "법정동 표의 군산시 범위 코드를 모두 노드로 둔다(141개: 시도 1·시군구 1·법정동 139). 장소가 가리키는 것은 그중 78개다(‘장소가 쓰는 코드만 노드’는 2026-11 기록)", STALE),
    ("읽는 법", "B17", "append", None,
     " · 2026-12-05: ‘신규정의’ 시트의 ‘JSON-LD 노드 수·값 수’ 중 현재 그래프와 다른 11행(22칸)을 현재 수로 고쳤다. 세는 법: 클래스는 그 유형의 노드 수, 속성은 주어 수와 진술 수. 나머지 39행은 같은 방법으로 세어 기록값과 같음을 확인했다",
     "data/rdf/gdt.ttl"),
]
# ‘신규정의’ 시트의 수: (행, 노드 수, 값 수). 실행할 때 그래프에서 다시 세어 이 표와 같은지 확인한다.
COUNTS = [(2, 6610, 6610), (3, 6796, 6796), (4, 141, 141), (9, 6610, 6610), (10, 6610, 6796), (11, 6610, 6610), (13, 15100, 15100), (17, 6796, 6796),
          (24, 141, 141), (58, 139, 139), (59, 5975, 5975)]
for _r, _n, _v in COUNTS:
    EDITS += [("신규정의(kogdt)", f"F{_r}", "set", None, str(_n), "data/rdf/gdt.ttl에서 다시 셈"), ("신규정의(kogdt)", f"G{_r}", "set", None, str(_v), "data/rdf/gdt.ttl에서 다시 셈")]
TRIP = "TourAPI 여행코스(contenttypeid 25)"
TFILE = "data/clean/tour_spots.csv"
NEW_ROWS = [  # '보조원천 매핑' 15행부터
    [TRIP, TFILE, "(행 선별: 분류 kogdt:travel_course)", "rdf:type schema:TouristTrip", "trip/tourapi/{content_id}",
     "레코드마다 여행코스 개체 하나. 장소 노드(place/tourapi/{content_id})는 schema:Place로 남는다", "반영됨", "1건(content_id 2786998). 2026-12-05 분리"],
    [TRIP, TFILE, "content_id", "dcterms:identifier", "trip/tourapi/{content_id}", "그대로", "반영됨", None],
    [TRIP, TFILE, "name", "schema:name", "trip/tourapi/{content_id}", "그대로(@ko)", "반영됨", "장소 노드의 이름과 같은 원천 값"],
    [TRIP, TFILE, "content_id", "prov:wasDerivedFrom", "trip/tourapi/{content_id} → source/tourapi/{content_id}", "TourAPI 원천 레코드 연결", "반영됨", None],
    [TRIP, TFILE, "addr·lat·lng (장소 노드)", "dcterms:spatial", "trip/tourapi/{content_id} → place/tourapi/{content_id}",
     "레코드가 준 주소·좌표의 장소를 공간 참조로 가리킨다", "반영됨", "출발지·경유지라는 뜻이 아니다. 원천 목록 항목은 이 주소가 코스의 어느 지점인지 밝히지 않는다"],
    [TRIP, TFILE, "경유지·순서·거리·소요 시간", "(진술하지 않음)", "—", "—", "제외",
     "TourAPI 코스 상세(detailInfo의 하위 콘텐츠, detailIntro의 distance·taketime)를 수집하지 않았다. 공식 원천을 붙인 뒤에만 schema:itinerary 등을 진술한다"],
]


def inline(ref, text, style=None):
    s = f' s="{style}"' if style is not None else ""
    return f'<x:c r="{ref}"{s} t="inlineStr"><x:is><x:t xml:space="preserve">{escape(text)}</x:t></x:is></x:c>'


def read(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {n: [list(r) for r in wb[n].iter_rows(values_only=True)] for n in wb.sheetnames}
    wb.close()
    return out


def recount():
    """COUNTS 표가 현재 그래프와 같은지, 그리고 고치지 않는 행은 기록값이 이미 맞는지 확인한다."""
    import rdflib
    from rdflib.namespace import RDF
    g = rdflib.Graph().parse(ROOT / "data/rdf/gdt.ttl", format="turtle")
    K = rdflib.Namespace("https://knowledgemap.kr/kogdt/def/")
    want = {r: (str(n), str(v)) for r, n, v in COUNTS}
    bad = []
    for i, row in enumerate(read(SRC)["신규정의(kogdt)"], 1):
        if not isinstance(row[0], str) or not row[0].startswith("kogdt:"):
            continue
        t = K[row[0].split(":", 1)[1]]
        if row[2] == "클래스":
            n = v = len(set(g.subjects(RDF.type, t)))
        else:
            n, v = len(set(g.subjects(t, None))), len(list(g.triples((None, t, None))))
        if want.get(i, (str(row[5]), str(row[6]))) != (str(n), str(v)):
            bad.append((i, row[0], n, v))
    if bad:
        raise SystemExit(f"‘신규정의’ 수가 그래프와 다르다: {bad}")


def main():
    recount()
    before = read(SRC)
    zin = zipfile.ZipFile(SRC)
    xml = {n: zin.read(f).decode("utf-8") for n, f in SHEETS.items()}
    log, want = [], {}
    for sheet, ref, how, find, text, basis in EDITS:
        col, row = COLS.index(re.match(r"[A-Z]+", ref).group(0)), int(re.search(r"\d+", ref).group(0))
        old = before[sheet][row - 1][col] or ""
        if how == "replace":
            if old.count(find) != 1:
                raise SystemExit(f"{sheet} {ref}: 바꿀 문장이 정확히 한 번 있어야 한다({old.count(find)})")
            new = old.replace(find, text)
        elif how == "append":
            if not old:
                raise SystemExit(f"{sheet} {ref}: 덧붙일 셀이 비어 있다")
            new = old + text
        else:
            new = text
        m = re.search(r'<x:c r="%s"( s="(\d+)")?[^>]*?(?:/>|>.*?</x:c>)' % ref, xml[sheet], re.S)
        if not m:
            raise SystemExit(f"{sheet} {ref}: 셀을 찾지 못했다")
        xml[sheet] = xml[sheet][:m.start()] + inline(ref, new, m.group(2)) + xml[sheet][m.end():]
        want[(sheet, ref)] = new
        log.append({"sheet": sheet, "cell": ref, "term_or_no": before[sheet][row - 1][0], "change": how, "old_value": old, "new_value": new, "issue": B, "basis": basis})
    # 새 행: 14행 셀의 서식 번호를 그대로 쓴다
    sh = "보조원천 매핑"
    last = len(before[sh])
    if last != 14:
        raise SystemExit(f"{sh}: 시작 시점 행 수가 14가 아니다({last})")
    styles = {c: (re.search(r'<x:c r="%s14"(?: s="(\d+)")?' % c, xml[sh]) or [None, None])[1] for c in "ABCDEFGH"}
    rows_xml = ""
    for i, vals in enumerate(NEW_ROWS, last + 1):
        cells = "".join(inline(f"{c}{i}", v, styles[c]) for c, v in zip("ABCDEFGH", vals) if v is not None)
        rows_xml += f'<x:row r="{i}">{cells}</x:row>'
        for c, v in zip("ABCDEFGH", vals):
            if v is not None:
                want[(sh, f"{c}{i}")] = v
        log.append({"sheet": sh, "cell": f"A{i}:H{i}", "term_or_no": vals[2], "change": "new_row", "old_value": "", "new_value": " | ".join(v or "" for v in vals), "issue": B, "basis": "scripts/jsonld/mapping_graph.py add_supplementary()"})
    if xml[sh].count("</x:sheetData>") != 1 or xml[sh].count('ref="A1:H14"') != 1:
        raise SystemExit(f"{sh}: 시트 구조가 예상과 다르다")
    xml[sh] = xml[sh].replace("</x:sheetData>", rows_xml + "</x:sheetData>").replace('ref="A1:H14"', f'ref="A1:H{last + len(NEW_ROWS)}"')
    tmp = DST.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        by_file = {f: n for n, f in SHEETS.items()}
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in by_file:
                data = xml[by_file[item.filename]].encode("utf-8")
            zi = zipfile.ZipInfo(item.filename, date_time=(2026, 12, 5, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    tmp.replace(DST)
    after = read(DST)
    changed, bad = 0, []
    for n in before:
        extra = len(NEW_ROWS) if n == sh else 0
        if len(after[n]) != len(before[n]) + extra:
            bad.append(f"{n} 행 수 {len(before[n])} → {len(after[n])}")
        rows_b = before[n] + [[None] * 8] * extra
        for r, (a, b) in enumerate(zip(rows_b, after[n]), 1):
            for c in range(max(len(a), len(b))):
                x = a[c] if c < len(a) else None
                y = b[c] if c < len(b) else None
                if (x or "") != (y or ""):
                    changed += 1
                    if want.get((n, f"{COLS[c]}{r}")) != y:
                        bad.append(f"{n}!{COLS[c]}{r}")
    with open(LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(log)
    ok = not bad and changed == len(want) and list(before) == list(after)
    print(f"변경 셀 {changed} (기대 {len(want)}: 기존 셀 {len(EDITS)} + 새 행 {len(NEW_ROWS)}개의 셀) · 의도 밖 변경 {bad}")
    print("수정 전 SHA-256", hashlib.sha256(SRC.read_bytes()).hexdigest())
    print("수정 후 SHA-256", hashlib.sha256(DST.read_bytes()).hexdigest())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
