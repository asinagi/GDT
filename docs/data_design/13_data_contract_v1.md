# 13 JDT 데이터 계약 v1.0.1

**작성일**: 2026-11-02 (S2-A, v1.0.0)  
**개정일**: 2026-11-03 (S2-B1, v1.0.1) · 2026-11-04 (S2-B2 적용, 계약 모델 변경 없음 → v1.0.1 유지)  
**정의 원본**: `scripts/contract/jdt_contract.py` — 이 문서와 코드가 다르면 코드가 기준이며, `scripts/contract/check_contract.py`의 C11 검사가 불일치를 잡는다.  
**계약 검사**: `py -I -X utf8 scripts/contract/check_contract.py` → `logs/s2a_contract/`  
**계약 산출물**: `py -I -X utf8 scripts/contract/materialize_contract.py` → `data/contract/` (9장)  
**산출물 검사**: `py -I -X utf8 scripts/contract/check_materialization.py` → `logs/s2b1_contract/`  
**공식 데이터 접근**: `scripts/contract/contract_data.py` (10장). 새 코드는 구형 파일을 직접 읽지 않는다  
**범위**: 연결키(K1~K5), 식별자, 매칭 상태, 조건 상태, 지식그래프 관계의 정의. 계획 M1~M7은 S2-B1에서 `data/contract/`에 적용했다. M8~M10은 S2-B2에서 적용했다. M8은 무장애 정규화의 지역코드 혼용을 고쳐 정규화·필터본을 다시 만들었고, 원본·정제·매핑 파일은 바꾸지 않았다.

## 0. 변경 이력

| 버전 | 날짜 | 내용 |
|---|---|---|
| v1.0.0 | 2026-11-02 | 최초 정의(S2-A) |
| v1.0.1 | 2026-11-03 | S2-B1 적용 중 보완. 하위 호환(기존 이름·상태·ID 규칙을 바꾸지 않고 더함) |

v1.0.1에서 더하거나 고친 것

| 항목 | 이유 | 절 |
|---|---|---|
| 조건별 적용 대상(분모) | v1.0.0은 주차장에도 무장애·반려동물 조건을 `NOT_COLLECTED`로 만들어 분모가 부풀었다 | 5.4 |
| 원천별 관측과 장소 판정 분리, 충돌 해소 규칙 | 한 장소에 원천이 여럿일 때 마지막 값으로 덮어쓰지 않기 위해 | 5.2 |
| 요구 수준 `ANY_AREA`·`ALL_AREAS` | 일부구역 동반가능이 전 구역 요구를 만족하지 않게 하기 위해 | 5.5 |
| 매칭 평가 이력 | 평가하지 않은 음식점 74곳을 가상 후보 없이 기록하기 위해 | 4.5 |
| 사람 검토 기록 검증 | 승인 기록 없이는 `SAME`이 생기지 않게 하기 위해 | 4.6 |
| 주차장 ID 등록부 | `parking_id`가 파일 행 순서 번호라 다시 받으면 바뀔 수 있다 | 3.7 |
| 사유 코드 `CONFLICTING_OBSERVATIONS` | 원천끼리 MET·NOT_MET이 엇갈릴 때 | 5.2 |
| 4.4절 건수 정정 | v1.0.0의 contentid 연결 141은 2026-10-12 구형 후보 파일 기준이었다. 현재 원천 기준은 186 | 4.4 |

S2-B2(2026-11-04)에서 더한 것. 식별자·상태·관계 모델과 산출물 의미를 바꾸지 않았으므로 버전은 v1.0.1을 유지한다.

| 항목 | 이유 | 절 |
|---|---|---|
| 정규화 지역코드 열 분리(`source_region_codes`) | 무장애 정규화본의 지역코드 혼용 5,637행 해소(M8) | 2.3 |
| 구형 이름을 쓰는 코드의 분류 A·B·C와 검사 C14 | 새 코드가 구형 연결키 이름을 쓰지 못하게 하기 위해(M10) | 2.4 |
| 구형 장소 마스터 격리, 구형 ID 대응표, 검사 C07L | 미승인 병합 47건이 든 구형 파일을 공식 마스터로 읽지 못하게 하기 위해(M9) | 10.3 |
| 공식 데이터 접근 경로와 읽기 전용 로더 | XML·JSON-LD·RDF·UI가 검증된 표만 읽게 하기 위해 | 10 |

---

## 1. 기존 계약의 충돌

| 번호 | 충돌 | 실제 확인 | 이 계약의 처리 |
|---|---|---|---|
| 1 | 연결키 번호 두 벌 | 정규화·필터 계층 9개 파일과 메타데이터 JSON 8개는 `K1_name`~`K5_category`, 정제 계층은 `k1_`~`k5_` 필드 | 공식 정의(K1 행정구역 … K5 분류)만 쓴다. 구형 이름은 2.4절 대응표로 읽는다 |
| 2 | `K5_category` 한 이름에 세 의미 | 정규화 라벨 6개 파일, Foodservice 전부 `food` 2개 파일, 관광명소 숫자 코드 1개 파일 | 공식 K5는 `k5_skos_concept_id`. 구형 값은 원천 분류(`category_source`)로만 본다 |
| 3 | 구 지역코드와 법정동코드 혼용 | 무장애 정규화본 5,637행이 구 지역코드 칸에 법정동 시도 코드 | 원천 지역코드 필드와 법정동코드 필드를 분리(2.3절). 정규화 수정은 S2-B |
| 4 | 매칭 상태 이름 두 벌 | 후보 파일 `HIGH_CONFIDENCE` 40건 = 매핑 파일 `EXACT_MATCH` 38 + `HIGH_CONFIDENCE_MATCH` 2 | 4장의 새 모델로 통일. 이름이 달라도 같은 모델 값으로 바뀐다(C06) |
| 5 | `EXACT_MATCH`라는 이름 | 이름 완전 일치 + 거리 휴리스틱이며 식별자 일치가 아님 | 동일성 확정으로 쓰지 않는다 |
| 6 | 미승인 병합 | `canonical_places.csv` 47건이 출처 2개로 병합(REVIEW 6, AMBIGUOUS 1 포함) | 새 계약에서는 후보(`UNDECIDED`)로만 옮긴다 |
| 7 | 순번 장소 ID | `canonical_place_id`가 `PLACE_000001` 형식 순번 | 기준 원천 레코드에서 결정적으로 정하는 `place_id`(3.3절) |
| 8 | 손상 식별자 | 후보 파일·재확인 사본의 `right_id` 376칸이 `2568281.0` 형식 | 원천 대조로 복구 가능 판정(3.6절). 파일 수정은 S2-B |
| 9 | 불리언 표기 세 가지 | `routable` Y/N, `acc_*_available` True/False, 반려동물 `pet_allowed` True | 계약 불리언은 Y/N/빈 값. 구형 표기는 `to_bool`로 읽는다 |
| 10 | "정보 없음"과 "불가" 혼동 위험 | `acc_*_available=False`, `pet_data_status=NO_DATA`, Foodservice `PET_OUTIN_YN=N` | 5장의 조건 상태 5종 |

---

## 2. 연결키 K1~K5

### 2.1 공식 정의

| 키 | 의미 | 표준 필드 |
|---|---|---|
| K1 | 행정구역·법정동코드 | `area_code`, `k1_code_level`, `k1_match_status`, `k1_beopjeong_code`, `k1_sigungu_code` |
| K2 | 좌표 및 좌표계 | `lat`, `lng`, `k2_status`, `k2_crs_status`, `routable` |
| K3 | 주소 | `addr`, `addr_norm`, `k3_addr_type`, `k3_official_validation` |
| K4 | 시간 | `k4_*_iso`, `k4_*_status` (의미는 2.5절) |
| K5 | 분류 | `k5_skos_concept_id`, `k5_skos_label_ko`, `k5_parent` |

표준 필드명은 P4 정제 계층(`data/clean/*.csv`)의 이름이다. 기존 파일을 개명하지 않는다.

### 2.2 자료형과 NULL 정책

