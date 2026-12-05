"""브라우저 UI 검증과 스크린샷. file:// 로 GDT_매핑_보기.html을 열어 실제로 클릭한다.

설치된 Microsoft Edge(또는 --channel chrome)를 Playwright로 구동한다. 브라우저를 내려받지 않는다.
실행(저장소 루트):  py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_ui_playwright.py [--channel msedge]
결과: tests/results/ui_playwright.json · screenshots/*.png
"""
import json
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SHOTS = HERE.parent / "screenshots"
RES = HERE / "results"
SHOTS.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)
URL = (ROOT / "docs/data_design/GDT_매핑_보기.html").as_uri()
results, console = [], []

FS = "/kogdt/place/foodservice/2010001002181158"   # 갈비스토리(Foodservice)
TA = "/kogdt/place/tourapi/2568281"                # 갈비스토리(TourAPI·무장애·반려)
PET = "/kogdt/place/tourapi/2605528"               # 경암동 철길마을
CAND = "/kogdt/candidate/7c7a1c970c0563dc"          # 갈비스토리 ↔ 갈비스토리


# 2026-12-04: 전체 트리플·IRI 관계 수를 고정 문자열로 기대하지 않고 화면 데이터(meta.js)의 값으로 맞춘다.
_m = (ROOT / "docs/data_design/GDT_매핑_보기_assets/data/meta.js").read_text(encoding="utf-8")
_full = json.loads(_m[_m.index("=") + 1:].rstrip().rstrip(";"))["scopes"]["full"]
TRIPLES, IRI_REL = f"{_full['triples']:,}", f"{_full['iriRelations']:,}"


