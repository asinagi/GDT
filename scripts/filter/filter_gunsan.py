"""
군산시 데이터 필터 스크립트.

정규화된 전국 데이터에서 군산시 레코드만 추출한다.

출력:
  data/filtered/gunsan/tourapi_gunsan.csv
  data/filtered/gunsan/foodservice_gunsan.csv
  data/filtered/gunsan/accessibility_gunsan.csv
  data/filtered/gunsan/filter_manifest.json

필터 기준:
  TourAPI        : area_code == "37" AND sigungu_code == "2"
  Foodservice    : address에 "군산시" 포함
  Accessibility  : area_code == "37" AND sigungu_code == "2"

정규화 전국 데이터는 변경하지 않는다.
이 스크립트는 서비스 계층 필터다.
"""

import json
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

NORMALIZED_DIR = ROOT / "data" / "normalized"
OUTPUT_DIR = ROOT / "data" / "filtered" / "gunsan"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 전북특별자치도(37) 군산시(2)
JEONBUK_CODE = "37"
GUNSAN_CODE = "2"


def read_csv(path):
    print(f"  로드: {path.name}")
    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
        low_memory=False,
    )


results = {}

# --------------------------------------------------
# 1. TourAPI
# --------------------------------------------------

tourapi_src = NORMALIZED_DIR / "tourapi_normalized.csv"

if tourapi_src.exists():
    print("\n[TourAPI]")
    df = read_csv(tourapi_src)
    total = len(df)

    mask = (
        (df["area_code"].astype(str).str.strip() == JEONBUK_CODE)
        & (df["sigungu_code"].astype(str).str.strip() == GUNSAN_CODE)
    )
    filtered = df[mask].copy()

    out = OUTPUT_DIR / "tourapi_gunsan.csv"
    filtered.to_csv(out, index=False, encoding="utf-8-sig")

    print(f"  전국: {total:,}건  →  군산시: {len(filtered):,}건")
    print(f"  저장: {out}")

    results["tourapi"] = {
        "source": str(tourapi_src.relative_to(ROOT)),
        "output": str(out.relative_to(ROOT)),
        "total_rows": total,
        "gunsan_rows": len(filtered),
        "filter": "area_code=37 AND sigungu_code=2",
    }
else:
    print("\n[TourAPI] 파일 없음 — 건너뜀")


# --------------------------------------------------
# 2. Foodservice
# --------------------------------------------------

food_src = NORMALIZED_DIR / "foodservice_normalized.csv"

if food_src.exists():
    print("\n[Foodservice]")
    df = read_csv(food_src)
    total = len(df)

    mask = df["address"].astype(str).str.contains("군산시", na=False)
    filtered = df[mask].copy()

    out = OUTPUT_DIR / "foodservice_gunsan.csv"
    filtered.to_csv(out, index=False, encoding="utf-8-sig")

    print(f"  전국: {total:,}건  →  군산시: {len(filtered):,}건")
    print(f"  저장: {out}")

    results["foodservice"] = {
        "source": str(food_src.relative_to(ROOT)),
        "output": str(out.relative_to(ROOT)),
        "total_rows": total,
        "gunsan_rows": len(filtered),
        "filter": "address contains '군산시'",
    }
else:
    print("\n[Foodservice] 파일 없음 — 건너뜀")


# --------------------------------------------------
# 3. Accessibility
# --------------------------------------------------

acc_src = NORMALIZED_DIR / "accessibility_normalized.csv"

if acc_src.exists():
    print("\n[Accessibility]")
    df = read_csv(acc_src)
    total = len(df)

    mask = (
        (df["area_code"].astype(str).str.strip() == JEONBUK_CODE)
        & (df["sigungu_code"].astype(str).str.strip() == GUNSAN_CODE)
    )
    filtered = df[mask].copy()

    out = OUTPUT_DIR / "accessibility_gunsan.csv"
    filtered.to_csv(out, index=False, encoding="utf-8-sig")

    print(f"  전국: {total:,}건  →  군산시: {len(filtered):,}건")
    print(f"  저장: {out}")

    results["accessibility"] = {
        "source": str(acc_src.relative_to(ROOT)),
        "output": str(out.relative_to(ROOT)),
        "total_rows": total,
        "gunsan_rows": len(filtered),
        "filter": "area_code=37 AND sigungu_code=2",
    }
else:
    print("\n[Accessibility] 파일 없음 — 건너뜀")


# --------------------------------------------------
# 매니페스트
# --------------------------------------------------

manifest = {
    "target": "군산시 (전북특별자치도 areaCode=37 sigunguCode=2)",
    "generated_at": date.today().isoformat(),
    "datasets": results,
    "note": (
        "이 파일들은 전국 정규화 데이터의 서비스 계층 필터 결과다. "
        "원본 전국 데이터(data/normalized/)는 변경되지 않는다."
    ),
}

manifest_path = OUTPUT_DIR / "filter_manifest.json"
with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print(f"\n매니페스트: {manifest_path}")
print("\n=== 요약 ===")
for ds, info in results.items():
    pct = info["gunsan_rows"] / info["total_rows"] * 100 if info["total_rows"] else 0
    print(
        f"  {ds:15s}: {info['gunsan_rows']:,} / {info['total_rows']:,}건"
        f"  ({pct:.2f}%)"
    )
