# JDT 데이터셋 컬럼 명세서

JDT(군산시 당일여행 추천 시스템)가 수집·정규화·정제한 데이터셋의 모든 컬럼을 실제 파일 기준으로 정리한 데이터 사전이다. 서비스와 지식그래프에 투입할 최신 정제(Clean) 스키마를 주 명세로 삼고, 원천 단계(Raw/Normalized) 스키마와 연결 테이블은 따로 구분해 실었다. 예시값·결측·고유값 수는 모두 데이터 파일에서 읽은 값이다.

- 문서화 데이터셋: **23개** / 문서화 컬럼: **769개**
- 의미 확정: **708개** / 추정: **57개** / 의미 확인 필요: **4개**
- 이 문서는 `scripts/docs/generate_column_dictionary.py`가 데이터 파일을 직접 읽어 생성한다. 손으로 고치지 말고 `config/column_meanings.csv`를 고친 뒤 재생성한다.

## 전체 데이터셋 목록

**서비스·KG 투입 데이터셋 (최신 Clean 스키마)**

| 데이터셋 | 단계 | 원천기관 | 레코드 수 | 컬럼 수 | 파일 경로 | Notion 가져오기 CSV |
|---|---|---|---|---|---|---|
| 군산시 관광명소 (TourAPI, 정제) | Clean | 한국관광공사 | 330 | 54 | data/clean/tour_spots.csv | tourapi_columns.csv |
| 군산시 무장애 관광정보 (Accessibility, 정제) | Clean | 한국관광공사 | 72 | 105 | data/clean/accessibility.csv | accessibility_columns.csv |
| 군산시 음식점·카페·제과점 (Foodservice, 정제) | Clean | 식품의약품안전처 | 5,975 | 48 | data/clean/foodservice.csv | foodservice_columns.csv |
| 군산시 반려동물 동반 관광정보 (Pet Tour, 정제) | Clean | 한국관광공사 | 114 | 52 | data/clean/pet_tour.csv | pet_tour_columns.csv |
| 군산시 주차장 (정제) | Clean | 군산시 (공공데이터포털) | 176 | 65 | data/clean/parking.csv | parking_columns.csv |
| 지역별 관광명소 (전국 표본 500건, 컬럼 정제 사본) | Clean | 한국관광공사 | 500 | 58 | data/clean/tourist_spots_all_sample.csv | regional_tourism_clean_columns.csv |

**참조·보조 데이터셋**

| 데이터셋 | 단계 | 원천기관 | 레코드 수 | 컬럼 수 | 파일 경로 | Notion 가져오기 CSV |
|---|---|---|---|---|---|---|
| 전국 법정동코드 (정규화, K1 참조) | Normalized | 국토교통부 | 20,561 | 19 | data/normalized/beopjeongdong_normalized.csv | legal_dong_columns.csv |
| 지역별 관광명소 (TourAPI 전국 표본 500건) | Normalized | 한국관광공사 | 500 | 31 | data/normalized/tourist_spots_all_normalized.csv | regional_tourism_columns.csv |
| 지역별 관광명소 메타데이터 | Metadata | JDT 프로젝트 | 1 | 15 | data/metadata/tourist_spots_all_metadata.json | regional_tourism_metadata_columns.csv |

**원천 단계 스키마 (Raw / Normalized / Filtered)**

| 데이터셋 | 단계 | 원천기관 | 레코드 수 | 컬럼 수 | 파일 경로 | Notion 가져오기 CSV |
|---|---|---|---|---|---|---|
| TourAPI 전국 정규화본 | Normalized | 한국관광공사 | 49,613 | 25 | data/normalized/tourapi_normalized.csv | tourapi_normalized_columns.csv |
| Accessibility 전국 정규화본 | Normalized | 한국관광공사 | 9,629 | 87 | data/normalized/accessibility_normalized.csv | accessibility_normalized_columns.csv |
| Foodservice 군산 원시 (식품안전나라 I1200) | Raw | 식품의약품안전처 | 18,404 | 22 | data/raw/foodservice/foodservice_gunsan_raw.csv | foodservice_raw_columns.csv |
| Foodservice 정규화본 (군산 필터) | Normalized/Filtered | 식품의약품안전처 | 18,402 | 23 | data/filtered/gunsan/foodservice_gunsan.csv | foodservice_normalized_columns.csv |
| Foodservice 군산 정규화본 (초기 버전) | Normalized | 식품의약품안전처 | 5,975 | 21 | data/normalized/foodservice_gunsan_normalized.csv | foodservice_gunsan_normalized_columns.csv |
| Pet Tour 군산 정규화본 (JSON) | Normalized | 한국관광공사 | 115 | 28 | data/normalized/tourapi_gunsan_pet_normalized.json | pet_tour_normalized_columns.csv |
| 전국 법정동코드 원본 | Raw | 국토교통부 | 20,561 | 7 | data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv | legal_dong_raw_columns.csv |
| 군산시 주차장 정규화본 | Normalized | 군산시 (공공데이터포털) | 176 | 41 | data/normalized/parking_gunsan_normalized.csv | parking_normalized_columns.csv |

**연결·통합 테이블과 카탈로그**

| 데이터셋 | 단계 | 원천기관 | 레코드 수 | 컬럼 수 | 파일 경로 | Notion 가져오기 CSV |
|---|---|---|---|---|---|---|
| 장소 연결 후보 (Entity Resolution) | Linking | JDT 프로젝트 | 192 | 9 | docs/data_audit/place_match_candidates.csv | place_match_candidates_columns.csv |
| 장소별 가까운 주차장 후보 | Linking | JDT 프로젝트 | 8,499 | 16 | data/mapped/parking_nearby_candidates.csv | parking_nearby_candidates_columns.csv |
| (LEGACY) TourAPI ↔ Foodservice 매핑 (감사·호환용) | Linking | JDT 프로젝트 | 51 | 13 | data/mapped/tourapi_foodservice_mapping.csv | tourapi_foodservice_mapping_columns.csv |
| (LEGACY) 통합 장소 초안 (음식 51건, 감사·호환용) | Linking | JDT 프로젝트 | 51 | 11 | data/mapped/canonical_places.csv | canonical_places_columns.csv |
| K5 분류 SKOS 매핑표 | Metadata | JDT 프로젝트 | 34 | 8 | data/metadata/k5_category_skos_map.csv | k5_category_skos_map_columns.csv |
| 데이터셋 카탈로그 | Metadata | JDT 프로젝트 | 7 | 11 | data/metadata/datasets.csv | dataset_catalog_columns.csv |

## 읽는 법

**연결키 K1~K5 (교안 정의)**

| 키 | 의미 | 이 프로젝트의 표준 컬럼 |
|---|---|---|
| K1 | 행정구역 (10자리 법정동코드) | `area_code`, `k1_beopjeong_code`, `k1_sigungu_code` |
| K2 | 좌표 (WGS84 위도·경도) | `lat`, `lng` |
| K3 | 주소 | `addr`, `addr_norm` |
| K4 | 시간 (ISO-8601) | `k4_*_iso` |
| K5 | 분류 | `category`, `k5_skos_concept_id` |

원천 정규화 파일에 남아 있는 `K1_name`, `K2_address`, `K3_latitude`, `K4_longitude`, `K5_category`는 초기 스크립트의 임시 컬럼으로, 위 K번호와 뜻이 다르다. 정제 산출물에는 없다.

**데이터 타입 표기**

- '데이터 타입/예시' 칸의 타입은 의미상 타입(논리 타입)이다. CSV는 모든 값을 텍스트로 저장하므로, 실제 저장 형태는 기술 상세 표의 '저장 타입'에 따로 적었다.
- 법정동코드, 우편번호, 콘텐츠 ID, 인허가번호처럼 숫자 모양인 코드·식별자는 모두 문자열이다. 정수로 읽으면 앞자리 0이 사라지거나 조인이 깨진다.
- '불리언(결측 허용)'은 True/False 외에 빈 값(미확인)이 있을 수 있다는 뜻이다.
- 예시는 해당 컬럼에서 처음 나오는 비어 있지 않은 실제 값이다. 전화번호는 뒷자리를 가렸다.

**검증 상태**

- `확정(코드 추적)`: 저장소의 정규화·정제 스크립트에서 생성 규칙을 확인했다.
- `확정(원천 필드)`: 원천 헤더나 API 필드명이 뜻을 직접 드러내고 실제 값과도 맞는다. 다만 이번 작업에서 기관 공식 명세서를 새로 내려받아 대조하지는 않았다.
- `추정`: 이름과 값으로 뜻을 추정했다. 공식 명세 확인이 필요하다.
- `의미 확인 필요`: 뜻을 정하지 못했다.

# 컬럼 명세하기

# 서비스·KG 투입 데이터셋 (최신 Clean 스키마)

## 군산시 관광명소 (TourAPI, 정제)

한국관광공사 TourAPI(KorService2 areaBasedList2)의 군산시 관광지·음식점·숙박·쇼핑 등 330건.

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Clean
- 명세 대상 파일: data/clean/tour_spots.csv
- 원본(Raw) 파일: data/raw/tourapi/tourapi_gunsan_all.json (군산), data/raw/tourapi/tourapi_all.json (전국)
- 정규화 파일: data/normalized/tourapi_normalized.csv → data/filtered/gunsan/tourapi_gunsan.csv
- 정제(Clean) 파일: data/clean/tour_spots.csv
- 전체 레코드 수: 330건 (전국 정규화본은 49,613건)
- 군산 레코드 수: 330건 (법정동 코드·주소·구 지역코드 판정. 근거 충돌 1건은 검토 파일로 분리)
- 컬럼 수: 54개
- PK: content_id (= TourAPI contentid)
- 주요 연결키: K1 area_code · K2 lat/lng · K3 addr · K4 k4_created_iso/k4_modified_iso · K5 category; content_id로 Accessibility·Pet Tour와 직접 연결
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음; 이미지는 공공누리 1유형/3유형 등 개별 조건 확인
- 원천 데이터와의 관계: 전국 정규화본에서 군산만 걸러 정제한 결과. 지역별 관광명소 파일과 원천이 같다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| content_id | name | addr | lat | lng | area_code | category |
|---|---|---|---|---|---|---|
| 2568281 | 갈비스토리 | 전북특별자치도 군산시 하나운1길 15 (나운동) | 35.967925 | 126.698206 | 5213014400 | JDT:food |
| 4089151 | 거목아리랑 | 전북특별자치도 군산시 법원로 20 (조촌동) | 35.964073 | 126.7406 | 5213013400 | JDT:food |
| 2569871 | 게스트하우스 소설여행 | 전북특별자치도 군산시 월명로 516-1 (신흥동) | 35.98584 | 126.704794 | 5213010200 | JDT:accommodation |
| 2605528 | 경암동 철길마을 | 전북특별자치도 군산시 경촌4길 14 (경암동) | 35.981352 | 126.736233 | 5213013600 | JDT:tourist_attraction |
| 2923881 | 경원해물찜 | 전북특별자치도 군산시 칠성안1길 25 | 35.968588 | 126.677986 | 5213000000 | JDT:food |

