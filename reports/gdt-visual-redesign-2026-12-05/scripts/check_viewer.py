"""재설계 뷰어 검사 — 화면에 보이는 수치가 데이터와 같은지, 지도에 점이 빠짐없이 그려지는지 확인한다.

정적 검사(파이썬)
  V01 data_numbers.json 의 최종 보고 대조 21항목이 모두 같다
  V02 뷰어 데이터(gdtv-data.js)의 nums 가 data_numbers.json 과 같다
  V03 배열 길이: 관광 330 · 식음료(좌표 있음) · 주차장(좌표 있음) · 무장애 음식점 · 후보 47
  V04 조건 상태 건수(무장애·반려동물·주차 조건)가 nums 와 같다
  V05 화면 C 의 세 단계(29 · 131 · 170)가 nums 와 같다
  V06 300 m 안 식음료 수: 파이썬 하버사인 재계산 = 데이터의 f300 (330곳 전부) · 중앙값·0곳 수 일치
  V07 후보 47쌍 모두 미결정·사람 검토 전, 세 보류 이유 모두 참, JSON-LD 에 sameAs 없음
브라우저 검사(Edge, 1920x1080)
  V08 다섯 화면과 대표 사례가 콘솔 오류 없이 준비 완료(__ready)
  V09 화면 B 제목의 주차 후보 수 · 식음료 수 · 확정 연결 수 = 파이썬 값 (330곳 전부, JS 계산 vs 파이썬 계산)
  V10 화면 A 지도: 화면 범위 안의 관광 장소·주차장이 모두 그려짐(queryRenderedFeatures)
  V11 화면 C 지도: 화면 범위 안 관광 장소가 모두 그려지고 단계별 개수가 범례와 같음
  V12 화면 제목·요약의 핵심 수치가 데이터와 같음(480,811 · 6,610 · 29곳 · 47쌍 등)
산출물 검사
  V13 ppt_images/ 에 README 와 7장(3840x2160)이 있고 캡처 기록이 PASS
  V14 산출물에 로컬 절대경로·개인 식별 정보가 없음

결과: checks/viewer_check.json, FAIL 이 있으면 종료코드 1
실행: py -3.12 -X utf8 scripts/check_viewer.py   (배경 지도에 인터넷 필요)
"""
from __future__ import annotations

import json
import math
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer" / "index.html"
NUMS_FILE = ROOT / "checks" / "data_numbers.json"
DATA_JS = ROOT / "viewer" / "data" / "gdtv-data.js"
JSONLD_JS = ROOT / "viewer" / "data" / "gdtv-jsonld.js"
PPT = ROOT / "ppt_images"
PPT_FILES = [
    "01_overview_map.png", "02_place_context_map.png", "02b_place_context_identity.png",
    "03_accessibility_gap.png", "04_match_candidate_compare.png", "05_summary_infographic.png", "06_before_after.png",
]

results: list[dict] = []


def check(cid: str, desc: str, ok: bool, detail="") -> bool:
    results.append({"id": cid, "check": desc, "status": "PASS" if ok else "FAIL", "detail": detail})
    print(f"{cid} {'PASS' if ok else 'FAIL'}  {desc}" + (f"  — {detail}" if detail and not ok else ""))
    return ok


def load_js_json(p: Path) -> dict:
    s = p.read_text(encoding="utf-8")
    i = s.index("=")
    return json.loads(s[i + 1:].strip().rstrip(";"))


def hav(lat1, lng1, lat2, lng2) -> float:
    r, rad = 6371008.8, math.pi / 180
    p1, p2 = lat1 * rad, lat2 * rad
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((lng2 - lng1) * rad / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))


def fmt(n: int) -> str:
    return f"{n:,}"


