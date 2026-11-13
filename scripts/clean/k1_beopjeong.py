"""
scripts/clean/k1_beopjeong.py
------------------------------
K1 — 주소 문자열에서 법정동코드(10자리)를 판정한다.

참조: data/normalized/beopjeongdong_normalized.csv (00_normalize_beopjeongdong.py 산출물)

판정 원칙
  - 주소에 법정동명이 명시된 경우에만 상세 코드를 준다.
      · 지번주소: "…시 소룡동 1071-3", "…면 성덕리 181-1"
      · 도로명주소 참고항목: "… 하나운1길 15 (나운동)"
  - 도로명만 있으면 상세 법정동을 정하지 않는다(도로는 여러 법정동에 걸칠 수 있음).
  - 근거가 서로 다른 법정동을 가리키면 AMBIGUOUS.
  - 공식 주소 API 검증은 하지 않는다(인증키 없음). EXACT는 "주소에 적힌 법정동명이
    공식 코드표와 유일하게 일치"를 뜻한다.

상태
  EXACT      동/리 수준 코드 확정
  PARTIAL    읍·면 또는 시군구(시도)까지만 확인
  AMBIGUOUS  상세 후보가 2개 이상
  UNMATCHED  시도/시군구를 못 찾았거나, 법정동처럼 보이는 명칭이 코드표에 없음
  MISSING    주소 없음
"""

import csv
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "data" / "normalized" / "beopjeongdong_normalized.csv"

SIDO_ALIASES = {
    "서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시", "인천": "인천광역시",
    "대전": "대전광역시", "울산": "울산광역시", "세종": "세종특별자치시", "경기": "경기도",
    "충북": "충청북도", "충남": "충청남도", "경북": "경상북도", "경남": "경상남도",
    "제주": "제주특별자치도", "제주도": "제주특별자치도",
    "강원": "강원특별자치도", "강원도": "강원특별자치도",
    "전북": "전북특별자치도", "전라북도": "전북특별자치도",
}

_PAREN = re.compile(r"[(（]([^)）]*)[)）]")
# 지번 토큰. '인사동10길'처럼 숫자 뒤에 글자가 오면 지번이 아니다.
_LOT = re.compile(r"^(?:산?\d[\d\-]*|산)$")
_ROAD = re.compile(r"(로|길)\s?\d")
_DONG_LIKE = re.compile(r"^[가-힣0-9]+(동|가|리)$")

K1_FIELDS = [
    "area_code", "k1_code_level", "k1_match_status", "k1_beopjeong_code",
    "k1_sigungu_code", "k1_matched_name", "k1_evidence", "k1_note",
]


class BeopjeongIndex:
    def __init__(self, path=REFERENCE):
        self.codes = {}
        self.sido = {}
        self.sgg = {}
        self.sgg_by_sido = {}
        self.emd = {}
        self.ri = {}
        self.ri_by_sgg = {}
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                code = r["beopjeong_code"]
                self.codes[code] = r
                s, g, e, ri = r["sido_name"], r["sigungu_name"], r["eupmyeondong_name"], r["ri_name"]
                if r["level"] == "sido":
                    self.sido[s] = code
                elif r["level"] == "sigungu":
                    self.sgg[(s, g)] = code
                    self.sgg_by_sido.setdefault(s, []).append(g)
                elif r["level"] == "eupmyeondong":
                    self.emd.setdefault((s, g), {})[e] = code
                else:
                    self.ri.setdefault((s, g, e), {})[ri] = code
                    self.ri_by_sgg.setdefault((s, g), {}).setdefault(ri, []).append((e, code))

    def name(self, code: str) -> str:
        return self.codes[code]["full_name"] if code in self.codes else ""


@lru_cache(maxsize=1)
def get_index() -> BeopjeongIndex:
    return BeopjeongIndex()


def _result(status, level="", area="", detail="", sgg="", evidence="", note="", idx=None):
    return {
        "area_code": area,
        "k1_code_level": level,
        "k1_match_status": status,
        "k1_beopjeong_code": detail,
        "k1_sigungu_code": sgg,
        "k1_matched_name": idx.name(area) if idx and area else "",
        "k1_evidence": evidence,
        "k1_note": note,
    }


def _token_match(token: str, names) -> tuple:
    """토큰이 명칭과 같거나 '명칭+지번'(내흥동1044-1) 형태면 (명칭, 지번붙음여부)."""
    best = None
    for n in names:
        if token == n:
            return n, False
        if token.startswith(n) and _LOT.match(token[len(n):]):
            if best is None or len(n) > len(best):
                best = n
    return (best, True) if best else (None, False)


def classify_addr_type(addr: str, k1: dict) -> str:
    """K3 주소 유형. jibun/road는 상세주소, admin_only·sigungu_only는 행정구역명만 있는 경우."""
    if not addr:
        return "missing"
    main = _PAREN.sub(" ", addr)
    if "jibun" in k1["k1_evidence"]:
        return "jibun"
    if _ROAD.search(main):
        return "road"
    if k1["k1_code_level"] in ("ri", "dong", "eupmyeon"):
        return "admin_only"
    if k1["k1_code_level"] in ("sigungu", "sido") and len(main.split()) <= 3:
        return "sigungu_only"
    return "unknown"


