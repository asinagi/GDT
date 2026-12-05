# GDT 원천·정제·매핑어휘표·RDF/JSON-LD 정합성·연결성 전수 감사 (2026-12-04)

원천 파일과 실제 RDF를 **독립 스크립트로 다시 읽어** 매핑어휘표·정제본·계약·JSON-LD 사이의 정합성과 연결성을 검증한 결과다.
기존 검증(12-03·12-04 시각화 검증기, 생성기 manifest)은 대조 대상으로만 썼고 결과를 그대로 옮기지 않았다.

- 감사 대상 스냅숏: 현행 전체 그래프 `data/rdf/gdt.ttl` = `data/entities.json` (2026-12-01 생성, 467,485 트리플, 커밋 11d81ff · 감사 시점 HEAD 4290341)
- 저장소의 원천·정제·계약·RDF·어휘표·코드·뷰어는 **읽기만 했다.** 수정 의견은 이 폴더의 문서·CSV로만 남겼다. Git 커밋·푸시·외부 업로드·외부 API 호출 없음.
- 식품접객업 대표자명·전화, 로컬 사용자 경로, 키는 출력하지 않았다(스크립트가 경로 유출을 막는다).

## 결론 한눈에

| 항목 | 기존 보고 | 독립 검증 값 | 판정 |
|---|---|---|---|
| 매핑 불일치 | 19/79 | O열 기준 19/79 재현(12-04와 같은 행). 19행 모두 ‘미반영’ 기재·실제 생성 — 값 오류 아님. 비고 문장까지 보면 22 | PASS(재현) · 문서 수정 필요 |
| 미대조 | 14/45 | 14행 모두 대조, 불일치 0. 원천 값이 그래프에 들어간 행은 47(설계 어휘 45 + 조건 판정 2), 47/47 대조 | PASS(해소) |
| 식품접객업 2행 | 18,404 vs 18,402 미해결 | 키 2건 확정(주소 성남시 수정구·완주군, 기관명 군산시). 추출 조건(주소 OR 기관명) ≠ 필터 기록(주소만). 둘 다 폐업 → 그래프 영향 0 | PASS(원인 확정) |
| RDF 파싱 | PASS | Turtle ≡ JSON-LD(트리플 집합 동일), 자료형 오류·미정의 참조 0. 정의역 밖 7,138트리플, 좌표계 없는 좌표 129, SHACL 미검증 | PARTIAL |
| 원천 연결 | 186/160 | 186/160 · 170/88/46/26 재현, 186건 모두 같은 contentid | PASS |
| 동일성 후보 | 47쌍 UNDECIDED | 47 UNDECIDED · 검토 0 · 세 이유 47/47 | PASS(미확정 정당) |
| 확정 동일성 | 0쌍 | owl:sameAs 0 · 장소↔장소 직접 0 | PASS |
| 원천 대조 범위 | 31/45 | 47/47(46 전수 일치 + 1 타당성 확인) | PASS(갱신) |
| 시각화 | 67/67 | 화면 수치 오류 0 · 문구 7건 갱신 필요. 67/67은 화면 데이터 검증이지 원천 감사가 아님 | PARTIAL(문구) |

**종합 판정: PARTIAL.** 매핑어휘표가 정의한 경로는 원천 → 정제 → RDF가 전부 일치한다. 값 대조는 142,538행이다. 그중 불일치 21·근거 없는 사실 14·좌표계 미검증 129는 모두 어휘표에 행이 없는 보조 데이터에서 나왔다. 어휘표 행 대조의 불일치는 0이다.
대신 **어휘표 밖 보조 데이터에 P0 1건**이 있다. 축제 이벤트 노드의 기간·설명·장소 14값이 공식 원천 없이 TourAPI 출처로 진술됐다. P1 이슈 4건도 있다(19행 기재 미갱신, postalCode 경로, 무장애 음식점 분류 21곳·좌표계 129곳).
상세는 [01_executive_audit.md](01_executive_audit.md).

검사 168항목(마지막 실행 2026-12-04 19:39, 195초)의 결과는 다음과 같다. 전체 표는 [checks/verification_results.md](checks/verification_results.md)에 있다.

| 상태 | 항목 |
|---|---|
| PASS | 137 |
| PARTIAL | 9 |
| FAIL | 4(OUT-BF-CAT, OUT-FEST-FACT, MAP-08, MAP-10) |
| NOT_VERIFIED | 1(SHACL) |
| INFO | 17 |

- 단위·회귀 시험은 14/14 통과했다.
- 이슈는 30건이다. 수정 필요가 ISS-01~22, 수정 금지가 NF-01~08이다.
- FAIL·PARTIAL은 검사 항목 수다. 영향 건수는 `evidence/issue_register.csv`에 있다.

## 문서

| 파일 | 내용 |
|---|---|
| [01_executive_audit.md](01_executive_audit.md) | 결론표(§10), 종합 판정, 고쳐야 할 것 / 고치면 안 되는 것 |
| [02_snapshot_inventory.md](02_snapshot_inventory.md) | 입력 스냅숏 74개, 해시, 버전을 섞지 않는 규칙 |
| [03_mapping_workbook_vs_rdf.md](03_mapping_workbook_vs_rdf.md) | P0-A 어휘표 79행 ↔ 실제 RDF(설계·생성·원천 대조 세 상태) |
| [04_source_value_reconciliation.md](04_source_value_reconciliation.md) | P0-B 원천 → 정제 → RDF 값 대조, 근거 없는 사실 |
| [05_foodservice_row_difference.md](05_foodservice_row_difference.md) | P0-C 식품접객업 2행 차이와 18,404 분할 |
| [06_rdf_integrity.md](06_rdf_integrity.md) | P1-A IRI·자료형·참조·정의역·좌표계 |
| [07_linkage_and_identity_candidates.md](07_linkage_and_identity_candidates.md) | P1-B 연결 다섯 유형, 후보 47쌍, 연결 요소 |
| [08_viewer_consistency.md](08_viewer_consistency.md) | P2 12-04 뷰어 수치·문구 대조(뷰어는 수정하지 않음) |
| [09_fix_recommendations.md](09_fix_recommendations.md) | 오류 수정 권고안(패치 제안 — 적용하지 않음) |
| [10_team_audit_handoff.md](10_team_audit_handoff.md) | 팀원 인계: 말하면 안 되는 수치, 질의응답 근거 경로, 재현 |

