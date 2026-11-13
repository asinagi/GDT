# S2-A 완료 보고서 — 데이터 계약 단일화

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**작성일**: 2026-11-02  
**작업 브랜치**: `s2a-data-contract` (출발점 `s1a-gunsan-scope` `d1d952a`)  
**범위**: 데이터 계약의 설계·구현·검증. 장소 재병합, 외부 API 호출, XML, RDF, UI는 하지 않았다.  
**산출물**: [데이터 계약 v1.0.0](../data_design/13_data_contract_v1.md) · [S2-B 마이그레이션 계획](../planning/s2b_migration_plan_2026-11-02.md) · `scripts/contract/` · `logs/s2a_contract/`  
**정정 (2026-11-03, S2-B1)**: 5장의 contentid 연결 141은 2026-10-12 구형 후보 파일 기준이다. 현재 원천 기준은 186(무장애 72, 반려동물 114)이다. 6장의 무장애·반려동물 NOT_COLLECTED에는 주차장 176곳이 들어 있었다. 계약 v1.0.1부터 주차장은 두 조건의 적용 대상이 아니다. 자세한 내용은 [S2-B1 보고서](s2b1_migration_report_2026-11-03.md).

---

## 1. 결론

- 연결키, 식별자, 매칭 상태, 조건 상태, 지식그래프 관계를 하나의 계약 v1.0.0으로 정의했다. 정의 원본은 `scripts/contract/jdt_contract.py`다.
- 계약 검사 15개 결과는 PASS 13, LEGACY 2, FAIL 0이다. LEGACY 2건은 기존 산출물의 계약 위반을 기록한 것으로, 고치는 일은 S2-B에 있다.
- 기존 데이터와 P4 파이프라인은 바꾸지 않았다. P4 재실행에서 `data/` 변경은 0건이고 검증은 PASS 20, BLOCKED 5다.
- 계약 검사는 입력 순서를 섞어 다시 계산해도, 세 번 반복 실행해도 같은 결과를 낸다.

---

## 2. 기존 데이터 계약의 충돌 목록

| 충돌 | 실제 확인 |
|---|---|
| 연결키 번호 두 벌 | 정규화·필터 계층 9개 파일에서 구형 K 컬럼 45개 사용, 정제 계층은 공식 정의 |
| `K5_category` 한 이름에 세 의미 | 정규화 라벨 6개 파일, Foodservice 전부 `food` 2개 파일, 관광명소 숫자 코드 1개 파일 |
| 구형 K2·K3·K4 번호 | 각각 주소·위도·경도를 뜻해 공식 K3·K2·K2와 어긋남 |
| 구 지역코드와 법정동코드 혼용 | 무장애 정규화본 5,637행 |
| 매칭 상태 이름 두 벌 | 후보 파일 HIGH_CONFIDENCE 40 = 매핑 파일 EXACT_MATCH 38 + HIGH_CONFIDENCE_MATCH 2 |
| `EXACT_MATCH`가 식별자 일치처럼 보임 | 실제로는 이름 + 거리 휴리스틱 |
| 미승인 병합 | `canonical_places.csv` 47건(REVIEW 6, AMBIGUOUS 1 포함) |
| 순번 장소 ID | `canonical_place_id` 51개가 `PLACE_000001` 형식 |
| 손상 식별자 | 후보 파일과 재확인 사본의 `right_id` 376칸이 `x.0` 형식 |
| 불리언 표기 세 가지 | Y/N, True/False, True만 있는 열 |
| 구형 이름을 읽는 코드 | 수집·정규화·매핑·메타데이터 스크립트 13개 |

---

## 3. 최종 표준 필드명과 자료형

표준 필드명은 P4 정제 계층의 이름을 그대로 쓴다. 전체 표는 계약 문서 2장에 있다.