def check(name, ok, detail=""):
    results.append({"test": name, "result": "PASS" if ok else "FAIL", "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + (" — " + str(detail)[:200] if detail else ""), flush=True)


def ev_text(pg):
    return pg.inner_text("#gv-ev")


def main():
    channel = sys.argv[sys.argv.index("--channel") + 1] if "--channel" in sys.argv else "msedge"
    with sync_playwright() as p:
        b = p.chromium.launch(channel=channel)
        ctx = b.new_context(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on("console", lambda m: console.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: console.append("pageerror: " + str(e)))

        # ── 개요 ──
        pg.goto(URL)
        pg.wait_for_selector("#gv-main .card")
        meta = pg.evaluate("window.GDTV_META.scopes")
        txt = pg.inner_text("#gv-main")
        check("개요: 기본 화면이 개요 탭", pg.get_attribute('[data-view="overview"]', "aria-selected") == "true")
        check("개요: 현행·표본·중간발표 수치를 분리 표시", TRIPLES in txt and "735" in txt and "438,477" in txt and "서로 다른 모집단" in txt)
        check("개요: 장소→장소 직접 술어 0건 명시", "직접 잇는 술어는 0건" in txt)
        check("개요: 이름·좌표 후보를 교집합에서 분리", "교집합 아님" in txt)
        pg.click('[data-ev="flow:1:2"]')
        check("개요: 막대 클릭 → 수치 출처 표시", "wk05_clean_log.csv" in ev_text(pg) and "5,975" in ev_text(pg))
        pg.click('[data-ev="scope:full"]')
        pg.screenshot(path=str(SHOTS / "01_overview.png"), full_page=True)

        # 범위 전환
        pg.click('[data-scope="sample"]')
        pg.wait_for_timeout(200)
        check("범위: 표본 21곳 전환 시 범위 문구 변경", "표본 21곳" in pg.inner_text("#gv-scope") and "현행 전체 그래프" in pg.inner_text("#gv-scope"))
        pg.click('[data-view="lineage"]')
        pg.wait_for_selector("#gv-list li")
        check("범위: 표본 범위 목록 21곳", pg.locator("#gv-list li").count() == 21, pg.locator("#gv-list li").count())
        pg.click('[data-scope="full"]')

        # ── A 계보: 사례 1 Foodservice 갈비스토리 ──
        pg.fill("#gv-q-in", "갈비스토리")
        pg.wait_for_timeout(150)
        check("검색: 갈비스토리 2곳 이상", pg.locator("#gv-list li").count() >= 2, pg.locator("#gv-list li").count())
        pg.click(f'[data-pid="{FS}"]')
        pg.wait_for_selector(".lin-grid .cell")
        grid = pg.inner_text(".lin-grid")
        check("계보 사례1: 원천 BSSH_NM·LOCP_ADDR·PRMS_DT 칸 존재", "BSSH_NM" in grid and "LOCP_ADDR" in grid and "PRMS_DT" in grid)
        # PRMS_DT 원천 칸 클릭
        cell = pg.locator(".lin-grid .cell", has_text="PRMS_DT").first
        cell.click()
        e = ev_text(pg)
        check("계보 사례1: PRMS_DT 원천 증거(파일·키·행·값)", "data/raw/foodservice/foodservice_gunsan_raw.csv" in e and "BSN_LCNS_LEDG_NO = 2010001002181158" in e and "20100126" in e, e[:160])
        jl = pg.locator(".lin-grid .cell", has_text='"licenseDate"').first
        jl.click()
        e = ev_text(pg)
        check("계보 사례1: JSON-LD 칸 → 술어 kogdt:licenseDate · xsd:date · 원문 강조", "kogdt:licenseDate" in e and "xsd:date" in e and pg.locator("#gv-ev pre .hl").count() >= 1, e[:160])
        nm = pg.locator(".lin-grid .cell", has_text="BSSH_NM").first
        nm.click()
        pg.screenshot(path=str(SHOTS / "02_lineage.png"), full_page=False)
        check("계보: 행정구역은 '부분 검증'으로 표시(판정 재현 안 함)", "부분 검증" in pg.inner_text(".lin-grid"))
        # 사례 2: TourAPI 갈비스토리 — 같은 contentid 무장애 레코드
        pg.goto(URL + "#v=lineage&id=" + TA)
        pg.wait_for_selector(".lin-grid .cell")
        g2 = pg.inner_text(".lin-grid")
        check("계보 사례2: TourAPI 장소에 무장애 원천 레코드 줄 포함", "무장애 원천 레코드명" in g2 and "source/accessibility/2568281" in g2)
        pg.locator(".lin-grid .cell", has_text="title").first.click()
        check("계보 사례2: 원천 TourAPI 추출본 items[] 위치", "tourapi_gunsan_source_items.json" in ev_text(pg) and "items[" in ev_text(pg))
        # 사례 3: 반려동물 안내
        pg.goto(URL + "#v=lineage&id=" + PET)
        pg.wait_for_selector(".lin-grid .cell")
        check("계보 사례3: 경암동 철길마을 반려동물 안내 3개 컬럼 결합", "acmpyPsblCpam+acmpyNeedMtr+etcAcmpyInfo" in pg.inner_text(".lin-grid") and "전 견종 동반 가능" in pg.inner_text(".lin-grid"))

        # ── B 그래프 ──
        pg.goto(URL + "#v=graph&id=" + TA)
        pg.wait_for_selector("#g-svg .node")
        n0 = pg.locator("#g-svg .node").count()
        e0 = pg.locator("#g-svg line").count()
        check("그래프: 노드·엣지 그려짐", n0 > 5 and e0 > 5, f"노드 {n0} · 엣지 {e0}")
        cand = pg.locator(f'#g-svg .node[data-id="{CAND}"]')
        check("그래프: 후보 노드 파선 + UNDECIDED 라벨", cand.count() == 1 and cand.locator("rect").first.get_attribute("stroke-dasharray") == "6 4" and "UND" in (cand.text_content() or ""), "")
        check("그래프: rdf:type ≠ 동일성 안내문", "rdf:type" in pg.inner_text(".g-note") and "같다는 진술이 아닙니다" in pg.inner_text(".g-note"))
        stats = pg.inner_text(".g-stats")
        check("그래프: 전체 트리플·IRI 관계·장소 간 직접 술어 분리 표기", TRIPLES in stats and IRI_REL in stats and "직접 술어 0" in stats, stats[:200])
        cand.click()
        pg.screenshot(path=str(SHOTS / "03_rdf_graph.png"), full_page=False)
        e = ev_text(pg)
        check("그래프: 후보 노드 클릭 → JSON-LD 원문·UNDECIDED", "identityDecision" in e and "UNDECIDED" in e and "확정이 아닙니다" in e)
        vb0 = pg.get_attribute("#g-svg", "viewBox")
        pg.click("#g-in")
        vb1 = pg.get_attribute("#g-svg", "viewBox")
        check("그래프: 확대 버튼이 viewBox 변경", vb0 != vb1, f"{vb0} → {vb1}")
        pg.click("#g-fit")
        other = pg.locator('#g-svg .node[data-id="/kogdt/place/foodservice/2010001002181158"]')
        other.click()
        pg.click("#g-exp")
        pg.wait_for_timeout(400)
        n1 = pg.locator("#g-svg .node").count()
        check("그래프: 다른 장소 1홉 확장 → 노드 증가", n1 > n0, f"{n0} → {n1}")
        pg.click("#g-fit")
        pg.screenshot(path=str(SHOTS / "08_rdf_graph_expanded.png"), full_page=False)
        pg.uncheck('[data-cat="identity"]')
        pg.wait_for_timeout(300)
        check("그래프: '동일 장소 후보' 필터 끄면 후보 노드 사라짐", pg.locator(f'#g-svg .node[data-id="{CAND}"]').count() == 0)
        pg.click("#g-reset")
        pg.wait_for_timeout(300)
        check("그래프: 초기화 → 후보 다시 표시·확장 해제", pg.locator(f'#g-svg .node[data-id="{CAND}"]').count() == 1 and pg.locator("#g-svg .node").count() == n0)

        # 뒤로 가기
        pg.goto(URL + "#v=lineage&id=" + FS)
        pg.wait_for_selector(".lin-grid")
        pg.click('[data-view="graph"]')
        pg.wait_for_selector("#g-svg .node")
        pg.go_back()
        pg.wait_for_selector(".lin-grid")
        check("뒤로 가기: 그래프 → 계보 복원(선택 유지)", pg.get_attribute('[data-view="lineage"]', "aria-selected") == "true" and "갈비스토리" in pg.inner_text("#gv-main h3"))
        pg.click("#gv-clear")
        pg.wait_for_timeout(150)
        check("선택 해제: 빈 상태와 대표 사례 버튼", "대표 사례" in pg.inner_text("#gv-main") and "id=" not in pg.evaluate("location.hash"))

        # ── C 매트릭스 ──
        pg.click('[data-view="matrix"]')
        pg.wait_for_selector("#mx-body tr")
        sm = pg.inner_text(".mx-sum")
        check("매트릭스: 설계 분모 79·대조 연결·미검증 수 표시", "79" in sm and "미검증" in sm and re.search(r"연결된 행 \d+", sm) is not None, sm[:200])
        pg.locator('#mx-body button[data-col="check"]', has_text="PASS").nth(1).click()
        e = ev_text(pg)
        check("매트릭스: 셀 클릭 → 어휘표 원래 행·실측·대표 증거", "엑셀" in e and "설계 축" in e and "실측 축" in e and "예:" in e, e[:120])
        pg.select_option("#mx-ck", "none")
        pg.wait_for_timeout(150)
        nn = pg.locator("#mx-body tr").count()
        check("매트릭스: '대조 없음(미검증)' 필터", nn > 10 and "대조 없음" in pg.inner_text("#mx-body"), nn)
        pg.select_option("#mx-ck", "")
        pg.fill("#mx-q", "PRMS_DT")
        pg.wait_for_timeout(150)
        check("매트릭스: 키워드 검색", pg.locator("#mx-body tr").count() == 1 and "PRMS_DT" in pg.inner_text("#mx-body"))
        pg.locator('#mx-body button[data-col="claim"]').first.click()
        # 2026-12-04: 어휘표 O열을 고쳐 PRMS_DT 행은 더 이상 '미반영 → 실제 있음'이 아니다. 기재와 실제가 맞으면 차이 표시가 없어야 한다.
        _mx = pg.inner_text("#mx-body")
        check("매트릭스: 기재와 실제가 맞는 행에는 차이 표시가 없음(수정 전: 미반영 → 실제 있음)", "반영됨" in _mx and "→ 실제" not in _mx, _mx[:120])
        pg.fill("#mx-q", "")
        pg.select_option("#mx-sort", "issue")
        pg.wait_for_timeout(150)
        pg.locator('#mx-body button[data-col="check"]').first.click()
        pg.select_option("#mx-sort", "order")
        pg.wait_for_timeout(100)
        pg.locator('#mx-body button[data-col="check"]', has_text="PASS").nth(0).click()
        pg.screenshot(path=str(SHOTS / "04_mapping_matrix.png"), full_page=False)

        # ── D 후보 ──
        pg.goto(URL + "#v=er&c=" + CAND)
        pg.wait_for_selector(".er-grid")
        m = pg.inner_text("#gv-main")
        check("후보: UNDECIDED·병합 안 함·신뢰등급≠확정", "UNDECIDED" in m and "병합 안 함" in m and "확정이 아닙니다" in m)
        check("후보: 양쪽 원천 구분(TourAPI / Foodservice)", "TourAPI (candidateLeft)" in m and "Foodservice (candidateRight)" in m)
        check("후보: 좌표계 미검증·주소 시군구 수준 사유", "좌표계 미검증" in m and "시군구 수준" in m)
        check("후보: CONFIRMED 문구 없음", "CONFIRMED" not in m)
        check("후보: 거리 재계산 안 함 명시", "다시 계산하지 않음" in m)
        pg.screenshot(path=str(SHOTS / "05_entity_comparison.png"), full_page=False)
        pg.click('#gv-main [data-goto^="lineage|/kogdt/place/foodservice"]')
        pg.wait_for_selector(".lin-grid")
        check("후보 → 오른쪽 장소 계보 이동", "foodservice/2010001002181158" in pg.inner_text("#gv-main"))

        # ── 기존 화면 ──
        pg.click('[data-view="legacy"]')
        pg.wait_for_timeout(200)
        check("기존 매핑 보기 탭: 원래 화면 표시·21곳 목록", pg.is_visible("#legacy-main") and pg.locator("#rows tr").count() == 21 and not pg.is_visible("#gdtv"))
        check("기존 화면에 선택 공유(갈비스토리 Foodservice)", "갈비스토리" in pg.inner_text("#name"))
        pg.locator("[data-tab=graph]").click()
        pg.screenshot(path=str(SHOTS / "06_legacy_view.png"), full_page=False)
        pg.click('[data-view="lineage"]')
        pg.wait_for_selector(".lin-grid")
        check("기존 → 확장 탭 복귀", pg.is_visible("#gdtv"))

        # ── 좁은 화면 ──
        nar = ctx.new_page()
        nar.set_viewport_size({"width": 420, "height": 900})
        nar.on("pageerror", lambda e: console.append("pageerror(narrow): " + str(e)))
        nar.goto(URL + "#v=lineage&id=" + FS)
        nar.wait_for_selector(".lin-grid .cell")
        over = nar.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("좁은 화면(420px): 가로 넘침 없음", over <= 2, f"넘침 {over}px")
        nar.screenshot(path=str(SHOTS / "07_narrow_lineage.png"), full_page=False)
        nar.goto(URL + "#v=er&c=" + CAND)
        nar.wait_for_selector(".er-grid")
        over2 = nar.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("좁은 화면: 후보 비교 가로 넘침 없음", over2 <= 2, f"넘침 {over2}px")
        nar.close()

        check("콘솔 오류·경고 없음", not console, "; ".join(console[:5]))
        b.close()
    out = {"ranAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "browser": channel, "pass": sum(r["result"] == "PASS" for r in results),
           "fail": sum(r["result"] == "FAIL" for r in results), "console": console, "results": results}
    (RES / "ui_playwright.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n합계 PASS {out['pass']} · FAIL {out['fail']}")
    return 1 if out["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
