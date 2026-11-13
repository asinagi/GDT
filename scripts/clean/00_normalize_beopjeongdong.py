"""
scripts/clean/00_normalize_beopjeongdong.py
--------------------------------------------
법정동코드 원본(국토교통부_전국 법정동_20260630.csv)을 K1 참조 데이터로 정규화한다.

입력:  data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv   (원본, 수정 금지)
출력:  data/normalized/beopjeongdong_normalized.csv              (전국)
       data/filtered/gunsan/beopjeongdong_gunsan.csv              (군산시)
       data/metadata/beopjeongdong_metadata.json

원본 값은 바꾸지 않는다. 코드는 문자열 그대로 보존하고, 계층·전체명칭만 파생한다.

사용: py -I scripts/clean/00_normalize_beopjeongdong.py
"""

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import write_csv

RAW = ROOT / "data" / "raw" / "beopjeongdong" / "국토교통부_전국 법정동_20260630.csv"
OUT_ALL = ROOT / "data" / "normalized" / "beopjeongdong_normalized.csv"
OUT_GUNSAN = ROOT / "data" / "filtered" / "gunsan" / "beopjeongdong_gunsan.csv"
OUT_META = ROOT / "data" / "metadata" / "beopjeongdong_metadata.json"

SOURCE_DATASET = "BEOPJEONGDONG-KR-20260630"
SOURCE_VERSION = "2026-06-30"
RAW_COLUMNS = ["법정동코드", "시도명", "시군구명", "읍면동명", "리명", "순번", "생성일자"]

# 원본에 폐지여부 컬럼이 없다. 파일명·내용상 현행 법정동 목록으로 판단한다.
CODE_STATUS = "active_presumed"
CODE_STATUS_BASIS = "원천에 폐지여부 컬럼 없음; 현행 법정동 목록으로 판단(폐지 코드 미수록)"

FIELDS = [
    "beopjeong_code", "full_name", "level",
    "sido_name", "sigungu_name", "eupmyeondong_name", "ri_name",
    "sido_code", "sigungu_code", "parent_code",
    "code_status", "code_status_basis", "created_date",
    "source_order", "source_row_no", "source_dataset", "source_version",
    "raw_beopjeong_code", "normalization_note",
]


def level_of(row: dict) -> str:
    if row["리명"]:
        return "ri"
    if row["읍면동명"]:
        return "eupmyeondong"
    if row["시군구명"]:
        return "sigungu"
    return "sido"


def parent_code(code: str, level: str) -> str:
    if level == "ri":
        return code[:8] + "00"
    if level == "eupmyeondong":
        return code[:5] + "00000"
    if level == "sigungu":
        return code[:2] + "00000000"
    return ""


def main():
    with open(RAW, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != RAW_COLUMNS:
            raise SystemExit(f"원본 스키마가 예상과 다름: {reader.fieldnames}")
        src = list(reader)

    rows = []
    problems = []
    for i, r in enumerate(src, start=1):
        code = r["법정동코드"]
        if not (len(code) == 10 and code.isdigit()):
            problems.append((i, "code_format", code))
        level = level_of(r)
        names = [r["시도명"], r["시군구명"], r["읍면동명"], r["리명"]]
        if any(n != n.strip() for n in names):
            problems.append((i, "name_whitespace", code))
        rows.append({
            "beopjeong_code": code,
            "full_name": " ".join(n for n in names if n),
            "level": level,
            "sido_name": r["시도명"],
            "sigungu_name": r["시군구명"],
            "eupmyeondong_name": r["읍면동명"],
            "ri_name": r["리명"],
            "sido_code": code[:2],
            "sigungu_code": code[:5] if level != "sido" else "",
            "parent_code": parent_code(code, level),
            "code_status": CODE_STATUS,
            "code_status_basis": CODE_STATUS_BASIS,
            "created_date": r["생성일자"],
            "source_order": r["순번"],
            "source_row_no": i,
            "source_dataset": SOURCE_DATASET,
            "source_version": SOURCE_VERSION,
            "raw_beopjeong_code": code,
            "normalization_note": "값 변경 없음; full_name·level·상위코드만 파생",
        })

    codes = {r["beopjeong_code"] for r in rows}
    dup_codes = len(rows) - len(codes)
    dup_names = sum(1 for v in Counter(r["full_name"] for r in rows).values() if v > 1)
    orphan = sum(1 for r in rows if r["parent_code"] and r["parent_code"] not in codes)
    if problems or dup_codes or dup_names or orphan:
        raise SystemExit(
            f"법정동코드 검증 실패: 형식문제={problems[:5]} 코드중복={dup_codes} "
            f"명칭중복={dup_names} 상위코드부재={orphan}"
        )

    gunsan = [r for r in rows if r["sido_name"] == "전북특별자치도" and r["sigungu_name"] == "군산시"]
    write_csv(OUT_ALL, rows, FIELDS)
    write_csv(OUT_GUNSAN, gunsan, FIELDS)

    meta = {
        "dataset_id": SOURCE_DATASET,
        "title": "국토교통부 전국 법정동 코드 (K1 참조 데이터)",
        "provider": "국토교통부",
        "source_portal": "공공데이터포털 (파일명 기준; 상세 URL·라이선스는 파일에 기재되지 않아 미확인)",
        "data_kind": "원본 파일데이터 → 정규화 참조 데이터",
        "source_version": SOURCE_VERSION,
        "raw_file": str(RAW.relative_to(ROOT)).replace("\\", "/"),
        "raw_sha256": hashlib.sha256(RAW.read_bytes()).hexdigest(),
        "instance_file": str(OUT_ALL.relative_to(ROOT)).replace("\\", "/"),
        "gunsan_file": str(OUT_GUNSAN.relative_to(ROOT)).replace("\\", "/"),
        "encoding": "UTF-8-SIG",
        "primary_key": "beopjeong_code",
        "row_count": len(rows),
        "level_counts": dict(Counter(r["level"] for r in rows)),
        "gunsan_row_count": len(gunsan),
        "gunsan_level_counts": dict(Counter(r["level"] for r in gunsan)),
        "sido_count": len({r["sido_name"] for r in rows}),
        "code_status": CODE_STATUS,
        "code_status_basis": CODE_STATUS_BASIS,
        "legacy_prefix_45_rows": sum(1 for r in rows if r["beopjeong_code"].startswith("45")),
        "raw_columns": RAW_COLUMNS,
        "columns": FIELDS,
        "notes": "장소 레코드가 아닌 참조 데이터. 장소 건수 합계에 포함하지 않는다.",
    }
    OUT_META.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[Beopjeongdong] 원본 {len(src)} → 정규화 {len(rows)} | 군산 {len(gunsan)}")
    return {
        "dataset": "Beopjeongdong(reference)",
        "input_rows": len(src),
        "clean_rows": len(rows),
        "review_rows": 0,
        "pk_missing": 0,
        "coord_error": 0,
        "time_error": 0,
        "note": f"참조 데이터; 군산={len(gunsan)}; 장소 건수 미포함",
    }


if __name__ == "__main__":
    main()
