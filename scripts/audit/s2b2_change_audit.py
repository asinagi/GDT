"""
scripts/audit/s2b2_change_audit.py
-----------------------------------
S2-B2 변경 감사. 기준 커밋(S2-B1 완료 7839725)과 지금 작업본의 data/ 아래 파일을 비교한다.

  logs/s2b2_legacy/data_file_hashes.csv                  data/ 아래 파일 전부: 기준·현재 git blob, 변경 여부, 예정된 변경인지
  logs/s2b2_legacy/data_file_changes.csv                 바뀐 파일의 행·열·셀 변경 요약과 원인
  logs/s2b2_legacy/accessibility_region_code_changes.csv 지역코드가 바뀐 무장애 정규화 행(원천 값·군산 필터본 포함 여부)

예정되지 않은 변경(원본 변조, 정제본·계약 산출물의 의도하지 않은 변경)이 있으면 종료코드 1.
사용: py -I -X utf8 scripts/audit/s2b2_change_audit.py [--base 7839725]
"""

import argparse
import csv
import io
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "logs" / "s2b2_legacy"
NORM = "data/normalized/accessibility_normalized.csv"
FILT = "data/filtered/gunsan/accessibility_gunsan.csv"
REGION = ["area_code", "sigungu_code", "ldong_regn_cd", "ldong_signgu_cd"]
# 예정된 변경 → 원인. 여기 없는 data/ 파일이 바뀌면 FAIL이다.
EXPECTED = {
    NORM: "M8 지역코드 분리: 구 지역코드가 빈 5,637행의 area_code·sigungu_code에 들어 있던 법정동 코드를 빈 값으로, "
          "법정동 코드는 ldong_regn_cd·ldong_signgu_cd 열에 원천 값 그대로",
    FILT: "M8: 정규화 행을 그대로 복사하는 군산 필터본 재생성(같은 변경이 군산 46행에 적용, 열 2개 추가)",
    "data/filtered/gunsan/filter_manifest.json": "M8 필터 재실행: generated_at 날짜만 바뀜",
    "data/review/accessibility_review.csv": "M8: 입력 열을 따르는 빈 검토 파일의 헤더에 열 2개 추가(데이터 행 0)",
    "data/metadata/accessibility_metadata.json": "M8 메타데이터 재생성: 열 목록, 체계별 지역 분포, 결측 집계를 표준 열 이름으로, "
                                                 "2026-10-13 이후 상세 수집(979→1,003) 반영. dataset_id·retrieved_at 유지",
    "data/metadata/datasets.csv": "M8: 무장애 정규화본 SHA-256 기록 갱신(무장애 행 notes만)",
    "data/contract/manifest.json": "M9: 출력에 구형 ID 대응표 추가, migration_steps에 M9",
    "data/contract/legacy/canonical_place_id_map.csv": "M9 신규: 구형 canonical_place_id → 공식 장소 대응표",
    "data/mapped/README.md": "M9 신규: 구형 산출물 안내",
}
KEYS = {NORM: "source_id", FILT: "source_id", "data/review/accessibility_review.csv": "source_id",
        "data/metadata/datasets.csv": "dataset_id", "data/contract/legacy/canonical_place_id_map.csv": None}


def git(*args) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def base_blobs(base) -> dict:
    out = {}
    for line in git("-c", "core.quotepath=false", "ls-tree", "-r", base, "--", "data").decode("utf-8").splitlines():
        meta, path = line.split("\t", 1)
        out[path] = meta.split()[2]
    return out


def current_blobs() -> dict:
    """작업본 파일을 git add와 같은 변환(줄바꿈 등)으로 해시한다. 추적 파일과 새 파일 모두."""
    paths = git("-c", "core.quotepath=false", "ls-files", "--cached", "--others", "--exclude-standard", "--", "data")
    paths = [p for p in paths.decode("utf-8").splitlines() if (ROOT / p).exists()]
    out = {}
    for i in range(0, len(paths), 200):
        chunk = paths[i:i + 200]
        hashes = git("hash-object", "--", *chunk).decode("utf-8").split()
        out.update(zip(chunk, hashes))
    return out


def rows_of(text: str) -> list:
    return list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))