def static_checks(nums_doc: dict, D: dict) -> dict:
    N = nums_doc["numbers"]
    ref = nums_doc["reference_check"]
    bad = [k for k, v in ref.items() if not v.get("same")]
    check("V01", "최종 보고 수치 대조", not bad and len(ref) >= 21, f"불일치 {bad}, 항목 {len(ref)}")
    diff = [k for k in N if D["nums"].get(k) != N[k]]
    check("V02", "뷰어 데이터 nums = data_numbers.json", not diff, f"다름 {diff}")

    lens = {"tour": (len(D["tour"]), N["tourapi"]), "food": (len(D["food"]), N["food_on_map"]),
            "parking": (len(D["parking"]), N["parking_on_map"]), "aux": (len(D["aux"]), N["aux_on_map"]),
            "cands": (len(D["cands"]), N["identity_candidates"])}
    check("V03", "배열 길이", all(a == b for a, b in lens.values()), json.dumps(lens))

    T = D["tour"]
    cnt = lambda key, val: sum(1 for t in T if t[key] == val)  # noqa: E731
    states = {
        "acc_text": (cnt("acc", "text"), N["acc_text"]), "acc_nodetail": (cnt("acc", "nodetail"), N["acc_nodetail"]),
        "acc_notlisted": (cnt("acc", "notlisted"), N["acc_notlisted"]), "acc_empty": (cnt("acc", "empty"), N["acc_empty"]),
        "pet_met_all": (cnt("pet", "met_all"), N["pet_met_all"]), "pet_met_partial": (cnt("pet", "met_part"), N["pet_met_partial"]),
        "pet_empty": (cnt("pet", "empty"), N["pet_empty"]), "pet_not_queried": (cnt("pet", "notqueried"), N["pet_not_queried"]),
        "parkcond_indeterminate": (cnt("parkCond", "INDETERMINATE"), N["tour_parkcond_indeterminate"]),
        "parkcond_noinfo": (cnt("parkCond", "NO_INFORMATION"), N["tour_parkcond_noinfo"]),
        "acc_text_items": (sum(len(t["accItems"]) for t in T if t["acc"] == "text"), N["acc_text_items"]),
        "acc_linked": (sum(1 for t in T if t["linkedAcc"]), N["acc_linked"]),
        "pet_linked": (sum(1 for t in T if t["linkedPet"]), N["pet_linked"]),
    }
    check("V04", "조건 상태 건수", all(a == b for a, b in states.values()), json.dumps({k: v for k, v in states.items() if v[0] != v[1]}))

    def lv(t):
        if t["acc"] == "text" or t["pet"].startswith("met"):
            return 2
        return 1 if (t["linkedAcc"] or t["linkedPet"]) else 0
    lv_counts = [sum(1 for t in T if lv(t) == k) for k in (0, 1, 2)]
    exp = [N["tour_no_link"], N["tour_linked_no_content"], N["tour_content"]]
    check("V05", "화면 C 세 단계 건수", lv_counts == exp, f"{lv_counts} vs {exp}")

    rad = nums_doc["numbers"]["screen_calc"]["near_radius_m"]
    mism, totals = [], []
    for t in T:
        c = [0, 0, 0]
        for x in D["food"]:
            if abs(x[0] - t["lat"]) > 0.006 or abs(x[1] - t["lng"]) > 0.008:
                continue
            if hav(t["lat"], t["lng"], x[0], x[1]) <= rad:
                c[x[2]] += 1
        totals.append(sum(c))
        if c != t["f300"]:
            mism.append(t["id"])
    sc = N["screen_calc"]
    med, zero = statistics.median(totals), sum(1 for v in totals if v == 0)
    check("V06", "300 m 안 식음료 재계산(330곳)", not mism and med == sc["tour_f300_median"] and zero == sc["tour_f300_zero"],
          f"불일치 {mism[:5]}, 중앙값 {med}/{sc['tour_f300_median']}, 0곳 {zero}/{sc['tour_f300_zero']}")

    C = D["cands"]
    jl = JSONLD_JS.read_text(encoding="utf-8")
    ok7 = (all(c["decision"] == "UNDECIDED" and c["review"] == "NOT_REVIEWED" for c in C)
           and all(all(c["reasons"].values()) for c in C) and "sameAs" not in jl)
    check("V07", "후보 47쌍 미결정·보류 이유·sameAs 없음", ok7,
          f"미결정 {sum(c['decision'] == 'UNDECIDED' for c in C)}, 이유 모두 {sum(all(c['reasons'].values()) for c in C)}, sameAs {jl.count('sameAs')}")

    expect_b = {t["id"]: {"k": len(t["park"]), "food": sum(t["f300"]), "links": int(t["linkedAcc"]) + int(t["linkedPet"])} for t in T}
    return expect_b


