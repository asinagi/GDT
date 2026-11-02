"""
군산시 데이터 필터 스크립트(서비스 계층 필터).

정규화된 전국 데이터에서 군산시 레코드를 추출한다. 정규화 전국 데이터와 원천은 변경하지 않는다.

사용
  py -I -X utf8 scripts/filter/filter_gunsan.py                                  # 전부
  py -I -X utf8 scripts/filter/filter_gunsan.py --only tourapi,accessibility     # 일부만

출력
  data/filtered/gunsan/tourapi_gunsan.csv             TourAPI 군산(정규화 행 그대로)
  data/filtered/gunsan/accessibility_gunsan.csv       무장애 군산(정규화 행 그대로)
  data/filtered/gunsan/gunsan_scope_tourapi.csv       TourAPI 후보 전부의 지역 판정 근거·결정·신뢰 수준
  data/filtered/gunsan/gunsan_scope_accessibility.csv 무장애 후보 전부의 지역 판정 근거·결정·신뢰 수준
  data/filtered/gunsan/tourapi_gunsan_source_items.json
        군산 범위·검토 대상 TourAPI 원천 항목(전국 원천에서 그대로 복사). 정제 단계가 원천 속성
        (법정동 코드, 전화, 분류체계)을 읽는다. 전국 원천은 용량 때문에 Git에 없으므로 이 파일을 커밋한다.
  data/filtered/gunsan/foodservice_gunsan.csv         Foodservice 군산(주소 기준, 기존 규칙 그대로)
  data/filtered/gunsan/filter_manifest.json           규칙·입력 해시·건수
  data/review/gunsan_scope_review.csv                 지역 근거가 충돌해 군산 범위에서 뺀 검토 대상

군산 범위 판정(TourAPI·무장애). 근거 세 가지를 따로 판정한다.
  법정동   lDongRegnCd·lDongSignguCd 가 법정동 코드표의 군산시(5213000000) 앞 5자리와 같은가
  주소     주소를 법정동 코드표로 판정한 시군구가 군산시인가(scripts/clean/k1_beopjeong.py)
  구코드   TourAPI 구 지역코드 areacode=37, sigungucode=2 인가
  각 근거는 GUNSAN(군산) / OTHER(다른 지역) / NONE(값 없음·판정 불가) 중 하나다.
  결정
    IN      군산 근거가 1개 이상이고 다른 지역 근거가 없음
            신뢰 high   = 법정동과 주소가 모두 군산
                 medium = 법정동 또는 주소 중 하나만 군산(나머지는 값 없음)
                 low    = 구코드만 군산
    REVIEW  군산 근거와 다른 지역 근거가 함께 있음 → 범위에서 빼고 검토 대상으로 기록(원본 삭제 없음)
  후보는 근거 중 하나라도 군산이거나 주소 문자열에 '군산'이 들어간 레코드다.

Foodservice: address에 "군산시" 포함(기존 규칙, 변경 없음).
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.k1_beopjeong import match_address  # noqa: E402
from scripts.clean.utils import normalize_address  # noqa: E402

NORMALIZED_DIR = ROOT / "data" / "normalized"
RAW_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "data" / "filtered" / "gunsan"
REVIEW_FILE = ROOT / "data" / "review" / "gunsan_scope_review.csv"
MANIFEST = OUTPUT_DIR / "filter_manifest.json"
SOURCE_ITEMS = OUTPUT_DIR / "tourapi_gunsan_source_items.json"
LEGACY_AREA, LEGACY_SIGUNGU = "37", "2"

SCOPE_COLUMNS = [
    "contentid", "title", "address", "contenttypeid",
    "ldong_regn_cd", "ldong_signgu_cd", "areacode", "sigungucode",
    "address_sigungu_code", "address_sigungu_name",
    "evidence_legal", "evidence_address", "evidence_legacy",
    "decision", "confidence", "reason", "in_legacy_rule",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    print(f"  로드: {path.relative_to(ROOT).as_posix()}")
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", low_memory=False)


def gunsan_codes():
    """법정동 코드표에서 군산시 시군구 코드를 찾는다(값을 코드에 박지 않는다)."""
    ref = pd.read_csv(NORMALIZED_DIR / "beopjeongdong_normalized.csv", dtype=str, keep_default_na=False,
                      encoding="utf-8-sig")
    hit = ref[(ref["sigungu_name"] == "군산시") & (ref["level"] == "sigungu")]
    if len(hit) != 1:
        raise SystemExit(f"법정동 코드표에서 군산시 시군구 코드를 하나로 찾지 못함: {len(hit)}건")
    code = hit.iloc[0]["beopjeong_code"]
    names = dict(zip(ref["beopjeong_code"], ref["full_name"]))
    return code, code[:2], code[2:5], names


def judge(item, addr_text, code10, regn, signgu):
    r, s = str(item.get("lDongRegnCd") or "").strip(), str(item.get("lDongSignguCd") or "").strip()
    legal = "NONE" if not (r and s) else ("GUNSAN" if (r, s) == (regn, signgu) else "OTHER")
    a, sg = str(item.get("areacode") or "").strip(), str(item.get("sigungucode") or "").strip()
    legacy = "NONE" if not (a and sg) else ("GUNSAN" if (a, sg) == (LEGACY_AREA, LEGACY_SIGUNGU) else "OTHER")
    addr_code = match_address(normalize_address(addr_text))["k1_sigungu_code"] if addr_text.strip() else ""
    address = "NONE" if not addr_code else ("GUNSAN" if addr_code == code10 else "OTHER")
    ev = {"evidence_legal": legal, "evidence_address": address, "evidence_legacy": legacy}
    pos = [k for k, v in ev.items() if v == "GUNSAN"]
    neg = [k for k, v in ev.items() if v == "OTHER"]
    if pos and neg:
        decision, conf = "REVIEW", ""
        reason = "근거 충돌: 군산=" + "+".join(k.split("_")[1] for k in pos) + ", 다른 지역=" + "+".join(k.split("_")[1] for k in neg)
    elif pos:
        decision = "IN"
        if legal == "GUNSAN" and address == "GUNSAN":
            conf, reason = "high", "법정동·주소 모두 군산"
        elif legal == "GUNSAN" or address == "GUNSAN":
            conf = "medium"
            reason = ("법정동만 군산(주소 판정 불가)" if legal == "GUNSAN" else "주소만 군산(법정동 코드 없음)")
        else:
            conf, reason = "low", "구 지역코드만 군산"
    else:
        decision, conf, reason = "OUT", "", "군산 근거 없음"
    return ev, addr_code, decision, conf, reason


def scope_dataset(name, items, normalized, code10, regn, signgu, names):
    """후보 판정 → (scope 행 목록, IN id 목록, REVIEW id 목록)."""
    norm_addr = dict(zip(normalized["source_id"], normalized["address"]))
    rows = []
    for it in items:
        cid = str(it.get("contentid"))
        addr = norm_addr.get(cid, f"{it.get('addr1', '')} {it.get('addr2', '')}".strip())
        maybe = ("군산" in addr or (str(it.get("lDongRegnCd")), str(it.get("lDongSignguCd"))) == (regn, signgu)
                 or (str(it.get("areacode")), str(it.get("sigungucode"))) == (LEGACY_AREA, LEGACY_SIGUNGU))
        if not maybe:
            continue
        ev, addr_code, decision, conf, reason = judge(it, addr, code10, regn, signgu)
        if decision == "OUT":
            continue
        rows.append({
            "contentid": cid, "title": it.get("title", ""), "address": addr,
            "contenttypeid": str(it.get("contenttypeid") or ""),
            "ldong_regn_cd": str(it.get("lDongRegnCd") or ""), "ldong_signgu_cd": str(it.get("lDongSignguCd") or ""),
            "areacode": str(it.get("areacode") or ""), "sigungucode": str(it.get("sigungucode") or ""),
            "address_sigungu_code": addr_code, "address_sigungu_name": names.get(addr_code, ""),
            **ev, "decision": decision, "confidence": conf, "reason": reason,
            "in_legacy_rule": "Y" if ev["evidence_legacy"] == "GUNSAN" else "N",
        })
    rows.sort(key=lambda r: (r["decision"], r["contentid"]))
    ids_in = [r["contentid"] for r in rows if r["decision"] == "IN"]
    ids_review = [r["contentid"] for r in rows if r["decision"] == "REVIEW"]
    dup = [k for k, n in Counter(r["contentid"] for r in rows).items() if n > 1]
    if dup:
        raise SystemExit(f"[{name}] 원천에 contentid 중복: {dup[:5]}")
    return rows, ids_in, ids_review


def run_scope(only):
    code10, regn, signgu, names = gunsan_codes()
    print(f"\n군산 시군구 코드(법정동 코드표): {code10} → lDongRegnCd={regn}, lDongSignguCd={signgu}")
    specs = {
        "tourapi": ("TourAPI", RAW_DIR / "tourapi" / "tourapi_all.json",
                    NORMALIZED_DIR / "tourapi_normalized.csv", "tourapi_gunsan.csv"),
        "accessibility": ("Accessibility", RAW_DIR / "accessibility" / "accessibility_list.json",
                          NORMALIZED_DIR / "accessibility_normalized.csv", "accessibility_gunsan.csv"),
    }
    results, review_rows = {}, []
    for key in [k for k in ("tourapi", "accessibility") if k in only]:
        label, raw_path, norm_path, out_name = specs[key]
        print(f"\n[{label}]")
        if not raw_path.exists():
            raise SystemExit(f"전국 원천 없음: {raw_path.relative_to(ROOT).as_posix()} — README 4장의 수집 방법으로 먼저 받는다.")
        with open(raw_path, encoding="utf-8-sig") as f:
            items = json.load(f)["items"]
        normalized = read_csv(norm_path)
        rows, ids_in, ids_review = scope_dataset(label, items, normalized, code10, regn, signgu, names)

        in_set = set(ids_in)
        out = normalized[normalized["source_id"].isin(in_set)].copy()
        missing_norm = in_set - set(out["source_id"])
        if missing_norm or out["source_id"].duplicated().any():
            raise SystemExit(f"[{label}] 정규화본과 원천의 식별자 불일치: 정규화에 없음 {sorted(missing_norm)[:5]}")
        out.to_csv(OUTPUT_DIR / out_name, index=False, encoding="utf-8-sig")
        pd.DataFrame(rows, columns=SCOPE_COLUMNS).to_csv(OUTPUT_DIR / f"gunsan_scope_{key}.csv",
                                                         index=False, encoding="utf-8-sig")
        legacy_in = {r["contentid"] for r in rows if r["in_legacy_rule"] == "Y"}
        for r in rows:
            if r["decision"] == "REVIEW":
                review_rows.append({"dataset": label, **r})
        conf = Counter(r["confidence"] for r in rows if r["decision"] == "IN")
        results[key] = {
            "source": norm_path.relative_to(ROOT).as_posix(),
            "evidence_source": raw_path.relative_to(ROOT).as_posix(),
            "evidence_source_sha256": sha256(raw_path),
            "output": (OUTPUT_DIR / out_name).relative_to(ROOT).as_posix(),
            "scope_file": f"data/filtered/gunsan/gunsan_scope_{key}.csv",
            "total_rows": len(normalized),
            "gunsan_rows": len(out),
            "review_rows": len(ids_review),
            "confidence": dict(sorted(conf.items())),
            "legacy_rule_rows": len(legacy_in),
            "recovered_vs_legacy_rule": len(in_set - legacy_in),
            "legacy_rule_rows_moved_to_review": len(legacy_in - in_set),
            "filter": "법정동 코드·주소·구 지역코드 세 근거 판정. 군산 근거가 있고 다른 지역 근거가 없으면 포함, 충돌하면 검토",
        }
        print(f"  전국 {len(normalized):,}건 → 군산 {len(out):,}건 (신뢰 {dict(conf)}) | 검토 {len(ids_review)}건 | "
              f"구 규칙 대비 복구 {len(in_set - legacy_in)}건, 구 규칙 포함이었으나 검토로 이동 {len(legacy_in - in_set)}건")

        if key == "tourapi":
            keep = in_set | set(ids_review)
            src_items = sorted((i for i in items if str(i.get("contentid")) in keep), key=lambda i: str(i["contentid"]))
            with open(SOURCE_ITEMS, "w", encoding="utf-8", newline="\n") as f:
                json.dump({
                    "source": raw_path.relative_to(ROOT).as_posix(),
                    "source_sha256": results[key]["evidence_source_sha256"],
                    "note": "군산 범위(IN)와 검토 대상(REVIEW) TourAPI 원천 항목. 전국 원천에서 값 변경 없이 복사했다.",
                    "count": len(src_items),
                    "items": src_items,
                }, f, ensure_ascii=False, indent=1)
            results[key]["source_items_file"] = SOURCE_ITEMS.relative_to(ROOT).as_posix()

    if review_rows or REVIEW_FILE.exists():
        old = []
        if REVIEW_FILE.exists():
            old = [r for r in pd.read_csv(REVIEW_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
                   .to_dict("records") if r["dataset"].lower() not in only]
        pd.DataFrame(old + review_rows, columns=["dataset"] + SCOPE_COLUMNS).to_csv(
            REVIEW_FILE, index=False, encoding="utf-8-sig")
    return results


def run_foodservice():
    food_src = NORMALIZED_DIR / "foodservice_normalized.csv"
    if not food_src.exists():
        print("\n[Foodservice] 파일 없음 — 건너뜀")
        return None
    print("\n[Foodservice]")
    df = read_csv(food_src)
    filtered = df[df["address"].astype(str).str.contains("군산시", na=False)].copy()
    out = OUTPUT_DIR / "foodservice_gunsan.csv"
    filtered.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"  전국: {len(df):,}건  →  군산시: {len(filtered):,}건")
    return {
        "source": food_src.relative_to(ROOT).as_posix(),
        "output": out.relative_to(ROOT).as_posix(),
        "total_rows": len(df),
        "gunsan_rows": len(filtered),
        "filter": "address contains '군산시'",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="tourapi,accessibility,foodservice",
                    help="쉼표로 구분: tourapi, accessibility, foodservice")
    only = {x.strip().lower() for x in ap.parse_args().only.split(",") if x.strip()}
    if not only <= {"tourapi", "accessibility", "foodservice"}:
        raise SystemExit(f"알 수 없는 대상: {only}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    manifest = {}
    if MANIFEST.exists():
        with open(MANIFEST, encoding="utf-8") as f:
            manifest = json.load(f)
    datasets = manifest.get("datasets", {})
    datasets.update(run_scope(only))
    if "foodservice" in only:
        fs = run_foodservice()
        if fs:
            datasets["foodservice"] = fs
    for v in datasets.values():  # 경로 표기를 슬래시로 통일
        for k in ("source", "output"):
            if k in v:
                v[k] = v[k].replace("\\", "/")

    manifest = {
        "target": "군산시(전북특별자치도). 법정동 시군구 코드는 법정동 코드표에서 찾는다",
        "generated_at": date.today().isoformat(),
        "datasets": datasets,
        "review_file": REVIEW_FILE.relative_to(ROOT).as_posix(),
        "note": ("이 파일들은 전국 정규화 데이터의 서비스 계층 필터 결과다. 원본 전국 데이터(data/raw/, data/normalized/)는 "
                 "변경되지 않는다. TourAPI·무장애 판정 규칙은 scripts/filter/filter_gunsan.py 머리말에 있다."),
    }
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"\n매니페스트: {MANIFEST.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