| 자료형 | 규칙 |
|---|---|
| code10 | 10자리 숫자 문자열. 숫자로 바꾸지 않는다 |
| lat / lng | 십진 도 문자열, 소수 6자리. 위도 33~39, 경도 124~132 |
| 좌표계 | EPSG:4326으로 가정. 근거 수준은 `k2_crs_status` |
| iso8601_local | `YYYY-MM-DD` 또는 `YYYY-MM-DDTHH:MM:SS[.ffffff]`. 시간대를 붙이지 않는다 |
| bool | `Y` / `N`. 빈 값은 모름 |
| concept | `JDT:` + 소문자·밑줄 |
| enum | 아래 표의 값만 |

- CSV의 NULL은 빈 문자열이다. `None`, `nan`, `NaN`, `NULL`, `null`, `N/A`를 값으로 쓰지 않는다.
- `NA`는 NULL 표기로 보지 않는다. TourAPI 분류체계 `lclsSystm1`의 정상 코드(자연)다.
- 열거형: `k1_code_level` = ri·dong·eupmyeon·sigungu·sido·빈 값, `k1_match_status` = EXACT·PARTIAL·AMBIGUOUS·UNMATCHED·MISSING, `k2_status` = ok·missing·out_of_range·parse_error, `k2_crs_status` = declared_wgs84·assumed_wgs84_unverified·빈 값, `k3_addr_type` = road·jibun·admin_only·sigungu_only·unknown·missing, `k3_official_validation` = not_validated·validated·failed, `k4_*_status` = ok·parse_error·missing·no_time_field.

| 표준 필드 | 키 | 자료형 | NULL 정책 |
|---|---|---|---|
| `area_code` | K1 | code10 | 빈 값=코드 미확정 |
| `k1_code_level` | K1 | enum | 빈 값=판정 불가 |
| `k1_match_status` | K1 | enum | 필수 |
| `k1_beopjeong_code` | K1 | code10 | EXACT일 때만 값 |
| `k1_sigungu_code` | K1 | code10 | 빈 값=시군구 미확정 |
| `tourapi_area_code` | K1 원천 | 1~2자리 | 원천 구 지역코드. 법정동코드 아님 |
| `tourapi_sigungu_code` | K1 원천 | 1~2자리 | 원천 구 시군구코드. 법정동코드 아님 |
| `tourapi_ldong_regn_cd` | K1 원천 | 2자리 | 원천 법정동 시도 코드 |
| `tourapi_ldong_signgu_cd` | K1 원천 | 3자리 | 원천 법정동 시군구 코드 |
| `lat` | K2 | lat | 빈 값=좌표 없음(routable=N) |
| `lng` | K2 | lng | 빈 값=좌표 없음(routable=N) |
| `k2_status` | K2 | enum | 필수 |
| `k2_crs_status` | K2 | enum | 빈 값=좌표 없음 |
| `routable` | K2 | bool | 필수 |
| `addr` | K3 | text | 빈 값=주소 없음 |
| `addr_norm` | K3 | text | 빈 값=주소 없음 |
| `k3_addr_type` | K3 | enum | 필수 |
| `k3_official_validation` | K3 | enum | 필수 |
| `k4_*_iso` | K4 | iso8601_local | 빈 값=값 없음 또는 변환 실패 |
| `k4_*_status` | K4 | enum | 필수 |
| `k5_skos_concept_id` | K5 | concept | 필수 |
| `k5_skos_label_ko` | K5 | text | 필수 |
| `k5_parent` | K5 | concept 또는 빈 값 | 빈 값=최상위 |

### 2.3 원천 지역코드와 법정동코드

- `area_code`·`k1_*`는 법정동 코드표에서 확인한 10자리 코드다. 주소로 시군구를 못 찾은 TourAPI 계열 행은 원천 항목의 법정동 시도·시군구 코드로 시군구 수준만 기록한다(정제 R04f, 2026-12-05 기준 1행). 이때 `k1_match_status`는 주소 판정 그대로다.
- `tourapi_area_code`·`tourapi_sigungu_code`는 TourAPI 구 지역코드(군산 37·2)다. 법정동코드가 아니다.
- `tourapi_ldong_regn_cd`·`tourapi_ldong_signgu_cd`는 원천이 준 법정동 앞자리(군산 52·130)다. 10자리 코드가 아니다.
- 정규화 계층(S2-B2부터)의 지역코드 열은 체계별로 나뉜다. 원천 값을 그대로 두고 한쪽이 비어도 다른 체계 값으로 채우지 않는다(`source_region_codes`).

| 정규화 열 | 원천 키 | 체계 |
|---|---|---|
| `area_code` | areacode | TourAPI 구 지역코드(시도). 군산이 속한 전북은 37 |
| `sigungu_code` | sigungucode | TourAPI 구 시군구 코드. 군산은 2 |
| `ldong_regn_cd` | lDongRegnCd | 법정동 시도 코드. 군산이 속한 전북특별자치도는 52 |
| `ldong_signgu_cd` | lDongSignguCd | 법정동 시군구 코드. 군산은 130 |

- S2-B2 전에는 무장애 정규화본이 구 지역코드가 빈 5,637행의 `area_code`·`sigungu_code`에 법정동 코드를 넣었다. 두 체계의 같은 숫자가 다른 지역을 가리킨다(31은 구 체계에서 경기, 법정동 체계에서 울산). 지금은 그 행의 구 지역코드가 빈 값이고 법정동 코드는 새 열에 있다.
- 원천 법정동 시도 코드는 대부분 2자리지만 원천 값을 바꾸지 않는다. 세종은 5자리 36110(61행), 전남광주통합은 12(779행)다.
- 정제 계층은 계속 원천 JSON의 값을 직접 읽는다. 정규화본 값과 같다.

### 2.4 구형 이름 대응표(호환 계층)

| 구형 컬럼 | 실제 값 | 표준 필드 | 공식 키 |
|---|---|---|---|
| `K1_name` | 정규화 장소명(`normalized_name`, 관광명소 파일은 `title`) | `name_norm` | 연결키 아님 |
| `K2_address` | 주소(`address`, 관광명소 파일은 `addr1 + addr2`) | `addr` | K3 |
| `K3_latitude` | 위도(`latitude`, 관광명소 파일은 `mapy`) | `lat` | K2 |
| `K4_longitude` | 경도(`longitude`, 관광명소 파일은 `mapx`) | `lng` | K2 |
| `K5_category` | 파일마다 다름(아래) | `category_source` | K5 원천값 |

| `K5_category` 의미 | 파일 |
|---|---|
| 정규화 영문 라벨(food, tourist_attraction 등) | TourAPI·무장애·주차장 정규화본과 필터본, 반려동물 정규화 JSON |
| 모든 업소가 food(업종 구분 소실) | Foodservice 정규화본·필터본 |
| TourAPI contenttypeid 숫자 코드 | 지역별 관광명소 500건 |

- 구형 컬럼은 정규화·필터 계층 파일에서 지우지 않는다. 새 코드는 구형 이름을 쓰지 않는다. 구형 파일을 읽을 때는 이 대응표로 표준 필드로 바꾼다.
- `K5_category`를 공식 K5로 바꿀 때 문자열을 치환하지 않는다. 원천 분류 코드를 `data/metadata/k5_category_skos_map.csv`의 원천 체계별 행으로 해석한다(`contract_data.k5_concept_map`). Foodservice 정규화본의 food는 업종 구분이 없으므로 `INDUTY_NM`(Foodservice_INDUTY_NM)을 쓴다.

**구형 이름을 쓰는 코드의 분류(S2-B2 M10)**. C14가 이 분류와 실제 코드를 대조한다. 목록 밖 코드에 구형 이름이 나오거나 A 분류 코드에 남아 있으면 FAIL이다.

| 분류 | 뜻 |
|---|---|
| A | 현재 실행되는 코드. 표준 열·계약 함수로 바꿨고 구형 이름이 0개여야 한다 |
| B | 과거 데이터 호환 계층. 구형 열을 만들거나 해석하며 남겨 둔다 |
| C | 실행하지 않는 역사적 코드·생성 문서 문구. 고치지 않고 상태와 실행 금지 여부만 기록한다 |

