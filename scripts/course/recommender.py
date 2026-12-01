"""군산 맞춤형 코스 추천: 장소 점수(의도·무장애·주차) + 동선으로 경로 1~3을 만든다.

표준 라이브러리만 쓴다(웹 UI 도구와 같은 조건). 입력:
  data/clean/tour_spots.csv        관광정보 장소(관광지·문화시설·레저·쇼핑·음식점 등)
  data/clean/accessibility.csv     무장애 상세(content_id로 tour_spots와 연결)
  data/clean/pet_tour.csv          반려동물 동반 정보(content_id)
  data/clean/parking.csv           공영주차장(장애인 주차 Y/N 포함)
  data/disabled_restaurant_gunsan.csv  무장애 음식점 243곳(컬럼 이름이 다르다: faclNm·faclLat …)

컬럼이 없거나 값이 비어 있거나 'Y'·'있음'·'경사로' 같은 문자열이 섞여 있어도 점수는 0~1 범위로 안전하게 계산한다.

CLI:  py -3 -I -X utf8 scripts/course/recommender.py "장애가 있는 아이와 산책하고 싶어요" --acc first
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import urllib.request
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

# ─────────────────────────── 안전한 파싱 ───────────────────────────
_TRUE = {"y", "yes", "true", "t", "1", "o", "있음", "가능", "유", "예", "설치", "보유", "운영"}
_FALSE = {"n", "no", "false", "f", "0", "x", "없음", "불가", "불가능", "무", "아니오", "미설치", "미보유", "해당없음"}
_NEG_RE = re.compile(r"(없음|없다|없습니다|불가|미설치|미비|어려움|곤란|안\s*됨|해당\s*없음)")
_POS_RE = re.compile(r"(있음|있다|있습니다|가능|설치|구비|비치|보유|운영|완만|없어\s*휠체어|턱이\s*없|단차가?\s*없|평지|무단차)")


def clean_str(v: Any) -> str:
    """None·NaN·'nan'·'null'을 빈 문자열로, 앞뒤 공백 제거."""
    if v is None:
        return ""
    if isinstance(v, float) and math.isnan(v):
        return ""
    s = str(v).strip()
    return "" if s.lower() in {"nan", "none", "null", "-", "n/a"} else s


def to_float(v: Any) -> float | None:
    s = clean_str(v).replace(",", "")
    if not s:
        return None
    try:
        f = float(s)
    except ValueError:
        m = re.search(r"-?\d+(?:\.\d+)?", s)
        if not m:
            return None
        f = float(m.group())
    return f if math.isfinite(f) else None


def to_bool(v: Any) -> bool | None:
    """'Y'/'있음'/'True'/'경사로 설치' → True, 'N'/'없음'/'불가' → False, 비었거나 판단 못 하면 None."""
    if isinstance(v, bool):
        return v
    s = clean_str(v)
    if not s:
        return None
    low = s.lower()
    if low in _TRUE:
        return True
    if low in _FALSE:
        return False
    # "턱이 없어 휠체어 접근 가능"처럼 '없'이 긍정인 문장이 있어 긍정 패턴을 먼저 본다.
    if _POS_RE.search(s):
        return True
    if _NEG_RE.search(s):
        return False
    return None


def first_of(row: Mapping[str, Any], *keys: str) -> str:
    """컬럼 이름이 데이터셋마다 다를 때 처음 값이 있는 컬럼을 쓴다."""
    for k in keys:
        if k in row:
            s = clean_str(row[k])
            if s:
                return s
    return ""


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """(lat, lng) 두 점의 대권 거리(km)."""
    lat1, lng1 = map(math.radians, a)
    lat2, lng2 = map(math.radians, b)
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


# 군산시 대략 범위(섬 포함). 범위 밖 좌표는 결측으로 본다.
GUNSAN_BBOX = (35.60, 126.10, 36.10, 126.95)  # lat_min, lng_min, lat_max, lng_max


def valid_coord(lat: float | None, lng: float | None) -> bool:
    if lat is None or lng is None:
        return False
    return GUNSAN_BBOX[0] <= lat <= GUNSAN_BBOX[2] and GUNSAN_BBOX[1] <= lng <= GUNSAN_BBOX[3]


# ─────────────────────────── 자차 당일치기 설정 ───────────────────────────
# 브라우저 계산(web/src/course/engine.ts)도 places.json의 "car"로 같은 값을 쓴다.
CAR: dict[str, Any] = {
    "parking_weight": 0.25,   # 주차 점수 기본 가중치(자차라 조금 보되, 문장 의도보다 앞서지 않게)
    "min_stops": 3,           # 이보다 적게 묶이는 동네는 코스로 내지 않는다
    "cluster_km": 3.0,        # 코스의 모든 장소를 출발 장소에서 직선 이 거리 안에서 고른다(한 동네로 묶기)
    "leg_max_km": 3.0,        # 다음 경유지까지 직선 거리 상한
    "leg_max_km_acc": 2.5,    # 무장애 동행이면 한 구간을 더 짧게
    "km_penalty": 0.08,       # 경유지 고를 때 직선 1km당 감점(점수가 조금 낮아도 가까운 곳)
    "food_km_penalty": 0.1,   # 점심 고를 때 코스 중심에서 1km당 감점
    "seed_gap_km": 3.0,       # 경로 1~3 출발지 사이 최소 거리
    "detour": 1.35,           # 도로 경로를 못 받았을 때 직선 → 도로 거리 어림 계수
    "speed_kmh": 35.0,        # 같은 경우의 평균 시속
    "stay_min": {"spot": 60, "food": 60},
    "default_stops": 5,       # 관광지 4 + 점심 1
}


# ─────────────────────────── 장소 모델 ───────────────────────────
KIND_SPOT = "spot"
KIND_FOOD = "food"

# 무장애 항목: (컬럼 접두어, 화면 태그, 가중치, 긍정 키워드). 키워드가 없어도 to_bool이 True면 인정한다.
ACC_FEATURES: list[tuple[str, str, float, tuple[str, ...]]] = [
    ("acc_route", "출입 동선", 0.22, ("경사로", "턱", "단차", "휠체어", "평지")),
    ("acc_wheelchair", "휠체어 대여", 0.14, ("휠체어",)),
    ("acc_restroom", "장애인 화장실", 0.22, ("장애인", "화장실")),
    ("acc_parking", "장애인 주차", 0.16, ("장애인", "주차")),
    ("acc_elevator", "엘리베이터", 0.10, ("엘리베이터", "승강기")),
    ("acc_exit", "출입문", 0.06, ("자동문", "출입문", "폭")),
    ("acc_stroller", "유모차", 0.04, ("유모차",)),
    ("acc_babysparechair", "유아 의자", 0.03, ("유아",)),
    ("acc_lactationroom", "수유실", 0.03, ("수유",)),
]
ACC_KEYWORD_TAGS = [("경사로", "경사로"), ("단차", "단차 없음"), ("턱이 없", "단차 없음"), ("자동문", "자동문")]


@dataclass
class Place:
    id: str
    name: str
    kind: str  # spot | food
    category: str
    lat: float
    lng: float
    addr: str = ""
    lcls: str = ""
    acc_score: float = 0.0
    acc_tags: list[str] = field(default_factory=list)
    acc_has_data: bool = False
    acc_parking: bool = False
    pet: bool | None = None
    source: str = ""
    # 장소 찾기 화면의 장소 id(P-tourapi-…, P-foodservice-…). 누르면 왼쪽에 기존 상세가 열린다. 못 찾으면 ""
    ui_id: str = ""

    @property
    def point(self) -> tuple[float, float]:
        return (self.lat, self.lng)


@dataclass
class ParkingLot:
    id: str
    name: str
    lat: float
    lng: float
    disabled: bool | None
    capacity: float | None


def score_accessibility(row: Mapping[str, Any]) -> tuple[float, list[str], bool, bool]:
    """무장애 원문(acc_*_raw)·판정(acc_*_available)에서 0~1 점수, 태그, 자료 유무, 장애인 주차 여부."""
    total = 0.0
    tags: list[str] = []
    has_data = False
    disabled_parking = False
    for prefix, tag, weight, kws in ACC_FEATURES:
        raw = first_of(row, f"{prefix}_raw", prefix)
        avail = to_bool(row.get(f"{prefix}_available"))
        val = to_bool(raw)
        if raw or avail is not None:
            has_data = True
        ok = val is True or (val is None and raw and any(k in raw for k in kws) and not _NEG_RE.search(raw))
        if avail is True:
            ok = True
        if ok:
            total += weight
            tags.append(tag)
            if prefix == "acc_parking":
                disabled_parking = True
        for kw, kt in ACC_KEYWORD_TAGS:
            if raw and kw in raw and kt not in tags and ok:
                tags.append(kt)
    return min(total, 1.0), tags, has_data, disabled_parking


# 무장애 음식점 자료에 섞인 건물 용도명·편의점·약국 등은 코스 장소로 쓰지 않는다.
_JUNK_NAME = re.compile(r"(근린생활|근,생|약품|약국|의원|병원|^GS25|^CU|세븐일레븐|이마트24|미니스톱|빌딩|일반음식점|휴게음식점|소매점|상가|^\d+$)")


@lru_cache(maxsize=1)
def load_places() -> tuple[tuple[Place, ...], tuple[ParkingLot, ...]]:
    """모든 원천을 읽어 장소·주차장 목록을 만든다(한 번만 읽고 기억한다)."""
    acc_rows = {first_of(r, "content_id", "contentid", "source_id"): r for r in read_csv(DATA / "clean" / "accessibility.csv")}
    pet_rows = {first_of(r, "content_id", "contentid"): r for r in read_csv(DATA / "clean" / "pet_tour.csv")}
    skip_cats = {"숙박", "여행코스", "행사/공연"}

    places: dict[str, Place] = {}
    for r in read_csv(DATA / "clean" / "tour_spots.csv"):
        if clean_str(r.get("k1_in_gunsan")).upper() == "N":
            continue
        lat, lng = to_float(first_of(r, "lat", "latitude", "mapy")), to_float(first_of(r, "lng", "longitude", "mapx"))
        if not valid_coord(lat, lng):
            continue
        cat = first_of(r, "k5_skos_label_ko", "category") or "기타"
        if cat in skip_cats:
            continue
        pid = first_of(r, "content_id", "contentid")
        p = Place(
            id=f"tour:{pid}", name=first_of(r, "name", "title"), kind=KIND_FOOD if cat == "음식점" else KIND_SPOT,
            category=cat, lat=lat, lng=lng, addr=first_of(r, "addr", "address"),
            lcls=first_of(r, "lclsSystm3", "lclsSystm2", "cat3"), source="TourAPI",
        )
        if pid in acc_rows:
            p.acc_score, p.acc_tags, p.acc_has_data, p.acc_parking = score_accessibility(acc_rows[pid])
        if pid in pet_rows:
            pr = pet_rows[pid]
            p.pet = to_bool(pr.get("pet_allowed")) or (True if "동반가능" in clean_str(pr.get("acmpy_type")).replace(" ", "") else None)
        places[p.id] = p

    # 무장애 음식점(컬럼 체계가 다르다). 영업 중인 곳만.
    for r in read_csv(DATA / "disabled_restaurant_gunsan.csv"):
        status = first_of(r, "salStaNm", "salStaDivCd")
        if status and to_bool(status) is False or "폐업" in status:
            continue
        lat, lng = to_float(first_of(r, "faclLat", "lat")), to_float(first_of(r, "faclLng", "lng"))
        if not valid_coord(lat, lng):
            continue
        name = first_of(r, "faclNm", "name")
        if not name or _JUNK_NAME.search(name):
            continue
        pid = first_of(r, "faclInfId", "wfcltId")
        places[f"bf:{pid}"] = Place(
            id=f"bf:{pid}", name=name, kind=KIND_FOOD, category="음식점",
            lat=lat, lng=lng, addr=first_of(r, "lcMnad", "addr"),
            # 무장애 편의시설 조사 대상 음식점: 항목 상세는 없지만 기본 점수를 준다.
            acc_score=0.55, acc_tags=["무장애 음식점"], acc_has_data=True, source="무장애 음식점",
        )

    lots: list[ParkingLot] = []
    for r in read_csv(DATA / "clean" / "parking.csv"):
        lat, lng = to_float(first_of(r, "lat", "latitude")), to_float(first_of(r, "lng", "longitude"))
        if not valid_coord(lat, lng):
            continue
        lots.append(ParkingLot(
            id=first_of(r, "content_id", "source_id"), name=first_of(r, "name"), lat=lat, lng=lng,
            disabled=to_bool(first_of(r, "disabled_parking", "장애인전용주차구역")), capacity=to_float(r.get("capacity")),
        ))
    _link_ui_ids(places.values())
    return tuple(places.values()), tuple(lots)


# ─────────────────────────── 장소 찾기 화면과 연결 ───────────────────────────
# 화면 데이터(scripts/ui/build_ui_data.py 산출물)의 place_id를 붙인다. web의 predev·prebuild가 화면 데이터를 먼저 만든다.
UI_INDEX = DATA / "export" / "ui" / "v0" / "full" / "places-index.json"
_NAME_NORM = re.compile(r"[\s()\[\]·,.\-_/&]")


def _norm_name(s: str) -> str:
    return _NAME_NORM.sub("", s).lower()


@lru_cache(maxsize=1)
def _ui_places() -> tuple[set[str], list[tuple[str, str, float | None, float | None]]]:
    if not UI_INDEX.exists():
        return set(), []
    rows = json.loads(UI_INDEX.read_text(encoding="utf-8")).get("places", [])
    ids = {r["place_id"] for r in rows}
    food = []
    for r in rows:
        if r.get("category", {}).get("group") != "food":
            continue
        loc = r.get("location") or {}
        food.append((r["place_id"], _norm_name(r.get("name", "")), to_float(loc.get("lat")), to_float(loc.get("lng"))))
    return ids, food


def ui_id_for_parking(lot_id: str) -> str:
    ids, _ = _ui_places()
    pid = f"P-parking-{lot_id}"
    return pid if pid in ids else ""


def _link_ui_ids(places: Iterable[Place]) -> None:
    """관광정보 장소는 content_id로, 무장애 음식점은 이름 + 150m 안 좌표(또는 군산에 하나뿐인 같은 이름)로 잇는다."""
    ids, food = _ui_places()
    if not ids:
        return
    by_name: dict[str, list[str]] = {}
    for pid, n, _, _ in food:
        by_name.setdefault(n, []).append(pid)
    for p in places:
        if p.id.startswith("tour:"):
            cand = f"P-tourapi-{p.id[5:]}"
            p.ui_id = cand if cand in ids else ""
            continue
        n = _norm_name(p.name)
        best: tuple[float, str] | None = None
        for pid, fn, la, ln in food:
            if la is None or ln is None:
                continue
            if not (fn == n or (len(n) >= 2 and (n in fn or fn in n))):
                continue
            d = haversine_km(p.point, (la, ln))
            if d <= 0.15 and (best is None or d < best[0]):
                best = (d, pid)
        if best is None and len(by_name.get(n, [])) == 1:
            best = (0.0, by_name[n][0])
        p.ui_id = best[1] if best else ""


# ─────────────────────────── 의도(자연어) ───────────────────────────
@dataclass(frozen=True)
class Intent:
    key: str
    label: str
    triggers: tuple[str, ...]  # 검색 문장에서 이 단어가 보이면 의도로 본다
    name_kw: tuple[str, ...] = ()  # 장소 이름에 이 단어가 있으면 가점
    lcls_prefix: tuple[str, ...] = ()  # 관광정보 분류 코드 접두어
    categories: tuple[str, ...] = ()


# 의도 사전. triggers는 띄어쓰기를 뺀 검색 문장에 들어 있으면 그 의도로 본다(부분 일치).
# 한 글자 단어는 다른 낱말 속에 잘 섞이므로("개"→소개·개항, "냥"→그냥, "회"→회사) 넣지 않는다.
# 여기만 고치면 된다: web의 npm run dev·build가 places.json으로 내보내 브라우저 계산도 같은 사전을 쓴다.
INTENTS: tuple[Intent, ...] = (
    Intent("walk", "산책",
           ("산책", "걷", "걸을", "걸으", "둘레길", "산책로", "공원", "호수", "자연", "경치", "풍경", "경관", "바람", "숲",
            "전망", "뷰", "꽃구경", "꽃놀이", "꽃길", "벚꽃", "꽃밭", "힐링", "야외", "나들이", "피크닉", "소풍"),
           ("공원", "둘레길", "길", "호수", "생태", "숲", "전망", "습지", "등산", "산림", "오름", "수목원", "정원", "갈대", "휴양림"),
           ("NA",), ("관광지",)),
    # 바다·섬: 고군산군도·새만금·해변 쪽(시내 코스와 갈라지게)
    Intent("sea", "바다·섬",
           ("바다", "바닷가", "해변", "해수욕", "섬", "노을", "일몰", "해돋이", "일출", "드라이브", "등대", "항구", "갯벌",
            "고군산", "선유도", "새만금", "방조제", "바닷바람", "오션"),
           ("해수욕장", "해변", "해안", "섬", "등대", "방조제", "방파제", "대교", "항", "선유", "무녀", "장자", "대장",
            "신시", "야미", "방축", "어청", "고군산", "새만금", "비응", "몽돌", "명도", "말도", "관리도"),
           ("NA",), ("관광지",)),
    Intent("kids", "아이·가족",
           ("아이", "애기", "아기", "아가", "애들", "꼬마", "유아", "어린이", "초등", "자녀", "아들", "딸", "손주", "손자",
            "손녀", "조카", "가족", "유모차", "키즈", "체험", "놀이"),
           ("어린이", "체험", "랜드", "공원", "과학", "교통공원", "박물관", "놀이", "캠핑", "휴양림"), ("EX",),
           ("레저/스포츠", "문화시설")),
    Intent("barrier_free", "무장애",
           ("장애", "휠체어", "무장애", "거동", "어르신", "노약자", "노인", "고령", "할머니", "할아버지", "부모님", "보행",
            "지팡이", "유모차", "편한", "편하게", "계단없", "턱없", "평지")),
    Intent("history", "역사·문화",
           ("역사", "근대", "문화", "박물관", "미술관", "전시", "유적", "옛", "일제", "개항", "시간여행", "건축", "레트로",
            "옛날", "사찰", "영화", "문학", "기념관"),
           ("근대", "박물관", "미술관", "역사", "가옥", "사", "기념관", "영화", "문학관", "세관", "시간여행"), ("HS", "VE"),
           ("문화시설",)),
    Intent("food", "식사",
           ("맛집", "식사", "밥", "점심", "저녁", "아침", "음식", "먹", "식당", "카페", "커피", "빵", "디저트", "브런치",
            "간식", "짬뽕", "해산물", "횟집", "배고")),
    Intent("pet", "반려동물",
           ("반려", "강아지", "강쥐", "애견", "애완", "댕댕", "멍멍", "멍뭉", "개랑", "개와", "개데리",
            "퍼피", "고양이", "냥이", "펫")),
    Intent("parking", "주차", ("주차", "차로", "차타고", "차끌고", "자차", "자가용", "차량", "렌트", "렌터카", "운전")),
)


# 장소 이름 직접 매칭에서 뺄 흔한 말("여행"이 남으면 '시간여행마을'이 매번 가점을 받는다).
EXTRA_STOPWORDS = ("하고", "싶어요", "싶다", "가고", "함께", "같이", "있는", "좋은", "곳", "군산",
                   "여행", "코스", "추천", "구경", "데리고", "데려", "보러", "놀러", "다녀", "가볼", "갈만한", "가자",
                   "해줘", "알려", "어디", "주말", "당일", "하루", "쐬기", "쐬러", "타고", "가족여행")


def detect_intents(query: str) -> list[Intent]:
    q = re.sub(r"\s+", "", clean_str(query))
    return [it for it in INTENTS if any(t in q for t in it.triggers)]


def query_tokens(query: str) -> list[str]:
    """의도 단어를 뺀 나머지 2글자 이상 단어(장소 이름 직접 매칭용)."""
    stop = {t for it in INTENTS for t in it.triggers} | set(EXTRA_STOPWORDS)
    toks = re.findall(r"[가-힣A-Za-z0-9]{2,}", clean_str(query))
    out = []
    for t in toks:
        t2 = re.sub(r"(에서|으로|와|과|이랑|랑|하고|을|를|이|가|은|는|도|에)$", "", t)
        # 의도 단어가 섞인 짧은 단어("산책길")는 빼고, 긴 고유 이름("은파호수공원")은 남긴다.
        # 의도 단어의 조각("고양이"→"고양", "바닷가"→"바닷")도 뺀다.
        if (len(t2) >= 2 and t2 not in stop and not any(t2 in s for s in stop)
                and not (len(t2) <= 3 and any(s in t2 for s in stop))):
            out.append(t2)
    return out


# 장소 주제가 아니라 조건인 의도(점수에서 따로 본다)
NON_TOPICAL = {"barrier_free", "parking", "pet"}


def score_intent(p: Place, intents: list[Intent], tokens: list[str]) -> float:
    """검색 의도·단어와 장소의 연관도 0~1."""
    topical = [it for it in intents if it.key not in NON_TOPICAL]
    name_for_kw = p.name.replace("군산", "")
    s = 0.0
    if topical:
        per = 1.0 / len(topical)
        for it in topical:
            hit = 0.0
            if it.key == "food":
                hit = 1.0 if p.kind == KIND_FOOD else 0.0
            else:
                # 거의 모든 이름에 붙는 '군산'은 빼고 본다('군산'의 '산'이 산책 단어로 잡히지 않게)
                if any(k in name_for_kw for k in it.name_kw):
                    hit += 0.6
                if p.lcls and any(p.lcls.startswith(c) for c in it.lcls_prefix):
                    hit += 0.4
                if p.category in it.categories:
                    hit += 0.25
                if it.key == "kids" and ("유모차" in p.acc_tags or "수유실" in p.acc_tags):
                    hit += 0.3
            s += per * min(hit, 1.0)
    else:
        s = 0.35 if p.kind == KIND_SPOT and p.category in {"관광지", "문화시설"} else 0.2
    if tokens and any(t in p.name or t in p.addr for t in tokens):
        s += 0.5
    return min(s, 1.0)


# ─────────────────────────── 주차 점수 ───────────────────────────
def nearest_parking(p: Place, lots: Iterable[ParkingLot], limit_km: float = 0.6) -> tuple[ParkingLot | None, float | None]:
    best, best_d = None, None
    for lot in lots:
        d = haversine_km(p.point, (lot.lat, lot.lng))
        if d <= limit_km and (best_d is None or d < best_d or (lot.disabled and not best.disabled and d - best_d < 0.1)):
            best, best_d = lot, d
    return best, best_d


def score_parking(p: Place, lots: tuple[ParkingLot, ...]) -> tuple[float, list[str], dict | None]:
    """장소 자체 장애인 주차 1.0, 300m 안 장애인 주차 공영주차장 0.85, 300m 안 공영주차장 0.55, 600m 안 0.3."""
    lot, d = nearest_parking(p, lots)
    info = None
    if lot is not None and d is not None:
        info = {"name": lot.name, "distance_m": round(d * 1000), "disabled": bool(lot.disabled), "lat": lot.lat, "lng": lot.lng,
                "place_id": ui_id_for_parking(lot.id)}
    if p.acc_parking:
        return 1.0, [], info  # 태그 '장애인 주차'는 무장애 항목에서 이미 붙는다
    if lot is None or d is None:
        return 0.0, [], None
    if d <= 0.3 and lot.disabled:
        return 0.85, [f"장애인 주차 공영주차장 {info['distance_m']}m"], info
    if d <= 0.3:
        return 0.55, [f"공영주차장 {info['distance_m']}m"], info
    return 0.3, [f"공영주차장 {info['distance_m']}m"], info


# ─────────────────────────── 필터 칩 ───────────────────────────
@dataclass
class Filters:
    """프론트 필터 칩(web/src/domain/filters.ts FilterState)과 같은 값. ''=상관없음, first=가점, only=거르기."""
    type: str = "all"  # all | tour | food
    acc: str = ""
    parking: str = ""
    pet: str = ""

    @classmethod
    def from_mapping(cls, m: Mapping[str, Any]) -> "Filters":
        def mode(k: str) -> str:
            v = clean_str(m.get(k))
            return v if v in {"", "first", "only"} else ""
        t = clean_str(m.get("type")) or "all"
        return cls(type=t if t in {"all", "tour", "food"} else "all", acc=mode("acc"), parking=mode("parking"), pet=mode("pet"))


def weights_for(intents: list[Intent], f: Filters) -> dict[str, float]:
    keys = {it.key for it in intents}
    # 자차 당일치기: 주차 가능 여부를 기본으로 무겁게 본다.
    # 문장 의도가 코스를 가른다. 무장애는 문장·칩에서 원할 때만 크게(아니면 동점 가르기 정도).
    w = {"intent": 0.6, "acc": 0.15, "parking": CAR["parking_weight"]}
    if "barrier_free" in keys or f.acc == "first":
        w["acc"] += 0.45
    if "parking" in keys or "barrier_free" in keys or f.parking == "first":
        w["parking"] += 0.15
    if "pet" in keys or f.pet == "first":
        w["pet"] = 0.25
    total = sum(w.values())
    return {k: v / total for k, v in w.items()}


@dataclass
class Scored:
    place: Place
    intent: float
    acc: float
    parking: float
    total: float
    tags: list[str]
    parking_info: dict | None


def score_all(query: str, f: Filters, extra_intents: Iterable[str] = ()) -> tuple[list[Scored], list[Intent], dict[str, float]]:
    """extra_intents: AI가 고른 의도 key. 단어 목록으로 찾은 의도와 합친다(AI가 놓친 것을 단어 목록이 보완)."""
    places, lots = load_places()
    found = {it.key for it in detect_intents(query)} | set(extra_intents)
    intents = [it for it in INTENTS if it.key in found]
    tokens = query_tokens(query)
    w = weights_for(intents, f)
    need_acc = f.acc == "only" or any(it.key == "barrier_free" for it in intents)
    topical = [it for it in intents if it.key not in NON_TOPICAL]
    out: list[Scored] = []
    for p in places:
        if f.type == "tour" and p.kind != KIND_SPOT:
            continue
        if f.type == "food" and p.kind != KIND_FOOD:
            continue
        if f.acc == "only" and not p.acc_has_data:
            continue
        if f.pet == "only" and p.pet is not True:
            continue
        si = score_intent(p, intents, tokens)
        sp, ptags, pinfo = score_parking(p, lots)
        if f.parking == "only" and sp < 0.5:
            continue
        sa = p.acc_score
        total = w["intent"] * si + w["acc"] * sa + w["parking"] * sp + w.get("pet", 0) * (1.0 if p.pet else 0.0)
        # 주제 의도(산책·바다·역사 등)가 있는데 거의 맞지 않는 곳은 크게 깎는다(늘 같은 시내 코스가 나오지 않게).
        if topical and si < 0.2:
            total *= 0.4
        # 무장애 의도인데 자료가 전혀 없는 곳은 크게 낮춘다(빼지는 않는다: 자료 없음 ≠ 접근 불가).
        if need_acc and not p.acc_has_data:
            total *= 0.45
        # 쇼핑은 의도에 직접 맞지 않으면 코스 경유지로 덜 고른다.
        if p.category == "쇼핑" and si < 0.3:
            total *= 0.7
        tags = list(dict.fromkeys(p.acc_tags + ptags + (["반려동물 동반"] if p.pet else [])))
        out.append(Scored(p, round(si, 3), round(sa, 3), round(sp, 3), round(total, 4), tags, pinfo))
    out.sort(key=lambda s: (-s.total, s.place.name))
    return out, intents, w


# ─────────────────────────── 경로 생성(자차 당일치기) ───────────────────────────
def _route_cost(stops: list[Scored]) -> float:
    return sum(haversine_km(a.place.point, b.place.point) for a, b in zip(stops, stops[1:]))


def _order_nearest(stops: list[Scored]) -> list[Scored]:
    """첫 장소에서 시작해 가장 가까운 곳을 차례로 잇는다(작은 수라 2-opt까지 한다)."""
    if len(stops) <= 2:
        return stops
    rest = stops[1:]
    route = [stops[0]]
    while rest:
        nxt = min(rest, key=lambda s: haversine_km(route[-1].place.point, s.place.point))
        route.append(nxt)
        rest.remove(nxt)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(route) - 1):
            for j in range(i + 1, len(route)):
                cand = route[:i] + route[i:j + 1][::-1] + route[j + 1:]
                if _route_cost(cand) + 1e-9 < _route_cost(route):
                    route, improved = cand, True
    return route


def _insert_lunch(spots: list[Scored], food: Scored) -> list[Scored]:
    """점심을 첫 장소 뒤에 넣는다: 늘어나는 이동 거리 + 코스 가운데에서 벗어난 정도(자리당 0.5km)가 가장 작은 자리."""
    mid = len(spots) / 2
    best = min(range(1, len(spots) + 1),
               key=lambda i: (_route_cost(spots[:i] + [food] + spots[i:]) + 0.5 * abs(i - mid), i))
    return spots[:best] + [food] + spots[best:]


def build_routes(scored: list[Scored], *, max_routes: int = 3, stops: int = 5, leg_max_km: float = 15.0,
                 want_food: bool = True, type_filter: str = "all") -> list[list[Scored]]:
    spots = [s for s in scored if s.place.kind == KIND_SPOT] if type_filter != "food" else []
    foods = [s for s in scored if s.place.kind == KIND_FOOD]
    main = spots if spots else foods
    used: set[str] = set()
    seeds: list[Scored] = []
    routes: list[list[Scored]] = []
    n_food = 1 if want_food and spots and foods and type_filter == "all" else 0
    n_main = stops - n_food

    for seed in main[:60]:
        if len(routes) >= max_routes:
            break
        if seed.place.id in used:
            continue
        # 경로끼리 출발 지역이 겹치지 않게(차로 다니므로 3km 이상 떨어진 곳에서 시작)
        if any(haversine_km(seed.place.point, s.place.point) < CAR["seed_gap_km"] for s in seeds):
            continue
        chosen = [seed]
        pool = [s for s in main if s.place.id not in used and s.place.id != seed.place.id]
        while len(chosen) < n_main:
            last = chosen[-1].place.point
            best, best_v = None, -1e9
            for c in pool:
                d = haversine_km(last, c.place.point)
                if d > leg_max_km or haversine_km(seed.place.point, c.place.point) > CAR["cluster_km"]                         or any(c.place.name == x.place.name for x in chosen):
                    continue
                v = c.total - CAR["km_penalty"] * d  # 점수와 운전 거리의 균형(직선 1km당 감점)
                if v > best_v:
                    best, best_v = c, v
            if best is None:
                break
            chosen.append(best)
            pool.remove(best)
        food = None
        if n_food:
            centroid = (sum(s.place.lat for s in chosen) / len(chosen), sum(s.place.lng for s in chosen) / len(chosen))
            food_cands = [f for f in foods[:200] if f.place.id not in used
                          and haversine_km(centroid, f.place.point) <= min(leg_max_km, CAR["cluster_km"])]
            if food_cands:
                food = max(food_cands, key=lambda f: f.total - CAR["food_km_penalty"] * haversine_km(centroid, f.place.point))
        # 한 동네에 장소가 너무 적으면(3곳 미만) 이 출발지는 건너뛰고 다음 후보로
        if len(chosen) + (1 if food else 0) < min(CAR["min_stops"], stops):
            continue
        ordered = _order_nearest(chosen)
        if food:
            ordered = _insert_lunch(ordered, food)  # 점심은 코스 중간
        routes.append(ordered)
        seeds.append(seed)
        used.update(s.place.id for s in ordered)
    return routes


def interpolate(a: tuple[float, float], b: tuple[float, float], step_km: float = 0.25) -> list[list[float]]:
    """두 점 사이를 [lng, lat] 점들로 채운다(도로 경로를 받지 못했을 때의 대체 선)."""
    d = haversine_km(a, b)
    n = max(1, int(d / step_km))
    return [[round(a[1] + (b[1] - a[1]) * i / n, 6), round(a[0] + (b[0] - a[0]) * i / n, 6)] for i in range(n + 1)]


def route_polyline(route: list[Scored]) -> list[list[float]]:
    line: list[list[float]] = []
    for a, b in zip(route, route[1:]):
        seg = interpolate(a.place.point, b.place.point)
        line.extend(seg if not line else seg[1:])
    if not line and route:
        line = [[route[0].place.lng, route[0].place.lat]]
    return line


# ─────────────────────────── 도로 경로(OSRM, 키 없음) ───────────────────────────
# OpenStreetMap 기반 OSRM 자동차 경로. 기본은 공개 데모 서버(소량·비상업 용도, 초당 1회 정도).
# 팀 서버나 다른 공급자로 바꿀 때는 JDT_OSRM_URL 환경 변수를 쓴다. 키가 필요한 Tmap 등은 이 함수만 바꾸면 된다.
OSRM_URL = os.environ.get("JDT_OSRM_URL", "https://router.project-osrm.org").rstrip("/")
_ROAD_CACHE: dict[tuple, dict | None] = {}


def road_route(points: list[tuple[float, float]], timeout: float = 8.0) -> dict | None:
    """(lat, lng) 경유지 순서대로 자동차 도로 경로. 실패하면 None(호출한 쪽이 직선으로 대신한다)."""
    if len(points) < 2:
        return None
    key = tuple((round(a, 6), round(b, 6)) for a, b in points)
    if key in _ROAD_CACHE:
        return _ROAD_CACHE[key]
    coords = ";".join(f"{lng:.6f},{lat:.6f}" for lat, lng in key)
    url = f"{OSRM_URL}/route/v1/driving/{coords}?overview=full&geometries=geojson&steps=false"
    out = None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "JDT-course/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            d = json.loads(res.read().decode("utf-8"))
        if d.get("code") == "Ok" and d.get("routes"):
            r = d["routes"][0]
            out = {
                "coords": [[round(x, 6), round(y, 6)] for x, y in r["geometry"]["coordinates"]],
                "legs": [{"distance_km": round(l["distance"] / 1000, 2), "minutes": round(l["duration"] / 60)} for l in r["legs"]],
            }
    except (OSError, ValueError, KeyError, TypeError):
        out = None
    if out is not None:
        _ROAD_CACHE[key] = out  # 실패는 기억하지 않는다(다음 요청에서 다시 시도)
    return out


def estimate_legs(route: list[Scored]) -> list[dict]:
    """도로 경로를 못 받았을 때: 직선 × 우회 계수, 평균 시속으로 어림한다."""
    legs = []
    for a, b in zip(route, route[1:]):
        km = haversine_km(a.place.point, b.place.point) * CAR["detour"]
        legs.append({"distance_km": round(km, 2), "minutes": round(km / CAR["speed_kmh"] * 60)})
    return legs


def stay_minutes(p: Place) -> int:
    return CAR["stay_min"].get(p.kind, 60)


ROUTE_COLORS = ["#16a34a", "#16a34a", "#16a34a"]


def recommend_courses(query: str = "", filters: Mapping[str, Any] | None = None, *, max_routes: int = 3,
                      stops: int | None = None, road: bool = True, use_ai: bool = False) -> dict[str, Any]:
    """자차 당일치기 추천 경로 1~3과 폴리라인 좌표([lng, lat])를 돌려준다. API·CLI·시험이 같은 함수를 쓴다.

    road=True면 도로 경로(OSRM)를 받아 polyline_kind='road', 실패하거나 road=False면 직선('straight')과 어림값.
    use_ai=True면 검색 문장의 의도를 AI(Gemini, ai_intent.py)로도 읽는다. 키가 없거나 실패하면 단어 목록만 쓴다.
    """
    ai_keys = None
    ai_places: list[str] = []
    if use_ai:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I 실행에서도 같은 폴더 모듈을 찾게
        from ai_intent import analyze, load_env
        load_env()
        ai = analyze(query, INTENTS)
        ai_keys = ai["intents"] if ai else None
        ai_places = ai["places"] if ai else []
    f = Filters.from_mapping(filters or {})
    stops = max(2, min(int(stops or CAR["default_stops"]), 7))
    max_routes = max(1, min(int(max_routes or 3), 3))
    scored, intents, w = score_all(query, f, ai_keys or ())
    keys = {it.key for it in intents}
    # 무장애 동행이면 한 구간 운전을 짧게(쉬는 간격을 줄인다)
    leg_max = CAR["leg_max_km_acc"] if ("barrier_free" in keys or f.acc) else CAR["leg_max_km"]
    routes = build_routes(scored, max_routes=max_routes, stops=stops, leg_max_km=leg_max,
                          want_food="food" in keys or f.type == "all", type_filter=f.type)
    out_routes = []
    for i, r in enumerate(routes, 1):
        geom = road_route([s.place.point for s in r]) if road else None
        legs = geom["legs"] if geom else estimate_legs(r)
        drive_km = sum(l["distance_km"] for l in legs)
        drive_min = sum(l["minutes"] for l in legs)
        stay = sum(stay_minutes(s.place) for s in r)
        out_routes.append({
            "id": f"route-{i}",
            "label": f"경로 {i}",
            "color": ROUTE_COLORS[i - 1],
            "score": round(sum(s.total for s in r) / len(r), 3),
            "acc_score": round(sum(s.acc for s in r) / len(r), 3),
            "parking_score": round(sum(s.parking for s in r) / len(r), 3),
            "distance_km": round(drive_km, 1),
            "drive_minutes": drive_min,
            "stay_minutes": stay,
            "total_minutes": drive_min + stay,
            "stops": [{
                "order": k,
                "id": s.place.id,
                "name": s.place.name,
                "kind": s.place.kind,
                "category": s.place.category,
                "addr": s.place.addr,
                "lat": s.place.lat,
                "lng": s.place.lng,
                "scores": {"intent": s.intent, "acc": s.acc, "parking": s.parking, "total": s.total},
                "tags": s.tags,
                "acc_has_data": s.place.acc_has_data,
                "parking": s.parking_info,
                "source": s.place.source,
                "place_id": s.place.ui_id,
                "stay_minutes": stay_minutes(s.place),
                "leg": legs[k - 2] if k > 1 else None,  # 이전 경유지에서 오는 운전 구간
            } for k, s in enumerate(r, 1)],
            "polyline": geom["coords"] if geom else route_polyline(r),
            "polyline_kind": "road" if geom else "straight",
        })
    return {
        "query": query,
        "mode": "car",
        "filters": f.__dict__,
        "intents": [{"key": it.key, "label": it.label} for it in intents],
        # 의도를 누가 읽었는지: ai = Gemini + 단어 목록, keywords = 단어 목록만
        "intent_source": "ai" if ai_keys is not None else "keywords",
        # AI가 문장에서 뽑은 장소 이름(말한 순서). 실제 장소와 맞춰 코스에 고정하는 일은 웹(anchors.ts)이 한다.
        "ai_places": ai_places,
        "weights": {k: round(v, 3) for k, v in w.items()},
        "candidates": len(scored),
        "routes": out_routes,
    }


EXPORT_SCHEMA = "jdt-course-v1"
EXPORT_PATH = DATA / "export" / "course" / "v1" / "places.json"
# 정적 화면(Live Server·vite preview)의 브라우저 추천이 Python과 같은 결과를 내는지 확인하는 기준 질의(web 단위 시험)
GOLDEN_QUERIES: list[tuple[str, dict[str, str]]] = [
    ("장애가 있는 아이와 산책하고 싶어요", {"acc": "first"}),
    ("근대 역사 맛집", {"parking": "only"}),
    ("", {"acc": "only", "type": "food"}),
    ("강아지랑 바다 산책", {}),
    ("부모님과 주차 편한 맛집 코스", {"type": "tour"}),
    ("은파호수공원에서 휠체어로 산책", {}),
]


def export_static(path: Path = EXPORT_PATH) -> dict[str, Any]:
    """질의와 무관한 부분(원천 파싱·무장애·주차 점수·태그)을 JSON으로 내보낸다.

    서버 없이 정적으로 띄운 화면은 이 파일과 web/src/course/engine.ts로 같은 경로를 만든다.
    의도 사전·불용어도 여기서 함께 내보내므로 규칙은 이 파일 한 곳에서만 고친다.
    """
    places, lots = load_places()
    rows = []
    for p in places:
        sp, ptags, pinfo = score_parking(p, lots)
        rows.append({
            "id": p.id, "name": p.name, "kind": p.kind, "category": p.category, "lat": p.lat, "lng": p.lng,
            "addr": p.addr, "lcls": p.lcls, "acc": round(p.acc_score, 3), "acc_tags": p.acc_tags,
            "acc_has_data": p.acc_has_data, "pet": p.pet, "source": p.source, "place_id": p.ui_id,
            "parking": round(sp, 3), "parking_tags": ptags, "parking_info": pinfo,
        })
    golden = []
    for q, f in GOLDEN_QUERIES:
        r = recommend_courses(q, f, road=False)
        golden.append({"q": q, "filters": f, "intents": [i["key"] for i in r["intents"]], "candidates": r["candidates"],
                       "routes": [[s["id"] for s in rt["stops"]] for rt in r["routes"]],
                       "drive_minutes": [rt["drive_minutes"] for rt in r["routes"]]})
    doc = {
        "schema": EXPORT_SCHEMA,
        "intents": [{"key": it.key, "label": it.label, "triggers": list(it.triggers), "name_kw": list(it.name_kw),
                     "lcls_prefix": list(it.lcls_prefix), "categories": list(it.categories)} for it in INTENTS],
        "stopwords": list(EXTRA_STOPWORDS),
        "car": CAR,
        # 공영주차장(브라우저가 검색어에 나온 장소의 근처 주차장을 계산할 때 쓴다. score_parking과 같은 규칙)
        "lots": [{"id": l.id, "name": l.name, "lat": l.lat, "lng": l.lng, "disabled": l.disabled,
                  "place_id": ui_id_for_parking(l.id)} for l in load_places()[1]],
        "places": rows,
        "golden": golden,
    }
    _write_json(path, doc)
    _write_json(FESTIVAL_EXPORT_PATH, export_festivals())
    # 장소 찾기 검색창이 "장소 이름 찾기"와 "여행 문장(코스 추천)"을 가르는 데 쓰는 작은 파일(의도 단어만).
    _write_json(path.parent / "intents.json", {"schema": "jdt-course-intents-v1",
                                               "triggers": sorted({t for it in INTENTS for t in it.triggers})})
    return doc


def _write_json(path: Path, doc: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    tmp.replace(path)


# ─────────────────────────── 축제(팝업 → 경로에 추가) ───────────────────────────
# 축제 목록은 사람이 고치는 작은 CSV다. 좌표가 비면 TourAPI 행사(content_id)의 좌표를 쓴다.
# 지난 축제도 장소는 그대로라 코스에 넣을 수 있다(화면에 '종료'로 표시).
FESTIVAL_CSV = DATA / "festivals" / "gunsan_festivals.csv"
FESTIVAL_EXPORT_PATH = DATA / "export" / "course" / "v1" / "festivals.json"
FESTIVAL_STAY_MIN = 90


def _iso_date(v: Any) -> str:
    s = clean_str(v).replace(".", "-").replace("/", "-")
    m = re.fullmatch(r"(\d{4})-?(\d{1,2})-?(\d{1,2})", s)
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def export_festivals() -> dict[str, Any]:
    tour = {first_of(r, "content_id"): r for r in read_csv(DATA / "clean" / "tour_spots.csv")}
    _, lots = load_places()
    out = []
    for r in read_csv(FESTIVAL_CSV):
        cid = first_of(r, "content_id")
        src = tour.get(cid, {})
        lat = to_float(first_of(r, "lat")) or to_float(first_of(src, "lat"))
        lng = to_float(first_of(r, "lng")) or to_float(first_of(src, "lng"))
        if not valid_coord(lat, lng):
            continue  # 좌표 없는 축제는 경로에 넣을 수 없다
        name = first_of(r, "name") or first_of(src, "name")
        place = Place(id=f"fest:{first_of(r, 'id') or cid}", name=name, kind="festival", category="축제", lat=lat, lng=lng,
                      addr=first_of(src, "addr"))
        _, _, pinfo = score_parking(place, lots)
        out.append({
            "id": place.id, "content_id": cid, "name": name, "emoji": first_of(r, "emoji") or "🎉",
            "start": _iso_date(r.get("start")), "end": _iso_date(r.get("end")) or _iso_date(r.get("start")),
            "venue": first_of(r, "venue"), "addr": place.addr, "desc": first_of(r, "desc"),
            "lat": lat, "lng": lng, "parking": pinfo,
            "place_id": f"P-tourapi-{cid}" if f"P-tourapi-{cid}" in _ui_places()[0] else "",
        })
    return {"schema": "jdt-festivals-v1", "stay_minutes": FESTIVAL_STAY_MIN,
            "detour": CAR["detour"], "speed_kmh": CAR["speed_kmh"], "festivals": out}


def main() -> None:
    ap = argparse.ArgumentParser(description="군산 맞춤형 코스 추천")
    ap.add_argument("--export", action="store_true", help=f"정적 화면용 JSON을 {EXPORT_PATH.relative_to(ROOT)}에 쓴다")
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--type", default="all")
    ap.add_argument("--acc", default="")
    ap.add_argument("--parking", default="")
    ap.add_argument("--pet", default="")
    ap.add_argument("--stops", type=int, default=None, help=f"경유지 수(기본 {CAR['default_stops']}: 관광지 4 + 점심 1)")
    ap.add_argument("--no-road", action="store_true", help="도로 경로(OSRM)를 받지 않고 직선·어림값만")
    ap.add_argument("--ai", action="store_true", help="의도를 AI(Gemini, .env의 GEMINI_API_KEY)로도 읽는다")
    ap.add_argument("--json", action="store_true", help="폴리라인까지 JSON으로 출력")
    a = ap.parse_args()
    if a.export:
        doc = export_static()
        print(f"[course] 장소 {len(doc['places'])}곳 → {EXPORT_PATH.relative_to(ROOT)}")
        return
    res = recommend_courses(a.query, {"type": a.type, "acc": a.acc, "parking": a.parking, "pet": a.pet}, stops=a.stops,
                            road=not a.no_road, use_ai=a.ai)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    print("의도:", ", ".join(i["label"] for i in res["intents"]) or "(없음)", f"[{res['intent_source']}]", "| 가중치:", res["weights"], "| 후보:", res["candidates"])
    for r in res["routes"]:
        print(f"\n[{r['label']}] 평균 {r['score']} · 무장애 {r['acc_score']} · 주차 {r['parking_score']} · "
              f"운전 {r['distance_km']}km {r['drive_minutes']}분 · 체류 포함 {r['total_minutes'] // 60}시간 {r['total_minutes'] % 60}분"
              f" · 선 {r['polyline_kind']}({len(r['polyline'])}점)")
        for s in r["stops"]:
            leg = f" ← {s['leg']['distance_km']}km·{s['leg']['minutes']}분" if s["leg"] else ""
            park = f" | 주차 {s['parking']['name']} {s['parking']['distance_m']}m" if s["parking"] else ""
            print(f"  {s['order']}. {s['name']} ({s['category']}){leg} total={s['scores']['total']}{park}")


if __name__ == "__main__":
    main()
