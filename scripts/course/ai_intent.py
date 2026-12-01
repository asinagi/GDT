"""검색 문장의 여행 의도를 AI(Google Gemini API, 무료 등급 가능)로 읽는다. 표준 라이브러리만 쓴다.

- 키는 저장소 루트 .env 의 GEMINI_API_KEY(Git 제외). 브라우저에는 절대 넣지 않는다. 이 모듈은 Python 추천 서버에서만 쓴다.
- AI는 "의도 고르기"만 한다. 고를 수 있는 의도는 recommender.INTENTS 의 key로 정해져 있고(응답 형식을 JSON 스키마로 고정),
  동선 계산·점수는 지금 규칙 그대로다.
- 키가 없거나, 시간 초과·한도 초과·응답 이상이면 None 을 돌려주고 호출한 쪽이 단어 목록 방식으로 되돌아간다.

환경 변수(.env):
  GEMINI_API_KEY=...            필수(없으면 AI를 쓰지 않는다)
  GEMINI_MODEL=gemini-flash-latest   선택(모델 이름이 바뀌면 여기만 고친다)
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-flash-latest"
TIMEOUT_S = 6.0
# 바쁨·이름 바뀜이면 이 순서로 다음 모델을 한 번 더 시도한다(GEMINI_MODEL이 있으면 맨 앞).
FALLBACK_MODELS = ("gemini-flash-latest", "gemini-flash-lite-latest")
RETRY_NEXT_MODEL = {404, 500, 502, 503, 504}
# 실패 뒤 잠시 쉬었다가 다시 시도한다(매 요청마다 기다리지 않게). 한도 초과(429)는 길게, 바쁨은 짧게.
COOLDOWN_S = 60.0
BUSY_COOLDOWN_S = 15.0


def models() -> list[str]:
    first = os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
    return list(dict.fromkeys([first, *FALLBACK_MODELS]))

_cache: dict[str, dict[str, list[str]]] = {}
_cooldown_until = 0.0
_last_error = ""


def load_env(path: Path = ROOT / ".env") -> None:
    """간단한 .env 읽기(KEY=VALUE, # 주석). 이미 있는 환경 변수는 덮어쓰지 않는다. 값은 출력하지 않는다."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.replace("export ", "").strip()
        v = v.strip().strip("\"'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def available() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def last_error() -> str:
    """마지막 실패 이유(키 값은 들어가지 않는다)."""
    return _last_error


def build_request(query: str, intents: Iterable[Any]) -> dict[str, Any]:
    """Gemini 요청 본문. 고를 수 있는 의도와 뜻풀이를 주고, JSON(intents 배열)으로만 답하게 한다."""
    items = list(intents)
    keys = [it.key for it in items]
    menu = "\n".join(f"- {it.key}: {it.label} (예시 단어: {', '.join(it.triggers[:8])})" for it in items)
    prompt = (
        "너는 군산 자차 당일치기 여행 검색 문장을 읽는 도우미다. 두 가지를 JSON으로 답한다.\n"
        "1) intents: 아래 목록에서 문장에 해당하는 의도 key만 고른다. 없으면 빈 배열.\n"
        "   예시 단어에 없는 표현도 뜻이 같으면 고른다(예: '멍멍이' → pet, '할머니가 다리가 불편' → barrier_free).\n"
        "2) places: 문장에서 사용자가 가고 싶다고 말한 구체적인 가게·장소·지명·축제 이름을 말한 순서대로 뽑는다.\n"
        "   - 조사·동사·'좀' 같은 말은 떼고 이름만 쓴다(예: '고래설렁탕에서 밥먹고' → '고래설렁탕', '메가 커피좀' → '메가커피').\n"
        "   - '은파에서 산책'처럼 동네·지명도 넣는다('은파').\n"
        "   - '카페', '맛집', '박물관', '바다'처럼 일반적인 말은 넣지 않는다. 문장에 없는 장소를 지어내지 않는다.\n\n"
        f"의도 목록:\n{menu}\n\n검색 문장: {query}"
    )
    return {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "intents": {"type": "ARRAY", "items": {"type": "STRING", "enum": keys}},
                    "places": {"type": "ARRAY", "items": {"type": "STRING"}},
                },
                "required": ["intents", "places"],
            },
        },
    }


def parse_response(body: dict[str, Any], allowed: Iterable[str]) -> list[str] | None:
    """응답에서 의도 key 목록을 꺼낸다. 형식이 다르면 None."""
    ok = set(allowed)
    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        data = json.loads(text)
        keys = data["intents"]
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if not isinstance(keys, list):
        return None
    out: list[str] = []
    for k in keys:
        if isinstance(k, str) and k in ok and k not in out:
            out.append(k)
    return out


def parse_places(body: dict[str, Any]) -> list[str]:
    """응답에서 장소 이름(말한 순서)을 꺼낸다. 없거나 형식이 다르면 빈 목록."""
    try:
        data = json.loads(body["candidates"][0]["content"]["parts"][0]["text"])
        raw = data.get("places") or []
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return []
    out: list[str] = []
    for x in raw if isinstance(raw, list) else []:
        if isinstance(x, str):
            name = x.strip()[:40]
            if name and name not in out:
                out.append(name)
    return out[:8]


def detect_intents_ai(query: str, intents: Iterable[Any]) -> list[str] | None:
    """AI로 고른 의도 key 목록. 쓸 수 없거나 실패하면 None(→ 단어 목록 방식)."""
    r = analyze(query, intents)
    return r["intents"] if r else None


def analyze(query: str, intents: Iterable[Any]) -> dict[str, list[str]] | None:
    """AI가 읽은 의도 key와 장소 이름(말한 순서). 쓸 수 없거나 실패하면 None.
    장소 이름은 AI가 문장에서 뽑기만 한다. 실제 장소와 맞추는 일은 웹(anchors.ts)이 공공데이터로 한다."""
    global _cooldown_until, _last_error
    q = (query or "").strip()[:200]
    if not q or not available():
        return None
    if q in _cache:
        return _cache[q]
    if time.monotonic() < _cooldown_until:
        return None
    items = list(intents)
    payload = json.dumps(build_request(q, items), ensure_ascii=False).encode("utf-8")
    body = None
    errors: list[str] = []
    # 모델이 바쁘거나(503·500) 이름이 바뀌었으면(404) 다음 모델로 한 번 더. 한도 초과(429)·키 문제(400·403)는 바로 멈춘다.
    for model in models():
        req = urllib.request.Request(
            ENDPOINT.format(model=model),
            data=payload,
            headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as res:
                body = json.loads(res.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            errors.append(f"{model}: HTTP {e.code}")
            e.close()
            if e.code not in RETRY_NEXT_MODEL:
                break
        except (OSError, ValueError) as e:
            errors.append(f"{model}: {type(e).__name__}")
            break
    if body is None:
        _last_error = "; ".join(errors)
        quota = any("HTTP 429" in x for x in errors)
        _cooldown_until = time.monotonic() + (COOLDOWN_S if quota else BUSY_COOLDOWN_S)
        print(f"[ai-intent] Gemini 실패({_last_error}) → 단어 목록 방식", file=sys.stderr)
        return None
    keys = parse_response(body, [it.key for it in items])
    if keys is None:
        _last_error = "응답 형식"
        return None
    _last_error = ""
    if len(_cache) > 500:
        _cache.clear()
    _cache[q] = {"intents": keys, "places": parse_places(body)}
    return _cache[q]
