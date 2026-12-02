"""코스 추천 API(표준 라이브러리 HTTP 서버). Vite 개발 서버가 /api 를 여기로 넘긴다(web/vite.config.ts).

실행:  py -3 -I -X utf8 scripts/course/api_server.py            → http://127.0.0.1:8765
요청:  GET /api/course/recommend?q=장애가 있는 아이와 산책&acc=first&parking=only&type=all&pet=&stops=5&road=1
       POST /api/course/recommend  {"q": "...", "filters": {"acc": "first"}, "stops": 5, "road": true}
응답:  recommender.recommend_courses() 결과(JSON). routes[i].polyline 은 [lng, lat] 배열.
       자차 기준: road=1(기본)이면 OSRM 도로 경로(polyline_kind=road), 실패하면 직선(straight)과 어림 시간.
"""
from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.course import recommender as engine  # noqa: E402
load_places, recommend_courses = engine.load_places, engine.recommend_courses
import ai_intent  # noqa: E402
from scripts.jsonld import graph_data as GD  # noqa: E402

PATH = "/api/course/recommend"
ALLOWED_ORIGINS = {"http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173", "http://127.0.0.1:4173"}
_GRAPH_SIGNATURE = None


def refresh_graph():
    global _GRAPH_SIGNATURE
    signature = (GD.PATH.stat().st_mtime_ns, GD.MANIFEST.stat().st_mtime_ns)
    if signature != _GRAPH_SIGNATURE:
        GD.load()
        engine.load_places.cache_clear()
        engine._ui_places.cache_clear()
        _GRAPH_SIGNATURE = signature


class Handler(BaseHTTPRequestHandler):
    server_version = "JDTCourse/1.0"

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _run(self, q: str, filters: dict, stops, routes, road=True) -> None:
        try:
            refresh_graph()
            self._send(200, recommend_courses(q[:200], filters, stops=stops or None, max_routes=routes or 3,
                                                 road=str(road).lower() not in {"0", "false", "no"},
                                                 use_ai=ai_intent.available()))
        except (TypeError, ValueError) as e:
            self._send(400, {"error": str(e)})

    def do_GET(self) -> None:  # noqa: N802
        u = urlparse(self.path)
        try:
            refresh_graph()
        except (OSError, ValueError) as e:
            self._send(503, {"error": "RDF 데이터 파일을 검증하지 못했습니다.", "detail": str(e)})
            return
        if u.path in {"/api/data/graph", "/api/data/graph.jsonld", "/api/data/graph.ttl"}:
            GD.load()  # Fail closed if the canonical file differs from its manifest.
            path = GD.ROOT / ("data/rdf/gdt.ttl" if u.path.endswith(".ttl") else "data/entities.json")
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/turtle; charset=utf-8" if u.path.endswith(".ttl") else "application/ld+json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)
            return
        if u.path == "/api/health":
            self._send(200, {"ok": True, "ai": ai_intent.available(), "ai_error": ai_intent.last_error(),
                             "data_source": str(GD.PATH.resolve()), "jsonld_url": "/api/data/graph.jsonld"})
            return
        if u.path != PATH:
            self._send(404, {"error": "not found"})
            return
        qs = {k: v[-1] for k, v in parse_qs(u.query).items()}
        filters = {k: qs.get(k, "") for k in ("type", "acc", "parking", "pet")}
        self._run(qs.get("q", ""), filters, qs.get("stops"), qs.get("routes"), qs.get("road", "1"))

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != PATH:
            self._send(404, {"error": "not found"})
            return
        n = min(int(self.headers.get("Content-Length") or 0), 64_000)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid json"})
            return
        self._run(str(body.get("q", "")), body.get("filters") or {}, body.get("stops"), body.get("routes"), body.get("road", True))

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write(f"[course-api] {fmt % args}\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    ai_intent.load_env()  # 저장소 루트 .env 의 GEMINI_API_KEY(있으면 의도 해석에 AI를 쓴다)
    places, lots = load_places()  # 시작할 때 한 번 읽는다
    print("[course-api] 의도 해석: " + ("AI(Gemini) + 단어 목록" if ai_intent.available() else "단어 목록(.env에 GEMINI_API_KEY 없음)"), flush=True)
    print(f"[course-api] 장소 {len(places)}곳 · 공영주차장 {len(lots)}곳 · http://{a.host}:{a.port}{PATH}", flush=True)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
