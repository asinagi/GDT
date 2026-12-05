"""P0-C 식품접객업 18,404 ↔ 18,402 (2행) 차이와 18,404 = 5,975 + 12,051 + 378 분할.

모든 비교는 행 수가 아니라 키 집합(BSN_LCNS_LEDG_NO)으로 한다. 행 번호는 '그 파일의 물리 행'을 가리킬 때만 쓴다.
전국 원천·전국 정규화 파일(Git 제외, 수백 MB)은 한 줄씩 읽고 필요한 키만 남긴다. 없으면 해당 단계 NOT_VERIFIED.
대표자명(PRSDNT_NM)·전화(TELNO)는 읽지도 출력하지도 않는다.

출력: evidence/foodservice_file_counts.csv, evidence/foodservice_row_difference.csv, evidence/foodservice_partition.csv,
      checks/audit_foodservice_rows.json
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import BASE, EVID, RDF_TYPE, ROOT, VOC, WORKBOOK, Checks, load_graph, nfc_ws, rel, sha256, write_csv  # noqa: E402

csv.field_size_limit(10_000_000)
F = {
    "raw_nationwide": ROOT / "data/raw/foodservice/foodservice_raw.csv",
    "raw_gunsan": ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv",
    "norm_nationwide": ROOT / "data/normalized/foodservice_normalized.csv",
    "filtered_gunsan": ROOT / "data/filtered/gunsan/foodservice_gunsan.csv",
    "excluded": ROOT / "data/review/foodservice_excluded.csv",
    "coord_hold": ROOT / "data/review/foodservice_coord_hold.csv",
    "clean": ROOT / "data/clean/foodservice.csv",
    "norm_gunsan": ROOT / "data/normalized/foodservice_gunsan_normalized.csv",
    "contract_records": ROOT / "data/contract/source_records.csv",
}
KEYCOL = {"raw_nationwide": "BSN_LCNS_LEDG_NO", "raw_gunsan": "BSN_LCNS_LEDG_NO", "norm_nationwide": "source_id", "filtered_gunsan": "source_id",
          "excluded": "BSN_LCNS_LEDG_NO", "coord_hold": "BSN_LCNS_LEDG_NO", "clean": "content_id", "norm_gunsan": "source_id",
          "contract_records": "source_id"}
KEEP = {"LOCP_ADDR", "INSTT_NM", "INDUTY_NM", "CLSBIZ_DT", "BSSH_NM", "PRMS_DT", "address", "business_status", "closed_date", "name",
        "excl_reason", "hold_reason", "kept_in_clean", "content_id", "source", "source_id", "BSN_LCNS_LEDG_NO"}
GUNSAN = "군산시"


def scan(name, want_rows=None, row_filter=None):
    """(행 수, 키→[물리 행 번호], 선택 행 dict). want_rows: 원본 행을 남길 키 집합. row_filter(row)→True면 행 보관."""
    p = F[name]
    keys, rows, n = {}, {}, 0
    kc = KEYCOL[name]
    with open(p, encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            n += 1
            if name == "contract_records" and r.get("source") != "foodservice":
                n -= 1
                continue
            k = (r.get(kc) or "").strip()
            keys.setdefault(k, []).append(i)
            if (want_rows and k in want_rows) or (row_filter and row_filter(r)):
                rows.setdefault(k, []).append((i, {c: v for c, v in r.items() if c in KEEP}))
    return n, keys, rows


def service_set():
    """서비스 업종: 어휘표 '클래스 매핑' 시트의 '식품접객업 X' 원천 분류(코드에서 가져오지 않음)."""
    import openpyxl
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True, read_only=True)
    out = set()
    for r in wb["클래스 매핑"].iter_rows(min_row=3, max_row=14, values_only=True):
        m = re.search(r"식품접객업 (\S+)", str(r[3] or ""))
        if m:
            out.add(m.group(1))
    return out


def main():
    ck = Checks("audit_foodservice_rows")
    counts, keysets, extra = [], {}, {}
    present = {k: p.exists() for k, p in F.items()}

    # 1) 군산 원천 18,404: 전 행 보관(작은 파일)
    n, keys, rows = scan("raw_gunsan", row_filter=lambda r: True)
    keysets["raw_gunsan"] = keys
    raw_rows = rows
    # 2) 전국 원천: 군산 판정 세 가지(주소만·기관만·둘 중 하나)
    sel = {"addr": set(), "instt": set(), "either": set()}
    nat_lines = {}
    if present["raw_nationwide"]:
        nn = 0
        with open(F["raw_nationwide"], encoding="utf-8-sig", newline="") as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                nn += 1
                k = (r.get("BSN_LCNS_LEDG_NO") or "").strip()
                a = GUNSAN in (r.get("LOCP_ADDR") or "")
                b = GUNSAN in (r.get("INSTT_NM") or "")
                if a:
                    sel["addr"].add(k)
                if b:
                    sel["instt"].add(k)
                if a or b:
                    sel["either"].add(k)
                    nat_lines.setdefault(k, []).append(i)
        extra["raw_nationwide_rows"] = nn
    # 3) 전국 정규화: 필터 규칙(address에 '군산시') 재현
    norm_addr = set()
    norm_lines, norm_rows_keep = {}, {}
    if present["norm_nationwide"]:
        nn = 0
        with open(F["norm_nationwide"], encoding="utf-8-sig", newline="") as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                nn += 1
                k = (r.get("source_id") or "").strip()
                if k in keysets["raw_gunsan"]:
                    norm_lines.setdefault(k, []).append(i)
                    norm_rows_keep[k] = {c: r.get(c, "") for c in ("address", "business_status", "closed_date")}
                if GUNSAN in (r.get("address") or ""):
                    norm_addr.add(k)
        extra["norm_nationwide_rows"] = nn
    for name in ("filtered_gunsan", "excluded", "coord_hold", "clean", "norm_gunsan", "contract_records"):
        n2, k2, r2 = scan(name, row_filter=(lambda r: True) if name in ("excluded", "coord_hold") else None)
        keysets[name] = k2
        if name == "excluded":
            excl_rows = r2
        if name == "coord_hold":
            hold_rows = r2
    for name, p in F.items():
        if not p.exists():
            counts.append({"file": rel(p), "role": name, "exists": False})
            continue
        if name == "raw_nationwide":
            nrow, nuniq, ndup, nmiss = extra.get("raw_nationwide_rows"), "", "", ""
            note = f"전국 파일: 키 집합은 군산 판정 행만 보관(주소만 {len(sel['addr'])}, 기관만 {len(sel['instt'])}, 둘 중 하나 {len(sel['either'])})"
        elif name == "norm_nationwide":
            nrow, nuniq, ndup, nmiss = extra.get("norm_nationwide_rows"), "", "", ""
            note = f"전국 정규화: address에 '군산시' {len(norm_addr)}행"
        else:
            ks = keysets[name]
            nrow = sum(len(v) for v in ks.values())
            nuniq = len([k for k in ks if k])
            ndup = sum(1 for k, v in ks.items() if k and len(v) > 1)
            nmiss = len(ks.get("", []))
            note = ""
        counts.append({"file": rel(p), "role": name, "exists": True, "bytes": p.stat().st_size, "sha256": sha256(p), "key_column": KEYCOL[name],
                       "rows": nrow, "unique_keys": nuniq, "duplicate_keys": ndup, "missing_key_rows": nmiss, "note": note})
    write_csv(EVID / "foodservice_file_counts.csv", counts,
              ["file", "role", "exists", "bytes", "sha256", "key_column", "rows", "unique_keys", "duplicate_keys", "missing_key_rows", "note"])

    G = set(keysets["raw_gunsan"]) - {""}
    Fk = set(keysets["filtered_gunsan"]) - {""}
    ck.add("FS-01", "군산 원천 행·고유 키", "PASS" if (len(G), sum(len(v) for v in keysets["raw_gunsan"].values())) == (18404, 18404) else "FAIL",
           "data/raw/foodservice/foodservice_gunsan_raw.csv", f"행 {sum(len(v) for v in keysets['raw_gunsan'].values())} · 고유 키 {len(G)}", "18,404 · 18,404",
           "evidence/foodservice_file_counts.csv")
    ck.add("FS-02", "필터 기록 파일(18,402) 행·고유 키", "PASS" if len(Fk) == 18402 else "FAIL", "data/filtered/gunsan/foodservice_gunsan.csv", len(Fk), 18402,
           "evidence/foodservice_file_counts.csv")
    if present["raw_nationwide"]:
        ck.add("FS-03", "전국 원천에서 '주소 또는 기관명에 군산시' 재현 = 군산 원천 키 집합", "PASS" if sel["either"] == G else "FAIL",
               f"전국 원천 {extra['raw_nationwide_rows']:,}행", f"재현 {len(sel['either'])} · 차이 {len(sel['either'] ^ G)}", "18,404 · 차이 0",
               "evidence/foodservice_row_difference.csv", "commit 950a547의 다운로드 스크립트 조건(주소 OR 기관명)과 같은 결과인지 키로 확인")
        ck.add("FS-04", "전국 원천에서 '주소에 군산시'만 재현", "INFO", f"전국 원천 {extra['raw_nationwide_rows']:,}행", len(sel["addr"]),
               evidence="evidence/foodservice_row_difference.csv")
    else:
        ck.add("FS-03", "전국 원천 재현", "NOT_VERIFIED", "", "전국 원천 파일 없음(Git 제외)", evidence="evidence/foodservice_file_counts.csv")
    if present["norm_nationwide"]:
        ck.add("FS-05", "전국 정규화에서 필터 규칙(address에 '군산시') 재현 = 필터 기록 키 집합", "PASS" if norm_addr == Fk else "FAIL",
               f"전국 정규화 {extra['norm_nationwide_rows']:,}행", f"재현 {len(norm_addr)} · 차이 {len(norm_addr ^ Fk)}", "18,402 · 차이 0",
               "evidence/foodservice_row_difference.csv")
    diff = sorted(G - Fk)
    extra_f = sorted(Fk - G)
    ck.add("FS-06", "군산 원천 − 필터 기록(키 차집합)", "INFO", "키 집합", f"{len(diff)}건: {', '.join(diff)} · 반대 방향 {len(extra_f)}건",
           evidence="evidence/foodservice_row_difference.csv")

    # 정제 규칙 재구현(순서: PK 결측 → 폐업 → 업종 밖 → 같은 PK 앞 행)
    svc = service_set()
    status = {}
    kept_by_key = {}
    reasons = Counter()
    with open(F["raw_gunsan"], encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            k = (r.get("BSN_LCNS_LEDG_NO") or "").strip()
            if not k:
                status[("", i)] = "R01_no_pk"
                reasons["R01_no_pk"] += 1
            elif (r.get("CLSBIZ_DT") or "").strip():
                status[(k, i)] = "SCOPE_closed"
                reasons["SCOPE_closed"] += 1
            elif unicodedata.normalize("NFC", re.sub(r"\s+", " ", (r.get("INDUTY_NM") or "").strip())) not in svc:
                status[(k, i)] = "SCOPE_induty_not_in_service_set"
                reasons["SCOPE_induty_not_in_service_set"] += 1
            elif "군산시" not in (r.get("LOCP_ADDR") or ""):
                # 2026-12-04 추가 규칙(승인된 결정): 소재지 주소에 군산시가 없으면 포함하지 않고 보류 파일로 보낸다.
                status[(k, i)] = "SCOPE_address_hold"
                reasons["SCOPE_address_hold"] += 1
            else:
                if k in kept_by_key:
                    status[kept_by_key[k]] = "R06_dup_earlier"
                    reasons["R06_dup_earlier"] += 1
                    reasons["CLEAN"] -= 1
                kept_by_key[k] = (k, i)
                status[(k, i)] = "CLEAN"
                reasons["CLEAN"] += 1
    my_clean = {k for (k, i), s in status.items() if s == "CLEAN"}
    C = set(keysets["clean"]) - {""}
    ex_keys = {k: [x[1]["excl_reason"] for x in v] for k, v in excl_rows.items()}
    ex_reason = Counter(r for v in ex_keys.values() for r in v)
    my_closed = {k for (k, i), s in status.items() if s == "SCOPE_closed"}
    my_ind = {k for (k, i), s in status.items() if s == "SCOPE_induty_not_in_service_set"}
    file_closed = {k for k, v in ex_keys.items() if "SCOPE_closed" in v}
    file_ind = {k for k, v in ex_keys.items() if "SCOPE_induty_not_in_service_set" in v}
    part = [
        {"stage": "군산 원천", "file": rel(F["raw_gunsan"]), "count": len(G), "rule": "", "reproduced": len(G), "key_set_equal": True},
        {"stage": "PK 결측(R01)", "file": rel(F["excluded"]), "count": ex_reason["R01_no_pk"], "rule": "BSN_LCNS_LEDG_NO 빈 값",
         "reproduced": reasons["R01_no_pk"], "key_set_equal": ex_reason["R01_no_pk"] == reasons["R01_no_pk"]},
        {"stage": "폐업(SCOPE_closed)", "file": rel(F["excluded"]), "count": len(file_closed), "rule": "CLSBIZ_DT 값 있음", "reproduced": len(my_closed),
         "key_set_equal": file_closed == my_closed},
        {"stage": "업종 밖(SCOPE_induty)", "file": rel(F["excluded"]), "count": len(file_ind), "rule": f"INDUTY_NM ∉ {sorted(svc)}(어휘표 클래스 매핑)",
         "reproduced": len(my_ind), "key_set_equal": file_ind == my_ind},
        {"stage": "같은 PK 앞 행(R06)", "file": rel(F["excluded"]), "count": ex_reason["R06_dup_earlier"], "rule": "같은 키 뒤 행을 남김",
         "reproduced": reasons["R06_dup_earlier"], "key_set_equal": ex_reason["R06_dup_earlier"] == reasons["R06_dup_earlier"]},
        {"stage": "정제본(clean)", "file": rel(F["clean"]), "count": len(C), "rule": "위 제외 뒤 남은 행", "reproduced": len(my_clean), "key_set_equal": C == my_clean},
    ]
    gph = load_graph(False)
    gplaces = {s.rsplit("/", 1)[1] for s, o in gph.pidx[RDF_TYPE]
               if o == ("I", VOC + "Place") and s.startswith(BASE + "place/foodservice/")}
    gsrc = {s.rsplit("/", 1)[1] for s in gph.spo if re.match(re.escape(BASE) + r"source/foodservice/[^/]+$", s)}
    part.append({"stage": "그래프 장소(place/foodservice/*)", "file": "data/rdf/gdt.ttl", "count": len(gplaces), "rule": "rdf:type kogdt:Place",
                 "reproduced": len(gplaces), "key_set_equal": gplaces == C})
    part.append({"stage": "그래프 원천 레코드(source/foodservice/*)", "file": "data/rdf/gdt.ttl", "count": len(gsrc), "rule": "", "reproduced": len(gsrc),
                 "key_set_equal": gsrc == C})
    hold = set(hold_rows)
    part.append({"stage": "좌표 보류(coord_hold, clean 안)", "file": rel(F["coord_hold"]), "count": len(hold), "rule": "좌표 결측·이상(R02) — clean에 남김",
                 "reproduced": len(hold & C), "key_set_equal": hold <= C})
    write_csv(EVID / "foodservice_partition.csv", part, ["stage", "file", "count", "rule", "reproduced", "key_set_equal"])
    disjoint = not (C & file_closed) and not (C & file_ind) and not (file_closed & file_ind)
    union_ok = (C | file_closed | file_ind | {k for k, v in ex_keys.items()}) == G
    ck.add("FS-07", "18,404 = 정제 5,975 + 폐업 12,051 + 업종 밖 378(서로소·합집합)", "PASS" if (len(C), len(file_closed), len(file_ind)) == (5975, 12051, 378)
           and disjoint and union_ok and len(C) + len(file_closed) + len(file_ind) == len(G) else "FAIL", 18404,
           f"{len(C)} + {len(file_closed)} + {len(file_ind)} = {len(C) + len(file_closed) + len(file_ind)} · 서로소 {disjoint} · 합집합=원천 {union_ok} · "
           f"R01 {ex_reason['R01_no_pk']} · R06 {ex_reason['R06_dup_earlier']}", "5,975 + 12,051 + 378 = 18,404", "evidence/foodservice_partition.csv")
    ck.add("FS-08", "정제 규칙 독립 재현(키 집합 일치)", "PASS" if all(p_["key_set_equal"] for p_ in part[:6]) else "FAIL", "6단계",
           ", ".join(f"{p_['stage']} {p_['reproduced']}" for p_ in part[:6]), evidence="evidence/foodservice_partition.csv")
    ck.add("FS-09", "그래프 식품접객업 장소·원천 레코드 = 정제본 키", "PASS" if gplaces == C and gsrc == C else "FAIL", len(C),
           f"장소 {len(gplaces)} · 원천 레코드 {len(gsrc)} · 차이 {len(gplaces ^ C)}/{len(gsrc ^ C)}", "5,975 · 차이 0", "evidence/foodservice_partition.csv")

    # 2건 상세
    nongunsan_addr = sorted(k for k, v in raw_rows.items() for _, r in v if GUNSAN not in (r.get("LOCP_ADDR") or ""))
    det = []
    for k in sorted(set(diff) | set(nongunsan_addr)):
        for line, r in raw_rows.get(k, []):
            st = [s for (kk, i), s in status.items() if kk == k and i == line]
            det.append({
                "BSN_LCNS_LEDG_NO": k, "raw_file": rel(F["raw_gunsan"]), "raw_gunsan_line": line,
                "raw_nationwide_line": ",".join(map(str, nat_lines.get(k, []))) if present["raw_nationwide"] else "NOT_VERIFIED(파일 없음)",
                "BSSH_NM": r.get("BSSH_NM", ""), "INDUTY_NM": r.get("INDUTY_NM", ""), "LOCP_ADDR": r.get("LOCP_ADDR", ""), "INSTT_NM": r.get("INSTT_NM", ""),
                "CLSBIZ_DT_present": bool((r.get("CLSBIZ_DT") or "").strip()),
                "filter_address_contains_군산시": GUNSAN in (r.get("LOCP_ADDR") or ""), "filter_instt_contains_군산시": GUNSAN in (r.get("INSTT_NM") or ""),
                "in_raw_selection_addr_only": k in sel["addr"] if present["raw_nationwide"] else "",
                "in_raw_selection_either": k in sel["either"] if present["raw_nationwide"] else "",
                "norm_nationwide_line": ",".join(map(str, norm_lines.get(k, []))), "norm_address": norm_rows_keep.get(k, {}).get("address", ""),
                "in_filtered_18402": k in Fk, "in_set_difference": k in diff,
                "audit_rule_status": st[0] if st else "", "excluded_file_reason": ";".join(ex_keys.get(k, [])), "in_clean": k in C,
                "in_graph_place": k in gplaces,
                "conclusion": ("군산 원천에는 있고 필터 기록에는 없는 2건 중 하나. 원천 추출이 '주소 또는 기관명(INSTT_NM)에 군산시'였고 필터 기록은 '주소에 군산시'만 써서 생긴 차이. "
                               + ("폐업으로 정제에서 빠져 그래프에 없음" if st and st[0] == "SCOPE_closed" else
                                  "업종 밖으로 정제에서 빠져 그래프에 없음" if st and st[0].startswith("SCOPE_induty") else
                                  "정제본·그래프에 들어 있음(군산 밖 주소)" if k in C else ""))
                if k in diff else "주소에 군산시가 없지만 차집합에는 없음"})
    write_csv(EVID / "foodservice_row_difference.csv", det, list(det[0].keys()) if det else ["BSN_LCNS_LEDG_NO"])
    same = set(diff) == set(nongunsan_addr)
    ck.add("FS-10", "차집합 2건 = 군산 원천 중 주소에 군산시 없는 행(키로 동일성 확인)", "PASS" if same and len(diff) == 2 else "FAIL", "키 집합",
           f"차집합 {diff} · 주소 비군산 {nongunsan_addr}", "같은 2건", "evidence/foodservice_row_difference.csv",
           "같은 두 건임을 키로 확인했다. 원인: 추출 조건(주소 OR 기관명) ≠ 필터 기록 조건(주소만)")
    fin = Counter(d["audit_rule_status"] for d in det if d["in_set_difference"])
    ck.add("FS-11", "차이 2건의 최종 상태", "PASS" if not any(d["in_clean"] or d["in_graph_place"] for d in det if d["in_set_difference"]) else "FAIL", 2,
           ", ".join(f"{k} {v}" for k, v in fin.items()) + f" · 정제본 {sum(d['in_clean'] for d in det if d['in_set_difference'])} · 그래프 {sum(d['in_graph_place'] for d in det if d['in_set_difference'])}",
           "정제본·그래프에 없어야 함(군산 밖)", "evidence/foodservice_row_difference.csv")
    cr = set(keysets["contract_records"]) - {""}
    ck.add("FS-12", "계약 source_records(foodservice) = 정제본 키", "PASS" if cr == C else "FAIL", len(C), f"{len(cr)} · 차이 {len(cr ^ C)}", "5,975",
           "evidence/foodservice_file_counts.csv")
    ng = set(keysets["norm_gunsan"]) - {""}
    ck.add("FS-13", "normalized/foodservice_gunsan_normalized.csv(10-06) = 정제본 키", "PASS" if ng == C else "PARTIAL", len(C),
           f"{len(ng)} · 차이 {len(ng ^ C)}", "", "evidence/foodservice_file_counts.csv", "다른 시점 파일 — 수치를 합치지 않는다")
    # 정제 규칙에 주소 범위 규칙이 없다 → 주소가 군산 밖인 영업 중 행이 있으면 정제본에 들어간다(잠재 위험)
    clean_nongunsan = sorted(k for k in nongunsan_addr if k in C)
    open_nongunsan = sorted(k for k in nongunsan_addr if any(
        s not in ("SCOPE_closed",) for (kk, i), s in status.items() if kk == k))
    hold_file = ROOT / "data/review/foodservice_scope_hold.csv"
    hold_keys = set()
    if hold_file.exists():
        with open(hold_file, encoding="utf-8-sig", newline="") as f:
            hold_keys = {(r.get("BSN_LCNS_LEDG_NO") or "").strip() for r in csv.DictReader(f)}
    my_hold = {k for (k, i), s in status.items() if s == "SCOPE_address_hold"}
    clean_script = (ROOT / "scripts/clean/03_clean_foodservice.py").read_text(encoding="utf-8")
    rule_in_script = "foodservice_scope_hold.csv" in clean_script and "군산시" in clean_script
    ok14 = not clean_nongunsan and hold_file.exists() and hold_keys == my_hold and rule_in_script
    ck.add("FS-14", "주소 범위 규칙: 정제본에 주소 비군산 행 0 · 보류 파일 = 규칙 재현 결과", "PASS" if ok14 else "FAIL", len(C),
           f"정제본 주소 비군산 {len(clean_nongunsan)} · 보류 파일 {len(hold_keys)}행 · 재현 보류 {len(my_hold)}행 · 주소 비군산 원천 {len(nongunsan_addr)}건 중 폐업 아닌 행 {len(open_nongunsan)}",
           "정제본 0 · 보류 파일 = 재현", "evidence/foodservice_row_difference.csv",
           "2026-12-04 정제 규칙에 ‘소재지 주소에 군산시가 없으면 data/review/foodservice_scope_hold.csv로 보류’가 추가됐다. "
           "현재 주소 비군산 2건은 그보다 앞 규칙(폐업)에서 빠지므로 보류 파일은 0행이다. 합성 행 시험은 scripts/verify_after_remediation.py")
    ck.save({"service_set_from_workbook": sorted(svc),
             "rule_order": ["R01_no_pk", "SCOPE_closed", "SCOPE_induty_not_in_service_set", "SCOPE_address_hold", "R06_dup_earlier"]})


if __name__ == "__main__":
    main()
