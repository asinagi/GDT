"""
detailPetTour2 원본 데이터 정규화

기존 TourAPI 기본정보(normalized CSV)와 pet raw JSON을 결합하여
contentid 기준으로 pet 정규화 JSON을 생성한다.
"""

import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_FILE = ROOT / "data" / "raw" / "tourapi" / "pet" / "pet_tour_gunsan_raw.json"
BASE_CSV = ROOT / "data" / "normalized" / "tourapi_gunsan_normalized.csv"
OUT_FILE = ROOT / "data" / "normalized" / "tourapi_gunsan_pet_normalized.json"

for f in [RAW_FILE, BASE_CSV]:
    if not f.exists():
        raise FileNotFoundError(
            f"파일이 없습니다: {f}\n"
            "먼저 06_collect_pet_tour.py를 실행하세요."
        )

# ---- 기존 TourAPI 기본정보 로드 ----
base_df = pd.read_csv(BASE_CSV, dtype=str, keep_default_na=False, encoding="utf-8-sig")
base_lookup = base_df.set_index("source_id").to_dict("index")

# ---- 원본 pet raw JSON 로드 ----
with open(RAW_FILE, encoding="utf-8") as f:
    raw_data = json.load(f)


def clean_text(value: str) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFC", value)
    # HTML 태그 제거
    value = re.sub(r"<[^>]+>", "", value)
    # 연속 공백 정리
    value = re.sub(r"[ \t]+", " ", value)
    # 연속 줄바꿈 정리
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def determine_pet_allowed(item: dict | None) -> bool | None:
    """반려동물 동반 가능 여부 판정.
    True: 가능, False: 불가, None: 확정 불가
    """
    if not item:
        return None
    acmpy_type = item.get("acmpyTypeCd", "").strip()
    if "불가" in acmpy_type:
        return False
    if acmpy_type and ("가능" in acmpy_type or "허용" in acmpy_type or "동반" in acmpy_type):
        return True
    # acmpyTypeCd가 없어도 다른 필드에 의미 있는 내용이 있으면 True로 판단
    meaningful = [
        k for k in ("acmpyPsblCpam", "acmpyNeedMtr", "etcAcmpyInfo",
                    "relaPosesFclty", "relaPurcPrdlst", "relaRntlPrdlst",
                    "relaFrnshPrdlst", "relaAcdntRiskMtr")
        if item.get(k, "").strip()
    ]
    if meaningful:
        return True
    return None


records = []

