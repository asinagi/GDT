"""
한국관광공사 무장애 여행 정보 (KorWithService2) 수집 스크립트.

Phase 1: areaBasedList2 전국 목록 수집 (~10 API calls)
Phase 2: detailWithTour2 무장애 상세 수집 — 군산시(areacode=37, sigungucode=2) 항목만

군산시 항목: 26건 → 1회 실행으로 완료
"""

import json
import math
import os
import time
import urllib.parse
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

_raw_key = os.getenv("ACCESSIBLE_TOUR_API_KEY", "")
API_KEY = urllib.parse.unquote(_raw_key)

if not API_KEY:
    raise RuntimeError("ACCESSIBLE_TOUR_API_KEY가 .env에 없습니다.")

BASE_URL = "https://apis.data.go.kr/B551011/KorWithService2"

RAW_DIR = ROOT / "data" / "raw" / "accessibility"
PAGES_DIR = RAW_DIR / "pages"
DETAILS_DIR = RAW_DIR / "details"
RAW_DIR.mkdir(parents=True, exist_ok=True)
PAGES_DIR.mkdir(parents=True, exist_ok=True)
DETAILS_DIR.mkdir(parents=True, exist_ok=True)

LIST_FILE = RAW_DIR / "accessibility_list.json"
MANIFEST_FILE = RAW_DIR / "accessibility_manifest.json"
DETAIL_CACHE_FILE = RAW_DIR / "detail_cache.json"

COMMON = {
    "serviceKey": API_KEY,
    "MobileOS": "ETC",
    "MobileApp": "JDT",
    "_type": "json",
}

NUM_OF_ROWS = 1000
# 이번 실행에서 상세 수집 최대 횟수 (목록 수집 포함 총 1,000회 이하 유지)
DETAIL_QUOTA_PER_RUN = 980

BACKOFF_DELAYS = [5, 15, 30]


def api_get(endpoint, extra_params, description=""):
    params = {**COMMON, **extra_params}
    url = f"{BASE_URL}/{endpoint}"

    for attempt, delay in enumerate([0] + BACKOFF_DELAYS, start=1):
        if delay:
            print(f"  재시도 대기 {delay}초 (시도 {attempt})")
            time.sleep(delay)

        r = requests.get(url, params=params, timeout=30)

        if r.status_code == 429:
            print(f"  429 속도 제한")
            continue

        if r.status_code != 200:
            raise RuntimeError(
                f"HTTP {r.status_code} — {endpoint} {description}\n{r.text[:200]}"
            )

        data = r.json()

        # 응답 구조 확인
        if "response" in data:
            header = data["response"]["header"]
            if header["resultCode"] != "0000":
                raise RuntimeError(
                    f"API 오류 {header['resultCode']}: {header['resultMsg']}"
                )
            return data

        # 일부 endpoint는 빈 items일 때 다른 구조 반환
        if "OpenAPI_ServiceResponse" in data:
            err = data["OpenAPI_ServiceResponse"]["cmmMsgHeader"]
            raise RuntimeError(f"API 오류: {err}")

        return data

    raise RuntimeError(f"재시도 초과: {endpoint} {description}")


# ==================================================
# Phase 1: areaBasedList2 전국 목록 수집
# ==================================================