**컬럼 명세** (54개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| content_id | 장소 고유번호 | 문자열/식별자 (예: 2568281) |
| name | 장소명 (원문) | 문자열 (예: 갈비스토리) |
| name_norm | 정규화 장소명 | 문자열 (예: 갈비스토리) |
| addr | 주소 (원문 정리) | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| lat | 위도 | 실수 (예: 35.967925) |
| lng | 경도 | 실수 (예: 126.698206) |
| area_code | 법정동코드 (확인된 가장 상세한 수준) | 문자열/코드 (예: 5213014400) |
| category | JDT 분류 개념 ID | 문자열/식별자 (예: JDT:food) |
| tel | 전화번호 | 문자열 (예: 063-454-**** · 개인정보 보호를 위해 마스킹/형식만 표기) |
| name_comparison_key | 장소명 비교키 (공백 제거) | 문자열 (예: 갈비스토리) |
| name_parenthetical | 장소명 괄호 안 내용 | 문자열 (예: 히로쓰 가옥) |
| name_main | 주 명칭 | 문자열 (예: 군산 신흥동 일본식가옥) |
| name_legal_suffix | 법인격 표기 | 문자열 (전체 결측 — 값 예시 없음) |
| name_facility_suffix | 지점·부속시설 표기 | 문자열 (예: 지점) |
| addr_norm | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| k3_addr_type | 주소 유형 | 문자열/범주 (예: road) |
| k3_quality_flag | 주소 품질 표시 | 문자열 (전체 결측 — 값 예시 없음) |
| k3_official_validation | 공식 주소 검증 여부 | 문자열/범주 (예: not_validated) |
| k2_status | 좌표 검증 상태 | 문자열/범주 (예: ok) |
| k2_note | 좌표 검증 메모 | 문자열 (전체 결측 — 값 예시 없음) |
| k2_crs_status | 좌표계 확인 수준 | 문자열/범주 (예: declared_wgs84) |
| routable | 위치 계산 가능 여부 | 문자열/범주 (Y/N) (예: Y) |
| k1_code_level | 법정동코드 판정 수준 | 문자열/범주 (예: dong) |
| k1_match_status | 법정동코드 매칭 상태 | 문자열/범주 (예: EXACT) |
| k1_beopjeong_code | 법정동코드 (동·리 수준 확정분) | 문자열/코드 (예: 5213014400) |
| k1_sigungu_code | 시군구 법정동코드 | 문자열/코드 (예: 5213000000) |
| k1_matched_name | 매칭된 법정동 전체 명칭 | 문자열 (예: 전북특별자치도 군산시 나운동) |
| k1_evidence | 법정동 판정 근거 | 문자열/범주 (예: road_ref_paren_dong) |
| k1_note | 법정동 판정 메모 | 문자열 (예: 주소에 법정동명 없음(도로명만 또는 시군구까지)) |
| k1_in_gunsan | 군산시 소재 여부 (주소 기준) | 문자열/범주 (Y/N) (예: Y) |
| category_source | 원천 분류값 | 문자열/범주 (예: food) |
| k5_skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:food) |
| k5_skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 음식점) |
| k5_parent | 상위 SKOS 개념 ID | 문자열/식별자 (예: JDT:place) |
| tourapi_area_code | TourAPI 지역(시도) 코드 | 문자열/코드 (예: 37) |
| tourapi_sigungu_code | TourAPI 시군구 코드 | 문자열/코드 (예: 2) |
| tourapi_ldong_regn_cd | TourAPI 원천의 법정동 시도 코드 | 문자열/코드 (예: 52) |
| tourapi_ldong_signgu_cd | TourAPI 원천의 법정동 시군구 코드 | 문자열/코드 (예: 130) |
| k1_source_sigungu_check | 원천 시군구 코드와 주소 기반 K1의 일치 여부 | 문자열/범주 (예: agree) |
| k4_created_iso | 최초 등록일시 (ISO-8601) | 일시 (예: 2018-11-21T20:28:11) |
| k4_created_status | 등록일시 변환 상태 | 문자열/범주 (예: ok) |
| k4_modified_iso | 최종 수정일시 (ISO-8601) | 일시 (예: 2025-03-11T14:07:11) |
| k4_modified_status | 수정일시 변환 상태 | 문자열/범주 (예: ok) |
| contenttypeid | 관광타입 ID | 문자열/코드 (예: 39) |
| cat1 | TourAPI 대분류 코드 | 문자열/코드 (예: A05) |
| cat2 | TourAPI 중분류 코드 | 문자열/코드 (예: A0502) |
| cat3 | TourAPI 소분류 코드 | 문자열/코드 (예: A05020100) |
| lclsSystm1 | 신분류체계 대분류 코드 | 문자열/코드 (예: FD) |
| lclsSystm2 | 신분류체계 중분류 코드 | 문자열/코드 (예: FD01) |
| lclsSystm3 | 신분류체계 소분류 코드 | 문자열/코드 (예: FD010100) |
| zipcode | 우편번호 | 문자열/코드 (예: 54131) |
| first_image | 대표 이미지 URL | URL (예: https://tong.visitkorea.or.kr/cms/resource/56/4089156_image2_1.jpg) |
| source | 원천 시스템 식별자 | 문자열/범주 (예: TOUR_API) |
| source_id | 원천 식별자 | 문자열/식별자 (예: 2568281) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| content_id | CSV 텍스트 · 정수 형태 | 0.0% | 330 | PK | PK | source_id ← contentid | 앞뒤 공백 제거, 문자열 그대로 | 한국관광공사 contentid. Accessibility·Pet Tour와 같은 값으로 직접 연결된다 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 330 |  | 서비스 속성 · 매칭 보조 | name ← title | 값 그대로 | 표시용 이름. 정규화 값으로 덮어쓰지 않음 | 확정(코드 추적) |
| name_norm | CSV 텍스트 · 문자열 | 0.0% | 330 |  | 매칭 보조 | name ← title | N1+N2: NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 |  | 확정(코드 추적) |
| addr | CSV 텍스트 · 문자열 | 0.0% | 284 |  | K3 주소 | address ← addr1+addr2 | NFC·공백 정리만 적용 |  | 확정(코드 추적) |
| lat | CSV 텍스트 · 실수 형태 | 0.0% | 297 |  | K2 좌표 | latitude ← mapy | float 변환, 국내 범위(33~39) 검증, 위경도 뒤바뀜 교정, 소수 6자리 반올림. 결측이면 빈 값 | 좌표계 확인 수준은 k2_crs_status 참조 | 확정(코드 추적) |
| lng | CSV 텍스트 · 실수 형태 | 0.0% | 298 |  | K2 좌표 | longitude ← mapx | float 변환, 국내 범위(124~132) 검증, 소수 6자리 반올림. 결측이면 빈 값 |  | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 0.3% | 53 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address(): 주소에 적힌 법정동명을 법정동코드표와 대조 | 10자리 법정동코드. EXACT면 동·리 코드, PARTIAL이면 읍·면 또는 시군구 코드(군산시 5213000000)가 들어간다. TourAPI 자체 지역코드(37)가 아니다. 숫자 모양이지만 문자열 | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | normalized_category ← contenttypeid | normalized_category 값을 그대로 사용 | k5_skos_concept_id와 같은 값. 교안 기본 스키마의 category 자리 | 확정(코드 추적) |
| tel | CSV 텍스트 · 문자열 | 98.8% | 4 |  | 서비스 속성 | tourapi_gunsan_source_items.json tel | 공백 정리 | 원천 JSON의 tel을 조회한다. 군산 330건 중 326건 비어 있음(4건 값 있음) | 확정(코드 추적) |
| name_comparison_key | CSV 텍스트 · 문자열 | 0.0% | 330 |  | 매칭 보조 | name ← title | N6: name_norm에서 모든 공백 제거 | 이름 매칭 전용 | 확정(코드 추적) |
| name_parenthetical | CSV 텍스트 · 문자열 | 94.5% | 8 |  | 매칭 보조 | name ← title | N3: 첫 번째 괄호 안 문자열 분리 (원문에서 지우지 않음) | 괄호가 없으면 빈 값 | 확정(코드 추적) |
| name_main | CSV 텍스트 · 문자열 | 92.7% | 24 |  | 매칭 보조 | name ← title | 괄호·법인격·지점 표기를 뗀 나머지. 뗀 요소가 하나도 없으면 빈 값 |  | 확정(코드 추적) |
| name_legal_suffix | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 매칭 보조 | name ← title | N4: 이름 앞뒤의 (주)·주식회사·유한회사 등 분리 |  | 확정(코드 추적) |
| name_facility_suffix | CSV 텍스트 · 문자열 | 97.9% | 2 |  | 매칭 보조 | name ← title | N5: 이름 끝의 본점·지점·N호점·주차장 등 분리 |  | 확정(코드 추적) |
| addr_norm | CSV 텍스트 · 문자열 | 0.0% | 284 |  | K3 주소 | addr | 괄호·쉼표 앞뒤 불필요한 공백 정리. 도로명 자체는 고치지 않음 | K1 판정의 입력 | 확정(코드 추적) |
| k3_addr_type | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K3 주소 (품질) | addr_norm | classify_addr_type(): 정규식과 K1 판정 결과로 분류 | jibun(지번), road(도로명), admin_only(읍면동명까지만), sigungu_only(시군구까지만), unknown, missing | 확정(코드 추적) |
| k3_quality_flag | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K3 주소 (품질) | addr_norm | 도로명이 띄어쓰기로 쪼개진 것으로 의심되면 road_name_split_suspected | 문제 없으면 빈 값 | 확정(코드 추적) |
| k3_official_validation | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | (상수) | not_validated 고정 | 도로명주소 API 검증을 하지 않았다는 표시 | 확정(코드 추적) |
| k2_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | latitude ← mapy, longitude ← mapx | validate_and_round_coords() 결과 | ok, missing, out_of_range, parse_error | 확정(코드 추적) |
| k2_note | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K2 좌표 (품질) | (파생) | 문제 내용 기록. 정상이면 빈 값 |  | 확정(코드 추적) |
| k2_crs_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | (상수) | 좌표가 ok일 때만 기록 | declared_wgs84: 원천 명세가 WGS84로 명시 | 확정(코드 추적) |
| routable | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | k2_status | k2_status가 ok면 Y, 아니면 N | 거리·경로 계산에 쓸 수 있는 행인지 | 확정(코드 추적) |
| k1_code_level | CSV 텍스트 · 문자열 | 0.3% | 4 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | ri, dong, eupmyeon, sigungu, sido 중 area_code가 어느 수준인지 | 확정(코드 추적) |
| k1_match_status | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | EXACT(동·리 확정), PARTIAL(읍·면 또는 시군구까지만), AMBIGUOUS(후보 복수), UNMATCHED(코드표에 없음), MISSING(주소 없음). EXACT도 공식 주소 API 검증은 아님 | 확정(코드 추적) |
| k1_beopjeong_code | CSV 텍스트 · 정수 형태 | 44.5% | 42 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() — EXACT일 때만 기록 | 동·리 수준 10자리 코드. EXACT가 아니면 빈 값 | 확정(코드 추적) |
| k1_sigungu_code | CSV 텍스트 · 정수 형태 | 0.3% | 1 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() | 시군구 수준 10자리 코드. 군산시는 5213000000 | 확정(코드 추적) |
| k1_matched_name | CSV 텍스트 · 문자열 | 0.3% | 53 |  | K1 행정구역 | beopjeongdong_normalized.full_name | area_code에 해당하는 명칭 조회 |  | 확정(코드 추적) |
| k1_evidence | CSV 텍스트 · 문자열 | 0.3% | 5 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | jibun_dong_token, jibun_ri_token, road_ref_paren_dong(도로명주소 괄호 안 동명), road_ref_paren_ri, eupmyeon_token, sigungu_token 등 | 확정(코드 추적) |
| k1_note | CSV 텍스트 · 문자열 | 55.1% | 4 |  | K1 행정구역 (품질) | (파생) | scripts/clean/k1_beopjeong.py match_address() | 확정하지 못한 이유 등. EXACT면 대체로 빈 값 | 확정(코드 추적) |
| k1_in_gunsan | CSV 텍스트 · 문자열 | 0.3% | 1 |  | K1 행정구역 | k1_sigungu_code | k1_sigungu_code가 5213000000이면 Y, 다르면 N, 없으면 빈 값 |  | 확정(코드 추적) |
| category_source | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | normalized_category ← contenttypeid | normalized_category 값을 그대로 사용 | SKOS 매핑의 입력값 | 확정(코드 추적) |
| k5_skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회. 없으면 JDT:unmapped | JDT 자체 분류 체계. 외부 공식 표준과의 연결은 없음 | 확정(코드 추적) |
| k5_skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| k5_parent | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (계층) | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| tourapi_area_code | CSV 텍스트 · 정수 형태 | 65.5% | 1 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | area_code ← areacode | 값 그대로 | TourAPI 자체 지역코드. 전북=37. 법정동코드인 area_code 컬럼과 혼동 금지 | 확정(코드 추적) |
| tourapi_sigungu_code | CSV 텍스트 · 정수 형태 | 65.5% | 1 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | sigungu_code ← sigungucode | 값 그대로 | 37 안에서 군산=2 | 확정(코드 추적) |
| tourapi_ldong_regn_cd | CSV 텍스트 · 정수 형태 | 0.3% | 1 |  | K1 행정구역 (교차 확인) | tourapi_gunsan_all.json lDongRegnCd | TourAPI 원본 JSON에서 contentid로 조회 | 법정동코드 앞 2자리. 군산은 52 | 확정(코드 추적) |
| tourapi_ldong_signgu_cd | CSV 텍스트 · 정수 형태 | 0.3% | 1 |  | K1 행정구역 (교차 확인) | tourapi_gunsan_all.json lDongSignguCd | TourAPI 원본 JSON에서 contentid로 조회 | 법정동코드 3~5번째 자리. 군산은 130 | 확정(코드 추적) |
| k1_source_sigungu_check | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K1 행정구역 (품질) | tourapi_ldong_regn_cd + tourapi_ldong_signgu_cd, k1_sigungu_code | 두 값의 앞 5자리 비교 | agree, disagree, not_comparable | 확정(코드 추적) |
| k4_created_iso | CSV 텍스트 · 일시 형태 | 0.0% | 321 |  | K4 시간 | created_time ← createdtime | YYYYMMDDHHMMSS → YYYY-MM-DDTHH:MM:SS. 시간대는 붙이지 않음 |  | 확정(코드 추적) |
| k4_created_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | created_time | parse_time_to_iso() 결과 | ok, empty, parse_error | 확정(코드 추적) |
| k4_modified_iso | CSV 텍스트 · 일시 형태 | 0.0% | 265 |  | K4 시간 | modified_time ← modifiedtime | YYYYMMDDHHMMSS → ISO-8601 |  | 확정(코드 추적) |
| k4_modified_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | modified_time | parse_time_to_iso() 결과 | ok, empty, parse_error | 확정(코드 추적) |
| contenttypeid | CSV 텍스트 · 정수 형태 | 0.0% | 8 |  | K5 분류 (원천 코드) | contenttypeid | 값 그대로 | 12 관광지, 14 문화시설, 15 행사/공연/축제, 25 여행코스, 28 레포츠, 32 숙박, 38 쇼핑, 39 음식점 | 확정(코드 추적) |
| cat1 | CSV 텍스트 · 문자열 | 65.1% | 6 |  | K5 분류 (원천 코드) | cat1 | 값 그대로 |  | 확정(코드 추적) |
| cat2 | CSV 텍스트 · 문자열 | 65.1% | 11 |  | K5 분류 (원천 코드) | cat2 | 값 그대로 |  | 확정(코드 추적) |
| cat3 | CSV 텍스트 · 문자열 | 65.1% | 33 |  | K5 분류 (원천 코드) | cat3 | 값 그대로 |  | 확정(코드 추적) |
| lclsSystm1 | CSV 텍스트 · 문자열 | 0.0% | 10 |  | K5 분류 (보조) | tourapi_gunsan_all.json lclsSystm1 | TourAPI 원본 JSON에서 contentid로 조회 | 한국관광공사 신분류체계 대분류 (예: FD 음식, VE 관광지). cat1~3과 별개 체계 | 확정(코드 추적) |
| lclsSystm2 | CSV 텍스트 · 문자열 | 0.0% | 38 |  | K5 분류 (보조) | tourapi_gunsan_all.json lclsSystm2 | TourAPI 원본 JSON에서 contentid로 조회 | 신분류체계 중분류 | 확정(코드 추적) |
| lclsSystm3 | CSV 텍스트 · 문자열 | 0.0% | 67 |  | K5 분류 (보조) | tourapi_gunsan_all.json lclsSystm3 | TourAPI 원본 JSON에서 contentid로 조회 | 신분류체계 소분류 | 확정(코드 추적) |
| zipcode | CSV 텍스트 · 문자열 | 0.3% | 96 |  | 서비스 속성 | zipcode | 값 그대로 | 5자리. 문자열 | 확정(코드 추적) |
| first_image | CSV 텍스트 · URL | 28.5% | 236 |  | 서비스 속성 | first_image ← firstimage | 값 그대로 | 정제본에는 저작권 유형(copyright_type)이 빠져 있으므로 이미지 사용 전 정규화본에서 확인 | 확정(코드 추적) |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | source | 값 그대로 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 330 |  | 출처(Provenance) | source_id | 값 그대로 | content_id와 같은 값 | 확정(코드 추적) |

## 군산시 무장애 관광정보 (Accessibility, 정제)

한국관광공사 무장애 여행정보(KorWithService2)의 군산 72건(상세 수집 27건). 무장애 항목 28개가 각각 원문(`_raw`)과 정보 유무(`_available`) 두 컬럼으로 들어 있다.

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Clean
- 명세 대상 파일: data/clean/accessibility.csv
- 원본(Raw) 파일: data/raw/accessibility/accessibility_list.json, data/raw/accessibility/details/*.json
- 정규화 파일: data/normalized/accessibility_normalized.csv → data/filtered/gunsan/accessibility_gunsan.csv
- 정제(Clean) 파일: data/clean/accessibility.csv
- 전체 레코드 수: 72건 (전국 정규화본은 9,629건)
- 군산 레코드 수: 72건 (무장애 상세 27/72 수집)
- 컬럼 수: 105개
- PK: content_id (= TourAPI contentid)
- 주요 연결키: K1 area_code · K2 lat/lng · K3 addr · K4 k4_created_iso/k4_modified_iso · K5 category; content_id로 TourAPI와 직접 연결
- 수집·갱신일: 2026-10-13
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: TourAPI와 같은 contentid 체계를 쓰는 별도 API(KorWithService2). 72건 모두 TourAPI 군산 330건에 포함된다.

> `acc_*_available`의 False는 '시설 없음'이 아니라 '원천에 설명이 없음'이다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| content_id | name | addr | lat | lng | category | acc_parking_available | acc_restroom_available |
|---|---|---|---|---|---|---|---|
| 2568281 | 갈비스토리 | 전북특별자치도 군산시 하나운1길 15 (나운동) | 35.967925 | 126.698206 | JDT:food | False | False |
| 2605528 | 경암동 철길마을 | 전북특별자치도 군산시 경촌4길 14 (경암동) | 35.981352 | 126.736233 | JDT:tourist_attraction | True | True |
| 130356 | 국립군산대학교 박물관 | 전북특별자치도 군산시 대학로 558 | 35.945516 | 126.685134 | JDT:cultural_facility | True | True |
| 2704650 | 군산 3·1운동 100주년 기념관 | 전북특별자치도 군산시 영명길 29 | 35.986937 | 126.742257 | JDT:tourist_attraction |  |  |
| 132313 | 군산 공설시장 | 전북특별자치도 군산시 신금길 18 | 35.983203 | 126.72029 | JDT:shopping |  |  |

**컬럼 명세** (105개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| content_id | 장소 고유번호 | 문자열/식별자 (예: 2568281) |
| name | 장소명 (원문) | 문자열 (예: 갈비스토리) |
| name_norm | 정규화 장소명 | 문자열 (예: 갈비스토리) |
| addr | 주소 (원문 정리) | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| lat | 위도 | 실수 (예: 35.967925) |
| lng | 경도 | 실수 (예: 126.698206) |
| area_code | 법정동코드 (확인된 가장 상세한 수준) | 문자열/코드 (예: 5213014400) |
| category | JDT 분류 개념 ID | 문자열/식별자 (예: JDT:food) |
| tel | 전화번호 | 문자열 (전체 결측 — 값 예시 없음) |
| name_comparison_key | 장소명 비교키 (공백 제거) | 문자열 (예: 갈비스토리) |
| name_parenthetical | 장소명 괄호 안 내용 | 문자열 (예: 히로쓰 가옥) |
| name_main | 주 명칭 | 문자열 (예: 군산 신흥동 일본식가옥) |
| name_legal_suffix | 법인격 표기 | 문자열 (전체 결측 — 값 예시 없음) |
| name_facility_suffix | 지점·부속시설 표기 | 문자열 (전체 결측 — 값 예시 없음) |
| addr_norm | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| k3_addr_type | 주소 유형 | 문자열/범주 (예: road) |
| k3_quality_flag | 주소 품질 표시 | 문자열 (전체 결측 — 값 예시 없음) |
| k3_official_validation | 공식 주소 검증 여부 | 문자열/범주 (예: not_validated) |
| k2_status | 좌표 검증 상태 | 문자열/범주 (예: ok) |
| k2_note | 좌표 검증 메모 | 문자열 (전체 결측 — 값 예시 없음) |
| k2_crs_status | 좌표계 확인 수준 | 문자열/범주 (예: declared_wgs84) |
| routable | 위치 계산 가능 여부 | 문자열/범주 (Y/N) (예: Y) |
| k1_code_level | 법정동코드 판정 수준 | 문자열/범주 (예: dong) |
| k1_match_status | 법정동코드 매칭 상태 | 문자열/범주 (예: EXACT) |
| k1_beopjeong_code | 법정동코드 (동·리 수준 확정분) | 문자열/코드 (예: 5213014400) |
| k1_sigungu_code | 시군구 법정동코드 | 문자열/코드 (예: 5213000000) |
| k1_matched_name | 매칭된 법정동 전체 명칭 | 문자열 (예: 전북특별자치도 군산시 나운동) |
| k1_evidence | 법정동 판정 근거 | 문자열/범주 (예: road_ref_paren_dong) |
| k1_note | 법정동 판정 메모 | 문자열 (예: 주소에 법정동명 없음(도로명만 또는 시군구까지)) |
| k1_in_gunsan | 군산시 소재 여부 (주소 기준) | 문자열/범주 (Y/N) (예: Y) |
| category_source | 원천 분류값 | 문자열/범주 (예: food) |
| k5_skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:food) |
| k5_skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 음식점) |
| k5_parent | 상위 SKOS 개념 ID | 문자열/식별자 (예: JDT:place) |
| tourapi_area_code | TourAPI 지역(시도) 코드 | 문자열/코드 (예: 37) |
| tourapi_sigungu_code | TourAPI 시군구 코드 | 문자열/코드 (예: 2) |
| tourapi_ldong_regn_cd | TourAPI 원천의 법정동 시도 코드 | 문자열/코드 (예: 52) |
| tourapi_ldong_signgu_cd | TourAPI 원천의 법정동 시군구 코드 | 문자열/코드 (예: 130) |
| k1_source_sigungu_check | 원천 시군구 코드와 주소 기반 K1의 일치 여부 | 문자열/범주 (예: agree) |
| k4_created_iso | 최초 등록일시 (ISO-8601) | 일시 (예: 2018-11-21T20:28:11) |
| k4_created_status | 등록일시 변환 상태 | 문자열/범주 (예: ok) |
| k4_modified_iso | 최종 수정일시 (ISO-8601) | 일시 (예: 2025-03-11T14:07:11) |
| k4_modified_status | 수정일시 변환 상태 | 문자열/범주 (예: ok) |
| lclsSystm1 | 신분류체계 대분류 코드 | 문자열/코드 (예: FD) |
| lclsSystm2 | 신분류체계 중분류 코드 | 문자열/코드 (예: FD01) |
| lclsSystm3 | 신분류체계 소분류 코드 | 문자열/코드 (예: FD010100) |
| detail_status | 무장애 상세 수집 상태 | 문자열/범주 (예: fetched) |
| source | 원천 시스템 식별자 | 문자열/범주 (예: KOR_WITH_SERVICE2) |
| source_id | 원천 식별자 | 문자열/식별자 (예: 2568281) |
| acc_wheelchair_raw | 휠체어 대여 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_wheelchair_available | 휠체어 대여 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_exit_raw | 출입 통로 — 원문 | 문자열 (예: 주출입구는 턱이 없어 휠체어 접근 가능함(수동문)) |
| acc_exit_available | 출입 통로 — 정보 유무 | 불리언(결측 허용) (예: True) |
| acc_elevator_raw | 엘리베이터 — 원문 | 문자열 (예: 장애인 엘리베이터 있음) |
| acc_elevator_available | 엘리베이터 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_parking_raw | 장애인 주차장 — 원문 | 문자열 (예: 장애인 주차장 있음) |
| acc_parking_available | 장애인 주차장 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_restroom_raw | 장애인 화장실 — 원문 | 문자열 (예: 대변기, 대변기 등받이 있음, 유아용 보호의자 있음,호출벨 있음) |
| acc_restroom_available | 장애인 화장실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_route_raw | 접근로 — 원문 | 문자열 (예: 출입구까지 턱이 없어 휠체어 접근 가능함) |
| acc_route_available | 접근로 — 정보 유무 | 불리언(결측 허용) (예: True) |
| acc_room_raw | 장애인 객실 — 원문 | 문자열 (예: 장애인 객실 있음) |
| acc_room_available | 장애인 객실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_ticketoffice_raw | 매표소 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_ticketoffice_available | 매표소 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_promotion_raw | 홍보물 (리플렛 등) — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_promotion_available | 홍보물 (리플렛 등) — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_braileblock_raw | 점자블록 — 원문 | 문자열 (예: 점자블록 있음 (화장실 앞)) |
| acc_braileblock_available | 점자블록 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_brailepromotion_raw | 점자 안내판·점자 홍보물 — 원문 | 문자열 (예: 촉지·음성 안내판 있음) |
| acc_brailepromotion_available | 점자 안내판·점자 홍보물 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_audioguide_raw | 오디오(음성) 안내 — 원문 | 문자열 (예: 음성 버튼(점자 안내판 있음)) |
| acc_audioguide_available | 오디오(음성) 안내 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_videoguide_raw | 비디오(영상) 안내 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_videoguide_available | 비디오(영상) 안내 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_signguide_raw | 수어 안내 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_signguide_available | 수어 안내 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_guidesystem_raw | 유도·안내 설비 — 원문 | 문자열 (예: 경사로 핸드레일 점자 표시 있음) |
| acc_guidesystem_available | 유도·안내 설비 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_guidehuman_raw | 안내요원 — 원문 | 문자열 (예: 안내요원 있음(관광안내소)) |
| acc_guidehuman_available | 안내요원 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_helpdog_raw | 보조견 동반 — 원문 | 문자열 (예: 동반 가능) |
| acc_helpdog_available | 보조견 동반 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_blindhandicapetc_raw | 시각장애인 편의 기타 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_blindhandicapetc_available | 시각장애인 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_hearinghandicapetc_raw | 청각장애인 편의 기타 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_hearinghandicapetc_available | 청각장애인 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_hearingroom_raw | 청각장애인 객실 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_hearingroom_available | 청각장애인 객실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_auditorium_raw | 장애인 관람석 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_auditorium_available | 장애인 관람석 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_publictransport_raw | 대중교통 접근 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_publictransport_available | 대중교통 접근 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_stroller_raw | 유모차 대여 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_stroller_available | 유모차 대여 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_lactationroom_raw | 수유실 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_lactationroom_available | 수유실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_babysparechair_raw | 유아용 보조의자 — 원문 | 문자열 (예: 구비) |
| acc_babysparechair_available | 유아용 보조의자 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_infantsfamilyetc_raw | 영유아 가족 편의 기타 — 원문 | 문자열 (예: 장애인 화장실 내 유아용 보호의자 있음) |
| acc_infantsfamilyetc_available | 영유아 가족 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_handicapetc_raw | 지체장애인 편의 기타 — 원문 | 문자열 (예: 의자식 테이블 있음_무장애 편의시설) |
| acc_handicapetc_available | 지체장애인 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: True) |
| acc_bigprint_raw | 큰 활자 홍보물 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_bigprint_available | 큰 활자 홍보물 — 정보 유무 | 불리언(결측 허용) (예: False) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| content_id | CSV 텍스트 · 정수 형태 | 0.0% | 72 | PK | PK | source_id ← contentid | 앞뒤 공백 제거, 문자열 그대로 | 한국관광공사 contentid. TourAPI·Pet Tour와 같은 값으로 직접 연결된다 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 72 |  | 서비스 속성 · 매칭 보조 | name ← title | 값 그대로 | 표시용 이름. 정규화 값으로 덮어쓰지 않음 | 확정(코드 추적) |
| name_norm | CSV 텍스트 · 문자열 | 0.0% | 72 |  | 매칭 보조 | name ← title | N1+N2: NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 |  | 확정(코드 추적) |
| addr | CSV 텍스트 · 문자열 | 0.0% | 69 |  | K3 주소 | address ← addr1+addr2 | NFC·공백 정리만 적용 |  | 확정(코드 추적) |
| lat | CSV 텍스트 · 실수 형태 | 0.0% | 69 |  | K2 좌표 | latitude ← mapy | float 변환, 국내 범위(33~39) 검증, 위경도 뒤바뀜 교정, 소수 6자리 반올림. 결측이면 빈 값 | 좌표계 확인 수준은 k2_crs_status 참조 | 확정(코드 추적) |
| lng | CSV 텍스트 · 실수 형태 | 0.0% | 69 |  | K2 좌표 | longitude ← mapx | float 변환, 국내 범위(124~132) 검증, 소수 6자리 반올림. 결측이면 빈 값 |  | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 0.0% | 22 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address(): 주소에 적힌 법정동명을 법정동코드표와 대조 | 10자리 법정동코드. EXACT면 동·리 코드, PARTIAL이면 읍·면 또는 시군구 코드(군산시 5213000000)가 들어간다. TourAPI 자체 지역코드(37)가 아니다. 숫자 모양이지만 문자열 | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | normalized_category ← contenttypeid | normalized_category 값을 그대로 사용 | k5_skos_concept_id와 같은 값. 교안 기본 스키마의 category 자리 | 확정(코드 추적) |
| tel | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | tel | 공백 정리 | 군산 72건 모두 비어 있음 | 확정(코드 추적) |
| name_comparison_key | CSV 텍스트 · 문자열 | 0.0% | 72 |  | 매칭 보조 | name ← title | N6: name_norm에서 모든 공백 제거 | 이름 매칭 전용 | 확정(코드 추적) |
| name_parenthetical | CSV 텍스트 · 문자열 | 95.8% | 3 |  | 매칭 보조 | name ← title | N3: 첫 번째 괄호 안 문자열 분리 (원문에서 지우지 않음) | 괄호가 없으면 빈 값 | 확정(코드 추적) |
| name_main | CSV 텍스트 · 문자열 | 95.8% | 3 |  | 매칭 보조 | name ← title | 괄호·법인격·지점 표기를 뗀 나머지. 뗀 요소가 하나도 없으면 빈 값 |  | 확정(코드 추적) |
| name_legal_suffix | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 매칭 보조 | name ← title | N4: 이름 앞뒤의 (주)·주식회사·유한회사 등 분리 |  | 확정(코드 추적) |
| name_facility_suffix | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 매칭 보조 | name ← title | N5: 이름 끝의 본점·지점·N호점·주차장 등 분리 |  | 확정(코드 추적) |
| addr_norm | CSV 텍스트 · 문자열 | 0.0% | 69 |  | K3 주소 | addr | 괄호·쉼표 앞뒤 불필요한 공백 정리. 도로명 자체는 고치지 않음 | K1 판정의 입력 | 확정(코드 추적) |
| k3_addr_type | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K3 주소 (품질) | addr_norm | classify_addr_type(): 정규식과 K1 판정 결과로 분류 | jibun(지번), road(도로명), admin_only(읍면동명까지만), sigungu_only(시군구까지만), unknown, missing | 확정(코드 추적) |
| k3_quality_flag | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K3 주소 (품질) | addr_norm | 도로명이 띄어쓰기로 쪼개진 것으로 의심되면 road_name_split_suspected | 문제 없으면 빈 값 | 확정(코드 추적) |
| k3_official_validation | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | (상수) | not_validated 고정 | 도로명주소 API 검증을 하지 않았다는 표시 | 확정(코드 추적) |
| k2_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | latitude ← mapy, longitude ← mapx | validate_and_round_coords() 결과 | ok, missing, out_of_range, parse_error | 확정(코드 추적) |
| k2_note | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K2 좌표 (품질) | (파생) | 문제 내용 기록. 정상이면 빈 값 |  | 확정(코드 추적) |
| k2_crs_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | (상수) | 좌표가 ok일 때만 기록 | declared_wgs84: 원천 명세가 WGS84로 명시 | 확정(코드 추적) |
| routable | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | k2_status | k2_status가 ok면 Y, 아니면 N | 거리·경로 계산에 쓸 수 있는 행인지 | 확정(코드 추적) |
| k1_code_level | CSV 텍스트 · 문자열 | 0.0% | 4 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | ri, dong, eupmyeon, sigungu, sido 중 area_code가 어느 수준인지 | 확정(코드 추적) |
| k1_match_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | EXACT(동·리 확정), PARTIAL(읍·면 또는 시군구까지만), AMBIGUOUS(후보 복수), UNMATCHED(코드표에 없음), MISSING(주소 없음). EXACT도 공식 주소 API 검증은 아님 | 확정(코드 추적) |
| k1_beopjeong_code | CSV 텍스트 · 정수 형태 | 55.6% | 19 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() — EXACT일 때만 기록 | 동·리 수준 10자리 코드. EXACT가 아니면 빈 값 | 확정(코드 추적) |
| k1_sigungu_code | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() | 시군구 수준 10자리 코드. 군산시는 5213000000 | 확정(코드 추적) |
| k1_matched_name | CSV 텍스트 · 문자열 | 0.0% | 22 |  | K1 행정구역 | beopjeongdong_normalized.full_name | area_code에 해당하는 명칭 조회 |  | 확정(코드 추적) |
| k1_evidence | CSV 텍스트 · 문자열 | 0.0% | 5 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | jibun_dong_token, jibun_ri_token, road_ref_paren_dong(도로명주소 괄호 안 동명), road_ref_paren_ri, eupmyeon_token, sigungu_token 등 | 확정(코드 추적) |
| k1_note | CSV 텍스트 · 문자열 | 44.4% | 2 |  | K1 행정구역 (품질) | (파생) | scripts/clean/k1_beopjeong.py match_address() | 확정하지 못한 이유 등. EXACT면 대체로 빈 값 | 확정(코드 추적) |
| k1_in_gunsan | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 | k1_sigungu_code | k1_sigungu_code가 5213000000이면 Y, 다르면 N, 없으면 빈 값 |  | 확정(코드 추적) |
| category_source | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | normalized_category ← contenttypeid | normalized_category 값을 그대로 사용 | SKOS 매핑의 입력값 | 확정(코드 추적) |
| k5_skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회. 없으면 JDT:unmapped | JDT 자체 분류 체계. 외부 공식 표준과의 연결은 없음 | 확정(코드 추적) |
| k5_skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| k5_parent | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (계층) | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| tourapi_area_code | CSV 텍스트 · 정수 형태 | 63.9% | 1 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | area_code ← areacode | 값 그대로 | TourAPI 자체 지역코드. 전북=37. 법정동코드인 area_code 컬럼과 혼동 금지 | 확정(코드 추적) |
| tourapi_sigungu_code | CSV 텍스트 · 정수 형태 | 63.9% | 1 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | sigungu_code ← sigungucode | 값 그대로 | 37 안에서 군산=2 | 확정(코드 추적) |
| tourapi_ldong_regn_cd | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 (교차 확인) | tourapi_gunsan_all.json lDongRegnCd | TourAPI 원본 JSON에서 contentid로 조회 | 법정동코드 앞 2자리. 군산은 52 | 확정(코드 추적) |
| tourapi_ldong_signgu_cd | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 (교차 확인) | tourapi_gunsan_all.json lDongSignguCd | TourAPI 원본 JSON에서 contentid로 조회 | 법정동코드 3~5번째 자리. 군산은 130 | 확정(코드 추적) |
| k1_source_sigungu_check | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | tourapi_ldong_regn_cd + tourapi_ldong_signgu_cd, k1_sigungu_code | 두 값의 앞 5자리 비교 | agree, disagree, not_comparable | 확정(코드 추적) |
| k4_created_iso | CSV 텍스트 · 일시 형태 | 0.0% | 71 |  | K4 시간 | created_time ← createdtime | YYYYMMDDHHMMSS → YYYY-MM-DDTHH:MM:SS. 시간대는 붙이지 않음 |  | 확정(코드 추적) |
| k4_created_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | created_time | parse_time_to_iso() 결과 | ok, empty, parse_error | 확정(코드 추적) |
| k4_modified_iso | CSV 텍스트 · 일시 형태 | 0.0% | 64 |  | K4 시간 | modified_time ← modifiedtime | YYYYMMDDHHMMSS → ISO-8601 |  | 확정(코드 추적) |
| k4_modified_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | modified_time | parse_time_to_iso() 결과 | ok, empty, parse_error | 확정(코드 추적) |
| lclsSystm1 | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 (보조) | lclsSystm1 | 값 그대로 | 한국관광공사 신분류체계 대분류 (예: FD 음식, VE 관광지). cat1~3과 별개 체계 | 확정(코드 추적) |
| lclsSystm2 | CSV 텍스트 · 문자열 | 0.0% | 24 |  | K5 분류 (보조) | lclsSystm2 | 값 그대로 | 신분류체계 중분류 | 확정(코드 추적) |
| lclsSystm3 | CSV 텍스트 · 문자열 | 0.0% | 32 |  | K5 분류 (보조) | lclsSystm3 | 값 그대로 | 신분류체계 소분류 | 확정(코드 추적) |
| detail_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 품질 플래그 | detail_status | 값 그대로 | 군산 72건 중 fetched 27건·not_collected 45건 | 확정(코드 추적) |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | source | 값 그대로 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 72 |  | 출처(Provenance) | source_id | 값 그대로 | content_id와 같은 값 | 확정(코드 추적) |
| acc_wheelchair_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_wheelchair_raw ← detailWithTour2.wheelchair | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 예: '대여가능' | 확정(원천 필드) |
| acc_wheelchair_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_wheelchair_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_exit_raw | CSV 텍스트 · 문자열 | 73.6% | 11 |  | 서비스 속성 (무장애) | acc_exit_raw ← detailWithTour2.exit | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 주출입구 턱·출입문 유형 | 확정(원천 필드) |
| acc_exit_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_exit_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_elevator_raw | CSV 텍스트 · 문자열 | 95.8% | 2 |  | 서비스 속성 (무장애) | acc_elevator_raw ← detailWithTour2.elevator | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_elevator_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_elevator_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_parking_raw | CSV 텍스트 · 문자열 | 83.3% | 12 |  | 서비스 속성 (무장애) | acc_parking_raw ← detailWithTour2.parking | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_parking_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_parking_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_restroom_raw | CSV 텍스트 · 문자열 | 81.9% | 10 |  | 서비스 속성 (무장애) | acc_restroom_raw ← detailWithTour2.restroom | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_restroom_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_restroom_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_route_raw | CSV 텍스트 · 문자열 | 68.1% | 10 |  | 서비스 속성 (무장애) | acc_route_raw ← detailWithTour2.route | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 출입구까지의 경사·단차 | 확정(원천 필드) |
| acc_route_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_route_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_room_raw | CSV 텍스트 · 문자열 | 98.6% | 1 |  | 서비스 속성 (무장애) | acc_room_raw ← detailWithTour2.room | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 숙박시설 대상 | 확정(원천 필드) |
| acc_room_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_room_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_ticketoffice_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_ticketoffice_raw ← detailWithTour2.ticketoffice | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_ticketoffice_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_ticketoffice_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_promotion_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_promotion_raw ← detailWithTour2.promotion | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_promotion_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_promotion_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_braileblock_raw | CSV 텍스트 · 문자열 | 86.1% | 9 |  | 서비스 속성 (무장애) | acc_braileblock_raw ← detailWithTour2.braileblock | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_braileblock_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_braileblock_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_brailepromotion_raw | CSV 텍스트 · 문자열 | 95.8% | 2 |  | 서비스 속성 (무장애) | acc_brailepromotion_raw ← detailWithTour2.brailepromotion | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_brailepromotion_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_brailepromotion_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_audioguide_raw | CSV 텍스트 · 문자열 | 98.6% | 1 |  | 서비스 속성 (무장애) | acc_audioguide_raw ← detailWithTour2.audioguide | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_audioguide_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_audioguide_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_videoguide_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_videoguide_raw ← detailWithTour2.videoguide | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 1건만 값 있음 | 확정(원천 필드) |
| acc_videoguide_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_videoguide_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_signguide_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_signguide_raw ← detailWithTour2.signguide | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 | 추정 |
| acc_signguide_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_signguide_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 추정 |
| acc_guidesystem_raw | CSV 텍스트 · 문자열 | 94.4% | 4 |  | 서비스 속성 (무장애) | acc_guidesystem_raw ← detailWithTour2.guidesystem | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 촉지도, 핸드레일 점자 표시 등 | 확정(원천 필드) |
| acc_guidesystem_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_guidesystem_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_guidehuman_raw | CSV 텍스트 · 문자열 | 94.4% | 2 |  | 서비스 속성 (무장애) | acc_guidehuman_raw ← detailWithTour2.guidehuman | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_guidehuman_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_guidehuman_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_helpdog_raw | CSV 텍스트 · 문자열 | 94.4% | 3 |  | 서비스 속성 (무장애) | acc_helpdog_raw ← detailWithTour2.helpdog | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_helpdog_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_helpdog_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_blindhandicapetc_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_blindhandicapetc_raw ← detailWithTour2.blindhandicapetc | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_blindhandicapetc_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_blindhandicapetc_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_hearinghandicapetc_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_hearinghandicapetc_raw ← detailWithTour2.hearinghandicapetc | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_hearinghandicapetc_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_hearinghandicapetc_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_hearingroom_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_hearingroom_raw ← detailWithTour2.hearingroom | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 | 추정 |
| acc_hearingroom_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_hearingroom_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 추정 |
| acc_auditorium_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_auditorium_raw ← detailWithTour2.auditorium | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_auditorium_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_auditorium_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_publictransport_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_publictransport_raw ← detailWithTour2.publictransport | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 버스·지하철 하차 지점과 도보 거리 | 확정(원천 필드) |
| acc_publictransport_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_publictransport_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_stroller_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_stroller_raw ← detailWithTour2.stroller | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_stroller_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_stroller_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_lactationroom_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_lactationroom_raw ← detailWithTour2.lactationroom | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_lactationroom_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_lactationroom_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_babysparechair_raw | CSV 텍스트 · 문자열 | 98.6% | 1 |  | 서비스 속성 (무장애) | acc_babysparechair_raw ← detailWithTour2.babysparechair | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_babysparechair_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_babysparechair_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_infantsfamilyetc_raw | CSV 텍스트 · 문자열 | 91.7% | 5 |  | 서비스 속성 (무장애) | acc_infantsfamilyetc_raw ← detailWithTour2.infantsfamilyetc | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_infantsfamilyetc_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_infantsfamilyetc_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_handicapetc_raw | CSV 텍스트 · 문자열 | 86.1% | 5 |  | 서비스 속성 (무장애) | acc_handicapetc_raw ← detailWithTour2.handicapetc | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 의자식 테이블, 전동보장구 충전기 등 | 확정(원천 필드) |
| acc_handicapetc_available | CSV 텍스트 · True/False | 62.5% | 2 |  | 서비스 속성 (무장애) | acc_handicapetc_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_bigprint_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | acc_bigprint_raw ← detailWithTour2.bigprint | 값 그대로 보존 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 2건만 값 있고 내용이 위치 안내라 명칭과 값의 대응이 약함 | 추정 |
| acc_bigprint_available | CSV 텍스트 · True/False | 62.5% | 1 |  | 서비스 속성 (무장애) | acc_bigprint_available | 값 그대로 보존 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 추정 |

## 군산시 음식점·카페·제과점 (Foodservice, 정제)

식품안전나라 식품접객업 정보(I1200) 중 군산시에서 영업 중인 일반음식점·휴게음식점·제과점.

**데이터셋 기본정보**

- 제공기관: 식품의약품안전처 데이터활용서비스
- 단계: Clean
- 명세 대상 파일: data/clean/foodservice.csv
- 원본(Raw) 파일: data/raw/foodservice/foodservice_gunsan_raw.csv (군산 18,404건), data/raw/foodservice/foodservice_raw.csv (전국)
- 정규화 파일: data/normalized/foodservice_normalized.csv (전국), data/filtered/gunsan/foodservice_gunsan.csv (정제 입력으로는 쓰지 않음)
- 정제(Clean) 파일: data/clean/foodservice.csv, data/clean/foodservice_routable.csv (좌표 유효 5,967건 부분집합, 같은 스키마)
- 전체 레코드 수: 5,975건 (군산 원시 18,404건 중 영업 중·서비스 업종)
- 군산 레코드 수: 전 건 군산
- 컬럼 수: 48개
- PK: content_id (= BSN_LCNS_LEDG_NO)
- 주요 연결키: K1 area_code (전 건 시군구 수준) · K2 lat/lng · K3 addr (시군구까지만) · K4 k4_license_date_iso · K5 category; TourAPI와는 이름+좌표 후보 매칭만 가능
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: 정제는 군산 원시 파일에서 직접 한다. 폐업·서비스 밖 업종은 data/review/foodservice_excluded.csv로 빠진다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| content_id | name | addr | lat | lng | category_source | category |
|---|---|---|---|---|---|---|
| 2002001002178711 | (유)금강장례예식장 | 전북특별자치도 군산시 | 35.983463 | 126.744269 | 일반음식점 | JDT:food |
| 2010001002181518 | (유)베니키아아리울 | 전북특별자치도 군산시 | 35.946327 | 126.561591 | 일반음식점 | JDT:food |
| 2024001000360177 | (유)아웃백스테이크하우스코리아 군산롯데몰점 | 전북특별자치도 군산시 | 35.976413 | 126.739141 | 일반음식점 | JDT:food |
| 2001001002178060 | (유)엠앤제이 | 전북특별자치도 군산시 | 35.977967 | 126.737114 | 일반음식점 | JDT:food |
| 2011001002181683 | (주)쌈촌 | 전북특별자치도 군산시 | 35.966096 | 126.716125 | 일반음식점 | JDT:food |

**컬럼 명세** (48개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| content_id | 장소 고유번호 | 문자열/식별자 (예: 2002001002178711) |
| name | 장소명 (원문) | 문자열 (예: (유)금강장례예식장) |
| name_norm | 정규화 장소명 | 문자열 (예: (유)금강장례예식장) |
| addr | 주소 (원문 정리) | 문자열 (예: 전북특별자치도 군산시) |
| lat | 위도 | 실수 (예: 35.983463) |
| lng | 경도 | 실수 (예: 126.744269) |
| area_code | 법정동코드 (확인된 가장 상세한 수준) | 문자열/코드 (예: 5213000000) |
| category | JDT 분류 개념 ID | 문자열/식별자 (예: JDT:food) |
| tel | 전화번호 | 문자열 (전체 결측 — 값 예시 없음) |
| name_comparison_key | 장소명 비교키 (공백 제거) | 문자열 (예: (유)금강장례예식장) |
| name_parenthetical | 장소명 괄호 안 내용 | 문자열 (예: 일) |
| name_main | 주 명칭 | 문자열 (예: 금강장례예식장) |
| name_legal_suffix | 법인격 표기 | 문자열 (예: (유)) |
| name_facility_suffix | 지점·부속시설 표기 | 문자열 (예: 2호점) |
| addr_norm | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시) |
| k3_addr_type | 주소 유형 | 문자열/범주 (예: sigungu_only) |
| k3_quality_flag | 주소 품질 표시 | 문자열 (전체 결측 — 값 예시 없음) |
| k3_official_validation | 공식 주소 검증 여부 | 문자열/범주 (예: not_validated) |
| k2_status | 좌표 검증 상태 | 문자열/범주 (예: ok) |
| k2_note | 좌표 검증 메모 | 문자열 (예: 좌표 결측) |
| k2_crs_status | 좌표계 확인 수준 | 문자열/범주 (예: assumed_wgs84_unverified) |
| routable | 위치 계산 가능 여부 | 문자열/범주 (Y/N) (예: Y) |
| k1_code_level | 법정동코드 판정 수준 | 문자열/범주 (예: sigungu) |
| k1_match_status | 법정동코드 매칭 상태 | 문자열/범주 (예: PARTIAL) |
| k1_beopjeong_code | 법정동코드 (동·리 수준 확정분) | 문자열/코드 (전체 결측 — 값 예시 없음) |
| k1_sigungu_code | 시군구 법정동코드 | 문자열/코드 (예: 5213000000) |
| k1_matched_name | 매칭된 법정동 전체 명칭 | 문자열 (예: 전북특별자치도 군산시) |
| k1_evidence | 법정동 판정 근거 | 문자열/범주 (예: sigungu_token) |
| k1_note | 법정동 판정 메모 | 문자열 (예: 주소에 법정동명 없음(도로명만 또는 시군구까지)) |
| k1_in_gunsan | 군산시 소재 여부 (주소 기준) | 문자열/범주 (Y/N) (예: Y) |
| category_source | 원천 분류값 | 문자열/범주 (예: 일반음식점) |
| k5_skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:food) |
| k5_skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 음식점) |
| k5_parent | 상위 SKOS 개념 ID | 문자열/식별자 (예: JDT:place) |
| normalized_business_type | 정규화 업종 | 문자열/범주 (예: restaurant) |
| k4_license_date_iso | 인허가일자 (ISO-8601) | 날짜 (예: 2002-05-15) |
| k4_license_date_status | 인허가일자 변환 상태 | 문자열/범주 (예: ok) |
| k4_created_iso | 원천 레코드 생성일시 (ISO-8601) | 일시 (예: 2015-05-23T02:04:58.522229) |
| k4_created_status | 생성일시 변환 상태 | 문자열/범주 (예: ok) |
| k4_last_updated_iso | 원천 레코드 최종 수정일시 (ISO-8601) | 일시 (예: 2024-01-18T18:49:53.645643) |
| k4_last_updated_status | 수정일시 변환 상태 | 문자열/범주 (예: ok) |
| k4_last_updated_bulk | 일괄 갱신 시각 여부 | 문자열/범주 (Y/N) (예: Y) |
| k4_last_updated_note | 수정일시 해석 메모 | 문자열 (예: 다수 업소가 공유하는 일괄 갱신 시각; 개별 업소 수정일로 해석 금지) |
| hygiene_grade | 위생등급 (추정) | 문자열/범주 (예: 적합) |
| pet_allowed | 반려동물 출입 가능 여부 (추정) | 문자열/범주 (Y/N) (예: N) |
| license_no | 인허가번호 | 문자열/식별자 (예: 20020484416) |
| source | 원천 시스템 식별자 | 문자열/범주 (예: FOOD_SAFETY_I1200) |
| source_id | 원천 식별자 | 문자열/식별자 (예: 2002001002178711) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| content_id | CSV 텍스트 · 정수 형태 | 0.0% | 5975 | PK | PK | BSN_LCNS_LEDG_NO | 앞뒤 공백 제거, 문자열 그대로 | 식품접객업 영업 인허가 대장 번호. TourAPI contentid와 다른 체계라 직접 연결되지 않는다 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 5725 |  | 서비스 속성 · 매칭 보조 | BSSH_NM | 값 그대로 | 표시용 이름. 정규화 값으로 덮어쓰지 않음 | 확정(코드 추적) |
| name_norm | CSV 텍스트 · 문자열 | 0.0% | 5725 |  | 매칭 보조 | BSSH_NM | N1+N2: NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 |  | 확정(코드 추적) |
| addr | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 | LOCP_ADDR | NFC·공백 정리만 적용 | 원천이 '전북특별자치도 군산시'까지만 제공해 전 건이 같은 값 | 확정(코드 추적) |
| lat | CSV 텍스트 · 실수 형태 | 0.1% | 4215 |  | K2 좌표 | SITE_Y | float 변환, 국내 범위(33~39) 검증, 위경도 뒤바뀜 교정, 소수 6자리 반올림. 결측이면 빈 값 | 좌표계 확인 수준은 k2_crs_status 참조 | 확정(코드 추적) |
| lng | CSV 텍스트 · 실수 형태 | 0.1% | 4271 |  | K2 좌표 | SITE_X | float 변환, 국내 범위(124~132) 검증, 소수 6자리 반올림. 결측이면 빈 값 |  | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address(): 주소에 적힌 법정동명을 법정동코드표와 대조 | 10자리 법정동코드. EXACT면 동·리 코드, PARTIAL이면 읍·면 또는 시군구 코드(군산시 5213000000)가 들어간다. TourAPI 자체 지역코드(37)가 아니다. 숫자 모양이지만 문자열 | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | INDUTY_NM | 일반음식점→restaurant, 휴게음식점→cafe_or_snack, 제과점영업→bakery로 바꾼 뒤 SKOS 조회 | k5_skos_concept_id와 같은 값. 교안 기본 스키마의 category 자리 | 확정(코드 추적) |
| tel | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | TELNO | 공백 정리 | 원천이 전체 결측 | 확정(코드 추적) |
| name_comparison_key | CSV 텍스트 · 문자열 | 0.0% | 5708 |  | 매칭 보조 | BSSH_NM | N6: name_norm에서 모든 공백 제거 | 이름 매칭 전용 | 확정(코드 추적) |
| name_parenthetical | CSV 텍스트 · 문자열 | 93.8% | 271 |  | 매칭 보조 | BSSH_NM | N3: 첫 번째 괄호 안 문자열 분리 (원문에서 지우지 않음) | 괄호가 없으면 빈 값 | 확정(코드 추적) |
| name_main | CSV 텍스트 · 문자열 | 92.2% | 427 |  | 매칭 보조 | BSSH_NM | 괄호·법인격·지점 표기를 뗀 나머지. 뗀 요소가 하나도 없으면 빈 값 |  | 확정(코드 추적) |
| name_legal_suffix | CSV 텍스트 · 문자열 | 99.5% | 4 |  | 매칭 보조 | BSSH_NM | N4: 이름 앞뒤의 (주)·주식회사·유한회사 등 분리 |  | 확정(코드 추적) |
| name_facility_suffix | CSV 텍스트 · 문자열 | 99.0% | 6 |  | 매칭 보조 | BSSH_NM | N5: 이름 끝의 본점·지점·N호점·주차장 등 분리 |  | 확정(코드 추적) |
| addr_norm | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 | addr | 괄호·쉼표 앞뒤 불필요한 공백 정리. 도로명 자체는 고치지 않음 | K1 판정의 입력 | 확정(코드 추적) |
| k3_addr_type | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | addr_norm | classify_addr_type(): 정규식과 K1 판정 결과로 분류 | jibun(지번), road(도로명), admin_only(읍면동명까지만), sigungu_only(시군구까지만), unknown, missing | 확정(코드 추적) |
| k3_quality_flag | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K3 주소 (품질) | addr_norm | 도로명이 띄어쓰기로 쪼개진 것으로 의심되면 road_name_split_suspected | 문제 없으면 빈 값 | 확정(코드 추적) |
| k3_official_validation | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | (상수) | not_validated 고정 | 도로명주소 API 검증을 하지 않았다는 표시 | 확정(코드 추적) |
| k2_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K2 좌표 (품질) | SITE_Y, SITE_X | validate_and_round_coords() 결과 | ok, missing, out_of_range, parse_error | 확정(코드 추적) |
| k2_note | CSV 텍스트 · 문자열 | 99.9% | 1 |  | K2 좌표 (품질) | (파생) | 문제 내용 기록. 정상이면 빈 값 |  | 확정(코드 추적) |
| k2_crs_status | CSV 텍스트 · 문자열 | 0.1% | 1 |  | K2 좌표 (품질) | (상수) | 좌표가 ok일 때만 기록 | assumed_wgs84_unverified: 값 범위만 WGS84와 맞고 원천의 좌표계 선언은 확인하지 못함 | 확정(코드 추적) |
| routable | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K2 좌표 (품질) | k2_status | k2_status가 ok면 Y, 아니면 N | 거리·경로 계산에 쓸 수 있는 행인지 | 확정(코드 추적) |
| k1_code_level | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | ri, dong, eupmyeon, sigungu, sido 중 area_code가 어느 수준인지 | 확정(코드 추적) |
| k1_match_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | EXACT(동·리 확정), PARTIAL(읍·면 또는 시군구까지만), AMBIGUOUS(후보 복수), UNMATCHED(코드표에 없음), MISSING(주소 없음). EXACT도 공식 주소 API 검증은 아님 | 확정(코드 추적) |
| k1_beopjeong_code | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() — EXACT일 때만 기록 | 동·리 수준 10자리 코드. EXACT가 아니면 빈 값 | 확정(코드 추적) |
| k1_sigungu_code | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() | 시군구 수준 10자리 코드. 군산시는 5213000000 | 확정(코드 추적) |
| k1_matched_name | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 | beopjeongdong_normalized.full_name | area_code에 해당하는 명칭 조회 |  | 확정(코드 추적) |
| k1_evidence | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | jibun_dong_token, jibun_ri_token, road_ref_paren_dong(도로명주소 괄호 안 동명), road_ref_paren_ri, eupmyeon_token, sigungu_token 등 | 확정(코드 추적) |
| k1_note | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | (파생) | scripts/clean/k1_beopjeong.py match_address() | 확정하지 못한 이유 등. EXACT면 대체로 빈 값 | 확정(코드 추적) |
| k1_in_gunsan | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 | k1_sigungu_code | k1_sigungu_code가 5213000000이면 Y, 다르면 N, 없으면 빈 값 |  | 확정(코드 추적) |
| category_source | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | INDUTY_NM | 일반음식점→restaurant, 휴게음식점→cafe_or_snack, 제과점영업→bakery로 바꾼 뒤 SKOS 조회 | SKOS 매핑의 입력값 | 확정(코드 추적) |
| k5_skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회. 없으면 JDT:unmapped | JDT 자체 분류 체계. 외부 공식 표준과의 연결은 없음 | 확정(코드 추적) |
| k5_skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| k5_parent | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 (계층) | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| normalized_business_type | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | INDUTY_NM | BUSINESS_TYPE_MAP 변환 | restaurant, cafe_or_snack, bakery | 확정(코드 추적) |
| k4_license_date_iso | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 3827 |  | K4 시간 | PRMS_DT | YYYYMMDD → YYYY-MM-DD |  | 확정(코드 추적) |
| k4_license_date_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | PRMS_DT | parse_time_to_iso() 결과 |  | 확정(코드 추적) |
| k4_created_iso | CSV 텍스트 · 일시 형태 | 0.0% | 3042 |  | K4 시간 | CRET_DTM | 공백을 T로 바꾸고 소수 초는 원본 자릿수 유지 |  | 확정(코드 추적) |
| k4_created_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | CRET_DTM | parse_time_to_iso() 결과 |  | 확정(코드 추적) |
| k4_last_updated_iso | CSV 텍스트 · 일시 형태 | 0.0% | 2553 |  | K4 시간 | LAST_UPDT_DTM | 공백을 T로 바꾸고 소수 초 유지 | k4_last_updated_bulk가 Y인 행은 개별 업소 수정일로 해석하면 안 됨 | 확정(코드 추적) |
| k4_last_updated_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | LAST_UPDT_DTM | parse_time_to_iso() 결과 |  | 확정(코드 추적) |
| k4_last_updated_bulk | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K4 시간 (품질) | LAST_UPDT_DTM | 가장 흔한 LAST_UPDT_DTM 값이 전체의 20% 이상이면 그 값을 가진 행을 Y |  | 확정(코드 추적) |
| k4_last_updated_note | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K4 시간 (품질) | (파생) | 일괄 갱신 여부에 따라 고정 문구 기록 |  | 확정(코드 추적) |
| hygiene_grade | CSV 텍스트 · 문자열 | 95.2% | 1 |  | 서비스 속성 | HG_LV | 공백 정리 | 값은 '적합'뿐. 원천 HG_LV의 정확한 의미가 미확정 | 추정 |
| pet_allowed | CSV 텍스트 · 문자열 | 93.2% | 2 |  | 서비스 속성 | PET_OUTIN_YN | 공백 정리 | 원천 의미가 추정 상태. 대부분 결측 | 추정 |
| license_no | CSV 텍스트 · 정수 형태 | 0.0% | 5975 |  | 서비스 속성 | LCNS_NO | 공백 정리 |  | 확정(코드 추적) |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정값 FOOD_SAFETY_I1200 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 5975 |  | 출처(Provenance) | BSN_LCNS_LEDG_NO | 값 그대로 | content_id와 같은 값 | 확정(코드 추적) |

## 군산시 반려동물 동반 관광정보 (Pet Tour, 정제)

TourAPI 군산 장소 중 2026-10-06에 조회한 곳의 반려동물 동반 정보. 군산 범위 114건 중 실제 정보가 있는 곳은 4건(AVAILABLE)이고 110건은 NO_DATA다.

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Clean
- 명세 대상 파일: data/clean/pet_tour.csv
- 원본(Raw) 파일: data/raw/tourapi/pet/pet_tour_gunsan_raw.json
- 정규화 파일: data/normalized/tourapi_gunsan_pet_normalized.json
- 정제(Clean) 파일: data/clean/pet_tour.csv
- 전체 레코드 수: 114건
- 군산 레코드 수: 114건 (2026-10-06 조회 115건 중 군산 범위)
- 컬럼 수: 52개
- PK: content_id (= TourAPI contentid)
- 주요 연결키: K1 area_code · K2 lat/lng · K3 addr · K4 없음 · K5 category; content_id로 TourAPI와 직접 연결
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: TourAPI 군산 장소에 대해 detailPetTour2를 조회한 보조 데이터. 이름·주소·좌표는 TourAPI에서 복사했다. 범위 복구로 추가된 장소는 아직 조회하지 않았다(data/review/detail_collection_targets.csv).

> NO_DATA는 동반 불가가 아니라 정보 미등록이다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| content_id | name | addr | pet_data_status | pet_allowed | acmpy_type |
|---|---|---|---|---|---|
| 2568281 | 갈비스토리 | 전북특별자치도 군산시 하나운1길 15 (나운동) | NO_DATA |  |  |
| 2569871 | 게스트하우스 소설여행 | 전북특별자치도 군산시 월명로 516-1 (신흥동) | NO_DATA |  |  |
| 2605528 | 경암동 철길마을 | 전북특별자치도 군산시 경촌4길 14 (경암동) | AVAILABLE | True | 전구역 동반가능 |
| 133561 | 계곡가든꽃게장 | 전북특별자치도 군산시 개정면 금강로 470 | NO_DATA |  |  |
| 2703743 | 고군산대교 | 전북특별자치도 군산시 옥도면 | NO_DATA |  |  |

**컬럼 명세** (52개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| content_id | 장소 고유번호 | 문자열/식별자 (예: 2568281) |
| name | 장소명 (원문) | 문자열 (예: 갈비스토리) |
| name_norm | 정규화 장소명 | 문자열 (예: 갈비스토리) |
| addr | 주소 (원문 정리) | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| lat | 위도 | 실수 (예: 35.967925) |
| lng | 경도 | 실수 (예: 126.698206) |
| area_code | 법정동코드 (확인된 가장 상세한 수준) | 문자열/코드 (예: 5213014400) |
| category | JDT 분류 개념 ID | 문자열/식별자 (예: JDT:food) |
| tel | 전화번호 | 문자열 (전체 결측 — 값 예시 없음) |
| name_comparison_key | 장소명 비교키 (공백 제거) | 문자열 (예: 갈비스토리) |
| name_parenthetical | 장소명 괄호 안 내용 | 문자열 (예: 히로쓰 가옥) |
| name_main | 주 명칭 | 문자열 (예: 군산 신흥동 일본식가옥) |
| name_legal_suffix | 법인격 표기 | 문자열 (전체 결측 — 값 예시 없음) |
| name_facility_suffix | 지점·부속시설 표기 | 문자열 (예: 지점) |
| addr_norm | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| k3_addr_type | 주소 유형 | 문자열/범주 (예: road) |
| k3_quality_flag | 주소 품질 표시 | 문자열 (전체 결측 — 값 예시 없음) |
| k3_official_validation | 공식 주소 검증 여부 | 문자열/범주 (예: not_validated) |
| k2_status | 좌표 검증 상태 | 문자열/범주 (예: ok) |
| k2_note | 좌표 검증 메모 | 문자열 (전체 결측 — 값 예시 없음) |
| k2_crs_status | 좌표계 확인 수준 | 문자열/범주 (예: declared_wgs84) |
| routable | 위치 계산 가능 여부 | 문자열/범주 (Y/N) (예: Y) |
| k1_code_level | 법정동코드 판정 수준 | 문자열/범주 (예: dong) |
| k1_match_status | 법정동코드 매칭 상태 | 문자열/범주 (예: EXACT) |
| k1_beopjeong_code | 법정동코드 (동·리 수준 확정분) | 문자열/코드 (예: 5213014400) |
| k1_sigungu_code | 시군구 법정동코드 | 문자열/코드 (예: 5213000000) |
| k1_matched_name | 매칭된 법정동 전체 명칭 | 문자열 (예: 전북특별자치도 군산시 나운동) |
| k1_evidence | 법정동 판정 근거 | 문자열/범주 (예: road_ref_paren_dong) |
| k1_note | 법정동 판정 메모 | 문자열 (예: 읍·면까지만 확인(리 미상)) |
| k1_in_gunsan | 군산시 소재 여부 (주소 기준) | 문자열/범주 (Y/N) (예: Y) |
| category_source | 원천 분류값 | 문자열/범주 (예: food) |
| k5_skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:food) |
| k5_skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 음식점) |
| k5_parent | 상위 SKOS 개념 ID | 문자열/식별자 (예: JDT:place) |
| tourapi_ldong_regn_cd | TourAPI 원천의 법정동 시도 코드 | 문자열/코드 (예: 52) |
| tourapi_ldong_signgu_cd | TourAPI 원천의 법정동 시군구 코드 | 문자열/코드 (예: 130) |
| k1_source_sigungu_check | 원천 시군구 코드와 주소 기반 K1의 일치 여부 | 문자열/범주 (예: agree) |
| k4_status | 시간 속성 상태 | 문자열/범주 (예: no_time_field) |
| pet_data_status | 반려동물 정보 등록 상태 | 문자열/범주 (예: NO_DATA) |
| pet_data_note | 반려동물 정보 해석 메모 | 문자열 (예: NO_DATA는 동반 불가 확정이 아님; 미확인 상태) |
| pet_allowed | 반려동물 동반 가능 여부 | 불리언(결측 허용) (예: True) |
| acmpy_type | 동반 유형 | 문자열 (예: 전구역 동반가능) |
| acmpy_psbl_cpam | 동반 가능 동물 | 문자열 (예: 전 견종 동반 가능) |
| acmpy_need_mtr | 동반 시 필요사항 | 문자열 (예: 목줄 착용) |
| etc_acmpy_info | 기타 동반 정보 | 문자열 (예: - 맹견의 경우, 입마개 착용 필수 ⏎ - 배변봉투 지참 및 배변처리 필수) |
| rela_poses_fclty | 관련 구비 시설 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_purc_prdlst | 관련 구매 가능 품목 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_rntl_prdlst | 관련 대여 가능 품목 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_frnsh_prdlst | 관련 비치 품목 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_acdnt_risk_mtr | 관련 사고 대비사항 | 문자열 (전체 결측 — 값 예시 없음) |
| source | 원천 시스템 식별자 | 문자열/범주 (예: TOUR_API) |
| source_id | 원천 식별자 | 문자열/식별자 (예: 2568281) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| content_id | CSV 텍스트 · 정수 형태 | 0.0% | 114 | PK | PK | contentid | 앞뒤 공백 제거, 문자열 그대로 | 한국관광공사 contentid. TourAPI·Accessibility와 같은 값으로 직접 연결된다 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 114 |  | 서비스 속성 · 매칭 보조 | name | 값 그대로 | 표시용 이름. 정규화 값으로 덮어쓰지 않음 | 확정(코드 추적) |
| name_norm | CSV 텍스트 · 문자열 | 0.0% | 114 |  | 매칭 보조 | name | N1+N2: NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 |  | 확정(코드 추적) |
| addr | CSV 텍스트 · 문자열 | 0.0% | 110 |  | K3 주소 | address | NFC·공백 정리만 적용 |  | 확정(코드 추적) |
| lat | CSV 텍스트 · 실수 형태 | 0.0% | 114 |  | K2 좌표 | latitude | float 변환, 국내 범위(33~39) 검증, 위경도 뒤바뀜 교정, 소수 6자리 반올림. 결측이면 빈 값 | 좌표계 확인 수준은 k2_crs_status 참조 | 확정(코드 추적) |
| lng | CSV 텍스트 · 실수 형태 | 0.0% | 114 |  | K2 좌표 | longitude | float 변환, 국내 범위(124~132) 검증, 소수 6자리 반올림. 결측이면 빈 값 |  | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 0.0% | 33 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address(): 주소에 적힌 법정동명을 법정동코드표와 대조 | 10자리 법정동코드. EXACT면 동·리 코드, PARTIAL이면 읍·면 또는 시군구 코드(군산시 5213000000)가 들어간다. TourAPI 자체 지역코드(37)가 아니다. 숫자 모양이지만 문자열 | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | normalized_category | normalized_category 값을 그대로 사용 | k5_skos_concept_id와 같은 값. 교안 기본 스키마의 category 자리 | 확정(코드 추적) |
| tel | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (상수) | 공백 정리 | 정제 스크립트가 빈 값으로 고정 | 확정(코드 추적) |
| name_comparison_key | CSV 텍스트 · 문자열 | 0.0% | 114 |  | 매칭 보조 | name | N6: name_norm에서 모든 공백 제거 | 이름 매칭 전용 | 확정(코드 추적) |
| name_parenthetical | CSV 텍스트 · 문자열 | 88.6% | 7 |  | 매칭 보조 | name | N3: 첫 번째 괄호 안 문자열 분리 (원문에서 지우지 않음) | 괄호가 없으면 빈 값 | 확정(코드 추적) |
| name_main | CSV 텍스트 · 문자열 | 86.8% | 15 |  | 매칭 보조 | name | 괄호·법인격·지점 표기를 뗀 나머지. 뗀 요소가 하나도 없으면 빈 값 |  | 확정(코드 추적) |
| name_legal_suffix | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 매칭 보조 | name | N4: 이름 앞뒤의 (주)·주식회사·유한회사 등 분리 |  | 확정(코드 추적) |
| name_facility_suffix | CSV 텍스트 · 문자열 | 97.4% | 2 |  | 매칭 보조 | name | N5: 이름 끝의 본점·지점·N호점·주차장 등 분리 |  | 확정(코드 추적) |
| addr_norm | CSV 텍스트 · 문자열 | 0.0% | 110 |  | K3 주소 | addr | 괄호·쉼표 앞뒤 불필요한 공백 정리. 도로명 자체는 고치지 않음 | K1 판정의 입력 | 확정(코드 추적) |
| k3_addr_type | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K3 주소 (품질) | addr_norm | classify_addr_type(): 정규식과 K1 판정 결과로 분류 | jibun(지번), road(도로명), admin_only(읍면동명까지만), sigungu_only(시군구까지만), unknown, missing | 확정(코드 추적) |
| k3_quality_flag | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K3 주소 (품질) | addr_norm | 도로명이 띄어쓰기로 쪼개진 것으로 의심되면 road_name_split_suspected | 문제 없으면 빈 값 | 확정(코드 추적) |
| k3_official_validation | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | (상수) | not_validated 고정 | 도로명주소 API 검증을 하지 않았다는 표시 | 확정(코드 추적) |
| k2_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | latitude, longitude | validate_and_round_coords() 결과 | ok, missing, out_of_range, parse_error | 확정(코드 추적) |
| k2_note | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K2 좌표 (품질) | (파생) | 문제 내용 기록. 정상이면 빈 값 |  | 확정(코드 추적) |
| k2_crs_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | (상수) | 좌표가 ok일 때만 기록 | declared_wgs84: 원천 명세가 WGS84로 명시 | 확정(코드 추적) |
| routable | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | k2_status | k2_status가 ok면 Y, 아니면 N | 거리·경로 계산에 쓸 수 있는 행인지 | 확정(코드 추적) |
| k1_code_level | CSV 텍스트 · 문자열 | 0.0% | 4 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | ri, dong, eupmyeon, sigungu, sido 중 area_code가 어느 수준인지 | 확정(코드 추적) |
| k1_match_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | EXACT(동·리 확정), PARTIAL(읍·면 또는 시군구까지만), AMBIGUOUS(후보 복수), UNMATCHED(코드표에 없음), MISSING(주소 없음). EXACT도 공식 주소 API 검증은 아님 | 확정(코드 추적) |
| k1_beopjeong_code | CSV 텍스트 · 정수 형태 | 51.7% | 24 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() — EXACT일 때만 기록 | 동·리 수준 10자리 코드. EXACT가 아니면 빈 값 | 확정(코드 추적) |
| k1_sigungu_code | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() | 시군구 수준 10자리 코드. 군산시는 5213000000 | 확정(코드 추적) |
| k1_matched_name | CSV 텍스트 · 문자열 | 0.0% | 33 |  | K1 행정구역 | beopjeongdong_normalized.full_name | area_code에 해당하는 명칭 조회 |  | 확정(코드 추적) |
| k1_evidence | CSV 텍스트 · 문자열 | 0.0% | 5 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | jibun_dong_token, jibun_ri_token, road_ref_paren_dong(도로명주소 괄호 안 동명), road_ref_paren_ri, eupmyeon_token, sigungu_token 등 | 확정(코드 추적) |
| k1_note | CSV 텍스트 · 문자열 | 48.2% | 2 |  | K1 행정구역 (품질) | (파생) | scripts/clean/k1_beopjeong.py match_address() | 확정하지 못한 이유 등. EXACT면 대체로 빈 값 | 확정(코드 추적) |
| k1_in_gunsan | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 | k1_sigungu_code | k1_sigungu_code가 5213000000이면 Y, 다르면 N, 없으면 빈 값 |  | 확정(코드 추적) |
| category_source | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | normalized_category | normalized_category 값을 그대로 사용 | SKOS 매핑의 입력값 | 확정(코드 추적) |
| k5_skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회. 없으면 JDT:unmapped | JDT 자체 분류 체계. 외부 공식 표준과의 연결은 없음 | 확정(코드 추적) |
| k5_skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| k5_parent | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (계층) | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| tourapi_ldong_regn_cd | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 (교차 확인) | tourapi_gunsan_all.json lDongRegnCd | TourAPI 원본 JSON에서 contentid로 조회 | 법정동코드 앞 2자리. 군산은 52 | 확정(코드 추적) |
| tourapi_ldong_signgu_cd | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 (교차 확인) | tourapi_gunsan_all.json lDongSignguCd | TourAPI 원본 JSON에서 contentid로 조회 | 법정동코드 3~5번째 자리. 군산은 130 | 확정(코드 추적) |
| k1_source_sigungu_check | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | tourapi_ldong_regn_cd + tourapi_ldong_signgu_cd, k1_sigungu_code | 두 값의 앞 5자리 비교 | agree, disagree, not_comparable | 확정(코드 추적) |
| k4_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | (상수) | no_time_field 고정 | Pet Tour 원천에 시간 속성이 없다는 표시 | 확정(코드 추적) |
| pet_data_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 품질 플래그 | pet_data_status | 값 그대로 | AVAILABLE 4건, NO_DATA 111건 | 확정(코드 추적) |
| pet_data_note | CSV 텍스트 · 문자열 | 3.5% | 1 |  | 품질 플래그 | pet_data_status | NO_DATA면 고정 문구 기록 | NO_DATA는 동반 불가 확정이 아니라 미확인 | 확정(코드 추적) |
| pet_allowed | CSV 텍스트 · True/False | 96.5% | 1 |  | 서비스 속성 | pet_allowed ← acmpyTypeCd 외 | JSON 값을 문자열로 기록 (null은 빈 값) | null은 확정 불가 | 확정(코드 추적) |
| acmpy_type | CSV 텍스트 · 문자열 | 96.5% | 2 |  | 서비스 속성 | acmpy_type ← acmpyTypeCd | JSON 값을 문자열로 기록 (null은 빈 값) | 예: 전구역 동반가능, 일부구역 동반가능 | 확정(코드 추적) |
| acmpy_psbl_cpam | CSV 텍스트 · 문자열 | 98.2% | 2 |  | 서비스 속성 | acmpy_psbl_cpam ← acmpyPsblCpam | JSON 값을 문자열로 기록 (null은 빈 값) |  | 확정(코드 추적) |
| acmpy_need_mtr | CSV 텍스트 · 문자열 | 98.2% | 2 |  | 서비스 속성 | acmpy_need_mtr ← acmpyNeedMtr | JSON 값을 문자열로 기록 (null은 빈 값) | 목줄, 입마개 등 | 확정(코드 추적) |
| etc_acmpy_info | CSV 텍스트 · 문자열 | 98.2% | 1 |  | 서비스 속성 | etc_acmpy_info ← etcAcmpyInfo | JSON 값을 문자열로 기록 (null은 빈 값) |  | 확정(코드 추적) |
| rela_poses_fclty | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | rela_poses_fclty ← relaPosesFclty | JSON 값을 문자열로 기록 (null은 빈 값) | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_purc_prdlst | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | rela_purc_prdlst ← relaPurcPrdlst | JSON 값을 문자열로 기록 (null은 빈 값) | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_rntl_prdlst | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | rela_rntl_prdlst ← relaRntlPrdlst | JSON 값을 문자열로 기록 (null은 빈 값) | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_frnsh_prdlst | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | rela_frnsh_prdlst ← relaFrnshPrdlst | JSON 값을 문자열로 기록 (null은 빈 값) | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_acdnt_risk_mtr | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | rela_acdnt_risk_mtr ← relaAcdntRiskMtr | JSON 값을 문자열로 기록 (null은 빈 값) | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | source | 값 그대로 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 114 |  | 출처(Provenance) | contentid | 값 그대로 | content_id와 같은 값 | 확정(코드 추적) |

## 군산시 주차장 (정제)

군산시 공영주차장 176곳의 위치, 유형, 구획 수, 운영시간, 요금 구분, 장애인 주차구역 보유 여부.

**데이터셋 기본정보**

- 제공기관: 전북특별자치도 군산시 (공공데이터포털 표기. 원천 URL은 파일에 기록되어 있지 않아 미확인)
- 단계: Clean
- 명세 대상 파일: data/clean/parking.csv
- 원본(Raw) 파일: 저장소에 없음
- 정규화 파일: data/normalized/parking_gunsan_normalized.csv
- 정제(Clean) 파일: data/clean/parking.csv
- 전체 레코드 수: 176건
- 군산 레코드 수: 176건 (전 건 군산)
- 컬럼 수: 65개
- PK: content_id (= parking_id, JDT 대리키)
- 주요 연결키: K1 area_code · K2 lat/lng · K3 addr · K4 k4_data_ref_date_iso · K5 category; 관광지·음식점과는 lat/lng 거리로만 연결 (data/mapped/parking_nearby_candidates.csv)
- 수집·갱신일: 수집일 미기록 (데이터 기준일자 2026-04-17)
- 라이선스: 파일에 미기재(확인 필요)
- 원천 데이터와의 관계: 독립된 시설 데이터셋. 관광지의 속성이 아니다.

> 주차장 고유 식별자는 `content_id`다. 원천 `source_id`(주차장관리번호)는 4개 번호가 중복이라 PK로 쓸 수 없다.
> 요금 금액 컬럼(`base_fee` 등 8개)은 원천이 전부 비어 있다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| content_id | name | addr | lat | lng | parking_type | capacity | fee_type | disabled_parking |
|---|---|---|---|---|---|---|---|---|
| PARK-0001 | 조촌동 3 | 전북특별자치도 군산시 진포로 142 (경장동 ) | 35.971243 | 126.733639 | 노상 | 16 | 무료 | N |
| PARK-0002 | 중앙동 1 | 전북특별자치도 군산시 서래로 10 (금암동 ) | 35.986091 | 126.721485 | 노상 | 79 | 무료 | N |
| PARK-0003 | 중앙동 2 | 전북특별자치도 군산시 신영1길 26 (평화동 ) | 35.984343 | 126.718754 | 노상 | 22 | 무료 | N |
| PARK-0004 | 중앙동 3 | 전북특별자치도 군산시 서래안2길 13-2 (중동 ) | 35.982673 | 126.726151 | 노상 | 52 | 무료 | N |
| PARK-0005 | 해신동 1 | 전북특별자치도 군산시 해망로 425-3 (해망동 ) | 35.986989 | 126.695008 | 노상 | 181 | 무료 | N |

**컬럼 명세** (65개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| content_id | 장소 고유번호 | 문자열/식별자 (예: PARK-0001) |
| name | 장소명 (원문) | 문자열 (예: 조촌동 3) |
| name_norm | 정규화 장소명 | 문자열 (예: 조촌동 3) |
| addr | 주소 (원문 정리) | 문자열 (예: 전북특별자치도 군산시 진포로 142 (경장동 )) |
| lat | 위도 | 실수 (예: 35.971243) |
| lng | 경도 | 실수 (예: 126.733639) |
| area_code | 법정동코드 (확인된 가장 상세한 수준) | 문자열/코드 (예: 5213013500) |
| category | JDT 분류 개념 ID | 문자열/식별자 (예: JDT:parking_on_street) |
| tel | 전화번호 | 문자열 (예: 063-454-**** · 개인정보 보호를 위해 마스킹/형식만 표기) |
| name_comparison_key | 장소명 비교키 (공백 제거) | 문자열 (예: 조촌동3) |
| name_parenthetical | 장소명 괄호 안 내용 | 문자열 (예: 흥남동 5) |
| name_main | 주 명칭 | 문자열 (예: 청암산) |
| name_legal_suffix | 법인격 표기 | 문자열 (전체 결측 — 값 예시 없음) |
| name_facility_suffix | 지점·부속시설 표기 | 문자열 (예: 주차장) |
| addr_norm | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시 진포로 142 (경장동)) |
| k3_addr_type | 주소 유형 | 문자열/범주 (예: road) |
| k3_quality_flag | 주소 품질 표시 | 문자열 (예: road_name_split_suspected) |
| k3_official_validation | 공식 주소 검증 여부 | 문자열/범주 (예: not_validated) |
| k2_status | 좌표 검증 상태 | 문자열/범주 (예: ok) |
| k2_note | 좌표 검증 메모 | 문자열 (예: 좌표 결측) |
| k2_crs_status | 좌표계 확인 수준 | 문자열/범주 (예: assumed_wgs84_unverified) |
| routable | 위치 계산 가능 여부 | 문자열/범주 (Y/N) (예: Y) |
| k1_code_level | 법정동코드 판정 수준 | 문자열/범주 (예: dong) |
| k1_match_status | 법정동코드 매칭 상태 | 문자열/범주 (예: EXACT) |
| k1_beopjeong_code | 법정동코드 (동·리 수준 확정분) | 문자열/코드 (예: 5213013500) |
| k1_sigungu_code | 시군구 법정동코드 | 문자열/코드 (예: 5213000000) |
| k1_matched_name | 매칭된 법정동 전체 명칭 | 문자열 (예: 전북특별자치도 군산시 경장동) |
| k1_evidence | 법정동 판정 근거 | 문자열/범주 (예: road_ref_paren_dong) |
| k1_note | 법정동 판정 메모 | 문자열 (예: 주소에 법정동명 없음(도로명만 또는 시군구까지)) |
| k1_in_gunsan | 군산시 소재 여부 (주소 기준) | 문자열/범주 (Y/N) (예: Y) |
| category_source | 원천 분류값 | 문자열/범주 (예: 노상) |
| k5_skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:parking_on_street) |
| k5_skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 노상주차장) |
| k5_parent | 상위 SKOS 개념 ID | 문자열/식별자 (예: JDT:parking) |
| parking_division | 주차장 구분 | 문자열/범주 (예: 공영) |
| parking_type | 주차장 유형 | 문자열/범주 (예: 노상) |
| capacity | 주차 구획 수 (면수) | 정수 (예: 16) |
| grade | 급지 구분 | 문자열/범주 (예: 기타) |
| rotation_rule | 부제 시행 구분 | 문자열/범주 (예: 미시행) |
| open_days | 운영 요일 | 문자열 (예: 평일+토요일+공휴일) |
| weekday_open | 평일 운영 시작 시각 | 시각 (HH:MM) (예: 00:00) |
| weekday_close | 평일 운영 종료 시각 | 시각 (HH:MM) (예: 23:59) |
| saturday_open | 토요일 운영 시작 시각 | 시각 (HH:MM) (예: 00:00) |
| saturday_close | 토요일 운영 종료 시각 | 시각 (HH:MM) (예: 23:59) |
| holiday_open | 공휴일 운영 시작 시각 | 시각 (HH:MM) (예: 00:00) |
| holiday_close | 공휴일 운영 종료 시각 | 시각 (HH:MM) (예: 23:59) |
| fee_type | 요금 정보 (무료/유료) | 문자열/범주 (예: 무료) |
| base_time_min | 주차 기본 시간 (분) | 정수 (예: 0) |
| base_fee | 주차 기본 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| add_unit_time_min | 추가 단위 시간 (분) | 정수 (전체 결측 — 값 예시 없음) |
| add_unit_fee | 추가 단위 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| day_ticket_hours | 1일 주차권 요금 적용 시간 | 정수 (전체 결측 — 값 예시 없음) |
| day_ticket_fee | 1일 주차권 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| monthly_fee | 월 정기권 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| payment_method | 결제 방법 | 문자열 (전체 결측 — 값 예시 없음) |
| remarks | 특기 사항 | 문자열 (전체 결측 — 값 예시 없음) |
| manager_name | 관리 기관명 | 문자열 (예: 전북특별자치도 군산시청) |
| disabled_parking | 장애인 전용 주차구역 보유 여부 | 문자열/범주 (Y/N) (예: N) |
| k4_data_ref_date_iso | 데이터 기준일자 (ISO-8601) | 날짜 (예: 2026-04-17) |
| k4_data_ref_date_status | 기준일자 변환 상태 | 문자열/범주 (예: ok) |
| k4_hours_format_status | 운영시각 형식 검사 결과 | 문자열/범주 (예: ok) |
| quality_flags | 품질 표시 목록 | 문자열 (세미콜론 구분) (예: same_address_and_coord_as_other_lot) |
| source | 원천 시스템 식별자 | 문자열/범주 (예: PUBLIC_DATA_PORTAL) |
| source_id | 주차장관리번호 (원천) | 문자열/식별자 (예: 307-1-000034) |
| source_id_unique | 원천 식별자 고유 여부 | 문자열/범주 (Y/N) (예: Y) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| content_id | CSV 텍스트 · 문자열 | 0.0% | 176 | PK | PK | parking_id | 앞뒤 공백 제거, 문자열 그대로 | 입력 파일의 대리키(PARK-0001~). 주차장 자체 식별자이며 관광지·음식점과 잇는 키가 아니다. 장소와의 연결은 좌표(lat, lng) 거리로 한다 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 137 |  | 서비스 속성 · 매칭 보조 | name | 값 그대로 | 표시용 이름. 정규화 값으로 덮어쓰지 않음 | 확정(코드 추적) |
| name_norm | CSV 텍스트 · 문자열 | 0.0% | 137 |  | 매칭 보조 | name | N1+N2: NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 |  | 확정(코드 추적) |
| addr | CSV 텍스트 · 문자열 | 0.0% | 173 |  | K3 주소 | address | NFC·공백 정리만 적용 |  | 확정(코드 추적) |
| lat | CSV 텍스트 · 실수 형태 | 0.6% | 172 |  | K2 좌표 | latitude | float 변환, 국내 범위(33~39) 검증, 위경도 뒤바뀜 교정, 소수 6자리 반올림. 결측이면 빈 값 | 좌표계 확인 수준은 k2_crs_status 참조 | 확정(코드 추적) |
| lng | CSV 텍스트 · 실수 형태 | 0.6% | 172 |  | K2 좌표 | longitude | float 변환, 국내 범위(124~132) 검증, 소수 6자리 반올림. 결측이면 빈 값 |  | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 0.0% | 56 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address(): 주소에 적힌 법정동명을 법정동코드표와 대조 | 10자리 법정동코드. EXACT면 동·리 코드, PARTIAL이면 읍·면 또는 시군구 코드(군산시 5213000000)가 들어간다. TourAPI 자체 지역코드(37)가 아니다. 숫자 모양이지만 문자열 | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | 주차장유형 | 노외·노상 값을 그대로 SKOS 조회 키로 사용 | k5_skos_concept_id와 같은 값. 교안 기본 스키마의 category 자리 | 확정(코드 추적) |
| tel | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | 전화번호 | 공백 정리 | 관리 기관(군산시청) 대표번호. 전 건 같은 값 | 확정(코드 추적) |
| name_comparison_key | CSV 텍스트 · 문자열 | 0.0% | 137 |  | 매칭 보조 | name | N6: name_norm에서 모든 공백 제거 | 이름 매칭 전용 | 확정(코드 추적) |
| name_parenthetical | CSV 텍스트 · 문자열 | 98.9% | 2 |  | 매칭 보조 | name | N3: 첫 번째 괄호 안 문자열 분리 (원문에서 지우지 않음) | 괄호가 없으면 빈 값 | 확정(코드 추적) |
| name_main | CSV 텍스트 · 문자열 | 96.6% | 5 |  | 매칭 보조 | name | 괄호·법인격·지점 표기를 뗀 나머지. 뗀 요소가 하나도 없으면 빈 값 |  | 확정(코드 추적) |
| name_legal_suffix | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 매칭 보조 | name | N4: 이름 앞뒤의 (주)·주식회사·유한회사 등 분리 |  | 확정(코드 추적) |
| name_facility_suffix | CSV 텍스트 · 문자열 | 96.6% | 1 |  | 매칭 보조 | name | N5: 이름 끝의 본점·지점·N호점·주차장 등 분리 |  | 확정(코드 추적) |
| addr_norm | CSV 텍스트 · 문자열 | 0.0% | 173 |  | K3 주소 | addr | 괄호·쉼표 앞뒤 불필요한 공백 정리. 도로명 자체는 고치지 않음 | K1 판정의 입력 | 확정(코드 추적) |
| k3_addr_type | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K3 주소 (품질) | addr_norm | classify_addr_type(): 정규식과 K1 판정 결과로 분류 | jibun(지번), road(도로명), admin_only(읍면동명까지만), sigungu_only(시군구까지만), unknown, missing | 확정(코드 추적) |
| k3_quality_flag | CSV 텍스트 · 문자열 | 89.8% | 1 |  | K3 주소 (품질) | addr_norm | 도로명이 띄어쓰기로 쪼개진 것으로 의심되면 road_name_split_suspected | 문제 없으면 빈 값 | 확정(코드 추적) |
| k3_official_validation | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | (상수) | not_validated 고정 | 도로명주소 API 검증을 하지 않았다는 표시 | 확정(코드 추적) |
| k2_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K2 좌표 (품질) | latitude, longitude | validate_and_round_coords() 결과 | ok, missing, out_of_range, parse_error | 확정(코드 추적) |
| k2_note | CSV 텍스트 · 문자열 | 99.4% | 1 |  | K2 좌표 (품질) | (파생) | 문제 내용 기록. 정상이면 빈 값 |  | 확정(코드 추적) |
| k2_crs_status | CSV 텍스트 · 문자열 | 0.6% | 1 |  | K2 좌표 (품질) | (상수) | 좌표가 ok일 때만 기록 | assumed_wgs84_unverified: 값 범위만 WGS84와 맞고 원천의 좌표계 선언은 확인하지 못함 | 확정(코드 추적) |
| routable | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K2 좌표 (품질) | k2_status | k2_status가 ok면 Y, 아니면 N | 거리·경로 계산에 쓸 수 있는 행인지 | 확정(코드 추적) |
| k1_code_level | CSV 텍스트 · 문자열 | 0.0% | 4 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | ri, dong, eupmyeon, sigungu, sido 중 area_code가 어느 수준인지 | 확정(코드 추적) |
| k1_match_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | EXACT(동·리 확정), PARTIAL(읍·면 또는 시군구까지만), AMBIGUOUS(후보 복수), UNMATCHED(코드표에 없음), MISSING(주소 없음). EXACT도 공식 주소 API 검증은 아님 | 확정(코드 추적) |
| k1_beopjeong_code | CSV 텍스트 · 정수 형태 | 5.7% | 54 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() — EXACT일 때만 기록 | 동·리 수준 10자리 코드. EXACT가 아니면 빈 값 | 확정(코드 추적) |
| k1_sigungu_code | CSV 텍스트 · 정수 형태 | 0.0% | 1 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() | 시군구 수준 10자리 코드. 군산시는 5213000000 | 확정(코드 추적) |
| k1_matched_name | CSV 텍스트 · 문자열 | 0.0% | 56 |  | K1 행정구역 | beopjeongdong_normalized.full_name | area_code에 해당하는 명칭 조회 |  | 확정(코드 추적) |
| k1_evidence | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | jibun_dong_token, jibun_ri_token, road_ref_paren_dong(도로명주소 괄호 안 동명), road_ref_paren_ri, eupmyeon_token, sigungu_token 등 | 확정(코드 추적) |
| k1_note | CSV 텍스트 · 문자열 | 94.3% | 2 |  | K1 행정구역 (품질) | (파생) | scripts/clean/k1_beopjeong.py match_address() | 확정하지 못한 이유 등. EXACT면 대체로 빈 값 | 확정(코드 추적) |
| k1_in_gunsan | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 | k1_sigungu_code | k1_sigungu_code가 5213000000이면 Y, 다르면 N, 없으면 빈 값 |  | 확정(코드 추적) |
| category_source | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | 주차장유형 | 노외·노상 값을 그대로 SKOS 조회 키로 사용 | SKOS 매핑의 입력값 | 확정(코드 추적) |
| k5_skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회. 없으면 JDT:unmapped | JDT 자체 분류 체계. 외부 공식 표준과의 연결은 없음 | 확정(코드 추적) |
| k5_skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| k5_parent | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (계층) | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| parking_division | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (보조) | 주차장구분 | 공백 정리 후 값 그대로 | 전 건 '공영' | 확정(코드 추적) |
| parking_type | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | 주차장유형 | 공백 정리 후 값 그대로 | 노외 / 노상 | 확정(코드 추적) |
| capacity | CSV 텍스트 · 정수 형태 | 0.0% | 96 |  | 서비스 속성 | 주차구획수 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| grade | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | 급지구분 | 공백 정리 후 값 그대로 | 전 건 '기타' | 확정(코드 추적) |
| rotation_rule | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | 부제시행구분 | 공백 정리 후 값 그대로 | 전 건 '미시행' | 확정(코드 추적) |
| open_days | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (운영) | 운영요일 | 공백 정리 후 값 그대로 | 전 건 '평일+토요일+공휴일' | 확정(코드 추적) |
| weekday_open | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | 평일운영시작시각 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| weekday_close | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | 평일운영종료시각 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| saturday_open | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | 토요일운영시작시각 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| saturday_close | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | 토요일운영종료시각 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| holiday_open | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | 공휴일운영시작시각 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| holiday_close | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | 공휴일운영종료시각 | 공백 정리 후 값 그대로 |  | 확정(코드 추적) |
| fee_type | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 서비스 속성 | 요금정보 | 공백 정리 후 값 그대로 | 무료 174건, 유료 2건 | 확정(코드 추적) |
| base_time_min | CSV 텍스트 · 정수 형태 | 0.0% | 2 |  | 서비스 속성 | 주차기본시간 | 공백 정리 후 값 그대로 | 무료는 0, 유료 2건은 60. 단위(분)는 표준데이터 정의 기준 추정 | 확정(코드 추적) |
| base_fee | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 주차기본요금 | 공백 정리 후 값 그대로 | 전체 결측. 유료 2건도 금액이 없음 | 확정(코드 추적) |
| add_unit_time_min | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 추가단위시간 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| add_unit_fee | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 추가단위요금 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| day_ticket_hours | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 1일주차권요금적용시간 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| day_ticket_fee | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 1일주차권요금 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| monthly_fee | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 월정기권요금 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| payment_method | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 결제방법 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| remarks | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | 특기사항 | 공백 정리 후 값 그대로 | 전체 결측 | 확정(코드 추적) |
| manager_name | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | 관리기관명 | 공백 정리 후 값 그대로 | 전 건 '전북특별자치도 군산시청' | 확정(코드 추적) |
| disabled_parking | CSV 텍스트 · 문자열 | 1.1% | 2 |  | 서비스 속성 (무장애) | 장애인전용주차구역보유여부 | 공백 정리 후 값 그대로 | Y 39건, N 135건, 결측 2건 | 확정(코드 추적) |
| k4_data_ref_date_iso | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 1 |  | K4 시간 | 데이터기준일자 | parse_time_to_iso() |  | 확정(코드 추적) |
| k4_data_ref_date_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | 데이터기준일자 | parse_time_to_iso() 결과 |  | 확정(코드 추적) |
| k4_hours_format_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | 운영 시작·종료 시각 6개 | 모두 HH:MM 형식이면 ok, 아니면 invalid |  | 확정(코드 추적) |
| quality_flags | CSV 텍스트 · 문자열 | 81.8% | 7 |  | 품질 플래그 | (파생) | 조건별 표시를 세미콜론으로 연결 | source_id_collision, same_address_and_coord_as_other_lot, coord_missing, paid_but_fee_missing, disabled_parking_unknown, capacity_invalid, road_name_split_suspected | 확정(코드 추적) |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | source | 값 그대로 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 문자열 | 0.0% | 172 |  | 원천 식별자 (고유하지 않음) | source_id | 값 그대로 | 4개 번호가 서로 다른 주차장 2곳씩에 중복 부여되어 PK로 쓸 수 없음 | 확정(코드 추적) |
| source_id_unique | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 품질 플래그 | source_id | 같은 source_id가 2건 이상이면 N |  | 확정(코드 추적) |

## 지역별 관광명소 (전국 표본 500건, 컬럼 정제 사본)

지역별 관광명소 500건에 다른 장소 데이터와 같은 정제 규칙을 적용한 사본. `scripts/clean/11_clean_tourist_spots_sample.py`가 만든다.

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Clean
- 명세 대상 파일: data/clean/tourist_spots_all_sample.csv
- 원본(Raw) 파일: 메타데이터에 적힌 data/raw/tourist_spots_all_raw.csv는 저장소에 없음
- 정규화 파일: data/normalized/tourist_spots_all_normalized.csv
- 정제(Clean) 파일: data/clean/tourist_spots_all_sample.csv
- 전체 레코드 수: 500건
- 군산 레코드 수: 1건
- 컬럼 수: 58개
- PK: content_id (= TourAPI contentid)
- 주요 연결키: K1 area_code · K2 lat/lng · K3 addr · K4 k4_created_iso/k4_modified_iso · K5 category
- 수집·갱신일: 2026-10-12
- 라이선스: 메타데이터에 미기재(TOURAPI-KR-20261006과 같은 원천)
- 원천 데이터와의 관계: TourAPI 관광명소와 같은 원천. 499건이 기존 전국 TourAPI와 중복이라 서비스 장소로 등록하지 않고 컬럼 정제 사본만 둔다.

> `registration_decision`이 DUPLICATE_OF_TOURAPI인 행은 기존 TourAPI 레코드와 같은 장소다. 장소 건수에 더하지 않는다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| content_id | name | addr | lat | lng | area_code | category | registration_decision |
|---|---|---|---|---|---|---|---|
| 2750144 | 가가상점 | 충청남도 공주시 감영길 3 (반죽동) | 36.45288 | 127.121658 | 4415010100 | JDT:shopping | DUPLICATE_OF_TOURAPI |
| 2805408 | 가가와 | 부산광역시 부산진구 중앙번영로 (6) | 35.144767 | 129.059799 | 2623000000 | JDT:food | DUPLICATE_OF_TOURAPI |
| 2750143 | 가가책방 | 충청남도 공주시 당간지주길 10 (반죽동) (반죽동) | 36.452072 | 127.12196 | 4415010100 | JDT:cultural_facility | DUPLICATE_OF_TOURAPI |
| 127480 | 가거도 | 전남광주통합특별시 신안군 흑산면 가거도길 38-2 | 34.052061 | 125.126386 | 1287036000 | JDT:tourist_attraction | DUPLICATE_OF_TOURAPI |
| 1433504 | 가경 터미널시장 | 충청북도 청주시 흥덕구 가경동 1438 | 36.6286 | 127.4341 | 4311311300 | JDT:shopping | DUPLICATE_OF_TOURAPI |

**컬럼 명세** (58개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| content_id | 장소 고유번호 | 문자열/식별자 (예: 2750144) |
| name | 장소명 (원문) | 문자열 (예: 가가상점) |
| name_norm | 정규화 장소명 | 문자열 (예: 가가상점) |
| addr | 주소 (원문 정리) | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| lat | 위도 | 실수 (예: 36.45288) |
| lng | 경도 | 실수 (예: 127.121658) |
| area_code | 법정동코드 (확인된 가장 상세한 수준) | 문자열/코드 (예: 4415010100) |
| category | JDT 분류 개념 ID | 문자열/식별자 (예: JDT:shopping) |
| tel | 전화번호 | 문자열 (예: 052-255-**** · 개인정보 보호를 위해 마스킹/형식만 표기) |
| name_comparison_key | 장소명 비교키 (공백 제거) | 문자열 (예: 가가상점) |
| name_parenthetical | 장소명 괄호 안 내용 | 문자열 (예: Garden5life) |
| name_main | 주 명칭 | 문자열 (예: 가네시 롯데백화점) |
| name_legal_suffix | 법인격 표기 | 문자열 (전체 결측 — 값 예시 없음) |
| name_facility_suffix | 지점·부속시설 표기 | 문자열 (예: 본점) |
| addr_norm | 정규화 주소 | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| k3_addr_type | 주소 유형 | 문자열/범주 (예: road) |
| k3_quality_flag | 주소 품질 표시 | 문자열 (전체 결측 — 값 예시 없음) |
| k3_official_validation | 공식 주소 검증 여부 | 문자열/범주 (예: not_validated) |
| k2_status | 좌표 검증 상태 | 문자열/범주 (예: ok) |
| k2_note | 좌표 검증 메모 | 문자열 (전체 결측 — 값 예시 없음) |
| k2_crs_status | 좌표계 확인 수준 | 문자열/범주 (예: declared_wgs84) |
| routable | 위치 계산 가능 여부 | 문자열/범주 (Y/N) (예: Y) |
| k1_code_level | 법정동코드 판정 수준 | 문자열/범주 (예: dong) |
| k1_match_status | 법정동코드 매칭 상태 | 문자열/범주 (예: EXACT) |
| k1_beopjeong_code | 법정동코드 (동·리 수준 확정분) | 문자열/코드 (예: 4415010100) |
| k1_sigungu_code | 시군구 법정동코드 | 문자열/코드 (예: 4415000000) |
| k1_matched_name | 매칭된 법정동 전체 명칭 | 문자열 (예: 충청남도 공주시 반죽동) |
| k1_evidence | 법정동 판정 근거 | 문자열/범주 (예: road_ref_paren_dong) |
| k1_note | 법정동 판정 메모 | 문자열 (예: 주소에 법정동명 없음(도로명만 또는 시군구까지)) |
| k1_in_gunsan | 군산시 소재 여부 (주소 기준) | 문자열/범주 (Y/N) (예: N) |
| category_source | 원천 분류값 | 문자열/범주 (예: shopping) |
| k5_skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:shopping) |
| k5_skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 쇼핑) |
| k5_parent | 상위 SKOS 개념 ID | 문자열/식별자 (예: JDT:place) |
| tourapi_area_code | TourAPI 지역(시도) 코드 | 문자열/코드 (예: 38) |
| tourapi_sigungu_code | TourAPI 시군구 코드 | 문자열/코드 (예: 12) |
| tourapi_ldong_regn_cd | TourAPI 원천의 법정동 시도 코드 | 문자열/코드 (예: 44) |
| tourapi_ldong_signgu_cd | TourAPI 원천의 법정동 시군구 코드 | 문자열/코드 (예: 150) |
| k1_source_sigungu_check | 원천 시군구 코드와 주소 기반 K1의 일치 여부 | 문자열/범주 (예: agree) |
| k4_created_iso | 최초 등록일시 (ISO-8601) | 일시 (예: 2021-09-28T01:23:20) |
| k4_created_status | 등록일시 변환 상태 | 문자열/범주 (예: ok) |
| k4_modified_iso | 최종 수정일시 (ISO-8601) | 일시 (예: 2026-08-31T15:01:17) |
| k4_modified_status | 수정일시 변환 상태 | 문자열/범주 (예: ok) |
| contenttypeid | 관광타입 ID | 문자열/코드 (예: 38) |
| cat1 | TourAPI 대분류 코드 | 문자열/코드 (예: A01) |
| cat2 | TourAPI 중분류 코드 | 문자열/코드 (예: A0101) |
| cat3 | TourAPI 소분류 코드 | 문자열/코드 (예: A01011300) |
| lclsSystm1 | 신분류체계 대분류 코드 | 문자열/코드 (예: SH) |
| lclsSystm2 | 신분류체계 중분류 코드 | 문자열/코드 (예: SH05) |
| lclsSystm3 | 신분류체계 소분류 코드 | 문자열/코드 (예: SH050200) |
| zipcode | 우편번호 | 문자열/코드 (예: 32546) |
| first_image | 대표 이미지 URL | URL (예: https://tong.visitkorea.or.kr/cms/resource/48/4106048_image2_1.jpg) |
| first_image2 | 대표 이미지 URL (썸네일) | URL (예: https://tong.visitkorea.or.kr/cms/resource/48/4106048_image3_1.jpg) |
| copyright_type | 이미지 저작권 유형 | 문자열/범주 (예: Type3) |
| mlevel | 지도 확대 레벨 | 정수 (예: 6) |
| registration_decision | 장소 등록 판정 | 문자열/범주 (예: DUPLICATE_OF_TOURAPI) |
| source | 원천 시스템 식별자 | 문자열/범주 (예: TOUR_API) |
| source_id | 원천 식별자 | 문자열/식별자 (예: 2750144) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| content_id | CSV 텍스트 · 정수 형태 | 0.0% | 500 | PK | PK | contentid | 앞뒤 공백 제거, 문자열 그대로 | 한국관광공사 contentid. 500건 중 499건이 기존 전국 TourAPI에 이미 있는 값 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 490 |  | 서비스 속성 · 매칭 보조 | title | 값 그대로 | 표시용 이름. 정규화 값으로 덮어쓰지 않음 | 확정(코드 추적) |
| name_norm | CSV 텍스트 · 문자열 | 0.0% | 490 |  | 매칭 보조 | title | N1+N2: NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 |  | 확정(코드 추적) |
| addr | CSV 텍스트 · 문자열 | 3.2% | 477 |  | K3 주소 | addr1 + addr2 | NFC·공백 정리만 적용 |  | 확정(코드 추적) |
| lat | CSV 텍스트 · 실수 형태 | 0.0% | 493 |  | K2 좌표 | mapy | float 변환, 국내 범위(33~39) 검증, 위경도 뒤바뀜 교정, 소수 6자리 반올림. 결측이면 빈 값 | 좌표계 확인 수준은 k2_crs_status 참조 | 확정(코드 추적) |
| lng | CSV 텍스트 · 실수 형태 | 0.0% | 493 |  | K2 좌표 | mapx | float 변환, 국내 범위(124~132) 검증, 소수 6자리 반올림. 결측이면 빈 값 |  | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 3.2% | 351 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address(): 주소에 적힌 법정동명을 법정동코드표와 대조 | 10자리 법정동코드. EXACT면 동·리 코드, PARTIAL이면 읍·면 또는 시군구 코드(군산시 5213000000)가 들어간다. TourAPI 자체 지역코드(37)가 아니다. 숫자 모양이지만 문자열 | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | contenttypeid | contenttypeid를 영문 범주로 바꾼 뒤 utils.K5_SKOS_MAP 조회 | k5_skos_concept_id와 같은 값. 교안 기본 스키마의 category 자리 | 확정(코드 추적) |
| tel | CSV 텍스트 · 문자열 | 98.4% | 8 |  | 서비스 속성 | tel | 공백 정리 | 500건 중 8건만 값 있음 | 확정(코드 추적) |
| name_comparison_key | CSV 텍스트 · 문자열 | 0.0% | 490 |  | 매칭 보조 | title | N6: name_norm에서 모든 공백 제거 | 이름 매칭 전용 | 확정(코드 추적) |
| name_parenthetical | CSV 텍스트 · 문자열 | 95.4% | 22 |  | 매칭 보조 | title | N3: 첫 번째 괄호 안 문자열 분리 (원문에서 지우지 않음) | 괄호가 없으면 빈 값 | 확정(코드 추적) |
| name_main | CSV 텍스트 · 문자열 | 93.0% | 31 |  | 매칭 보조 | title | 괄호·법인격·지점 표기를 뗀 나머지. 뗀 요소가 하나도 없으면 빈 값 |  | 확정(코드 추적) |
| name_legal_suffix | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 매칭 보조 | title | N4: 이름 앞뒤의 (주)·주식회사·유한회사 등 분리 |  | 확정(코드 추적) |
| name_facility_suffix | CSV 텍스트 · 문자열 | 97.6% | 1 |  | 매칭 보조 | title | N5: 이름 끝의 본점·지점·N호점·주차장 등 분리 |  | 확정(코드 추적) |
| addr_norm | CSV 텍스트 · 문자열 | 3.2% | 477 |  | K3 주소 | addr | 괄호·쉼표 앞뒤 불필요한 공백 정리. 도로명 자체는 고치지 않음 | K1 판정의 입력 | 확정(코드 추적) |
| k3_addr_type | CSV 텍스트 · 문자열 | 0.0% | 5 |  | K3 주소 (품질) | addr_norm | classify_addr_type(): 정규식과 K1 판정 결과로 분류 | jibun(지번), road(도로명), admin_only(읍면동명까지만), sigungu_only(시군구까지만), unknown, missing | 확정(코드 추적) |
| k3_quality_flag | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K3 주소 (품질) | addr_norm | 도로명이 띄어쓰기로 쪼개진 것으로 의심되면 road_name_split_suspected | 문제 없으면 빈 값 | 확정(코드 추적) |
| k3_official_validation | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 (품질) | (상수) | not_validated 고정 | 도로명주소 API 검증을 하지 않았다는 표시 | 확정(코드 추적) |
| k2_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | mapy, mapx | validate_and_round_coords() 결과 | ok, missing, out_of_range, parse_error | 확정(코드 추적) |
| k2_note | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | K2 좌표 (품질) | (파생) | 문제 내용 기록. 정상이면 빈 값 |  | 확정(코드 추적) |
| k2_crs_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | (상수) | 좌표가 ok일 때만 기록 | declared_wgs84: 원천 명세가 WGS84로 명시 | 확정(코드 추적) |
| routable | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | k2_status | k2_status가 ok면 Y, 아니면 N | 거리·경로 계산에 쓸 수 있는 행인지 | 확정(코드 추적) |
| k1_code_level | CSV 텍스트 · 문자열 | 3.2% | 4 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | ri, dong, eupmyeon, sigungu, sido 중 area_code가 어느 수준인지 | 확정(코드 추적) |
| k1_match_status | CSV 텍스트 · 문자열 | 0.0% | 4 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | EXACT(동·리 확정), PARTIAL(읍·면 또는 시군구까지만), AMBIGUOUS(후보 복수), UNMATCHED(코드표에 없음), MISSING(주소 없음). EXACT도 공식 주소 API 검증은 아님 | 확정(코드 추적) |
| k1_beopjeong_code | CSV 텍스트 · 정수 형태 | 64.4% | 155 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() — EXACT일 때만 기록 | 동·리 수준 10자리 코드. EXACT가 아니면 빈 값 | 확정(코드 추적) |
| k1_sigungu_code | CSV 텍스트 · 정수 형태 | 3.2% | 162 |  | K1 행정구역 | addr_norm | scripts/clean/k1_beopjeong.py match_address() | 시군구 수준 10자리 코드. 군산시는 5213000000 | 확정(코드 추적) |
| k1_matched_name | CSV 텍스트 · 문자열 | 3.2% | 351 |  | K1 행정구역 | beopjeongdong_normalized.full_name | area_code에 해당하는 명칭 조회 |  | 확정(코드 추적) |
| k1_evidence | CSV 텍스트 · 문자열 | 3.2% | 6 |  | K1 행정구역 (품질) | addr_norm | scripts/clean/k1_beopjeong.py match_address() | jibun_dong_token, jibun_ri_token, road_ref_paren_dong(도로명주소 괄호 안 동명), road_ref_paren_ri, eupmyeon_token, sigungu_token 등 | 확정(코드 추적) |
| k1_note | CSV 텍스트 · 문자열 | 35.2% | 7 |  | K1 행정구역 (품질) | (파생) | scripts/clean/k1_beopjeong.py match_address() | 확정하지 못한 이유 등. EXACT면 대체로 빈 값 | 확정(코드 추적) |
| k1_in_gunsan | CSV 텍스트 · 문자열 | 3.2% | 2 |  | K1 행정구역 | k1_sigungu_code | k1_sigungu_code가 5213000000이면 Y, 다르면 N, 없으면 빈 값 |  | 확정(코드 추적) |
| category_source | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | contenttypeid | contenttypeid를 CONTENT_TYPE_MAP으로 변환 (12→tourist_attraction 등) | SKOS 매핑의 입력값 | 확정(코드 추적) |
| k5_skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회. 없으면 JDT:unmapped | JDT 자체 분류 체계. 외부 공식 표준과의 연결은 없음 | 확정(코드 추적) |
| k5_skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| k5_parent | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (계층) | category_source | utils.K5_SKOS_MAP 조회 |  | 확정(코드 추적) |
| tourapi_area_code | CSV 텍스트 · 정수 형태 | 54.8% | 17 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | areacode | 값 그대로 | TourAPI 자체 지역코드. 전북=37. 법정동코드인 area_code 컬럼과 혼동 금지 | 확정(코드 추적) |
| tourapi_sigungu_code | CSV 텍스트 · 정수 형태 | 54.8% | 29 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | sigungucode | 값 그대로 | 37 안에서 군산=2 | 확정(코드 추적) |
| tourapi_ldong_regn_cd | CSV 텍스트 · 정수 형태 | 4.0% | 16 |  | K1 행정구역 (교차 확인) | lDongRegnCd | 값 그대로 | 법정동코드 앞 2자리. 군산은 52 | 확정(코드 추적) |
| tourapi_ldong_signgu_cd | CSV 텍스트 · 정수 형태 | 4.0% | 84 |  | K1 행정구역 (교차 확인) | lDongSignguCd | 값 그대로 | 법정동코드 3~5번째 자리. 군산은 130 | 확정(코드 추적) |
| k1_source_sigungu_check | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K1 행정구역 (품질) | tourapi_ldong_regn_cd + tourapi_ldong_signgu_cd, k1_sigungu_code | 두 값의 앞 5자리 비교 | agree, disagree, not_comparable | 확정(코드 추적) |
| k4_created_iso | CSV 텍스트 · 일시 형태 | 0.0% | 498 |  | K4 시간 | createdtime | YYYYMMDDHHMMSS → YYYY-MM-DDTHH:MM:SS. 시간대는 붙이지 않음 |  | 확정(코드 추적) |
| k4_created_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | createdtime | parse_time_to_iso() 결과 | ok, empty, parse_error | 확정(코드 추적) |
| k4_modified_iso | CSV 텍스트 · 일시 형태 | 0.0% | 408 |  | K4 시간 | modifiedtime | YYYYMMDDHHMMSS → ISO-8601 |  | 확정(코드 추적) |
| k4_modified_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (품질) | modifiedtime | parse_time_to_iso() 결과 | ok, empty, parse_error | 확정(코드 추적) |
| contenttypeid | CSV 텍스트 · 정수 형태 | 0.0% | 8 |  | K5 분류 (원천 코드) | contenttypeid | 값 그대로 | 12 관광지, 14 문화시설, 15 행사/공연/축제, 25 여행코스, 28 레포츠, 32 숙박, 38 쇼핑, 39 음식점 | 확정(코드 추적) |
| cat1 | CSV 텍스트 · 문자열 | 54.8% | 7 |  | K5 분류 (원천 코드) | cat1 | 값 그대로 |  | 확정(코드 추적) |
| cat2 | CSV 텍스트 · 문자열 | 54.8% | 15 |  | K5 분류 (원천 코드) | cat2 | 값 그대로 |  | 확정(코드 추적) |
| cat3 | CSV 텍스트 · 문자열 | 54.8% | 46 |  | K5 분류 (원천 코드) | cat3 | 값 그대로 |  | 확정(코드 추적) |
| lclsSystm1 | CSV 텍스트 · 문자열 | 0.0% | 10 |  | K5 분류 (보조) | lclsSystm1 | 값 그대로 | 한국관광공사 신분류체계 대분류 (예: FD 음식, VE 관광지). cat1~3과 별개 체계 | 확정(코드 추적) |
| lclsSystm2 | CSV 텍스트 · 문자열 | 0.0% | 43 |  | K5 분류 (보조) | lclsSystm2 | 값 그대로 | 신분류체계 중분류 | 확정(코드 추적) |
| lclsSystm3 | CSV 텍스트 · 문자열 | 0.0% | 96 |  | K5 분류 (보조) | lclsSystm3 | 값 그대로 | 신분류체계 소분류 | 확정(코드 추적) |
| zipcode | CSV 텍스트 · 문자열 | 3.8% | 399 |  | 서비스 속성 | zipcode | 값 그대로 | 5자리. 문자열 | 확정(코드 추적) |
| first_image | CSV 텍스트 · URL | 18.6% | 407 |  | 서비스 속성 | firstimage | 값 그대로 | 원본 대표 이미지 주소 | 확정(코드 추적) |
| first_image2 | CSV 텍스트 · URL | 18.6% | 407 |  | 서비스 속성 | firstimage2 | 값 그대로 |  | 확정(코드 추적) |
| copyright_type | CSV 텍스트 · 문자열 | 18.6% | 2 |  | 출처(Provenance) | cpyrhtDivCd | 값 그대로 | Type1(공공누리 1유형), Type3(공공누리 3유형) | 확정(코드 추적) |
| mlevel | CSV 텍스트 · 정수 형태 | 4.0% | 5 |  |  | mlevel | 값 그대로 | 지도 표시용 줌 레벨 | 확정(코드 추적) |
| registration_decision | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 품질 플래그 | tourist_spots_all_dedup.decision | 06 단계의 행별 판정을 contentid로 조회 | DUPLICATE_OF_TOURAPI(기존 TourAPI와 중복), NEW_OUT_OF_SCOPE(신규지만 군산 아님), NEW_GUNSAN. 이 파일의 행은 서비스 장소로 등록하지 않는다 | 확정(코드 추적) |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정값 TOUR_API | 입력 파일의 source 표기('한국관광공사 / TourAPI (전국_전체)')를 다른 정제본과 같은 식별자로 통일 | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 500 |  | 출처(Provenance) | contentid | 값 그대로 | content_id와 같은 값 | 확정(코드 추적) |

# 참조·보조 데이터셋

## 전국 법정동코드 (정규화, K1 참조)

10자리 법정동코드와 시도·시군구·읍면동·리 명칭. 원본에 있는 것은 코드, 명칭 4종, 순번, 생성일자뿐이고 나머지는 파생 컬럼이다.

**데이터셋 기본정보**

- 제공기관: 국토교통부
- 단계: Normalized
- 명세 대상 파일: data/normalized/beopjeongdong_normalized.csv
- 원본(Raw) 파일: data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv
- 정규화 파일: data/normalized/beopjeongdong_normalized.csv, data/filtered/gunsan/beopjeongdong_gunsan.csv (군산 140건)
- 정제(Clean) 파일: 해당 없음 (참조 데이터)
- 전체 레코드 수: 20,561건
- 군산 레코드 수: 140건
- 컬럼 수: 19개
- PK: beopjeong_code
- 주요 연결키: K1의 기준 코드표. 정제 데이터의 area_code / k1_beopjeong_code / k1_sigungu_code가 이 코드를 참조
- 수집·갱신일: 코드표 기준일 2026-06-30 (파일명 기준)
- 라이선스: 파일에 미기재(확인 필요)
- 원천 데이터와의 관계: 원본 7개 컬럼의 값은 바꾸지 않고 계층·전체 명칭·상위 코드 등을 파생해 붙였다. 장소 레코드가 아니므로 장소 건수에 넣지 않는다.

> 현존·폐지 상태는 원본에 없다. `code_status`는 전 건 active_presumed이며 폐지 코드 판별은 미구현이다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| beopjeong_code | full_name | level | sigungu_code | parent_code | created_date |
|---|---|---|---|---|---|
| 1100000000 | 서울특별시 | sido |  |  | 1988-04-23 |
| 1111000000 | 서울특별시 종로구 | sigungu | 11110 | 1100000000 | 1988-04-23 |
| 1111010100 | 서울특별시 종로구 청운동 | eupmyeondong | 11110 | 1111000000 | 1988-04-23 |
| 1111010200 | 서울특별시 종로구 신교동 | eupmyeondong | 11110 | 1111000000 | 1988-04-23 |
| 1111010300 | 서울특별시 종로구 궁정동 | eupmyeondong | 11110 | 1111000000 | 1988-04-23 |

**컬럼 명세** (19개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| beopjeong_code | 법정동코드 (10자리) | 문자열/코드 (예: 1100000000) |
| full_name | 전체 행정구역명 | 문자열 (예: 서울특별시) |
| level | 행정구역 계층 | 문자열/범주 (예: sido) |
| sido_name | 시도명 | 문자열 (예: 서울특별시) |
| sigungu_name | 시군구명 | 문자열 (예: 종로구) |
| eupmyeondong_name | 읍면동명 | 문자열 (예: 청운동) |
| ri_name | 리명 | 문자열 (예: 군내리) |
| sido_code | 시도 코드 (앞 2자리) | 문자열/코드 (예: 11) |
| sigungu_code | 시군구 코드 (앞 5자리) | 문자열/코드 (예: 11110) |
| parent_code | 상위 행정구역 법정동코드 | 문자열/코드 (예: 1100000000) |
| code_status | 코드 현존·폐지 상태 | 문자열/범주 (예: active_presumed) |
| code_status_basis | 현존 상태 판단 근거 | 문자열 (예: 원천에 폐지여부 컬럼 없음; 현행 법정동 목록으로 판단(폐지 코드 미수록)) |
| created_date | 코드 생성일자 (적용 시점) | 날짜 (예: 1988-04-23) |
| source_order | 원본 순번 | 정수 (예: 11) |
| source_row_no | 원본 행 번호 | 정수 (예: 1) |
| source_dataset | 원천 데이터셋 ID | 문자열/식별자 (예: BEOPJEONGDONG-KR-20260630) |
| source_version | 코드표 버전 (기준일) | 날짜 (예: 2026-06-30) |
| raw_beopjeong_code | 원본 법정동코드 | 문자열/코드 (예: 1100000000) |
| normalization_note | 정규화 메모 | 문자열 (예: 값 변경 없음; full_name·level·상위코드만 파생) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| beopjeong_code | CSV 텍스트 · 정수 형태 | 0.0% | 20561 | PK | PK · K1 행정구역 기준 코드 | 법정동코드 | 값 그대로 (문자열 보존) | 시도 2 + 시군구 3 + 읍면동 3 + 리 2자리. 숫자 모양이지만 코드이므로 문자열. 군산시는 5213000000 | 확정(코드 추적) |
| full_name | CSV 텍스트 · 문자열 | 0.0% | 20561 |  | K1 행정구역 | 시도명+시군구명+읍면동명+리명 | 비어 있지 않은 명칭을 공백으로 연결 (파생) | 예: 전북특별자치도 군산시 나운동 | 확정(코드 추적) |
| level | CSV 텍스트 · 문자열 | 0.0% | 4 |  | K1 행정구역 | (파생) | 리명이 있으면 ri, 읍면동명이 있으면 eupmyeondong, 시군구명이 있으면 sigungu, 아니면 sido |  | 확정(코드 추적) |
| sido_name | CSV 텍스트 · 문자열 | 0.0% | 16 |  | K1 행정구역 | 시도명 | 값 그대로 |  | 확정(코드 추적) |
| sigungu_name | CSV 텍스트 · 문자열 | 0.1% | 250 |  | K1 행정구역 | 시군구명 | 값 그대로 | 시도 행은 빈 값 | 확정(코드 추적) |
| eupmyeondong_name | CSV 텍스트 · 문자열 | 1.4% | 3977 |  | K1 행정구역 | 읍면동명 | 값 그대로 |  | 확정(코드 추적) |
| ri_name | CSV 텍스트 · 문자열 | 26.0% | 7068 |  | K1 행정구역 | 리명 | 값 그대로 |  | 확정(코드 추적) |
| sido_code | CSV 텍스트 · 정수 형태 | 0.0% | 16 |  | K1 행정구역 | 법정동코드 | 코드 앞 2자리 (파생) | 전북특별자치도는 52 | 확정(코드 추적) |
| sigungu_code | CSV 텍스트 · 정수 형태 | 0.1% | 269 |  | K1 행정구역 | 법정동코드 | 코드 앞 5자리 (파생). 시도 행은 빈 값 | 군산시는 52130. 정제 데이터의 k1_sigungu_code(10자리)와 자릿수가 다름 | 확정(코드 추적) |
| parent_code | CSV 텍스트 · 정수 형태 | 0.1% | 1683 |  | K1 행정구역 (계층) | 법정동코드 | 계층에 따라 하위 자리를 0으로 채움 (파생) | 시도 행은 빈 값 | 확정(코드 추적) |
| code_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | (상수) | active_presumed 고정 | 원본에 폐지여부 컬럼이 없어 '현행으로 추정'으로만 기록. 폐지 코드 판별은 미구현 | 확정(코드 추적) |
| code_status_basis | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K1 행정구역 (품질) | (상수) | 고정 문구 |  | 확정(코드 추적) |
| created_date | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 218 |  | K4 시간 | 생성일자 | 값 그대로 |  | 확정(코드 추적) |
| source_order | CSV 텍스트 · 정수 형태 | 1.3% | 284 |  | 출처(Provenance) | 순번 | 값 그대로 | 원본 '순번'의 공식 정의는 미확인 | 추정 |
| source_row_no | CSV 텍스트 · 정수 형태 | 0.0% | 20561 |  | 출처(Provenance) | (파생) | 원본 파일에서의 행 순서 (1부터) |  | 확정(코드 추적) |
| source_dataset | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | BEOPJEONGDONG-KR-20260630 고정 |  | 확정(코드 추적) |
| source_version | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 1 |  | 출처(Provenance) | (상수) | 2026-06-30 고정 (파일명 기준) |  | 확정(코드 추적) |
| raw_beopjeong_code | CSV 텍스트 · 정수 형태 | 0.0% | 20561 |  | 출처(Provenance) | 법정동코드 | 값 그대로 | beopjeong_code와 같은 값 | 확정(코드 추적) |
| normalization_note | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정 문구 |  | 확정(코드 추적) |

## 지역별 관광명소 (TourAPI 전국 표본 500건)

TourAPI 원본 필드명을 그대로 둔 500건. 기존 정규화본에 없는 `firstimage2`, `mlevel`, `lDongRegnCd`, `lDongSignguCd`, `lclsSystm1~3`, `addr2`가 있다.

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Normalized
- 명세 대상 파일: data/normalized/tourist_spots_all_normalized.csv
- 원본(Raw) 파일: 메타데이터에 적힌 data/raw/tourist_spots_all_raw.csv는 저장소에 없음
- 정규화 파일: data/normalized/tourist_spots_all_normalized.csv
- 정제(Clean) 파일: data/clean/tourist_spots_all_sample.csv (컬럼 정제 사본, 장소 미등록). 중복 판정은 data/review/tourist_spots_all_dedup.csv
- 전체 레코드 수: 500건
- 군산 레코드 수: 1건
- 컬럼 수: 31개
- PK: contentid
- 주요 연결키: contentid로 TourAPI와 직접 대조. lDongRegnCd+lDongSignguCd는 법정동코드 앞 5자리
- 수집·갱신일: 2026-10-12 (메타데이터 기재)
- 라이선스: 메타데이터에 미기재(TOURAPI-KR-20261006과 같은 원천)
- 원천 데이터와의 관계: TourAPI 관광명소와 같은 원천(areaBasedList2)의 일부. 500건 중 499건이 기존 전국 TourAPI와 contentid가 겹치고, 군산 레코드는 1건이며 그것도 기존에 있다.

> 기존 TourAPI 정규화본과 이름만 다른 컬럼: `contentid`=`source_id`, `title`=`name`, `mapx`/`mapy`=`longitude`/`latitude`, `areacode`/`sigungucode`=`area_code`/`sigungu_code`, `createdtime`/`modifiedtime`=`created_time`/`modified_time`, `firstimage`=`first_image`, `cpyrhtDivCd`=`copyright_type`.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| contentid | title | addr1 | mapy | mapx | contenttypeid | lDongRegnCd | lDongSignguCd |
|---|---|---|---|---|---|---|---|
| 2750144 | 가가상점 | 충청남도 공주시 감영길 3 (반죽동) | 36.4528799330 | 127.1216584808 | 38 | 44 | 150 |
| 2805408 | 가가와 | 부산광역시 부산진구  중앙번영로 (6) | 35.1447671591569 | 129.059799436643 | 39 | 26 | 230 |
| 2750143 | 가가책방 | 충청남도 공주시 당간지주길 10 (반죽동) | 36.4520715077 | 127.1219601080 | 14 | 44 | 150 |
| 127480 | 가거도 | 전남광주통합특별시 신안군 흑산면 가거도길 38-2 | 34.0520609879 | 125.1263860145 | 12 | 12 | 870 |
| 1433504 | 가경 터미널시장 | 충청북도 청주시 흥덕구 가경동 | 36.6286000000 | 127.4341000000 | 38 | 43 | 113 |

**컬럼 명세** (31개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| addr1 | 기본 주소 | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| addr2 | 상세 주소 | 문자열 (예: (반죽동)) |
| areacode | TourAPI 지역(시도) 코드 | 문자열/코드 (예: 38) |
| cat1 | TourAPI 대분류 코드 | 문자열/코드 (예: A01) |
| cat2 | TourAPI 중분류 코드 | 문자열/코드 (예: A0101) |
| cat3 | TourAPI 소분류 코드 | 문자열/코드 (예: A01011300) |
| contentid | 관광 콘텐츠 고유번호 | 문자열/식별자 (예: 2750144) |
| contenttypeid | 관광타입 ID | 문자열/코드 (예: 38) |
| createdtime | 최초 등록일시 | 일시 (YYYYMMDDHHMMSS 문자열) (예: 20210928012320) |
| firstimage | 대표 이미지 URL (원본) | URL (예: https://tong.visitkorea.or.kr/cms/resource/48/4106048_image2_1.jpg) |
| firstimage2 | 대표 이미지 URL (썸네일) | URL (예: https://tong.visitkorea.or.kr/cms/resource/48/4106048_image3_1.jpg) |
| cpyrhtDivCd | 이미지 저작권 유형 | 문자열/범주 (예: Type3) |
| mapx | 경도 (WGS84) | 실수 (예: 127.1216584808) |
| mapy | 위도 (WGS84) | 실수 (예: 36.4528799330) |
| mlevel | 지도 확대 레벨 | 정수 (예: 6) |
| modifiedtime | 최종 수정일시 | 일시 (YYYYMMDDHHMMSS 문자열) (예: 20260831150117) |
| sigungucode | TourAPI 시군구 코드 | 문자열/코드 (예: 12) |
| tel | 전화번호 | 문자열 (예: 052-255-**** · 개인정보 보호를 위해 마스킹/형식만 표기) |
| title | 장소명 | 문자열 (예: 가가상점) |
| zipcode | 우편번호 | 문자열/코드 (예: 32546) |
| lDongRegnCd | 법정동 시도 코드 (2자리) | 문자열/코드 (예: 44) |
| lDongSignguCd | 법정동 시군구 코드 (3자리) | 문자열/코드 (예: 150) |
| lclsSystm1 | 신분류체계 대분류 코드 | 문자열/코드 (예: SH) |
| lclsSystm2 | 신분류체계 중분류 코드 | 문자열/코드 (예: SH05) |
| lclsSystm3 | 신분류체계 소분류 코드 | 문자열/코드 (예: SH050200) |
| source | 원천 표기 | 문자열 (예: 한국관광공사 / TourAPI (전국_전체)) |
| K1_name | (구 임시) 장소명 복사 | 문자열 (예: 가가상점) |
| K2_address | (구 임시) 주소 결합 | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 36.452879933) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 127.1216584808) |
| K5_category | (구 임시) 관광타입 ID 복사 | 문자열/코드 (예: 38) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| addr1 | CSV 텍스트 · 문자열 | 3.2% | 473 |  | K3 주소 | addr1 | 값 그대로 | TourAPI 원본 필드명 그대로 | 확정(원천 필드) |
| addr2 | CSV 텍스트 · 문자열 | 86.0% | 57 |  | K3 주소 | addr2 | 값 그대로 | 층·호수·법정동 괄호 표기 등 | 확정(원천 필드) |
| areacode | CSV 텍스트 · 정수 형태 | 54.8% | 17 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | areacode | 값 그대로 | 기존 정제본의 area_code와 같은 필드. 500건 중 274건 결측 | 확정(원천 필드) |
| cat1 | CSV 텍스트 · 문자열 | 54.8% | 7 |  | K5 분류 (원천 코드) | cat1 | 값 그대로 | TourAPI 구 분류체계 대분류 (예: A05 음식) | 확정(원천 필드) |
| cat2 | CSV 텍스트 · 문자열 | 54.8% | 15 |  | K5 분류 (원천 코드) | cat2 | 값 그대로 | TourAPI 구 분류체계 중분류 | 확정(원천 필드) |
| cat3 | CSV 텍스트 · 문자열 | 54.8% | 46 |  | K5 분류 (원천 코드) | cat3 | 값 그대로 | TourAPI 구 분류체계 소분류 | 확정(원천 필드) |
| contentid | CSV 텍스트 · 정수 형태 | 0.0% | 500 | PK | PK | contentid | 값 그대로 | 기존 TourAPI 데이터셋의 source_id와 같은 값. 500건 중 499건이 기존 전국 TourAPI에 이미 있음 | 확정(원천 필드) |
| contenttypeid | CSV 텍스트 · 정수 형태 | 0.0% | 8 |  | K5 분류 | contenttypeid | 값 그대로 | 12 관광지, 14 문화시설, 15 행사/공연/축제, 25 여행코스, 28 레포츠, 32 숙박, 38 쇼핑, 39 음식점 | 확정(원천 필드) |
| createdtime | CSV 텍스트 · 정수 형태 | 0.0% | 498 |  | K4 시간 | createdtime | 값 그대로 |  | 확정(원천 필드) |
| firstimage | CSV 텍스트 · URL | 18.6% | 407 |  | 서비스 속성 | firstimage | 값 그대로 |  | 확정(원천 필드) |
| firstimage2 | CSV 텍스트 · URL | 18.6% | 407 |  | 서비스 속성 | firstimage2 | 값 그대로 | 기존 정제본에는 없는 컬럼 | 확정(원천 필드) |
| cpyrhtDivCd | CSV 텍스트 · 문자열 | 18.6% | 2 |  | 출처(Provenance) | cpyrhtDivCd | 값 그대로 | 기존 정규화본의 copyright_type과 같은 필드 | 확정(원천 필드) |
| mapx | CSV 텍스트 · 실수 형태 | 0.0% | 495 |  | K2 좌표 | mapx | 값 그대로 | 기존 정규화본의 longitude와 같은 필드 | 확정(원천 필드) |
| mapy | CSV 텍스트 · 실수 형태 | 0.0% | 495 |  | K2 좌표 | mapy | 값 그대로 | 기존 정규화본의 latitude와 같은 필드 | 확정(원천 필드) |
| mlevel | CSV 텍스트 · 정수 형태 | 4.0% | 5 |  |  | mlevel | 값 그대로 | 지도 표시용 줌 레벨. 기존 정제본에는 없는 컬럼 | 확정(원천 필드) |
| modifiedtime | CSV 텍스트 · 정수 형태 | 0.0% | 408 |  | K4 시간 | modifiedtime | 값 그대로 |  | 확정(원천 필드) |
| sigungucode | CSV 텍스트 · 정수 형태 | 54.8% | 29 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | sigungucode | 값 그대로 |  | 확정(원천 필드) |
| tel | CSV 텍스트 · 문자열 | 98.4% | 8 |  | 서비스 속성 | tel | 값 그대로 | 500건 중 8건만 값 있음 | 확정(원천 필드) |
| title | CSV 텍스트 · 문자열 | 0.0% | 490 |  | 서비스 속성 · 매칭 보조 | title | 값 그대로 | 기존 정규화본의 name과 같은 필드 | 확정(원천 필드) |
| zipcode | CSV 텍스트 · 문자열 | 3.8% | 399 |  | 서비스 속성 | zipcode | 값 그대로 | 5자리 우편번호. 앞자리 0이 있을 수 있어 문자열 | 확정(원천 필드) |
| lDongRegnCd | CSV 텍스트 · 정수 형태 | 4.0% | 16 |  | K1 행정구역 (시도 수준) | lDongRegnCd | 값 그대로 | 법정동코드 앞 2자리와 같다. 군산 레코드는 52. 값이 있는 480건 중 479건이 lDongRegnCd+lDongSignguCd+'00000'으로 법정동코드표와 일치 (세종 1건 불일치) | 확정(원천 필드) |
| lDongSignguCd | CSV 텍스트 · 정수 형태 | 4.0% | 84 |  | K1 행정구역 (시군구 수준) | lDongSignguCd | 값 그대로 | 법정동코드 3~5번째 자리와 같다. 군산은 130. 읍면동 수준 정보는 없음 | 확정(원천 필드) |
| lclsSystm1 | CSV 텍스트 · 문자열 | 0.0% | 10 |  | K5 분류 (보조) | lclsSystm1 | 값 그대로 | 한국관광공사 신분류체계 대분류 (예: FD 음식, VE 관광지). cat1~3과 별개 체계 | 확정(원천 필드) |
| lclsSystm2 | CSV 텍스트 · 문자열 | 0.0% | 43 |  | K5 분류 (보조) | lclsSystm2 | 값 그대로 | 신분류체계 중분류 | 확정(원천 필드) |
| lclsSystm3 | CSV 텍스트 · 문자열 | 0.0% | 96 |  | K5 분류 (보조) | lclsSystm3 | 값 그대로 | 신분류체계 소분류 | 확정(원천 필드) |
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정 문자열 기록 | '한국관광공사 / TourAPI (전국_전체)'. 기존 정규화본의 TOUR_API와 표기가 다름 | 확정(코드 추적) |
| K1_name | CSV 텍스트 · 문자열 | 0.0% | 490 |  | 구 임시 컬럼 (교안 K번호와 다름) | title | title 복사 (공백 유지) | 교안 K1(행정구역 코드)이 아님 | 추정 |
| K2_address | CSV 텍스트 · 문자열 | 3.2% | 477 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | addr1 + addr2 | addr1과 addr2를 공백으로 결합 |  | 추정 |
| K3_latitude | CSV 텍스트 · 실수 형태 | 0.0% | 495 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | mapy | 숫자로 읽어 다시 기록 (끝자리 0이 사라짐) |  | 추정 |
| K4_longitude | CSV 텍스트 · 실수 형태 | 0.0% | 495 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | mapx | 숫자로 읽어 다시 기록 |  | 추정 |
| K5_category | CSV 텍스트 · 정수 형태 | 0.0% | 8 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할도 K5 분류 | contenttypeid | contenttypeid 복사 | 메타데이터는 '한글 카테고리로 변환'이라고 적었지만 실제 값은 12, 39 같은 숫자 코드 그대로다 | 추정 |

## 지역별 관광명소 메타데이터

지역별 관광명소 파일의 출처·형식·키를 적은 JSON.

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 작성 (대상 데이터의 제공기관은 한국관광공사)
- 단계: Metadata
- 명세 대상 파일: data/metadata/tourist_spots_all_metadata.json
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 1건 (JSON 객체 1개)
- 군산 레코드 수: 해당 없음
- 컬럼 수: 15개
- PK: dataset_id
- 주요 연결키: instance_file이 지역별 관광명소 파일을 가리킴
- 수집·갱신일: 2026-10-12
- 라이선스: 해당 없음
- 원천 데이터와의 관계: 지역별 관광명소 파일을 설명하는 메타데이터. 아래 표는 데이터 컬럼이 아니라 이 JSON 파일의 필드다.

**컬럼 명세** (15개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| dataset_id | 데이터셋 식별자 | 문자열/식별자 (예: TOURAPI-ALL) |
| title | 데이터셋 제목 | 문자열 (예: 한국관광공사 전국 통합 관광 정보) |
| description | 데이터셋 설명 | 문자열 (예: 한국관광공사 TourAPI를 활용하여 수집한 전국 모든 분류(관광지, 음식점, 숙박, 레포츠 등)의 관광 데이터. 카테고리(c…) |
| provider | 제공기관 | 문자열 (예: 한국관광공사) |
| service_id | API 서비스 ID | 문자열 (예: KorService2) |
| source_portal | 원천 포털 | 문자열 (예: 공공데이터포털) |
| api_url | API 엔드포인트 URL | URL (예: https://apis.data.go.kr/B551011/KorService2/areaBasedList2) |
| retrieved_at | 수집일 | 날짜 (예: 2026-10-12) |
| raw_file | 원본 파일 경로 | 문자열 (경로) (예: data/raw/tourist_spots_all_raw.csv) |
| instance_file | 정규화 파일 경로 | 문자열 (경로) (예: data/normalized/tourist_spots_all_normalized.csv) |
| format | 파일 형식 | 문자열 (예: CSV) |
| encoding | 문자 인코딩 | 문자열 (예: UTF-8-SIG) |
| primary_key | PK 컬럼명 | 문자열 (예: contentid) |
| linking_keys | 연결키 컬럼 목록 | 배열 (문자열) (예: [K1_name, K2_address, K3_latitude, K4_longitude, K5_category]) |
| notes | 비고 | 문자열 (예: contentTypeId를 한글 카테고리로 변환하여 K5에 매핑. K1_name(관광지명), K3_latitude(위도) 존재…) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| dataset_id | JSON string | 0.0% | 1 | PK | PK |  |  | TOURAPI-ALL. data/metadata/datasets.csv에는 등록되어 있지 않음 | 확정(원천 필드) |
| title | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| description | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| provider | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| service_id | JSON string | 0.0% | 1 |  |  |  |  | KorService2 | 확정(원천 필드) |
| source_portal | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| api_url | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| retrieved_at | JSON string | 0.0% | 1 |  | K4 시간 |  |  |  | 확정(원천 필드) |
| raw_file | JSON string | 0.0% | 1 |  |  |  |  | 적힌 경로 data/raw/tourist_spots_all_raw.csv는 저장소에 없음 | 확정(원천 필드) |
| instance_file | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| format | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| encoding | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| primary_key | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |
| linking_keys | JSON array | 0.0% | 1 |  |  |  |  | 구 임시 K1_name~K5_category를 나열. 교안 K1~K5 정의와 다름 | 확정(원천 필드) |
| notes | JSON string | 0.0% | 1 |  |  |  |  |  | 확정(원천 필드) |

# 원천 단계 스키마 (Raw / Normalized / Filtered)

## TourAPI 전국 정규화본

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Normalized
- 명세 대상 파일: data/normalized/tourapi_normalized.csv
- 원본(Raw) 파일: data/raw/tourapi/tourapi_all.json
- 정규화 파일: data/normalized/tourapi_normalized.csv
- 정제(Clean) 파일: data/clean/tour_spots.csv (군산)
- 전체 레코드 수: 49,613건
- 군산 레코드 수: 330건 (S1-A 군산 범위 판정 IN 기준(법정동 코드·주소·구 지역코드). 전체 49,613건은 전국 집계)
- 컬럼 수: 25개
- PK: source_id
- 주요 연결키: 원천 단계. area_code/sigungu_code는 TourAPI 자체 코드
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음; 이미지는 공공누리 1유형/3유형 등 개별 조건 확인
- 원천 데이터와의 관계: 정제 입력의 상위 파일. 군산 필터본(data/filtered/gunsan/tourapi_gunsan.csv)과 스키마가 같다.

> source_id 125483 한 건은 위도·경도에 숫자 대신 문자열 'null'이 들어 있다. 숫자로 읽기 전에 걸러야 한다 (군산 레코드는 아님).

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| source_id | name | address | latitude | longitude | normalized_category | area_code | sigungu_code |
|---|---|---|---|---|---|---|---|
| 2750144 | 가가상점 | 충청남도 공주시 감영길 3 (반죽동) | 36.4528799330 | 127.1216584808 | shopping |  |  |
| 2805408 | 가가와 | 부산광역시 부산진구 중앙번영로 (6) | 35.1447671591569 | 129.059799436643 | food |  |  |
| 2750143 | 가가책방 | 충청남도 공주시 당간지주길 10 (반죽동) (반죽동) | 36.4520715077 | 127.1219601080 | cultural_facility |  |  |
| 127480 | 가거도 | 전남광주통합특별시 신안군 흑산면 가거도길 38-2 | 34.0520609879 | 125.1263860145 | tourist_attraction | 38 | 12 |
| 1433504 | 가경 터미널시장 | 충청북도 청주시 흥덕구 가경동 1438 | 36.6286000000 | 127.4341000000 | shopping |  |  |

**컬럼 명세** (25개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source | 원천 시스템 식별자 | 문자열/범주 (예: TOUR_API) |
| source_id | 관광 콘텐츠 고유번호 (contentid) | 문자열/식별자 (예: 2750144) |
| name | 장소명 (원문) | 문자열 (예: 가가상점) |
| normalized_name | 정규화 장소명 (공백 제거 비교키) | 문자열 (예: 가가상점) |
| address | 주소 (기본+상세 결합) | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| normalized_address | 정규화 주소 | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| latitude | 위도 (WGS84) | 실수 (예: 36.4528799330) |
| longitude | 경도 (WGS84) | 실수 (예: 127.1216584808) |
| contenttypeid | 관광타입 ID | 문자열/코드 (예: 38) |
| cat1 | TourAPI 대분류 코드 | 문자열/코드 (예: A01) |
| cat2 | TourAPI 중분류 코드 | 문자열/코드 (예: A0101) |
| cat3 | TourAPI 소분류 코드 | 문자열/코드 (예: A01011300) |
| normalized_category | 정규화 분류 (JDT 영문 범주) | 문자열/범주 (예: shopping) |
| area_code | TourAPI 지역(시도) 코드 | 문자열/코드 (예: 38) |
| sigungu_code | TourAPI 시군구 코드 | 문자열/코드 (예: 12) |
| zipcode | 우편번호 | 문자열/코드 (예: 32546) |
| created_time | 최초 등록일시 | 일시 (YYYYMMDDHHMMSS 문자열) (예: 20210928012320) |
| modified_time | 최종 수정일시 | 일시 (YYYYMMDDHHMMSS 문자열) (예: 20260831150117) |
| first_image | 대표 이미지 URL | URL (예: https://tong.visitkorea.or.kr/cms/resource/48/4106048_image2_1.jpg) |
| copyright_type | 이미지 저작권 유형 | 문자열/범주 (예: Type3) |
| K1_name | (구 임시) 장소명 비교키 복사 | 문자열 (예: 가가상점) |
| K2_address | (구 임시) 정규화 주소 복사 | 문자열 (예: 충청남도 공주시 감영길 3 (반죽동)) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 36.4528799330) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 127.1216584808) |
| K5_category | (구 임시) 정규화 분류 복사 | 문자열/범주 (예: shopping) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 정규화 스크립트가 고정값 기록 | 레코드가 어느 원천에서 왔는지 나타내는 고정 문자열 | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 49613 | PK | PK · TourAPI↔Accessibility↔Pet 직접 연결 | contentid | 값 그대로 복사 | 한국관광공사 콘텐츠 ID. 숫자 모양이지만 식별자이므로 문자열로 관리 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 49123 |  | 서비스 속성 · 매칭 보조 | title | NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 | 관광지·업소 등 콘텐츠 제목 | 확정(코드 추적) |
| normalized_name | CSV 텍스트 · 문자열 | 0.0% | 49079 |  | 매칭 보조 | title | name에서 내부 공백까지 모두 제거 | 이름 매칭용 키. 표시용이 아님 | 확정(코드 추적) |
| address | CSV 텍스트 · 문자열 | 1.9% | 41007 |  | K3 주소 | addr1 + addr2 | addr1과 addr2를 공백으로 결합 후 공백 정리 | 도로명주소 위주이며 일부는 지번·읍면동까지만 기재 | 확정(코드 추적) |
| normalized_address | CSV 텍스트 · 문자열 | 1.9% | 41007 |  | K3 주소 | addr1 + addr2 | address와 동일 처리 (추가 표준화 없음) | 현재는 address와 같은 값. 공식 도로명주소 검증은 하지 않음 | 확정(코드 추적) |
| latitude | CSV 텍스트 · 문자열 | 0.1% | 42521 |  | K2 좌표 | mapy | 값 그대로 (Accessibility는 한국 범위 33~39 검증 후 float) | TourAPI 명세상 WGS84 위도 | 확정(코드 추적) |
| longitude | CSV 텍스트 · 문자열 | 0.1% | 42523 |  | K2 좌표 | mapx | 값 그대로 (Accessibility는 한국 범위 124~132 검증 후 float) | TourAPI 명세상 WGS84 경도 | 확정(코드 추적) |
| contenttypeid | CSV 텍스트 · 정수 형태 | 0.0% | 8 |  | K5 분류 | contenttypeid | 값 그대로 | 콘텐츠 유형 코드: 12 관광지, 14 문화시설, 15 행사/공연/축제, 25 여행코스, 28 레포츠, 32 숙박, 38 쇼핑, 39 음식점 | 확정(코드 추적) |
| cat1 | CSV 텍스트 · 문자열 | 62.2% | 7 |  | K5 분류 (원천 코드) | cat1 | 값 그대로 | TourAPI 구 분류체계 대분류 (예: A05 음식) | 확정(원천 필드) |
| cat2 | CSV 텍스트 · 문자열 | 62.2% | 22 |  | K5 분류 (원천 코드) | cat2 | 값 그대로 | TourAPI 구 분류체계 중분류 | 확정(원천 필드) |
| cat3 | CSV 텍스트 · 문자열 | 62.2% | 135 |  | K5 분류 (원천 코드) | cat3 | 값 그대로 | TourAPI 구 분류체계 소분류 | 확정(원천 필드) |
| normalized_category | CSV 텍스트 · 문자열 | 0.0% | 8 |  | K5 분류 | contenttypeid | contenttypeid를 CONTENT_TYPE_MAP으로 변환, 미정의 값은 other | tourist_attraction, cultural_facility, event, travel_course, leisure_sports, accommodation, shopping, food, other | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 62.5% | 17 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | areacode | 값 그대로. 원천에 없으면 빈 값(다른 체계 값으로 채우지 않음) | TourAPI 자체 지역코드. 군산이 속한 전북은 37. 교안 K1(10자리 법정동코드)과 다른 체계 | 확정(코드 추적) |
| sigungu_code | CSV 텍스트 · 정수 형태 | 62.5% | 31 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | sigungucode | 값 그대로. 원천에 없으면 빈 값(다른 체계 값으로 채우지 않음) | area_code 안에서만 유일한 시군구 번호. 군산은 37 안의 2 | 확정(코드 추적) |
| zipcode | CSV 텍스트 · 문자열 | 2.4% | 14425 |  | 서비스 속성 | zipcode | 값 그대로 | 5자리 우편번호. 앞자리 0이 있을 수 있어 문자열 | 확정(원천 필드) |
| created_time | CSV 텍스트 · 정수 형태 | 0.0% | 44876 |  | K4 시간 | createdtime | 값 그대로 (ISO 변환 전) | 콘텐츠 최초 등록 시각. 14자리 숫자열로 저장되며 시간대 표기는 없음 | 확정(원천 필드) |
| modified_time | CSV 텍스트 · 정수 형태 | 0.0% | 31093 |  | K4 시간 | modifiedtime | 값 그대로 (ISO 변환 전) | 콘텐츠 최종 수정 시각 | 확정(원천 필드) |
| first_image | CSV 텍스트 · URL | 15.5% | 41910 |  | 서비스 속성 | firstimage | 값 그대로 | 원본 대표 이미지 주소. 이미지별 저작권 유형 확인 필요 | 확정(원천 필드) |
| copyright_type | CSV 텍스트 · 문자열 | 15.5% | 2 |  | 출처(Provenance) | cpyrhtDivCd | 값 그대로 | Type1(공공누리 1유형), Type3(공공누리 3유형) | 확정(원천 필드) |
| K1_name | CSV 텍스트 · 문자열 | 0.0% | 49079 |  | 구 임시 컬럼 (교안 K번호와 다름) | normalized_name | normalized_name 복사 | 초기 스크립트의 임시 연결키. 교안 K1(행정구역 코드)이 아니며 정제 산출물에서는 쓰지 않음 | 확정(코드 추적) |
| K2_address | CSV 텍스트 · 문자열 | 1.9% | 41007 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | normalized_address | normalized_address 복사 | 교안 K2는 좌표인데 이 컬럼은 주소 | 확정(코드 추적) |
| K3_latitude | CSV 텍스트 · 문자열 | 0.1% | 42521 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | latitude | latitude 복사 | 교안 K3는 주소인데 이 컬럼은 위도 | 확정(코드 추적) |
| K4_longitude | CSV 텍스트 · 문자열 | 0.1% | 42523 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | longitude | longitude 복사 | 교안 K4는 시간인데 이 컬럼은 경도 | 확정(코드 추적) |
| K5_category | CSV 텍스트 · 문자열 | 0.0% | 8 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할도 K5 분류 | normalized_category | normalized_category 복사 | normalized_category와 같은 값 | 확정(코드 추적) |

## Accessibility 전국 정규화본

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Normalized
- 명세 대상 파일: data/normalized/accessibility_normalized.csv
- 원본(Raw) 파일: data/raw/accessibility/accessibility_list.json, details/*.json
- 정규화 파일: data/normalized/accessibility_normalized.csv
- 정제(Clean) 파일: data/clean/accessibility.csv (군산)
- 전체 레코드 수: 9,629건
- 군산 레코드 수: 72건 (S1-A 군산 범위 판정 IN 기준(법정동 코드·주소·구 지역코드). 전체 9,629건은 전국 집계)
- 컬럼 수: 87개
- PK: source_id
- 주요 연결키: 원천 단계
- 수집·갱신일: 2026-10-13
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: 전국 9,629건 중 무장애 상세를 수집한 것은 약 1천 건이고 나머지는 acc_* 값이 비어 있다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| source_id | name | address | latitude | longitude | normalized_category | detail_status |
|---|---|---|---|---|---|---|
| 1433504 | 가경 터미널시장 | 충청북도 청주시 흥덕구 가경동 1438 | 36.6286 | 127.4341 | shopping | fetched |
| 126273 | 가계해수욕장 | 전남광주통합특별시 진도군 고군면 신비의바닷길 47 (고군면) | 34.4354594945 | 126.3547412438 | tourist_attraction | fetched |
| 129854 | 가나아트센터 | 서울특별시 종로구 평창30길 28 (평창동) | 37.6122904729365 | 126.97512913242 | cultural_facility | fetched |
| 129194 | 가나아트파크 | 경기도 양주시 장흥면 권율로 117 | 37.7250130611 | 126.9491636401 | tourist_attraction | fetched |
| 2777865 | 가남체육공원 | 경기도 여주시 가남읍 대명산길 98 | 37.2017093544 | 127.5349142281 | tourist_attraction | fetched |

**컬럼 명세** (87개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source | 원천 시스템 식별자 | 문자열/범주 (예: KOR_WITH_SERVICE2) |
| source_id | 관광 콘텐츠 고유번호 (contentid) | 문자열/식별자 (예: 1433504) |
| name | 장소명 (원문) | 문자열 (예: 가경 터미널시장) |
| normalized_name | 정규화 장소명 (공백 제거 비교키) | 문자열 (예: 가경터미널시장) |
| address | 주소 (기본+상세 결합) | 문자열 (예: 충청북도 청주시 흥덕구 가경동 1438) |
| normalized_address | 정규화 주소 | 문자열 (예: 충청북도 청주시 흥덕구 가경동 1438) |
| latitude | 위도 (WGS84) | 실수 (예: 36.6286) |
| longitude | 경도 (WGS84) | 실수 (예: 127.4341) |
| contenttypeid | 관광타입 ID | 문자열/코드 (예: 38) |
| cat1 | TourAPI 대분류 코드 | 문자열/코드 (예: A01) |
| cat2 | TourAPI 중분류 코드 | 문자열/코드 (예: A0101) |
| cat3 | TourAPI 소분류 코드 | 문자열/코드 (예: A01011200) |
| lclsSystm1 | 신분류체계 대분류 코드 | 문자열/코드 (예: SH) |
| lclsSystm2 | 신분류체계 중분류 코드 | 문자열/코드 (예: SH06) |
| lclsSystm3 | 신분류체계 소분류 코드 | 문자열/코드 (예: SH060200) |
| normalized_category | 정규화 분류 (JDT 영문 범주) | 문자열/범주 (예: shopping) |
| area_code | TourAPI 지역(시도) 코드 | 문자열/코드 (예: 38) |
| sigungu_code | TourAPI 시군구 코드 | 문자열/코드 (예: 21) |
| ldong_regn_cd | 법정동 시도 코드 | 문자열/코드 (예: 43) |
| ldong_signgu_cd | 법정동 시군구 코드 | 문자열/코드 (예: 113) |
| zipcode | 우편번호 | 문자열/코드 (예: 28398) |
| tel | 전화번호 | 문자열 (예: 062-515-**** · 개인정보 보호를 위해 마스킹/형식만 표기) |
| first_image | 대표 이미지 URL | URL (예: https://tong.visitkorea.or.kr/cms/resource/50/3492550_image2_1.jpg) |
| created_time | 최초 등록일시 | 일시 (YYYYMMDDHHMMSS 문자열) (예: 20111111014944) |
| modified_time | 최종 수정일시 | 일시 (YYYYMMDDHHMMSS 문자열) (예: 20260813160615) |
| detail_status | 무장애 상세 수집 상태 | 문자열/범주 (예: fetched) |
| acc_wheelchair_raw | 휠체어 대여 — 원문 | 문자열 (예: 대여가능) |
| acc_wheelchair_available | 휠체어 대여 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_exit_raw | 출입 통로 — 원문 | 문자열 (예: 주출입구는 턱이 없어 휠체어 접근 가능함) |
| acc_exit_available | 출입 통로 — 정보 유무 | 불리언(결측 허용) (예: True) |
| acc_elevator_raw | 엘리베이터 — 원문 | 문자열 (예: 엘리베이터 있음) |
| acc_elevator_available | 엘리베이터 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_parking_raw | 장애인 주차장 — 원문 | 문자열 (예: 장애인 주차장 있음(2)_무장애 편의시설) |
| acc_parking_available | 장애인 주차장 — 정보 유무 | 불리언(결측 허용) (예: True) |
| acc_restroom_raw | 장애인 화장실 — 원문 | 문자열 (예: 장애인 전용 화장실 있음(주차장 안 아름다운가계 화장실,경사로설치)) |
| acc_restroom_available | 장애인 화장실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_route_raw | 접근로 — 원문 | 문자열 (예: 출입구까지 턱이 없어 휠체어 접근 가능함) |
| acc_route_available | 접근로 — 정보 유무 | 불리언(결측 허용) (예: True) |
| acc_room_raw | 장애인 객실 — 원문 | 문자열 (예: 장애인 객실 있음) |
| acc_room_available | 장애인 객실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_ticketoffice_raw | 매표소 — 원문 | 문자열 (예: 매표소 있음) |
| acc_ticketoffice_available | 매표소 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_promotion_raw | 홍보물 (리플렛 등) — 원문 | 문자열 (예: 열린관광지 리플렛 있음) |
| acc_promotion_available | 홍보물 (리플렛 등) — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_braileblock_raw | 점자블록 — 원문 | 문자열 (예: 점자블록 있음(아름다운가계 화장실 앞)_시각장애인 편의시설) |
| acc_braileblock_available | 점자블록 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_brailepromotion_raw | 점자 안내판·점자 홍보물 — 원문 | 문자열 (예: 점자안내판 있음_시각장애인 편의시설) |
| acc_brailepromotion_available | 점자 안내판·점자 홍보물 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_audioguide_raw | 오디오(음성) 안내 — 원문 | 문자열 (예: 음성안내기 있음) |
| acc_audioguide_available | 오디오(음성) 안내 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_videoguide_raw | 비디오(영상) 안내 — 원문 | 문자열 (예: 수화영상도서 제공(홈페이지)_청각장애인 편의시설) |
| acc_videoguide_available | 비디오(영상) 안내 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_signguide_raw | 수어 안내 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_signguide_available | 수어 안내 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_guidesystem_raw | 유도·안내 설비 — 원문 | 문자열 (예: 촉지도식 점자 안내판 있음) |
| acc_guidesystem_available | 유도·안내 설비 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_guidehuman_raw | 안내요원 — 원문 | 문자열 (예: 안내요원 있음) |
| acc_guidehuman_available | 안내요원 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_helpdog_raw | 보조견 동반 — 원문 | 문자열 (예: 동반가능_시각장애인 편의시설) |
| acc_helpdog_available | 보조견 동반 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_blindhandicapetc_raw | 시각장애인 편의 기타 — 원문 | 문자열 (예: 점자블록 있음, 보조견동반 가능) |
| acc_blindhandicapetc_available | 시각장애인 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_hearinghandicapetc_raw | 청각장애인 편의 기타 — 원문 | 문자열 (예: 점자 키오스크 있음) |
| acc_hearinghandicapetc_available | 청각장애인 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_hearingroom_raw | 청각장애인 객실 — 원문 | 문자열 (전체 결측 — 값 예시 없음) |
| acc_hearingroom_available | 청각장애인 객실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_auditorium_raw | 장애인 관람석 — 원문 | 문자열 (예: 장애인 전용 관람석 있음(대강당 1층 3석)) |
| acc_auditorium_available | 장애인 관람석 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_publictransport_raw | 대중교통 접근 — 원문 | 문자열 (예: 227번버스, 자루뫼역 하차 후 도보 2분) |
| acc_publictransport_available | 대중교통 접근 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_stroller_raw | 유모차 대여 — 원문 | 문자열 (예: 대여가능) |
| acc_stroller_available | 유모차 대여 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_lactationroom_raw | 수유실 — 원문 | 문자열 (예: 수유실 있음 (가나어린이미술관 내)) |
| acc_lactationroom_available | 수유실 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_babysparechair_raw | 유아용 보조의자 — 원문 | 문자열 (예: 유아용 보조의자 있음) |
| acc_babysparechair_available | 유아용 보조의자 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_infantsfamilyetc_raw | 영유아 가족 편의 기타 — 원문 | 문자열 (예: 어린이화장실있음 (어린이체험관 내), 화장실에 기저귀교환대 있음, 실내외 놀이터 이용가능, 아이들을 위한 다양체험 프로그램 운…) |
| acc_infantsfamilyetc_available | 영유아 가족 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_handicapetc_raw | 지체장애인 편의 기타 — 원문 | 문자열 (예: 의자식 테이블 있음_무장애 편의시설) |
| acc_handicapetc_available | 지체장애인 편의 기타 — 정보 유무 | 불리언(결측 허용) (예: False) |
| acc_bigprint_raw | 큰 활자 홍보물 — 원문 | 문자열 (예: 위치 : 안내데스크) |
| acc_bigprint_available | 큰 활자 홍보물 — 정보 유무 | 불리언(결측 허용) (예: False) |
| K1_name | (구 임시) 장소명 비교키 복사 | 문자열 (예: 가경터미널시장) |
| K2_address | (구 임시) 정규화 주소 복사 | 문자열 (예: 충청북도 청주시 흥덕구 가경동 1438) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 36.6286) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 127.4341) |
| K5_category | (구 임시) 정규화 분류 복사 | 문자열/범주 (예: shopping) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 정규화 스크립트가 고정값 기록 | 레코드가 어느 원천에서 왔는지 나타내는 고정 문자열 | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 9629 | PK | PK · TourAPI↔Accessibility↔Pet 직접 연결 | contentid | 값 그대로 복사 | 한국관광공사 콘텐츠 ID. 숫자 모양이지만 식별자이므로 문자열로 관리 | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 9602 |  | 서비스 속성 · 매칭 보조 | title | NFC 정규화, 앞뒤 공백 제거, 연속 공백 1칸 | 관광지·업소 등 콘텐츠 제목 | 확정(코드 추적) |
| normalized_name | CSV 텍스트 · 문자열 | 0.0% | 9599 |  | 매칭 보조 | title | name에서 내부 공백까지 모두 제거 | 이름 매칭용 키. 표시용이 아님 | 확정(코드 추적) |
| address | CSV 텍스트 · 문자열 | 0.0% | 8579 |  | K3 주소 | addr1 + addr2 | addr1과 addr2를 공백으로 결합 후 공백 정리 | 도로명주소 위주이며 일부는 지번·읍면동까지만 기재 | 확정(코드 추적) |
| normalized_address | CSV 텍스트 · 문자열 | 0.0% | 8579 |  | K3 주소 | addr1 + addr2 | address와 동일 처리 (추가 표준화 없음) | 현재는 address와 같은 값. 공식 도로명주소 검증은 하지 않음 | 확정(코드 추적) |
| latitude | CSV 텍스트 · 실수 형태 | 0.1% | 8762 |  | K2 좌표 | mapy | 값 그대로 (Accessibility는 한국 범위 33~39 검증 후 float) | TourAPI 명세상 WGS84 위도 | 확정(코드 추적) |
| longitude | CSV 텍스트 · 실수 형태 | 0.1% | 8762 |  | K2 좌표 | mapx | 값 그대로 (Accessibility는 한국 범위 124~132 검증 후 float) | TourAPI 명세상 WGS84 경도 | 확정(코드 추적) |
| contenttypeid | CSV 텍스트 · 정수 형태 | 0.0% | 7 |  | K5 분류 | contenttypeid | 값 그대로 | 콘텐츠 유형 코드: 12 관광지, 14 문화시설, 15 행사/공연/축제, 25 여행코스, 28 레포츠, 32 숙박, 38 쇼핑, 39 음식점 | 확정(코드 추적) |
| cat1 | CSV 텍스트 · 문자열 | 58.3% | 6 |  | K5 분류 (원천 코드) | cat1 | 값 그대로 | TourAPI 구 분류체계 대분류 (예: A05 음식) | 확정(원천 필드) |
| cat2 | CSV 텍스트 · 문자열 | 58.3% | 16 |  | K5 분류 (원천 코드) | cat2 | 값 그대로 | TourAPI 구 분류체계 중분류 | 확정(원천 필드) |
| cat3 | CSV 텍스트 · 문자열 | 58.3% | 109 |  | K5 분류 (원천 코드) | cat3 | 값 그대로 | TourAPI 구 분류체계 소분류 | 확정(원천 필드) |
| lclsSystm1 | CSV 텍스트 · 문자열 | 0.0% | 9 |  | K5 분류 (보조) | lclsSystm1 | 값 그대로 | 한국관광공사 신분류체계 대분류 (예: FD 음식, VE 관광지). cat1~3과 별개 체계 | 확정(원천 필드) |
| lclsSystm2 | CSV 텍스트 · 문자열 | 0.0% | 51 |  | K5 분류 (보조) | lclsSystm2 | 값 그대로 | 신분류체계 중분류 | 확정(원천 필드) |
| lclsSystm3 | CSV 텍스트 · 문자열 | 0.0% | 182 |  | K5 분류 (보조) | lclsSystm3 | 값 그대로 | 신분류체계 소분류 | 확정(원천 필드) |
| normalized_category | CSV 텍스트 · 문자열 | 0.0% | 7 |  | K5 분류 | contenttypeid | contenttypeid를 CONTENT_TYPE_MAP으로 변환, 미정의 값은 other | tourist_attraction, cultural_facility, event, travel_course, leisure_sports, accommodation, shopping, food, other | 확정(코드 추적) |
| area_code | CSV 텍스트 · 정수 형태 | 58.5% | 17 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | areacode | 값 그대로. 원천에 없으면 빈 값(다른 체계 값으로 채우지 않음) | TourAPI 자체 지역코드. 군산이 속한 전북은 37. 교안 K1(10자리 법정동코드)과 다른 체계 | 확정(코드 추적) |
| sigungu_code | CSV 텍스트 · 정수 형태 | 58.5% | 31 |  | K1 관련 (TourAPI 자체 코드, 법정동코드 아님) | sigungucode | 값 그대로. 원천에 없으면 빈 값(다른 체계 값으로 채우지 않음) | area_code 안에서만 유일한 시군구 번호. 군산은 37 안의 2 | 확정(코드 추적) |
| ldong_regn_cd | CSV 텍스트 · 정수 형태 | 0.0% | 16 |  | K1 관련 (법정동 체계, 구 지역코드와 별도 열) | lDongRegnCd | 값 그대로. 원천에 없으면 빈 값 | 원천 법정동 시도 코드. 대부분 2자리이며 원천 값을 바꾸지 않는다(세종은 36110, 전남광주통합은 12). 군산은 52 | 확정(코드 추적) |
| ldong_signgu_cd | CSV 텍스트 · 정수 형태 | 0.0% | 110 |  | K1 관련 (법정동 체계, 구 지역코드와 별도 열) | lDongSignguCd | 값 그대로. 원천에 없으면 빈 값 | ldong_regn_cd 안의 시군구 번호. 군산은 52 안의 130 | 확정(코드 추적) |
| zipcode | CSV 텍스트 · 문자열 | 0.4% | 5204 |  | 서비스 속성 | zipcode | 값 그대로 | 5자리 우편번호. 앞자리 0이 있을 수 있어 문자열 | 확정(원천 필드) |
| tel | CSV 텍스트 · 문자열 | 100.0% | 2 |  | 서비스 속성 | tel | 값 그대로 | 업소·시설 대표 전화. 전국 9,629건 중 2건만 값 있음 | 확정(원천 필드) |
| first_image | CSV 텍스트 · URL | 17.1% | 7983 |  | 서비스 속성 | firstimage | 값 그대로 | 원본 대표 이미지 주소. 이미지별 저작권 유형 확인 필요 | 확정(원천 필드) |
| created_time | CSV 텍스트 · 정수 형태 | 0.0% | 8351 |  | K4 시간 | createdtime | 값 그대로 (ISO 변환 전) | 콘텐츠 최초 등록 시각. 14자리 숫자열로 저장되며 시간대 표기는 없음 | 확정(원천 필드) |
| modified_time | CSV 텍스트 · 정수 형태 | 0.0% | 7306 |  | K4 시간 | modifiedtime | 값 그대로 (ISO 변환 전) | 콘텐츠 최종 수정 시각 | 확정(원천 필드) |
| detail_status | CSV 텍스트 · 문자열 | 0.0% | 3 |  | 품질 플래그 | (detail_cache.json) | 수집 캐시 상태 기록 | fetched(상세 수집 완료), not_collected(미수집), no_data, error:… 중 하나. acc_* 값 해석의 전제 | 확정(코드 추적) |
| acc_wheelchair_raw | CSV 텍스트 · 문자열 | 97.7% | 167 |  | 서비스 속성 (무장애) | detailWithTour2.wheelchair | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 예: '대여가능' | 확정(원천 필드) |
| acc_wheelchair_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_wheelchair_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_exit_raw | CSV 텍스트 · 문자열 | 92.5% | 201 |  | 서비스 속성 (무장애) | detailWithTour2.exit | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 주출입구 턱·출입문 유형 | 확정(원천 필드) |
| acc_exit_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_exit_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_elevator_raw | CSV 텍스트 · 문자열 | 96.9% | 68 |  | 서비스 속성 (무장애) | detailWithTour2.elevator | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_elevator_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_elevator_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_parking_raw | CSV 텍스트 · 문자열 | 93.1% | 391 |  | 서비스 속성 (무장애) | detailWithTour2.parking | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_parking_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_parking_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_restroom_raw | CSV 텍스트 · 문자열 | 93.9% | 259 |  | 서비스 속성 (무장애) | detailWithTour2.restroom | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_restroom_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_restroom_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_route_raw | CSV 텍스트 · 문자열 | 91.6% | 202 |  | 서비스 속성 (무장애) | detailWithTour2.route | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 출입구까지의 경사·단차 | 확정(원천 필드) |
| acc_route_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_route_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_room_raw | CSV 텍스트 · 문자열 | 99.6% | 30 |  | 서비스 속성 (무장애) | detailWithTour2.room | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 숙박시설 대상 | 확정(원천 필드) |
| acc_room_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_room_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_ticketoffice_raw | CSV 텍스트 · 문자열 | 99.9% | 5 |  | 서비스 속성 (무장애) | detailWithTour2.ticketoffice | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_ticketoffice_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_ticketoffice_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_promotion_raw | CSV 텍스트 · 문자열 | 100.0% | 2 |  | 서비스 속성 (무장애) | detailWithTour2.promotion | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_promotion_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_promotion_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_braileblock_raw | CSV 텍스트 · 문자열 | 98.4% | 77 |  | 서비스 속성 (무장애) | detailWithTour2.braileblock | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_braileblock_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_braileblock_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_brailepromotion_raw | CSV 텍스트 · 문자열 | 99.3% | 46 |  | 서비스 속성 (무장애) | detailWithTour2.brailepromotion | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_brailepromotion_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_brailepromotion_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_audioguide_raw | CSV 텍스트 · 문자열 | 99.4% | 46 |  | 서비스 속성 (무장애) | detailWithTour2.audioguide | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_audioguide_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_audioguide_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_videoguide_raw | CSV 텍스트 · 문자열 | 100.0% | 1 |  | 서비스 속성 (무장애) | detailWithTour2.videoguide | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 1건만 값 있음 | 확정(원천 필드) |
| acc_videoguide_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_videoguide_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_signguide_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | detailWithTour2.signguide | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 | 추정 |
| acc_signguide_available | CSV 텍스트 · True/False | 89.6% | 1 |  | 서비스 속성 (무장애) | acc_signguide_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 추정 |
| acc_guidesystem_raw | CSV 텍스트 · 문자열 | 99.9% | 8 |  | 서비스 속성 (무장애) | detailWithTour2.guidesystem | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 촉지도, 핸드레일 점자 표시 등 | 확정(원천 필드) |
| acc_guidesystem_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_guidesystem_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_guidehuman_raw | CSV 텍스트 · 문자열 | 99.6% | 13 |  | 서비스 속성 (무장애) | detailWithTour2.guidehuman | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_guidehuman_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_guidehuman_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_helpdog_raw | CSV 텍스트 · 문자열 | 99.1% | 11 |  | 서비스 속성 (무장애) | detailWithTour2.helpdog | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_helpdog_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_helpdog_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_blindhandicapetc_raw | CSV 텍스트 · 문자열 | 99.6% | 25 |  | 서비스 속성 (무장애) | detailWithTour2.blindhandicapetc | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_blindhandicapetc_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_blindhandicapetc_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_hearinghandicapetc_raw | CSV 텍스트 · 문자열 | 99.9% | 9 |  | 서비스 속성 (무장애) | detailWithTour2.hearinghandicapetc | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_hearinghandicapetc_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_hearinghandicapetc_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_hearingroom_raw | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 (무장애) | detailWithTour2.hearingroom | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 | 추정 |
| acc_hearingroom_available | CSV 텍스트 · True/False | 89.6% | 1 |  | 서비스 속성 (무장애) | acc_hearingroom_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 추정 |
| acc_auditorium_raw | CSV 텍스트 · 문자열 | 99.5% | 47 |  | 서비스 속성 (무장애) | detailWithTour2.auditorium | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_auditorium_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_auditorium_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_publictransport_raw | CSV 텍스트 · 문자열 | 98.0% | 186 |  | 서비스 속성 (무장애) | detailWithTour2.publictransport | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 버스·지하철 하차 지점과 도보 거리 | 확정(원천 필드) |
| acc_publictransport_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_publictransport_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_stroller_raw | CSV 텍스트 · 문자열 | 98.6% | 98 |  | 서비스 속성 (무장애) | detailWithTour2.stroller | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_stroller_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_stroller_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_lactationroom_raw | CSV 텍스트 · 문자열 | 98.4% | 81 |  | 서비스 속성 (무장애) | detailWithTour2.lactationroom | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_lactationroom_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_lactationroom_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_babysparechair_raw | CSV 텍스트 · 문자열 | 99.4% | 22 |  | 서비스 속성 (무장애) | detailWithTour2.babysparechair | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_babysparechair_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_babysparechair_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_infantsfamilyetc_raw | CSV 텍스트 · 문자열 | 98.9% | 85 |  | 서비스 속성 (무장애) | detailWithTour2.infantsfamilyetc | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. | 확정(원천 필드) |
| acc_infantsfamilyetc_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_infantsfamilyetc_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_handicapetc_raw | CSV 텍스트 · 문자열 | 98.3% | 91 |  | 서비스 속성 (무장애) | detailWithTour2.handicapetc | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 의자식 테이블, 전동보장구 충전기 등 | 확정(원천 필드) |
| acc_handicapetc_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_handicapetc_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 확정(코드 추적) |
| acc_bigprint_raw | CSV 텍스트 · 문자열 | 100.0% | 2 |  | 서비스 속성 (무장애) | detailWithTour2.bigprint | NFC·공백 정리. 상세 미수집 레코드는 빈 값 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 2건만 값 있고 내용이 위치 안내라 명칭과 값의 대응이 약함 | 추정 |
| acc_bigprint_available | CSV 텍스트 · True/False | 89.6% | 2 |  | 서비스 속성 (무장애) | acc_bigprint_raw | 원문이 있으면 True, 상세를 수집했는데 원문이 없으면 False, 미수집이면 빈 값 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 | 추정 |
| K1_name | CSV 텍스트 · 문자열 | 0.0% | 9599 |  | 구 임시 컬럼 (교안 K번호와 다름) | normalized_name | normalized_name 복사 | 초기 스크립트의 임시 연결키. 교안 K1(행정구역 코드)이 아니며 정제 산출물에서는 쓰지 않음 | 확정(코드 추적) |
| K2_address | CSV 텍스트 · 문자열 | 0.0% | 8579 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | normalized_address | normalized_address 복사 | 교안 K2는 좌표인데 이 컬럼은 주소 | 확정(코드 추적) |
| K3_latitude | CSV 텍스트 · 실수 형태 | 0.1% | 8762 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | latitude | latitude 복사 | 교안 K3는 주소인데 이 컬럼은 위도 | 확정(코드 추적) |
| K4_longitude | CSV 텍스트 · 실수 형태 | 0.1% | 8762 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | longitude | longitude 복사 | 교안 K4는 시간인데 이 컬럼은 경도 | 확정(코드 추적) |
| K5_category | CSV 텍스트 · 문자열 | 0.0% | 7 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할도 K5 분류 | normalized_category | normalized_category 복사 | normalized_category와 같은 값 | 확정(코드 추적) |

## Foodservice 군산 원시 (식품안전나라 I1200)

**데이터셋 기본정보**

- 제공기관: 식품의약품안전처 데이터활용서비스
- 단계: Raw
- 명세 대상 파일: data/raw/foodservice/foodservice_gunsan_raw.csv
- 원본(Raw) 파일: data/raw/foodservice/foodservice_gunsan_raw.csv, data/raw/foodservice/foodservice_raw.csv (전국 3,160,064건, 같은 헤더)
- 정규화 파일: —
- 정제(Clean) 파일: data/clean/foodservice.csv
- 전체 레코드 수: 18,404건
- 군산 레코드 수: 18,404건 (전 건 군산)
- 컬럼 수: 22개
- PK: BSN_LCNS_LEDG_NO
- 주요 연결키: 원천 단계
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: 정제 파이프라인의 직접 입력. 폐업 12,051건과 서비스 밖 업종 378건이 정제에서 빠진다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| BSN_LCNS_LEDG_NO | BSSH_NM | INDUTY_NM | PRMS_DT | LOCP_ADDR | SITE_X | SITE_Y | CLSBIZ_DT |
|---|---|---|---|---|---|---|---|
| 1999001002176822 | (구)동양식당 | 일반음식점 | 19990329 | 전북특별자치도 군산시 | 126.7406141 | 35.9693869 | 20010221 |
| 2019001000110775 | (사)군산발전포럼 | 일반음식점 | 20190326 | 전북특별자치도 군산시 | 126.746475 | 35.9641929 | 20190408 |
| 2019001000135769 | (사)군산시새마을회 | 일반음식점 | 20190411 | 전북특별자치도 군산시 | 126.657023 | 35.9497088 | 20190507 |
| 2019001000110430 | (사)한국농업경영인군산시연합회 | 일반음식점 | 20190326 | 전북특별자치도 군산시 | 126.746475 | 35.9641929 | 20190327 |
| 2019001000112763 | (사)한국농업경영인군산시연합회 | 일반음식점 | 20190327 | 전북특별자치도 군산시 | 126.746475 | 35.9641929 | 20190408 |

**컬럼 명세** (22개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| LCNS_NO | 인허가번호 | 문자열/식별자 (예: 19990484140) |
| BSSH_NM | 업소명 | 문자열 (예: (구)동양식당) |
| PRSDNT_NM | 대표자명 | 문자열 (전체 결측 — 값 예시 없음) |
| INDUTY_NM | 업종명 | 문자열/범주 (예: 일반음식점) |
| PRMS_DT | 인허가일자 | 날짜 (YYYYMMDD 문자열) (예: 19990329) |
| LOCP_ADDR | 소재지 주소 | 문자열 (예: 전북특별자치도 군산시) |
| TELNO | 전화번호 | 문자열 (전체 결측 — 값 예시 없음) |
| INSTT_NM | 인허가(관할) 기관명 | 문자열 (예: 전북특별자치도 군산시) |
| HG_LV | 위생등급 (추정) | 문자열/범주 (예: 적합) |
| ASGN_GIGAN_FROM | 지정기간 시작일 (추정) | 날짜 (YYYYMMDD 문자열) (예: 20250124) |
| ASGN_GIGAN_TO | 지정기간 종료일 (추정) | 날짜 (YYYYMMDD 문자열) (예: 20270123) |
| PART_GBN | 의미 확인 필요 | 문자열/범주 (예: 지정) |
| JOIN_YMD | 의미 확인 필요 | 날짜 (추정) (전체 결측 — 값 예시 없음) |
| APPT_YMD | 의미 확인 필요 | 날짜 (추정) (전체 결측 — 값 예시 없음) |
| CALC_YMD | 의미 확인 필요 | 날짜 (추정) (전체 결측 — 값 예시 없음) |
| CLSBIZ_DT | 폐업일자 | 날짜 (YYYYMMDD 문자열) (예: 20010221) |
| SITE_X | X좌표 (경도로 사용) | 실수 (예: 126.7406141) |
| SITE_Y | Y좌표 (위도로 사용) | 실수 (예: 35.9693869) |
| LAST_UPDT_DTM | 최종 수정일시 | 일시 (마이크로초 포함 문자열) (예: 2024-01-17 20:38:22.174902) |
| CRET_DTM | 생성일시 | 일시 (마이크로초 포함 문자열) (예: 2015-05-23 02:04:58.522229) |
| BSN_LCNS_LEDG_NO | 영업 인허가 대장 번호 | 문자열/식별자 (예: 1999001002176822) |
| PET_OUTIN_YN | 반려동물 출입 가능 여부 (추정) | 문자열/범주 (Y/N) (예: N) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| LCNS_NO | CSV 텍스트 · 정수 형태 | 0.0% | 18401 |  | 서비스 속성 | (원천) |  | 영업 인허가 번호. 11자리 숫자 모양이지만 문자열. 18,404건 중 18,401종이라 고유하지 않음 (PK는 BSN_LCNS_LEDG_NO) | 확정(원천 필드) |
| BSSH_NM | CSV 텍스트 · 문자열 | 0.0% | 15383 |  | 매칭 보조 | (원천) |  | 영업장 상호 | 확정(원천 필드) |
| PRSDNT_NM | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  |  | (원천) |  | 개인정보. 군산 원시 18,404건 전체 결측으로 제공됨 | 확정(원천 필드) |
| INDUTY_NM | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | (원천) |  | 일반음식점, 휴게음식점, 제과점영업, 유흥주점영업, 단란주점, 위탁급식영업 | 확정(원천 필드) |
| PRMS_DT | CSV 텍스트 · 정수 형태 | 0.0% | 7594 |  | K4 시간 | (원천) |  | 영업 인허가(신고) 일자 | 확정(원천 필드) |
| LOCP_ADDR | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K3 주소 | (원천) |  | 영업장 주소. 군산 원시 대부분이 '전북특별자치도 군산시'처럼 시군구까지만 들어 있어 주소 매칭에 쓸 수 없음 | 확정(원천 필드) |
| TELNO | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) |  | 군산 원시 전체 결측 | 확정(원천 필드) |
| INSTT_NM | CSV 텍스트 · 문자열 | 0.0% | 1 |  |  | (원천) |  | 관할 행정기관 이름. 코드가 아니므로 K1로 쓸 수 없음 | 확정(원천 필드) |
| HG_LV | CSV 텍스트 · 문자열 | 98.2% | 1 |  | 서비스 속성 | (원천) |  | 값은 '적합' 한 종류(333건)뿐이다. 위생등급제의 등급명(매우우수/우수/좋음)과 맞지 않아 실제로는 지정·평가 결과일 가능성이 있다. 공식 명세 확인 필요 | 추정 |
| ASGN_GIGAN_FROM | CSV 텍스트 · 정수 형태 | 98.2% | 193 |  | K4 시간 | (원천) |  | HG_LV 값이 있는 행에만 존재. 무엇의 지정기간인지 공식 명세 미확인 | 추정 |
| ASGN_GIGAN_TO | CSV 텍스트 · 정수 형태 | 98.2% | 193 |  | K4 시간 | (원천) |  | ASGN_GIGAN_FROM과 짝 | 추정 |
| PART_GBN | CSV 텍스트 · 문자열 | 100.0% | 1 |  |  | (원천) |  | 값은 '지정' 3건뿐. 기존 문서는 '구분'과 '참여구분'으로 서로 다르게 적었고 공식 명세로 확인하지 못함 | 의미 확인 필요 |
| JOIN_YMD | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  |  | (원천) |  | 전체 결측. 이름으로는 가입·참여 일자로 보이나 확인 불가 | 의미 확인 필요 |
| APPT_YMD | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  |  | (원천) |  | 전체 결측. 이름으로는 지정 일자로 보이나 확인 불가 | 의미 확인 필요 |
| CALC_YMD | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  |  | (원천) |  | 전체 결측. 이름으로는 산정 일자로 보이나 확인 불가 | 의미 확인 필요 |
| CLSBIZ_DT | CSV 텍스트 · 정수 형태 | 34.5% | 5079 |  | K4 시간 · 서비스 범위 판정 | (원천) |  | 값이 있으면 폐업, 비어 있으면 영업 중으로 해석한다 | 확정(원천 필드) |
| SITE_X | CSV 텍스트 · 실수 형태 | 0.7% | 10447 |  | K2 좌표 | (원천) |  | 값 범위가 경도(126~127)와 맞아 경도로 쓴다. 원천의 공식 좌표계(CRS) 선언은 확인하지 못함 | 추정 |
| SITE_Y | CSV 텍스트 · 실수 형태 | 0.7% | 10404 |  | K2 좌표 | (원천) |  | 값 범위가 위도(35~36)와 맞아 위도로 쓴다. 공식 CRS 미확인 | 추정 |
| LAST_UPDT_DTM | CSV 텍스트 · 일시 형태 | 0.0% | 4192 |  | K4 시간 | (원천) |  | 대부분 2024-01-17~18에 몰려 있어 개별 업소 수정일이 아니라 일괄 갱신 시각으로 보인다 | 확정(원천 필드) |
| CRET_DTM | CSV 텍스트 · 일시 형태 | 0.0% | 4855 |  | K4 시간 | (원천) |  | 레코드 생성 시각 | 확정(원천 필드) |
| BSN_LCNS_LEDG_NO | CSV 텍스트 · 정수 형태 | 0.0% | 18404 | PK | PK | (원천) |  | 16자리 숫자 모양의 고유 식별자. 18,404건 모두 고유. 정확한 공식 한글명은 미확인 | 추정 |
| PET_OUTIN_YN | CSV 텍스트 · 문자열 | 97.2% | 2 |  | 서비스 속성 | (원천) |  | Y 9건, N 508건, 나머지 결측. 이름으로 추정한 의미이며 공식 명세 미확인 | 추정 |

## Foodservice 정규화본 (군산 필터)

**데이터셋 기본정보**

- 제공기관: 식품의약품안전처 데이터활용서비스
- 단계: Normalized/Filtered
- 명세 대상 파일: data/filtered/gunsan/foodservice_gunsan.csv
- 원본(Raw) 파일: data/raw/foodservice/foodservice_raw.csv
- 정규화 파일: data/normalized/foodservice_normalized.csv (전국, 약 1GB, 헤더만 대조) → data/filtered/gunsan/foodservice_gunsan.csv
- 정제(Clean) 파일: —
- 전체 레코드 수: 18,402건
- 군산 레코드 수: 18,402건 (주소에 '군산시' 포함. 폐업 포함)
- 컬럼 수: 23개
- PK: source_id
- 주요 연결키: 원천 단계
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: 전국 정규화본을 주소로 걸러 낸 군산분. 현재 정제 파이프라인은 이 파일이 아니라 군산 원시 파일을 입력으로 쓴다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| source_id | name | address | latitude | longitude | business_type | business_status |
|---|---|---|---|---|---|---|
| 1999001002176822 | (구)동양식당 | 전북특별자치도 군산시 | 35.9693869 | 126.7406141 | 일반음식점 | closed |
| 2019001000110775 | (사)군산발전포럼 | 전북특별자치도 군산시 | 35.9641929 | 126.746475 | 일반음식점 | closed |
| 2019001000135769 | (사)군산시새마을회 | 전북특별자치도 군산시 | 35.9497088 | 126.657023 | 일반음식점 | closed |
| 2019001000110430 | (사)한국농업경영인군산시연합회 | 전북특별자치도 군산시 | 35.9641929 | 126.746475 | 일반음식점 | closed |
| 2019001000112763 | (사)한국농업경영인군산시연합회 | 전북특별자치도 군산시 | 35.9641929 | 126.746475 | 일반음식점 | closed |

**컬럼 명세** (23개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source | 원천 시스템 식별자 | 문자열/범주 (예: FOOD_SAFETY_I1200) |
| source_id | 업소 고유 식별자 | 문자열/식별자 (예: 1999001002176822) |
| license_no | 인허가번호 | 문자열/식별자 (예: 19990484140) |
| name | 업소명 | 문자열 (예: (구)동양식당) |
| normalized_name | 정규화 업소명 (공백 제거 비교키) | 문자열 (예: (구)동양식당) |
| address | 소재지 주소 | 문자열 (예: 전북특별자치도 군산시) |
| normalized_address | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시) |
| latitude | 위도 (WGS84 가정) | 실수 (예: 35.9693869) |
| longitude | 경도 (WGS84 가정) | 실수 (예: 126.7406141) |
| business_type | 업종명 (원문) | 문자열/범주 (예: 일반음식점) |
| normalized_business_type | 정규화 업종 | 문자열/범주 (예: restaurant) |
| phone | 전화번호 | 문자열 (전체 결측 — 값 예시 없음) |
| hygiene_grade | 위생등급 (추정) | 문자열/범주 (예: 적합) |
| pet_allowed | 반려동물 출입 가능 여부 (추정) | 문자열/범주 (Y/N) (예: N) |
| license_date | 인허가일자 | 날짜 (YYYYMMDD 문자열) (예: 19990329) |
| closed_date | 폐업일자 | 날짜 (YYYYMMDD 문자열) (예: 20010221) |
| business_status | 영업 상태 | 문자열/범주 (예: closed) |
| last_updated | 최종 수정일시 | 일시 (마이크로초 포함 문자열) (예: 2024-01-17 20:38:22.174902) |
| K1_name | (구 임시) 업소명 비교키 복사 | 문자열 (예: (구)동양식당) |
| K2_address | (구 임시) 정규화 주소 복사 | 문자열 (예: 전북특별자치도 군산시) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 35.9693869) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 126.7406141) |
| K5_category | (구 임시) 분류 고정값 | 문자열/범주 (예: food) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정값 FOOD_SAFETY_I1200 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 18402 | PK | PK | BSN_LCNS_LEDG_NO | 대장번호 → 없으면 인허가번호 → 없으면 '이름\|주소' 순으로 대체 | TourAPI contentid와는 다른 체계 | 확정(코드 추적) |
| license_no | CSV 텍스트 · 정수 형태 | 0.0% | 18400 |  | 서비스 속성 | LCNS_NO | 공백 정리 |  | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 15382 |  | 매칭 보조 | BSSH_NM | NFC·공백 정리 |  | 확정(코드 추적) |
| normalized_name | CSV 텍스트 · 문자열 | 0.0% | 15277 |  | 매칭 보조 | BSSH_NM | name에서 내부 공백 제거 |  | 확정(코드 추적) |
| address | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 | LOCP_ADDR | NFC·공백 정리 | 군산 데이터는 시군구까지만 들어 있음 | 확정(코드 추적) |
| normalized_address | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 | LOCP_ADDR | address와 동일 (추가 표준화 없음) |  | 확정(코드 추적) |
| latitude | CSV 텍스트 · 실수 형태 | 0.7% | 10402 |  | K2 좌표 | SITE_Y | SITE_X/SITE_Y를 값 범위로 위도·경도에 배정, 한국 범위 밖이면 빈 값 | 좌표계 변환은 하지 않음. 원천 CRS 미확인 | 확정(코드 추적) |
| longitude | CSV 텍스트 · 실수 형태 | 0.7% | 10445 |  | K2 좌표 | SITE_X | latitude와 동일 규칙 |  | 확정(코드 추적) |
| business_type | CSV 텍스트 · 문자열 | 0.0% | 6 |  | K5 분류 | INDUTY_NM | 공백 정리 |  | 확정(코드 추적) |
| normalized_business_type | CSV 텍스트 · 문자열 | 0.0% | 5 |  | K5 분류 | INDUTY_NM | 일반음식점→restaurant, 휴게음식점→cafe_or_snack, 제과점영업→bakery, 집단급식소→institutional_catering, 위탁급식영업→contract_catering, 그 외→other |  | 확정(코드 추적) |
| phone | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | TELNO | 공백 정리 | 원천이 전체 결측 | 확정(코드 추적) |
| hygiene_grade | CSV 텍스트 · 문자열 | 98.2% | 1 |  | 서비스 속성 | HG_LV | 공백 정리 | 값은 '적합'뿐. HG_LV의 의미 자체가 미확정 | 추정 |
| pet_allowed | CSV 텍스트 · 문자열 | 97.2% | 2 |  | 서비스 속성 | PET_OUTIN_YN | 대문자화 | 원천 의미가 추정 상태 | 추정 |
| license_date | CSV 텍스트 · 정수 형태 | 0.0% | 7594 |  | K4 시간 | PRMS_DT | 공백 정리 (ISO 변환 전) |  | 확정(코드 추적) |
| closed_date | CSV 텍스트 · 정수 형태 | 34.5% | 5079 |  | K4 시간 | CLSBIZ_DT | 공백 정리 |  | 확정(코드 추적) |
| business_status | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 서비스 범위 판정 | CLSBIZ_DT | 폐업일자가 있으면 closed, 없으면 active |  | 확정(코드 추적) |
| last_updated | CSV 텍스트 · 일시 형태 | 0.0% | 4191 |  | K4 시간 | LAST_UPDT_DTM | 공백 정리 | 일괄 갱신 시각으로 보임 | 확정(코드 추적) |
| K1_name | CSV 텍스트 · 문자열 | 0.0% | 15277 |  | 구 임시 컬럼 (교안 K번호와 다름) | normalized_name | normalized_name 복사 | 교안 K1(행정구역 코드)이 아님 | 확정(코드 추적) |
| K2_address | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | normalized_address | 복사 |  | 확정(코드 추적) |
| K3_latitude | CSV 텍스트 · 실수 형태 | 0.7% | 10402 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | latitude | 복사 |  | 확정(코드 추적) |
| K4_longitude | CSV 텍스트 · 실수 형태 | 0.7% | 10445 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | longitude | 복사 |  | 확정(코드 추적) |
| K5_category | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 구 임시 컬럼 (교안 K번호와 다름) | (상수) | 모든 행에 'food' 기록 | 업종과 무관하게 food 고정 | 확정(코드 추적) |

## Foodservice 군산 정규화본 (초기 버전)

**데이터셋 기본정보**

- 제공기관: 식품의약품안전처 데이터활용서비스
- 단계: Normalized
- 명세 대상 파일: data/normalized/foodservice_gunsan_normalized.csv
- 원본(Raw) 파일: data/raw/foodservice/foodservice_gunsan_raw.csv
- 정규화 파일: data/normalized/foodservice_gunsan_normalized.csv
- 정제(Clean) 파일: —
- 전체 레코드 수: 5,975건
- 군산 레코드 수: 5,975건 (영업 중·서비스 업종)
- 컬럼 수: 21개
- PK: source_id
- 주요 연결키: 원천 단계
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: closed_date·business_status가 없는 초기 정규화본. TourAPI↔Foodservice 매칭(data/mapped)에 쓰였다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| source_id | name | address | latitude | longitude | business_type |
|---|---|---|---|---|---|
| 2002001002178711 | (유)금강장례예식장 | 전북특별자치도 군산시 | 35.9834632 | 126.7442689 | 일반음식점 |
| 2010001002181518 | (유)베니키아아리울 | 전북특별자치도 군산시 | 35.9463273 | 126.5615912 | 일반음식점 |
| 2024001000360177 | (유)아웃백스테이크하우스코리아 군산롯데몰점 | 전북특별자치도 군산시 | 35.9764131 | 126.739141 | 일반음식점 |
| 2001001002178060 | (유)엠앤제이 | 전북특별자치도 군산시 | 35.9779674 | 126.7371142 | 일반음식점 |
| 2011001002181683 | (주)쌈촌 | 전북특별자치도 군산시 | 35.9660956 | 126.7161252 | 일반음식점 |

**컬럼 명세** (21개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source | 원천 시스템 식별자 | 문자열/범주 (예: FOOD_SAFETY_I1200) |
| source_id | 업소 고유 식별자 | 문자열/식별자 (예: 2002001002178711) |
| license_no | 인허가번호 | 문자열/식별자 (예: 20020484416) |
| name | 업소명 | 문자열 (예: (유)금강장례예식장) |
| normalized_name | 정규화 업소명 (공백 제거 비교키) | 문자열 (예: (유)금강장례예식장) |
| address | 소재지 주소 | 문자열 (예: 전북특별자치도 군산시) |
| normalized_address | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시) |
| latitude | 위도 (WGS84 가정) | 실수 (예: 35.9834632) |
| longitude | 경도 (WGS84 가정) | 실수 (예: 126.7442689) |
| business_type | 업종명 (원문) | 문자열/범주 (예: 일반음식점) |
| normalized_business_type | 정규화 업종 | 문자열/범주 (예: restaurant) |
| phone | 전화번호 | 문자열 (전체 결측 — 값 예시 없음) |
| hygiene_grade | 위생등급 (추정) | 문자열/범주 (예: 적합) |
| pet_allowed | 반려동물 출입 가능 여부 (추정) | 문자열/범주 (Y/N) (예: N) |
| license_date | 인허가일자 | 날짜 (YYYYMMDD 문자열) (예: 20020515) |
| last_updated | 최종 수정일시 | 일시 (마이크로초 포함 문자열) (예: 2024-01-18 18:49:53.645643) |
| K1_name | (구 임시) 업소명 비교키 복사 | 문자열 (예: (유)금강장례예식장) |
| K2_address | (구 임시) 정규화 주소 복사 | 문자열 (예: 전북특별자치도 군산시) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 35.9834632) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 126.7442689) |
| K5_category | (구 임시) 분류 고정값 | 문자열/범주 (예: food) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정값 FOOD_SAFETY_I1200 |  | 확정(코드 추적) |
| source_id | CSV 텍스트 · 정수 형태 | 0.0% | 5975 | PK | PK | BSN_LCNS_LEDG_NO | 대장번호 → 없으면 인허가번호 → 없으면 '이름\|주소' 순으로 대체 | TourAPI contentid와는 다른 체계 | 확정(코드 추적) |
| license_no | CSV 텍스트 · 정수 형태 | 0.0% | 5975 |  | 서비스 속성 | LCNS_NO | 공백 정리 |  | 확정(코드 추적) |
| name | CSV 텍스트 · 문자열 | 0.0% | 5725 |  | 매칭 보조 | BSSH_NM | NFC·공백 정리 |  | 확정(코드 추적) |
| normalized_name | CSV 텍스트 · 문자열 | 0.0% | 5708 |  | 매칭 보조 | BSSH_NM | name에서 내부 공백 제거 |  | 확정(코드 추적) |
| address | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 | LOCP_ADDR | NFC·공백 정리 | 군산 데이터는 시군구까지만 들어 있음 | 확정(코드 추적) |
| normalized_address | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K3 주소 | LOCP_ADDR | address와 동일 (추가 표준화 없음) |  | 확정(코드 추적) |
| latitude | CSV 텍스트 · 실수 형태 | 0.1% | 4486 |  | K2 좌표 | SITE_Y | SITE_X/SITE_Y를 값 범위로 위도·경도에 배정, 한국 범위 밖이면 빈 값 | 좌표계 변환은 하지 않음. 원천 CRS 미확인 | 확정(코드 추적) |
| longitude | CSV 텍스트 · 실수 형태 | 0.1% | 4503 |  | K2 좌표 | SITE_X | latitude와 동일 규칙 |  | 확정(코드 추적) |
| business_type | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | INDUTY_NM | 공백 정리 |  | 확정(코드 추적) |
| normalized_business_type | CSV 텍스트 · 문자열 | 0.0% | 3 |  | K5 분류 | INDUTY_NM | 일반음식점→restaurant, 휴게음식점→cafe_or_snack, 제과점영업→bakery, 집단급식소→institutional_catering, 위탁급식영업→contract_catering, 그 외→other |  | 확정(코드 추적) |
| phone | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | TELNO | 공백 정리 | 원천이 전체 결측 | 확정(코드 추적) |
| hygiene_grade | CSV 텍스트 · 문자열 | 95.2% | 1 |  | 서비스 속성 | HG_LV | 공백 정리 | 값은 '적합'뿐. HG_LV의 의미 자체가 미확정 | 추정 |
| pet_allowed | CSV 텍스트 · 문자열 | 93.2% | 2 |  | 서비스 속성 | PET_OUTIN_YN | 대문자화 | 원천 의미가 추정 상태 | 추정 |
| license_date | CSV 텍스트 · 정수 형태 | 0.0% | 3827 |  | K4 시간 | PRMS_DT | 공백 정리 (ISO 변환 전) |  | 확정(코드 추적) |
| last_updated | CSV 텍스트 · 일시 형태 | 0.0% | 2553 |  | K4 시간 | LAST_UPDT_DTM | 공백 정리 | 일괄 갱신 시각으로 보임 | 확정(코드 추적) |
| K1_name | CSV 텍스트 · 문자열 | 0.0% | 5708 |  | 구 임시 컬럼 (교안 K번호와 다름) | normalized_name | normalized_name 복사 | 교안 K1(행정구역 코드)이 아님 | 확정(코드 추적) |
| K2_address | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | normalized_address | 복사 |  | 확정(코드 추적) |
| K3_latitude | CSV 텍스트 · 실수 형태 | 0.1% | 4486 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | latitude | 복사 |  | 확정(코드 추적) |
| K4_longitude | CSV 텍스트 · 실수 형태 | 0.1% | 4503 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | longitude | 복사 |  | 확정(코드 추적) |
| K5_category | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 구 임시 컬럼 (교안 K번호와 다름) | (상수) | 모든 행에 'food' 기록 | 업종과 무관하게 food 고정 | 확정(코드 추적) |

## Pet Tour 군산 정규화본 (JSON)

**데이터셋 기본정보**

- 제공기관: 한국관광공사
- 단계: Normalized
- 명세 대상 파일: data/normalized/tourapi_gunsan_pet_normalized.json
- 원본(Raw) 파일: data/raw/tourapi/pet/pet_tour_gunsan_raw.json
- 정규화 파일: data/normalized/tourapi_gunsan_pet_normalized.json
- 정제(Clean) 파일: data/clean/pet_tour.csv
- 전체 레코드 수: 115건
- 군산 레코드 수: 115건 (조회 결과 원본. 군산 범위 밖 1건 포함)
- 컬럼 수: 28개
- PK: source_id (= contentid)
- 주요 연결키: 원천 단계
- 수집·갱신일: 2026-10-06
- 라이선스: 이용허락범위 제한 없음
- 원천 데이터와의 관계: 정제 입력. 정제본에는 etc_acmpy_info_raw, raw_pet_fields, 구 임시 K 컬럼이 빠진다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| contentid | name | address | pet_data_status | pet_allowed | acmpy_type |
|---|---|---|---|---|---|
| 2568281 | 갈비스토리 | 전북특별자치도 군산시 하나운1길 15 (나운동) | NO_DATA |  |  |
| 2569871 | 게스트하우스 소설여행 | 전북특별자치도 군산시 월명로 516-1 (신흥동) | NO_DATA |  |  |
| 2605528 | 경암동 철길마을 | 전북특별자치도 군산시 경촌4길 14 (경암동) | AVAILABLE | true | 전구역 동반가능 |
| 133561 | 계곡가든꽃게장 | 전북특별자치도 군산시 개정면 금강로 470 | NO_DATA |  |  |
| 2703743 | 고군산대교 | 전북특별자치도 군산시 옥도면 | NO_DATA |  |  |

**컬럼 명세** (28개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source | 원천 시스템 식별자 | 문자열/범주 (예: TOUR_API) |
| source_id | 관광 콘텐츠 고유번호 | 문자열/식별자 (예: 2568281) |
| contentid | TourAPI 콘텐츠 ID | 문자열/식별자 (예: 2568281) |
| name | 장소명 (원문) | 문자열 (예: 갈비스토리) |
| normalized_name | 정규화 장소명 (공백 제거 비교키) | 문자열 (예: 갈비스토리) |
| address | 주소 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| normalized_address | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| latitude | 위도 (WGS84) | 실수 (예: 35.9679251522) |
| longitude | 경도 (WGS84) | 실수 (예: 126.6982062510) |
| normalized_category | 정규화 분류 | 문자열/범주 (예: food) |
| pet_data_status | 반려동물 정보 등록 상태 | 문자열/범주 (예: NO_DATA) |
| pet_allowed | 반려동물 동반 가능 여부 | 불리언(결측 허용) (예: true) |
| acmpy_type | 동반 유형 | 문자열 (예: 전구역 동반가능) |
| acmpy_psbl_cpam | 동반 가능 동물 | 문자열 (예: 전 견종 동반 가능) |
| acmpy_need_mtr | 동반 시 필요사항 | 문자열 (예: 목줄 착용) |
| etc_acmpy_info_raw | 기타 동반 정보 — 원문 | 문자열 (예: - 맹견의 경우, 입마개 착용 필수 ⏎ - 배변봉투 지참 및 배변처리 필수) |
| etc_acmpy_info | 기타 동반 정보 | 문자열 (예: - 맹견의 경우, 입마개 착용 필수 ⏎ - 배변봉투 지참 및 배변처리 필수) |
| rela_poses_fclty | 관련 구비 시설 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_purc_prdlst | 관련 구매 가능 품목 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_rntl_prdlst | 관련 대여 가능 품목 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_frnsh_prdlst | 관련 비치 품목 | 문자열 (전체 결측 — 값 예시 없음) |
| rela_acdnt_risk_mtr | 관련 사고 대비사항 | 문자열 (전체 결측 — 값 예시 없음) |
| raw_pet_fields | 반려동물 API 응답 원본 | JSON 객체 (예: {contentid, relaAcdntRiskMtr, acmpyTypeCd, relaPosesFclty, …} (키 10개)) |
| K1_name | (구 임시) 장소명 비교키 복사 | 문자열 (예: 갈비스토리) |
| K2_address | (구 임시) 정규화 주소 복사 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 35.9679251522) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 126.6982062510) |
| K5_category | (구 임시) 정규화 분류 복사 | 문자열/범주 (예: food) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source | JSON string | 0.0% | 1 |  | 출처(Provenance) | (상수) | 정규화 스크립트가 고정값 기록 | 레코드가 어느 원천에서 왔는지 나타내는 고정 문자열 | 확정(코드 추적) |
| source_id | JSON string | 0.0% | 115 | PK | PK | contentid | 값 그대로 | contentid와 같은 값 | 확정(코드 추적) |
| contentid | JSON string | 0.0% | 115 |  | FK · TourAPI 직접 연결 | contentid | 값 그대로 | source_id와 같은 값. TourAPI 기본정보와 잇는 키 | 확정(코드 추적) |
| name | JSON string | 0.0% | 115 |  | 서비스 속성 | tourapi_gunsan.name | TourAPI 군산 기본정보에서 복사 |  | 확정(코드 추적) |
| normalized_name | JSON string | 0.0% | 115 |  | 매칭 보조 | tourapi_gunsan.normalized_name | 복사 |  | 확정(코드 추적) |
| address | JSON string | 0.0% | 111 |  | K3 주소 | tourapi_gunsan.address | 복사 |  | 확정(코드 추적) |
| normalized_address | JSON string | 0.0% | 111 |  | K3 주소 | tourapi_gunsan.normalized_address | 복사 |  | 확정(코드 추적) |
| latitude | JSON string | 0.0% | 115 |  | K2 좌표 | tourapi_gunsan.latitude | 복사 (JSON 문자열로 저장) |  | 확정(코드 추적) |
| longitude | JSON string | 0.0% | 115 |  | K2 좌표 | tourapi_gunsan.longitude | 복사 (JSON 문자열로 저장) |  | 확정(코드 추적) |
| normalized_category | JSON string | 0.0% | 6 |  | K5 분류 | tourapi_gunsan.normalized_category | 복사 |  | 확정(코드 추적) |
| pet_data_status | JSON string | 0.0% | 2 |  | 품질 플래그 | (수집 결과) | detailPetTour2 응답 유무 기록 | AVAILABLE 4건, NO_DATA 111건. NO_DATA는 동반 불가가 아니라 정보 미등록 | 확정(코드 추적) |
| pet_allowed | JSON boolean | 96.5% | 1 |  | 서비스 속성 | acmpyTypeCd 외 | 동반 유형에 '불가'가 있으면 false, '가능·허용·동반'이 있거나 다른 항목에 내용이 있으면 true, 그 외 null | null은 확정 불가 | 확정(코드 추적) |
| acmpy_type | JSON string | 96.5% | 2 |  | 서비스 속성 | acmpyTypeCd | HTML 태그 제거·공백 정리 | 예: 전구역 동반가능, 일부구역 동반가능 | 확정(코드 추적) |
| acmpy_psbl_cpam | JSON string | 98.3% | 2 |  | 서비스 속성 | acmpyPsblCpam | HTML 태그 제거·공백 정리 |  | 확정(코드 추적) |
| acmpy_need_mtr | JSON string | 98.3% | 2 |  | 서비스 속성 | acmpyNeedMtr | HTML 태그 제거·공백 정리 | 목줄, 입마개 등 | 확정(코드 추적) |
| etc_acmpy_info_raw | JSON string | 98.3% | 1 |  | 서비스 속성 | etcAcmpyInfo | 값 그대로 |  | 확정(코드 추적) |
| etc_acmpy_info | JSON string | 98.3% | 1 |  | 서비스 속성 | etcAcmpyInfo | HTML 태그 제거·공백 정리 |  | 확정(코드 추적) |
| rela_poses_fclty | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | relaPosesFclty | HTML 태그 제거·공백 정리 | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_purc_prdlst | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | relaPurcPrdlst | HTML 태그 제거·공백 정리 | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_rntl_prdlst | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | relaRntlPrdlst | HTML 태그 제거·공백 정리 | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_frnsh_prdlst | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | relaFrnshPrdlst | HTML 태그 제거·공백 정리 | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| rela_acdnt_risk_mtr | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | relaAcdntRiskMtr | HTML 태그 제거·공백 정리 | 군산 전체 결측이라 값으로 대조하지 못함 | 추정 |
| raw_pet_fields | JSON object | 96.5% | 4 |  | 출처(Provenance) | detailPetTour2 item | 응답 객체를 그대로 보존 | AVAILABLE 4건에만 존재 | 확정(코드 추적) |
| K1_name | JSON string | 0.0% | 115 |  | 구 임시 컬럼 (교안 K번호와 다름) | normalized_name | normalized_name 복사 | 초기 스크립트의 임시 연결키. 교안 K1(행정구역 코드)이 아니며 정제 산출물에서는 쓰지 않음 | 확정(코드 추적) |
| K2_address | JSON string | 0.0% | 111 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | normalized_address | normalized_address 복사 | 교안 K2는 좌표인데 이 컬럼은 주소 | 확정(코드 추적) |
| K3_latitude | JSON string | 0.0% | 115 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | latitude | latitude 복사 | 교안 K3는 주소인데 이 컬럼은 위도 | 확정(코드 추적) |
| K4_longitude | JSON string | 0.0% | 115 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | longitude | longitude 복사 | 교안 K4는 시간인데 이 컬럼은 경도 | 확정(코드 추적) |
| K5_category | JSON string | 0.0% | 6 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할도 K5 분류 | normalized_category | normalized_category 복사 | normalized_category와 같은 값 | 확정(코드 추적) |

## 전국 법정동코드 원본

**데이터셋 기본정보**

- 제공기관: 국토교통부
- 단계: Raw
- 명세 대상 파일: data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv
- 원본(Raw) 파일: data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv
- 정규화 파일: data/normalized/beopjeongdong_normalized.csv
- 정제(Clean) 파일: —
- 전체 레코드 수: 20,561건
- 군산 레코드 수: 140건
- 컬럼 수: 7개
- PK: 법정동코드
- 주요 연결키: K1 기준 코드표의 원본
- 수집·갱신일: 코드표 기준일 2026-06-30 (파일명 기준)
- 라이선스: 파일에 미기재(확인 필요)
- 원천 데이터와의 관계: 정규화본의 원본. 폐지여부·적용 종료 시점 컬럼은 없다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| 법정동코드 | 시도명 | 시군구명 | 읍면동명 | 리명 | 순번 | 생성일자 |
|---|---|---|---|---|---|---|
| 1100000000 | 서울특별시 |  |  |  | 11 | 1988-04-23 |
| 1111000000 | 서울특별시 | 종로구 |  |  | 1 | 1988-04-23 |
| 1111010100 | 서울특별시 | 종로구 | 청운동 |  | 1 | 1988-04-23 |
| 1111010200 | 서울특별시 | 종로구 | 신교동 |  | 2 | 1988-04-23 |
| 1111010300 | 서울특별시 | 종로구 | 궁정동 |  | 3 | 1988-04-23 |

**컬럼 명세** (7개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| 법정동코드 | 법정동코드 (10자리) | 문자열/코드 (예: 1100000000) |
| 시도명 | 시도명 | 문자열 (예: 서울특별시) |
| 시군구명 | 시군구명 | 문자열 (예: 종로구) |
| 읍면동명 | 읍면동명 | 문자열 (예: 청운동) |
| 리명 | 리명 | 문자열 (예: 군내리) |
| 순번 | 순번 (상위 행정구역 안의 정렬 순서로 추정) | 정수 (예: 11) |
| 생성일자 | 코드 생성일자 | 날짜 (예: 1988-04-23) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| 법정동코드 | CSV 텍스트 · 정수 형태 | 0.0% | 20561 | PK | PK · K1 행정구역 기준 코드 | (원천) |  | 시도 2 + 시군구 3 + 읍면동 3 + 리 2자리. 숫자 모양이지만 코드이므로 문자열. 군산시는 5213000000 | 확정(원천 필드) |
| 시도명 | CSV 텍스트 · 문자열 | 0.0% | 16 |  | K1 행정구역 | (원천) |  | 예: 전북특별자치도 | 확정(원천 필드) |
| 시군구명 | CSV 텍스트 · 문자열 | 0.1% | 250 |  | K1 행정구역 | (원천) |  | 시도 단위 행(16건)은 비어 있음 | 확정(원천 필드) |
| 읍면동명 | CSV 텍스트 · 문자열 | 1.4% | 3977 |  | K1 행정구역 | (원천) |  | 시도·시군구 단위 행은 비어 있음 | 확정(원천 필드) |
| 리명 | CSV 텍스트 · 문자열 | 26.0% | 7068 |  | K1 행정구역 | (원천) |  | 리 단위 행에만 값이 있음 | 확정(원천 필드) |
| 순번 | CSV 텍스트 · 정수 형태 | 1.3% | 284 |  |  | (원천) |  | 같은 상위 구역 안에서 1부터 매겨지는 것으로 보이나 공식 정의는 미확인. 272건 결측 | 추정 |
| 생성일자 | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 218 |  | K4 시간 (코드 적용 시점) | (원천) |  | 해당 법정동코드가 만들어진 날. 전북특별자치도 코드는 2024-01-18 | 확정(원천 필드) |

## 군산시 주차장 정규화본

**데이터셋 기본정보**

- 제공기관: 전북특별자치도 군산시 (공공데이터포털 표기. 원천 URL 미확인)
- 단계: Normalized
- 명세 대상 파일: data/normalized/parking_gunsan_normalized.csv
- 원본(Raw) 파일: 저장소에 없음
- 정규화 파일: data/normalized/parking_gunsan_normalized.csv
- 정제(Clean) 파일: data/clean/parking.csv
- 전체 레코드 수: 176건
- 군산 레코드 수: 176건
- 컬럼 수: 41개
- PK: parking_id
- 주요 연결키: 원천 단계
- 수집·갱신일: 수집일 미기록 (데이터 기준일자 2026-04-17)
- 라이선스: 파일에 미기재(확인 필요)
- 원천 데이터와의 관계: 정제 입력. 영문 정규화 컬럼 15개 뒤에 원천 한글 컬럼 26개가 그대로 붙어 있다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| parking_id | source_id | name | address | latitude | longitude | 주차장유형 | 주차구획수 | 요금정보 |
|---|---|---|---|---|---|---|---|---|
| PARK-0001 | 307-1-000034 | 조촌동 3 | 전북특별자치도 군산시 진포로 142 (경장동 ) | 35.971243 | 126.7336394 | 노상 | 16 | 무료 |
| PARK-0002 | 307-1-000035 | 중앙동 1 | 전북특별자치도 군산시 서래로 10 (금암동 ) | 35.98609105 | 126.7214848 | 노상 | 79 | 무료 |
| PARK-0003 | 307-1-000036 | 중앙동 2 | 전북특별자치도 군산시 신영1길 26 (평화동 ) | 35.984343 | 126.7187542 | 노상 | 22 | 무료 |
| PARK-0004 | 307-1-000037 | 중앙동 3 | 전북특별자치도 군산시 서래안2길 13-2 (중동 ) | 35.982673 | 126.726151 | 노상 | 52 | 무료 |
| PARK-0005 | 307-1-000038 | 해신동 1 | 전북특별자치도 군산시 해망로 425-3 (해망동 ) | 35.986989 | 126.6950078 | 노상 | 181 | 무료 |

**컬럼 명세** (41개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source | 원천 시스템 식별자 | 문자열/범주 (예: PUBLIC_DATA_PORTAL) |
| parking_id | 주차장 고유번호 (JDT 부여) | 문자열/식별자 (예: PARK-0001) |
| source_id | 주차장관리번호 (원천) | 문자열/식별자 (예: 307-1-000034) |
| name | 주차장명 | 문자열 (예: 조촌동 3) |
| normalized_name | 정규화 주차장명 | 문자열 (예: 조촌동 3) |
| address | 소재지 주소 | 문자열 (예: 전북특별자치도 군산시 진포로 142 (경장동 )) |
| normalized_address | 정규화 주소 | 문자열 (예: 전북특별자치도 군산시 진포로 142 (경장동 )) |
| latitude | 위도 (WGS84로 추정) | 실수 (예: 35.971243) |
| longitude | 경도 (WGS84로 추정) | 실수 (예: 126.7336394) |
| normalized_category | 정규화 분류 (주차장유형) | 문자열/범주 (예: 노상) |
| K1_name | (구 임시) 주차장명 복사 | 문자열 (예: 조촌동 3) |
| K2_address | (구 임시) 주소 복사 | 문자열 (예: 전북특별자치도 군산시 진포로 142 (경장동 )) |
| K3_latitude | (구 임시) 위도 복사 | 실수 (예: 35.971243) |
| K4_longitude | (구 임시) 경도 복사 | 실수 (예: 126.7336394) |
| K5_category | (구 임시) 분류 복사 | 문자열/범주 (예: 노상) |
| 주차장구분 | 주차장 구분 | 문자열/범주 (예: 공영) |
| 주차장유형 | 주차장 유형 | 문자열/범주 (예: 노상) |
| 주차구획수 | 주차 구획 수 (면수) | 정수 (예: 16) |
| 급지구분 | 급지 구분 | 문자열/범주 (예: 기타) |
| 부제시행구분 | 부제 시행 구분 | 문자열/범주 (예: 미시행) |
| 운영요일 | 운영 요일 | 문자열 (예: 평일+토요일+공휴일) |
| 평일운영시작시각 | 평일 운영 시작 시각 | 시각 (HH:MM) (예: 00:00) |
| 평일운영종료시각 | 평일 운영 종료 시각 | 시각 (HH:MM) (예: 23:59) |
| 토요일운영시작시각 | 토요일 운영 시작 시각 | 시각 (HH:MM) (예: 00:00) |
| 토요일운영종료시각 | 토요일 운영 종료 시각 | 시각 (HH:MM) (예: 23:59) |
| 공휴일운영시작시각 | 공휴일 운영 시작 시각 | 시각 (HH:MM) (예: 00:00) |
| 공휴일운영종료시각 | 공휴일 운영 종료 시각 | 시각 (HH:MM) (예: 23:59) |
| 요금정보 | 요금 정보 (무료/유료) | 문자열/범주 (예: 무료) |
| 주차기본시간 | 주차 기본 시간 (분) | 정수 (예: 0) |
| 주차기본요금 | 주차 기본 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| 추가단위시간 | 추가 단위 시간 (분) | 정수 (전체 결측 — 값 예시 없음) |
| 추가단위요금 | 추가 단위 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| 1일주차권요금적용시간 | 1일 주차권 요금 적용 시간 | 정수 (전체 결측 — 값 예시 없음) |
| 1일주차권요금 | 1일 주차권 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| 월정기권요금 | 월 정기권 요금 (원) | 정수 (전체 결측 — 값 예시 없음) |
| 결제방법 | 결제 방법 | 문자열 (전체 결측 — 값 예시 없음) |
| 특기사항 | 특기 사항 | 문자열 (전체 결측 — 값 예시 없음) |
| 관리기관명 | 관리 기관명 | 문자열 (예: 전북특별자치도 군산시청) |
| 전화번호 | 관리 기관 전화번호 | 문자열 (예: 063-454-**** · 개인정보 보호를 위해 마스킹/형식만 표기) |
| 장애인전용주차구역보유여부 | 장애인 전용 주차구역 보유 여부 | 문자열/범주 (Y/N) (예: N) |
| 데이터기준일자 | 데이터 기준일자 | 날짜 (예: 2026-04-17) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 출처(Provenance) | (상수) | 고정값 PUBLIC_DATA_PORTAL | 정규화 스크립트가 저장소에 없어 생성 규칙은 값으로 추정 | 추정 |
| parking_id | CSV 텍스트 · 문자열 | 0.0% | 176 | PK | PK | (파생) | PARK-0001부터 순번 부여 | 176건 모두 고유. 관광지·음식점과 잇는 키가 아니라 주차장 자체 식별자 | 추정 |
| source_id | CSV 텍스트 · 문자열 | 0.0% | 172 |  | 원천 식별자 (고유하지 않음) | 주차장관리번호 (추정) | 값 그대로 | 172종. 307-2-000125~000128 4개 번호가 서로 다른 주차장 2곳씩에 중복 부여되어 PK로 쓸 수 없음 | 추정 |
| name | CSV 텍스트 · 문자열 | 0.0% | 137 |  | 서비스 속성 | 주차장명 (추정) | 값 그대로 |  | 추정 |
| normalized_name | CSV 텍스트 · 문자열 | 0.0% | 137 |  | 매칭 보조 | name | name과 같은 값 (공백 유지) |  | 추정 |
| address | CSV 텍스트 · 문자열 | 0.0% | 173 |  | K3 주소 | 소재지도로명주소/소재지지번주소 (추정) | 값 그대로 | 괄호 안 법정동 표기 뒤에 공백이 남아 있음 (예: '(경장동 )') | 추정 |
| normalized_address | CSV 텍스트 · 문자열 | 0.0% | 173 |  | K3 주소 | address | address와 같은 값 |  | 추정 |
| latitude | CSV 텍스트 · 실수 형태 | 0.6% | 172 |  | K2 좌표 · 관광지/음식점과의 공간 연결키 | 위도 (추정) | 값 그대로 | 1건(PARK-0175 구암) 결측. 원천 CRS 선언 미확인 | 추정 |
| longitude | CSV 텍스트 · 실수 형태 | 0.6% | 172 |  | K2 좌표 · 관광지/음식점과의 공간 연결키 | 경도 (추정) | 값 그대로 | 1건 결측 | 추정 |
| normalized_category | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | 주차장유형 | 주차장유형 복사 | 노외 135건, 노상 41건 | 추정 |
| K1_name | CSV 텍스트 · 문자열 | 0.0% | 137 |  | 구 임시 컬럼 (교안 K번호와 다름) | name | 복사 | 교안 K1(행정구역 코드)이 아님 | 추정 |
| K2_address | CSV 텍스트 · 문자열 | 0.0% | 173 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K3 주소 | address | 복사 |  | 추정 |
| K3_latitude | CSV 텍스트 · 실수 형태 | 0.6% | 172 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | latitude | 복사 |  | 추정 |
| K4_longitude | CSV 텍스트 · 실수 형태 | 0.6% | 172 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할은 K2 좌표 | longitude | 복사 |  | 추정 |
| K5_category | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 구 임시 컬럼 (교안 K번호와 다름) · 실제 역할도 K5 분류 | normalized_category | 복사 |  | 추정 |
| 주차장구분 | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 (보조) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 '공영' | 확정(원천 필드) |
| 주차장유형 | CSV 텍스트 · 문자열 | 0.0% | 2 |  | K5 분류 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 노외 / 노상 | 확정(원천 필드) |
| 주차구획수 | CSV 텍스트 · 정수 형태 | 0.0% | 96 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 급지구분 | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 '기타' | 확정(원천 필드) |
| 부제시행구분 | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 '미시행' | 확정(원천 필드) |
| 운영요일 | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 '평일+토요일+공휴일' | 확정(원천 필드) |
| 평일운영시작시각 | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 평일운영종료시각 | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 토요일운영시작시각 | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 토요일운영종료시각 | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 공휴일운영시작시각 | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 공휴일운영종료시각 | CSV 텍스트 · 시각 형태(HH:MM) | 0.0% | 1 |  | K4 시간 (운영) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 |  | 확정(원천 필드) |
| 요금정보 | CSV 텍스트 · 문자열 | 0.0% | 2 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 무료 174건, 유료 2건 | 확정(원천 필드) |
| 주차기본시간 | CSV 텍스트 · 정수 형태 | 0.0% | 2 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 무료는 0, 유료 2건은 60. 단위(분)는 표준데이터 정의 기준 추정 | 확정(원천 필드) |
| 주차기본요금 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측. 유료 2건도 금액이 없음 | 확정(원천 필드) |
| 추가단위시간 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 추가단위요금 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 1일주차권요금적용시간 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 1일주차권요금 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 월정기권요금 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 결제방법 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 특기사항 | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전체 결측 | 확정(원천 필드) |
| 관리기관명 | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 '전북특별자치도 군산시청' | 확정(원천 필드) |
| 전화번호 | CSV 텍스트 · 문자열 | 0.0% | 1 |  | 서비스 속성 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 같은 기관 대표번호 | 확정(원천 필드) |
| 장애인전용주차구역보유여부 | CSV 텍스트 · 문자열 | 1.1% | 2 |  | 서비스 속성 (무장애) | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | Y 39건, N 135건, 결측 2건 | 확정(원천 필드) |
| 데이터기준일자 | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 1 |  | K4 시간 | (원천) | 전국주차장정보표준데이터 항목명으로 보이는 한글 헤더를 그대로 유지 | 전 건 2026-04-17 | 확정(원천 필드) |

# 연결·통합 테이블과 카탈로그

## 장소 연결 후보 (Entity Resolution)

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 생성
- 단계: Linking
- 명세 대상 파일: docs/data_audit/place_match_candidates.csv
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 192건
- 군산 레코드 수: 192건 (전 건 군산)
- 컬럼 수: 9개
- PK: left_id + right_dataset + right_id
- 주요 연결키: TourAPI ↔ Accessibility / Pet / Foodservice 레코드 쌍
- 수집·갱신일: 2026-10-13
- 라이선스: 해당 없음
- 원천 데이터와의 관계: CONFIRMED 141쌍은 contentid 일치, 나머지는 이름+좌표 후보. 지식그래프로 넘길 연결 근거.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| left_dataset | left_id | right_dataset | right_id | match_method | distance_m | status |
|---|---|---|---|---|---|---|
| DS-TOURAPI | 2568281 | DS-ACCESSIBILITY | 2568281.0 | contentid_exact | 0.0 | CONFIRMED |
| DS-TOURAPI | 2605528 | DS-ACCESSIBILITY | 2605528.0 | contentid_exact | 0.0 | CONFIRMED |
| DS-TOURAPI | 2649961 | DS-ACCESSIBILITY | 2649961.0 | contentid_exact | 0.0 | CONFIRMED |
| DS-TOURAPI | 913869 | DS-ACCESSIBILITY | 913869.0 | contentid_exact | 0.0 | CONFIRMED |
| DS-TOURAPI | 920406 | DS-ACCESSIBILITY | 920406.0 | contentid_exact | 0.0 | CONFIRMED |

**컬럼 명세** (9개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| left_dataset | 왼쪽 데이터셋 ID | 문자열/범주 (예: DS-TOURAPI) |
| left_id | 왼쪽 레코드 ID (TourAPI contentid) | 문자열/식별자 (예: 2568281) |
| right_dataset | 오른쪽 데이터셋 ID | 문자열/범주 (예: DS-ACCESSIBILITY) |
| right_id | 오른쪽 레코드 ID | 문자열/식별자 (예: 2568281.0) |
| match_method | 매칭 방법 | 문자열 (예: contentid_exact) |
| evidence | 매칭 근거 | 문자열 (예: contentid=2568281) |
| distance_m | 좌표 간 거리 (m) | 실수 (예: 0.0) |
| confidence | 신뢰도 점수 (0~100) | 실수 (예: 100.0) |
| status | 연결 상태 | 문자열/범주 (예: CONFIRMED) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| left_dataset | CSV 텍스트 · 문자열 | 0.0% | 1 |  | FK |  |  | 항상 DS-TOURAPI | 확정(코드 추적) |
| left_id | CSV 텍스트 · 정수 형태 | 0.0% | 115 |  | FK · 복합 PK 일부 | tour.source_id |  |  | 확정(코드 추적) |
| right_dataset | CSV 텍스트 · 문자열 | 0.0% | 3 |  | FK · 복합 PK 일부 |  |  | DS-PET, DS-FOODSERVICE, DS-ACCESSIBILITY | 확정(코드 추적) |
| right_id | CSV 텍스트 · 실수 형태 | 2.1% | 162 |  | FK · 복합 PK 일부 | 각 원천 source_id |  | '2568281.0'처럼 소수점이 붙은 값이 저장되어 있다 (ID가 실수로 읽힌 흔적). 조인 전에 '.0' 제거 필요. NO_MATCH 4건은 결측 | 확정(코드 추적) |
| match_method | CSV 텍스트 · 문자열 | 0.0% | 26 |  |  |  |  | contentid_exact 또는 name_exact+distance_Nm 형태 | 확정(코드 추적) |
| evidence | CSV 텍스트 · 문자열 | 0.0% | 192 |  |  |  |  |  | 확정(코드 추적) |
| distance_m | CSV 텍스트 · 실수 형태 | 0.0% | 35 |  | K2 좌표 기반 |  |  |  | 확정(코드 추적) |
| confidence | CSV 텍스트 · 실수 형태 | 0.0% | 10 |  |  |  |  |  | 확정(코드 추적) |
| status | CSV 텍스트 · 문자열 | 0.0% | 5 |  |  |  |  | CONFIRMED 141, HIGH_CONFIDENCE 40, REVIEW 6, NO_MATCH 4, AMBIGUOUS 1 | 확정(코드 추적) |

## 장소별 가까운 주차장 후보

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 생성
- 단계: Linking
- 명세 대상 파일: data/mapped/parking_nearby_candidates.csv
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 8,499건
- 군산 레코드 수: 전 건 군산
- 컬럼 수: 16개
- PK: place_dataset + place_id + parking_id
- 주요 연결키: K2 좌표 거리로 만든 장소 ↔ 주차장 공간 연결 후보
- 수집·갱신일: 2026-10-13
- 라이선스: 해당 없음
- 원천 데이터와의 관계: 관광지·음식점마다 반경 300m 안 주차장을 가까운 순으로 최대 3곳. 전 건 CANDIDATE이며 전용 주차장이라는 뜻이 아니다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| place_dataset | place_id | place_name | parking_id | parking_name | distance_m | rank |
|---|---|---|---|---|---|---|
| DS-TOURAPI | 2568281 | 갈비스토리 | PARK-0027 | 나운4 | 149.9 | 1 |
| DS-TOURAPI | 2568281 | 갈비스토리 | PARK-0028 | 나운5 | 223.5 | 2 |
| DS-TOURAPI | 2569871 | 게스트하우스 소설여행 | PARK-0121 | 해신동 4 | 67.7 | 1 |
| DS-TOURAPI | 2569871 | 게스트하우스 소설여행 | PARK-0123 | 해신동 6 | 113.3 | 2 |
| DS-TOURAPI | 2569871 | 게스트하우스 소설여행 | PARK-0122 | 해신동 5 | 181.9 | 3 |

**컬럼 명세** (16개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| place_dataset | 장소 데이터셋 ID | 문자열/범주 (예: DS-TOURAPI) |
| place_id | 장소 고유번호 | 문자열/식별자 (예: 2568281) |
| place_name | 장소명 | 문자열 (예: 갈비스토리) |
| parking_id | 주차장 고유번호 | 문자열/식별자 (예: PARK-0027) |
| parking_name | 주차장명 | 문자열 (예: 나운4) |
| distance_m | 직선거리 (m) | 실수 (예: 149.9) |
| rank | 가까운 순위 | 정수 (예: 1) |
| relation_type | 관계 유형 | 문자열/범주 (예: NEARBY_PARKING) |
| relation_status | 관계 상태 | 문자열/범주 (예: CANDIDATE) |
| distance_confidence | 거리 신뢰 수준 | 문자열/범주 (예: crs_unverified) |
| same_k1_code | 같은 법정동 여부 | 문자열/범주 (예: Y) |
| parking_type | 주차장 유형 | 문자열/범주 (예: 노외) |
| parking_capacity | 주차 구획 수 | 정수 (예: 45) |
| parking_fee_type | 요금 정보 (무료/유료) | 문자열/범주 (예: 무료) |
| parking_disabled | 장애인 전용 주차구역 보유 여부 | 문자열/범주 (Y/N) (예: N) |
| note | 비고 | 문자열 (예: 직선거리 기준 후보; 전용·이용 가능 여부 미확인) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| place_dataset | CSV 텍스트 · 문자열 | 0.0% | 2 |  | FK · 복합 PK 일부 |  |  | DS-TOURAPI 또는 DS-FOODSERVICE | 확정(코드 추적) |
| place_id | CSV 텍스트 · 정수 형태 | 0.0% | 3913 |  | FK · 복합 PK 일부 | tour_spots/foodservice.content_id |  |  | 확정(코드 추적) |
| place_name | CSV 텍스트 · 문자열 | 0.0% | 3736 |  |  | name |  |  | 확정(코드 추적) |
| parking_id | CSV 텍스트 · 문자열 | 0.0% | 165 |  | FK · 복합 PK 일부 | parking.content_id |  |  | 확정(코드 추적) |
| parking_name | CSV 텍스트 · 문자열 | 0.0% | 129 |  |  | parking.name |  |  | 확정(코드 추적) |
| distance_m | CSV 텍스트 · 실수 형태 | 0.0% | 2461 |  | K2 좌표 기반 | lat, lng | haversine 거리, 소수 1자리 | 반경 300m 이내만 수록 | 확정(코드 추적) |
| rank | CSV 텍스트 · 정수 형태 | 0.0% | 3 |  |  | (파생) | 장소별 거리순 1~3 |  | 확정(코드 추적) |
| relation_type | CSV 텍스트 · 문자열 | 0.0% | 1 |  |  | (상수) | NEARBY_PARKING 고정 |  | 확정(코드 추적) |
| relation_status | CSV 텍스트 · 문자열 | 0.0% | 1 |  |  | (상수) | CANDIDATE 고정 | 확정 관계가 아니라 후보 | 확정(코드 추적) |
| distance_confidence | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K2 좌표 (품질) | k2_crs_status | 양쪽 좌표계가 모두 선언된 WGS84면 crs_declared_both, 아니면 crs_unverified | 주차장 좌표계가 미확인이라 전 건 crs_unverified | 확정(코드 추적) |
| same_k1_code | CSV 텍스트 · 문자열 | 97.4% | 1 |  | K1 행정구역 | k1_beopjeong_code | 양쪽 동·리 코드가 있고 같으면 Y, 아니면 빈 값 |  | 확정(코드 추적) |
| parking_type | CSV 텍스트 · 문자열 | 0.0% | 2 |  |  | parking.parking_type |  |  | 확정(코드 추적) |
| parking_capacity | CSV 텍스트 · 정수 형태 | 0.0% | 92 |  |  | parking.capacity |  |  | 확정(코드 추적) |
| parking_fee_type | CSV 텍스트 · 문자열 | 0.0% | 2 |  |  | parking.fee_type |  |  | 확정(코드 추적) |
| parking_disabled | CSV 텍스트 · 문자열 | 0.4% | 2 |  |  | parking.disabled_parking |  |  | 확정(코드 추적) |
| note | CSV 텍스트 · 문자열 | 0.0% | 1 |  |  | (상수) | 고정 문구 | 직선거리 기준 후보이며 전용·이용 가능 여부는 미확인 | 확정(코드 추적) |

## (LEGACY) TourAPI ↔ Foodservice 매핑 (감사·호환용)

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 생성
- 단계: Linking
- 명세 대상 파일: data/mapped/tourapi_foodservice_mapping.csv
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 51건
- 군산 레코드 수: 51건 (TourAPI 음식 분류)
- 컬럼 수: 13개
- PK: tourapi_source_id
- 주요 연결키: 이름 유사도 + 좌표 거리
- 수집·갱신일: 미기록
- 라이선스: 해당 없음
- 원천 데이터와의 관계: LEGACY(S2-B2). place_match_candidates의 Foodservice 51건의 바탕이 된 초기 매칭 결과. 매칭 평가 이력(data/contract/match_evaluations.csv)의 근거로만 쓰며 공식 후보는 data/contract/match_candidates.csv다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| tourapi_source_id | foodservice_source_id | tourapi_name | foodservice_name | distance_m | match_status |
|---|---|---|---|---|---|
| 2568281 | 2010001002181158 | 갈비스토리 | 갈비스토리 | 2.2 | EXACT_MATCH |
| 133561 | 1991001002174062 | 계곡가든꽃게장 | 계곡가든 | 1.9 | REVIEW |
| 2778852 | 2019001000139017 | 공감선유 | 공감선유 | 29.6 | EXACT_MATCH |
| 2877149 | 1976001002173425 | 국제반점 | 국제반점 | 6.7 | EXACT_MATCH |
| 854916 | 1999001002177201 | 군산복집 | 군산복집 | 1.3 | EXACT_MATCH |

**컬럼 명세** (13개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| tourapi_source_id | TourAPI 콘텐츠 ID | 문자열/식별자 (예: 2568281) |
| foodservice_source_id | Foodservice 업소 식별자 | 문자열/식별자 (예: 2010001002181158) |
| tourapi_name | TourAPI 장소명 | 문자열 (예: 갈비스토리) |
| foodservice_name | Foodservice 업소명 | 문자열 (예: 갈비스토리) |
| tourapi_address | TourAPI 주소 | 문자열 (예: 전북특별자치도 군산시 하나운1길 15 (나운동)) |
| foodservice_address | Foodservice 주소 | 문자열 (예: 전북특별자치도 군산시) |
| distance_m | 좌표 간 거리 (m) | 실수 (예: 2.2) |
| name_similarity | 이름 유사도 (0~1) | 실수 (예: 1.0) |
| address_similarity | 주소 유사도 | 실수 (전체 결측 — 값 예시 없음) |
| match_status | 매칭 상태 | 문자열/범주 (예: EXACT_MATCH) |
| match_score | 매칭 점수 (0~100) | 실수 (예: 100.0) |
| match_reason | 매칭 사유 | 문자열 (예: name_exact+distance_2m) |
| canonical_place_id | 통합 장소 ID | 문자열/식별자 (예: PLACE_000007) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| tourapi_source_id | CSV 텍스트 · 정수 형태 | 0.0% | 51 | PK | PK · FK | tourapi.source_id |  |  | 확정(코드 추적) |
| foodservice_source_id | CSV 텍스트 · 정수 형태 | 7.8% | 47 |  | FK | foodservice.source_id |  | NO_MATCH 4건은 결측 | 확정(코드 추적) |
| tourapi_name | CSV 텍스트 · 문자열 | 0.0% | 51 |  | 매칭 보조 | tourapi.name |  |  | 확정(코드 추적) |
| foodservice_name | CSV 텍스트 · 문자열 | 7.8% | 47 |  | 매칭 보조 | foodservice.name |  |  | 확정(코드 추적) |
| tourapi_address | CSV 텍스트 · 문자열 | 0.0% | 51 |  | K3 주소 | tourapi.address |  |  | 확정(코드 추적) |
| foodservice_address | CSV 텍스트 · 문자열 | 7.8% | 1 |  | K3 주소 | foodservice.address |  | 전 건 '전북특별자치도 군산시' | 확정(코드 추적) |
| distance_m | CSV 텍스트 · 실수 형태 | 7.8% | 34 |  | K2 좌표 기반 |  |  |  | 확정(코드 추적) |
| name_similarity | CSV 텍스트 · 실수 형태 | 7.8% | 6 |  |  |  |  |  | 확정(코드 추적) |
| address_similarity | 전체 결측 (타입 판별 불가) | 100.0% | 0 |  |  |  |  | 전체 결측 (Foodservice 주소가 시군구뿐이라 계산 안 됨) | 확정(코드 추적) |
| match_status | CSV 텍스트 · 문자열 | 0.0% | 5 |  |  |  |  | EXACT_MATCH, HIGH_CONFIDENCE_MATCH, REVIEW, NO_MATCH 등. place_match_candidates의 status와 용어가 다름 | 확정(코드 추적) |
| match_score | CSV 텍스트 · 실수 형태 | 0.0% | 10 |  |  |  |  |  | 확정(코드 추적) |
| match_reason | CSV 텍스트 · 문자열 | 0.0% | 25 |  |  |  |  |  | 확정(코드 추적) |
| canonical_place_id | CSV 텍스트 · 문자열 | 0.0% | 51 |  | FK | canonical_places.canonical_place_id |  |  | 확정(코드 추적) |

## (LEGACY) 통합 장소 초안 (음식 51건, 감사·호환용)

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 생성
- 단계: Linking
- 명세 대상 파일: data/mapped/canonical_places.csv
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 51건
- 군산 레코드 수: 51건
- 컬럼 수: 11개
- PK: canonical_place_id
- 주요 연결키: tourapi_source_id, foodservice_source_id
- 수집·갱신일: 미기록
- 라이선스: 해당 없음
- 원천 데이터와의 관계: LEGACY(S2-B2). 사람 승인 없이 47건을 병합한 초기 산출물(REVIEW 6·AMBIGUOUS 1 포함)로 감사·호환용으로만 보존한다. 공식 장소 마스터는 data/contract/places.csv, 원천 연결은 place_source_links.csv, 동일성 후보는 match_candidates.csv(모두 UNDECIDED)이며 구형 ID 대응은 data/contract/legacy/canonical_place_id_map.csv다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| canonical_place_id | canonical_name | tourapi_source_id | foodservice_source_id | match_status |
|---|---|---|---|---|
| PLACE_000001 | 계곡가든꽃게장 | 133561 | 1991001002174062 | REVIEW |
| PLACE_000002 | 일풍식당 | 1603190 | 1993001002174608 | EXACT_MATCH |
| PLACE_000003 | 복성루 | 1827859 | 1973001002173397 | EXACT_MATCH |
| PLACE_000004 | 대가꽃게장 | 1947071 | 2000001002177655 | EXACT_MATCH |
| PLACE_000005 | 한주옥 | 1947093 | 2003001002179365 | EXACT_MATCH |

**컬럼 명세** (11개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| canonical_place_id | 통합 장소 ID | 문자열/식별자 (예: PLACE_000001) |
| canonical_name | 대표 장소명 | 문자열 (예: 계곡가든꽃게장) |
| canonical_address | 대표 주소 | 문자열 (예: 전북특별자치도 군산시 개정면 금강로 470) |
| latitude | 대표 위도 | 실수 (예: 35.9831246695) |
| longitude | 대표 경도 | 실수 (예: 126.7713770921) |
| category | 대표 분류 | 문자열/범주 (예: food) |
| tourapi_source_id | TourAPI 콘텐츠 ID | 문자열/식별자 (예: 133561) |
| foodservice_source_id | Foodservice 업소 식별자 | 문자열/식별자 (예: 1991001002174062) |
| match_status | 매칭 상태 | 문자열/범주 (예: REVIEW) |
| source_count | 연결된 원천 수 | 정수 (예: 2) |
| source_list | 연결된 원천 목록 | 문자열 (세미콜론 구분) (예: TOURAPI;FOOD_SAFETY_I1200) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| canonical_place_id | CSV 텍스트 · 문자열 | 0.0% | 51 | PK | PK | (파생) | PLACE_000001부터 순번 부여 | 음식 분류 51건만 있는 초기 산출물. 전체 Place Master는 미구현 | 확정(코드 추적) |
| canonical_name | CSV 텍스트 · 문자열 | 0.0% | 51 |  | 서비스 속성 | tourapi.name |  |  | 확정(코드 추적) |
| canonical_address | CSV 텍스트 · 문자열 | 0.0% | 51 |  | K3 주소 | tourapi.address |  |  | 확정(코드 추적) |
| latitude | CSV 텍스트 · 실수 형태 | 0.0% | 51 |  | K2 좌표 | tourapi.latitude |  |  | 확정(코드 추적) |
| longitude | CSV 텍스트 · 실수 형태 | 0.0% | 51 |  | K2 좌표 | tourapi.longitude |  |  | 확정(코드 추적) |
| category | CSV 텍스트 · 문자열 | 0.0% | 1 |  | K5 분류 |  |  | 전 건 food | 확정(코드 추적) |
| tourapi_source_id | CSV 텍스트 · 정수 형태 | 0.0% | 51 |  | FK |  |  |  | 확정(코드 추적) |
| foodservice_source_id | CSV 텍스트 · 정수 형태 | 7.8% | 47 |  | FK |  |  |  | 확정(코드 추적) |
| match_status | CSV 텍스트 · 문자열 | 0.0% | 5 |  |  |  |  |  | 확정(코드 추적) |
| source_count | CSV 텍스트 · 정수 형태 | 0.0% | 2 |  |  |  |  |  | 확정(코드 추적) |
| source_list | CSV 텍스트 · 문자열 | 0.0% | 2 |  |  |  |  |  | 확정(코드 추적) |

## K5 분류 SKOS 매핑표

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 생성
- 단계: Metadata
- 명세 대상 파일: data/metadata/k5_category_skos_map.csv
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 34건
- 군산 레코드 수: 해당 없음
- 컬럼 수: 8개
- PK: source_vocab + source_code
- 주요 연결키: K5 분류의 원천 코드 → JDT SKOS 개념
- 수집·갱신일: 2026-10-13
- 라이선스: 해당 없음
- 원천 데이터와의 관계: 정제본의 k5_skos_concept_id가 따르는 매핑.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| source_vocab | source_code | source_label_ko | skos_concept_id | parent_concept | mapping_confidence |
|---|---|---|---|---|---|
| TourAPI_contenttypeid | 12 | 관광지 | JDT:tourist_attraction | JDT:place | exact |
| TourAPI_contenttypeid | 14 | 문화시설 | JDT:cultural_facility | JDT:place | exact |
| TourAPI_contenttypeid | 15 | 행사/공연/축제 | JDT:event | JDT:place | exact |
| TourAPI_contenttypeid | 25 | 여행코스 | JDT:travel_course | JDT:place | exact |
| TourAPI_contenttypeid | 28 | 레저/스포츠 | JDT:leisure_sports | JDT:place | exact |

**컬럼 명세** (8개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| source_vocab | 원천 분류 어휘 | 문자열/범주 (예: TourAPI_contenttypeid) |
| source_code | 원천 분류 코드·값 | 문자열/코드 (예: 12) |
| source_label_ko | 원천 분류 한글 라벨 | 문자열 (예: 관광지) |
| skos_concept_id | JDT SKOS 개념 ID | 문자열/식별자 (예: JDT:tourist_attraction) |
| skos_label_ko | SKOS 개념 한글 라벨 | 문자열 (예: 관광지) |
| parent_concept | 상위 개념 ID | 문자열/식별자 (예: JDT:place) |
| mapping_confidence | 매핑 신뢰 수준 | 문자열/범주 (예: exact) |
| notes | 비고 | 문자열 (예: 식약처 분류를 TourAPI 분류로 매핑; 동일 체계 아님) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| source_vocab | CSV 텍스트 · 문자열 | 0.0% | 7 |  | 복합 PK 일부 |  |  | TourAPI_contenttypeid 등 5종 | 확정(코드 추적) |
| source_code | CSV 텍스트 · 문자열 | 0.0% | 24 |  | 복합 PK 일부 · K5 분류 |  |  |  | 확정(코드 추적) |
| source_label_ko | CSV 텍스트 · 문자열 | 0.0% | 17 |  |  |  |  |  | 확정(코드 추적) |
| skos_concept_id | CSV 텍스트 · 문자열 | 0.0% | 14 |  | K5 분류 |  |  | JDT:food 등 | 확정(코드 추적) |
| skos_label_ko | CSV 텍스트 · 문자열 | 0.0% | 14 |  |  |  |  |  | 확정(코드 추적) |
| parent_concept | CSV 텍스트 · 문자열 | 5.9% | 3 |  | K5 분류 (계층) |  |  |  | 확정(코드 추적) |
| mapping_confidence | CSV 텍스트 · 문자열 | 0.0% | 3 |  |  |  |  | exact, close, none | 확정(코드 추적) |
| notes | CSV 텍스트 · 문자열 | 82.3% | 5 |  |  |  |  |  | 확정(코드 추적) |

## 데이터셋 카탈로그

**데이터셋 기본정보**

- 제공기관: JDT 프로젝트 작성
- 단계: Metadata
- 명세 대상 파일: data/metadata/datasets.csv
- 원본(Raw) 파일: —
- 정규화 파일: —
- 정제(Clean) 파일: —
- 전체 레코드 수: 7건
- 군산 레코드 수: 해당 없음
- 컬럼 수: 11개
- PK: dataset_id
- 주요 연결키: linking_keys 컬럼에 데이터셋별 보유 K키 기재
- 수집·갱신일: 2026-10-13
- 라이선스: 해당 없음
- 원천 데이터와의 관계: 원천 4종과 법정동코드·주차장·지역별 관광명소 표본까지 7건이 등록되어 있다.

**데이터 미리보기** (실제 상위 5행, 대표 컬럼)

| dataset_id | title | provider | retrieved_at | row_count | key_columns | linking_keys |
|---|---|---|---|---|---|---|
| TOURAPI-KR-20261006 | 한국관광공사 TourAPI 전국 관광정보 | 한국관광공사 | 2026-10-06 | 49613 | source_id | K1;K2;K3;K4;K5 |
| ACCESSIBILITY-KR-20261007 | 한국관광공사 무장애 여행 정보 (KorWithService2) 전국 정규… | 한국관광공사 | 2026-10-13 | 9629 | source_id | K1;K2;K3;K4;K5 |
| FOODSERVICE-KR-20261006 | 식품의약품안전처 식품접각업정보(I1200) 전국 전체 정규화 데이터 | 식품의약품안전처 데이터활용서비스 | 2026-10-06 | 3160064 | source_id | K2;K3;K4;K5 |
| TOURAPI-GUNSAN-PET-20261006 | 한국관광공사 TourAPI 군산시 반려동물 동반여행 정보 | 한국관광공사 | 2026-10-06 | 115 | contentid | K2;K3;K4;K5 |
| BEOPJEONGDONG-KR-20260630 | 국토교통부 전국 법정동 코드 (K1 참조 데이터) | 국토교통부 | 2026-10-13 | 20561 | beopjeong_code | K1 |

**컬럼 명세** (11개)

| 이름 | 한글 컬럼명 | 데이터 타입/예시 |
|---|---|---|
| dataset_id | 데이터셋 식별자 | 문자열/식별자 (예: TOURAPI-KR-20261006) |
| title | 데이터셋 제목 | 문자열 (예: 한국관광공사 TourAPI 전국 관광정보) |
| provider | 제공기관 | 문자열 (예: 한국관광공사) |
| portal_url | 포털 URL | URL (예: https://www.data.go.kr/data/15101578/openapi.do) |
| api_or_file | 수집 방식 (API/파일) | 문자열 (예: OpenAPI: KorService2/areaBasedList2) |
| license | 라이선스 | 문자열 (예: 이용허락범위 제한 없음; 이미지는 공공누리 1유형/3유형 등 개별 조건 확인) |
| retrieved_at | 수집일 | 날짜 (예: 2026-10-06) |
| row_count | 레코드 수 | 정수 (예: 49613) |
| key_columns | PK 컬럼명 | 문자열 (예: source_id) |
| linking_keys | 보유 연결키 (K1~K5) | 문자열 (세미콜론 구분) (예: K1;K2;K3;K4;K5) |
| notes | 비고 | 문자열 (예: 전국 데이터. 군산시 330건 포함(법정동·주소 판정, 근거 충돌 검토 1건). source_id=contentid 고유 49…) |

**기술 상세** (원본 대응·변환·결측)

| 이름 | 저장 타입 | 결측률 | 고유값 수 | PK | K역할 | 원본 컬럼 | 변환·정규화 | 설명 | 검증 상태 |
|---|---|---|---|---|---|---|---|---|---|
| dataset_id | CSV 텍스트 · 문자열 | 0.0% | 7 | PK | PK |  |  |  | 확정(원천 필드) |
| title | CSV 텍스트 · 문자열 | 0.0% | 7 |  |  |  |  |  | 확정(원천 필드) |
| provider | CSV 텍스트 · 문자열 | 0.0% | 4 |  |  |  |  |  | 확정(원천 필드) |
| portal_url | CSV 텍스트 · URL | 0.0% | 5 |  |  |  |  |  | 확정(원천 필드) |
| api_or_file | CSV 텍스트 · 문자열 | 0.0% | 7 |  |  |  |  |  | 확정(원천 필드) |
| license | CSV 텍스트 · 문자열 | 0.0% | 4 |  |  |  |  |  | 확정(원천 필드) |
| retrieved_at | CSV 텍스트 · 날짜 형태(YYYY-MM-DD) | 0.0% | 3 |  | K4 시간 |  |  |  | 확정(원천 필드) |
| row_count | CSV 텍스트 · 정수 형태 | 0.0% | 7 |  |  |  |  |  | 확정(원천 필드) |
| key_columns | CSV 텍스트 · 문자열 | 0.0% | 4 |  |  |  |  |  | 확정(원천 필드) |
| linking_keys | CSV 텍스트 · 문자열 | 0.0% | 3 |  |  |  |  |  | 확정(원천 필드) |
| notes | CSV 텍스트 · 문자열 | 0.0% | 7 |  |  |  |  |  | 확정(원천 필드) |

## K1: TourAPI 지역코드와 법정동코드는 다른 체계다

이름이 비슷한 컬럼이 세 종류 있어 혼동하기 쉽다.

| 컬럼 | 체계 | 군산 값 | 자릿수 |
|---|---|---|---|
| `tourapi_area_code` / `tourapi_sigungu_code` (정규화본의 `area_code` / `sigungu_code`) | TourAPI 자체 지역코드 | 37 / 2 | 1~2자리 |
| `tourapi_ldong_regn_cd` / `tourapi_ldong_signgu_cd` (원천 `lDongRegnCd` / `lDongSignguCd`) | 법정동코드의 시도·시군구 부분 | 52 / 130 | 2 / 3자리 |
| 정제본의 `area_code`, `k1_beopjeong_code`, `k1_sigungu_code` | 국토교통부 법정동코드 | 5213000000 (군산시) | 10자리 |

- 정규화 파일의 `area_code`는 TourAPI 코드(37)이고, 정제 파일의 `area_code`는 법정동코드(5213…)다. 같은 이름이지만 값의 체계가 다르다.
- 교안의 K1은 10자리 법정동코드다. TourAPI 코드 37+2로는 K1을 충족하지 못한다.
- 정제본의 K1은 주소 문자열에 적힌 법정동명을 법정동코드표와 대조해 정한다. 매칭 수준은 `k1_match_status`(EXACT / PARTIAL / AMBIGUOUS / UNMATCHED / MISSING)와 `k1_code_level`(ri / dong / eupmyeon / sigungu / sido)에 남는다. EXACT일 때만 `k1_beopjeong_code`가 채워진다.
- EXACT는 '주소에 적힌 법정동명이 코드표와 유일하게 일치'라는 뜻이며 공식 주소 API 검증은 아니다 (`k3_official_validation`은 전 건 not_validated).
- 법정동코드 원본에는 폐지여부 컬럼이 없다. 정규화본의 `code_status`는 전 건 active_presumed(현행으로 추정)이고, 폐지 코드 판별은 구현되어 있지 않다.
- 구 전라북도 체계의 4513000000은 2026-06-30 기준 코드표에 없다. 군산시는 5213000000이다.

## 확인된 불일치와 남은 확인 사항

문서화 과정에서 데이터와 기존 문서가 어긋나는 곳을 발견했다. 이번 작업에서는 데이터를 고치지 않고 기록만 한다.

- **기준 시점**: 이 명세는 정제 파이프라인 2.0.0 산출물(`logs/wk05_clean_log.csv`)을 읽어 만들었다. 정제 스크립트가 바뀌면 생성기를 재실행해 스키마 변경을 확인한다.
- **라이선스·포털 URL**: 법정동코드와 주차장은 카탈로그에 등록되어 있지만 상세 URL과 라이선스는 원본 파일에 적혀 있지 않아 확인하지 못한 상태다.
- **Foodservice 주소**: 원천 `LOCP_ADDR`가 전 건 '전북특별자치도 군산시'까지만 있어 K1이 전 건 시군구 수준(PARTIAL)이고, 주소 유사도 매칭을 할 수 없다.
- **Foodservice 좌표계**: `SITE_X`/`SITE_Y`의 공식 CRS 선언을 확인하지 못했다 (`k2_crs_status` = assumed_wgs84_unverified). 주차장 좌표도 같다.
- **Foodservice 원천 컬럼 의미 미확정**: `PART_GBN`, `JOIN_YMD`, `APPT_YMD`, `CALC_YMD`는 의미 확인 필요, `HG_LV`, `ASGN_GIGAN_FROM/TO`, `PET_OUTIN_YN`, `BSN_LCNS_LEDG_NO`는 추정이다. 식품안전나라 I1200 공식 명세로 확인해야 한다.
- **기존 문서와 다른 점**: 기존 컬럼 명세는 `PET_OUTIN_YN` 값이 모두 N이라고 적었지만 실제로는 Y가 9건 있다.
- **전국 TourAPI 정규화본 좌표**: source_id 125483 한 건의 `latitude`/`longitude`가 문자열 'null'이다.
- **place_match_candidates.right_id**: '2568281.0'처럼 소수점이 붙은 ID가 저장되어 있다. 조인 전에 '.0'을 떼야 한다.
- **매칭 상태 용어 불일치**: `tourapi_foodservice_mapping`은 EXACT_MATCH / HIGH_CONFIDENCE_MATCH, `place_match_candidates`는 CONFIRMED / HIGH_CONFIDENCE를 쓴다.
- **지역별 관광명소 메타데이터**: `raw_file`에 적힌 `data/raw/tourist_spots_all_raw.csv`가 저장소에 없다. '카테고리를 한글 텍스트로 변환해 K5_category에 넣었다'는 설명과 달리 실제 `K5_category` 값은 숫자 코드다.
- **TourAPI 군산 115건 중 1건**: contentid 2743296(새만금무궁화공원)은 주소가 김제시라 `k1_in_gunsan`이 N이다. TourAPI 지역코드로는 군산(37, 2)에 들어 있다.
- **주차장**: 원시 파일과 정규화 스크립트가 저장소에 없어 정규화 컬럼의 생성 규칙은 추정이다. `source_id`(주차장관리번호) 4개가 중복이고, 유료 2곳은 요금 금액이 없다.
- **루트 폴더의 중복 파일**: `tourist_spots_all_normalized.csv`, `parking_gunsan_normalized.csv`, `국토교통부_전국 법정동_20260630.csv`, `data_metadata_tourist_spots_all_metadata.json`이 `data/` 아래 사본과 함께 루트에도 남아 있다. 이 명세는 `data/` 아래 파일을 기준으로 한다.

## Notion으로 가져오기

이 폴더의 `*_columns.csv`는 데이터셋 하나당 파일 하나이고, 헤더는 `이름,한글 컬럼명,데이터 타입/예시`, 인코딩은 UTF-8(BOM)이다.

- Notion에서 '컬럼 명세하기' 페이지를 만들고 데이터셋마다 토글 제목(또는 제목 2)을 만든다.
- 각 토글 안에서 `/` → 가져오기 → CSV로 해당 `*_columns.csv`를 올린다. `이름`이 제목 속성, 나머지 둘이 텍스트 속성으로 들어온다.
- 권장 순서: `tourapi_columns.csv` → `accessibility_columns.csv` → `foodservice_columns.csv` → `pet_tour_columns.csv` → `parking_columns.csv` → `legal_dong_columns.csv` → `regional_tourism_clean_columns.csv`. 원천 단계와 연결 테이블 CSV는 필요할 때 추가한다.
- 기본정보와 미리보기는 이 문서(Markdown)나 HTML에서 해당 데이터셋 구간을 복사해 토글 안 데이터베이스 위에 붙인다.
- 파일 생성까지만 자동이다. Notion 안의 데이터베이스 생성과 속성 설정은 직접 해야 한다.

## 문서화 제외 파일

| 경로 | 제외 사유 |
|---|---|
| data/review/*.csv | 정제에서 제외·보류된 행과 조회용 사본 (foodservice_excluded, foodservice_coord_hold, parking_review, place_match_k1_recheck, tourist_spots_all_dedup, *_review). 서비스 데이터가 아니라 검토 기록 |
| logs/*.csv | 파이프라인 실행 로그와 지표 |
| data/clean/foodservice_routable.csv | foodservice.csv에서 좌표가 유효한 행만 뽑은 부분집합. 스키마가 같아 Foodservice 명세로 갈음 (헤더 일치 검증) |
| data/filtered/gunsan/tourapi_gunsan.csv, accessibility_gunsan.csv, beopjeongdong_gunsan.csv / data/normalized/tourapi_gunsan_normalized.csv | 전국 정규화본과 스키마가 같은 군산 필터본. 해당 명세로 갈음 (헤더 일치 검증) |
| data/raw/tourapi/*.json, data/raw/accessibility/** | API 응답 원본 JSON. 필드명은 각 컬럼의 '원본 컬럼'에 기록 |
| data/metadata/*_metadata.json (tourist_spots_all 제외), data/filtered/gunsan/filter_manifest.json | 수집·필터 실행 메타데이터 |
| docs/data_audit/_inspection/*.json | 감사용 검사 결과 |
| 루트의 tourist_spots_all_normalized.csv, parking_gunsan_normalized.csv, 국토교통부_전국 법정동_20260630.csv, data_metadata_tourist_spots_all_metadata.json | data/ 아래 파일과 같은 내용의 사본 |
| docs/data_design/columns/*.csv, docs/data_audit/02_column_spec_* | 이전 컬럼 명세 문서 (구 스키마 기준). 데이터가 아님 |