| 파일 | 분류 | 상태 |
|---|---|---|
| `scripts/accessibility/04_validate_accessibility.py` | A | P4 V16이 실행. 표준 열로 전환(경도 검사에 위도 열을 쓰던 오타도 함께 해소) |
| `scripts/accessibility/03_make_metadata.py` | A | M8 메타데이터 재생성에 실행. 표준 열로 전환, dataset_id·retrieved_at 유지 |
| `scripts/mapping/03_validate_mapping.py` | A | P4 V16이 실행. 음식점 판정을 원천 contenttypeid와 SKOS 매핑표로 |
| `scripts/accessibility/02_normalize_accessibility.py` | B | 정규화본에 구형 호환 열을 쓴다. 내부 집계는 표준 열 |
| `scripts/tourapi/03_normalize.py` | B | 정규화본에 구형 호환 열을 쓴다. 재수집 때만 실행 |
| `scripts/foodservice/02_normalize.py` | B | 정규화본에 구형 호환 열을 쓴다. 재수집 때만 실행 |
| `scripts/tourapi/07_normalize_pet_tour.py` | B | 반려동물 정규화본에 구형 열을 복사한다. 재수집 때만 실행 |
| `scripts/contract/jdt_contract.py` | B | 호환 계층 정의와 이 분류 |
| `scripts/contract/check_contract.py` | B | 구형 열의 실제 의미 감사(C01·C12)와 이 분류 검사(C14) |
| `scripts/mapping/01_map_tourapi_foodservice.py` | C | 구형 매칭 생성기. 실행 금지(가드) |
| `scripts/mapping/02_build_canonical_places.py` | C | 구형 장소 마스터 생성기. 실행 금지(가드) |
| `scripts/tourapi/04_make_catalog.py` | C | 구 메타데이터 생성기. dataset_id·수집일을 실행 날짜로 바꾸므로 고치기 전 실행 금지 |
| `scripts/foodservice/03_make_metadata.py` | C | 같은 이유로 고치기 전 실행 금지 |
| `scripts/tourapi/08_make_pet_metadata.py` | C | 같은 이유로 고치기 전 실행 금지 |
| `scripts/clean/10_build_reports.py` | C | 생성 문서의 설명 문구. 데이터를 읽지 않음 |

### 2.5 K4 시간 속성의 의미

| 의미 | 설명 | 필드 |
|---|---|---|
| `CONTENT_CREATED` | 원천 콘텐츠 등록 시각 | TourAPI·무장애 `k4_created_iso` |
| `CONTENT_MODIFIED` | 원천 콘텐츠 수정 시각. 영업시간이 아니다 | TourAPI·무장애 `k4_modified_iso` |
| `LICENSE_DATE` | 인허가일 | Foodservice `k4_license_date_iso` |
| `RECORD_CREATED` | 원천 레코드 생성 시각(의미 미검증) | Foodservice `k4_created_iso` |
| `BATCH_UPDATED` | 일괄 갱신 시각. 업소별 최신성이 아니다 | Foodservice `k4_last_updated_iso` |
| `DATA_REFERENCE_DATE` | 데이터 기준일 | 주차장 `k4_data_ref_date_iso` |
| `OPERATING_HOURS` | 운영시간 | 주차장 `weekday_open`~`holiday_close`만 |

---

## 3. 식별자 모델

### 3.1 개념

| 개념 | 정의 | 키 |
|---|---|---|
| SOURCE RECORD | 원천 시스템의 개별 레코드 | `source_record_key` = `원천코드:source_id` |
| PLACE | 여러 원천 레코드가 가리킬 수 있는 실제 장소 | `place_id` |
| PLACE SOURCE LINK | 장소와 원천 레코드의 연결 | (`place_id`, `source_record_key`) |
| MATCH CANDIDATE | 동일성이 확정되지 않은 두 원천 레코드의 후보 관계 | `candidate_id` |

### 3.2 원천 코드와 원천 식별자

| 원천 코드 | 데이터셋 | source_id 형식 |
|---|---|---|
| `tourapi` | TOURAPI-KR-20261006 | 숫자 문자열(contentid) |
| `accessibility` | ACCESSIBILITY-KR-20261007 | 숫자 문자열(contentid) |
| `pettour` | TOURAPI-GUNSAN-PET-20261006 | 숫자 문자열(contentid) |
| `foodservice` | FOODSERVICE-KR-20261006 | 16자리 숫자 문자열(BSN_LCNS_LEDG_NO) |
| `parking` | PARKING-GUNSAN-20260417 | `PARK-0001` 형식(parking_id). 정규화 파일의 행 순서로 붙은 번호라 v1.0.1부터 주차장 ID 등록부(3.7절)로 고정한다. 주차장관리번호는 4개 번호가 8행에 겹쳐 단독 식별자로 쓰지 않는다 |

- 식별자는 문자열이다. NFC 정리와 앞뒤 공백 제거만 하고 숫자로 바꾸지 않는다.
- 같은 contentid라도 원천(서비스)이 다르면 다른 원천 레코드다. `tourapi:2605528`, `accessibility:2605528`, `pettour:2605528`은 세 레코드다.

### 3.3 장소 ID

- `place_id` = `P-{기준 원천 코드}-{source_id}`. 예: `P-tourapi-2605528`, `P-foodservice-2008001002180781`, `P-parking-PARK-0001`.
- 기준 원천 우선순위: `tourapi` > `foodservice` > `parking`. `accessibility`·`pettour`는 같은 contentid의 TourAPI 장소에 붙는 보조 원천이라 기준이 되지 않는다.
- 순번·해시·임의값을 쓰지 않는다. 같은 원천 레코드는 언제 다시 실행해도 같은 `place_id`가 된다.
- 기존 `canonical_place_id`(`PLACE_000001` 형식)는 재사용하지 않는다. S2-B에서 호환 열로만 남긴다.

### 3.4 생명주기와 병합·분리

| 장소 상태 | 의미 |
|---|---|
| `ACTIVE` | 사용 중 |
| `MERGED` | 승인된 병합으로 다른 장소에 합쳐짐. ID는 지우지 않고 `jdt:mergedInto`로 남은 장소를 가리킨다 |
| `SPLIT` | 잘못된 병합을 되돌림. 떨어져 나간 원천 레코드는 자기 기준 원천의 ID를 다시 쓴다 |
| `RETIRED` | 원천에서 사라짐. ID는 재사용하지 않는다 |

- 병합에서 남는 ID는 기준 원천 우선순위가 높은 쪽이다(`surviving_place_id`).
- 원천 레코드 상태: `PRESENT`, `WITHDRAWN_AT_SOURCE`, `OUT_OF_SCOPE`(예: 군산 범위 밖으로 판정된 레코드). `OUT_OF_SCOPE` 레코드는 활성 장소에 연결하지 않고 제외 근거와 함께 따로 보존한다(`source_records_out_of_scope.csv`).

### 3.5 IRI

| 대상 | IRI 형식 |
|---|---|
| 장소 | `{BASE}/place/{source}/{source_id}` |
| 원천 레코드 | `{BASE}/source/{source}/{source_id}` |
| 행정구역 | `{BASE}/admin/{code10}` |
| 분류 개념 | `{BASE}/concept/{concept_name}` |
| 조건 단언 | `{BASE}/place/{source}/{source_id}/condition/{condition}` |
| 매칭 후보 | `{BASE}/candidate/{candidate_id}` |
| 공간 관계 | `{BASE}/relation/{relation_id}` |

- 경로 조각은 퍼센트 인코딩한다. `{BASE}`는 배포 도메인이 정해지면 한 곳에서 바꾼다.
- `candidate_id`·`relation_id`는 두 원천 레코드 키와 관계 종류의 SHA-1 앞 16자리다(순서 무관).

### 3.6 손상 식별자

| 판정 | 의미 | 처리 |
|---|---|---|
| `OK` | 형식 정상 | — |
| `FLOAT_SUFFIX_REPAIRABLE` | `2568281.0`처럼 `.0`이 붙었고 정수부가 원천 식별자 집합에 있음 | 정수부로 복구 제안 |
| `FLOAT_SUFFIX_UNRESOLVED` | `.0`이 붙었는데 정수부가 원천에 없음 | 사람 확인 |
| `SCIENTIFIC_NOTATION` | 지수 표기 | 자릿수 손실 가능, 자동 복구 금지 |
| `WHITESPACE` | 앞뒤 공백 | 공백 제거 |
| `PATTERN_MISMATCH` | 원천 형식과 다름 | 사람 확인 |
| `EMPTY` | 빈 값 | NO_MATCH 행이면 정상 |