| 키 | 표준 필드 | 자료형 |
|---|---|---|
| K1 | `area_code`, `k1_beopjeong_code`, `k1_sigungu_code` | 10자리 숫자 문자열 |
| K1 | `k1_code_level`, `k1_match_status` | 열거형 |
| K1 원천 | `tourapi_area_code`·`tourapi_sigungu_code`(구 지역코드), `tourapi_ldong_regn_cd`·`tourapi_ldong_signgu_cd`(법정동 앞자리) | 1~3자리 숫자 문자열 |
| K2 | `lat`, `lng` | 십진 도 문자열, 소수 6자리, EPSG:4326 가정 |
| K2 | `k2_status`, `k2_crs_status`, `routable` | 열거형, Y/N |
| K3 | `addr`, `addr_norm`, `k3_addr_type`, `k3_official_validation` | 문자열, 열거형 |
| K4 | `k4_*_iso`, `k4_*_status` | 시간대 없는 ISO-8601, 열거형. 의미는 7종으로 등록 |
| K5 | `k5_skos_concept_id`, `k5_skos_label_ko`, `k5_parent` | `JDT:` 개념 ID |

- NULL은 빈 문자열이다. `NA`는 TourAPI 분류체계의 정상 코드(자연)라 NULL로 보지 않는다.
- 구형 `K1_name`·`K2_address`·`K3_latitude`·`K4_longitude`·`K5_category`는 지우지 않고 대응표(호환 계층)로 표준 필드에 연결했다.

---

## 4. 식별자 모델

| 개념 | 키 | 규칙 |
|---|---|---|
| 원천 레코드 | `원천코드:source_id` | 예 `tourapi:2605528`. 같은 contentid라도 원천이 다르면 다른 레코드 |
| 장소 | `P-{기준 원천}-{source_id}` | 기준 원천 우선순위 tourapi > foodservice > parking. 무장애·반려동물은 TourAPI 장소에 붙음 |
| 장소–원천 연결 | (place_id, 원천 레코드 키) | 기준(ANCHOR) 또는 같은 contentid(SHARED_CONTENT_ID) |
| 매칭 후보 | 두 원천 레코드 키와 관계 종류의 SHA-1 앞 16자리 | 순서 무관, 결정적 |

| 결과 | 값 |
|---|---|
| 원천 레코드 | 6,667개 |
| 장소 | 6,481곳(TourAPI 330, Foodservice 5,975, 주차장 176) |
| 기준 장소 없는 보조 원천 연결 | 0 |
| 손상 식별자 | 376칸 모두 `x.0` 형식이고 정수부가 원천 식별자와 일치해 복구 가능. 복구 불가 0 |

- 순번·해시·임의값으로 장소 ID를 만들지 않는다. 기존 `PLACE_000001` 형식은 재사용하지 않는다.
- 병합 시 남는 ID는 우선순위가 높은 기준 원천 쪽이고, 사라진 ID는 이력으로 남긴다.
- IRI는 `{BASE}/place/{source}/{source_id}` 형식으로 정했다.

---

## 5. 매칭 상태 모델

동일성 결정(`identity_decision`), 후보 근거(`basis`), 신뢰 등급(`confidence_grade`), 모호성(`ambiguous`), 사람 검토(`review_state`, `reviewer`, `reviewed_at`)를 분리했다.

| 기존 대상 | 건수 | 새 모델 |
|---|---|---|
| contentid 연결 | 141 | SHARED_CONTENT_ID, SAME(식별자 규칙) |
| 휴리스틱 후보(기존 음식점 51곳) | 47 | IDENTITY_CANDIDATE, UNDECIDED. 신뢰 HIGH 40, MEDIUM 7(그중 모호 1) |
| 후보 없음 | 4 | NO_CANDIDATE, UNDECIDED |
| 범위 복구로 추가된 음식점 | 74 | NOT_EVALUATED, UNDECIDED |
| 주차장 근접 | 8,499 | SPATIAL_NEARBY(동일성 아님) |