def match_address(addr: str, idx: BeopjeongIndex = None) -> dict:
    idx = idx or get_index()
    addr = (addr or "").strip()
    if not addr:
        return _result("MISSING", note="주소 결측")

    parens = _PAREN.findall(addr)
    tokens = _PAREN.sub(" ", addr).replace(",", " ").split()
    if not tokens:
        return _result("MISSING", note="주소 결측")

    sido = SIDO_ALIASES.get(tokens[0], tokens[0])
    if sido not in idx.sido:
        return _result("UNMATCHED", note=f"시도 미확인:{tokens[0]}")
    alias_note = f"시도 약칭/구명칭 '{tokens[0]}'→'{sido}'" if sido != tokens[0] else ""

    sgg, used = None, 1
    if len(tokens) >= 3 and (sido, tokens[1] + tokens[2]) in idx.sgg:
        sgg, used = tokens[1] + tokens[2], 3
    elif len(tokens) >= 2 and (sido, tokens[1]) in idx.sgg:
        sgg, used = tokens[1], 2
    elif len(idx.sgg_by_sido.get(sido, [])) == 1:
        sgg = idx.sgg_by_sido[sido][0]
    if sgg is None:
        return _result("PARTIAL", "sido", idx.sido[sido], evidence="sido_token",
                       note="시군구 미확인", idx=idx)

    sgg_code = idx.sgg[(sido, sgg)]
    rest = tokens[used:]
    emd_names = idx.emd.get((sido, sgg), {})
    candidates = {}          # code -> evidence
    unknown = []
    eupmyeon = None

    if rest:
        name, attached = _token_match(rest[0], emd_names)
        if name and name[-1] in "읍면":
            eupmyeon = name
            ri_names = idx.ri.get((sido, sgg, eupmyeon), {})
            if len(rest) >= 2:
                ri, _ = _token_match(rest[1], ri_names)
                if ri:
                    candidates[ri_names[ri]] = "jibun_ri_token"
                elif rest[1].endswith("리") and len(rest) >= 3 and _LOT.match(rest[2]):
                    unknown.append(rest[1])
        elif name:
            has_lot = attached or len(rest) == 1 or _LOT.match(rest[1])
            if has_lot:
                candidates[emd_names[name]] = "jibun_dong_token"
        elif _DONG_LIKE.match(rest[0]) and len(rest) >= 2 and _LOT.match(rest[1]):
            unknown.append(rest[0])

    for content in parens:
        for tok in content.split(",")[0].split():
            if tok == eupmyeon:
                continue
            if eupmyeon:
                ri_names = idx.ri.get((sido, sgg, eupmyeon), {})
                if tok in ri_names:
                    candidates.setdefault(ri_names[tok], "road_ref_paren_ri")
                elif tok in idx.ri_by_sgg.get((sido, sgg), {}):
                    for _, code in idx.ri_by_sgg[(sido, sgg)][tok]:
                        candidates.setdefault(code, "road_ref_paren_ri_other_eupmyeon")
                elif _DONG_LIKE.match(tok):
                    unknown.append(tok)
            elif tok in emd_names and tok[-1] not in "읍면":
                candidates.setdefault(emd_names[tok], "road_ref_paren_dong")
            elif tok in emd_names:
                eupmyeon = tok
            elif tok in idx.ri_by_sgg.get((sido, sgg), {}):
                for _, code in idx.ri_by_sgg[(sido, sgg)][tok]:
                    candidates.setdefault(code, "road_ref_paren_ri")
            elif _DONG_LIKE.match(tok):
                unknown.append(tok)

    notes = [n for n in (alias_note,) if n]
    if len(candidates) > 1:
        names = ";".join(f"{c}:{idx.name(c)}" for c in sorted(candidates))
        return _result("AMBIGUOUS", "sigungu", sgg_code, sgg=sgg_code,
                       evidence="+".join(sorted(set(candidates.values()))),
                       note="; ".join(notes + [f"상세 후보 복수: {names}"]), idx=idx)
    if len(candidates) == 1:
        code, evidence = next(iter(candidates.items()))
        level = "ri" if idx.codes[code]["level"] == "ri" else "dong"
        return _result("EXACT", level, code, code, sgg_code, evidence, "; ".join(notes), idx)
    if unknown:
        area = emd_names[eupmyeon] if eupmyeon else sgg_code
        return _result("UNMATCHED", "eupmyeon" if eupmyeon else "sigungu", area, sgg=sgg_code,
                       evidence="admin_token",
                       note="; ".join(notes + [f"코드표에 없는 법정동 후보: {','.join(unknown)}"]),
                       idx=idx)
    if eupmyeon:
        return _result("PARTIAL", "eupmyeon", emd_names[eupmyeon], sgg=sgg_code,
                       evidence="eupmyeon_token",
                       note="; ".join(notes + ["읍·면까지만 확인(리 미상)"]), idx=idx)
    return _result("PARTIAL", "sigungu", sgg_code, sgg=sgg_code, evidence="sigungu_token",
                   note="; ".join(notes + ["주소에 법정동명 없음(도로명만 또는 시군구까지)"]), idx=idx)


def k1_and_k3(addr: str) -> dict:
    """정제 행에 바로 합칠 수 있는 K1 필드 + K3 주소 유형."""
    k1 = match_address(addr)
    out = dict(k1)
    out["k3_addr_type"] = classify_addr_type(addr, k1)
    return out
