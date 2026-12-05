#!/usr/bin/env python3
"""재설계 뷰어 — 실제 브라우저(Edge, Playwright) 과업 시나리오 검증.

사람 참여자 평가가 아니다. 연구 보고서의 평가 과업을 자동화 시나리오로 옮겨
'정답이 실제 데이터 값으로 화면에 나타나는가 · 몇 번 조작이 필요한가 · 스크롤 없이 보이는가'를 기계적으로 확인한다.

실행:  python reports/gdt-visualization-redesign-2026-12-04/tests/test_viewer_tasks.py
결과:  tests/results/viewer_tasks.json · viewer_tasks.md · screenshots/after/*.png  (실패가 있으면 종료 코드 1)
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent
ROOT = OUTDIR.parents[1]
SHOTS = OUTDIR / "screenshots" / "after"
RES = HERE / "results"
URL = (OUTDIR / "viewer" / "index.html").as_uri()
W, H = 1366, 768
RESULTS: list[dict] = []
ERRORS: list[str] = []


def rec(task, name, ok, detail="", clicks=None, ms=None):
    RESULTS.append({"task": task, "check": name, "ok": bool(ok), "detail": detail, "clicks": clicks, "ms": ms})
    print(f"  {'PASS' if ok else 'FAIL'}  [{task}] {name}" + (f" — {detail}" if detail else ""))


def in_view(loc, h=H):
    b = loc.bounding_box()
    return bool(b) and b["y"] >= 0 and b["y"] + b["height"] <= h


def shot(pg, name, full=False):
    SHOTS.mkdir(parents=True, exist_ok=True)
    pg.screenshot(path=str(SHOTS / f"{name}.png"), full_page=full)


def visible_text(pg, sel="#main"):
    return pg.locator(sel).inner_text()


def open_(pg, h=""):
    pg.goto(URL + h)
    pg.wait_for_function("() => document.querySelector('#insight') && !/불러오는 중/.test(document.querySelector('#insight').textContent)")
    pg.wait_for_timeout(200)


def run(pg):
    # ── 과업 1: 보완 정보가 없는 장소의 비율 ──
    print("과업 1 — 보완 정보 없는 TourAPI 장소 비율")
    open_(pg)
    ins = pg.locator("#insight")
    t = ins.inner_text()
    rec("T1", "첫 화면이 장면 A", pg.locator('#tabs [data-scene="A"]').get_attribute("aria-selected") == "true", clicks=0)
    rec("T1", "답(170곳·51.5%)이 결론 문장에 있음", "170곳" in t and "51.5%" in t, t.split("\n")[0][:80], clicks=0)
    rec("T1", "결론이 스크롤 없이 보임(1366×768)", in_view(ins), clicks=0)
    rec("T1", "주 차트(100% 막대)가 스크롤 없이 보임", in_view(pg.locator(".a-grid .bar").first))
    shot(pg, "01_A_default")

    # ── 과업 2: 두 원천이 모두 있는 장소 수 + ID 목록 ──
    print("과업 2 — 무장애·반려동물이 모두 있는 장소 수와 목록")
    both = pg.locator('[data-seg="combo:both"]').first
    rec("T2", "‘둘 다 26’이 기본 화면에 보임", in_view(pg.locator("table.combo")) and "26" in pg.locator("table.combo").inner_text(), clicks=0)
    both.click()
    pg.wait_for_selector("#drawer:not([hidden])")
    n_li = pg.locator("#drawer .pl li").count()
    rec("T2", "막대 클릭 → 장소 ID 목록 26곳", n_li == 26, f"목록 {n_li}곳", clicks=1)
    shot(pg, "07_A_click_both_list")
    # 모든 세그먼트: 목록 길이 = 막대 수치
    bad = []
    for b in pg.locator(".a-grid .bar .seg[data-seg]").all():
        lab = b.get_attribute("aria-label")
        want = int(re.search(r"(\d+)곳", lab).group(1))
        b.click()
        pg.wait_for_timeout(60)
        got = pg.locator("#drawer .pl li").count()
        if got != want:
            bad.append((b.get_attribute("data-seg"), want, got))
    rec("T2", "모든 막대 조각: 목록 길이 = 표시 수치", not bad, f"불일치 {bad}" if bad else "조합·무장애·반려 행 전부")
    pg.keyboard.press("Escape")
    rec("T2", "Esc로 근거 패널 닫힘", pg.locator("#drawer").is_hidden())

    # ── 과업 3: 갈비스토리는 병합됐는가, 왜 아닌가 ──
    print("과업 3 — 갈비스토리 병합 여부와 이유")
    open_(pg)
    pg.fill("#q", "갈비스토리")
    opt = pg.locator("#q-list li[data-id]", has_text="TourAPI").first
    opt.click()
    pg.wait_for_function("() => /갈비스토리/.test(document.querySelector('#insight').textContent)")
    t = pg.locator("#insight").inner_text()
    rec("T3", "검색 → 장면 B로 이동, 확정 동일성 0건 표시", pg.locator('#tabs [data-scene="B"]').get_attribute("aria-selected") == "true" and "확정 동일성은 0건" in t, clicks=2)
    rec("T3", "후보 노드에 UNDECIDED(마름모·점선) 표시", pg.locator(".nd.ident").count() >= 1 and "UNDECIDED" in pg.locator(".nd.ident").first.text_content())
    shot(pg, "02_B_galbi_search")
    pg.locator('#tabs [data-scene="D"]').click()
    pg.wait_for_function("() => /병합하지 않았다/.test(document.querySelector('#insight').textContent)")
    t = pg.locator("#insight").inner_text()
    rec("T3", "D-1 결론: UNDECIDED · 병합하지 않음", "UNDECIDED" in t and "병합하지 않았다" in t, clicks=3)
    rec("T3", "이유 3가지가 결론 아래에 문장으로", all(k in t for k in ("주소:", "좌표계:", "법정동:")), re.sub(r"\s+", " ", t)[:140])
    rec("T3", "D-1 결론이 스크롤 없이 보임", in_view(pg.locator("#insight")) and in_view(pg.locator(".verdict-box")))
    btns = " ".join(pg.locator("#main button").all_inner_texts())
    rec("T3", "승인·병합 버튼 없음", not re.search(r"승인|병합하기|merge|approve", btns, re.I))
    rec("T3", "HIGH ≠ 동일성 증명 문구", "동일성 증명이 아니다" in pg.locator(".verdict-box").inner_text())

    # ── 과업 4: schema:name 하나를 원천 행까지 되짚기 ──
    print("과업 4 — schema:name을 원천까지 추적")
    pg.locator('#tabs [data-scene="C"]').click()
    pg.wait_for_selector("[data-prop]")
    name_btn = pg.locator('[data-prop$=".name"]').first
    name_btn.click()
    pg.wait_for_timeout(300)
    steps = pg.locator(".path .stp")
    s1 = steps.nth(0).inner_text() if steps.count() else ""
    s5 = steps.nth(4).inner_text() if steps.count() >= 5 else ""
    rec("T4", "5단계 카드(원천→정제→어휘표→JSON-LD→대조)", steps.count() == 5, f"{steps.count()}단계", clicks=2)
    rec("T4", "① 원천 값에 원천 파일 경로·키", "raw" in s1 and bool(re.search(r"행|키|항목|contentid", s1)), re.sub(r"\s+", " ", s1)[:90])
    rec("T4", "⑤ 대조 판정 PASS", "PASS" in s5)
    rec("T4", "5단계 경로가 스크롤 없이 보임", in_view(pg.locator(".path")))
    shot(pg, "03_C_name_trace")

    # ── 과업 5: 매핑 불일치를 10초 안에 찾기 ──
    print("과업 5 — 매핑 불일치 찾기")
    open_(pg)
    t0 = time.perf_counter()
    pg.locator('#tabs [data-scene="D"]').click()
    pg.locator('[data-sub="d2"]').click()
    pg.wait_for_selector('[data-exc="claim"]')
    ms = round((time.perf_counter() - t0) * 1000)
    top = pg.locator("[data-exc]").first
    # 2026-12-04 수정 후: 어휘표 O열을 고쳐 ‘기재 ≠ 실제’는 0행이다. 0도 ‘검사했고 0’으로 화면에 남아 있어야 한다.
    claim = pg.locator('[data-exc="claim"]')
    claim_n = claim.locator("td").nth(1).inner_text().strip()
    rec("T5", "D-2 ‘기재 ≠ 실제’ = 0행으로 표시(수정 전 19행)", claim_n == "0", f"표시 {claim_n}")
    rec("T5", "첫 예외가 스크롤 없이 보임", in_view(top))
    rec("T5", "조작 2회 · 자동화 소요 < 10초", ms < 10000, f"{ms} ms(자동화 기준 — 사람 시간 아님)", clicks=2, ms=ms)
    top_n = int(top.locator("td").nth(1).inner_text().strip().replace(",", ""))
    n_rows = pg.locator("table.mrows tbody tr[data-row]").count()
    rec("T5", "예외 행 표 행 수 = 첫 예외의 행 수", n_rows == top_n and n_rows > 0, f"{n_rows}행 / 예외 {top_n}행")
    body = pg.locator("#main").inner_text() if pg.locator("#main").count() else pg.locator("body").inner_text()
    rec("T5", "‘설계 어휘 없음(조건 판정으로만)’ 2행과 ‘재감사에서 대조·일치’가 축에 보임", "조건 판정으로만" in body and "재감사에서 대조" in body)
    claim.click()
    pg.wait_for_selector("table.mrows")
    rec("T5", "‘기재 ≠ 실제’를 눌러도 빈 표가 아니라 ‘검사는 했고 0건’ 안내", "검사는 했고 0건" in pg.locator("table.mrows").inner_text(), clicks=3)
    shot(pg, "05b_D2_claim_zero")
    top.click()
    pg.wait_for_selector("table.mrows tbody tr[data-row]")
    shot(pg, "05_D2_default")
    pg.locator("table.mrows tbody tr[data-row]").first.click()
    pg.wait_for_selector("#drawer:not([hidden])")
    dt = pg.locator("#drawer").inner_text()
    rec("T5", "행 클릭 → 설계(어휘표 행)와 실측 근거", "매핑어휘표" in dt and "실측" in dt, clicks=3)
    shot(pg, "09_D2_row_evidence")
    pg.keyboard.press("Escape")

    # ── 과업 6: 전체·표본·중간발표 범위를 섞지 않음 ──
    print("과업 6 — 범위 혼동 방지")
    forbidden = [r"438,?477", r"6,?481", r"6,?667", r"(?<![\d,.])735(?![\d,.])"]
    # D2 예외표의 '영향' 칸은 현행 그래프에서 센 트리플 수의 합이라 옛 수치와 우연히 같을 수 있다(4차: 행정구역 연결이 6,481이 되며
    # '부분 검증' 영향이 6,481). 그 칸만 금지 수치 검사에서 빼는 대신, 칸마다 값 = 화면 CSV 행별 트리플 수(verify_redesign_data.py가
    # Turtle로 독립 재계산)의 플래그별 합인지 따로 확인한다. 다른 모든 본문은 그대로 검사한다.
    d2_impact: dict[str, int] = {}
    import csv as _csv
    with open(OUTDIR / "data/derived/sceneD2_mapping_rows.csv", encoding="utf-8-sig", newline="") as f:
        for r in _csv.DictReader(f):
            for flag in filter(None, r["flags"].split(";")):
                d2_impact[flag] = d2_impact.get(flag, 0) + int(r["triples"] or 0)
    for sc, h in [("A", "#s=A"), ("B", "#s=B"), ("C", "#s=C"), ("D1", "#s=D&d=d1"), ("D2", "#s=D&d=d2"), ("P1", "#s=P")]:
        open_(pg, h)
        vt = visible_text(pg)
        if sc == "D2":
            cells = pg.evaluate("""() => [...document.querySelectorAll('#main tr[data-exc]')].map(tr => [tr.dataset.exc,
                (tr.querySelector('td:nth-of-type(3) > span') || {}).textContent || null])""")
            wrong = [(k, v, d2_impact.get(k, 0)) for k, v in cells if v is None or v.replace(",", "") != str(d2_impact.get(k, 0))]
            rec("T6", "D2: 예외표 '영향' 칸 = 화면 CSV 행별 트리플 수의 합(현행 그래프)", bool(cells) and not wrong,
                f"다름 {wrong}" if wrong else f"{len(cells)}칸 일치")
            vt = pg.evaluate("""() => { const sp = [...document.querySelectorAll('#main tr[data-exc] td:nth-of-type(3) > span')];
                const old = sp.map(s => s.textContent); sp.forEach(s => { s.textContent = ''; });
                const t = document.querySelector('#main').innerText; sp.forEach((s, i) => { s.textContent = old[i]; }); return t; }""")
        hit = [f for f in forbidden if re.search(f, vt)]
        rec("T6", f"{sc}: 보이는 본문에 표본·중간발표 수치 없음", not hit, f"발견 {hit}" if hit else "")
        rec("T6", f"{sc}: 범위 꼬리표 ‘현행 전체 그래프 · 재생성 시점’(옛 기준일 2026-12-01 아님)", (lambda t: "현행 전체 그래프" in t and "재생성" in t and "2026-12-01" not in t)(pg.locator(".head .basis .scope").inner_text()))
    pg.locator("#scope-chip").click()
    dlg = pg.locator("#scope-dlg")
    dtxt = dlg.inner_text()
    rec("T6", "범위 대화상자에서만 세 스냅숏을 나란히", all(k in dtxt for k in ("현행 전체 그래프", "표본", "중간발표")) and "438,477" in dtxt, clicks=1)
    shot(pg, "10_scope_dialog")
    pg.keyboard.press("Escape")
    open_(pg, "#s=C")
    smp = pg.locator("details", has_text="표본")
    rec("T6", "C의 표본 값은 접힌 ‘11-24 표본’ 안에만", smp.count() >= 1 and smp.first.get_attribute("open") is None)

    # ── 연구 과업 보강: 관계 유형 인코딩 ──
    print("관계 유형 인코딩·키보드·뒤로 가기")
    open_(pg, "#s=B")
    da = pg.eval_on_selector("path.ed.identity", "e => getComputedStyle(e).strokeDasharray")
    ds = pg.eval_on_selector("path.ed.spatial", "e => getComputedStyle(e).strokeDasharray")
    dc = pg.eval_on_selector("path.ed.confirmed", "e => getComputedStyle(e).strokeDasharray")
    rec("B", "확정=실선 · 동일성 후보=파선 · 근접=점선(색+선+글자 중복 부호화)", dc == "none" and da not in ("none", "") and ds not in ("none", "") and da != ds, f"확정 {dc} · 후보 {da} · 근접 {ds}")
    leg = pg.locator(".legend-line").inner_text()
    rec("B", "범례에 ‘동일 장소 후보(미결정)’ 글자", "동일 장소 후보(미결정)" in leg)
    rec("B", "후보에 CONFIRMED·sameAs 확정 표기 없음", "CONFIRMED" not in pg.locator(".lanes").text_content())
    rec("B", "기본은 1단계(2단계 레인 숨김)", pg.locator("svg.wide").count() == 0)
    shot(pg, "02_B_default")
    pg.locator(".nd.ident").first.click()
    pg.wait_for_selector("#drawer:not([hidden])")
    dt = pg.locator("#drawer").inner_text()
    rec("B", "후보 클릭 → @id·근거 규칙·RDF 트리플", "@id" in dt and "NAME_DISTANCE_HEURISTIC" in dt and "candidateLeft" in dt, clicks=1)
    shot(pg, "08_B_candidate_evidence")
    pg.locator("#drawer button", has_text="2단계").first.click()
    pg.wait_for_timeout(400)
    rec("B", "2단계 펼침 → 반대편 레코드·장소", pg.locator("svg.wide").count() == 1 and pg.locator(".nd.far").count() >= 2, clicks=2)
    shot(pg, "08b_B_expanded_2step")

    # 키보드
    open_(pg, "#s=A")
    pg.locator('#tabs [data-scene="A"]').focus()
    pg.keyboard.press("ArrowRight")
    pg.wait_for_function("() => document.querySelector('#insight') && /확정 연결/.test(document.querySelector('#insight').textContent)")
    rec("KB", "탭 목록 화살표 → 장면 B", pg.locator('#tabs [data-scene="B"]').get_attribute("aria-selected") == "true")
    pg.locator("[data-node]").first.focus()
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(150)
    rec("KB", "노드에 Enter → 근거 패널", pg.locator("#drawer").is_visible())
    pg.keyboard.press("Escape")
    rec("KB", "Esc → 패널 닫힘", pg.locator("#drawer").is_hidden())
    open_(pg, "#s=D&d=d2")
    pg.locator("[data-exc]").nth(1).focus()
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(150)
    rec("KB", "예외 유형 행에 Enter → 선택 전환", pg.locator("[data-exc]").nth(1).get_attribute("aria-selected") == "true")

    # 뒤로 가기·선택 해제
    open_(pg, "#s=A")
    pg.locator('#tabs [data-scene="B"]').click()
    pg.wait_for_timeout(300)
    pg.locator('#tabs [data-scene="C"]').click()
    pg.wait_for_timeout(300)
    pg.go_back()
    pg.wait_for_timeout(400)
    b1 = pg.locator('#tabs [data-scene="B"]').get_attribute("aria-selected") == "true"
    pg.go_back()
    pg.wait_for_timeout(400)
    a1 = pg.locator('#tabs [data-scene="A"]').get_attribute("aria-selected") == "true"
    rec("NAV", "브라우저 뒤로 가기: C → B → A", b1 and a1)
    open_(pg, "#s=B&p=/kogdt/place/parking/PARK-0040")
    chip_on = pg.locator("#sel-chip").is_visible()
    pg.locator("#sel-chip button").click()
    pg.wait_for_timeout(300)
    rec("NAV", "선택 칩 ‘선택 해제’ → 칩 사라지고 대표 사례로", chip_on and pg.locator("#sel-chip").is_hidden())

    # 가장자리 사례
    print("가장자리 사례·좁은 화면")
    open_(pg, "#s=B&p=/kogdt/place/parking/PARK-0040")
    t = pg.locator("#insight").inner_text()
    rec("EDGE", "주차장(역방향 근접 관계 많음): 상위 5 + ‘표시 생략’ 화면 요소", pg.locator(".nd.spat").count() == 5 and pg.locator(".nd.aux", has_text="표시 생략").count() == 1 and "41곳" in t, re.sub(r"\s+", " ", t)[:90])
    shot(pg, "11_edge_parking_many_in")
    open_(pg, "#s=B&p=/kogdt/place/tourapi/1034132")
    t = pg.locator("#insight").inner_text()
    rec("EDGE", "후보·근접 0인 장소: ‘0건’으로 명시(빈 화면 아님)", "동일 장소 후보 0건" in t, re.sub(r"\s+", " ", t)[:90])
    shot(pg, "12_edge_no_candidates")
    open_(pg, "#s=C")
    fbtn = pg.locator('[data-prop^="F:"]')
    if fbtn.count():
        fbtn.first.click()
        pg.wait_for_timeout(300)
        txt = pg.locator(".path").inner_text() if pg.locator(".path").count() else pg.locator("#main").inner_text()
        rec("EDGE", "계보 명세 없는 사실: NOT VERIFIED(지어내지 않음)", "NOT VERIFIED" in txt or "검증 안 됨" in txt, clicks=1)
        shot(pg, "13_edge_not_verified")
    else:
        rec("EDGE", "계보 명세 없는 사실 항목 존재", False, "F: 항목 없음")

    # 표본 장소 순회 — 장면 B·C가 데이터셋마다 오류 없이 그려지는지(사례 4곳만 보던 1차 검사에서 놓친 오류를 잡기 위해 추가)
    print("장소 순회(B·C 렌더)")
    from urllib.parse import quote
    ids = pg.evaluate("""() => { const r = GDTR_INDEX.rows, out = [], step = Math.max(1, Math.floor(r.length / 40));
        for (let i = 0; i < r.length; i += step) out.push(r[i][0]);
        ['tourapi', 'foodservice', 'parking', 'barrierfree'].forEach(s => r.filter(z => z[2] === s).slice(0, 2).forEach(z => out.push(z[0])));
        return [...new Set(out)]; }""")
    bad = []
    for pid in ids:
        for sc in ("B", "C"):
            pg.goto(URL + f"#s={sc}&p={quote(pid, safe='')}")
            try:
                pg.wait_for_function("() => { const i = document.querySelector('#insight'); return i && !/불러오는 중/.test(i.textContent); }", timeout=6000)
            except Exception:
                bad.append((sc, pid, "결론 문장 미표시"))
                continue
            body = pg.locator("#b-body" if sc == "B" else "#c-body")
            ok = (pg.locator("#b-body .lanes svg").count() == 1) if sc == "B" else (pg.locator("#c-body .path").count() == 1 or "표시할 속성이 없다" in pg.locator("#insight").inner_text())
            if not ok or "Cannot read" in body.inner_text():
                bad.append((sc, pid, body.inner_text()[:60]))
    srcs = sorted({p.split("/")[3] for p in ids})
    rec("SWEEP", f"장소 {len(ids)}곳 × 장면 B·C 렌더 오류 0", not bad, f"데이터셋 {srcs}" + (f" · 실패 {bad[:4]}" if bad else ""))

    # 기본 화면 나머지 캡처
    for name, h in [("04_D1_default", "#s=D&d=d1"), ("06_P1_default", "#s=P"), ("03_C_default", "#s=C")]:
        open_(pg, h)
        shot(pg, name)


def run_narrow(pg):
    for sc, h in [("A", "#s=A"), ("B", "#s=B"), ("C", "#s=C"), ("D1", "#s=D&d=d1"), ("D2", "#s=D&d=d2"), ("P1", "#s=P")]:
        open_(pg, h)
        sw = pg.evaluate("() => document.documentElement.scrollWidth")
        rec("NARROW", f"420px {sc}: 페이지 가로 넘침 없음", sw <= 421, f"scrollWidth {sw}")
        shot(pg, f"14_narrow420_{sc}")
    open_(pg, "#s=A")
    pg.locator('[data-seg="combo:none"]').first.click()
    pg.wait_for_selector("#drawer:not([hidden])")
    b = pg.locator("#drawer").bounding_box()
    rec("NARROW", "420px: 근거 패널이 하단 시트로", bool(b) and b["width"] >= 400 and b["y"] > 100, f"{b}")
    shot(pg, "14_narrow420_A_drawer")


def main():
    t0 = time.time()
    with sync_playwright() as p:
        br = p.chromium.launch(channel="msedge")
        for vw, fn in [((W, H), run), ((420, 860), run_narrow)]:
            pg = br.new_page(viewport={"width": vw[0], "height": vw[1]})
            pg.on("console", lambda m: ERRORS.append(f"{m.type}: {m.text}") if m.type == "error" else None)
            pg.on("pageerror", lambda e: ERRORS.append(f"pageerror: {e}"))
            fn(pg)
            pg.close()
        br.close()
    rec("CONSOLE", "콘솔 오류·페이지 오류 0", not ERRORS, "; ".join(ERRORS[:5]))
    n_ok = sum(r["ok"] for r in RESULTS)
    RES.mkdir(parents=True, exist_ok=True)
    out = {"schema": "gdtr-ui-tasks-1", "ranAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "seconds": round(time.time() - t0),
           "browser": "Microsoft Edge (Playwright channel=msedge)", "viewport": f"{W}×{H} · 좁은 화면 420×860",
           "kind": "자동화 과업 시나리오 — 실제 사용자 참여 평가가 아님", "pass": n_ok, "total": len(RESULTS), "results": RESULTS}
    (RES / "viewer_tasks.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["# 브라우저 과업 시나리오 결과", "", f"- 실행: {out['ranAt']} · {out['seconds']}초 · {out['browser']} · {out['viewport']}",
          f"- 종류: {out['kind']}", f"- **{n_ok}/{len(RESULTS)} PASS**", "",
          "| 과업 | 검사 | 결과 | 조작 수 | 시간(ms) | 비고 |", "|---|---|---|---|---|---|"]
    for r in RESULTS:
        md.append(f"| {r['task']} | {r['check']} | {'PASS' if r['ok'] else '**FAIL**'} | {'' if r['clicks'] is None else r['clicks']} | {'' if r['ms'] is None else r['ms']} | {str(r['detail']).replace('|', '/')} |")
    (RES / "viewer_tasks.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n{n_ok}/{len(RESULTS)} PASS · {time.time() - t0:.0f}s")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