def describe(path, base) -> dict:
    """바뀐 파일의 행·열·셀 변경 요약."""
    new_text = (ROOT / path).read_bytes().decode("utf-8")
    try:
        old_text = git("show", f"{base}:{path}").decode("utf-8")
    except subprocess.CalledProcessError:
        old_text = None
    if path.endswith(".json"):
        new = json.loads(new_text)
        old = json.loads(old_text) if old_text is not None else {}
        keys = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
        return {"rows_before": "", "rows_after": "", "columns_added": "", "columns_removed": "",
                "changed_cells": f"바뀐 최상위 키 {keys}"}
    if not path.endswith(".csv"):
        return {"rows_before": "", "rows_after": "", "columns_added": "", "columns_removed": "",
                "changed_cells": "새 문서" if old_text is None else "문서 변경"}
    new = rows_of(new_text)
    old = rows_of(old_text) if old_text is not None else []
    new_cols = list(new[0]) if new else next(csv.reader(io.StringIO(new_text.lstrip("﻿"))))
    old_cols = (list(old[0]) if old else next(csv.reader(io.StringIO(old_text.lstrip("﻿"))))) if old_text else []
    key = KEYS.get(path)
    cells = Counter()
    if old and key:
        by_key = {r[key]: r for r in old}
        for r in new:
            o = by_key.get(r[key])
            for c in old_cols:
                if o is not None and c in r and r[c] != o[c]:
                    cells[c] += 1
    return {"rows_before": len(old) if old_text is not None else "", "rows_after": len(new),
            "columns_added": ";".join(c for c in new_cols if c not in old_cols),
            "columns_removed": ";".join(c for c in old_cols if c not in new_cols),
            "changed_cells": "; ".join(f"{c} {n:,}" for c, n in sorted(cells.items())) if old_text else "새 파일"}


def region_changes(base) -> list:
    with open(ROOT / "data/raw/accessibility/accessibility_list.json", encoding="utf-8-sig") as f:
        raw = {str(i["contentid"]): i for i in json.load(f)["items"]}
    old = {r["source_id"]: r for r in rows_of(git("show", f"{base}:{NORM}").decode("utf-8"))}
    gunsan = {r["source_id"] for r in rows_of((ROOT / FILT).read_bytes().decode("utf-8"))}
    out = []
    for r in rows_of((ROOT / NORM).read_bytes().decode("utf-8")):
        o = old[r["source_id"]]
        if (o["area_code"], o["sigungu_code"]) == (r["area_code"], r["sigungu_code"]):
            continue
        i = raw[r["source_id"]]
        out.append({"source_id": r["source_id"], "area_code_before": o["area_code"], "area_code_after": r["area_code"],
                    "sigungu_code_before": o["sigungu_code"], "sigungu_code_after": r["sigungu_code"],
                    "raw_areacode": str(i.get("areacode") or ""), "raw_sigungucode": str(i.get("sigungucode") or ""),
                    "raw_lDongRegnCd": str(i.get("lDongRegnCd") or ""), "raw_lDongSignguCd": str(i.get("lDongSignguCd") or ""),
                    "ldong_regn_cd_after": r["ldong_regn_cd"], "ldong_signgu_cd_after": r["ldong_signgu_cd"],
                    "in_gunsan_filtered": "Y" if r["source_id"] in gunsan else "N",
                    "cause": "구 지역코드가 원천에 없어 법정동 코드로 채웠던 값(S2-B2 전)을 빈 값으로"})
    return out


def write(name, rows, fields):
    with open(LOG / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="7839725")
    base = ap.parse_args().base
    LOG.mkdir(parents=True, exist_ok=True)
    before, now = base_blobs(base), current_blobs()
    rows, changes = [], []
    for path in sorted(set(before) | set(now)):
        changed = before.get(path) != now.get(path)
        expected = path in EXPECTED
        rows.append({"path": path, "base_blob": before.get(path, ""), "current_blob": now.get(path, ""),
                     "changed": "Y" if changed else "N",
                     "verdict": ("EXPECTED_CHANGE" if expected else "UNEXPECTED_CHANGE") if changed
                     else ("EXPECTED_BUT_UNCHANGED" if expected else "UNCHANGED")})
        if changed:
            changes.append({"path": path, "status": "ADDED" if path not in before else "DELETED" if path not in now
                            else "MODIFIED", **(describe(path, base) if path in now else {}),
                            "cause": EXPECTED.get(path, "예정되지 않은 변경")})
    write("data_file_hashes.csv", rows, ["path", "base_blob", "current_blob", "changed", "verdict"])
    write("data_file_changes.csv", changes, ["path", "status", "rows_before", "rows_after", "columns_added",
                                             "columns_removed", "changed_cells", "cause"])
    region = region_changes(base)
    write("accessibility_region_code_changes.csv", region, list(region[0]) if region else ["source_id"])
    verdicts = Counter(r["verdict"] for r in rows)
    groups = Counter((r["path"].split("/")[1], r["changed"]) for r in rows)
    print(f"기준 {base} 대비 data/ 파일 {len(rows)}개: {dict(sorted(verdicts.items()))}")
    print(f"  폴더별(변경 여부): {dict(sorted(groups.items()))}")
    for c in changes:
        print(f"  {c['status']:8s} {c['path']}: {c.get('changed_cells', '')} | {c['cause'][:60]}")
    print(f"  지역코드가 바뀐 무장애 정규화 행 {len(region):,}(군산 필터본 {sum(r['in_gunsan_filtered'] == 'Y' for r in region)})")
    bad = verdicts["UNEXPECTED_CHANGE"] + verdicts["EXPECTED_BUT_UNCHANGED"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
