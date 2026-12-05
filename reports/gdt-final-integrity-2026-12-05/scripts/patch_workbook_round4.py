"""매핑어휘표(xlsx)를 최종 정합성 확정(2026-12-05 4차)에 맞춘다. 셀 단위로만 고친다(행 추가 없음).

입력:  Git 커밋 0907779(3차까지 검증된 상태)의 docs/data_design/GDT_매핑어휘표.xlsx — _cache/에 꺼내 쓴다
출력:  docs/data_design/GDT_매핑어휘표.xlsx, evidence/mapping_workbook_changes_round4.csv
실행:  py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/patch_workbook_round4.py
같은 입력이면 같은 출력이 나온다. openpyxl 일반 모드로는 이 파일이 열리지 않아 시트 XML의 대상 셀만 바꾼다.

고치는 것
  FX-01  행정구역 누락 1곳 해소(정제 R04f): 값 있음 329→330, '신규정의' inAdminArea 6,480→6,481, 규칙 설명
  FX-02  파생 값의 규칙이 어휘표에 없던 것(명세 누락): 저장소 코드에 이미 있는 규칙을 그대로 옮겨 적는다
  FX-03  거리 두 종류의 계산 입력이 다르다는 것(명세 누락): 계산 위치와 입력 좌표를 적는다
값은 하나도 바꾸지 않는다. 규칙 문장은 아래 근거 열의 코드를 읽고 쓴 것이다.
"""
import csv
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
BASE_REV = "0907779"
SRC = OUT / "_cache" / f"GDT_매핑어휘표@{BASE_REV}.xlsx"
DST = ROOT / "docs" / "data_design" / "GDT_매핑어휘표.xlsx"
LOG = OUT / "evidence" / "mapping_workbook_changes_round4.csv"
SHEETS = {"읽는 법": "xl/worksheets/sheet1.xml", "매핑어휘표": "xl/worksheets/sheet2.xml", "클래스 매핑": "xl/worksheets/sheet3.xml",
          "신규정의(kogdt)": "xl/worksheets/sheet4.xml", "보조원천 매핑": "xl/worksheets/sheet6.xml"}
COLS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
D = "\n2026-12-05 기재: "