## 폴더

```
scripts/            독립 검증 스크립트(프로젝트 코드·이전 검증기를 import하지 않음)
  _common.py          공통: 경로·네임스페이스·RDF 색인·CSV 쓰기(경로 유출 차단)·검사 기록
  audit_inventory.py  §1 입력 파일 존재·크기·행 수·SHA-256·Git 상태, 생성 manifest 해시 대조
  audit_rdf_integrity.py  §5 Turtle·JSON-LD 해석, 동치, IRI·자료형·참조·정의역·좌표계
  audit_source_values.py  §3 원천 → 정제 → RDF 값 대조(레코드 × 매핑)
  audit_mapping.py    §2 어휘표 79행 설계·생성·원천 대조 상태, 12-03·12-04 규칙 비교
  audit_foodservice_rows.py  §4 식품접객업 키 집합 재현(전국 원천·전국 정규화 포함)
  audit_linkage.py    §6 연결 유형, 186/160, 후보 47쌍, 공간 관계, 연결 요소
  audit_viewer_claims.py  §7 12-04 뷰어 수치·문구 대조
  test_audit_rules.py 규칙 단위 테스트 9 + 결론 회귀 테스트 5
  run_all.py          전체 실행 → checks/verification_results.md, evidence/issue_register.csv
  build_dist.py       dist/ 압축 → 임시 폴더에 풀어 목록·SHA-256·경로 유출 검사 → checks/dist_verification.json
evidence/           개별 오류·대조 증거 CSV(아래 표)
checks/             검사별 JSON(분모·측정·기대·증거·실행 명령·환경)과 verification_results.md
dist/               이 폴더 압축본(원천 대용량 파일·캐시 제외)
_cache/             rdflib 해석 결과 캐시(gdt.ttl 해시로 구분, 압축본 제외)
```

### 증거 파일

| 파일 | 내용 |
|---|---|
| evidence/file_manifest.csv | 입력 74개: 경로·역할·스냅숏·크기·행 수·SHA-256·Git 상태 |
| evidence/mapping_79_rows.csv | 어휘표 79행: 설계(O열·비고)·생성(데이터셋 귀속·값 일치)·원천 대조, naive 판정 대비 |
| evidence/mapping_discrepancies.csv | 불일치 22행: 유형·심각도·예시 IRI·트리플·고칠 곳 |
| evidence/mapping_prior_rules_compare.csv | 12-03(18행)·12-04(19행) 규칙과 행 번호 대조 |
| evidence/workbook_patch_proposal.csv | 어휘표 셀 단위 수정 제안(적용 안 함) |
| evidence/source_value_checks.csv | 값 대조: 불일치·미검증 전부 + 검사별 일치 예 3건 |
| evidence/source_value_checks_all.csv.gz | 값 대조 전 행(142,538) |
| evidence/source_check_coverage.csv · mapping_coverage.csv | 검사별·어휘표 행별 분모와 결과 |
| evidence/foodservice_row_difference.csv | 2건의 키·원천 행 번호·필터 결과·최종 상태 |
| evidence/foodservice_partition.csv · foodservice_file_counts.csv | 분할 재현, 파일별 행·고유 키·중복·결측 |
| evidence/rdf_integrity_findings.csv · rdf_domain_range.csv · rdf_predicate_profile.csv · rdf_iri_namespaces.csv · rdf_stats.json | RDF 무결성 |
| evidence/entity_link_types.csv · source_links_186.csv · match_candidates_47_review.csv · spatial_relation_profile.csv · connected_components.csv | 연결성 |
| evidence/viewer_corrections.csv | 뷰어 수치·문구 대조와 권고 문구 |
| evidence/issue_register.csv | 이슈 대장(우선순위·근거·고칠 곳·조치 구분, ‘수정 금지’ 포함) |

## 재현

저장소 루트에서(Python 3.12, rdflib, openpyxl):

```powershell
py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/run_all.py
```

약 3~4분. 처음에는 Turtle·JSON-LD 해석(약 35초) 결과를 캐시에 남긴다. 개별 스크립트도 같은 형식으로 따로 돌릴 수 있다(각 checks/*.json에 명령이 있다).
전국 원천·전국 정규화 식품접객업 파일(Git 제외, 약 0.7·1 GB)이 없으면 §4의 전국 재현 검사는 NOT_VERIFIED로 표시되고 나머지는 그대로 돈다.

## 상태 표기

- **PASS**: 분모를 밝히고 전부 기대대로
- **FAIL**: 불일치가 있음(증거 CSV에 행 단위로)
- **PARTIAL**: 일부만 확인했거나, 규칙 위반은 아니나 의도 확인이 필요
- **NOT_VERIFIED**: 자료·도구가 없어 확인 못 함. 성공으로 세지 않는다.
- **INFO**: 판정 없이 측정값만 기록
