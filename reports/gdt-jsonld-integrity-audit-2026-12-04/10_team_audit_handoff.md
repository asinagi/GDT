# 10 팀 인계 — 이 감사 결과를 쓰는 법

**대상:** 발표·질의응답에서 이 결과를 인용하거나 생성기·어휘표를 고칠 팀원
**결론 한 줄**
- 매핑어휘표가 정의한 경로에서는 원천 → 정제 → RDF 값이 모두 맞는다. 47행, 불일치 0.
- 어휘표 기재 19행이 갱신되지 않았다.
- 어휘표 밖 보조 데이터에 근거 없는 축제 사실 14값과 분류·좌표계 문제가 있다.
- 종합 판정은 **PARTIAL**이다.

## 1. 발표에서 쓸 수 있는 문장과 쓰면 안 되는 문장

| 주제 | 이렇게 말한다 | 이렇게 말하지 않는다 | 근거 |
|---|---|---|---|
| 전체 판정 | “매핑어휘표 47행은 원천과 모두 대조했고 불일치가 없다. 어휘표 밖 보조 데이터에 고칠 것이 있다” | “모두 검증됐다”, “오류 없다” | [01](01_executive_audit.md) |
| 그래프 크기 | “현행 그래프 467,485 트리플(2026-12-01)” | 중간발표 438,477(11-10)이나 표본 735(11-24)를 같은 그래프의 수치처럼 쓰기, 서로 더하거나 비교하기 | [02](02_snapshot_inventory.md) |
| 생성 행 | “설계 어휘로 생성된 행 45, 조건 판정으로만 들어간 행 2. 원천 값이 그래프에 들어간 행은 47” | “45행만 반영됐다”, 45와 47을 기준 없이 섞기 | MAP-04·04b |
| 불일치 행 | “O열(그래프 반영) 기준 19행. 19행 모두 값은 맞고 어휘표 기재가 늦었다” | “19행이 틀렸다”, “데이터 오류 19건” | [03](03_mapping_workbook_vs_rdf.md) |
| 19·22·18 | 기준과 함께 말한다. O열 기준 19, 비고 문장까지 22, 12-03 뷰어 18(오탐 6·누락 7) | 기준 없이 숫자만 | MAP-05~08 |
| 원천 대조 | “원천 대조 47/47행, 비교 142,538건” | “31/45”(12-04 화면 시점 값), “미대조 14” | [04](04_source_value_reconciliation.md) |
| 비교 건수 | “142,538번 비교했다” | “142,538개 레코드” — 한 레코드에 여러 비교가 있다 | SRC-00 |
| 식품접객업 | “군산 원천 18,404(주소 또는 기관명) → 정제 5,975. 필터 기록 18,402는 주소 조건만 쓴 기록이고, 차이 2건은 폐업이라 영향 없음” | “2행 원인 미상”, “18,402 → 5,975” | [05](05_foodservice_row_difference.md) |
| 파싱 | “Turtle과 JSON-LD가 같은 467,485 트리플이고 구문 오류 0” | “RDF가 의미적으로도 맞다” — 정의역 밖 7,138, SHACL 미검증 | [06](06_rdf_integrity.md) |
| 186 | “확정 원천 연결 186건, TourAPI 장소 160곳” | “186곳” | LNK-01 |
| 47쌍 | “동일성 **후보** 47쌍, 모두 미확정” | “47곳이 같은 장소”, “47쌍 매칭 성공” | [07](07_linkage_and_identity_candidates.md) |
| 0쌍 | “확정 동일성 0. 장소 사이 관계는 후보·근접 관계로만 있다” | “장소끼리 연결이 없다” | LNK-14 |
| 근접 주차 | “300 m 직선거리 **후보** 8,499, 전부 좌표계 미검증” | “주차 가능”, “좌표계 미검증 포함” | LNK-11 |
| 축제 | “축제 이름과 TourAPI 연결만 원천 근거가 있다” | 축제 기간·장소를 사실로 소개하기 | ISS-01 |
| 반려동물 | “동반 가능이 원천에 명시된 곳 4(반려동물 API). 식품접객업 Y/N 409건은 의미 미확인” | “반려동물 동반 가능 413곳” | RDF-30, NF-03 |
| 주차 운영시간 | “176곳 모두 같은 값이라 판정 보류(INDETERMINATE)” | “24시간 운영” | NF-04 |
| 시각화 검증 | “67/67은 화면 수치 재계산, 62/62는 브라우저 과업 검증” | “67/67로 정합성을 검증했다” | [08](08_viewer_consistency.md) |
| 검사 합계 | “검사 항목 N개 중 PASS·PARTIAL·FAIL 분포”(`checks/verification_results.md`) | “오류 4개” — FAIL 4는 검사 항목 수다. 영향 건수는 이슈 목록을 본다 | `checks/run_all.json` |

