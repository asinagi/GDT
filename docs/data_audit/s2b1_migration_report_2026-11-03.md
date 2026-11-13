# S2-B1 완료 보고서 — 데이터 계약 v1 실제 적용(M1~M7)

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**작성일**: 2026-11-03  
**작업 브랜치**: `s2b1-contract-materialization` (출발점 `s2a-data-contract` `d03be71`)  
**범위**: [S2-B 마이그레이션 계획](../planning/s2b_migration_plan_2026-11-02.md)의 M1~M7. M8~M10, XML, RDF, UI, 외부 API 호출, 신규 음식점 휴리스틱 매칭은 하지 않았다. 원본·정규화·정제 데이터와 구형 매핑 파일은 덮어쓰지 않았다.  
**산출물**: `data/contract/`(15개 파일 + `manifest.json`) · `scripts/contract/materialize_contract.py` · `scripts/contract/check_materialization.py` · [데이터 계약 v1.0.1](../data_design/13_data_contract_v1.md) · `logs/s2b1_contract/`

---

## 1. 결론

- M1~M7을 `data/contract/`에 적용했다. 원천 레코드 6,667, 장소 6,481, 장소–원천 연결 6,667, 매칭 평가 125, 동일성 후보 47, 조건 관측 14,578, 조건 판정 195,631, 공간 관계 8,499건이다.
- 산출물 검사 16개는 PASS 16, FAIL 0이다. 계약 검사는 PASS 13, LEGACY 2, FAIL 0으로 회귀가 없다.
- 정확 ID 연결의 최신값은 186(무장애 72, 반려동물 114)이다. S2-A 문서의 141은 2026-10-12 구형 후보 파일 기준이라 계약 문서와 S2-A 보고서에 정정을 적었다.
- 적용 중 드러난 빈틈 4가지(조건 분모, 원천 간 충돌, 주차장 ID 불안정, 평가 안 함과 후보 없음의 구분)를 계약 v1.0.1로 보완했다. 기존 이름·상태·ID 규칙은 바꾸지 않았다.
- 승인 없는 병합은 0이다. 후보 47건은 모두 `UNDECIDED`이고 사람 승인 기록은 만들지 않았다.
- 기존 P4 산출물 변경은 0이다. 새로 클론한 저장소에서 P4 명령 7개가 모두 종료코드 0이고 검증은 PASS 20, BLOCKED 5, `data/` 변경 0이다.
- S2-B2를 시작할 수 있다(12장). 원격 푸시는 보류한다(13장).

---

## 2. 사전 확인

### 2.1 정확 ID 연결 수

정제본의 contentid를 직접 조인해 다시 셌다.

| 기준 | 무장애 | 반려동물 | 합계 |
|---|---|---|---|
| 구형 후보 파일 `CONFIRMED` 행(2026-10-12) | 26 | 115 | 141 |
| 현재 정제본 contentid 직접 조인 | 72 | 114 | 186 |

- 구형 141쌍 중 140쌍은 현재 연결에 그대로 있다. 나머지 1쌍(반려동물 2743296)은 TourAPI 쪽이 군산 범위 밖으로 판정돼 범위 밖 레코드로 분리했다.
- 186은 생성 결과, 독립 조인(M03), 계약 검사 C05가 모두 같은 값을 낸다. 구형 141쌍을 최신 연결로 표시한 곳은 없다.
- TourAPI 장소 330곳 중 무장애와 반려동물이 함께 붙은 곳은 26곳이다. 하나만 붙은 곳은 134곳(무장애만 46, 반려동물만 88), 아무것도 붙지 않은 곳은 170곳이다.

### 2.2 조건별 분모

| 조건 | 적용 대상 | 분모 | 제외와 이유 | MET | NOT_MET | INDETERMINATE | NO_INFORMATION | NOT_COLLECTED | 합계 일치 |
|---|---|---|---|---|---|---|---|---|---|
| 무장애 28항목(28항목 합) | 관광지·음식점 | 176,540 (항목당 6,305) | 주차장 176곳: 방문 목적지가 아님 | 0 | 0 | 114 | 642 | 175,784 | 예 |
| 반려동물 동반 | 관광지·음식점 | 6,305 | 주차장 176곳: 방문 목적지의 조건임 | 4 | 0 | 409 | 5,676 | 216 | 예 |
| 300m 안 공영주차장 | 관광지·음식점 | 6,305 | 주차장 176곳: 자기 자신에게 적용하지 않음 | 0 | 0 | 3,913 | 2,384 | 8 | 예 |
| 운영시간 | 관광지·음식점·주차장 | 6,481 | 없음 | 0 | 0 | 176 | 0 | 6,305 | 예 |