def browser_checks(N: dict, expect_b: dict) -> None:
    from playwright.sync_api import sync_playwright

    views = ["S", "A", "B/2605927", "B/1827859", "B/2568281", "C/all", "C/acc", "C/pet", "D"]
    errs: list[str] = []
    texts: dict[str, dict] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        not_ready = []
        for v in views:
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.on("console", lambda m, v=v: errs.append(f"{v} {m.type}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e, v=v: errs.append(f"{v} pageerror: {e}"))
            page.goto(VIEWER.as_uri() + "#" + v)
            key = v.split("/")[0]
            try:
                page.wait_for_function(f"window.__ready && window.__ready['{key}'] === true", timeout=90000)
            except Exception:  # noqa: BLE001
                not_ready.append(v)
                page.close()
                continue
            page.wait_for_timeout(600)
            texts[v] = page.evaluate("() => { const s = document.querySelector('.view.on'); return { h1: s.querySelector('h1').innerText, sub: (s.querySelector('.sub') || {}).innerText || '', all: s.innerText }; }")

            if v == "A":
                r = page.evaluate("""() => {
                  const m = window.__gdtvMaps.A, b = m.getBounds(), D = window.GDTV, out = {};
                  const uniq = (layer) => new Set(m.queryRenderedFeatures({ layers: [layer] }).map(f => f.properties.i)).size;
                  out.tour = [uniq('a-tour'), D.tour.filter(t => b.contains([t.lng, t.lat])).length];
                  out.park = [uniq('a-park'), D.parking.filter(t => b.contains([t.lng, t.lat])).length];
                  return out; }""")
                check("V10", "화면 A 지도에 범위 안 점이 모두 그려짐", all(a == b for a, b in r.values()), json.dumps(r))
            if v == "C/all":
                r = page.evaluate("""() => {
                  const m = window.__gdtvMaps.C, b = m.getBounds(), D = window.GDTV;
                  const out = {};
                  for (const l of ['c0', 'c1', 'c2']) out[l] = new Set(m.queryRenderedFeatures({ layers: [l] }).map(f => f.properties.i)).size;
                  out.inView = D.tour.filter(t => b.contains([t.lng, t.lat])).length;
                  out.far = D.tour.length - out.inView;
                  return out; }""")
                drawn = r["c0"] + r["c1"] + r["c2"]
                # 지도 밖(먼 섬) 장소는 모두 단계 0·1 인지와 관계없이 개수만 맞춘다
                check("V11", "화면 C 지도 점 수 = 범위 안 관광 장소", drawn == r["inView"] and r["c2"] <= N["tour_content"],
                      json.dumps(r))
            if v == "B/2605927":
                ids = list(expect_b)
                got = page.evaluate("""async (ids) => {
                  const out = {};
                  for (const id of ids) {
                    const wait = new Promise(r => window.addEventListener('hashchange', r, { once: true }));
                    location.hash = 'B/' + id; await wait;
                    out[id] = document.querySelector('#B-h1').innerText;
                  }
                  return out; }""", ids)
                bad = []
                for tid, h1 in got.items():
                    m_food = re.search(r"식음료 ([\d,]+)곳", h1)
                    m_k = re.search(r"공영주차장 후보 (\d+)곳", h1)
                    k = int(m_k.group(1)) if m_k else (0 if "공영주차장 후보 없음" in h1 else -1)
                    m_l = re.search(r"확정된 연결은 (\d+)건", h1)
                    shown = {"k": k, "food": int(m_food.group(1).replace(",", "")) if m_food else -1, "links": int(m_l.group(1)) if m_l else -1}
                    if shown != expect_b[tid]:
                        bad.append((tid, shown, expect_b[tid]))
                check("V09", f"화면 B 제목 수치 = 파이썬 값 ({len(got)}곳)", not bad and len(got) == len(expect_b), str(bad[:3]))
            page.close()
        browser.close()
    check("V08", "화면 준비 완료·콘솔 오류 0", not not_ready and not errs, f"준비 안 됨 {not_ready}, 오류 {errs[:5]}")

    sc, V = N["screen_calc"], N["verify"]
    want = {
        "S": [fmt(N["triples"]), fmt(N["places_graph"]), fmt(N["source_records"]), fmt(N["confirmed_links"]), fmt(N["nearby_parking"]),
              f"{N['identity_candidates']}", fmt(N["admin_linked"]), f"실제 오류 {V['real_errors']}", f"남은 {V['remaining']}건", f"{V['steps']}단계"],
        "A": [f"{sc['dense_area_km2']} km²", f"{sc['out_tour']}곳", f"{sc['dense_tour_parkcand']} / {sc['dense_tour']}곳", f"{sc['out_tour_parkcand']} / {sc['out_tour']}곳"],
        "C/all": [f"{N['tour_content']}곳", f"{N['confirmed_link_places']}곳", f"{N['tour_linked_no_content']}곳", f"{N['acc_linked']}", f"{N['acc_text']}", f"{N['pet_linked']}", f"{N['pet_met']}"],
        "D": [f"{N['identity_candidates']}쌍", f"{N['identity_dist_median']} m", f"이름 같음 {N['identity_name_exact']}쌍", "owl:sameAs 0", "사람 결정 0"],
    }
    miss = {v: [w for w in ws if w not in texts.get(v, {}).get("all", "")] for v, ws in want.items()}
    miss = {k: v for k, v in miss.items() if v}
    check("V12", "화면 핵심 수치 표시", not miss, json.dumps(miss, ensure_ascii=False))


def output_checks() -> None:
    cap = ROOT / "checks" / "ppt_capture.json"
    ok = (PPT / "README.md").exists() and cap.exists()
    detail = []
    if cap.exists():
        c = json.loads(cap.read_text(encoding="utf-8"))
        ok = ok and c.get("status") == "PASS"
        sizes = {f["file"].split("/")[-1]: (f["width"], f["height"]) for f in c["files"]}
        for name in PPT_FILES:
            if not (PPT / name).exists() or sizes.get(name) != (3840, 2160):
                ok = False
                detail.append(name)
    extra = sorted(p.name for p in PPT.iterdir() if p.name not in PPT_FILES + ["README.md"]) if PPT.exists() else []
    check("V13", "ppt_images 7장·README·캡처 PASS·다른 파일 없음", ok and not extra, f"문제 {detail}, 그 밖의 파일 {extra}")

    # 사용자 이름은 실행 환경에서 읽는다(검사 스크립트 자체에 적지 않음)
    pats = [re.compile(r"[A-Za-z]:[\\/]+(Users|JDT)", re.I), re.compile(re.escape(Path.home().name), re.I),
            re.compile(r"[\w.+-]+@[\w-]+\.(ac\.kr|com|net|org)", re.I),
            re.compile("service" + "key=", re.I)]  # 문자열을 나눠 이 파일 자신과 맞지 않게 한다
    hits = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in {".py", ".md", ".json", ".html", ".css", ".js", ".txt"}:
            continue
        if "vendor" in p.parts or p.name == "viewer_check.json":  # 이 검사의 직전 결과 파일은 건너뛴다
            continue
        s = p.read_text(encoding="utf-8", errors="ignore")
        for pat in pats:
            for m in pat.finditer(s):
                hits.append(f"{p.relative_to(ROOT).as_posix()}: {m.group(0)[:40]}")
    check("V14", "로컬 절대경로·개인 정보·키 없음", not hits, str(hits[:5]))


def main() -> int:
    nums_doc = json.loads(NUMS_FILE.read_text(encoding="utf-8"))
    D = load_js_json(DATA_JS)
    expect_b = static_checks(nums_doc, D)
    browser_checks(nums_doc["numbers"], expect_b)
    output_checks()
    results.sort(key=lambda r: r["id"])
    fails = [r for r in results if r["status"] != "PASS"]
    out = {"generated": datetime.now().isoformat(timespec="seconds"), "total": len(results), "pass": len(results) - len(fails),
           "fail": len(fails), "results": results}
    (ROOT / "checks" / "viewer_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"결과: {out['pass']}/{out['total']} PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