## 2. 교수님 질의응답 대비

| 예상 질문 | 답 | 근거 파일 |
|---|---|---|
| 매핑어휘표대로 RDF가 만들어졌나? | 번호 79행 중 설계 어휘로 생성 45, 조건 판정 2, 생성 안 함 30, 다른 행의 값에 결합 2. 생성된 47행은 원천과 레코드 단위로 대조했고 불일치 0. 7번(법정동 판정)만 타당성 확인 수준 | `evidence/mapping_79_rows.csv`, `evidence/mapping_coverage.csv` |
| 어휘표와 그래프가 다른 19행은 무엇인가? | 어휘표에 ‘미반영’으로 적혔는데 실제로는 설계대로 생성된 행이다. 어휘표가 생성기보다 먼저 저장됐다(12-01 17:12 vs 20:56). 셀 단위 수정안이 있다 | `evidence/mapping_discrepancies.csv`, `evidence/workbook_patch_proposal.csv` |
| ‘술어가 있으니 구현됐다’고 보면 안 되나? | 안 된다. 그렇게 세면 6행(11·12·50·51·52·69)이 구현된 것처럼 보인다. 실제로는 다른 데이터셋의 같은 술어다. 이 감사는 데이터셋 귀속과 값 일치로만 판정했다 | `evidence/mapping_79_rows.csv`(naive_global_count 열) |
| 원천 대조는 어떻게 했나? | 레코드마다 원천 → 정제, 정제 → RDF 두 단계를 따로 판정했다. 변환 규칙은 어휘표 문장을 감사 스크립트에 다시 구현했고, 프로젝트 코드는 import하지 않았다 | `scripts/audit_source_values.py`, `evidence/source_value_checks.csv` |
| 식품접객업 18,404와 18,402가 왜 다른가? | 추출 조건이 다르다. 주소 또는 기관명 vs 주소만. 차이 2건(성남·완주 주소, 기관명 군산시)은 폐업이라 정제·그래프에 없다. 전국 원천 316만 행에서 두 조건을 다시 적용해 재현했다 | `evidence/foodservice_row_difference.csv`, `evidence/foodservice_partition.csv` |
| IRI·자료형에 문제는 없나? | 구문 수준 0건. 의미 수준에서는 schema.org 기대 정의역 밖 7,138트리플(대부분 장소의 prov:wasDerivedFrom 6,614)과 notation 구 접두어 17이 있다. 모두 결정·문서 대상이고 데이터 손상은 아니다 | `evidence/rdf_integrity_findings.csv`, `evidence/rdf_domain_range.csv` |
| SHACL로 검증했나? | 못 했다. 저장소에 형상 파일이 없다. 대신 어휘표 ‘어휘 검증’ 시트의 정의역·치역·자료형 규칙으로 검사했다. 형상 작성이 후속 과제(ISS-13)다 | `checks/audit_rdf_integrity.json`(RDF-26) |
| 동일성 후보 47쌍은 왜 합치지 않았나? | 이름·거리 외에 근거가 없다. 47쌍 모두 세 가지 이유가 있다: 식품접객업 주소가 시군구까지뿐, 좌표계 미확인, 법정동이 시군구 수준. 사람 검토도 0건이다 | `evidence/match_candidates_47_review.csv` |
| owl:sameAs가 0이면 그래프가 끊겨 있나? | 확정 동일성이 0이라는 뜻이다. 장소 4,100곳은 후보·근접 관계로 이어져 있다. 행정구역·분류 같은 허브를 빼면 고립 장소는 2,510곳이다 | `evidence/connected_components.csv`, `evidence/entity_link_types.csv` |
| 근거 없는 데이터가 있나? | 있다. 축제 4개의 기간·설명·장소·이모지 14값은 출처가 화면 시안인데, 그래프에는 TourAPI에서 유래한 것으로 표시됐다. 진술 중단을 권고했다(ISS-01). 무장애 음식점 21곳 분류, 129곳 좌표계 상태 누락도 있다 | `evidence/source_value_checks.csv`(OUT-FEST-FACT, OUT-BF-CAT, OUT-BF-CRS) |
| 좌표는 믿을 수 있나? | TourAPI 330은 원천이 WGS84를 선언한다. 식품접객업·주차장은 선언이 없어 ‘가정, 미확인’으로 진술했다. 그래서 근접 관계는 모두 후보다. 무장애 음식점 129는 상태 진술이 빠졌다(ISS-05) | `evidence/rdf_integrity_findings.csv`(RDF-22) |
| 시각화가 검증된 것 아닌가? | 12-04 뷰어 수치는 이 감사와 모두 같다(오류 0). 다만 67/67·62/62는 화면 데이터와 브라우저 검증이고 원천 감사가 아니다. 문구 7건 갱신을 권고했다 | `evidence/viewer_corrections.csv` |
| 다시 돌려볼 수 있나? | 아래 §3 명령 하나로 전부 재현된다. 입력 74개 파일의 SHA-256이 기록돼 있어 입력이 같은지도 확인할 수 있다 | `evidence/file_manifest.csv`, `checks/verification_results.md` |

