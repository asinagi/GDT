# 02 P0~P2 변경 기록

수정 전 감사(`reports/gdt-jsonld-integrity-audit-2026-12-04/`)가 남긴 이슈 22건(ISS-01~22)과 ‘고치면 안 되는 것’ 8건(NF-01~08)을 하나씩 처리했다.
이슈별 전후 검사 결과는 `evidence/issue_resolution_register.csv`에 있다.

## 1. 처리 건수

| 우선순위 | 이슈 수 | 해소 | 부분 해소 | 결정에 따라 보류 | 문서로만 정리 | 기록만(바꾸지 않음) | 근거 없어 미해소 |
|---|---|---|---|---|---|---|---|
| P0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| P1 | 4 | 3 | 1 | 0 | 0 | 0 | 0 |
| P2 | 17 | 5 | 2 | 2 | 3 | 4 | 1 |
| 합계 | 22 | 9 | 3 | 2 | 3 | 4 | 1 |

‘고치면 안 되는 것’ 8건(NF)은 모두 그대로 지켰다. 차단(BLOCKED)된 항목은 없다.

## 2. 이슈별 처리

### P0

| 이슈 | 수정 전 | 한 일 | 수정 후 | 확인 |
|---|---|---|---|---|
| ISS-01 축제의 근거 없는 사실 | 축제 4개에 기간·설명·장소·이모지 14값이 TourAPI 출처로 진술됨 | 14값 진술 중단. 축제 노드에는 유형·식별자·이름·TourAPI 출처만 남김. 서비스 화면용 데이터는 빈 값과 `schedule_status: UNVERIFIED_NOT_PUBLISHED`. 일정을 추정하거나 검색해 채우지 않음 | 14 → 0 | 재감사 OUT-FEST-FACT FAIL → PASS · V-FEST-01~06 · V-DELTA-05 · `evidence/festival_assertions_removed.csv` |

### P1

| 이슈 | 수정 전 | 한 일 | 수정 후 | 확인 |
|---|---|---|---|---|
| ISS-02 어휘표 기재 미갱신 | O열 ‘미반영’인데 실제 생성된 행 19 | O열 19칸을 ‘반영됨’으로, 비고에 생성 경로 추가. 생성기·값은 그대로 | 19 → 0 | 재감사 MAP-05 19 → 0 · V-WB-02~04 |
| ISS-03 우편번호 위치 | 우편번호 329건이 장소에 직접 | 장소마다 `{장소}/address`(schema:PostalAddress) 노드. 주소 원문은 그 노드의 `schema:name`, 우편번호는 `schema:postalCode` | 장소 직접 0 · 주소 노드 6,610 | 재감사 T-ZIP·T-ADDR·F-ADDR·K-ADDR PASS · V-ADDR-01~08 · V-DELTA-03 |
| ISS-04 무장애 음식점 분류 | 129곳 전부 `kogdt:food`. 원천과 21곳 불일치 | 원천 `faclTyCd` 값 그대로. 21곳은 새 개념 `kogdt:rest_or_bakery`(상위 `kogdt:food`). 카페·제과점으로 나누지 않음 | 불일치 21 → 0 | 재감사 OUT-BF-CAT FAIL → PASS · V-BF-01~03 |
| ISS-05 무장애 음식점 좌표계 상태 (부분) | 좌표는 있는데 상태 진술 없음 129 | `kogdt:crsStatus "assumed_wgs84_unverified"` 진술. 좌표 값·자릿수는 원천 그대로(예외 E-09). 좌표계 자체는 여전히 미확인 | 상태 없는 좌표 129 → 0 | 재감사 RDF-22 PARTIAL → PASS · V-BF-04·05 · V-CRS-01·02 |

### P2

