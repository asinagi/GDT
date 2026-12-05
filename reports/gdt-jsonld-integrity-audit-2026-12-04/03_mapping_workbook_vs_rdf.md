# 03 P0-A 매핑어휘표 79행 ↔ 실제 RDF

증거: `evidence/mapping_79_rows.csv`(행별 세 상태), `mapping_discrepancies.csv`(불일치 22행), `mapping_probe_detail.csv`(측정 경로별 수), `mapping_prior_rules_compare.csv`(12-03·12-04 대조), `mapping_generator_manifest_compare.csv`, `workbook_patch_proposal.csv`
재현: `py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/audit_mapping.py` (`audit_source_values.py`를 먼저 실행)

## 1. 세 상태를 따로 잰다

| 상태 | 뜻 | 측정 방법 |
|---|---|---|
| **DESIGN** | 어휘표가 적은 것 | 매핑 어휘(J열) · O열 ‘그래프 반영’ · R열 비고의 ‘그래프:’ 문장 · Q열 검토상황 |
| **GENERATED** | 실제 그래프 | 그 행의 데이터셋에 속한 노드에서 설계 어휘 경로를 따라가 그 행의 정제 값이 실제로 나오는지 본다. 노드: 장소, 원천 레코드, 조건 노드, 행정구역, 데이터셋 |
| **SOURCE_VERIFIED** | 원천 대조 | [04](04_source_value_reconciliation.md)의 레코드 단위 값 대조 결과 |

**‘술어가 그래프 어딘가에 있다’는 판정 근거로 쓰지 않았다.**
- 그 값은 `naive_global_count` 열에 대조용으로만 남겼다.
- 단순 존재로 판정하면 틀리는 행이 6개 있다.

| 엑셀 행 | 원천 컬럼 | 설계 어휘 | 그래프에 같은 술어가 있는 곳 | 실제 |
|---|---|---|---|---|
| 11 | cat1·cat2·cat3 | skos:notation | K5 분류 개념 86개의 notation | cat3 코드 값은 그래프에 없음 |
| 12 | lclsSystm1·2·3 | skos:notation · skos:broader | K5 개념 위계(broader 12) | lclsSystm 코드 값 없음 |
| 50 | CRET_DTM | dcterms:created | TourAPI·무장애 원천 레코드, 행정구역 | 식품접객업 레코드에는 없음 |
| 51 | LAST_UPDT_DTM | dcterms:modified | TourAPI·무장애 원천 레코드 | 식품접객업 레코드에는 없음 |
| 52 | TELNO | schema:telephone | TourAPI 장소 4곳 | 식품접객업에는 없음(원천 전부 빈 값) |
| 69 | 전화번호(주차장) | schema:telephone | TourAPI 장소 4곳 | 주차장에는 없음 |

**데이터셋 귀속**
- 장소·원천 레코드는 IRI 경로로 정한다(`place|source/{데이터셋}/{id}`).
- 무장애·반려동물 연결은 같은 contentid의 TourAPI 장소에서 잰다.
- 조건 노드는 장소 경로 아래 있지만 **prov:wasDerivedFrom이 가리키는 원천 레코드**로 귀속한다.
- 12-03 규칙은 이 둘을 놓쳤다(아래 §4).

**값 일치**
- 설계 어휘 경로의 끝 값이 그 레코드의 정제 값과 같아야 ‘생성됨’이다.
- 개념 IRI는 마지막 마디나 skos:notation으로 비교했다.

## 2. 결과 분포

| O열 기재 | 행 수 |
|---|---|
| 반영됨 | 25 |
| 미반영 | 21 |
| —(제외·감사 매핑표에 없음) | 21 |
| 비고 참조 | 12 |

비고의 ‘그래프: 아직 없음 / 현재 그래프에 있음’까지 읽은 유효 기재는 **있음 28 · 없음 51**이다.

| 유효 기재 → 실제 | 행 수 | 판정 |
|---|---|---|
| 있음 → GENERATED | 25 | 일치 |
| 없음 → NOT_GENERATED | 30 | 일치 |
| 없음 → VALUE_ELSEWHERE | 2 | 일치(엑셀 38·39행: 반려동물 문구 두 열이 32번 행의 결합 description 안에 있음 — 어휘표 32행이 그 결합을 적고 있다) |
| **없음 → GENERATED** | **19** | **불일치 D1** |
| 있음 → AS_CONDITION | 2 | 불일치 D3(엑셀 25·65행) |
| 있음 → PARTIAL | 1 | 불일치 D2(엑셀 35행) |

- **생성 행 수**
  - 설계 어휘로 생성된 행은 GENERATED 44 + PARTIAL 1 = **45**로, 기존 보고와 같다.
  - 여기에 설계 어휘 없이 조건 판정으로만 반영된 2행이 더 있다. 원천 값이 그래프에 들어간 행은 **47**이다(MAP-04·04b).
- **원천 대조**
  - 47행 모두 원천 대조를 했고 불일치는 0이다.
  - 46행은 전수 일치, 7번(법정동 판정)은 타당성 확인만 했다(MAP-11·12).