- 조건 31개(무장애 28항목 + 3) 모두 상태 합계가 분모와 같다(`condition_coverage.csv`, M05).
- 계약 v1.0.0은 주차장에도 무장애 28항목과 반려동물 판정을 `NOT_COLLECTED`로 만들었다(5,104칸). v1.0.1에서는 적용 대상이 아닌 장소에 판정 행을 만들지 않는다. `NOT_MET`이나 `NOT_COLLECTED`로 바꿔 채우지 않았다.
- 무장애 항목마다 상세를 받은 장소는 27곳(INDETERMINATE와 NO_INFORMATION)이다. 나머지 6,278곳은 무장애 원천 목록에 없거나(6,233) 상세를 받지 않았다(45).

### 2.3 주차장 ID 안정성

- **확인한 사실**: 정규화 파일의 `parking_id`(PARK-0001~PARK-0176)는 파일 행 순서로 붙은 번호다. 주차장관리번호는 4개 번호(307-2-000125~128)가 8행에 겹친다. 관리번호+이름은 176행 모두 고유하고, 이름+주소는 1쌍이 겹친다.
- **판단**: 원천을 다시 받아 행 순서가 바뀌거나 중간에 행이 끼면 번호가 밀린다. 불안정하다.
- **조치**: 현재 번호를 자연키(관리번호+이름)에 고정한 등록부 `parking_id_registry.csv`를 만들었다. 기존 ID를 다시 발급한 것은 0건이다. 주차장의 원천 레코드 키, 장소 ID, 공간 관계는 모두 등록부 ID를 쓴다. 대응 규칙은 계약 문서 3.7절에 있다.

| 시험(M06) | 결과 |
|---|---|
| 현재 176행 대응 | 176/176 `PRIMARY_NUMBER_NAME` |
| 행 순서 3회 섞기 | 같은 ID |
| P4가 순서를 바꿔 173행에 다른 번호를 매긴 상황(끝에서 끝까지) | 계약 산출물 동일(정제본 행 대응 열만 다름) |
| 맨 앞에 새 주차장 추가 | 등록 전에는 생성 중단. 등록 후 `PARK-0177` 부여, 기존 장소 6,481곳 그대로 |
| 이름만 바뀐 행 | `FALLBACK_UNIQUE_NUMBER`로 같은 ID |
| 겹치는 관리번호에서 이름만 바뀐 행 | `FALLBACK_NUMBER_ADDRESS`로 같은 ID |
| 겹치는 관리번호에서 이름·주소가 모두 바뀐 행 | `AMBIGUOUS`, 사람이 확인 |
| 행 삭제 | 그 장소만 빠지고 다른 ID와 등록부는 그대로 |

### 2.4 원천 간 충돌 처리

- 원천별 관측(`condition_observations.csv`)과 장소 판정(`condition_assertions.csv`)을 나눴다. 관측은 모두 남기고, 판정에는 근거 관측 ID를 모두 적는다.
- 해소 규칙은 관측 순서와 무관하다. MET과 NOT_MET이 엇갈리면 `INDETERMINATE`·`CONFLICTING_OBSERVATIONS`가 된다. 같은 MET끼리 범위가 다르면 더 제한적인 `PARTIAL_AREAS`를 쓴다. 마지막 값이 이기는 방식은 쓰지 않는다.
- 현재 데이터에서 한 장소·조건에 관측이 둘 이상인 경우는 없다(관측 0개 181,053건, 1개 14,578건). 충돌은 0이다. 규칙은 합성 시험 8건으로 확인했다(M15).

---

## 3. 변경 전후 구조