| 이슈 | 처리 | 한 일 | 확인 |
|---|---|---|---|
| ISS-06 보조 원천이 어휘표·카탈로그 밖 | 부분 해소 | 어휘표에 ‘보조원천 매핑’ 시트(선별·매핑 규칙). SHACL이 찾은 식별자 누락 130건(레코드 129 + 데이터셋 1) 보완. 카탈로그 등록·발행 기관은 근거가 없어 보류(E-04) | V-WB-05 · V-BF-06 |
| ISS-07 주차 기준일이 장소 수정일로 | 해소 | 장소 176곳의 `schema:dateModified` 제거, 데이터셋에 `dcterms:modified` 1건 | 재감사 K-DATE PASS · V-PARK-01·02 · V-DELTA-04 |
| ISS-08 비고 문장과 실제 차이 3행 | 부분 해소 | 25·65행 비고 수정. 35행(반려동물 MET → amenityFeature)은 미구현을 비고에 밝히고 결정 대기(E-06) | 재감사 MAP-08 22행 FAIL → 1행 PARTIAL |
| ISS-09 manifest의 `held_rules`가 실제와 다름 | 해소 | `held_rules` 폐기. `review_flagged_rows`(검토 표시 37행)와 `workbook_graph_reflection`(O열 그대로)로 분리 | 재감사 MAP-10 FAIL → PASS · V-MAN-02 |
| ISS-10 이벤트 유형 장소 5곳 | 결정에 따라 보류 | 결정 D-04 범위 밖. 그대로(E-11) | 재감사 RDF-09 PARTIAL 유지 |
| ISS-11 PROV 기대 정의역 | 결정에 따라 보류 | 결정 D-05: `prov:Entity` 일괄 선언 안 함(E-03) | 재감사 RDF-23 PARTIAL 유지(7,138 → 6,633) |
| ISS-12 notation의 `JDT:` 표기 17 | 문서 | 계약 코드 문자열이라 유지. 어휘표 10행 비고에 설명(E-05) | 재감사 RDF-14 PARTIAL 유지 |
| ISS-13 SHACL 미검증 | 해소 | 형상 9개(`data/rdf/shapes/gdt_shapes.ttl`)와 검증 스크립트. 전체 그래프 적합, 위반 0, 경고 5 | 재감사 RDF-26 NOT_VERIFIED → PASS · V-SHACL-01~03 |
| ISS-14 거리 산출 기준 차이 | 문서 | manifest `precision_notes`와 화면 주석에 기준 명시. 값은 그대로 | 재감사 LNK-06b PARTIAL 유지(최대 0.12 m) |
| ISS-15 모호 후보 2순위 근거 | 근거 없어 미해소 | 계약에 2순위 ID가 없다. 만들지 않음(E-08) | 재감사 LNK-10 INFO |
| ISS-16 식품접객업 2행 차이 | 해소 | 정제 규칙에 주소 범위 보류 규칙. 화면 문구에 원인 명시. 정제본은 바이트 그대로 | 재감사 FS-14 PASS · V-FS-01~03 |
| ISS-17 허용 변환 기록 | 기록만 | 바꾸지 않음 | — |
| ISS-18 포털 원본 없음 | 기록만 | 확인 불가로 유지 | — |
| ISS-19 행정구역 판정 | 기록만 | 타당성 확인 수준 유지 | 재감사 T-ADMIN PARTIAL 유지 |
| ISS-20 카탈로그 노드만 있는 행 | 문서 | 어휘표 88행 비고 | — |
| ISS-21 뷰어 문구 7건 | 해소 | 화면 문구 5건·README 갱신. 인계서(05)는 수정 전 기록으로 보존(E-13) | 재감사 VW-01 PARTIAL → PASS · V-VW-02 |
| ISS-22 시간대 없는 일시 | 기록만 | 시간대를 추정해 붙이지 않음 | 재감사 RDF-13 INFO |

### 고치면 안 되는 것(NF-01~08) — 전부 유지

47쌍 자동 병합(NF-01), 무장애 충족 승격(NF-02), 식품접객업 반려동물 승격(NF-03), 주차 운영시간 확정(NF-04), 좌표계 확인됨 승격(NF-05), 근접 주차 확정(NF-06), 축제 일정 추정(NF-07), 업종 추정 분리(NF-08).
각각 V-LNK-01·03, V-LNK-08, V-PARK-03, V-CRS-02, V-LNK-07, V-FEST-03, V-BF-03으로 확인했다.