## 3. 불일치 19행(O열 기준, D1)

19행 모두 같은 모양이다.
- 어휘표에는 ‘미반영’으로 적혔지만 생성기가 설계 어휘 그대로 만들었고, 원천 값과도 모두 일치한다.
- 즉 **값 오류가 아니라 문서 미갱신**이다.
- 유형은 ‘날짜·버전 차이’다. 어휘표 저장(12-01 17:12)이 생성기 수정(20:56)보다 앞섰고, 둘 다 커밋 11d81ff에 들어갔다. 심각도 P1.

| 엑셀 행 | 번호 | 데이터셋 | 원천 컬럼 | 설계 어휘 | 실제(경로 / 값 일치) | 예시 트리플 | 생성 위치 |
|---|---|---|---|---|---|---|---|
| 6 | 4 | TourAPI | zipcode | schema:postalCode | 329/330, 329/329 | `<place/tourapi/2568281> schema:postalCode "54131"` | mapping_graph.py:162 |
| 7 | 5 | TourAPI | tel | schema:telephone | 4/330, 4/4 | `<place/tourapi/2853719> schema:telephone "063-454-5252"` | :160 |
| 13 | 11 | TourAPI | createdtime | dcterms:created | 330/330 | `<source/tourapi/2568281> dcterms:created "2018-11-21T20:28:11"^^xsd:dateTime` | :192 |
| 14 | 12 | TourAPI | modifiedtime | dcterms:modified | 330/330 | `<source/tourapi/2568281> dcterms:modified "2025-03-11T14:07:11"` | :192 |
| 26 | 23 | 무장애 | createdtime·modifiedtime | dcterms:created·modified | 72/72 · 72/72 | `<source/accessibility/2568281> dcterms:created …` | :192 |
| 36 | 32 | 반려동물 | acmpyPsblCpam·acmpyNeedMtr·etcAcmpyInfo | schema:description | 2/114(값 있는 2곳 전부) | `<source/pettour/2605528> schema:description "전 견종 동반 가능\n…"@ko` | :206 |
| 42 | 37 | 식품접객업 | LCNS_NO | schema:identifier → PropertyValue(propertyID·value) | 5,975/5,975 | `<source/foodservice/…/identifier/LCNS_NO> schema:value "…"` | :199-200 |
| 47 | 42 | 식품접객업 | PRMS_DT | kogdt:licenseDate | 5,975/5,975 | `kogdt:licenseDate "2002-05-15"^^xsd:date` | :197 |
| 64 | 58 | 주차장 | 주차구획수 | schema:additionalProperty → PropertyValue | 176/176 | `<place/parking/PARK-0001/property/capacity>` | :167 |
| 66 | 60 | 주차장 | 요금정보 | schema:isAccessibleForFree | 176/176 | `"true"^^xsd:boolean` | :172 |
| 71 | 65 | 주차장 | 장애인전용주차구역보유여부 | schema:amenityFeature → LocationFeatureSpecification | 174/176(빈 값 2) | `<place/parking/PARK-0001/feature/disabled-parking>` | :175 |
| 72 | 66 | 주차장 | 데이터기준일자 | schema:dateModified | 176/176 | `"2026-04-17"^^xsd:date` | :180 |
| 77 | 70 | 법정동 | 시도명~리명 | schema:name | 141/141 | `<admin/5213039029> schema:name "전북특별자치도 군산시 옥도면 관리도리"@ko` | :251 |
| 78 | 71 | 법정동 | (코드 구조) | schema:containedInPlace · koad:isCityOf | 140/141(최상위 1 제외) · 1 | `<admin/5213039029> schema:containedInPlace <admin/5213039000>` | :256-258 |
| 79 | 72 | 법정동 | 생성일자 | dcterms:created | 141/141 | `"2024-01-18"^^xsd:date` | :254 |
| 81 | 73 | 카탈로그 | dataset_id | dcterms:isPartOf · schema:Dataset | 6,667/6,667 · 8 | `<source/accessibility/1161581> dcterms:isPartOf <dataset/ACCESSIBILITY-KR-20261007>` | :190, 263 |
| 82 | 74 | 카탈로그 | title | schema:name | 8/8(값 비교 7/7, 1은 카탈로그 밖 보조 데이터셋) | — | :263-264 |
| 83 | 75 | 카탈로그 | provider | schema:publisher → Organization | 7/8 | `<dataset/BEOPJEONGDONG-KR-20260630> schema:publisher <organization/1e52c9d4e297e2a6>` | :264 |
| 85 | 77 | 카탈로그 | portal_url | schema:url | 5/8(URL 형식인 5) | `"https://www.data.go.kr/data/15101578/openapi.do"^^xsd:anyURI` | :267 |

19행 중 두 행은 문서 수정만으로 끝나지 않는다.
- **6행(postalCode)**
  - 비고가 ‘PostalAddress 노드로 만들 때 붙는다’고 했는데, 생성기는 장소에 직접 붙인다.
  - schema:postalCode의 정의역에 Place가 없다(RDF-23).
  - 경로를 정해야 한다(ISS-03).
