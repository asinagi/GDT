"""
TourAPI detailPetTour2 전국 수집 스크립트 (checkpoint/resume)

구조:
  전국 TourAPI 목록 49,613건의 contentid를 읽어,
  각각 detailPetTour2를 호출한다.
  응답에 데이터가 있는 것만 AVAILABLE로 기록한다.

API 제한:
  개발 계정 1,000회/일 → 실행당 최대 QUOTA_PER_RUN=980건
  전체 완료까지 약 51일 (49,613 / 980)

실행 방법:
  py scripts/acquisition/collect_pet_nationwide.py

  매일 1회 실행. 이미 처리한 contentid는 cache에서 건너뜀.

출력:
  data/raw/tourapi/pet/nationwide/
    pet_cache.json        # checkpoint: {contentid: "available"|"no_data"|"error: ..."}
    {contentid}.json      # AVAILABLE인 항목의 원본 응답
    pet_manifest.json     # 수집 현황 요약
"""

import json
import os
import time
import urllib.parse
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

_raw_key = os.getenv("TOUR_API_KEY", "")
API_KEY = urllib.parse.unquote(_raw_key) if "%2" in _raw_key else _raw_key

if not API_KEY:
    raise RuntimeError("TOUR_API_KEY가 .env에 없습니다.")

BASE_URL = "https://apis.data.go.kr/B551011/KorService2"

TOURAPI_ALL = ROOT / "data" / "raw" / "tourapi" / "tourapi_all.json"
OUT_DIR = ROOT / "data" / "raw" / "tourapi" / "pet" / "nationwide"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CACHE_FILE = OUT_DIR / "pet_cache.json"
MANIFEST_FILE = OUT_DIR / "pet_manifest.json"

QUOTA_PER_RUN = 980
BACKOFF_DELAYS = [5, 15, 30]


def api_get(content_id: str) -> dict:
    params = {
        "serviceKey": API_KEY,
        "MobileOS": "ETC",
        "MobileApp": "JDT",
        "_type": "json",
        "contentId": content_id,
    }
    url = f"{BASE_URL}/detailPetTour2"

    for attempt, delay in enumerate([0] + BACKOFF_DELAYS, start=1):
        if delay:
            time.sleep(delay)
        try:
            r = requests.get(url, params=params, timeout=30)
            if r.status_code == 429:
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if attempt > len(BACKOFF_DELAYS):
                err = str(e)
                # API 키 마스킹
                if API_KEY and API_KEY in err:
                    err = err.replace(API_KEY, "***")
                encoded = urllib.parse.quote(API_KEY, safe="")
                if encoded and encoded in err:
                    err = err.replace(encoded, "***")
                raise RuntimeError(err) from None

    raise RuntimeError("재시도 초과")


def load_cache() -> dict:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict) -> None:
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


# 전국 contentid 로드
if not TOURAPI_ALL.exists():
    raise FileNotFoundError(f"전국 TourAPI 원본이 없습니다: {TOURAPI_ALL}")

all_data = json.loads(TOURAPI_ALL.read_text(encoding="utf-8"))
all_ids = [item["contentid"] for item in all_data["items"]]

print(f"전국 contentid 수: {len(all_ids)}")

cache = load_cache()
pending = [cid for cid in all_ids if cid not in cache]

print(f"이미 처리됨: {len(cache)}건  (available={sum(1 for v in cache.values() if v=='available')})")
print(f"이번 실행 대상: {min(len(pending), QUOTA_PER_RUN)}건")
print(f"남은 미처리: {len(pending)}건")

if not pending:
    print("전체 수집 완료!")
else:
    fetched = available = no_data = errors = 0

    for i, cid in enumerate(pending[:QUOTA_PER_RUN]):
        try:
            data = api_get(cid)
            header = data["response"]["header"]
            body = data["response"]["body"]

            if header["resultCode"] != "0000":
                cache[cid] = f"error: {header['resultCode']} {header['resultMsg'][:50]}"
                errors += 1
            else:
                raw_items = body.get("items", {})
                total_count = body.get("totalCount", 0)

                if total_count and raw_items and raw_items.get("item"):
                    item_raw = raw_items["item"]
                    if isinstance(item_raw, list):
                        item_raw = item_raw[0]
                    detail_path = OUT_DIR / f"{cid}.json"
                    detail_path.write_text(
                        json.dumps(item_raw, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    cache[cid] = "available"
                    available += 1
                else:
                    cache[cid] = "no_data"
                    no_data += 1
                fetched += 1

        except Exception as e:
            cache[cid] = f"error: {str(e)[:80]}"
            errors += 1

        if (i + 1) % 100 == 0:
            save_cache(cache)
            print(
                f"  [{i+1}/{min(len(pending), QUOTA_PER_RUN)}] "
                f"available={available} no_data={no_data} errors={errors}"
            )

        time.sleep(0.1)

    save_cache(cache)
    print(f"\n이번 실행 완료: available={available} no_data={no_data} errors={errors}")
    remaining = len(all_ids) - len(cache)
    print(f"전체 잔여: {remaining}건")
    if remaining > 0:
        print(f"→ 다시 실행하면 이어서 수집합니다.")
    else:
        print("→ 전체 수집 완료!")

# 매니페스트
cache_now = load_cache()
avail_count = sum(1 for v in cache_now.values() if v == "available")
no_data_count = sum(1 for v in cache_now.values() if v == "no_data")
error_count = sum(1 for v in cache_now.values() if str(v).startswith("error"))

manifest = {
    "source": "KorService2 detailPetTour2",
    "scope": "전국 (전국 TourAPI contentid 전체 대상)",
    "total_tourapi_ids": len(all_ids),
    "cache_total": len(cache_now),
    "available": avail_count,
    "no_data": no_data_count,
    "errors": error_count,
    "pending": len(all_ids) - len(cache_now),
    "quota_per_run": QUOTA_PER_RUN,
    "estimated_days_remaining": max(0, (len(all_ids) - len(cache_now)) // QUOTA_PER_RUN),
}

MANIFEST_FILE.write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("\n=== 수집 현황 ===")
for k, v in manifest.items():
    print(f"  {k}: {v}")
print(f"\n매니페스트: {MANIFEST_FILE}")