## 3. 바뀐 파일

### 생성기·규칙·형상 (사람이 고친 코드)

| 파일 | 바뀐 내용 |
|---|---|
| `scripts/jsonld/mapping_graph.py` | 주소 노드, 주차 기준일 → 데이터셋, 축제 사실 제거, 무장애 음식점 분류·좌표계 상태·식별자, manifest 항목 |
| `scripts/jsonld/validate_mapping.py` | 새 구조에 맞춘 불변식(주소 노드, 축제 진술 0 등) |
| `scripts/jsonld/graph_data.py` | 주소를 주소 노드에서 읽기 |
| `scripts/course/graph_places.py` | 주소 노드 읽기, 축제 빈 값 + 상태 표시 |
| `scripts/clean/03_clean_foodservice.py` · `09_validate.py` | 주소 범위 보류 규칙과 그 검증 |
| `data/jsonld/namespace_config.json` | 새 개념·술어 설정 |
| `web/tests/unit/festival.test.ts` | 축제 기간이 비어 있을 때의 기대 동작 |
| `data/rdf/shapes/gdt_shapes.ttl` (새 파일) | SHACL 형상 9개 |
| `scripts/jsonld/validate_shacl.py` (새 파일) | SHACL 검증 실행·보고 |

### 어휘표

`docs/data_design/GDT_매핑어휘표.xlsx` — 주 시트 54칸 변경(행은 79 그대로), 새 시트 ‘보조원천 매핑’. 셀 단위 전후 값은 `evidence/mapping_workbook_changes.csv`.

### 다시 만든 산출물 (스크립트 출력)

`data/entities.json` · `data/entities-draft.json` · `data/rdf/gdt.ttl` · `data/jsonld/jdt_context.jsonld` · `data/jsonld/manifest.json` · `logs/rdf_migration/validation.json` · `logs/rdf_migration/shacl_report.json`·`.ttl`(새 파일) · `data/review/foodservice_scope_hold.csv`(새 파일, 0행).

### 뷰어

| 위치 | 바뀐 내용 |
|---|---|
| `reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py` | 대조 명세 3종(주소·우편번호·기준일), 데이터셋 귀속 규칙 |
| `reports/gdt-rdf-visualization-2026-12-03/tests/*.py` | 새 구조에 맞춘 검사. 고정 수치 대신 화면 데이터에서 읽음 |
| `docs/data_design/GDT_매핑_보기_assets/data/` | 12-03 화면 데이터 재생성 |
| `reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py` | 조건 판정 구분, 재감사 대조 결과 읽기, 문구, 기준 시점 |
| `reports/gdt-visualization-redesign-2026-12-04/viewer/app.js` · `app.css` | D-2 축 표시, 거리 주석, 문구 |
| `reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py` · `tests/test_viewer_tasks.py` | 기대값을 불변식으로 교체, 과업 2개 추가 |
| `reports/gdt-visualization-redesign-2026-12-04/README.md` | 최신 인계서 안내 |
| 두 뷰어의 `viewer/data/`, `data/derived/`, `screenshots/`, `tests/results/` | 재생성 |

### 고치지 않은 것

- 원천(`data/raw/`, `data/*.csv`·`*.json` 원천 파일), 정제본(`data/clean/`), 계약 파일(`data/contract/`), 화면 시안 CSV(`data/festivals/`): 바이트 그대로(V-RAW-01: 같음 56 · 수정 대상이라 바뀜 17 · 예상 밖 변경 0).
- 수정 전 감사 폴더 `reports/gdt-jsonld-integrity-audit-2026-12-04/`.
- 12-04 시각화 문서 01~05(수정 전 기록).
- 시작할 때 이미 있던 추적 안 된 파일들(`audit/`, `docs/presentations/` 등).

## 4. Git

시작 시점 `main` 4290341. 작업 브랜치 `gdt-rdf-remediation-2026-12-04`, 커밋 0개. 푸시·병합·배포를 하지 않았다.