| 항목 | 이전(S2-A까지) | 이후(S2-B1) |
|---|---|---|
| 원천 레코드 | 정제본 5개에 흩어짐 | `source_records.csv` 6,667. 범위 밖 2건은 근거와 함께 따로 |
| 장소 | `canonical_places.csv`: 순번 ID, 미승인 병합 47(파일은 그대로 둠) | `places.csv` 6,481곳. 기준 원천에서 정한 `place_id`, 병합 0 |
| 연결 | 매핑 파일과 후보 파일에 상태 이름 두 벌 | `place_source_links.csv`: 기준 연결 6,481 + 공유 contentid 연결 186 |
| 매칭 | 후보 파일·매핑 파일, 식별자 `.0` 손상 376칸 | 평가 이력 125 + 후보 47(`UNDECIDED`) + 검토 양식. 복구 사본과 칸별 복구 기록 |
| 조건 | 정제본 열(`acc_*_available`, `pet_allowed` 등) | 관측 14,578 + 판정 195,631 + 조건별 분모 31 |
| 공간 관계 | `parking_nearby_candidates.csv` | `spatial_relations.csv` 8,499(`SPATIAL_NEARBY`) |
| 주차장 ID | 파일 행 순서 번호 | 등록부로 고정 |
| 재현 근거 | 없음 | `manifest.json`: 계약 버전, 입력 15개의 LF 정규화 해시와 행 수, 출력 15개의 해시와 행 수, 생성 명령 |

---

## 4. 파일과 컬럼

| 파일 | 행 | 컬럼 |
|---|---|---|
| `source_records.csv` | 6,667 | source_record_key, source, source_id, dataset_id, source_natural_id, clean_file, clean_row_id, lifecycle, name, clean_row_sha1 |
| `source_records_out_of_scope.csv` | 2 | source_record_key, source, source_id, dataset_id, lifecycle, name, exclusion_reason, evidence_file, evidence_detail |
| `places.csv` | 6,481 | place_id, anchor_source_record_key, anchor_source, place_status, name, k5_skos_concept_id, k5_skos_label_ko, area_code, k1_code_level, addr, lat, lng, routable, k2_crs_status, place_iri, source_record_count |
| `place_source_links.csv` | 6,667 | place_id, source_record_key, link_basis, decision_source, link_status, evidence |
| `parking_id_registry.csv` | 176 | parking_id, source_natural_id, name_key, address_key, name, address, registry_status, registered_from, registration_rule |
| `id_repair_log.csv` | 376 | file, row, column, source, raw_value, repaired_value, damage, status, evidence |
| `repaired/place_match_candidates.repaired.csv` | 192 | 원본과 같은 컬럼(식별자만 복구) |
| `repaired/place_match_k1_recheck.repaired.csv` | 192 | 원본과 같은 컬럼(식별자만 복구) |
| `match_evaluations.csv` | 125 | evaluation_id, subject_record, target_source, evaluation_state, outcome, candidate_count_recorded, method, legacy_mapping_status, legacy_candidate_status, legacy_source, legacy_recorded_on, note |
| `match_candidates.csv` | 47 | candidate_id, evaluation_id, left_record, right_record, relation_kind, basis, confidence_grade, ambiguous, identity_decision, decision_source, review_state, reviewer, reviewed_at, distance_m, name_similarity, address_similarity, legacy_score, legacy_mapping_status, legacy_candidate_status, legacy_method, legacy_status_note, legacy_canonical_place_id |
| `match_reviews.csv` | 0 | review_id, candidate_id, left_record, right_record, decision, reviewer, reviewed_at, rationale, contract_version |
| `condition_observations.csv` | 14,578 | observation_id, place_id, condition, source_record_key, source_field, raw_value, status, reason, qualifier |
| `condition_assertions.csv` | 195,631 | place_id, condition, status, reason, qualifier, conflict, resolution_rule, observation_count, observation_ids |
| `condition_coverage.csv` | 31 | condition, applies_to, applicable_places, applicable_tourapi, applicable_foodservice, applicable_parking, excluded_places, excluded_reason, MET, NOT_MET, INDETERMINATE, NO_INFORMATION, NOT_COLLECTED, status_sum, sum_matches_applicable |
| `spatial_relations.csv` | 8,499 | relation_id, subject_place_id, object_place_id, relation_kind, relation_type, relation_status, distance_m, distance_method, radius_m, rank, crs_status, source_file, producer, evidence |