# (시트, 셀, 방식, 찾을 문장 또는 None, 새 문장, 이슈, 근거)   방식: replace · append · set
EDITS = [
    # ── FX-01 행정구역 누락 1곳 ──
    ("매핑어휘표", "G9", "set", None, "330", "FX-01", "data/clean/tour_spots.csv area_code 값 있음 330/330(R04f 1행 포함)"),
    ("매핑어휘표", "N9", "append", None,
     "\nR04f(2026-12-05): 주소로 시군구를 못 찾은 TourAPI 계열 행은 원천 lDongRegnCd+lDongSignguCd가 법정동 코드표의 시군구이면 "
     "시군구 수준 코드만 둔다(k1_evidence=source_ldong_code, 상태는 주소 판정 그대로). 해당 1행: 2929425(주소 시도 표기 '전북특별자치시' 오기)",
     "FX-01", "scripts/clean/common.py tourapi_region_fields() · 정제 검증 V05b"),
    ("매핑어휘표", "N20", "append", None,
     " + 주소로 시군구를 못 찾은 행은 시군구 코드의 근거(R04f, 1행)", "FX-01", "scripts/clean/common.py"),
    ("매핑어휘표", "N21", "append", None,
     " + 주소로 시군구를 못 찾은 행은 시군구 코드의 근거(R04f, 1행)", "FX-01", "scripts/clean/common.py"),
    ("매핑어휘표", "R20", "append", None,
     D + "주소와 이 코드를 둘 다 가진 TourAPI 계열 514행에서 두 시군구가 모두 같다(불일치 0). 주소로 시군구를 못 찾은 1행(2929425)은 이 코드로 시군구를 정했다(R04f)",
     "FX-01", "logs/wk05_validation.csv V05b"),
    ("신규정의(kogdt)", "F12", "set", None, "6481", "FX-01", "data/rdf/gdt.ttl에서 다시 셈"),
    ("신규정의(kogdt)", "G12", "set", None, "6481", "FX-01", "data/rdf/gdt.ttl에서 다시 셈"),
    # ── FX-02 파생 값의 규칙(코드에 있던 것을 옮겨 적음) ──
    ("신규정의(kogdt)", "N8", "append", None,
     D + "원천 값이 아니다. 계약 생성(scripts/contract/materialize_contract.py)이 장소를 만들 때 ACTIVE로 둔다. 뜻은 ‘병합·분리·폐기 이력이 없음’이며 "
     "영업 중이라는 확인이 아니다(TourAPI·주차장 원천에는 영업 상태 필드가 없다. 식품접객업은 폐업일 없는 행만 장소가 된다). 현재 6,481곳 모두 ACTIVE",
     "FX-02", "scripts/contract/materialize_contract.py · jdt_contract.PLACE_LIFECYCLE"),
    ("신규정의(kogdt)", "N23", "append", None,
     D + "원천 값이 아니다. 정제본에 남은 원천 레코드는 PRESENT, 정제에서 범위 밖으로 빠진 레코드는 OUT_OF_SCOPE(계약 source_records_out_of_scope.csv, 그래프에는 넣지 않음). "
     "WITHDRAWN_AT_SOURCE는 재수집 때 원천에서 사라진 경우에 쓰며 지금 0건. 현재 그래프 6,667건 모두 PRESENT",
     "FX-02", "scripts/contract/materialize_contract.py source_records"),
    ("신규정의(kogdt)", "N13", "append", None,
     D + "declared_wgs84는 TourAPI·무장애·반려동물(516) — 근거는 원천 JSON이 아니라 TourAPI 공식 명세를 옮긴 저장소 문서(docs/data_design/01_tourapi_column_spec.md ‘좌표계: WGS84’)다. "
     "나머지는 assumed_wgs84_unverified(값 범위만 WGS84와 호환, 좌표계 선언 없음)",
     "FX-02", "docs/cleaning_rules.md R08 · docs/data_design/01_tourapi_column_spec.md"),
    ("신규정의(kogdt)", "N29", "append", None,
     D + "원천 값이 아니다. 한 장소·조건에 관측이 여럿일 때의 충돌 종류(계약 jdt_contract.CONFLICT_TYPES). 현재 관측은 장소·조건당 최대 1건이라 모두 NONE",
     "FX-02", "scripts/contract/jdt_contract.py · 계약 검사 M15"),
    ("신규정의(kogdt)", "N30", "append", None,
     D + "원천 값이 아니다. 관측을 장소 단위 판정으로 합친 규칙의 이름(계약 jdt_contract.RESOLUTION_RULES: NO_OBSERVATION·SINGLE_OBSERVATION·AGREEING_OBSERVATIONS·"
     "MOST_RESTRICTIVE_QUALIFIER·MOST_INFORMATIVE_NON_DECISIVE·CONFLICT_MET_VS_NOT_MET). 계약 검사 M16이 같은 판정을 독립 재유도해 차이 0",
     "FX-02", "scripts/contract/jdt_contract.py RESOLUTION_RULES"),
    ("신규정의(kogdt)", "N37", "append", None,
     D + "원천 값이 아니다. 2026-10-06 구형 매칭 상태를 계약 대응표(jdt_contract.LEGACY_STATUS_MAP)로 바꾼 값: HIGH_CONFIDENCE·EXACT_MATCH·HIGH_CONFIDENCE_MATCH → HIGH, "
     "REVIEW·AMBIGUOUS → MEDIUM, NO_MATCH → NONE. 휴리스틱 신뢰 등급이지 동일성 판정이 아니다(identityDecision은 47건 모두 UNDECIDED). 현재 HIGH 40 · MEDIUM 7",
     "FX-02", "scripts/contract/jdt_contract.py LEGACY_STATUS_MAP"),
    ("신규정의(kogdt)", "N38", "append", None,
     D + "구형 매칭 상태가 AMBIGUOUS이면 참: 상위 두 후보의 점수 차가 15 미만이고 두 번째 후보도 이름이 같거나 첫 번째가 이름 완전 일치가 아닐 때. 두 번째 후보는 기록되지 않았다",
     "FX-02", "scripts/mapping/01_map_tourapi_foodservice.py AMBIG_SCORE_DIFF"),
    ("신규정의(kogdt)", "N45", "append", None,
     D + "구형 매칭(scripts/mapping/01_map_tourapi_foodservice.py name_sim)의 값을 그대로 옮긴다. 이름 정리(앞의 법인격 괄호·[ ] 머리말·‘군산(시)’ 접두, ‘군산(시)(점|본점)’·지점·n호점 접미, "
     "영문만 든 괄호 제거 → NFC → 공백 제거 → 소문자) 뒤 difflib.SequenceMatcher 비율. 둘 다 3자 이상이고 한쪽이 다른 쪽을 포함하며 길이 비 0.35 이상이면 최소 0.65. 소수 4자리",
     "FX-02", "scripts/mapping/01_map_tourapi_foodservice.py clean_for_match()·name_sim()"),
    # ── FX-03 거리 두 종류의 계산 입력 ──
    ("신규정의(kogdt)", "N44", "append", None,
     D + "값은 두 곳에서 온다. 근접 관계 8,499건: 정제 좌표(소수 6자리)로 하버사인 직선거리를 재 소수 1자리(scripts/clean/07_link_candidates.py). "
     "동일성 후보 47건: 구형 매칭(scripts/mapping/01_map_tourapi_foodservice.py)이 정규화본 좌표(6자리로 줄이기 전)로 잰 하버사인 거리를 소수 1자리로 남긴 값을 그대로 옮긴다. "
     "그래서 후보 거리를 그래프 좌표로 다시 재면 0.1 m 안팎 다를 수 있다(입력 좌표의 차이이며 계산 오류가 아니다)",
     "FX-03", "scripts/clean/07_link_candidates.py · scripts/mapping/01_map_tourapi_foodservice.py haversine_m()"),
    # ── 변경 기록 ──
    ("읽는 법", "B11", "append", None,
     "\n2026-12-05(4차, 최종 정합성): 매핑어휘표 G9·N9·N20·N21·R20(행정구역 누락 1곳 해소, 정제 R04f), 신규정의 F12·G12(inAdminArea 6,481), "
     "신규정의 N8·N13·N23·N29·N30·N37·N38·N44·N45(파생 값과 거리 계산의 규칙을 저장소 코드에서 옮겨 적음). 값 변경 없음. "
     "기록: reports/gdt-final-integrity-2026-12-05/evidence/mapping_workbook_changes_round4.csv",
     "기록", "이 파일"),
]
# '신규정의' 시트 kogdt 용어 행의 수를 그래프에서 다시 세어, 고치는 행(12)만 다르고 나머지는 같음을 확인한다.
COUNTS = {12: (6481, 6481)}


