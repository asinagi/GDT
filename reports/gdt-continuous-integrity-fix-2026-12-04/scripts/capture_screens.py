"""2차 수정 뒤 화면 캡처(실제 Edge). 12-04 뷰어(1366·420px)와 12-03 화면을 찍는다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/capture_screens.py
출력: screenshots/after/*.png · checks/capture_screens.json (화면에 보이는 트리플 수, 콘솔 오류)
"""
import json
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
SHOTS = OUT / "screenshots" / "after"
V4 = (ROOT / "reports/gdt-visualization-redesign-2026-12-04/viewer/index.html").as_uri()
V3 = (ROOT / "docs/data_design/GDT_매핑_보기.html").as_uri()


def ready(pg):
    pg.wait_for_function("() => document.querySelector('#insight') && !/불러오는 중/.test(document.querySelector('#insight').textContent)")
    pg.wait_for_timeout(300)


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    res, errors = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        for tag, w, h in (("desktop1366", 1366, 768), ("narrow420", 420, 900)):
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(V4)
            ready(pg)
            body = pg.locator("body").inner_text()
            m = re.search(r"트리플\s*([\d,]+)", body)
            pg.screenshot(path=str(SHOTS / f"{tag}_A_scope_chip.png"))
            res.append({"view": "12-04 뷰어 " + tag, "triples_shown": m.group(1) if m else "", "overflow_x": pg.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")})
            pg.fill("#q", "경암동 철길마을")
            pg.wait_for_timeout(600)
            first = pg.locator("#q-list li[data-id]").first
            if first.count():
                first.click()
                pg.wait_for_timeout(800)
            pg.screenshot(path=str(SHOTS / f"{tag}_B_pet_met_place.png"))
            res.append({"view": "12-04 뷰어 장소 화면 " + tag, "insight": pg.locator("#insight").inner_text()[:160]})
            pg.close()
        pg = b.new_page(viewport={"width": 1366, "height": 768})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(V3)
        pg.wait_for_timeout(2500)
        body = pg.locator("body").inner_text()
        m = re.search(r"([\d,]{7,})\s*트리플|트리플\s*([\d,]{7,})", body)
        pg.screenshot(path=str(SHOTS / "desktop1366_1203_viewer.png"))
        res.append({"view": "12-03 화면", "triples_shown": (m.group(1) or m.group(2)) if m else ""})
        b.close()
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "browser": "Microsoft Edge(Playwright channel msedge)", "views": res, "console_errors": errors}
    (OUT / "checks/capture_screens.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc, ensure_ascii=False, indent=1))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
