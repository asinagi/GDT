# JDT 웹 UI(UI-V0)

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