- 정정(S2-B1): 141은 2026-10-12 구형 후보 파일의 `CONFIRMED` 행 수다(무장애 26, 반려동물 115). 현재 원천 기준 연결은 186이다(무장애 72, 반려동물 114). 구형 141쌍 중 140쌍은 현재 연결에 있고 1쌍(반려동물 2743296)은 군산 범위 밖이다.
- `SAME`은 식별자 규칙이나 검토자·시각이 있는 승인으로만 생긴다.
- 후보 파일과 매핑 파일이 같은 음식점 51곳을 서로 다른 이름으로 불렀지만, 새 모델로 바꾸면 51곳 모두 같은 값이 된다.

---

## 6. 조건 상태 모델

상태 5종: MET, NOT_MET, INDETERMINATE, NO_INFORMATION(조회했으나 정보 없음), NOT_COLLECTED(수집하지 않음).

| 조건 | MET | INDETERMINATE | NO_INFORMATION | NOT_COLLECTED |
|---|---|---|---|---|
| 무장애 28항목(장소×항목) | 0 | 114 | 642 | 180,712 |
| 반려동물 동반 | 4 | 409 | 5,676 | 392 |
| 300m 안 공영주차장 | 0 | 3,913 | 2,384 | 8 |
| 운영시간 | 0 | 176 | 0 | 6,305 |

- NOT_MET은 0건이다. 원천에 "불가"가 명시된 자료가 없다.
- 반려동물 MET 4곳은 "전구역/일부구역 동반가능"이 명시된 곳이다. NO_DATA 110건은 NO_INFORMATION, 조회하지 않은 216곳은 NOT_COLLECTED다.
- Foodservice `PET_OUTIN_YN` Y 9건·N 400건은 모두 INDETERMINATE다.
- 무장애 원문 114칸은 원문을 해석하지 않았으므로 INDETERMINATE다.
- 근접 공영주차장 후보는 좌표계가 확인되지 않아 모두 INDETERMINATE다.
- 필수 조건은 MET만 만족한다.
- 정정(S2-B1): 무장애 NOT_COLLECTED 180,712에는 주차장 4,928칸(176곳×28항목), 반려동물 NOT_COLLECTED 392에는 주차장 176곳이 들어 있었다. v1.0.1에서 주차장을 두 조건의 분모에서 빼서 각각 175,784와 216이 됐다. 9장의 장소×조건 200,735건은 195,631건이 된다.

---

## 7. 지식그래프 관계 모델

- 장소(`jdt:Place`)와 원천 레코드(`jdt:SourceRecord`)를 구분하고 `jdt:hasSourceRecord`로 연결한다.
- 행정구역(`jdt:inAdminArea`), 분류(`jdt:category`), 조건 단언(`jdt:hasCondition`), 공간 관계(`jdt:SpatialRelation`), 매칭 후보(`jdt:MatchCandidate`)를 각각 별도 노드·속성으로 둔다.
- `owl:sameAs`를 원천 레코드 사이에 쓰지 않는다. 승인된 병합은 `jdt:mergedInto` 이력으로 남긴다.
- 세부는 계약 문서 6장에 있다.

---

## 8. 기존 코드 변경사항

| 파일 | 변경 | 회귀 위험 |
|---|---|---|
| `scripts/contract/__init__.py` | 신규 | 없음 |
| `scripts/contract/jdt_contract.py` | 신규. 계약 정의·호환 계층·판정 함수 | 없음(기존 코드가 불러오지 않음) |
| `scripts/contract/check_contract.py` | 신규. 계약 검사 15개와 산출물 6개 | 없음(`logs/s2a_contract/`에만 씀) |
| 기존 정제·매핑·수집 스크립트 | 변경 없음 | — |

생성물 변경: P4를 다시 실행하면서 `logs/wk05_*`와 규칙서·조치 보고서·제출 문서가 갱신됐다. 내용 차이는 실행 시각과 V16의 컴파일 대상 스크립트 수(46개 → 49개, 계약 스크립트 3개 추가)뿐이다.

---

## 9. 테스트와 검증 결과