- 출력은 UTF-8(BOM)·LF이고 실행 시각을 담지 않는다. `.gitattributes`에 `data/contract/** -text`를 더해 체크아웃 환경과 무관하게 바이트가 같다.
- 전체 크기는 약 31MB이고, 가장 큰 `condition_assertions.csv`는 22.1MB다.
- 범위 밖 2건: `tourapi:2743296`(법정동·주소는 다른 지역, 구 지역코드만 군산이라 `GUNSAN_SCOPE_CONFLICT`)과 `pettour:2743296`(연결 대상 TourAPI 장소가 범위 밖).

---

## 5. 매칭 분포

| 평가 상태 | 결과 | 구형 상태 | 건수 |
|---|---|---|---|
| `EVALUATED` | `CANDIDATE_FOUND` | EXACT_MATCH | 38 |
| `EVALUATED` | `CANDIDATE_FOUND` | HIGH_CONFIDENCE_MATCH | 2 |
| `EVALUATED` | `CANDIDATE_FOUND` | REVIEW | 6 |
| `EVALUATED` | `CANDIDATE_FOUND` | AMBIGUOUS | 1 |
| `EVALUATED` | `NO_CANDIDATE` | NO_MATCH | 4 |
| `NOT_EVALUATED` | 없음 | 없음 | 74 |

| 후보 47건 | 값 |
|---|---|
| 신뢰 등급 | HIGH 40, MEDIUM 7 |
| 모호(복수 후보) | 1 |
| 근거 | `NAME_DISTANCE_HEURISTIC` 46, `NAME_PROXIMITY_HEURISTIC` 1 |
| 동일성 결정 | `UNDECIDED` 47 |
| 검토 상태 | `NOT_REVIEWED` 47 |

- 구형 상태 이름 EXACT_MATCH 38건은 이름 완전 일치와 거리로 고른 휴리스틱이며 식별자 일치가 아니다. 후보 행마다 이 설명을 붙였다(`legacy_status_note`).
- 평가하지 않은 74곳에는 가상 후보를 만들지 않았다.
- 공간 관계는 동일성 관계가 아니다. 8,499건 모두 `SPATIAL_NEARBY`·`CANDIDATE`이며, 기준 장소 3,913곳(관광지 202, 음식점 3,711)과 주차장 165곳을 잇는다. 순위 1·2·3이 각각 3,913·2,686·1,900건이고, 거리는 0.0~300.0m, 좌표계는 모두 미확인이다.

---

## 6. 조건 판정의 세부

| 조건 | 상태 | 사유 | 건수 |
|---|---|---|---|
| 반려동물 | MET | `PET_EXPLICIT_ALLOWED`(전 구역 1, 일부 구역 3) | 4 |
| 반려동물 | INDETERMINATE | `PET_SOURCE_MEANING_UNVERIFIED`(Foodservice `PET_OUTIN_YN` Y·N) | 409 |
| 반려동물 | NO_INFORMATION | `PET_FIELD_EMPTY`(Foodservice) | 5,566 |
| 반려동물 | NO_INFORMATION | `PET_NO_DATA`(조회했으나 정보 없음) | 110 |
| 반려동물 | NOT_COLLECTED | `PET_NOT_QUERIED` | 216 |
| 300m 안 공영주차장 | INDETERMINATE | `PARKING_CANDIDATE_CRS_UNVERIFIED` | 3,913 |
| 300m 안 공영주차장 | NO_INFORMATION | `PARKING_NO_CANDIDATE` | 2,384 |
| 300m 안 공영주차장 | NOT_COLLECTED | `PARKING_NOT_ROUTABLE` | 8 |
| 운영시간 | INDETERMINATE | `HOURS_SOURCE_UNIFORM_UNVERIFIED`(주차장) | 176 |
| 운영시간 | NOT_COLLECTED | `HOURS_NO_SOURCE_FIELD`(관광지·음식점) | 6,305 |

- 무장애 원문이 있는 114칸은 편의시설이 있다는 뜻이 아니므로 `INDETERMINATE`다. 무장애 MET은 0이다.
- 좌표계가 확인되지 않은 근접 주차장은 "주차 가능"이 아니다. 근접 주차장 MET은 0이다.
- 반려동물 필수 조건을 만족하는 장소는 요구 수준 `ANY_AREA`에서 4곳, `ALL_AREAS`에서 1곳이다. 일부구역 동반가능 3곳은 전 구역 요구를 만족하지 않는다.
- 콘텐츠 수정 시각을 운영시간으로 쓴 관측은 0이다.

