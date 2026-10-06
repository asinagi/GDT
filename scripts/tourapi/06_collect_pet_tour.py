"""
TourAPI KorService2/detailPetTour2 수집 스크립트

기존 군산 관광정보 115건의 contentid를 이용하여
반려동물 동반여행 상세정보를 수집한다.

실제 응답 필드:
  contentid, relaAcdntRiskMtr, acmpyTypeCd, relaPosesFclty,
  relaFrnshPrdlst, etcAcmpyInfo, relaPurcPrdlst, acmpyPsblCpam,
  relaRntlPrdlst, acmpyNeedMtr
"""

import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("TOUR_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "TOUR_API_KEY가 없습니다.\n"
        "D:\\JDT\\.env에 TOUR_API_KEY=키값 형식으로 추가하세요."
    )

BASE_URL = "https://apis.data.go.kr/B551011/KorService2"
ENDPOINT = "detailPetTour2"
URL = f"{BASE_URL}/{ENDPOINT}"

ALL_JSON = ROOT / "data" / "raw" / "tourapi" / "tourapi_gunsan_all.json"
OUT_DIR = ROOT / "data" / "raw" / "tourapi" / "pet"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_FILE = OUT_DIR / "pet_tour_gunsan_raw.json"

RETRY_DELAYS = [5, 15, 30]
REQUEST_INTERVAL = 0.3  # 초당 ~3건


def call_api(content_id: str) -> dict:
    """단일 contentid로 detailPetTour2 호출. dict 반환."""
    params = {
        "serviceKey": API_KEY,
        "MobileOS": "ETC",
        "MobileApp": "JDT",
        "_type": "json",
        "contentId": content_id,
    }

    last_err = None
    for attempt, delay in enumerate([0] + RETRY_DELAYS, start=1):
        if delay:
            time.sleep(delay)
        try:
            r = requests.get(URL, params=params, timeout=30)
            if r.status_code == 429:
                print(f"  429 rate limit (시도 {attempt}), {RETRY_DELAYS[attempt - 1]}초 대기...")
                last_err = "HTTP 429"
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last_err = str(e)
            if attempt <= len(RETRY_DELAYS):
                print(f"  오류 발생 (시도 {attempt}): {e}")
            continue

    raise RuntimeError(f"재시도 초과: {last_err}")


# ---- 기존 군산 contentid 목록 로드 ----
with open(ALL_JSON, encoding="utf-8") as f:
    all_data = json.load(f)

content_ids = [item["contentid"] for item in all_data["items"]]
print(f"대상 contentid 수: {len(content_ids)}")
print()

results = []
success = 0
available = 0
no_data = 0
failed = 0

for i, cid in enumerate(content_ids, start=1):
    time.sleep(REQUEST_INTERVAL)

    try:
        data = call_api(cid)
        header = data["response"]["header"]
        body = data["response"]["body"]

        if header["resultCode"] != "0000":
            status = "FAILED"
            item_data = None
            error_msg = f"{header['resultCode']}: {header['resultMsg']}"
            failed += 1
            print(f"[{i:3d}/{len(content_ids)}] {cid} FAILED - {error_msg}")
        else:
            success += 1
            raw_items = body.get("items", {})
            total = body.get("totalCount", 0)

            if total and raw_items and raw_items.get("item"):
                item_raw = raw_items["item"]
                if isinstance(item_raw, list):
                    item_data = item_raw[0]
                else:
                    item_data = item_raw
                status = "AVAILABLE"
                available += 1
                print(f"[{i:3d}/{len(content_ids)}] {cid} AVAILABLE")
            else:
                status = "NO_DATA"
                item_data = None
                no_data += 1

        results.append({
            "contentid": cid,
            "status": status,
            "raw": item_data,
            "error": error_msg if status == "FAILED" else None,
        })

    except Exception as e:
        failed += 1
        print(f"[{i:3d}/{len(content_ids)}] {cid} FAILED - {e}")
        results.append({
            "contentid": cid,
            "status": "FAILED",
            "raw": None,
            "error": str(e),
        })

# ---- 저장 ----
output = {
    "source": "Korea Tourism Organization TourAPI",
    "service": "KorService2",
    "endpoint": ENDPOINT,
    "area": "gunsan",
    "requested_count": len(content_ids),
    "success_count": success,
    "available_count": available,
    "no_data_count": no_data,
    "failed_count": failed,
    "items": results,
}

with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print()
print("=== 수집 완료 ===")
print(f"대상 건수  : {len(content_ids)}")
print(f"요청 성공  : {success}")
print(f"AVAILABLE  : {available}")
print(f"NO_DATA    : {no_data}")
print(f"FAILED     : {failed}")
print(f"저장 위치  : {OUT_FILE}")