| 요구 시험 | 검사 | 결과 |
|---|---|---|
| K1~K5 의미 충돌 검사 | C01 | PASS. 구형 컬럼 45개 모두 표준 필드에 대응, 충돌 3종 기록 |
| 표준 필드 자료형·NULL | C02 | PASS. 정제본 5개 위반 0 |
| 지역코드·법정동코드 구분 | C03 / C03L | PASS / LEGACY(정규화 혼용 5,637행) |
| 원천 식별자 손상 검사 | C04 | PASS. 복구 가능 376, 복구 불가 0 |
| 식별자 결정론·고유성 | C05 | PASS |
| 매칭 상태 매핑 | C06 | PASS. 매핑 오류 0, 두 파일 불일치 0 |
| REVIEW·AMBIGUOUS 승인 없는 확정 금지 | C07 / C07L | PASS(합성 시험 4건 포함) / LEGACY(기존 병합 47건) |
| 미확인 조건의 TRUE 승격 금지 | C08 | PASS. 장소×조건 200,735건 위반 0, 합성 시험 14/14 |
| 조건 상태 완전성 | C09 | PASS |
| 동일 입력의 결정론적 결과 | C10, 3회 반복 실행 | PASS. 입력 순서를 섞어도 같고, 산출물 6개 해시 3회 동일 |
| 계약 문서와 코드 일치 | C11 | PASS. 코드 정의 120개 모두 문서에 있음 |
| 기존 계약과의 호환성 | C12 | PASS. 구형 주소·좌표 330행이 표준 필드와 일치 |
| 시간 의미 | C13 | PASS |
| P4 회귀 | `run_all`·`09_validate`·`10_build_reports`·`summary` | 모두 종료코드 0, PASS 20·BLOCKED 5, `data/` 변경 0 |
| 비밀정보 검사 | 커밋 훅, `check_secrets.py --all` | 신규 노출 0 |

작업 중 계약 쪽 오류 2건을 찾아 고쳤다.

- 처음에 `NA`를 NULL 표기로 넣었는데, TourAPI 분류체계의 정상 코드였다. 데이터 의미에 맞게 계약에서 뺐다.
- 검사 결과 문구에 집합 순서가 섞여 실행마다 글자가 달라졌다. 정렬해 결정론을 맞췄다.

---

## 10. S2-B에서 수행할 데이터 마이그레이션

[S2-B 마이그레이션 계획](../planning/s2b_migration_plan_2026-11-02.md)에 순서와 완료 기준을 적었다. 요약은 다음과 같다.

1. 원천 레코드·장소·장소–원천 연결 표 생성
2. 손상 식별자 복구 사본
3. 매칭 후보 표와 검토 기록 양식
4. 조건 단언 표와 공간 관계 표
5. 무장애 정규화의 지역코드 혼용 정리
6. `canonical_places.csv` 대체
7. 구형 K 이름을 쓰는 스크립트 13개 정리

---

## 11. 해결되지 않은 의미적 모호성

| 항목 | 현재 처리 |
|---|---|
| Foodservice `PET_OUTIN_YN`의 공식 의미 | INDETERMINATE |
| 무장애 원문을 충족으로 볼 기준 | INDETERMINATE |
| 반려동물 "일부구역 동반가능"의 필수 조건 만족 여부 | MET + PARTIAL_AREAS(팀 결정 필요) |
| Foodservice `CRET_DTM`의 의미 | RECORD_CREATED(의미 미검증) |
| 주차장 운영시각 전 행 00:00~23:59 | INDETERMINATE |
| Foodservice·주차장 좌표계 | 미확인(BLOCKED B01·B02) |
| 무장애·반려동물 레코드와 TourAPI 레코드의 동일성 규칙 | 같은 contentid → 같은 장소(서비스 간 공유 명세 확인 필요) |
| 관광명소 500건 `K5_category`의 체계 | contenttypeid로 판정(값 일치 근거) |

---

## 12. Git

| 커밋 | 내용 |
|---|---|
| (이 보고서와 함께 커밋) | 계약 모듈·검사 스크립트·계약 문서·마이그레이션 계획·이 보고서·P4 재실행 로그 |

원격 푸시: 하지 않는다. 공개 저장소에 노출된 TourAPI 키의 폐기가 확인되지 않았다(S0 보안 정책).