---

## 7. 참조 무결성

| 참조 | 위반 |
|---|---|
| 연결 → 장소, 연결 → 원천 레코드 | 0 |
| 장소의 기준 원천 레코드 → 연결(장소마다 기준 연결 하나) | 0 |
| 관측 → 장소·원천 레코드, 관측의 (장소, 원천 레코드)가 연결에 있음 | 0 |
| 판정 → 장소, 판정의 관측 ID → 같은 장소·조건의 관측 | 0 |
| 후보 → 원천 레코드 두 개와 평가 이력 | 0 |
| 평가 이력 → 원천 레코드 | 0 |
| 공간 관계 → 기준 장소(관광지·음식점)와 주차장 장소 | 0 |
| 범위 밖 레코드가 활성 원천 레코드나 연결에 있음 | 0 |
| 근거 누락(관측·판정·연결·후보·평가·복구·공간 관계) | 0 |

- 관측 없이 MET·NOT_MET·INDETERMINATE·NO_INFORMATION이 된 판정은 없다. 관측이 없는 판정 181,053건은 모두 조건·장소 유형별로 정해 둔 사유를 단 `NOT_COLLECTED`다.
- 공간 관계의 거리를 장소 좌표로 다시 잰 값과 최대 0.050m 차이 난다. 원래 값이 소수 1자리로 반올림된 범위다.

---

## 8. 식별자 복구(M3)

| 파일 | 열 | 원천 | 칸 | 결과 |
|---|---|---|---|---|
| `docs/data_audit/place_match_candidates.csv` | right_id | pettour | 115 | REPAIRED |
| | | foodservice | 47 | REPAIRED |
| | | accessibility | 26 | REPAIRED |
| `data/review/place_match_k1_recheck.csv` | right_id | pettour | 115 | REPAIRED |
| | | foodservice | 47 | REPAIRED |
| | | accessibility | 26 | REPAIRED |

- 376칸 모두 `.0`을 뗀 정수부가 원천 식별자 집합에 정확히 있어 복구했다. 복구 불가 0, 지수 표기 0이다.
- 원본 두 파일은 그대로 두고 복구 사본을 `data/contract/repaired/`에 썼다. 칸마다 원래 값, 복구 값, 판정, 근거를 `id_repair_log.csv`에 남겼다.

---

## 9. 계약 변경(v1.0.1)과 이유

| 변경 | 이유 |
|---|---|
| 조건별 적용 대상(`CONDITION_APPLICABILITY`) | v1.0.0은 주차장에도 무장애·반려동물 판정을 만들어 분모가 부풀었다 |
| 원천별 관측과 장소 판정 분리, 해소 규칙 6종, 충돌 종류 3종 | 한 장소에 원천이 여럿일 때 마지막 값으로 덮어쓰지 않고 근거를 모두 남기기 위해 |
| 사유 코드 `CONFLICTING_OBSERVATIONS` | MET·NOT_MET이 엇갈리는 경우를 판정 불가로 기록하기 위해 |
| 반려동물 요구 수준 `ANY_AREA`·`ALL_AREAS` | 일부구역 동반가능이 전 구역 요구를 만족하지 않게 하기 위해 |
| 매칭 평가 이력(`EVALUATED`·`NOT_EVALUATED`, `CANDIDATE_FOUND`·`NO_CANDIDATE`) | 평가하지 않은 74곳을 가상 후보 없이 기록하기 위해 |
| 사람 검토 기록 검증(`validate_review`, `apply_reviews`) | 검토자·근거·버전이 맞는 기록 없이는 `SAME`이 생기지 않게 하기 위해 |
| 주차장 ID 등록부와 대응 규칙 | `parking_id`가 파일 행 순서 번호라 다시 받으면 바뀔 수 있다 |
| 4.4절 건수 정정 | 141은 구형 파일 기준이었다. 현재 원천 기준 186 |

