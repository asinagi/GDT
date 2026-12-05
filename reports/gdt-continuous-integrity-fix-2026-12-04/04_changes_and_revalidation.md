# 04 실제로 고친 것과 재검증 결과

이슈 번호는 `evidence/issue_register.csv`와 같다. 커밋·푸시·병합·배포는 하지 않았다. 모든 변경은 작업 폴더에만 있다.

## 1. 시작 상태와 지금 상태

| 항목 | 시작 | 지금 |
|---|---|---|
| 브랜치 | `gdt-rdf-remediation-2026-12-04` | 같음 |
| HEAD | `4290341` | 같음(새 커밋 없음) |
| 추적 파일 중 수정된 것 | 271 | 277 (+6) |
| `data/rdf/gdt.ttl` SHA-256 앞 16자 | `30a4d5b15e54d638` | `5d8e83e6399aeb44` |
| `data/entities.json` | `aab718894c50989e` | `7f8f346c0322c235` |
| `data/jsonld/manifest.json` | `f6a6a1863f7b4ffe` | `d5aacf29ec84cf48` |
| `data/rdf/kogdt_ontology.ttl` | `932c80e5024afb89` | `84a30bbb472ba469` |
| `data/rdf/shapes/gdt_shapes.ttl` | `1fa99d22eca7bf0d` | `af0bc8f641561d82` |
| `docs/data_design/GDT_매핑어휘표.xlsx` | `f6798e9eb8722eb7` | `27c62755d4af22dd` |
| `scripts/jsonld/mapping_graph.py` | `366901ac6676cf8f` | `f8531af0d5bd0f13` |
| `scripts/jsonld/validate_mapping.py` | `42d443c7bea45186` | `8450441c1b5cb0f7` |

새로 수정된 추적 파일 6개: `data/rdf/kogdt_ontology.ttl`, `scripts/ui/build_ui_data.py`, `web/playwright.config.ts`, `web/src/data/types.ts`, `web/src/pages/Data.tsx`, `web/tests/e2e/acceptance.spec.ts`.

시작 시점의 상태·패치·파일 사본은 `_start_snapshot/`에 있다(배포 ZIP에는 넣지 않는다).

## 2. 그래프의 전후 차이

| 항목 | 시작 | 지금 | 차이 |
|---|---|---|---|
| 트리플 | 480,780 | 480,800 | +24 −4 |
| 주어 | 49,766 | 49,768 | +2 (특징 +4, 개념 −2) |
| 술어 | 72 | 72 | 0 |
| `schema:LocationFeatureSpecification` | 174 | 178 | +4 |
| `skos:Concept` | 87 | 85 | −2 |
| 장소 · 원천 레코드 · 주소 | 6,610 · 6,796 · 6,610 | 같음 | 0 |
| 조건 판정 · 근접 관계 · 동일성 후보 · 행정구역 | 14,578 · 8,499 · 47 · 141 | 같음 | 0 |
| 같은 ID 연결 | 186건 → 160곳 | 같음 | 0 |
| TourAPI 330의 구성 | 170 · 88 · 46 · 26 | 같음 | 0 |
| `owl:sameAs` | 0 | 0 | 0 |

바뀐 28트리플의 목록은 `evidence/rdf_delta.csv`에 있다. 모두 아래 표의 수정에서 나온 것이고 그 밖에 바뀐 트리플은 없다. 트리플이 20개 늘어난 것은 목표가 아니라 빠진 진술을 채운 결과다.

| 수정 | 더함 | 뺌 |
|---|---|---|
| CI-01 반려동물 특징 4곳 × 5트리플 | 20 | 0 |
| CI-02 `kogdt:parking`의 상위 개념 | 1 | 0 |
| CI-03 상위 속성 선언 3개 | 3 | 0 |
| CI-04 쓰이지 않는 개념 2개 × 2트리플 | 0 | 4 |

## 3. 고친 것 — 16건

### 코드 (6건)

| 이슈 | 파일 | 내용 |
|---|---|---|
| CI-01 | `scripts/jsonld/mapping_graph.py` | 반려동물 동반 판정이 MET인 장소에만 `…/feature/pet-accompany` 특징을 만든다. 이름에 범위(전구역·일부구역)를 남기고, 근거 판정 노드를 출처로 잇는다. 범위 값이 예상 밖이면 멈춘다 |
| CI-02 | 같은 파일 | 장소가 직접 달리지 않은 개념에도 상위 개념을 붙인다 |
| CI-03 | 같은 파일 | 상위 속성 선언을 어휘표 ‘신규정의’ 시트에서 읽는다(7개 전부) |
| CI-04 | 같은 파일 | 교체될 입력 행정구역 노드에서는 열거 개념을 만들지 않는다 |
| CI-05 | 같은 파일 | manifest의 유형별 개수를 정렬해 쓴다 |
| CI-24 | `scripts/ui/build_ui_data.py`, `web/src/data/types.ts`, `web/src/pages/Data.tsx` | 기준 JSON-LD가 컨텍스트를 본문에 담을 때 화면 데이터에는 출처 문구를 쓴다 |

### 검증기 (7건)

| 이슈 | 파일 | 내용 |
|---|---|---|
| CI-09~13 | `reaudit/scripts/` | PARTIAL 5건의 기준을 근거 있는 것으로 교체(`02` A절) |
| CI-14 | `scripts/full_population_check.py` | 그래프 전체 전수 대조 신설 |
| CI-25 | `web/playwright.config.ts`, `web/tests/e2e/acceptance.spec.ts` | 축제 팝업을 닫은 상태로 시작, 낡은 단계 2곳 수정 |