for entry in raw_data["items"]:
    cid = entry["contentid"]
    status = entry["status"]
    raw_item = entry.get("raw")

    # 기존 기본정보 병합
    base = base_lookup.get(cid, {})

    # pet_allowed 판정
    pet_allowed = determine_pet_allowed(raw_item)

    # 필드별 정규화 (원문 보존 + 정규화 버전 병기)
    def get_field(key: str) -> str:
        return (raw_item or {}).get(key, "")

    acmpy_type_raw = get_field("acmpyTypeCd")
    acmpy_cpam_raw = get_field("acmpyPsblCpam")
    acmpy_need_raw = get_field("acmpyNeedMtr")
    etc_info_raw = get_field("etcAcmpyInfo")
    pose_fclty_raw = get_field("relaPosesFclty")
    purc_prdlst_raw = get_field("relaPurcPrdlst")
    rntl_prdlst_raw = get_field("relaRntlPrdlst")
    frnsh_prdlst_raw = get_field("relaFrnshPrdlst")
    acdnt_risk_raw = get_field("relaAcdntRiskMtr")

    record = {
        "source": "TOUR_API",
        "source_id": cid,
        "contentid": cid,

        # 기존 기본정보
        "name": base.get("name", ""),
        "normalized_name": base.get("normalized_name", ""),
        "address": base.get("address", ""),
        "normalized_address": base.get("normalized_address", ""),
        "latitude": base.get("latitude", ""),
        "longitude": base.get("longitude", ""),
        "normalized_category": base.get("normalized_category", ""),

        # pet 수집 상태
        "pet_data_status": status,

        # pet 동반 여부
        "pet_allowed": pet_allowed,

        # 동반 유형 (전구역 동반가능 등)
        "acmpy_type": clean_text(acmpy_type_raw),

        # 동반 가능 견종
        "acmpy_psbl_cpam": clean_text(acmpy_cpam_raw),

        # 동반 필요 사항 (목줄 착용 등)
        "acmpy_need_mtr": clean_text(acmpy_need_raw),

        # 기타 동반 안내
        "etc_acmpy_info_raw": etc_info_raw,
        "etc_acmpy_info": clean_text(etc_info_raw),

        # 관련 시설
        "rela_poses_fclty": clean_text(pose_fclty_raw),

        # 구매/렌탈/무상 제공 물품
        "rela_purc_prdlst": clean_text(purc_prdlst_raw),
        "rela_rntl_prdlst": clean_text(rntl_prdlst_raw),
        "rela_frnsh_prdlst": clean_text(frnsh_prdlst_raw),

        # 사고 위험 사항
        "rela_acdnt_risk_mtr": clean_text(acdnt_risk_raw),

        # 원본 전체 보존
        "raw_pet_fields": raw_item,

        # 구형 호환 열을 TourAPI 정규화본에서 복사(계약 LEGACY_K_COLUMNS, S2-B2 분류 B). 새 코드는 읽지 않는다
        "K1_name": base.get("K1_name", ""),
        "K2_address": base.get("K2_address", ""),
        "K3_latitude": base.get("K3_latitude", ""),
        "K4_longitude": base.get("K4_longitude", ""),
        "K5_category": base.get("K5_category", ""),
    }

    records.append(record)


with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

# ---- 검증 출력 ----
total = len(records)
avail = sum(1 for r in records if r["pet_data_status"] == "AVAILABLE")
no_dt = sum(1 for r in records if r["pet_data_status"] == "NO_DATA")
fail = sum(1 for r in records if r["pet_data_status"] == "FAILED")
allowed_t = sum(1 for r in records if r["pet_allowed"] is True)
allowed_f = sum(1 for r in records if r["pet_allowed"] is False)
allowed_n = sum(1 for r in records if r["pet_allowed"] is None)

print("=== 정규화 완료 ===")
print(f"총 건수    : {total}")
print(f"AVAILABLE  : {avail}")
print(f"NO_DATA    : {no_dt}")
print(f"FAILED     : {fail}")
print()
print("pet_allowed 분포:")
print(f"  True  (동반 가능)       : {allowed_t}")
print(f"  False (동반 불가)       : {allowed_f}")
print(f"  None  (확정 불가/무데이터): {allowed_n}")
print()

# 카테고리별 AVAILABLE 분포
print("카테고리별 AVAILABLE:")
from collections import Counter
cat_avail = Counter(r["K5_category"] for r in records if r["pet_data_status"] == "AVAILABLE")
for k, v in sorted(cat_avail.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v}")
print()

# AVAILABLE 샘플 3건
print("=== AVAILABLE 샘플 3건 ===")
for r in [x for x in records if x["pet_data_status"] == "AVAILABLE"][:3]:
    print(f"  [{r['contentid']}] {r['name']}")
    print(f"    pet_allowed  : {r['pet_allowed']}")
    print(f"    acmpy_type   : {r['acmpy_type']}")
    print(f"    acmpy_cpam   : {r['acmpy_psbl_cpam']}")
    print(f"    acmpy_need   : {r['acmpy_need_mtr']}")
    print(f"    etc_info     : {r['etc_acmpy_info'][:100] if r['etc_acmpy_info'] else ''}")
    print()

# NO_DATA 샘플 3건
print("=== NO_DATA 샘플 3건 ===")
for r in [x for x in records if x["pet_data_status"] == "NO_DATA"][:3]:
    print(f"  [{r['contentid']}] {r['name']} (K5={r['K5_category']})")
print()

print(f"저장 위치: {OUT_FILE}")
