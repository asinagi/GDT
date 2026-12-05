# 최종 실행 결과 (자동 생성)

- 실행: `py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/run_final_checks.py` · 2026-12-04T22:04:19+09:00 · 1169.9초
- 단계: PASS 19 · FAIL 0 · SKIPPED 0 (건너뛴 단계는 성공으로 세지 않는다)

| 단계 | 결과 | 요약 | 초 | 명령 |
|---|---|---|---|---|
| 그래프 재생성(RDF·JSON-LD·manifest) | **PASS** | 480,780 | 303.4 | `py -3.12 -X utf8 scripts/jsonld/mapping_graph.py` |
| 저장소 검증기(원천 ↔ 그래프 불변식) | **PASS** | [] | 27.3 | `py -3.12 -X utf8 scripts/jsonld/validate_mapping.py` |
| 런타임 단위 시험 | **PASS** | Ran 5 tests | 7.6 | `py -3.12 -X utf8 scripts/jsonld/test_mapping_runtime.py` |
| JSON-LD 구조 검사 | **PASS** | {"triples": 480780, "errors": [], "core_places": {"tourapi": 330, "foodservice": 5975, "parking": 176}, "foodservice_input_rows": 18404, "foodservice_selected_rows": 5975, "foodservice_excluded_rows": | 27.9 | `py -3.12 -X utf8 scripts/jsonld/check_jsonld.py` |
| SHACL 형상 검증(전체 그래프) | **PASS** | "conforms": true "violations": 0 "warnings": 5 | 122.2 | `py -3.12 -X utf8 scripts/jsonld/validate_shacl.py` |
| 정제 검증(V1~) | **PASS** | """ — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘  """’) | 10.2 | `py -3.12 -X utf8 scripts/clean/09_validate.py` |
| 재감사: 원천 → 정제 → RDF 값 대조 | **PASS** | PASS [REL-RANK] [행 (어휘표 없음)] 주어 장소별 rank = 거리 순위 — MATCH 3913 | 51.5 | `py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/reaudit/scripts/audit_source_values.py` |
| 재감사: 어휘표 79행 ↔ RDF | **PASS** | PASS [MAP-13] 어휘표 ⊑ 상위 선언이 그래프 어휘에 있음 — 10 (기대 10) | 6.4 | `py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/reaudit/scripts/audit_mapping.py` |
| 12-03 뷰어 데이터 재빌드 | **PASS** | 완료 29s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 | 30.2 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py` |
| 12-03 뷰어 데이터 일치 검사 | **PASS** | 합계 = 샤드의 계보 줄 수 — 66,844 줄 · {'PASS': 59895, 'EMPTY': 468, 'PARTIAL': 6481} PASS 화면 파일에 절대경로·사용자명·대표자명·API 키 없음 PASS DATA_PROVENANCE.json에 절대경로 없음 합계 PASS 37 · FAIL 0 · 48.4s | 51.2 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_data_consistency.py` |
| 12-03 뷰어 브라우저 검사 | **PASS** | 합계 PASS 43 · FAIL 0 — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘합계 PASS 43 · FAIL 0
’) | 9.8 | `py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_ui_playwright.py` |
| 12-04 뷰어 데이터 재빌드 | **PASS** | 완료 29s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행 21:56:51 ② JSON-LD·계약·정제·검토 파일 읽기 21:56:51 ③ 장면 A — 연결 공백·보완 정보 상태 21:56:51 ④ 장면 B·C — 장소별 관계(레인)·계보 21:56:53 ⑤ 장면 D-1 — 동일 장소 후보 비교 21:56:53 ⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축) 21:56:55 ⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질  — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘완료 28s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행
21:27:54 ② JSON-LD·계약·정제·검토 파일 읽기
21:27:54 ③ 장면 A — 연결 공백·보완 정보 상태
21:27:54 ④ 장면 B·C — 장소별 관계(레인)·계보
21:27:56 ⑤ 장면 D-1 — 동일 장소 후보 비교
21:27:56 ⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축)
21:27:58 ⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질 매트릭스
21:27:58 ⑧ 데이터 범위 표
21:27:58 ⑨ 출력 쓰기
21:28:01 완료 42s · TourAPI 330 · 장소 6610 · 후보 47 · 매핑 행 87 · 뷰어 데이터 26.7 MB
’), PASS(종료 코드 0, 출력 ‘완료 30s · 장소 6610 · 샤드 128 · 후보 47 · 매트릭스 95행
21:42:36 ② JSON-LD·계약·정제·검토 파일 읽기
21:42:37 ③ 장면 A — 연결 공백·보완 정보 상태
21:42:37 ④ 장면 B·C — 장소별 관계(레인)·계보
21:42:39 ⑤ 장면 D-1 — 동일 장소 후보 비교
21:42:39 ⑥ 장면 D-2 — 매핑 예외(설계·생성·검증 3축)
21:42:41 ⑦ P1 — 식품접객업 제외 흐름(상호 배타 검증) · 품질 매트릭스
21:42:41 ⑧ 데이터 범위 표
21:42:41 ⑨ 출력 쓰기
21:42:44 완료 44s · TourAPI 330 · 장소 6610 · 후보 47 · 매핑 행 87 · 뷰어 데이터 26.7 MB
’) | 42.5 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py` |
| 12-04 뷰어 수치 독립 재계산 | **PASS** | 67/67 PASS · 27s — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘67/67 PASS · 26s ’), PASS(종료 코드 0, 출력 ‘67/67 PASS · 27s ’) | 27.9 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py` |
| 12-04 뷰어 브라우저 과업 | **PASS** | 64/64 PASS · 20s — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘64/64 PASS · 19s’), PASS(종료 코드 0, 출력 ‘64/64 PASS · 21s’), PASS(종료 코드 0, 출력 ‘64/64 PASS · 21s’) | 20.1 | `py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/tests/test_viewer_tasks.py` |
| 서비스 화면 데이터 재생성(npm run data) | **PASS** | [course] 장소 6371곳 → data\export\course\v1\places.json | 34.8 | `npm run data` (작업 폴더 web) |
| 서비스 화면 단위 시험(vitest) | **PASS** | Tests 49 passed (49) Start at 21:36:37 Duration 553ms (tests 53%, import 35%, transform 8%, worker 4%) — 다시 실행함. 앞선 시도: FAIL(종료 코드 4294963248, 출력 ‘없음’) | 3.1 | `npx vitest run` (작업 폴더 web) |
| 서비스 화면 타입 검사 | **PASS** | > tsc --noEmit -p tsconfig.json | 1.1 | `npm run typecheck` (작업 폴더 web) |
| 재감사 전체(7개 스크립트 + 회귀 시험) | **PASS** | 합계: {'PASS': 143, 'INFO': 18, 'PARTIAL': 7} — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘합계: {'PASS': 143, 'INFO': 18, 'PARTIAL': 7}
’), PASS(종료 코드 0, 출력 ‘합계: {'PASS': 143, 'INFO': 18, 'PARTIAL': 7}
’) | 318.1 | `py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/reaudit/scripts/run_all.py` |
| 독립 검증(수정 전후 차이 분류 포함) | **PASS** | 합계: {'PASS': 67, 'INFO': 3} · 71초 — 다시 실행함. 앞선 시도: PASS(종료 코드 0, 출력 ‘합계: {'PASS': 67, 'INFO': 3} · 70초
’), PASS(종료 코드 0, 출력 ‘합계: {'PASS': 67, 'INFO': 3} · 76초
’), PASS(종료 코드 0, 출력 ‘합계: {'PASS': 67, 'INFO': 3} · 72초
’) | 74.6 | `py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/verify_after_remediation.py` |
