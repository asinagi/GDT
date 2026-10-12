"""
inspect_all_datasets.py
-----------------------
Inspects all 4 JDT datasets and saves JSON reports to docs/data_audit/_inspection/

Run from D:\JDT-data-audit:
    python -I scripts/audit/inspect_all_datasets.py
"""

import csv
import hashlib
import json
import os
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(BASE, "docs", "data_audit", "_inspection")
os.makedirs(OUT_DIR, exist_ok=True)

K_DEFS = {
    "K1": "행정구역코드/지역명",
    "K2": "도로명주소",
    "K3": "위도(latitude)",
    "K4": "경도(longitude)",
    "K5": "분류/카테고리",
}

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def inspect_csv(file_path, dataset_id, chunksize=10000):
    """Inspect a CSV file in chunks. Returns inspection dict."""
    print(f"  Inspecting CSV: {file_path}")
    file_size = os.path.getsize(file_path)
    sha256 = sha256_file(file_path)

    total_rows = 0
    col_nulls = {}
    col_samples = {}
    col_names = None
    dup_ids = {}
    id_col = None

    with open(file_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        col_names = reader.fieldnames or []
        # Detect identifier column
        for candidate in ["source_id", "contentid", "BSN_LCNS_LEDG_NO", "id"]:
            if candidate in col_names:
                id_col = candidate
                break

        for col in col_names:
            col_nulls[col] = 0
            col_samples[col] = []

        for row in reader:
            total_rows += 1
            for col in col_names:
                v = row.get(col, "")
                if v is None or v == "" or v == "None":
                    col_nulls[col] += 1
                elif len(col_samples[col]) < 3:
                    col_samples[col].append(v)
            if id_col:
                vid = row.get(id_col, "")
                if vid:
                    dup_ids[vid] = dup_ids.get(vid, 0) + 1

    # Compute null ratios
    col_info = []
    for col in col_names:
        null_count = col_nulls[col]
        null_ratio = round(null_count / total_rows, 4) if total_rows else 0
        col_info.append({
            "column": col,
            "null_count": null_count,
            "null_ratio": null_ratio,
            "samples": col_samples[col],
        })

    # K1-K5 mapping
    k_mapping = detect_k_columns(col_names, col_samples)

    # Duplicate IDs
    dup_count = sum(1 for v in dup_ids.values() if v > 1) if dup_ids else 0
    total_ids = len(dup_ids) if dup_ids else 0

    # Coordinate check (if latitude/longitude present)
    coord_issues = check_coordinates_csv(file_path, col_names)

    return {
        "dataset_id": dataset_id,
        "file_path": file_path,
        "file_size_bytes": file_size,
        "sha256": sha256,
        "row_count": total_rows,
        "column_count": len(col_names),
        "column_names": col_names,
        "columns": col_info,
        "identifier_column": id_col,
        "unique_ids": total_ids,
        "duplicate_id_count": dup_count,
        "k_mapping": k_mapping,
        "coordinate_check": coord_issues,
        "inspected_at": datetime.now().isoformat(),
    }

def check_coordinates_csv(file_path, col_names):
    """Check lat/lon ranges in CSV. Returns summary."""
    lat_col = next((c for c in col_names if c.lower() in ("latitude", "lat", "mapy", "k3_latitude")), None)
    lon_col = next((c for c in col_names if c.lower() in ("longitude", "lon", "mapx", "k4_longitude")), None)
    if not lat_col or not lon_col:
        return {"status": "no_coordinate_columns"}

    out_of_range = 0
    missing = 0
    checked = 0
    with open(file_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lat_v = row.get(lat_col, "")
            lon_v = row.get(lon_col, "")
            if lat_v == "" or lon_v == "" or lat_v is None or lon_v is None:
                missing += 1
                continue
            try:
                lat = float(lat_v)
                lon = float(lon_v)
                checked += 1
                if not (33 <= lat <= 38 and 126 <= lon <= 130):
                    out_of_range += 1
            except ValueError:
                out_of_range += 1

    return {
        "lat_column": lat_col,
        "lon_column": lon_col,
        "checked": checked,
        "missing": missing,
        "out_of_range": out_of_range,
        "valid": checked - out_of_range,
    }

def detect_k_columns(col_names, col_samples):
    """Detect K1-K5 candidate columns based on names and sample values."""
    mapping = {}
    for col in col_names:
        cl = col.lower()
        samples = col_samples.get(col, [])
        # K1: administrative area name/code
        if cl in ("k1_name", "area_code", "sigungu_code", "ldongregncod", "ldongsigngucd",
                  "lcls_systm1", "lclssystm1"):
            mapping[col] = "K1"
        # K2: road address
        elif cl in ("k2_address", "address", "normalized_address", "addr1", "addr2"):
            # Verify sample looks like a Korean address
            if any("시" in s or "구" in s or "도" in s or "로" in s or "길" in s for s in samples):
                mapping[col] = "K2"
            else:
                mapping[col] = "K2_candidate"
        # K3: latitude
        elif cl in ("k3_latitude", "latitude", "lat", "mapy"):
            mapping[col] = "K3"
        # K4: longitude
        elif cl in ("k4_longitude", "longitude", "lon", "mapx"):
            mapping[col] = "K4"
        # K5: category
        elif cl in ("k5_category", "normalized_category", "contenttypeid", "cat1", "cat2", "cat3",
                    "normalized_business_type", "business_type", "lclssystm1", "lclssystm2", "lclssystm3"):
            mapping[col] = "K5"
        # K4: temporal
        elif cl in ("created_time", "modified_time", "createdtime", "modifiedtime",
                    "license_date", "last_updated", "closed_date"):
            mapping[col] = "K4_temporal"
    return mapping

def inspect_json(file_path, dataset_id, items_key="items"):
    """Inspect a JSON file (list or dict with items key)."""
    print(f"  Inspecting JSON: {file_path}")
    file_size = os.path.getsize(file_path)
    sha256 = sha256_file(file_path)

    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    # Navigate to records
    if isinstance(data, list):
        records = data
        metadata = {}
    elif isinstance(data, dict):
        metadata = {k: v for k, v in data.items() if k != items_key and not isinstance(v, list)}
        records = data.get(items_key, [])
        if not records:
            # Try other common keys
            for key in ["results", "data", "rows"]:
                if key in data and isinstance(data[key], list):
                    records = data[key]
                    break
    else:
        records = []
        metadata = {}

    total_rows = len(records)
    if total_rows == 0:
        return {
            "dataset_id": dataset_id,
            "file_path": file_path,
            "file_size_bytes": file_size,
            "sha256": sha256,
            "row_count": 0,
            "column_count": 0,
            "column_names": [],
            "columns": [],
            "metadata": metadata,
            "inspected_at": datetime.now().isoformat(),
        }

    # Collect columns
    col_names = list(records[0].keys()) if records else []
    col_nulls = {c: 0 for c in col_names}
    col_samples = {c: [] for c in col_names}
    dup_ids = {}
    id_col = next((c for c in col_names if c in ("source_id", "contentid", "id")), None)

    for rec in records:
        for col in col_names:
            v = rec.get(col)
            if v is None or v == "" or v == "None":
                col_nulls[col] += 1
            elif len(col_samples[col]) < 3:
                col_samples[col].append(str(v))
        if id_col:
            vid = rec.get(id_col, "")
            if vid:
                dup_ids[str(vid)] = dup_ids.get(str(vid), 0) + 1

    col_info = []
    for col in col_names:
        null_count = col_nulls[col]
        null_ratio = round(null_count / total_rows, 4) if total_rows else 0
        col_info.append({
            "column": col,
            "null_count": null_count,
            "null_ratio": null_ratio,
            "samples": col_samples[col],
        })

    k_mapping = detect_k_columns(col_names, col_samples)
    dup_count = sum(1 for v in dup_ids.values() if v > 1) if dup_ids else 0
    total_ids = len(dup_ids)

    # Coordinate check for JSON
    coord_issues = check_coordinates_json(records, col_names)

    return {
        "dataset_id": dataset_id,
        "file_path": file_path,
        "file_size_bytes": file_size,
        "sha256": sha256,
        "row_count": total_rows,
        "column_count": len(col_names),
        "column_names": col_names,
        "columns": col_info,
        "identifier_column": id_col,
        "unique_ids": total_ids,
        "duplicate_id_count": dup_count,
        "k_mapping": k_mapping,
        "coordinate_check": coord_issues,
        "file_metadata": metadata,
        "inspected_at": datetime.now().isoformat(),
    }

def check_coordinates_json(records, col_names):
    lat_col = next((c for c in col_names if c.lower() in ("latitude", "lat", "mapy", "k3_latitude")), None)
    lon_col = next((c for c in col_names if c.lower() in ("longitude", "lon", "mapx", "k4_longitude")), None)
    if not lat_col or not lon_col:
        return {"status": "no_coordinate_columns"}
    out_of_range = 0
    missing = 0
    checked = 0
    for rec in records:
        lat_v = rec.get(lat_col)
        lon_v = rec.get(lon_col)
        if lat_v is None or lat_v == "":
            missing += 1
            continue
        try:
            lat = float(lat_v)
            lon = float(lon_v)
            checked += 1
            if not (33 <= lat <= 38 and 126 <= lon <= 130):
                out_of_range += 1
        except (ValueError, TypeError):
            out_of_range += 1
    return {
        "lat_column": lat_col,
        "lon_column": lon_col,
        "checked": checked,
        "missing": missing,
        "out_of_range": out_of_range,
        "valid": checked - out_of_range,
    }

def save_report(report, name):
    path = os.path.join(OUT_DIR, f"{name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"  Saved: {path}")
    return path

def main():
    print(f"=== JDT Dataset Inspection === {datetime.now().isoformat()}")
    print(f"Base: {BASE}\nOutput: {OUT_DIR}\n")
    results = {}

    # --- DS-TOURAPI (Gunsan normalized) ---
    print("[1/6] TourAPI Gunsan Normalized CSV")
    path = os.path.join(BASE, "data", "normalized", "tourapi_gunsan_normalized.csv")
    r = inspect_csv(path, "DS-TOURAPI-GUNSAN")
    save_report(r, "tourapi_gunsan")
    results["DS-TOURAPI-GUNSAN"] = r

    # --- DS-TOURAPI Nationwide normalized ---
    print("[2/6] TourAPI Nationwide Normalized CSV")
    path_kr = os.path.join(BASE, "data", "normalized", "tourapi_normalized.csv")
    r2 = inspect_csv(path_kr, "DS-TOURAPI-KR")
    save_report(r2, "tourapi_nationwide")
    results["DS-TOURAPI-KR"] = r2

    # --- DS-ACCESSIBILITY ---
    print("[3/6] Accessibility Normalized CSV")
    path = os.path.join(BASE, "data", "normalized", "accessibility_normalized.csv")
    r3 = inspect_csv(path, "DS-ACCESSIBILITY")
    save_report(r3, "accessibility")
    results["DS-ACCESSIBILITY"] = r3

    # --- DS-FOODSERVICE (Gunsan raw / filtered) ---
    print("[4/6] Foodservice Gunsan Raw CSV")
    path = os.path.join(BASE, "data", "raw", "foodservice", "foodservice_gunsan_raw.csv")
    r4 = inspect_csv(path, "DS-FOODSERVICE-GUNSAN-RAW")
    save_report(r4, "foodservice_gunsan_raw")
    results["DS-FOODSERVICE-GUNSAN-RAW"] = r4

    # --- DS-PET (JSON) ---
    print("[5/6] Pet Tour Gunsan Normalized JSON")
    path = os.path.join(BASE, "data", "normalized", "tourapi_gunsan_pet_normalized.json")
    r5 = inspect_json(path, "DS-PET-GUNSAN", items_key=None)
    save_report(r5, "pet_tour_gunsan")
    results["DS-PET-GUNSAN"] = r5

    # --- DS-ACCESSIBILITY Gunsan filtered ---
    print("[6/6] Accessibility Gunsan Filtered CSV")
    path = os.path.join(BASE, "data", "filtered", "gunsan", "accessibility_gunsan.csv")
    r6 = inspect_csv(path, "DS-ACCESSIBILITY-GUNSAN")
    save_report(r6, "accessibility_gunsan")
    results["DS-ACCESSIBILITY-GUNSAN"] = r6

    # --- Summary ---
    summary = {}
    for did, r in results.items():
        summary[did] = {
            "row_count": r.get("row_count"),
            "column_count": r.get("column_count"),
            "sha256": r.get("sha256"),
            "duplicate_id_count": r.get("duplicate_id_count"),
            "file_path": r.get("file_path"),
        }
    save_report(summary, "_summary")
    print("\n=== Inspection Complete ===")
    for did, s in summary.items():
        print(f"  {did}: {s['row_count']} rows, {s['column_count']} cols, dups={s['duplicate_id_count']}")

if __name__ == "__main__":
    main()
