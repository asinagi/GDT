"""AI 의도 해석(ai_intent.py) 시험. 네트워크·실제 키 없이 돈다(urlopen을 가짜로 바꾼다).

실행:  py -3 -I -X utf8 scripts/course/test_ai_intent.py -v   (저장소 루트에서)
"""
from __future__ import annotations

import io
import json
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_intent  # noqa: E402
from recommender import INTENTS, recommend_courses  # noqa: E402

KEYS = [it.key for it in INTENTS]


def gemini_body(keys: list[str]) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": json.dumps({"intents": keys})}]}}]}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(keys: list[str], seen: list):
    def _open(req, timeout=None):
        seen.append(req)
        return FakeResponse(json.dumps(gemini_body(keys)).encode("utf-8"))
    return _open


class AiIntentTest(unittest.TestCase):
    def setUp(self):
        ai_intent._cache.clear()
        ai_intent._cooldown_until = 0.0
        self.env = mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-not-real", "GEMINI_MODEL": "test-model"})
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_no_key_means_keywords(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.assertIsNone(ai_intent.detect_intents_ai("멍멍이랑 바람 쐬기", INTENTS))
            r = recommend_courses("부모님과 역사 박물관", {}, road=False, use_ai=True)
            self.assertEqual(r["intent_source"], "keywords")

    def test_request_shape(self):
        seen: list = []
        with mock.patch("urllib.request.urlopen", fake_urlopen(["pet", "walk"], seen)):
            self.assertEqual(ai_intent.detect_intents_ai("멍뭉이 데리고 바닷바람", INTENTS), ["pet", "walk"])
        req = seen[0]
        self.assertIn("/models/test-model:generateContent", req.full_url)
        self.assertEqual(req.get_header("X-goog-api-key"), "test-key-not-real")  # 키는 헤더로(URL에 넣지 않는다)
        self.assertNotIn("test-key-not-real", req.full_url)
        body = json.loads(req.data.decode("utf-8"))
        enum = body["generationConfig"]["responseSchema"]["properties"]["intents"]["items"]["enum"]
        self.assertEqual(enum, KEYS)
        self.assertIn("멍뭉이 데리고 바닷바람", body["contents"][0]["parts"][0]["text"])

    def test_unknown_keys_dropped_and_cached(self):
        seen: list = []
        with mock.patch("urllib.request.urlopen", fake_urlopen(["pet", "nope", "pet"], seen)):
            self.assertEqual(ai_intent.detect_intents_ai("고양이", INTENTS), ["pet"])
            self.assertEqual(ai_intent.detect_intents_ai("고양이", INTENTS), ["pet"])
        self.assertEqual(len(seen), 1)  # 같은 문장은 다시 묻지 않는다

    def test_http_error_falls_back_and_cools_down(self):
        calls: list = []

        def boom(req, timeout=None):
            calls.append(1)
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)

        with mock.patch("urllib.request.urlopen", boom):
            self.assertIsNone(ai_intent.detect_intents_ai("문장 하나", INTENTS))
            self.assertIsNone(ai_intent.detect_intents_ai("문장 둘", INTENTS))
        self.assertEqual(len(calls), 1)  # 한도 초과는 다른 모델로 넘어가지 않고, 뒤에는 잠시 묻지 않는다
        self.assertIn("HTTP 429", ai_intent.last_error())

    def test_busy_model_tries_next_model(self):
        tried: list = []

        def busy_then_ok(req, timeout=None):
            tried.append(req.full_url.split("/models/")[1].split(":")[0])
            if len(tried) == 1:
                raise urllib.error.HTTPError(req.full_url, 503, "Service Unavailable", {}, None)
            return FakeResponse(json.dumps(gemini_body(["walk"])).encode("utf-8"))

        with mock.patch("urllib.request.urlopen", busy_then_ok):
            self.assertEqual(ai_intent.detect_intents_ai("바닷바람 쐬며 걷기", INTENTS), ["walk"])
        self.assertEqual(tried, ["test-model", "gemini-flash-latest"])

    def test_places_in_spoken_order(self):
        # AI가 뽑은 장소 이름(말한 순서)이 응답에 실린다. 실제 장소와 맞추는 건 웹이 한다.
        body = {"candidates": [{"content": {"parts": [{"text": json.dumps(
            {"intents": ["walk", "food"], "places": ["은파", "고래설렁탕", "메가커피", "고래설렁탕", " "]})}]}}]}

        def _open(req, timeout=None):
            return FakeResponse(json.dumps(body).encode("utf-8"))

        with mock.patch("urllib.request.urlopen", _open):
            r = recommend_courses("은파에서 산책후 고래설렁탕에서 밥먹고 근처 메가 커피좀", {}, road=False, use_ai=True)
        self.assertEqual(r["ai_places"], ["은파", "고래설렁탕", "메가커피"])  # 중복·빈 값은 뺀다
        self.assertEqual(r["intent_source"], "ai")
        req_schema = ai_intent.build_request("x", INTENTS)["generationConfig"]["responseSchema"]
        self.assertIn("places", req_schema["required"])

    def test_bad_body_is_none(self):
        self.assertIsNone(ai_intent.parse_response({"candidates": []}, KEYS))
        self.assertIsNone(ai_intent.parse_response({"candidates": [{"content": {"parts": [{"text": "not json"}]}}]}, KEYS))

    def test_ai_intents_merge_with_keywords(self):
        # 단어 목록이 못 읽는 표현을 AI가 읽으면 그 의도가 더해진다(단어 목록 의도는 그대로).
        seen: list = []
        q = "다리가 불편하신 엄마랑 옛날 건물 구경"
        base = recommend_courses(q, {}, road=False)
        with mock.patch("urllib.request.urlopen", fake_urlopen(["barrier_free", "history"], seen)):
            r = recommend_courses(q, {}, road=False, use_ai=True)
        self.assertEqual(r["intent_source"], "ai")
        got = [i["key"] for i in r["intents"]]
        self.assertIn("barrier_free", got)
        self.assertTrue({i["key"] for i in base["intents"]} <= set(got))


if __name__ == "__main__":
    unittest.main()