- **72행(dateModified)**
  - 데이터셋 수준 기준일을 장소 176곳의 수정일로 진술했다.
  - 정의역(CreativeWork)에서도 벗어난다(ISS-07).

## 4. 이전 측정과의 비교

| 규칙 | 결과 | 이 감사와의 차이 |
|---|---|---|
| 12-04 뷰어(sceneD2) | 19행 | 행 목록이 같다(MAP-06, 차이 0) |
| 12-03 뷰어(matrix.js의 `ds` 수로 재현) | 18행 | 오탐 6행, 누락 7행(MAP-07) — 12-04 문서의 행 번호와 같음 |

- **오탐 6행(23·27·34·35·37·76)**
  - 12-03은 `place|source/{데이터셋}` 경로에 있는 트리플만 그 데이터셋 것으로 셌다.
  - 그런데 무장애·반려동물 연결과 조건 판정은 TourAPI 장소 노드에 붙는다.
  - 법정동코드 행은 행정구역 노드에 있다.
  - 그래서 ‘반영됨인데 없음’으로 잘못 셌다.
- **누락 7행(77·78·79·81·82·83·85)**
  - 행정구역(admin/)·데이터셋(dataset/) 노드를 어느 데이터셋에도 귀속하지 않아 0으로 셌다.
  - 그래서 ‘미반영인데 있음’을 놓쳤다.

12-04 뷰어도 O열만 봤다. 비고 ‘그래프:’ 문장을 읽으면 아래 3행이 더 다르다.

| 엑셀 행 | 원천 | 기재 | 실제 | 유형·심각도 |
|---|---|---|---|---|
| 25 | 무장애 detail.<28항목> | 비고 ‘그래프: 현재 그래프에 있음’. 같은 비고에 ‘amenityFeature 경로가 없다’도 있음 | 설계 어휘(amenityFeature) 0/72. 원천 값은 조건 판정 756건(27곳 × 28항목)으로만 반영 | D3 어휘표 기재 오류(행 안 상충) · P2 |
| 65 | 주차장 운영요일·운영시각 | 비고 ‘그래프: 현재 그래프에 있음’ | openingHoursSpecification 0/176. 조건 판정 176건(INDETERMINATE)으로만 | D3 · P2 |
| 35 | 반려동물 acmpyTypeCd | O열 ‘반영됨’, 비고 ‘MET 판정만 amenityFeature로 파생’ | conditionStatus·qualifier 4/4 있음. MET 4곳에 amenityFeature 0 | D2 설계 경로 일부 미구현 · P2 |

12-04 뷰어는 25·65행을 ‘트리플 없음’으로 셌다. 원천 값이 그래프에 없다는 뜻으로 읽히지만, 실제로는 조건 판정으로 들어 있다([08](08_viewer_consistency.md) VC-D2b).

## 5. 생성기 manifest의 자기 기술

`data/jsonld/manifest.json`의 `held_rules`(37행)는 ‘보류’ 목록처럼 보이지만 실제 생성 상태와 7행이 다르다(MAP-10).
- 엑셀 25·35·46·49·61·65행: 보류로 적혔지만 생성됨.
- 86행(retrieved_at): 보류가 아닌데 생성 안 됨. 정밀도 메모에 날짜만 있어 dateTime을 추정하지 않는다고 적혀 있어, 의도된 것이다.

이 목록은 검토상황(이슈사항·값확인필요·제외)을 옮긴 것이며 구현 상태가 아니다(ISS-09).

## 6. 기타

- 어휘표의 ‘⊑ 상위’ 선언 10개는 모두 그래프 어휘에 선언돼 있다(MAP-13).
  - 예: kogdt:sourceId ⊑ dcterms:identifier, kogdt:inAdminArea ⊑ schema:containedInPlace.
- 88행(79번, TouristSpots500)은 ‘그래프 범위 밖’이다. 장소·레코드는 0이지만 카탈로그 노드 `dataset/TOURAPI-ALL-SAMPLE-20261012`는 있다(ISS-20).
- 어휘표에 없는데 그래프에 있는 것
  - 보조 원천 무장애 음식점 129곳의 장소·레코드
  - 축제 이벤트 4개
  - 원천 레코드 결속 술어(cleanRowId·cleanRowSha1·sourceNaturalId)
  - 공간 관계·후보·조건 판정 노드

  앞의 둘은 [04](04_source_value_reconciliation.md)에서 원천과 대조했다.

## 7. 고칠 곳

셀 단위 제안은 `evidence/workbook_patch_proposal.csv`(23행)에 있다.
- O열 19개: 미반영 → 반영됨, 비고에 경로·건수 추가.
- R열 비고 2개(25·65행): 조건 판정으로만 반영됨을 명시.
- 35행: 팀 결정이 필요하다.
- 88행: 비고 보완.

어휘표는 이 감사에서 고치지 않았다.
