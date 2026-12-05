# 최종 실행 결과 (자동 생성)

- 실행: `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/run_all_checks.py` · 2026-12-05T02:32:28+09:00 · 2245.4초
- 단계: PASS 23 · FAIL 0 · SKIPPED 0 (건너뛴 단계는 성공으로 세지 않는다)

| 단계 | 결과 | 요약 | 초 | 명령 |
|---|---|---|---|---|
| 그래프 재생성(RDF·JSON-LD·manifest) | **PASS** | 480,810 | 301.6 | `py -3.12 -X utf8 scripts/jsonld/mapping_graph.py` |
| 저장소 검증기(원천 ↔ 그래프 불변식) | **PASS** | [] | 27.1 | `py -3.12 -X utf8 scripts/jsonld/validate_mapping.py` |
| 런타임 단위 시험 | **PASS** | Ran 5 tests | 7.1 | `py -3.12 -X utf8 scripts/jsonld/test_mapping_runtime.py` |
| JSON-LD 구조 검사 | **PASS** | {"triples": 480810, "errors": [], "core_places": {"tourapi": 330, "foodservice": 5975, "parking": 176}, "foodservice_input_rows": 18404, "foodservice_selected_rows": 5975, "foodservice_excluded_rows": | 26.5 | `py -3.12 -X utf8 scripts/jsonld/check_jsonld.py` |
| SHACL 형상 검증(전체 그래프) | **PASS** | "conforms": true "violations": 0 "warnings": 5 | 200.9 | `py -3.12 -X utf8 scripts/jsonld/validate_shacl.py` |
| 정제 검증(V1~) | **PASS** | """ | 11.0 | `py -3.12 -X utf8 scripts/clean/09_validate.py` |
| 재감사: 원천 → 정제 → RDF 값 대조 | **PASS** | PASS [REL-RANK] [행 (어휘표 없음)] 주어 장소별 rank = 거리 순위 — MATCH 3913 | 33.3 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/reaudit/scripts/audit_source_values.py` |
| 재감사: 어휘표 79행 ↔ RDF | **PASS** | PASS [MAP-13] 어휘표 ⊑ 상위 선언이 그래프 어휘에 있음 — 10 (기대 10) | 6.0 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/reaudit/scripts/audit_mapping.py` |
| 12-03 뷰어 데이터 재빌드 | **PASS** | 완료 28s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 | 29.8 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py` |
| 12-03 뷰어 데이터 일치 검사 | **PASS** | 합계 = 샤드의 계보 줄 수 — 66,844 줄 · {'PASS': 59895, 'EMPTY': 468, 'PARTIAL': 6481} PASS 화면 파일에 절대경로·사용자명·대표자명·API 키 없음 PASS DATA_PROVENANCE.json에 절대경로 없음 합계 PASS 37 · FAIL 0 · 49.0s | 51.7 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_data_consistency.py` |
| 12-03 뷰어 브라우저 검사 | **PASS** | 합계 PASS 43 · FAIL 0 | 9.7 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_ui_playwright.py` |
| 12-04 뷰어 데이터 재빌드 | **PASS** | 완료 28s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 02:07:21 ② JSON-LD·계약·정제·검토 파일 읽기 02:07:22 ③ 장면 A — 연결 공백·보완 정보 상태 02:07:22 ④ 장면 B·C — 장소별 관계(레인)·계보 02:07:24 ⑤ 장면 D-1 — 동일 장소 후보 비교 02:07:24 ⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축) 02:07:26 ⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질  | 42.1 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py` |
| 12-04 뷰어 수치 독립 재계산 | **PASS** | 67/67 PASS · 26s | 27.2 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py` |
| 12-04 뷰어 브라우저 과업 | **PASS** | 64/64 PASS · 19s | 19.8 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/tests/test_viewer_tasks.py` |
| 서비스 화면 데이터 재생성(npm run data) | **PASS** | [course] 장소 6371곳 → data\export\course\v1\places.json | 34.0 | `npm run data` (작업 폴더 web) |
| 서비스 화면 단위 시험(vitest) | **PASS** | Tests 49 passed (49) Start at 02:08:52 Duration 594ms (tests 55%, import 34%, transform 7%, worker 4%) | 3.0 | `npx vitest run` (작업 폴더 web) |
| 서비스 화면 타입 검사 | **PASS** | > tsc --noEmit -p tsconfig.json | 1.1 | `npm run typecheck` (작업 폴더 web) |
| 재감사 전체(8개 스크립트 + 회귀 시험) | **PASS** | 합계: {'PASS': 154, 'INFO': 21} | 401.2 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/reaudit/scripts/run_all.py` |
| 전수 대조: 입력 파일에서 다시 만든 기대 트리플 = 그래프 트리플 | **PASS** | 그래프 480,810 · 기대 480,810 · 일치 480,810 · 그래프에만 0 · 기대에만 0 | 24.7 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/full_population_check.py` |
| 회차 독립 검사(차이 분류·의미 분류표·연결 재집계·축제·우편번호·형상) | **PASS** | 합계: {'INFO': 4, 'PASS': 20} · 38초 | 40.6 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/round3_checks.py` |
| 누적 독립 검증(1차 수정 전 그래프 기준) | **PASS** | 합계: {'PASS': 68, 'INFO': 3} · 71초 | 74.6 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/verify_cumulative.py` |
| 검증기 교차 검사(직접 작성 판독기·결함 주입 10종·분리 형상 음성 시험) | **PASS** | 합계: {'PASS': 5} | 273.9 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/independent_crosscheck.py` |
| 생성기 결정성(조건을 바꾼 2회 빌드 = 저장소 산출물) | **PASS** | 결정성: PASS · 파일 6개 · 빌드 298.5초 + 299.7초 | 598.4 | `py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/check_determinism.py` |