- 복구는 정수부가 원천 식별자 집합에 정확히 있을 때만 한다. 원본 파일은 고치지 않고 사본(`data/contract/repaired/`)에 쓰며, 칸마다 원래 값·복구 값·판정·근거를 `id_repair_log.csv`에 남긴다.

### 3.7 주차장 ID 등록부 (v1.0.1)

정규화 파일의 `parking_id`는 행 순서 번호다. 같은 원천을 다시 받아 순서가 바뀌거나 행이 끼면 번호가 밀린다. 그래서 현재 번호를 자연키에 고정한 등록부 `data/contract/parking_id_registry.csv`를 둔다. 주차장의 원천 레코드 키와 장소 ID는 등록부 ID를 쓴다.

| 필드 | 의미 |
|---|---|
| `parking_id` | 등록 ID. 한 번 준 번호는 바꾸거나 재사용하지 않는다 |
| `source_natural_id` | 주차장관리번호 |
| `name_key` | 이름 비교 키(NFC, 공백 제거, 소문자) |
| `address_key` | 주소 비교 키(같은 정리) |
| `name` | 등록 때의 이름 |
| `address` | 등록 때의 주소 |
| `registry_status` | `ACTIVE`, `RETIRED` |
| `registered_from` | 등록 근거 파일 |
| `registration_rule` | 등록 방법(최초 고정 또는 새 행) |

새로 받은 행을 등록 ID에 대응시키는 규칙(`resolve_parking_ids`). 행 순서와 무관하다.

| 순서 | 규칙 | 조건 |
|---|---|---|
| 1 | `PRIMARY_NUMBER_NAME` | 관리번호+이름 키가 등록부에서 하나 |
| 2 | `FALLBACK_UNIQUE_NUMBER` | 관리번호가 등록부와 입력 양쪽에서 하나(이름이 바뀐 경우) |
| 3 | `FALLBACK_NUMBER_ADDRESS` | 관리번호+주소 키가 등록부에서 하나 |

| 결과 | 의미 | 처리 |
|---|---|---|
| `MATCHED` | 등록 ID에 대응 | 그 ID를 쓴다 |
| `NEW` | 관리번호가 등록부에 없음 | `--register-new-parking`으로 등록할 때만 다음 번호(현재 `PARK-0177`부터)를 준다 |
| `AMBIGUOUS` | 관리번호는 있으나 하나로 정해지지 않거나, 두 입력 행이 같은 ID를 가리킴 | 사람이 확인할 때까지 산출물 생성을 멈춘다 |

- 등록부에 대응하지 않는 행이 있으면 산출물을 만들지 않는다. 번호를 조용히 다시 매기지 않는다.
- 새 번호는 등록부 최댓값 다음부터 쓰며 `RETIRED` 번호도 재사용하지 않는다. 새 행끼리는 자연키 순서로 번호를 매겨 입력 순서와 무관하다.
- 원천에서 사라진 주차장의 ID는 등록부에 남는다. `RETIRED` 전환은 사람이 근거와 함께 한다.

---

## 4. 매칭 상태 모델

### 4.1 필드

| 필드 | 값 |
|---|---|
| relation_kind | `SHARED_CONTENT_ID`, `IDENTITY_CANDIDATE`, `NO_CANDIDATE`, `SPATIAL_NEARBY` |
| basis | `ID_EXACT`, `NAME_DISTANCE_HEURISTIC`, `NAME_PROXIMITY_HEURISTIC`, `DISTANCE_ONLY`, `NONE` |
| confidence_grade | `HIGH`, `MEDIUM`, `LOW`, `NONE` (원래 점수는 `legacy_confidence`로 보존) |
| ambiguous | Y/N (복수 후보) |
| identity_decision | `SAME`, `DIFFERENT`, `UNDECIDED` |
| decision_source | `ID_RULE`, `HUMAN_REVIEW`, `NONE` |
| review_state | `NOT_REVIEWED`, `APPROVED`, `REJECTED`, `ON_HOLD` |
| reviewer, reviewed_at | 사람 검토 기록 |
| evidence, match_method | 근거와 방법(원문 보존) |
| legacy_status | 구형 상태 이름 |

- `SHARED_CONTENT_ID`: 같은 원천 체계의 같은 식별자를 쓰는 원천 레코드 연결.
- `IDENTITY_CANDIDATE`: 서로 다른 원천 레코드가 같은 장소일 수 있다는 후보.
- `NO_CANDIDATE`: 기준을 넘는 후보가 없음. 다르다는 판정이 아니다.
- `SPATIAL_NEARBY`: 공간 근접 관계. 동일성과 무관하다.

### 4.2 확정 규칙

- `SAME`은 둘 중 하나일 때만 허용한다. 식별자 규칙(`ID_RULE` + `ID_EXACT` + `SHARED_CONTENT_ID`), 또는 사람 승인(`HUMAN_REVIEW` + `APPROVED` + 검토자 + 검토 시각).
- REVIEW·AMBIGUOUS·휴리스틱 출신은 승인 전까지 `UNDECIDED`다. 장소에 병합하지 않는다.
- `DIFFERENT`는 사람 거절(`REJECTED`)로만 생긴다.

### 4.3 구형 상태 변환표

| 구형 상태 | relation_kind | basis | confidence_grade | ambiguous | identity_decision | decision_source |
|---|---|---|---|---|---|---|
| `CONFIRMED` | SHARED_CONTENT_ID | ID_EXACT | HIGH | N | SAME | ID_RULE |
| `HIGH_CONFIDENCE` | IDENTITY_CANDIDATE | NAME_DISTANCE_HEURISTIC | HIGH | N | UNDECIDED | NONE |
| `EXACT_MATCH` | IDENTITY_CANDIDATE | NAME_DISTANCE_HEURISTIC | HIGH | N | UNDECIDED | NONE |
| `HIGH_CONFIDENCE_MATCH` | IDENTITY_CANDIDATE | NAME_DISTANCE_HEURISTIC | HIGH | N | UNDECIDED | NONE |
| `REVIEW` | IDENTITY_CANDIDATE | NAME_DISTANCE_HEURISTIC | MEDIUM | N | UNDECIDED | NONE |
| `AMBIGUOUS` | IDENTITY_CANDIDATE | NAME_DISTANCE_HEURISTIC | MEDIUM | Y | UNDECIDED | NONE |
| `NO_MATCH` | NO_CANDIDATE | NONE | NONE | N | UNDECIDED | NONE |
| `CANDIDATE` | SPATIAL_NEARBY | DISTANCE_ONLY | NONE | N | UNDECIDED | NONE |

- 음역 근접(`proximity_latin_name`) 방법은 basis를 `NAME_PROXIMITY_HEURISTIC`으로 둔다.
- 모든 행은 review_state `NOT_REVIEWED`로 시작한다.

### 4.4 적용 범위

| 대상 | 건수 | 새 모델 |
|---|---|---|
| contentid 연결(현재 원천 기준: 무장애 72, 반려동물 114) | 186 | SHARED_CONTENT_ID / SAME / ID_RULE |
| 휴리스틱 후보(군산 기존 음식점 51곳) | 51 | IDENTITY_CANDIDATE 47(HIGH 40, MEDIUM 6, 모호 1) + NO_CANDIDATE 4 |
| 범위 복구로 추가된 TourAPI 음식점 | 74 | 후보 없음, 평가 상태 `NOT_EVALUATED` |
| 주차장 근접 후보 | 8,499 | SPATIAL_NEARBY |

- 정정(v1.0.1): v1.0.0의 "contentid 연결 141(무장애 26, 반려동물 115)"은 2026-10-12에 만든 구형 후보 파일(`docs/data_audit/place_match_candidates.csv`)의 `CONFIRMED` 행 수다. 군산 범위를 복구하기 전 기록이라 최신 전체 연결이 아니다.
- 현재 원천(정제본) 기준 연결은 186이다. 무장애 72건과 반려동물 114건이 모두 같은 contentid의 TourAPI 장소에 붙고, 두 원천이 함께 붙은 TourAPI 장소는 26곳이다.
- 구형 141쌍 중 140쌍은 현재 연결에 그대로 있다. 나머지 1쌍(반려동물 2743296)은 TourAPI 쪽이 군산 범위 밖으로 판정돼 범위 밖 레코드로 분리했다.

