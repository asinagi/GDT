"""
scripts/clean/common.py
------------------------
모든 장소형 데이터셋이 공유하는 정제 행 머리 부분.

교안 기본 스키마 9컬럼(content_id, name, name_norm, addr, lat, lng, area_code, category, tel)을
맨 앞에 두고, 그 뒤에 K1~K5 근거 컬럼을 붙인다.

  area_code          = 주소에서 확인한 법정동코드(확인된 가장 상세한 수준). TourAPI 자체 지역코드가 아니다.
                       예외(R04f): 주소로 시군구를 못 찾은 TourAPI 계열 행은 원천 항목의 법정동
                       시도·시군구 코드(lDongRegnCd+lDongSignguCd)로 시군구 수준만 기록한다.
  k1_beopjeong_code  = 동/리 수준으로 확정(EXACT)된 경우에만 채운다.
  k1_code_level      = ri / dong / eupmyeon / sigungu / sido
"""

import json
import re
from functools import lru_cache

from scripts.clean.k1_beopjeong import get_index, k1_and_k3
from scripts.clean.utils import (
    K1_GUNSAN_SIGUNGU_CODE, ROOT, build_name_fields, get_k5_skos, normalize_address,
    normalize_text, validate_and_round_coords,
)

_SPLIT_ROAD = re.compile(r"(?:^| )동 [가-힣0-9]|[가-힣]동 (?:로|안길|\d+길)")

# 군산 범위(필터 결과)의 TourAPI 원천 항목. scripts/filter/filter_gunsan.py가 전국 원천에서 그대로 복사한다.
TOURAPI_GUNSAN_RAW = ROOT / "data" / "filtered" / "gunsan" / "tourapi_gunsan_source_items.json"


def place_head(content_id, name, addr, lat, lng, category_key, tel, crs_status) -> dict:
    name_raw = name or ""
    nf = build_name_fields(name_raw)
    addr_raw = normalize_text(addr or "")
    addr_norm = normalize_address(addr_raw)
    coords = validate_and_round_coords(lat, lng)
    k1 = k1_and_k3(addr_norm)
    k5 = get_k5_skos(category_key)

    flags = []
    if _SPLIT_ROAD.search(addr_norm):
        flags.append("road_name_split_suspected")

    return {
        "content_id": content_id,
        "name": name_raw,
        "name_norm": nf["name_norm"],
        "addr": addr_raw,
        "lat": coords["k2_lat"],
        "lng": coords["k2_lng"],
        "area_code": k1["area_code"],
        "category": k5["concept_id"],
        "tel": normalize_text(tel or ""),
        "name_comparison_key": nf["name_comparison_key"],
        "name_parenthetical": nf["name_parenthetical"],
        "name_main": nf["name_main"],
        "name_legal_suffix": nf["name_legal_suffix"],
        "name_facility_suffix": nf["name_facility_suffix"],
        "addr_norm": addr_norm,
        "k3_addr_type": k1["k3_addr_type"],
        "k3_quality_flag": ";".join(flags),
        "k3_official_validation": "not_validated",
        "k2_status": coords["k2_status"],
        "k2_note": coords["k2_note"],
        "k2_crs_status": crs_status if coords["k2_status"] == "ok" else "",
        "routable": "Y" if coords["k2_status"] == "ok" else "N",
        "k1_code_level": k1["k1_code_level"],
        "k1_match_status": k1["k1_match_status"],
        "k1_beopjeong_code": k1["k1_beopjeong_code"],
        "k1_sigungu_code": k1["k1_sigungu_code"],
        "k1_matched_name": k1["k1_matched_name"],
        "k1_evidence": k1["k1_evidence"],
        "k1_note": k1["k1_note"],
        "k1_in_gunsan": (
            "" if not k1["k1_sigungu_code"]
            else "Y" if k1["k1_sigungu_code"] == K1_GUNSAN_SIGUNGU_CODE else "N"
        ),
        "category_source": category_key,
        "k5_skos_concept_id": k5["concept_id"],
        "k5_skos_label_ko": k5["label_ko"],
        "k5_parent": k5["parent"],
    }


@lru_cache(maxsize=1)
def tourapi_raw_by_id() -> dict:
    """군산 범위 TourAPI 원천 항목(JSON) — 정규화 과정에서 빠진 원천 속성을 읽기 전용으로 참조."""
    with open(TOURAPI_GUNSAN_RAW, encoding="utf-8") as f:
        return {str(i["contentid"]): i for i in json.load(f)["items"]}


def tourapi_region_fields(content_id: str, head: dict) -> dict:
    """TourAPI 원천의 법정동 시도/시군구 코드와 주소 기반 K1의 교차 확인."""
    raw = tourapi_raw_by_id().get(str(content_id), {})
    regn = str(raw.get("lDongRegnCd") or "")
    signgu = str(raw.get("lDongSignguCd") or "")
    source5 = regn + signgu if regn and signgu else ""
    addr5 = head["k1_sigungu_code"][:5]
    if not source5 or not addr5:
        check = "not_comparable"
    elif source5 == addr5:
        check = "agree"
    else:
        check = "disagree"
    out = {
        "tourapi_ldong_regn_cd": regn,
        "tourapi_ldong_signgu_cd": signgu,
        "k1_source_sigungu_check": check,
    }
    # R04f: 주소로 시군구를 찾지 못했을 때만(예: 시도 표기 오기 '전북특별자치시'), 원천 항목이 준
    # 법정동 시도·시군구 코드가 공식 코드표의 시군구이면 시군구 수준 코드만 기록한다.
    # 주소 판정 상태(k1_match_status)는 바꾸지 않는다 — UNMATCHED는 '확인된 상위 수준 코드'를 가질 수 있다.
    # 동·리 수준은 원천 코드가 주지 않으므로 채우지 않는다. 비교 가능한 행에서 두 근거가 다른 경우는 없다(V05b).
    if not addr5 and source5:
        code10 = source5 + "00000"
        idx = get_index()
        if idx.codes.get(code10, {}).get("level") == "sigungu":
            note = "원천 법정동 시군구 코드(lDongRegnCd+lDongSignguCd)로 시군구만 확인(R04f)"
            out.update({
                "area_code": code10,
                "k1_code_level": "sigungu",
                "k1_sigungu_code": code10,
                "k1_matched_name": idx.name(code10),
                "k1_evidence": "source_ldong_code",
                "k1_note": "; ".join(x for x in (head["k1_note"], note) if x),
                "k1_in_gunsan": "Y" if code10 == K1_GUNSAN_SIGUNGU_CODE else "N",
            })
    return out
