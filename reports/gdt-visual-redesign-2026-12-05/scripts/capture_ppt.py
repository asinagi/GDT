"""발표용 이미지를 viewer/index.html?ppt=1 에서 캡처해 ppt_images/ 에 저장한다.

- Edge(Playwright channel="msedge"), 1920x1080 화면, device_scale_factor=2 → 3840x2160 PNG
- 각 화면은 window.__ready[화면] 이 true(모든 지도 idle)가 된 뒤 찍는다.
- 06_before_after 는 12-04 뷰어의 기존 캡처와 새 화면을 나란히 붙인 합성 이미지다(임시 HTML, 저장 안 함).
- 결과 기록: checks/ppt_capture.json (파일 크기·해시·제목 문장·콘솔 오류)

실행: py -3.12 -X utf8 scripts/capture_ppt.py   (배경 지도에 인터넷 필요)
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer" / "index.html"
OUT = ROOT / "ppt_images"
CHECKS = ROOT / "checks"
OLD_SHOT = ROOT.parent / "gdt-visualization-redesign-2026-12-04" / "screenshots" / "after" / "02_B_default.png"

SHOTS = [
    ("01_overview_map.png", "A"),
    ("02_place_context_map.png", "B/2605927"),  # 초원사진관
    ("02b_place_context_identity.png", "B/1827859"),  # 복성루(동일 장소 후보가 있는 예)
    ("03_accessibility_gap.png", "C/all"),
    ("04_match_candidate_compare.png", "D"),  # 기본 쌍 = 복성루
    ("05_summary_infographic.png", "S"),
]
BEFORE_AFTER = ("06_before_after.png", "B/2568281")  # 갈비스토리: 12-04 캡처와 같은 장소

W, H, DPR = 1920, 1080, 2


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def shoot(browser, view: str, dest: Path, log: list) -> dict:
    page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=DPR)
    errs: list[str] = []
    page.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.goto(VIEWER.as_uri() + "?ppt=1#" + view)
    key = view.split("/")[0]
    page.wait_for_function(f"window.__ready && window.__ready['{key}'] === true", timeout=90000)
    page.wait_for_timeout(1200)  # 타일 페이드·글꼴 안정화
    basemap_off = page.evaluate("() => !!document.querySelector('.view.on .basemap-off.show')")
    h1 = page.evaluate("() => (document.querySelector('.view.on h1') || {}).innerText || ''")
    overflow = page.evaluate(
        "() => [...document.querySelectorAll('.view.on .rail, .view.on .card, .view.on h1')]"
        ".filter(e => e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2)"
        ".map(e => (e.id || e.className))"
    )
    page.screenshot(path=str(dest))
    page.close()
    rec = {"view": view, "h1": h1, "basemap_loaded": not basemap_off, "overflow": overflow, "console_errors": errs}
    log.append(rec)
    return rec


BA_HTML = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{font-family:"Malgun Gothic","맑은 고딕",sans-serif;background:#f6f6f4;color:#191919;padding:30px 34px 18px;display:flex;flex-direction:column;gap:18px}
.q{font-size:17px;color:#5f5f5f}.q b{background:#191919;color:#fff;font-size:14px;padding:2px 8px;border-radius:6px;margin-right:8px}
h1{font-size:40px;margin:8px 0 0;letter-spacing:-.5px}h1 em{font-style:normal;color:#1757ac}
.row{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:center}
.col{display:flex;flex-direction:column;gap:14px;min-height:0}
.tag{font-size:21px;font-weight:700}.tag span{display:inline-block;padding:3px 10px;border-radius:999px;margin-right:8px;font-size:15px}
.before .tag span{background:#e7e7e7;color:#5f5f5f}.after .tag span{background:#1757ac;color:#fff}
.img{background:#fff;border:1px solid #e7e7e7;border-radius:12px;padding:8px;box-shadow:0 2px 8px rgba(0,0,0,.06)}
.img img{display:block;width:100%;height:auto;border-radius:6px}
ul{margin:4px 0 0;padding-left:26px;font-size:23px;line-height:1.6}
.before li{color:#5f5f5f}
.foot{font-size:15px;color:#8a8a8a}
</style></head><body>
<div><div class="q"><b>바뀐 점</b>같은 장소(갈비스토리), 같은 데이터</div>
<h1>관계 도식에서 <em>지도</em>로 — 무엇이 어디에, 얼마나 확실한지 한 화면에</h1></div>
<div class="row">
 <div class="col before"><div class="tag"><span>이전</span>12-04 검증 뷰어 · 관계 도식</div>
  <div class="img"><img src="__OLD__" alt="이전 화면"></div>
  <ul><li>노드·관계 이름(hasSourceRecord 등)이 화면을 채운다</li><li>거리·위치는 글자(149.9 m · 나운4)로만 읽힌다</li></ul></div>
 <div class="col after"><div class="tag"><span>지금</span>12-05 지도 뷰어 · 주변 연결</div>
  <div class="img"><img src="__NEW__" alt="지금 화면"></div>
  <ul><li>300 m 범위·주차 후보·식음료가 실제 자리에 놓인다</li><li>확실성은 선 모양으로: 실선 확정 · 점선 근접 후보 · 파선 동일 장소 후보</li></ul></div>
</div>
<div class="foot">두 화면 모두 2026-12-05 재생성 그래프(트리플 480,811)를 쓴다 · RDF·JSON-LD 세부는 검증 화면(12-04 뷰어)에 그대로 남아 있다 · 배경 지도 © OpenMapTiles © OpenStreetMap 기여자</div>
</body></html>"""