### 4.5 매칭 평가 이력 (v1.0.1)

후보가 없다는 사실과 평가하지 않았다는 사실을 구분한다. 평가 이력은 `match_evaluations.csv`, 후보는 `match_candidates.csv`에 둔다.

| 평가 상태 | 결과 | 의미 |
|---|---|---|
| `EVALUATED` | `CANDIDATE_FOUND` | 휴리스틱을 실행했고 후보 하나를 기록함. 후보는 `UNDECIDED`로 시작 |
| `EVALUATED` | `NO_CANDIDATE` | 실행했으나 기준을 넘는 후보 없음. 다르다는 판정이 아님 |
| `NOT_EVALUATED` | 빈 값 | 실행하지 않음. 가상 후보를 만들지 않는다 |

- `evaluation_id`는 대상 원천 레코드 키와 상대 원천의 SHA-1 앞 16자리다.
- 평가 이력에는 방법, 구형 상태, 근거 파일, 기록 날짜를 남긴다. 구형 상태 이름 `EXACT_MATCH`는 식별자 일치가 아니므로 후보 행에 설명(`legacy_status_note`)을 붙인다.

### 4.6 사람 검토 기록 (v1.0.1)

`match_reviews.csv`는 사람만 쓴다. 지금은 빈 양식이다.

| 필드 | 규칙 |
|---|---|
| `review_id` | 검토 기록 ID. 비어 있거나 겹치면 거부 |
| `candidate_id` | `match_candidates.csv`에 있는 후보 |
| `left_record` | 후보의 왼쪽 원천 레코드 키와 같아야 함 |
| `right_record` | 후보의 오른쪽 원천 레코드 키와 같아야 함 |
| `decision` | `APPROVED`, `REJECTED`, `ON_HOLD` |
| `reviewer` | 사람 이름. auto·system·script·claude 같은 자동 주체는 거부 |
| `reviewed_at` | ISO 날짜·시각 |
| `rationale` | 판단 근거(5자 이상) |
| `contract_version` | 검토 당시 계약 버전. 현재 버전과 같아야 함 |

- 결정의 효과: `APPROVED` → `SAME`, `REJECTED` → `DIFFERENT`, `ON_HOLD` → `UNDECIDED`. 후보마다 검증을 통과한 가장 늦은 기록 하나만 적용한다(`apply_reviews`).
- 검증을 통과하지 못한 기록이 하나라도 있으면 적용을 멈춘다(`validate_review`, `apply_reviews`). 승인 기록이 없으면 후보는 `UNDECIDED`로 남고 장소를 합치지 않는다.

---

## 5. 조건 상태 모델

### 5.1 상태

| 상태 | 의미 | 필수 조건 만족 |
|---|---|---|
| `MET` | 조건 충족이 원천에 명시적으로 있음 | 예 |
| `NOT_MET` | 조건 미충족이 원천에 명시적으로 있음 | 아니오 |
| `INDETERMINATE` | 자료는 있으나 충족 여부를 판정할 수 없음 | 아니오 |
| `NO_INFORMATION` | 조회·대조는 했으나 해당 정보가 없음(미확인) | 아니오 |
| `NOT_COLLECTED` | 상세 자료를 수집하지 않았거나 이 장소에 대한 원천이 없음(미수집) | 아니오 |

### 5.2 저장 모델: 원천별 관측과 장소 판정 (v1.0.1)

상태와 근거를 따로 저장하고, 불리언 하나로 줄이지 않는다. v1.0.1부터 두 층으로 나눈다.

| 층 | 파일 | 한 행 | 필드 |
|---|---|---|---|
| 관측 | `condition_observations.csv` | 원천 레코드 하나가 한 장소·조건에 대해 말한 것 | `observation_id`, `place_id`, condition, `source_record_key`, source_field, raw_value, status, reason, qualifier |
| 판정 | `condition_assertions.csv` | 적용 대상 장소 하나의 조건 하나 | `place_id`, condition, status, reason, qualifier, conflict, resolution_rule, observation_count, observation_ids |

- 관측은 지우거나 덮어쓰지 않는다. 판정은 관측을 모은 결과이며 근거 관측 ID를 모두 남긴다.
- `observation_id`는 장소·조건·원천 레코드 키의 SHA-1 앞 16자리다.
- 판정은 관측 순서와 무관하다(`resolve_condition`). 마지막 값이 이기는 방식을 쓰지 않는다.

| 해소 규칙 | 조건 | 판정 |
|---|---|---|
| `NO_OBSERVATION` | 관측 없음 | `NOT_COLLECTED`. 사유는 조건·장소 유형별로 정해 둔 코드 |
| `SINGLE_OBSERVATION` | 관측 하나 | 그 관측 |
| `AGREEING_OBSERVATIONS` | 여러 관측이 같은 결정 상태(MET 또는 NOT_MET) | 그 상태 |
| `MOST_RESTRICTIVE_QUALIFIER` | 같은 결정 상태인데 qualifier가 다름 | 가장 제한적인 qualifier(`PARTIAL_AREAS`가 `ALL_AREAS`보다 제한적) |
| `CONFLICT_MET_VS_NOT_MET` | MET과 NOT_MET이 함께 있음 | `INDETERMINATE`, 사유 `CONFLICTING_OBSERVATIONS` |
| `MOST_INFORMATIVE_NON_DECISIVE` | 결정 상태가 없음 | `INDETERMINATE` > `NO_INFORMATION` > `NOT_COLLECTED` 순 |

| 충돌 종류 | 의미 |
|---|---|
| `NONE` | 충돌 없음 |
| `STATUS` | MET과 NOT_MET이 엇갈림. 어느 쪽도 채택하지 않는다 |
| `QUALIFIER` | 같은 상태에서 범위 한정어가 다름 |

- 현재 데이터에서는 한 장소·조건에 관측이 둘 이상인 경우가 없다(관측 0개 181,053건, 1개 14,578건). 규칙은 S1-B 상세 수집과 S2-B2 병합 뒤를 위해 정해 둔다.

### 5.3 조건 종류와 판정 규칙

| 조건 | 원천 값 | 상태 | 사유 코드 |
|---|---|---|---|
| ACCESSIBILITY.<항목> (28개) | 상세 받음 + 원문 있음(`acc_*_available=True`) | INDETERMINATE | `ACC_TEXT_PRESENT` |
| | 상세 받음 + 원문 없음(`False`) | NO_INFORMATION | `ACC_FIELD_EMPTY_AFTER_FETCH` |
| | 상세 안 받음 | NOT_COLLECTED | `ACC_DETAIL_NOT_COLLECTED` |
| | 무장애 원천 목록에 없음(관광지 일부·음식점) | NOT_COLLECTED | `ACC_NOT_IN_SOURCE` |
| PET_ACCOMPANY (TourAPI) | AVAILABLE + "전구역/일부구역 동반가능" | MET (qualifier ALL_AREAS / PARTIAL_AREAS) | `PET_EXPLICIT_ALLOWED` |
| | AVAILABLE + "동반불가" | NOT_MET | `PET_EXPLICIT_NOT_ALLOWED` |
| | AVAILABLE + 분류되지 않는 문구 | INDETERMINATE | `PET_TEXT_UNCLASSIFIED` |
| | NO_DATA | NO_INFORMATION | `PET_NO_DATA` |
| | 조회 안 함 | NOT_COLLECTED | `PET_NOT_QUERIED` |
| PET_ACCOMPANY (Foodservice) | PET_OUTIN_YN Y 또는 N | INDETERMINATE | `PET_SOURCE_MEANING_UNVERIFIED` |
| | 값 없음 | NO_INFORMATION | `PET_FIELD_EMPTY` |
| PET_ACCOMPANY (주차장) | v1.0.1부터 적용 대상 아님(5.4절) | 판정 없음 | `PET_NO_SOURCE`는 v1.0.0 기록 호환용으로만 남김 |
| PUBLIC_PARKING_WITHIN_300M | 후보 있음, 양쪽 좌표계 선언 확인 | MET(전용 주차장 아님) | `PARKING_CANDIDATE_CRS_DECLARED` |
| | 후보 있음, 좌표계 미확인 | INDETERMINATE | `PARKING_CANDIDATE_CRS_UNVERIFIED` |
| | 후보 없음 | NO_INFORMATION | `PARKING_NO_CANDIDATE` |
| | 좌표 없음 | NOT_COLLECTED | `PARKING_NOT_ROUTABLE` |
| OPERATING_HOURS | 관광지·음식점 | NOT_COLLECTED | `HOURS_NO_SOURCE_FIELD` |
| | 주차장(전 행 00:00~23:59) | INDETERMINATE | `HOURS_SOURCE_UNIFORM_UNVERIFIED` |