- 하위 호환이다. 기존 상태 이름, 사유 코드, ID 규칙은 바꾸지 않았다. `PET_NO_SOURCE`는 더 쓰지 않지만 v1.0.0 기록을 읽기 위해 남겼다.
- 계약 검사 C09는 적용 대상 기준으로, C11은 새 정의 44개와 변경 이력의 버전 표기까지 확인하도록 바꿨다. 결과는 PASS 13, LEGACY 2, FAIL 0으로 S2-A와 같다.

---

## 10. 테스트

| 요구 검증 | 검사 | 결과 |
|---|---|---|
| 1. 원천 레코드 6,667 | M01 | PASS. 정제본 행·값·행 해시 대조, 형식 위반 0, 범위 밖 2건 분리 |
| 2. 장소 6,481 | M02 | PASS. ID 규칙, 기준 원천 하나, 기준 레코드 값 일치 |
| 3. 정확 ID 연결 186 | M03 | PASS. 독립 조인 186과 일치, 구형 141과 구분 |
| 4. 승인 없는 병합 0 | M04 | PASS. 후보 47 모두 `UNDECIDED`, 검토 검증 시험 13/13 |
| 5. 분모와 합계 | M05 | PASS. 조건 31개 모두 일치, 제외 장소 판정 0 |
| 6. 주차장 ID 안정성 | M06 | PASS. 대응 규칙 시험 7/7, 끝에서 끝까지 시험 3종 |
| 7. 공간 관계 8,499 | M07 | PASS. 거리 재계산 최대 차이 0.050m |
| 8. 근거 누락 0 | M08 | PASS |
| 9. 고아·잘못된 외래키 0 | M09, M07 | PASS |
| 10. 재실행 동일 | M10, 해시 비교 | PASS. 다시 만든 산출물 15개와 매니페스트가 디스크 파일과 바이트 단위로 같음. 생성을 두 번 돌린 전후 해시도 같음 |
| 11. 순서 섞기 결정론 | M11 | PASS. 입력 순서를 두 번 섞어도 동일 |
| 12. 기존 P4 산출물 변경 0 | M12, 새 클론 P4 재실행 | PASS. 아래 참조 |
| 13. 계약 검사 회귀 0 | M13 | PASS. PASS 13, LEGACY 2, FAIL 0 |
| 14. 신규 비밀정보 노출 0 | M14, 커밋 훅, 푸시 전 검사 모의 | PASS |
| 추가: 조건 의미 규칙 | M15 | PASS. 승격 금지, 요구 수준, 충돌 해소 시험 8/8 |
| 추가: 독립 재유도 | M16 | PASS. 관측→판정 경로와 장소별 직접 유도의 판정 195,631건 차이 0 |

**새 클론 검증**: 이 브랜치를 임시 폴더에 새로 클론하고 `requirements.txt`로 만든 가상환경(Python 3.12.1)에서 실행했다.

| 단계 | 결과 |
|---|---|
| `materialize_contract.py` | 종료코드 0. `git status` 변화 없음(커밋된 산출물과 바이트 단위로 같음) |
| `check_materialization.py` | 종료코드 0, PASS 16 |
| P4 명령 7개(README 5장) | 모두 종료코드 0. 검증 PASS 20, BLOCKED 5 |
| P4 재실행 후 `data/` | 변경 0 |
| P4 재실행 후 다시 `materialize_contract.py` | `data/contract/` 변경 0 |

- P4 재실행 뒤 남은 차이는 README가 허용하는 것뿐이다. 실행 시각, V16의 컴파일 대상 스크립트 수(49 → 51, 이번에 더한 계약 스크립트 2개), 전국 원천이 없는 클론의 V17 근거 문구, 다시 그린 차트 PNG 12개다. PNG 12개는 픽셀 단위로 같다(12/12).
- 클론에는 `.env`가 없어 M14가 키 형태 문자열만 검사한다. 이 작업 폴더에서는 로컬 `.env` 값 3개(원문·URL 인코딩)까지 검사해 0건이다. 키 형태 검사는 커밋 훅과 같이 5MB 이하 파일에만 하므로 `condition_assertions.csv`는 실제 값 검사만 받는다.

**작업 중 고친 것**

