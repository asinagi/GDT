"""
KorWithService2 필드명 탐색.
areaBasedList2 + detailWithTour2 + detailCommon2 의 응답 필드만 출력.
데이터 값은 출력하지 않음.
"""

import os
import urllib.parse
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

_raw_key = os.getenv("ACCESSIBLE_TOUR_API_KEY", "")
API_KEY = urllib.parse.unquote(_raw_key)   # 이중 인코딩 방지

if not API_KEY:
    raise RuntimeError("ACCESSIBLE_TOUR_API_KEY가 .env에 없습니다.")

BASE = "https://apis.data.go.kr/B551011/KorWithService2"

COMMON = {
    "serviceKey": API_KEY,
    "MobileOS": "ETC",
    "MobileApp": "JDT",
    "_type": "json",
}


def get_fields(name, endpoint, extra=None, rows=3):
    params = {**COMMON, "numOfRows": rows, "pageNo": 1}
    if extra:
        params.update(extra)

    url = f"{BASE}/{endpoint}"
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()

    header = data["response"]["header"]
    if header["resultCode"] != "0000":
        print(f"\n[{name}] ERROR: {header}")
        return None, None

    body = data["response"]["body"]
    total = body.get("totalCount")
    print(f"\n{'='*55}")
    print(f"Endpoint: {name}")
    print(f"totalCount: {total}")

    items = body.get("items", {})
    if not items:
        print("items: 비어 있음")
        return total, None

    item_list = items.get("item", [])
    if isinstance(item_list, dict):
        item_list = [item_list]

    if not item_list:
        print("item: 0건")
        return total, []

    print(f"반환 건수: {len(item_list)}")
    print("필드명:")
    first = item_list[0]
    for key in sorted(first.keys()):
        val = first[key]
        is_empty = val == "" or val is None
        marker = " ← (비어 있음)" if is_empty else ""
        print(f"  {key}{marker}")

    return total, first


# 1. areaBasedList2 — 전체 목록
total, first_item = get_fields("areaBasedList2 (전국 목록)", "areaBasedList2")

# 2. 첫 번째 contentid로 detailWithTour2
if first_item:
    cid = first_item.get("contentid", "")
    ctid = first_item.get("contenttypeid", "")
    print(f"\n→ 샘플 contentid 확보 (값 비공개)")

    get_fields(
        "detailWithTour2 (무장애 상세)",
        "detailWithTour2",
        extra={"contentId": cid},
    )

    get_fields(
        "detailCommon2 (공통 상세)",
        "detailCommon2",
        extra={
            "contentId": cid,
            "contentTypeId": ctid,
            "defaultYN": "Y",
            "firstImageYN": "Y",
            "areacodeYN": "Y",
            "addrinfoYN": "Y",
            "mapinfoYN": "Y",
            "overviewYN": "Y",
        },
    )

print("\n\n탐색 완료")
