"""
무장애 여행 정보 데이터 검증 스크립트.
집계치 + 샘플(정상 5건 + 결측 많은 3건)만 출력.
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

NORMALIZED_FILE = ROOT / "data" / "normalized" / "accessibility_normalized.csv"
MANIFEST_FILE = ROOT / "data" / "raw" / "accessibility" / "accessibility_manifest.json"
CACHE_FILE = ROOT / "data" / "raw" / "accessibility" / "detail_cache.json"

if not NORMALIZED_FILE.exists():
    raise FileNotFoundError(
        "정규화 CSV가 없습니다. 먼저 02_normalize_accessibility.py를 실행하세요."
    )

df = pd.read_csv(
    NORMALIZED_FILE,
    dtype=str,
    keep_default_na=False,
    encoding="utf-8-sig",
)

# 표준 열로 검사한다(정규화본의 구형 K 임시 열은 이 열들의 복사본, 계약 LEGACY_K_COLUMNS)
linking_keys = ["normalized_name", "normalized_address", "latitude", "longitude", "normalized_category"]

print("=" * 60)
print("무장애 여행 정보 데이터 검증")
print("=" * 60)

print(f"\n[기본 통계]")
print(f"  Raw rows      = {len(df)}")
print(f"  Normalized rows = {len(df)}")
print(f"  Unique source_id = {df['source_id'].nunique()}")
print(f"  Duplicate source_id = {df['source_id'].duplicated(keep=False).sum()}")

print(f"\n[결측 분석]")
for col in linking_keys:
    miss = (df[col].isna() | (df[col].astype(str).str.strip() == "")).sum()
    print(f"  Missing {col}: {miss}")

print(f"\n[무장애 상세 수집 현황]")
if "detail_status" in df.columns:
    print(df["detail_status"].value_counts().to_string())

# 무장애 정보 가용 건수 (acc_*_available 집계)
acc_cols = [c for c in df.columns if c.endswith("_available")]
if acc_cols:
    print(f"\n[무장애 속성별 데이터 가용/미가용 분포] (수집 완료 레코드 기준)")
    fetched_mask = df["detail_status"] == "fetched"
    fetched_df = df[fetched_mask]
    if len(fetched_df) > 0:
        for col in sorted(acc_cols):
            field_name = col.replace("acc_", "").replace("_available", "")
            avail = (fetched_df[col] == "True").sum()
            unavail = (fetched_df[col] == "False").sum()
            total = len(fetched_df)
            pct = avail / total * 100 if total > 0 else 0
            print(f"  {field_name:30s} available={avail:5d} ({pct:.1f}%)  unavailable={unavail:5d}")
    else:
        print("  (아직 fetched 상태 레코드 없음 — detailWithTour2 수집 후 재실행)")

print(f"\n[카테고리 분포]")
if "normalized_category" in df.columns:
    print(df["normalized_category"].value_counts().to_string())

# 구 지역코드(area_code)와 법정동 시도 코드(ldong_regn_cd)는 다른 체계라 따로 센다. 빈 값은 원천에 없음
for col, label in (("area_code", "구 지역코드"), ("ldong_regn_cd", "법정동 시도 코드")):
    if col in df.columns:
        print(f"\n[지역 분포 상위 20: {label} {col}] 빈 값 {(df[col] == '').sum()}건")
        print(df.loc[df[col] != "", col].value_counts().head(20).to_string())

print(f"\n[정상 샘플 5건] — 이름/주소/좌표 모두 있는 레코드")
sample_cols = ["source_id", "name", "address", "latitude", "longitude",
               "normalized_category", "area_code", "detail_status"]
sample_cols = [c for c in sample_cols if c in df.columns]

complete_mask = (
    (df["normalized_name"] != "") &
    (df["normalized_address"] != "") &
    (df["latitude"] != "") &
    (df["longitude"] != "")
)
complete = df[complete_mask][sample_cols].head(5)
print(complete.to_string(index=False))

print(f"\n[결측 많은 샘플 3건] — 주소 또는 좌표 없는 레코드")
incomplete_mask = (
    (df["normalized_address"] == "") | (df["latitude"] == "")
)
incomplete = df[incomplete_mask][sample_cols].head(3)
if len(incomplete) > 0:
    print(incomplete.to_string(index=False))
else:
    print("  (결측 레코드 없음)")

# manifest
if MANIFEST_FILE.exists():
    with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    print(f"\n[수집 매니페스트]")
    for k, v in manifest.items():
        print(f"  {k}: {v}")

# cache 오류 레코드
if CACHE_FILE.exists():
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        cache = json.load(f)
    errors = {k: v for k, v in cache.items() if str(v).startswith("error")}
    print(f"\n[상세 수집 오류 건수]: {len(errors)}")
    for cid, msg in list(errors.items())[:5]:
        print(f"  {cid}: {msg}")

print("\n검증 완료")
