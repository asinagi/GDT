"""MapLibre GL JS(web/ 의존성 6.15.0)를 file:// 에서도 열리는 일반 스크립트로 바꿔 viewer/vendor/에 둔다.

MapLibre 6은 ES 모듈(.mjs)만 배포한다. 더블클릭으로 연 페이지(file://)는 모듈 스크립트와 모듈 워커를 불러오지 못하므로,
  1) 본체 끝의 export{...}를 window.maplibregl 대입으로 바꾸고 전체를 함수로 감싼다.
  2) import.meta.url(워커 기본 주소 계산에만 쓰임)을 document.baseURI로 바꾼다.
  3) 워커 소스는 문자열로 담아 두고, 페이지가 Blob URL로 만들어 setWorkerUrl에 넘긴다.
  4) 워커 소스 끝의 기본 내보내기(export) 한 줄을 지워 일반(classic) 워커로 돌게 한다(아래 주석).
그 밖의 코드는 고치지 않는다. 치환 대상의 개수·모양이 예상과 다르면 멈춘다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-visual-redesign-2026-12-05/scripts/build_vendor.py
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
SRC = ROOT / "web/node_modules/maplibre-gl"
OUT = HERE / "viewer/vendor"


def main():
    pkg = json.loads((SRC / "package.json").read_text(encoding="utf-8"))
    main_js = (SRC / "dist/maplibre-gl.mjs").read_text(encoding="utf-8")
    worker_js = (SRC / "dist/maplibre-gl-worker.mjs").read_text(encoding="utf-8")

    main_js = re.sub(r"\n//# sourceMappingURL=.*\s*$", "\n", main_js)
    worker_js = re.sub(r"\n//# sourceMappingURL=.*\s*$", "\n", worker_js)

    n_meta = main_js.count("import.meta.url")
    if n_meta != 2:
        sys.exit(f"import.meta.url 사용처가 2곳이 아니다({n_meta}). MapLibre 버전이 바뀌었으면 이 스크립트를 다시 확인한다.")
    main_js = main_js.replace("import.meta.url", "document.baseURI")

    # 4) file:// 페이지에서 Edge·Chrome은 Blob URL의 '모듈' 워커를 막고 '일반' 워커만 허용한다(직접 시험함).
    #    워커 소스 끝의 export 한 줄(기본 내보내기, 워커 안에서 쓰이지 않음)을 지워 일반 워커로 돌 수 있게 한다.
    #    MapLibre는 주소가 .cjs로 끝나면 일반 워커를 만든다. 페이지는 Blob URL 뒤에 '#maplibre-worker.cjs'를 붙인다.
    w_exports = re.findall(r"export\{[A-Za-z_$][\w$]* as default\};?", worker_js)
    if len(w_exports) != 1 or "import.meta" in worker_js:
        sys.exit("워커 소스의 export 문이 하나가 아니거나 import.meta를 쓴다. 변환하지 않는다.")
    worker_js = worker_js.replace(w_exports[0], "")

    exports = list(re.finditer(r"export\{([^}]*)\};?", main_js))
    if len(exports) != 1 or re.search(r"(^|[;}\n])\s*import[\s{*]", main_js):
        sys.exit("본체의 export 문이 하나가 아니거나 정적 import가 있다. 변환하지 않는다.")
    m = exports[0]
    pairs = []
    for part in m.group(1).split(","):
        local, _, exported = part.strip().partition(" as ")
        pairs.append(f"{json.dumps(exported or local)}:{local}")
    main_js = main_js[: m.start()] + "window.maplibregl={" + ",".join(pairs) + "};" + main_js[m.end():]
    main_js = "/* MapLibre GL JS " + pkg["version"] + " (BSD-3-Clause) - converted from maplibre-gl.mjs for file:// use; see build_vendor.py */\n(function(){\n" + main_js + "\n})();\n"

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "maplibre-gl.js").write_text(main_js, encoding="utf-8", newline="\n")
    (OUT / "maplibre-gl-worker.js").write_text(
        "/* MapLibre GL JS " + pkg["version"] + " worker source (BSD-3-Clause), loaded via Blob URL */\nwindow.__MAPLIBRE_WORKER_SRC=" + json.dumps(worker_js) + ";\n",
        encoding="utf-8", newline="\n")
    shutil.copyfile(SRC / "dist/maplibre-gl.css", OUT / "maplibre-gl.css")
    shutil.copyfile(SRC / "LICENSE.txt", OUT / "MAPLIBRE_LICENSE.txt")
    for f in sorted(OUT.iterdir()):
        print(f.name, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()[:16])
    print("maplibre-gl", pkg["version"], "exports", len(pairs))


if __name__ == "__main__":
    main()