def collect_list():
    if LIST_FILE.exists():
        print("목록 파일 존재 → Phase 1 건너뜀")
        with open(LIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)["items"]

    print("=== Phase 1: areaBasedList2 전국 목록 수집 ===")

    all_items = []
    page_no = 1
    total_count = None
    total_pages = None

    while True:
        data = api_get(
            "areaBasedList2",
            {"numOfRows": NUM_OF_ROWS, "pageNo": page_no, "arrange": "A"},
            f"page {page_no}",
        )

        body = data["response"]["body"]

        if total_count is None:
            total_count = body["totalCount"]
            total_pages = math.ceil(total_count / NUM_OF_ROWS)
            print(f"  전체 건수: {total_count}, 전체 페이지: {total_pages}")

        # 페이지별 원본 저장
        page_path = PAGES_DIR / f"list_page_{page_no:04d}.json"
        with open(page_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        items = body.get("items", {})
        if items:
            page_items = items.get("item", [])
            if isinstance(page_items, dict):
                page_items = [page_items]
        else:
            page_items = []

        all_items.extend(page_items)

        print(
            f"  {page_no}/{total_pages} 완료 — 현재 {len(all_items)}건"
        )

        if page_no >= total_pages:
            break

        page_no += 1

    # contentid 기준 중복 제거
    unique = {item["contentid"]: item for item in all_items}
    deduped = list(unique.values())

    combined = {
        "source": "Korea Tourism Organization KorWithService2",
        "endpoint": "areaBasedList2",
        "scope": "전국 전체",
        "totalCount": total_count,
        "collectedCount": len(all_items),
        "uniqueCount": len(deduped),
        "items": deduped,
    }

    with open(LIST_FILE, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    print(f"\n목록 수집 완료: {len(deduped)}건 → {LIST_FILE}")
    return deduped


# ==================================================
# Phase 2: detailWithTour2 무장애 상세 수집 (checkpoint/resume)
# ==================================================

def load_cache():
    if DETAIL_CACHE_FILE.exists():
        with open(DETAIL_CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache):
    with open(DETAIL_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


GUNSAN_AREA = "37"
GUNSAN_SIGUNGU = "2"


def collect_details(all_items):
    print("\n=== Phase 2: detailWithTour2 무장애 상세 수집 (군산시) ===")

    cache = load_cache()

    gunsan_items = [
        item for item in all_items
        if str(item.get("areacode", "")) == GUNSAN_AREA
        and str(item.get("sigungucode", "")) == GUNSAN_SIGUNGU
    ]
    all_ids = [item["contentid"] for item in gunsan_items]
    pending = [cid for cid in all_ids if cid not in cache]

    print(f"  군산시 contentid: {len(all_ids)}")
    print(f"  이미 수집됨:     {len(cache)} (fetched + no_data)")
    print(f"  이번 실행 대상:  {min(len(pending), DETAIL_QUOTA_PER_RUN)}")
    print(f"  남은 미수집:     {len(pending)}")

    if not pending:
        print("  모든 상세 데이터 수집 완료!")
        return

    fetched = 0
    no_data = 0
    errors = 0

    for i, cid in enumerate(pending[:DETAIL_QUOTA_PER_RUN]):
        try:
            data = api_get(
                "detailWithTour2",
                {"contentId": cid},
                f"contentid {cid}",
            )

            body = data["response"]["body"]
            items_raw = body.get("items", {})

            if not items_raw:
                cache[cid] = "no_data"
                no_data += 1
            else:
                item_list = items_raw.get("item", [])
                if isinstance(item_list, dict):
                    item_list = [item_list]

                if not item_list:
                    cache[cid] = "no_data"
                    no_data += 1
                else:
                    detail_path = DETAILS_DIR / f"{cid}.json"
                    with open(detail_path, "w", encoding="utf-8") as f:
                        json.dump(item_list[0], f, ensure_ascii=False, indent=2)
                    cache[cid] = "fetched"
                    fetched += 1

        except Exception as e:
            # serviceKey를 오류 메시지에서 마스킹
            err_msg = str(e)
            if API_KEY and API_KEY in err_msg:
                err_msg = err_msg.replace(API_KEY, "***")
            encoded_key = urllib.parse.quote(API_KEY, safe="")
            if encoded_key and encoded_key in err_msg:
                err_msg = err_msg.replace(encoded_key, "***")
            print(f"  오류 ({cid}): {err_msg[:120]}")
            cache[cid] = f"error: {err_msg[:80]}"
            errors += 1

        # 100건마다 cache 저장 + 진행 보고
        if (i + 1) % 100 == 0:
            save_cache(cache)
            remaining_total = len(all_ids) - len(cache)
            print(
                f"  [{i+1}/{min(len(pending), DETAIL_QUOTA_PER_RUN)}] "
                f"fetched={fetched} no_data={no_data} errors={errors} "
                f"전체 미수집 남은={remaining_total}"
            )

        # API 부하 경감
        time.sleep(0.1)

    save_cache(cache)

    remaining_after = len(all_ids) - len(cache)
    print(f"\n  이번 실행 완료: fetched={fetched} no_data={no_data} errors={errors}")
    print(f"  전체 미수집 잔여: {remaining_after}건")

    if remaining_after > 0:
        print(f"  → 다시 실행하면 이어서 수집합니다.")
    else:
        print("  → 전체 상세 수집 완료!")


# ==================================================
# 메인
# ==================================================

all_items = collect_list()

collect_details(all_items)

# 매니페스트 생성
cache = load_cache()

gunsan_ids = [
    item["contentid"] for item in all_items
    if str(item.get("areacode", "")) == GUNSAN_AREA
    and str(item.get("sigungucode", "")) == GUNSAN_SIGUNGU
]

# 전체 cache 기준 (누적 이력 보존)
cache_fetched_total = sum(1 for v in cache.values() if v == "fetched")

# Gunsan scope 기준 (detail_scope와 일관)
gunsan_fetched = sum(1 for cid in gunsan_ids if cache.get(cid) == "fetched")
gunsan_no_data = sum(1 for cid in gunsan_ids if cache.get(cid) == "no_data")
gunsan_error = sum(1 for cid in gunsan_ids if str(cache.get(cid, "")).startswith("error"))

manifest = {
    "source": "KorWithService2",
    "list_endpoint": "areaBasedList2",
    "detail_endpoint": "detailWithTour2",
    "list_total": len(all_items),
    "detail_scope": "군산시 (areacode=37, sigungucode=2)",
    "detail_target": len(gunsan_ids),
    "detail_cache_total": len(cache),
    "cache_fetched_total": cache_fetched_total,
    "detail_fetched": gunsan_fetched,
    "detail_no_data": gunsan_no_data,
    "detail_error": gunsan_error,
    "detail_pending": sum(1 for cid in gunsan_ids if cid not in cache),
}

with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print("\n=== 수집 현황 ===")
for k, v in manifest.items():
    print(f"  {k}: {v}")

print(f"\n매니페스트: {MANIFEST_FILE}")
