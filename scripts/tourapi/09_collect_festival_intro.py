"""축제(TourAPI 행사, contentTypeId 15)의 공식 기간을 받는다: KorService2 detailIntro2의 eventstartdate·eventenddate.

입력: data/festivals/gunsan_festivals.csv 의 content_id (이 CSV는 고치지 않는다: RDF 생성 입력이고, 기간은 ISS-01로 보류 중)
출력:
  data/raw/tourapi/festival_intro/<content_id>.json   응답 원본(키는 들어 있지 않다)
  data/festivals/festival_dates_tourapi.csv           id, content_id, name, start, end, eventplace, playtime, retrieved
키: 저장소 루트 .env 의 TOUR_API_KEY (출력하지 않는다)

실행: py -3 -I -X utf8 scripts/tourapi/09_collect_festival_intro.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENDPOINT = "https://apis.data.go.kr/B551011/KorService2/detailIntro2"
FEST_CSV = ROOT / "data" / "festivals" / "gunsan_festivals.csv"
RAW_DIR = ROOT / "data" / "raw" / "tourapi" / "festival_intro"
OUT_CSV = ROOT / "data" / "festivals" / "festival_dates_tourapi.csv"


def env_key(name: str) -> str:
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if k.strip() == name and v.strip():
                    return v.strip().strip("\"'")
    sys.exit(f".env에 {name}가 없다")


def iso(v: str) -> str:
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", (v or "").strip())
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""


def fetch(key: str, content_id: str) -> dict:
    q = urllib.parse.urlencode({"MobileOS": "ETC", "MobileApp": "JDT", "_type": "json",
                                "contentId": content_id, "contentTypeId": "15"})
    # 일반 인증키(Decoding)는 serviceKey에 그대로 넣고 나머지만 인코딩한다
    url = f"{ENDPOINT}?serviceKey={urllib.parse.quote(key, safe='')}&{q}"
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "JDT/1.0"})
    with urllib.request.urlopen(req, timeout=20) as res:
        body = res.read().decode("utf-8")
    try:
        return json.loads(body)
    except ValueError:
        # 키 미등록·트래픽 초과 등은 XML 오류로 온다(키는 응답에 없다)
        raise RuntimeError("JSON이 아닌 응답: " + re.sub(r"\s+", " ", body)[:200])


def main() -> None:
    key = env_key("TOUR_API_KEY")
    rows = list(csv.DictReader(FEST_CSV.open(encoding="utf-8-sig")))
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    out = []
    for r in rows:
        cid = r["content_id"]
        try:
            data = fetch(key, cid)
        except (urllib.error.URLError, RuntimeError, TimeoutError) as e:
            print(f"[실패] {r['name']}({cid}): {e}")
            continue
        (RAW_DIR / f"{cid}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        header = data.get("response", {}).get("header", {})
        items = (data.get("response", {}).get("body", {}).get("items") or {})
        item = items.get("item") if isinstance(items, dict) else None
        item = item[0] if isinstance(item, list) and item else item
        if header.get("resultCode") not in ("0000", "00") or not isinstance(item, dict):
            print(f"[응답 없음] {r['name']}({cid}): {header.get('resultCode')} {header.get('resultMsg')}")
            continue
        start, end = iso(item.get("eventstartdate", "")), iso(item.get("eventenddate", ""))
        print(f"{r['name']}: {start or '?'} ~ {end or '?'}")
        out.append({"id": r["id"], "content_id": cid, "name": r["name"], "start": start, "end": end,
                    "eventplace": (item.get("eventplace") or "").strip(), "playtime": (item.get("playtime") or "").strip(),
                    "retrieved": today})
    with OUT_CSV.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=["id", "content_id", "name", "start", "end", "eventplace", "playtime", "retrieved"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"[저장] {OUT_CSV.relative_to(ROOT)} ({len(out)}/{len(rows)}곳)")


if __name__ == "__main__":
    main()
