# 최종 실행 결과 (자동 생성)

- 실행: `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/run_all_checks.py` · 2026-12-05T00:44:20+09:00 · 2037.4초
- 단계: PASS 22 · FAIL 0 · SKIPPED 0 (건너뛴 단계는 성공으로 세지 않는다)

| 단계 | 결과 | 요약 | 초 | 명령 |
|---|---|---|---|---|
| 그래프 재생성(RDF·JSON-LD·manifest) | **PASS** | 480,800 | 302.6 | `py -3.12 -X utf8 scripts/jsonld/mapping_graph.py` |
| 저장소 검증기(원천 ↔ 그래프 불변식) | **PASS** | [] | 27.9 | `py -3.12 -X utf8 scripts/jsonld/validate_mapping.py` |
| 런타임 단위 시험 | **PASS** | Ran 5 tests — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 8.0 | `py -3.12 -X utf8 scripts/jsonld/test_mapping_runtime.py` |
| JSON-LD 구조 검사 | **PASS** | {"triples": 480800, "errors": [], "core_places": {"tourapi": 330, "foodservice": 5975, "parking": 176}, "foodservice_input_rows": 18404, "foodservice_selected_rows": 5975, "foodservice_excluded_rows": | 27.3 | `py -3.12 -X utf8 scripts/jsonld/check_jsonld.py` |
| SHACL 형상 검증(전체 그래프) | **PASS** | "conforms": true "violations": 0 "warnings": 5 | 198.7 | `py -3.12 -X utf8 scripts/jsonld/validate_shacl.py` |
| 정제 검증(V1~) | **PASS** | """ | 10.4 | `py -3.12 -X utf8 scripts/clean/09_validate.py` |
| 재감사: 원천 → 정제 → RDF 값 대조 | **PASS** | PASS [REL-RANK] [행 (어휘표 없음)] 주어 장소별 rank = 거리 순위 — MATCH 3913 — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 36.2 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/audit_source_values.py` |
| 재감사: 어휘표 79행 ↔ RDF | **PASS** | PASS [MAP-13] 어휘표 ⊑ 상위 선언이 그래프 어휘에 있음 — 10 (기대 10) — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 6.3 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/audit_mapping.py` |
| 12-03 뷰어 데이터 재빌드 | **PASS** | 완료 29s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 | 30.1 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py` |
| 12-03 뷰어 데이터 일치 검사 | **PASS** | 합계 = 샤드의 계보 줄 수 — 66,844 줄 · {'PASS': 59895, 'EMPTY': 468, 'PARTIAL': 6481} PASS 화면 파일에 절대경로·사용자명·대표자명·API 키 없음 PASS DATA_PROVENANCE.json에 절대경로 없음 합계 PASS 37 · FAIL 0 · 49.5s | 52.2 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_data_consistency.py` |
| 12-03 뷰어 브라우저 검사 | **PASS** | 합계 PASS 43 · FAIL 0 | 11.3 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_ui_playwright.py` |
| 12-04 뷰어 데이터 재빌드 | **PASS** | 완료 32s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 00:01:26 ② JSON-LD·계약·정제·검토 파일 읽기 00:01:26 ③ 장면 A — 연결 공백·보완 정보 상태 00:01:26 ④ 장면 B·C — 장소별 관계(레인)·계보 00:01:28 ⑤ 장면 D-1 — 동일 장소 후보 비교 00:01:28 ⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축) 00:01:30 ⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질  — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 45.1 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py` |
| 12-04 뷰어 수치 독립 재계산 | **PASS** | 67/67 PASS · 31s — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 33.2 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py` |
| 12-04 뷰어 브라우저 과업 | **PASS** | 64/64 PASS · 23s — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 23.6 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/tests/test_viewer_tasks.py` |
| 서비스 화면 데이터 재생성(npm run data) | **PASS** | [course] 장소 6371곳 → data\export\course\v1\places.json — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 36.3 | `npm run data` (작업 폴더 web) |
| 서비스 화면 단위 시험(vitest) | **PASS** | Tests 49 passed (49) Start at 00:41:20 Duration 555ms (tests 53%, import 35%, transform 8%, worker 4%) — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 3.1 | `npx vitest run` (작업 폴더 web) |
| 서비스 화면 타입 검사 | **PASS** | > tsc --noEmit -p tsconfig.json — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 1.1 | `npm run typecheck` (작업 폴더 web) |
| 재감사 전체(8개 스크립트 + 회귀 시험) | **PASS** | 합계: {'PASS': 151, 'INFO': 21, 'PARTIAL': 2} — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 431.5 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/run_all.py` |
| 전수 대조: 입력 파일에서 다시 만든 기대 트리플 = 그래프 트리플 | **PASS** | 그래프 480,800 · 기대 480,800 · 일치 480,800 · 그래프에만 0 · 기대에만 0 — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 26.9 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/full_population_check.py` |
| 2차 점검 독립 검사(차이 분류·의미 분류표·연결 재집계·축제·우편번호·새 형상) | **PASS** | 합계: {'INFO': 4, 'PASS': 19} · 40초 — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 43.4 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/round2_checks.py` |
| 누적 독립 검증(1차 수정 전 그래프 기준) | **PASS** | 합계: {'PASS': 67, 'INFO': 3} · 74초 — 다시 실행함. 앞선 시도: PASS(종료 코드 0), PASS(종료 코드 0) | 78.0 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/verify_cumulative.py` |
| 생성기 결정성(조건을 바꾼 2회 빌드 = 저장소 산출물) | **PASS** | 결정성: PASS · 파일 6개 · 빌드 302.9초 + 300.9초 | 604.2 | `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/check_determinism.py` |
