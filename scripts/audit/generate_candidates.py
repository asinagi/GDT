"""
generate_candidates.py
Generate place_match_candidates.csv for entity resolution

LEGACY(S2-B2): 결과 파일 docs/data_audit/place_match_candidates.csv는 2026-10-12 구형 후보 기록이다(P4 불변 입력,
계약 산출물의 근거). 공식 후보는 data/contract/match_candidates.csv다. 덮어쓰지 않도록 --allow-legacy-rebuild 없이는 멈춘다.
"""
import csv
import json
import os
import sys

if "--allow-legacy-rebuild" not in sys.argv[1:]:
    raise SystemExit("[중지] 구형 후보 기록(docs/data_audit/place_match_candidates.csv)을 다시 만드는 스크립트다. "
                     "공식 후보는 data/contract/match_candidates.csv이고 구형 파일은 감사용으로 보존한다. "
                     "감사 목적으로 재현할 때만 --allow-legacy-rebuild를 붙인다.")

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(BASE, "docs", "data_audit", "place_match_candidates.csv")

candidates = []

# TourAPI Gunsan <-> Accessibility Gunsan (contentid exact match)
tourapi = {}
with open(os.path.join(BASE, "data", "normalized", "tourapi_gunsan_normalized.csv"),
          encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        tourapi[row["source_id"]] = row

acc = {}
with open(os.path.join(BASE, "data", "filtered", "gunsan", "accessibility_gunsan.csv"),
          encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        acc[row["source_id"]] = row

for sid, a in acc.items():
    if sid in tourapi:
        candidates.append({
            "left_dataset": "DS-TOURAPI",
            "left_id": sid,
            "right_dataset": "DS-ACCESSIBILITY",
            "right_id": sid,
            "match_method": "contentid_exact",
            "evidence": "contentid=" + sid,
            "distance_m": 0,
            "confidence": 100,
            "status": "CONFIRMED",
        })

# TourAPI Gunsan <-> Pet (contentid exact match)
with open(os.path.join(BASE, "data", "normalized", "tourapi_gunsan_pet_normalized.json"),
          encoding="utf-8") as f:
    pet_data = json.load(f)

for p in pet_data:
    sid = str(p["contentid"])
    pet_status = p.get("pet_data_status", "")
    if sid in tourapi:
        candidates.append({
            "left_dataset": "DS-TOURAPI",
            "left_id": sid,
            "right_dataset": "DS-PET",
            "right_id": sid,
            "match_method": "contentid_exact",
            "evidence": "contentid=" + sid + "; pet_data_status=" + pet_status,
            "distance_m": 0,
            "confidence": 100,
            "status": "CONFIRMED",
        })

# TourAPI <-> Foodservice: from existing mapping
with open(os.path.join(BASE, "data", "mapped", "tourapi_foodservice_mapping.csv"),
          encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        status = row.get("match_status", "")
        conf_str = row.get("match_score", "0")
        dist_str = row.get("distance_m", "0")
        try:
            conf = float(conf_str) if conf_str else 0.0
        except ValueError:
            conf = 0.0
        try:
            dist = float(dist_str) if dist_str else 0.0
        except ValueError:
            dist = 0.0
        evidence = (
            "names=" + row.get("tourapi_name", "") + "|" + row.get("foodservice_name", "")
            + "; score=" + str(conf)
        )
        candidates.append({
            "left_dataset": "DS-TOURAPI",
            "left_id": row.get("tourapi_source_id", ""),
            "right_dataset": "DS-FOODSERVICE",
            "right_id": row.get("foodservice_source_id", ""),
            "match_method": row.get("match_reason", "name+distance"),
            "evidence": evidence,
            "distance_m": dist,
            "confidence": conf,
            "status": status,
        })

# Write
with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=[
        "left_dataset", "left_id", "right_dataset", "right_id",
        "match_method", "evidence", "distance_m", "confidence", "status"
    ])
    w.writeheader()
    w.writerows(candidates)

print("Total candidates:", len(candidates))
by_method = {}
by_status = {}
for c in candidates:
    by_method[c["match_method"]] = by_method.get(c["match_method"], 0) + 1
    by_status[c["status"]] = by_status.get(c["status"], 0) + 1
print("By method:", by_method)
print("By status:", by_status)
print("Written to:", OUT)