- `acc_*_available=True`는 원문이 있다는 뜻일 뿐 편의시설 존재가 아니다. 원문 해석 규칙과 사람 검토가 생기기 전까지 MET로 올리지 않는다.
- `pet_data_status=NO_DATA`는 동반 불가가 아니다.
- Foodservice `PET_OUTIN_YN=N`은 공식 의미를 확인하기 전까지 NOT_MET이 아니다. Y도 MET이 아니다.
- 근접 공영주차장은 전용 주차장이 아니다. 현재 모든 주차장 좌표계가 미확인이라 근접 후보는 INDETERMINATE다.
- 콘텐츠 수정 시각(`k4_modified_iso`)은 운영시간이 아니다.
- 필수 조건은 `MET`만 만족한다(`satisfies_required`). 선호 조건은 MET을 앞에 두고 나머지를 상태와 함께 보여준다.

### 5.4 조건별 적용 대상 (v1.0.1)

조건마다 판정할 장소 유형을 정한다. 적용 대상이 아닌 장소에는 판정 행을 만들지 않는다. `NOT_MET`이나 `NOT_COLLECTED`로 채우지 않는다. 분모는 적용 대상 장소 수다.

| 조건 | 적용 대상 | 제외 | 제외 이유 | 현재 분모 |
|---|---|---|---|---|
| `ACCESSIBILITY` (28항목 각각) | `tourapi`, `foodservice` | `parking` | 주차장은 방문 목적지가 아니다. 장애인 주차구역은 주차장 속성이다 | 6,305 |
| `PET_ACCOMPANY` | `tourapi`, `foodservice` | `parking` | 반려동물 동반은 방문 목적지의 조건이다 | 6,305 |
| `PUBLIC_PARKING_WITHIN_300M` | `tourapi`, `foodservice` | `parking` | 주차장 자신에게 근접 주차장 조건을 적용하지 않는다 | 6,305 |
| `OPERATING_HOURS` | `tourapi`, `foodservice`, `parking` | 없음 | | 6,481 |

- 분모 6,305 = 관광지 330 + 음식점 5,975. 제외는 주차장 176곳이다.
- 조건마다 상태별 건수의 합이 분모와 같아야 한다. `condition_coverage.csv`에 조건별 적용 대상·제외·상태 합계를 남긴다.
- 적용 대상인데 관측이 없으면 정해 둔 사유로 `NOT_COLLECTED`가 된다. 관측도 사유도 없는 조합은 오류로 멈춘다.

### 5.5 요구 수준 (v1.0.1)

반려동물 조건은 범위 한정어(qualifier)가 있어 요구 수준을 함께 지정해야 판정한다(`satisfies_requirement`). 지정하지 않으면 오류다.

| 요구 수준 | 만족하는 판정 |
|---|---|
| `ANY_AREA` | `MET` + `ALL_AREAS` 또는 `MET` + `PARTIAL_AREAS` |
| `ALL_AREAS` | `MET` + `ALL_AREAS`만 |

- 일부구역 동반가능(`PARTIAL_AREAS`)은 전 구역 요구를 만족하지 않는다.
- 현재 반려동물 `MET` 4곳 중 `ALL_AREAS` 1곳, `PARTIAL_AREAS` 3곳이다.

---

## 6. 지식그래프 관계 모델

RDF는 이번 단계에서 만들지 않는다. 아래는 S5에서 변환할 때 따를 계약이다.

| 클래스 | 의미 |
|---|---|
| `jdt:Place` | 실제 장소. IRI는 기준 원천 레코드에서 정한다 |
| `jdt:SourceRecord` | 원천 레코드. 장소와 구분한다 |
| `jdt:AdminArea` | 법정동(시군구·읍면동·리). IRI는 10자리 코드 |
| `skos:Concept` | K5 분류 개념 |
| `jdt:ConditionAssertion` | 장소의 조건 상태 단언(상태·사유·근거 원천 레코드) |
| `jdt:MatchCandidate` | 동일성 후보(확정 아님). 상태·근거·검토 이력 |
| `jdt:SpatialRelation` | 공간 관계(근접 공영주차장 등). 동일성 아님 |

| 속성 | 정의역 → 치역 | 의미 |
|---|---|---|
| `jdt:hasSourceRecord` | Place → SourceRecord | 장소–원천 레코드 연결 |
| `prov:wasDerivedFrom` | 모든 단언 → SourceRecord | 값·단언의 출처 |
| `jdt:inAdminArea` | Place → AdminArea | 장소–행정구역. 수준은 jdt:adminLevel |
| `jdt:category` | Place → skos:Concept | 장소–분류 |
| `jdt:hasCondition` | Place → ConditionAssertion | 장소–조건 |
| `jdt:candidateLeft` | MatchCandidate → SourceRecord | 후보의 한쪽 |
| `jdt:candidateRight` | MatchCandidate → SourceRecord | 후보의 다른 쪽 |
| `jdt:relationSubject` | SpatialRelation → Place | 공간 관계의 기준 장소 |
| `jdt:relationObject` | SpatialRelation → Place | 공간 관계의 대상(주차장 장소) |
| `jdt:mergedInto` | Place → Place | 승인된 병합의 이력 |

- `owl:sameAs`는 원천 레코드 사이에 쓰지 않는다. 같은 장소는 같은 `jdt:Place`에 `jdt:hasSourceRecord`로 묶는다.
- 휴리스틱 후보는 `jdt:MatchCandidate` 노드로만 표현한다. 승인 전에는 장소를 합치지 않는다.
- 주차장 근접은 `jdt:SpatialRelation`이다. 동일성·소유 관계로 표현하지 않는다.
- 조건은 `jdt:ConditionAssertion`으로 상태와 근거를 함께 둔다. v1.0.1부터 판정 층(`condition_assertions.csv`)에서 만들고, 근거 관측의 원천 레코드를 `prov:wasDerivedFrom`으로 가리킨다. 적용 대상이 아닌 장소에는 만들지 않는다.

---

## 7. 검사

### 7.1 계약 검사

`scripts/contract/check_contract.py`가 다음을 검사한다. 결과는 PASS·FAIL·LEGACY다. LEGACY는 기존 산출물의 계약 위반을 숨기지 않고 기록하는 것이었다. S2-B2에서 C03L·C07L의 원인을 고쳤고, 두 검사는 이제 완료 기준을 직접 검사해 PASS·FAIL을 낸다. 구형 파일의 과거 위반 건수는 C07L 결과에 따로 적는다.

