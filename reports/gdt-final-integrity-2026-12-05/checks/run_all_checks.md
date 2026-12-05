# 최종 실행 결과 (자동 생성)

- 실행: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/run_all_checks.py` · 2026-12-05T18:14:05+09:00 · 2424.3초
- 단계: PASS 29 · FAIL 0 · SKIPPED 0 (건너뛴 단계는 성공으로 세지 않는다)
- 판정: 종료 코드 0이고 출력에 실패 표시(합계 FAIL>0, FAIL 줄, unittest FAILED, n/m PASS의 n≠m, SHACL 위반, 전수 대조 차이)가 없을 때만 PASS

| 단계 | 결과 | 요약 | 초 | 명령 |
|---|---|---|---|---|
| 정제 검증(V01~V21, V05b 포함) | **PASS** | 합계: {'PASS': 21, 'BLOCKED': 5} (경로 생략) SyntaxWarning: invalid escape sequence '\J' """ | 9.8 | `py -3.12 -X utf8 -I scripts/clean/09_validate.py` |
| 계약 산출물 검사(M01~M18) | **PASS** | 합계: {'PASS': 18} | 32.3 | `py -3.12 -X utf8 -I scripts/contract/check_materialization.py` |
| 계약 검사 | **PASS** | 합계: {'PASS': 16} | 6.2 | `py -3.12 -X utf8 -I scripts/contract/check_contract.py` |
| 계약 → XML 재생성(S3-A, 계약 해시 기록) | **PASS** | XML 2개 + manifest.json → data/xml/ (계약 v1.0.1) | 2.4 | `py -3.12 -X utf8 -I scripts/xml/build_xml.py` |
| XML → CSV·HTML 변환(S3-A) | **PASS** | XML → CSV 2개·HTML 2개 → data/xml/export/ | 1.3 | `py -3.12 -X utf8 -I scripts/xml/transform_xml.py` |
| XML 구조·의미 검사(DTD·XSD·되읽기·계약 왕복) | **PASS** | 합계: {'PASS': 20} | 76.2 | `py -3.12 -X utf8 -I scripts/xml/check_xml.py` |
| 그래프 재생성(RDF·JSON-LD·manifest) | **PASS** | 480,811 | 300.9 | `py -3.12 -X utf8 scripts/jsonld/mapping_graph.py` |
| 저장소 검증기(원천 ↔ 그래프 불변식) | **PASS** | [] | 28.0 | `py -3.12 -X utf8 scripts/jsonld/validate_mapping.py` |
| 런타임 단위 시험 | **PASS** | Ran 5 tests | 7.6 | `py -3.12 -X utf8 scripts/jsonld/test_mapping_runtime.py` |
| JSON-LD 구조 검사 | **PASS** | {"triples": 480811, "errors": [], "core_places": {"tourapi": 330, "foodservice": 5975, "parking": 176}, "foodservice_input_rows": 18404, "foodservice_selected_rows": 5975, "foodservice_excluded_rows": | 27.5 | `py -3.12 -X utf8 scripts/jsonld/check_jsonld.py` |
| SHACL 형상 검증(전체 그래프) | **PASS** | "conforms": true "violations": 0 "warnings": 5 | 204.0 | `py -3.12 -X utf8 scripts/jsonld/validate_shacl.py` |
| 재감사: 원천 → 정제 → RDF 값 대조 | **PASS** | PASS [REL-RANK] [행 (어휘표 없음)] 주어 장소별 rank = 거리 순위 — MATCH 3913 | 34.6 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_source_values.py` |
| 재감사: 어휘표 79행 ↔ RDF | **PASS** | PASS [MAP-13] 어휘표 ⊑ 상위 선언이 그래프 어휘에 있음 — 10 (기대 10) | 6.5 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_mapping.py` |
| 12-03 뷰어 데이터 재빌드 | **PASS** | 완료 29s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 30.6 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py` |
| 12-03 뷰어 데이터 일치 검사 | **PASS** | 합계 = 샤드의 계보 줄 수 — 66,844 줄 · {'PASS': 59895, 'EMPTY': 468, 'PARTIAL': 6481} PASS 화면 파일에 절대경로·사용자명·대표자명·API 키 없음 PASS DATA_PROVENANCE.json에 절대경로 없음 합계 PASS 37 · FAIL 0 · 49.7s — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 52.5 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_data_consistency.py` |
| 12-03 뷰어 브라우저 검사 | **PASS** | 합계 PASS 43 · FAIL 0 — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 8.5 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_ui_playwright.py` |
| 12-04 뷰어 데이터 재빌드 | **PASS** | 완료 29s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 18:11:53 ② JSON-LD·계약·정제·검토 파일 읽기 18:11:53 ③ 장면 A — 연결 공백·보완 정보 상태 18:11:53 ④ 장면 B·C — 장소별 관계(레인)·계보 18:11:55 ⑤ 장면 D-1 — 동일 장소 후보 비교 18:11:55 ⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축) 18:11:57 ⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질  — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 43.1 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py` |
| 12-04 뷰어 수치 독립 재계산 | **PASS** | 67/67 PASS · 26s — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 27.8 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py` |
| 12-04 뷰어 브라우저 과업 | **PASS** | 65/65 PASS · 20s — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 19.9 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/tests/test_viewer_tasks.py` |
| 서비스 화면 데이터 재생성(npm run data) | **PASS** | [course] 장소 6371곳 → data\export\course\v1\places.json | 33.8 | `npm run data` (작업 폴더 web) |
| 서비스 화면 단위 시험(vitest) | **PASS** | Tests 49 passed (49) Start at 17:36:56 Duration 546ms (tests 54%, import 36%, transform 7%, worker 4%) | 3.2 | `npx vitest run` (작업 폴더 web) |
| 서비스 화면 타입 검사 | **PASS** | > tsc --noEmit -p tsconfig.json | 1.3 | `npm run typecheck` (작업 폴더 web) |
| 재감사 전체(8개 스크립트 + 회귀 시험) | **PASS** | 합계: {'PASS': 154, 'INFO': 22} | 418.7 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/run_all.py` |
| 전수 대조: 입력 파일에서 다시 만든 기대 트리플 = 그래프 트리플 | **PASS** | 그래프 480,811 · 기대 480,811 · 일치 480,811 · 그래프에만 0 · 기대에만 0 | 25.6 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/full_population_check.py` |
| 회차 독립 검사(3차 확정 커밋 0907779 대비 차이·의미 분류표·연결 재집계·축제·우편번호·행정구역·형상) | **PASS** | 합계: {'INFO': 4, 'PASS': 22} · 39초 | 41.8 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/round4_checks.py` |
| 누적 독립 검증(1차 수정 전 그래프 기준) | **PASS** | 합계: {'PASS': 68, 'INFO': 3} · 74초 — 다시 실행함. 앞선 시도: PASS(종료 코드 0) | 77.1 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/verify_cumulative.py` |
| 별도 작성자의 원천 → 그래프 대조(생성기·정제·계약을 읽지 않음) | **PASS** | wrote results.json, mismatches.csv (1 mismatch rows) | 23.5 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/independent_audit/independent_raw_audit.py` |
| 검증기 교차 검사(직접 작성 판독기·결함 주입 10종·분리 형상 음성 시험) | **PASS** | 합계: {'PASS': 5} — 다시 실행함. 앞선 시도: FAIL(종료 코드 0) | 275.6 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/independent_crosscheck.py` |
| 생성기 결정성(조건을 바꾼 2회 빌드 = 저장소 산출물) | **PASS** | 결정성: PASS · 파일 6개 · 빌드 301.7초 + 302.0초 | 604.0 | `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/check_determinism.py` |