def inline(ref, text, style=None):
    s = f' s="{style}"' if style is not None else ""
    return f'<x:c r="{ref}"{s} t="inlineStr"><x:is><x:t xml:space="preserve">{escape(text)}</x:t></x:is></x:c>'


def read(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {n: [list(r) for r in wb[n].iter_rows(values_only=True)] for n in wb.sheetnames}
    wb.close()
    return out


def fetch_base():
    SRC.parent.mkdir(exist_ok=True)
    blob = subprocess.run(["git", "show", f"{BASE_REV}:docs/data_design/GDT_매핑어휘표.xlsx"], cwd=ROOT, capture_output=True, check=True).stdout
    SRC.write_bytes(blob)


def recount():
    import rdflib
    from rdflib.namespace import RDF
    g = rdflib.Graph().parse(ROOT / "data/rdf/gdt.ttl", format="turtle")
    K = rdflib.Namespace("https://knowledgemap.kr/kogdt/def/")
    bad, n_rows = [], 0
    for i, row in enumerate(read(SRC)["신규정의(kogdt)"], 1):
        if not isinstance(row[0], str) or not row[0].startswith("kogdt:"):
            continue
        n_rows += 1
        t = K[row[0].split(":", 1)[1]]
        if row[2] == "클래스":
            n = v = len(set(g.subjects(RDF.type, t)))
        else:
            n, v = len(set(g.subjects(t, None))), len(list(g.triples((None, t, None))))
        want = COUNTS.get(i, (row[5], row[6]))
        if (str(want[0]), str(want[1])) != (str(n), str(v)):
            bad.append((i, row[0], n, v))
    if bad:
        raise SystemExit(f"‘신규정의’ 수가 그래프와 다르다: {bad}")
    print(f"‘신규정의’ kogdt 용어 {n_rows}행: 고칠 행 {sorted(COUNTS)} 밖은 기록값 = 그래프")


def main():
    fetch_base()
    recount()
    before = read(SRC)
    zin = zipfile.ZipFile(SRC)
    xml = {n: zin.read(f).decode("utf-8") for n, f in SHEETS.items()}
    log, want = [], {}
    for sheet, ref, how, find, text, issue, basis in EDITS:
        col, row = COLS.index(re.match(r"[A-Z]+", ref).group(0)), int(re.search(r"\d+", ref).group(0))
        old = before[sheet][row - 1][col]
        old = "" if old is None else str(old)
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
        if re.fullmatch(r"\d+", new) and how == "set":
            cell = f'<x:c r="{ref}"' + (f' s="{m.group(2)}"' if m.group(2) else "") + f"><x:v>{new}</x:v></x:c>"
        else:
            cell = inline(ref, new, m.group(2))
        xml[sheet] = xml[sheet][:m.start()] + cell + xml[sheet][m.end():]
        want[(sheet, ref)] = new
        log.append({"sheet": sheet, "cell": ref, "term_or_no": before[sheet][row - 1][0], "change": how, "old_value": old, "new_value": new, "issue": issue, "basis": basis})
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
        if len(after[n]) != len(before[n]):
            bad.append(f"{n} 행 수 {len(before[n])} → {len(after[n])}")
        for r, (a, b) in enumerate(zip(before[n], after[n]), 1):
            for c in range(max(len(a), len(b))):
                x = a[c] if c < len(a) else None
                y = b[c] if c < len(b) else None
                if str(x if x is not None else "") != str(y if y is not None else ""):
                    changed += 1
                    if str(want.get((n, f"{COLS[c]}{r}"))) != str(y):
                        bad.append(f"{n}!{COLS[c]}{r}")
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(log)
    ok = not bad and changed == len(want) and list(before) == list(after)
    print(f"변경 셀 {changed} (기대 {len(want)}) · 의도 밖 변경 {bad}")
    print("수정 전 SHA-256", hashlib.sha256(SRC.read_bytes()).hexdigest())
    print("수정 후 SHA-256", hashlib.sha256(DST.read_bytes()).hexdigest())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