| 검사 | 내용 |
|---|---|
| C01 | 구형 K 컬럼의 실제 의미를 파일마다 확인하고 대응표로 해석되는지 |
| C02 | 정제본 표준 필드의 자료형·열거형·NULL 문자열, 구형 불리언 해석 |
| C03 | 정제본의 구 지역코드 칸에 법정동 코드가 섞이지 않았는지 |
| C03L | 정규화 계층의 지역코드 체계 분리: 체계별 열이 원천 값 그대로인지, 혼용 0, 군산 필터본 일치, 정규화 스크립트가 계약 함수를 쓰는지(S2-B2부터 PASS·FAIL) |
| C04 | 식별자 손상 판정과 원천 대조 복구 제안 |
| C05 | 원천 레코드 키·장소 ID의 고유성, 입력 순서와 무관한 결정성, IRI 안전성 |
| C06 | 구형 매칭 상태 전부 변환, 두 파일의 같은 쌍이 같은 모델 값으로 바뀌는지 |
| C07 | 승인 없는 확정 금지(실데이터 + 합성 시험) |
| C07L | 공식 장소 마스터의 미승인 병합 0, 구형 파일을 참조하는 코드가 등록된 역할 안에만 있는지, 구형 ID 대응표. 구형 파일의 과거 위반은 별도 보고(S2-B2부터 PASS·FAIL) |
| C08 | 미확인 조건의 MET·NOT_MET 승격 금지(실데이터 + 합성 시험) |
| C09 | 적용 대상 장소마다 조건 상태가 하나씩, 적용 대상이 아닌 장소에는 판정 없음, 근거 원천 레코드 기록 |
| C10 | 입력 순서를 섞어 다시 계산해도 같은 결과 |
| C11 | 이 문서가 코드의 정의를 모두 담는지, 변경 이력의 모든 버전 표기 |
| C12 | 구형 컬럼 → 표준 필드 호환 계층 |
| C13 | 정제본의 시간 필드 의미 등록, 콘텐츠 시각을 운영시간으로 쓰지 않음 |
| C14 | 구형 K 이름을 쓰는 코드가 분류 목록과 맞는지, 현재 실행 코드(A)에 구형 이름이 남지 않았는지(S2-B2) |

### 7.2 계약 산출물 검사 (v1.0.1)

`scripts/contract/check_materialization.py`가 `data/contract/`를 검사한다. 결과는 PASS·FAIL이며 FAIL이 있으면 종료코드 1이다.

| 검사 | 내용 |
|---|---|
| M01 | 원천 레코드 6,667건: 원천별 건수, 정제본 행·값·행 해시 대조, 식별자 형식, 범위 밖 레코드 분리와 근거 |
| M02 | 장소 6,481곳: ID 규칙, 장소마다 기준 원천 하나, 기준 레코드 값과 일치 |
| M03 | 정확 ID 연결: 정제본 contentid를 직접 조인한 결과와 공유 contentid 연결이 같은지, 구형 141쌍과 구분 |
| M04 | 승인 없는 병합 0, 평가 이력과 후보의 대응, 검토 양식, 검토 검증 합성 시험 |
| M05 | 조건별 적용 대상·제외·상태 합계, 적용 대상이 아닌 장소에 판정 없음 |
| M06 | 주차장 등록부: 기존 ID 재발급 0, 순서 섞기·재번호·행 추가·행 삭제 시험 |
| M07 | 공간 관계: 건수, 참조, 300m 이내, 순위, 좌표로 다시 잰 거리 |
| M08 | 관측·판정·연결·후보·평가·복구·공간 관계의 근거 누락 0 |
| M09 | 장소·원천 레코드·관측·평가·후보 사이 참조 위반 0 |
| M10 | 같은 입력으로 다시 만들면 파일과 매니페스트가 바이트 단위로 같음 |
| M11 | 입력 행 순서를 섞어 다시 만들어도 같음 |
| M12 | 원본·정규화·필터·정제·검토·매핑·P4 로그 변경 0, 매니페스트 입력 해시 일치 |
| M13 | 계약 검사(7.1절) FAIL 0 |
| M14 | 산출물에 로컬 `.env` 값과 키 형태 문자열 없음 |
| M15 | 승격 금지, 요구 수준, 충돌 해소의 순서 무관성 |
| M16 | 관측→판정 경로와 장소별 직접 유도(`check_contract`)의 판정이 같음 |
| M17 | 구형 장소 ID 대응표: 구형 ID 51개 모두 대응, 구형 병합은 두 장소와 UNDECIDED 후보, 공식 장소 ID로 구형 ID 재사용 0(S2-B2) |
| M18 | 공식 데이터 접근 로더: 검사 후 읽기, 문자열 유지, 파일 순서, 망가뜨린 사본 5종 거부, K5 원천 코드표 해석(S2-B2) |

---

## 8. 해결되지 않은 의미적 모호성

| 항목 | 모호한 점 | 현재 처리 | 해소에 필요한 것 |
|---|---|---|---|
| Foodservice `PET_OUTIN_YN` | Y·N의 공식 정의 | INDETERMINATE | 식품안전나라 I1200 명세 |
| 무장애 원문 | "있음" 문구를 충족으로 볼 기준 | INDETERMINATE | 원문 분류 규칙과 사람 검토 |
| 반려동물 "일부구역 동반가능" | 필수 조건 만족으로 볼지 | MET + PARTIAL_AREAS. 요구 수준 `ANY_AREA`에서만 만족(v1.0.1) | 화면에서 구분 표시, 팀이 기본 요구 수준 결정 |
| `RECORD_CREATED` | Foodservice `CRET_DTM`의 의미 | 의미 미검증 표기 | 원천 명세 |
| 주차장 운영시각 | 전 행 00:00~23:59가 실제 값인지 자리값인지 | INDETERMINATE | 원천 확인 |
| 좌표계 | Foodservice·주차장 WGS84 여부 | assumed_wgs84_unverified | 원천 명세(BLOCKED B01·B02) |
| 동반 contentid의 동일성 | 무장애·반려동물 레코드를 같은 장소로 보는 규칙 | 같은 contentid → 같은 장소(ID_RULE) | 한국관광공사 서비스 간 contentid 공유 명세 확인 |
| 관광명소 500건 `K5_category` | 숫자 코드가 contenttypeid인지 다른 체계인지 | contenttypeid로 판정(값 일치) | 제공자 확인 |

---

## 9. 계약 산출물 (S2-B1·S2-B2 적용)

`scripts/contract/materialize_contract.py`가 마이그레이션 계획 M1~M7과 M9의 구형 ID 대응표를 적용해 `data/contract/`에 만든다. 원본·정규화·정제·매핑 파일은 읽기만 한다. 출력은 UTF-8(BOM)·LF이고 실행 시각을 담지 않아, 같은 입력이면 바이트 단위로 같은 파일이 나온다.

| 단계 | 파일 | 행 | 키 | 내용 |
|---|---|---|---|---|
| M1 | `source_records.csv` | 6,667 | `source_record_key` | 활성 원천 레코드. 정제본 행 ID와 행 해시로 정제본에 되짚는다 |
| M1 | `source_records_out_of_scope.csv` | 2 | `source_record_key` | 군산 범위 밖 레코드와 제외 근거. 활성 장소에 연결하지 않는다 |
| M2 | `places.csv` | 6,481 | `place_id` | 병합 전 장소. 기준 원천 레코드 하나당 한 곳 |
| M2 | `place_source_links.csv` | 6,667 | (`place_id`, `source_record_key`) | 기준 연결 6,481 + 공유 contentid 연결 186 |
| M2 | `parking_id_registry.csv` | 176 | `parking_id` | 주차장 ID 등록부(3.7절) |
| M3 | `id_repair_log.csv` | 376 | (file, row, column) | 손상 식별자 칸별 원래 값·복구 값·판정·근거 |
| M3 | `repaired/*.repaired.csv` | 192씩 | | 구형 후보 파일·재확인 사본의 복구 사본. 원본은 그대로 둔다 |
| M4 | `match_evaluations.csv` | 125 | `evaluation_id` | TourAPI 음식점 125곳의 평가 이력(4.5절) |
| M4 | `match_candidates.csv` | 47 | `candidate_id` | 동일성 후보. 모두 `UNDECIDED` |
| M5 | `match_reviews.csv` | 0 | `review_id` | 사람 검토 기록 빈 양식(4.6절) |
| M6 | `condition_observations.csv` | 14,578 | `observation_id` | 원천별 조건 관측 |
| M6 | `condition_assertions.csv` | 195,631 | (`place_id`, condition) | 적용 대상 장소의 조건 판정 |
| M6 | `condition_coverage.csv` | 31 | condition | 조건별 적용 대상·제외·상태 합계 |
| M7 | `spatial_relations.csv` | 8,499 | `relation_id` | 300m 안 공영주차장 근접 관계. 동일성 아님 |
| M9 | `legacy/canonical_place_id_map.csv` | 98 | (`legacy_canonical_place_id`, `source_record_key`) | 구형 canonical_place_id 51개 → 공식 장소. 동일성 확정 아님(10.3절) |
| | `manifest.json` | | | 계약 버전, 입력 파일 LF 정규화 해시와 행 수, 출력 해시와 행 수, 생성 명령 |