## 3. 재현 방법

**환경**
- Python 3.12, rdflib 7.6.0, openpyxl 3.1.5
- Windows에서는 `py -3.12 -X utf8`로 실행한다(한글 출력).

**저장소 루트에서**

```
py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/run_all.py
```

- 순서대로 실행되는 스크립트

  | 순서 | 스크립트 | 검사 ID |
  |---|---|---|
  | 1 | audit_inventory | INV |
  | 2 | audit_rdf_integrity | RDF |
  | 3 | audit_source_values | SRC·T·A·P·F·K·B·C·SR·OUT·REL |
  | 4 | audit_mapping | MAP |
  | 5 | audit_foodservice_rows | FS |
  | 6 | audit_linkage | LNK |
  | 7 | audit_viewer_claims | VW |
  | 8 | test_audit_rules | 단위 시험 |

- 실행이 끝나면 다음 파일을 다시 쓴다.
  - `evidence/issue_register.csv`
  - `checks/verification_results.md`
  - `checks/run_all.json`
- 첫 실행은 약 3~4분 걸린다. 그래프 해석이 약 35초다.
- 해석한 그래프는 `_cache/`에 피클로 저장된다. 키는 Turtle 해시다. 이 폴더는 지워도 된다.
- 식품접객업 전국 원천·전국 정규화 파일은 Git 제외 대상이다(약 700 MB·990 MB). 없는 클론에서는 FS-03·05가 NOT_VERIFIED로 표시된다. 나머지는 그대로 돈다.
- 스크립트 하나만 돌릴 수도 있다. 다만 `audit_mapping.py`와 `audit_viewer_claims.py`는 앞 스크립트의 결과 파일을 읽는다.

**결과 읽는 법**

| 상태 | 뜻 |
|---|---|
| PASS | 기대와 같다 |
| PARTIAL | 일부만 확인했거나 의미 수준 경고가 있다 |
| FAIL | 기대와 다르다 |
| NOT_VERIFIED | 근거·도구가 없어 확인하지 못했다 |
| INFO | 판정 없이 측정만 했다 |

- 일부 기대값(MAP-05 = 19 등)은 이번 스냅숏 재현용이다. 그래프를 고친 뒤에는 FAIL로 바뀌는 것이 정상이다. 그때는 [09](09_fix_recommendations.md) §4를 따른다.

## 4. 폴더에서 무엇을 먼저 볼까

| 하려는 일 | 먼저 볼 파일 |
|---|---|
| 결론만 | `01_executive_audit.md` |
| 고칠 일 목록 | `evidence/issue_register.csv`(ISS-01~22, NF-01~08) → `09_fix_recommendations.md` |
| 어휘표 수정 | `evidence/workbook_patch_proposal.csv` |
| 특정 값 하나 추적 | `evidence/source_value_checks_all.csv.gz`에서 check_id와 원천 키로 찾는다(원천 파일·줄 → 정제 값 → RDF 트리플) |
| 검사 전체 | `checks/verification_results.md` |

## 5. 아직 열려 있는 것

| 항목 | 필요한 것 | 담당 결정 |
|---|---|---|
| 축제 공식 일정 | TourAPI 행사 상세 또는 군산시 공고 | 데이터 수집 |
| 식품접객업·주차장·무장애 음식점 좌표계 | 제공 기관 명세 | 데이터 수집 |
| 동일성 후보 확정 | 상세 주소 또는 사람 검토 기록 | 팀 검토 |
| postalCode 경로, 보조 원천 분류, 데이터셋 기준일, 이벤트·장소 연결, Place ⊑ prov:Entity | [09](09_fix_recommendations.md) §1·2의 선택지 | 팀 결정 |
| SHACL 형상 | 어휘표 규칙의 형상화 | 후속 과제 |
| 주차장 포털 원본 | 원본 파일과 내려받은 날짜 | 데이터 수집 |

## 6. 이 폴더가 지키는 것

- 프로젝트 원천·정제·어휘표·생성기·RDF·뷰어는 고치지 않았다. 커밋·푸시도 하지 않았다.
- 식품접객업 대표자명·전화번호는 어떤 파일에도 없다.
- 로컬 사용자 경로나 비밀키는 들어 있지 않다. 경로는 모두 저장소 루트 기준 상대 경로다.