함께 넣은 장치: 저장소 검증기(`scripts/jsonld/validate_mapping.py`)에 불변식 2개(반려동물 특징 ↔ MET 판정 1:1, 쓰이지 않는 열거 개념 0), SHACL 형상 2개(9 → 11).

### 문서 (3건, 어휘표 9칸)

CI-06~08과 CI-01·04의 비고. 칸별 전후 값은 `evidence/mapping_workbook_changes_round2.csv`. 행 수는 그대로다.

### 뷰어

12-04 뷰어와 12-03 화면의 데이터를 다시 만들었다(둘 다 480,800). 뷰어 빌더·검증기 2개는 대조 자료 경로만 이번 재감사 폴더로 바꿨다. 화면 구성은 바꾸지 않았다.

## 4. 재검증 결과

한 명령으로 생성부터 검증까지 22단계를 돈다: `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/run_all_checks.py`. 최종 실행은 **22단계 PASS · FAIL 0**(`checks/run_all_checks.md`).

| 검증 | 결과 |
|---|---|
| 전수 대조 | 480,800 = 480,800, 한쪽에만 있는 것 0 |
| 재감사 | 174항목: PASS 151 · PARTIAL 2 · FAIL 0 · INFO 21 |
| 원천 값 비교 | 142,538건: 일치 142,045 · 생략 허용 493 · 불일치 0 |
| 2차 검사 | 23항목: PASS 19 · INFO 4 |
| 누적 검증(HEAD 기준선 대비) | 70항목: PASS 67 · INFO 3 |
| SHACL | 형상 11, 위반 0, 경고 5(우편번호) |
| 저장소 검증기 | 통과 |
| 결정성 | 조건을 바꾼 2회 빌드와 저장소 산출물 6개 파일 바이트 동일 |
| 12-04 뷰어 | 67/67 · 64/64 |
| 12-03 화면 | 37/37 · 43/43 |
| 화면 데이터 검사 | 20/20 |
| 서비스 화면 | 단위 49/49 · 타입 검사 통과 |
| 서비스 화면 브라우저 시험(22단계 밖, `web/`에서 `npm run e2e`로 따로 실행) | 63/63 |

수정 뒤에 새로 생긴 오류가 있는지는 세 가지로 봤다. 전수 대조에서 설명되지 않는 트리플 0, HEAD 대비 누적 검증에서 의도하지 않은 변경 0, 재감사에서 회귀 2건 발견 후 해소(`02` A절).

남은 PARTIAL 2건(RDF-09, RDF-23)은 정책 결정 사안이라 그대로 뒀다(`05` U-01).

## 5. 이번 실행에서 처음 확인한 것

### 서비스 화면 브라우저 시험

1차 수정 때는 돌리지 못했다. 이번에 실제 Edge로 63개를 돌렸다(`checks/web_e2e.json`).

| 시점 | 통과/전체 |
|---|---|
| 커밋된 HEAD를 따로 꺼내 실행(기준선) | 54/63 |
| 작업 폴더, 수정 전 | 53/63 |
| ‘표현 비교’ 수정 뒤 | 57/63 |
| 팝업 처리 뒤 | 61/63 |
| 낡은 단계 2곳 수정 뒤 | 63/63 |
| 의존성 재설치 뒤 재실행 | 63/63 |

기준선 실패 9건은 이번 데이터 수정과 무관하게 전부터 있던 것이다.

### vitest 무출력 실패

1차 때 한 번 본 현상이다. 10회 반복(`checks/web_unit_repeat.json`)과 체인 안 실행 모두 통과해 재현되지 않았다. 종료 코드는 프로세스 생성 거부(EPERM)로 읽히고 같은 거부가 이번에도 셸에서 두 번 났다. 원인은 확정하지 못했다(CI-26).

## 6. 작업 중 내 실수와 복구

숨기지 않고 적는다.

1. **`web/node_modules`를 비웠다가 복구했다.** 기준선 시험을 하려고 HEAD를 임시 작업 트리로 꺼내고 `web/node_modules`를 연결(junction)해 썼다. 끝나고 `git worktree remove --force`로 지우자 연결을 따라가 원본 폴더의 내용까지 지워졌다. 이 폴더는 Git이 추적하지 않는 설치 산출물이다. `npm ci`로 잠금 파일 그대로 다시 설치했고(잠금 파일 변경 없음), 그 뒤 단위 49/49 · 타입 검사 · 브라우저 63/63을 다시 확인했다. 임시 작업 트리는 남아 있지 않다. 손으로 고친 파일이 `node_modules` 안에 있었다면 사라졌을 것이다. 그런 흔적은 확인하지 못했다.
2. **브라우저 시험이 추적 파일 39개를 덮어썼다가 되돌렸다.** 시험이 `docs/ui_design/review/ui_v0/`의 캡처 38장과 `logs/ui_v0/ui_data_check.csv`를 새로 썼다. 시작 시점에 수정되지 않은 파일들이라 `git checkout --`로 커밋된 상태로 되돌렸다. 필요한 캡처 2장은 먼저 `screenshots/after/`로 복사했다.
3. **줄바꿈.** CRLF 파일 4개를 `sed -i`로 고치다 LF로 바뀌어 CRLF로 되돌렸다.

원천 데이터(`data/raw/`)와 정제본·계약 파일은 읽기만 했다. 다른 사람의 커밋을 건드리지 않았다.