- 구형 파일(`canonical_places.csv`, `tourapi_foodservice_mapping.csv`, 구형 후보 파일)은 지우거나 덮어쓰지 않는다. 출처는 `LEGACY_ARTIFACTS`에 둔다. 격리 방식은 10.3절.
- 계약 산출물을 읽는 쪽은 `place_id`·`source_record_key`로만 잇는다. 정제본의 주차장 `content_id`는 행 순서 번호라 계약 산출물 밖에서 키로 쓰지 않는다.

---

## 10. 공식 데이터 접근 경로 (S2-B2)

### 10.1 공식 표

XML·JSON-LD·RDF·UI·분석 코드는 아래 표만 읽는다. 경로의 단일 정의는 `OFFICIAL_DATA_PATHS`·`SUPPORT_DATA_PATHS`, 버전과 해시는 `data/contract/manifest.json`(`CONTRACT_MANIFEST`)이다.

| 이름 | 파일 | 기본키 | 내용 |
|---|---|---|---|
| `source_records` | `data/contract/source_records.csv` | `source_record_key` | 원천 레코드 |
| `places` | `data/contract/places.csv` | `place_id` | 공식 장소 마스터(병합 전, 미승인 병합 0) |
| `place_source_links` | `data/contract/place_source_links.csv` | (`place_id`, `source_record_key`) | 장소–원천 연결(식별자 규칙만) |
| `parking_id_registry` | `data/contract/parking_id_registry.csv` | `parking_id` | 주차장 ID 등록부 |
| `match_evaluations` | `data/contract/match_evaluations.csv` | `evaluation_id` | 매칭 평가 이력 |
| `match_candidates` | `data/contract/match_candidates.csv` | `candidate_id` | 동일성 후보(장소에 합치지 않음) |
| `match_reviews` | `data/contract/match_reviews.csv` | `review_id` | 사람 검토 기록 |
| `condition_observations` | `data/contract/condition_observations.csv` | `observation_id` | 원천별 조건 관측 |
| `condition_assertions` | `data/contract/condition_assertions.csv` | (`place_id`, condition) | 장소 단위 조건 판정 |
| `condition_coverage` | `data/contract/condition_coverage.csv` | condition | 조건별 분모 |
| `spatial_relations` | `data/contract/spatial_relations.csv` | `relation_id` | 공간 관계(동일성 아님) |

감사·호환 표는 공식 모델이 아니며 장소·동일성 판단에 쓰지 않는다.

| 이름 | 파일 | 내용 |
|---|---|---|
| `source_records_out_of_scope` | `data/contract/source_records_out_of_scope.csv` | 군산 범위 밖 레코드와 제외 근거 |
| `id_repair_log` | `data/contract/id_repair_log.csv` | 손상 식별자 복구 기록 |
| `legacy_canonical_place_id_map` | `data/contract/legacy/canonical_place_id_map.csv` | 구형 장소 ID 대응(10.3절) |

### 10.2 읽기 전용 로더

`scripts/contract/contract_data.py`는 DB나 API 없이 파일만 읽는 최소 인터페이스다.

```python
from scripts.contract import contract_data as CD
data = CD.load()                                  # 검사에 실패하면 ContractDataError
places = data["places"]                           # [행 dict, ...], 값은 모두 문자열
CD.k5_concept_map("TourAPI_contenttypeid")        # {"39": "JDT:food", ...}
```

| 보장 | 방법 |
|---|---|
| 식별자는 문자열 | CSV 값을 변환하지 않는다. 빈 값은 빈 문자열 그대로 |
| 계약 버전 확인 | 매니페스트의 `contract_version`이 코드의 버전과 다르면 읽지 않는다 |
| 무결성 | 파일 바이트가 매니페스트 해시와 같고, 기본키가 고유하고, 표 사이 참조가 모두 이어진다 |
| 결정론 | 파일 순서 그대로 돌려주고, 표마다 정한 정렬 키를 지키는지 확인한다 |
| 원천·장소·후보 구분 | 원천 레코드, 장소, 매칭 후보는 다른 표다. 후보를 장소에 합치지 않는다 |
| 관측·판정 구분 | 조건 관측과 조건 판정은 다른 표다. 판정은 근거 관측 ID를 가진다 |
| 빈 값과 미확인 | `INDETERMINATE`·`NO_INFORMATION`·`NOT_COLLECTED`를 그대로 둔다. 필수 조건은 `satisfies_requirement`로만 판단한다 |

명령 `py -I -X utf8 scripts/contract/contract_data.py`는 검사만 하고 표마다 행 수를 출력한다. 산출물 검사 M18이 망가뜨린 사본 5종(버전, 해시, 참조, 기본키, 정렬)을 로더가 거부하는지 확인한다.

### 10.3 구형 장소 마스터 격리

구형 파일 `LEGACY_MASTER_FILES`(`data/mapped/canonical_places.csv`, `data/mapped/tourapi_foodservice_mapping.csv`)는 지우거나 이름을 바꾸지 않고 감사·호환용으로 보존한다. 2026-10-06 첫 커밋 이후 바뀌지 않았다. `canonical_places.csv`에는 사람 승인 없는 병합 47건(EXACT_MATCH 38, HIGH_CONFIDENCE_MATCH 2, REVIEW 6, AMBIGUOUS 1)이 기록으로 남아 있다.

| 통제 | 내용 |
|---|---|
| 공식 마스터 지정 | 장소는 `data/contract/places.csv`, 원천 연결은 `place_source_links.csv`, 휴리스틱 후보는 `match_candidates.csv`(모두 UNDECIDED) |
| 참조 코드 등록 | 구형 파일 이름을 참조하는 코드는 `LEGACY_MASTER_REFERENCES`에 역할과 함께 등록한다. 목록 밖 코드가 참조하면 C07L이 FAIL이다 |
| 생성기 가드 | 구형 파일을 만드는 생성기는 `--allow-legacy-rebuild` 없이 실행하면 멈춘다 |
| 구형 ID | `PLACE_000001` 형식은 공식 장소 ID로 쓰지 않는다. 대응은 `legacy/canonical_place_id_map.csv`로만 찾는다 |
| 안내 | `data/mapped/README.md` |

| 역할 | 뜻 |
|---|---|
| `LEGACY_PRODUCER` | 구형 파일 생성기. 실행 가드가 있다 |
| `LEGACY_VALIDATOR` | 구형 파일 자체를 검증만 한다 |
| `PROTECTED_INPUT` | P4 불변 입력으로 해시만 확인한다 |
| `AUDIT` | 과거 병합·식별자 손상을 감사한다 |
| `COMPAT_INPUT` | 평가 이력의 근거와 구형 ID 대응표를 만드는 데만 읽는다 |
| `REGISTRY` | 등록 목록 자체 |

| 참조 코드 | 역할 |
|---|---|
| `scripts/mapping/01_map_tourapi_foodservice.py` | LEGACY_PRODUCER |
| `scripts/mapping/02_build_canonical_places.py` | LEGACY_PRODUCER |
| `scripts/audit/generate_candidates.py` | LEGACY_PRODUCER |
| `scripts/mapping/03_validate_mapping.py` | LEGACY_VALIDATOR |
| `scripts/clean/run_all.py` | PROTECTED_INPUT |
| `scripts/clean/09_validate.py` | AUDIT |
| `scripts/contract/check_contract.py` | AUDIT |
| `scripts/contract/materialize_contract.py` | COMPAT_INPUT |
| `scripts/contract/jdt_contract.py` | REGISTRY |

구형 ID 대응표의 대응 종류는 두 가지다. 대응은 동일성을 확정하지 않는다.

| 대응 종류 | 뜻 |
|---|---|
| `SINGLE_RECORD` | 구형 장소가 원천 레코드 하나만 가리킴. 그 레코드의 공식 장소와 대응(4건) |
| `MERGED_WITHOUT_APPROVAL` | 구형 장소가 두 레코드를 사람 승인 없이 합침. 공식 마스터에서는 두 장소이고 후보는 UNDECIDED(47건, 94행) |
