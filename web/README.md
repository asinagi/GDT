# JDT 웹 UI(UI-V0)

현재 사실 원본은 `../data/entities.json`이다. `scripts/rdf-data.mjs`가 매핑어휘표·원천·생성기 해시를 확인한 뒤
`scripts/ui-data.mjs`와 `scripts/course-data.mjs`가 기존 화면/코스용 JSON을 만든다.
전체 JSON-LD는 개발/빌드 서버의 `/graph/gdt.jsonld`, 백엔드의 `/api/data/graph.jsonld`에서 읽을 수 있다.
로컬 절대 경로: `D:\JDT\data\entities.json`. 생성 의존성은 루트 `requirements.txt`를 설치한다.

React 19 + TypeScript + Vite 8, 지도 MapLibre GL JS 6(OpenFreeMap Positron). 설계 기준은 `docs/ui_design/jdt-ui-blueprint.md`·`jdt-ui-handoff.md`, 개발 보고는 `docs/ui_design/ui_v0_report_2026-11-05.md`.

| 경로 | 내용 |
|---|---|
| `src/data/` | 화면 데이터 타입·읽기(계약 버전 확인)·상태 훅 |
| `src/domain/` | 조건 표시 규칙(문구의 단일 원본), 필터·정렬·선택지 건수·완화 제안, 검색, 용어 |
| `src/components/` | 앱 틀·검색·필터·카드·상세·상태 기호·코드 창·연결 허브 |
| `src/map/` | 지도 래퍼(supercluster 묶음, 버튼 마커, 300m 측지 원) |
| `src/pages/` | 홈·장소 찾기·원천 데이터·데이터 영역·표시 기준 |
| `tests/unit/` | 표본 필터 결과(핸드오프 7.2), 승격 금지 문구(3.6) |
| `tests/e2e/` | 브라우저 인수·상태·반응형 시험(Edge), 검수 캡처 → `docs/ui_design/review/ui_v0/` |
| `scripts/ui-data.mjs` | 화면 데이터 준비(없거나 오래됐으면 `../scripts/ui/build_ui_data.py` 실행) |

화면 데이터는 `../data/export/ui/v0/`에 있어야 한다. 개발 서버와 빌드가 그 폴더를 `/ui/v0/`로 제공한다(`vite.config.ts`의 `publicDir`).
`npm run dev`·`build`·`test` 앞에서 `scripts/ui-data.mjs`가 자동으로 확인·생성하고, `npm run data`는 항상 다시 만든다.
설치·실행 절차와 문제 해결은 저장소 [README 9장](../README.md#9-웹-uiui-v0)에 있다.

생성물의 파일 수·SHA-256을 검사하며 상세 JSON 누락·손상도 자동 재생성한다. 이 동작의 회귀 검사는 `npm run test:scripts`로 실행한다.
`npm run e2e`는 최신 화면 데이터를 포함해 자동 빌드한 뒤 전용 preview 서버를 띄운다. 4173 포트를 비워 둔다.