def main() -> int:
    OUT.mkdir(exist_ok=True)
    CHECKS.mkdir(exist_ok=True)
    if not OLD_SHOT.exists():
        print("이전 화면 캡처가 없습니다:", OLD_SHOT.name)
        return 1
    log: list[dict] = []
    files: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        for name, view in SHOTS:
            dest = OUT / name
            rec = shoot(browser, view, dest, log)
            rec["file"] = rel(dest)
            print(f"{name:34s} {view:12s} 지도={'O' if rec['basemap_loaded'] else 'X'} 넘침={rec['overflow']} 오류={len(rec['console_errors'])}")

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            new_png = tmp / "after.png"
            rec = shoot(browser, BEFORE_AFTER[1], new_png, log)
            rec["file"] = rel(OUT / BEFORE_AFTER[0]) + " (오른쪽 칸)"
            html = BA_HTML.replace("__OLD__", OLD_SHOT.as_uri()).replace("__NEW__", new_png.as_uri())
            page_html = tmp / "before_after.html"
            page_html.write_text(html, encoding="utf-8")
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=DPR)
            page.goto(page_html.as_uri())
            page.wait_for_load_state("load")
            page.wait_for_timeout(500)
            page.screenshot(path=str(OUT / BEFORE_AFTER[0]))
            page.close()
            print(f"{BEFORE_AFTER[0]:34s} 이전 캡처 + {BEFORE_AFTER[1]}")
        browser.close()

    for name in [s[0] for s in SHOTS] + [BEFORE_AFTER[0]]:
        p = OUT / name
        from struct import unpack
        with p.open("rb") as fh:
            head = fh.read(24)
        w, h = unpack(">II", head[16:24])
        files.append({"file": rel(p), "width": w, "height": h, "bytes": p.stat().st_size, "sha256": sha(p)})

    bad = [r for r in log if r["console_errors"] or r["overflow"] or not r["basemap_loaded"]]
    result = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "viewport": f"{W}x{H} @ {DPR}x",
        "browser": "Microsoft Edge (Playwright channel msedge)",
        "files": files,
        "screens": log,
        "before_source": OLD_SHOT.relative_to(ROOT.parent).as_posix(),
        "status": "PASS" if not bad else "FAIL",
    }
    (CHECKS / "ppt_capture.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("상태:", result["status"], "· 파일", len(files))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