- 주차장 원천 레코드 키가 처음에는 정제본의 행 순서 번호를 그대로 썼다. 지금은 값이 같아 산출물 차이가 없지만, 재번호 시험이 이 차이를 잡을 수 있도록 등록부 ID를 쓰게 바꾸고 `clean_row_id` 열로 정제본 행을 따로 남겼다.
- 검토 기록의 `review_id` 중복을 막지 않았다. `apply_reviews`가 중복을 거부하도록 고쳤다.
- 등록부 파일이 없으면 현재 번호로 조용히 다시 만드는 동작을 없앴다. 처음 한 번만 `--bootstrap-registry`로 만들고, 이미 있으면 거부한다.

**문서 점검**: 고친 문서 8개(P4 스킬 포함)의 표 열 수, 상대 링크, 남은 자리표시자 검사에서 문제 0, 강의 마일스톤(P0~P13) 표기 충돌 0.

---

## 11. 남은 LEGACY와 넘긴 일

| 항목 | 현재 상태 | 다음 |
|---|---|---|
| 무장애 정규화본의 지역코드 혼용 5,637행(C03L) | LEGACY. 정제본은 영향 없음 | S2-B2 M8 |
| `canonical_places.csv`의 미승인 병합 47건(C07L) | LEGACY. 파일은 보존, 새 장소 표의 병합은 0 | S2-B2 M9 |
| 구형 K 이름을 읽는 스크립트 13개 | 호환 계층으로 읽음 | S2-B2 M10 |
| 신규 TourAPI 음식점 74곳의 휴리스틱 매칭 | `NOT_EVALUATED` | S2-B2 이후. 결과는 후보(`UNDECIDED`)로만 |
| 후보 47건의 사람 검토 | 빈 양식과 검증 규칙만 있음 | 팀 검토. 그래프 병합(P12) 전 |
| 무장애 45곳·반려동물 216곳 상세 수집 | `NOT_COLLECTED` | S1-B(API 호출 261회) 후 M6 재실행 |
| 반려동물 필수 조건의 기본 요구 수준 | `ANY_AREA`·`ALL_AREAS` 둘 다 계산 | 팀 결정(화면 기본값) |
| XML, RDF, UI | 하지 않음 | S3, S5, S4 |

---

## 12. S2-B2 시작 가능 여부

시작할 수 있다.

- M8~M10은 기존 코드를 고친다. 회귀를 잡을 장치가 준비돼 있다. 계약 산출물과 매니페스트 해시, 산출물 검사 16개, 계약 검사 15개, P4 검증 25개, 새 클론 재현 절차다.
- M8은 정규화만 고치고 정제본이 바뀌지 않아야 한다. M12와 P4 V01·V16, 매니페스트 입력 해시로 확인한다. 끝나면 C03L이 PASS가 돼야 한다.
- M9는 `canonical_places.csv`를 `places.csv`로 대체하고 구형 파일에 legacy 표시를 한다. 끝나면 C07L이 PASS가 돼야 한다.
- M10은 13개 스크립트를 고치므로 S1-A와 같은 레코드 단위 비교를 먼저 돌린다.
- 사람 검토와 키 재발급은 S2-B2의 선행조건이 아니다. 다만 키 재발급 전에는 계속 푸시하지 않는다.

---

## 13. Git

| 커밋 | 내용 |
|---|---|
| `4ecf0c5` | 계약 v1.0.1, 생성·검사 스크립트, `data/contract/`, 계약 문서, 검사 로그 |
| (이 보고서와 함께 커밋) | 이 보고서, README, 개발 로드맵, S2-B 계획, S2-A 보고서 정정, P4 스킬(정제 결과가 바뀌면 계약 산출물 재생성) |

- 원격 푸시는 하지 않았다. 원격 `main`(`7e60719`) 트리의 `.env`에 있는 TourAPI 키가 지금 쓰는 키와 같다. 두 값이 같은지만 비교했고 값은 기록하지 않았다.
- 푸시 전 검사를 모의 실행했다. 원격에 없는 커밋 30개에서 새로 노출된 비밀정보는 0이다. 막혀 있는 이유는 이미 공개된 키이며, 키를 재발급해야 풀린다.
- 저장소 루트의 추적하지 않는 파일 4개(2026-10-13 생성, 정규화 사본과 법정동 원천 사본)는 이번 작업과 관계없어 건드리지 않았고 커밋하지 않았다.
