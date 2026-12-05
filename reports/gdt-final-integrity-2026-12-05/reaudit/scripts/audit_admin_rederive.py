"""행정구역(법정동) 판정의 독립 재도출 — 프로젝트 정제 코드를 불러 쓰지 않는다.

정제 명세 R04a·R04b·R04c의 문장대로 주소 문자열에서 법정동을 다시 판정해
(1) 정제본 area_code, (2) 그래프의 kogdt:inAdminArea와 전수 비교한다.
  R04a 주소에 법정동명이 명시됨(지번주소의 동·리, 도로명주소 참고항목) → 코드표와 유일 일치하면 그 코드
  R04b 도로명만 있거나 읍·면·시군구까지만 있음 → 확인된 상위 수준 코드
  R04c 시도·시군구가 코드표에 없음 / 주소 결측 → 코드 없음
  R04f(2026-12-05) 주소로 시군구를 못 찾은 TourAPI 계열 행 → 원천 항목의 법정동 시도·시군구 코드(lDongRegnCd+lDongSignguCd)가
       군산시 시군구 코드이면 시군구 수준 코드. 원천 코드는 전국 원천 파일(data/raw/tourapi/tourapi_all.json)에서 직접 읽는다
실행: py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_admin_rederive.py
출력: evidence/admin_rederivation.csv(전 행), checks/audit_admin_rederive.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter

from _common import BASE, EVID, ROOT, VOC, Checks, load_graph, read_csv, write_csv

FILES = {"tourapi": "tour_spots.csv", "accessibility": "accessibility.csv", "pettour": "pet_tour.csv",
         "foodservice": "foodservice.csv", "parking": "parking.csv"}
PLACE_SOURCES = ("tourapi", "foodservice", "parking")
TOURAPI_FAMILY = ("tourapi", "accessibility", "pettour")  # contentid가 TourAPI 원천 항목과 같은 정제본
# 시도 약칭. 첫 실행에서 정제본과 달랐던 2행(tourapi:913309 ‘전북 군산시 …’, parking:PARK-0175 ‘내흥동1044-1’)을 보고 더한 규칙 2개 중 하나다.
# ‘전북특별자치시’처럼 코드표에 없는 표기는 약칭이 아니므로 받지 않는다.
SIDO_ABBR = {"전북특별자치도": "전북"}


def build_table():
    rows = [r for r in read_csv(ROOT / "data/normalized/beopjeongdong_normalized.csv") if r["beopjeong_code"].startswith("52130")]
    sgg = next(r for r in rows if r["level"] == "sigungu")
    emd = {r["eupmyeondong_name"]: r["beopjeong_code"] for r in rows if r["level"] == "eupmyeondong"}
    ri = {(r["eupmyeondong_name"], r["ri_name"]): r["beopjeong_code"] for r in rows if r["level"] == "ri"}
    return sgg, emd, ri


def derive(addr, sgg, emd, ri):
    """→ (코드, 수준, 사유)"""
    addr = (addr or "").strip()
    if not addr:
        return "", "", "주소 결측"
    tok = addr.split()
    if tok[0] not in (sgg["sido_name"], SIDO_ABBR.get(sgg["sido_name"])):
        return "", "", "시도 미확인"
    if len(tok) < 2 or tok[1] != sgg["sigungu_name"]:
        return "", "", "시군구 미확인"
    # 괄호 속 참고항목과 본문 토큰을 모두 후보로 본다.
    paren = [x.strip() for grp in re.findall(r"\(([^)]*)\)", addr) for x in grp.split(",")]
    body = re.sub(r"\([^)]*\)", " ", addr).split()[2:]
    cands = [t for t in body + paren if t]
    # 지번을 붙여 쓴 토큰(예: ‘내흥동1044-1’)은 동·리 이름과 번지로 나눠 본다.
    cands += [m.group(1) for t in cands for m in [re.match(r"^(\D+?[동리])\d[\d-]*$", t)] if m]
    towns = [t for t in cands if t in emd and t[-1] in "읍면"]
    dongs = [t for t in cands if t in emd and t[-1] not in "읍면"]
    if towns:
        ris = {ri[(towns[0], t)] for t in cands if (towns[0], t) in ri}
        if len(ris) == 1:
            return ris.pop(), "ri", "읍·면 + 리 명시"
        return emd[towns[0]], "eupmyeon", "읍·면까지만"
    if len(set(dongs)) == 1:
        return emd[dongs[0]], "dong", "법정동 명시"
    if len(set(dongs)) > 1:
        return "", "", "법정동 후보 복수"
    return sgg["beopjeong_code"], "sigungu", "법정동명 없음"


def raw_ldong():
    """전국 TourAPI 원천 항목의 법정동 시도·시군구 코드(5자리). 정제·필터 산출물을 거치지 않는다."""
    with open(ROOT / "data/raw/tourapi/tourapi_all.json", encoding="utf-8") as f:
        items = json.load(f)["items"]
    return {str(i["contentid"]): str(i.get("lDongRegnCd") or "") + str(i.get("lDongSignguCd") or "") for i in items}


def main() -> int:
    ck = Checks("audit_admin_rederive")
    sgg, emd, ri = build_table()
    ld = raw_ldong()
    r04f = []
    g = load_graph()
    out, summ = [], {}
    for src, fn in FILES.items():
        c = Counter()
        for r in read_csv(ROOT / "data/clean" / fn):
            code, level, why = derive(r["addr"], sgg, emd, ri)
            if not code and why in ("시도 미확인", "시군구 미확인", "주소 결측") and src in TOURAPI_FAMILY:
                src5 = ld.get(r["content_id"], "")
                if src5 == sgg["beopjeong_code"][:5]:
                    code, level, why = sgg["beopjeong_code"], "sigungu", f"R04f 원천 법정동 시군구 코드 {src5} (주소: {why})"
                    r04f.append(f"{src}:{r['content_id']}")
            same = code == r["area_code"]
            row = {"dataset": src, "content_id": r["content_id"], "addr": r["addr"], "clean_area_code": r["area_code"], "clean_level": r.get("k1_code_level", ""),
                   "rederived_code": code, "rederived_level": level, "rederive_reason": why, "clean_equals_rederived": same, "graph_inAdminArea": "", "graph_equals_rederived": ""}
            c["rows"] += 1
            c["clean_same"] += same
            if src in PLACE_SOURCES:
                p = f"{BASE}place/{src}/{r['content_id']}"
                objs = sorted(o[1] for o in g.objs(p, VOC + "inAdminArea"))
                want = [BASE + "admin/" + code] if code else []
                row["graph_inAdminArea"] = " ".join(x.replace(BASE, "") for x in objs)
                row["graph_equals_rederived"] = objs == want
                c["graph_rows"] += 1
                c["graph_same"] += objs == want
            c["level:" + (level or "없음")] += 1
            out.append(row)
        summ[src] = c
    write_csv(EVID / "admin_rederivation.csv", out, list(out[0].keys()))
    tot = sum(c["rows"] for c in summ.values())
    same = sum(c["clean_same"] for c in summ.values())
    ck.add("ADM-01", "주소 → 법정동 독립 재도출 = 정제본 area_code (5개 정제본 전 행)", "PASS" if same == tot else "FAIL", tot, same, tot, "evidence/admin_rederivation.csv",
           "; ".join(f"{k} {c['clean_same']}/{c['rows']}" for k, c in summ.items()))
    gt = sum(c["graph_rows"] for c in summ.values())
    gs = sum(c["graph_same"] for c in summ.values())
    ck.add("ADM-02", "독립 재도출 = 그래프 kogdt:inAdminArea (핵심 장소 전부, 없음도 비교)", "PASS" if gs == gt else "FAIL", gt, gs, gt, "evidence/admin_rederivation.csv",
           "; ".join(f"{k} {summ[k]['graph_same']}/{summ[k]['graph_rows']}" for k in PLACE_SOURCES))
    lv = Counter()
    for c in summ.values():
        for k, v in c.items():
            if k.startswith("level:"):
                lv[k[6:]] += v
    ck.add("ADM-03", "재도출 수준 분포(기록)", "INFO", tot, " · ".join(f"{k} {v}" for k, v in lv.most_common()),
           note="식품접객업 원천 주소는 ‘전북특별자치도 군산시’까지만 있어 5,975곳 모두 시군구 수준이다. 주소가 없는 정보를 동 단위로 만들지 않는다")
    ck.add("ADM-05", "R04f 원천 법정동 코드로 시군구를 정한 행(기록)", "INFO", tot, f"{len(r04f)}행: {', '.join(r04f)}",
           note="주소의 시도 표기가 코드표에 없어 주소로는 시군구를 못 찾았고, 전국 원천 항목의 lDongRegnCd+lDongSignguCd가 군산시(52130)다")
    none = [r for r in out if not r["rederived_code"]]
    ck.add("ADM-04", "코드를 주지 못한 행(기록)", "INFO", tot, f"{len(none)}행: " + "; ".join(f"{r['dataset']}:{r['content_id']}({r['rederive_reason']})" for r in none[:6]),
           note="원천 주소의 시도 표기가 코드표와 다르면 주소로는 시군구도 확정하지 않는다(명세 R04c). TourAPI 계열은 원천 법정동 코드로 시군구만 정한다(R04f, ADM-05)")
    ck.save()
    return 1 if any(x["status"] == "FAIL" for x in ck.items) else 0


if __name__ == "__main__":
    sys.exit(main())
