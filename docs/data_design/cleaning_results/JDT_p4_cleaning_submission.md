# JDT 데이터셋별 컬럼 명세 및 정제·전처리 결과

군산시 당일여행 추천 시스템(JDT)의 수집원 7종, 정제 컬럼 401개에 대한 컬럼 명세와 정제·전처리 수행 결과다. 정제 파이프라인 2.0.0 실행분(2026-11-02T15:04:15)의 산출물을 그대로 읽어 집계했다.

- 컬럼 401개 중 값이 바뀐 컬럼 **27개**, 새로 만든 컬럼(파생·표시) **197개**, 검증만 한 컬럼 **71개**, NO_OP **106개**
- 정제 전 컬럼과 1:1로 비교할 수 있는 값 294,818개 중 **33,371개(11.32%)** 가 바뀌었다
- 파이프라인 검증 결과: PASS 20 / FAIL 0 / BLOCKED 5 (`logs/wk05_validation.csv`)
- 원본·정규화 파일은 수정하지 않았다. 정제 결과는 모두 별도 파일(`data/clean/` 등)이다

**집계 기준**

- 정제 전 = 정제 파이프라인이 읽는 입력 파일, 정제 후 = 정제 산출물. 같은 식별자를 가진 레코드끼리만 비교한다
- 변경 건수 = 정제 전 컬럼과 1:1로 대응하는 컬럼에서 값이 달라진 레코드 수. 변경률 = 변경 건수 / 비교 가능한 값 수
- 새로 만든 컬럼(법정동코드, 품질 표시 등)은 비교할 정제 전 값이 없으므로 변경 건수 대신 '신규'로 적고 생성 건수를 결과에 적는다
- 폐업·서비스 밖 업종으로 빠진 Foodservice 12,429행은 범위 필터이지 컬럼 정제가 아니므로 변경 건수와 유효값 계산에서 뺀다
- 유효값 비율은 아래 ⑤의 품질 규칙이 있는 값만 계산한다. 규칙이 없는 컬럼은 N/A다. 변경률은 품질 개선율이 아니다

## ① 수집원별 컬럼 명세

각 수집원의 최신 정제 데이터셋에 실제로 있는 모든 컬럼이다. 예시는 해당 컬럼에서 처음 나오는 실제 값이고, 전화번호는 뒷자리를 가렸다. 같은 표가 Notion 가져오기용 CSV로 `docs/data_design/column_dictionary/`에 있다.

| 수집원 | 정제 데이터셋 | 레코드 수 | 컬럼 수 | Notion용 CSV |
|---|---|---:|---:|---|
| TourAPI 관광명소 | data/clean/tour_spots.csv | 330 | 54 | tourapi_columns.csv |
| Accessibility 무장애 관광정보 | data/clean/accessibility.csv | 72 | 105 | accessibility_columns.csv |
| Foodservice 음식점·카페·제과점 | data/clean/foodservice.csv | 5,975 | 48 | foodservice_columns.csv |
| Pet Tour 반려동물 동반 관광정보 | data/clean/pet_tour.csv | 114 | 52 | pet_tour_columns.csv |
| 군산시 주차장 | data/clean/parking.csv | 176 | 65 | parking_columns.csv |
| 법정동코드 | data/normalized/beopjeongdong_normalized.csv | 20,561 | 19 | legal_dong_columns.csv |
| 지역별 관광명소 | data/clean/tourist_spots_all_sample.csv | 500 | 58 | regional_tourism_clean_columns.csv |

### TourAPI 관광명소 — 54개 컬럼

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

### Accessibility 무장애 관광정보 — 105개 컬럼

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

### Foodservice 음식점·카페·제과점 — 48개 컬럼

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

### Pet Tour 반려동물 동반 관광정보 — 52개 컬럼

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

### 군산시 주차장 — 65개 컬럼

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

### 법정동코드 — 19개 컬럼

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

### 지역별 관광명소 — 58개 컬럼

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

## ② Skill·Agent 목록

컬럼마다 Skill을 따로 만들지 않고, Skill 하나가 여러 컬럼을 처리한다. 컬럼별로 어떤 규칙과 코드가 적용됐는지는 ③의 `[규칙ID]`와 아래 규칙표, 그리고 `column_cleaning_results_all.csv`의 `rule_id`·`executor`·`stage_script`·`skill` 컬럼으로 확인할 수 있다.

| Skill/Agent | 유형 | 역할 | 적용 데이터셋·컬럼 | 실행 여부 |
|---|---|---|---|---|
| `jdt-p4-clean` | Skill (`.claude/skills/jdt-p4-clean/SKILL.md`) | 정제 파이프라인(00~08 단계) 실행, 검증(09), 규칙서·보고서 생성(10) | TourAPI 관광명소 54개, Accessibility 무장애 관광정보 105개, Foodservice 음식점·카페·제과점 48개, Pet Tour 반려동물 동반 관광정보 52개, 군산시 주차장 65개, 법정동코드 19개 — 합계 343개 컬럼. 규칙 ID·TXT·NAME·ADDR·COORD·K1·TIME·K5·FLAG 등 | 파이프라인은 실행됨 (로그 2026-11-02T15:04:15, v2.0.0). 이 문서를 만든 세션에서는 Skill 도구로 호출하지 않았고 그 실행 결과를 재사용했다. 당시 실행이 Skill 도구 호출이었는지 직접 Python 실행이었는지는 로그로 구분할 수 없다 |
| `jdt-column-cleaning-report` | Skill (`.claude/skills/jdt-column-cleaning-report/SKILL.md`) | 지역별 관광명소 컬럼 정제 사본 생성(11), 컬럼 명세 재생성, 컬럼별 정제 결과표·통계·차트·제출 문서 생성 | 지역별 관광명소 58개 컬럼의 정제, 그리고 전 수집원의 결과 집계 | 파일 작성함. 스크립트 3개(`11_clean_tourist_spots_sample.py`, `generate_column_dictionary.py`, `build_cleaning_results.py`)는 직접 Python 명령으로 실행했다. Skill 도구 호출로 실행한 것이 아니다 |
| Agent | — | 사용하지 않음 | — | 하위 Agent를 만들거나 실행하지 않았다. 모든 처리는 위 Skill이 가리키는 Python 스크립트가 수행한다 |

**규칙과 실행 코드** — ③의 `[규칙ID]`가 가리키는 내용이다.

| 규칙ID | 규칙 | 방법 | 실행 코드 (scripts/clean/) | 규칙서 ID | 적용 컬럼 수 |
|---|---|---|---|---|---:|
| ID | 식별자 검증 | 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 | 각 단계 스크립트(01~05, 11) PK 검사 | R01 | 7 |
| TXT | 공백·유니코드 정리 | NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) | utils.normalize_text | R05(N1·N2) | 40 |
| NAME | 이름 정규화 | N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) | utils.build_name_fields | R05 | 36 |
| ADDR | 주소 정규화 | 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 | utils.normalize_address | R09 | 6 |
| ADDRTYPE | 주소 유형 분류 | 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 | k1_beopjeong.classify_addr_type, common.place_head | R09·R09b | 12 |
| COORD | 좌표 검증·자료형 변환 | 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 | utils.validate_and_round_coords | R02·R03 | 30 |
| CRS | 좌표계 확인 수준 표시 | 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | common.place_head | R08 | 6 |
| K1 | 법정동코드 부여 | 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 | k1_beopjeong.match_address | R04a~R04c | 54 |
| K1X | 원천 시군구 코드 교차 확인 | TourAPI 원천의 법정동 시도·시군구 코드를 가져와 주소 기반 K1과 비교 | common.tourapi_region_fields | R04d | 4 |
| TIME | 날짜·시간 형식 통일 | 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 | utils.parse_time_to_iso | R07 | 20 |
| K5 | 분류 매핑 | 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 | utils.get_k5_skos | R10 | 26 |
| FLAG | 품질 표시 생성 | 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 | 각 단계 스크립트 | R02·R07b·R11~R13 | 6 |
| TYPE | 자료형 직렬화 | JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | 04_clean_pet_tour.py | — | 10 |
| ENRICH | 원천 속성 보강 | 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 | common.tourapi_raw_by_id | — | 10 |
| SRC | 출처 식별자 통일 | 출처 표기를 고정 식별자로 기록 | 각 단계 스크립트 | — | 4 |
| DEDUP | 중복 판정 표시 | 기존 TourAPI와 contentid를 대조한 판정을 싣는다 | 06_check_tourist_spots.py → 11_clean_tourist_spots_sample.py | R14 | 1 |
| BJ | 법정동 계층 파생 | 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 | 00_normalize_beopjeongdong.py | R04 | 6 |
| VERIFY | 값 검증 (변경 없음) | 형식·공백 검사만 하고 값은 그대로 둠 | 00_normalize_beopjeongdong.py | — | 4 |
| CONST | 고정값 기록 | 검증 상태·출처를 나타내는 고정값 | 각 단계 스크립트 | — | 11 |
| LEGACY | 구 지역코드 복원 | 정규화본 area_code가 구 지역코드 대신 법정동 코드(lDongRegnCd)로 채워진 경우 쓰지 않고, 원천 목록의 areacode·sigungucode를 그대로 기록(없으면 빈 값) | 02_clean_accessibility.raw_by_id | — | 2 |
| NO_OP | NO_OP | 정제 불필요. 값 그대로 전달 | — | — | 106 |

## ③ 컬럼별 정제 수행 결과

모든 컬럼을 정제 파일의 컬럼 순서대로 실었다. 예시는 같은 레코드의 정제 전·후 값이며, 값이 바뀐 컬럼은 실제로 바뀐 레코드에서 골랐다.

### TourAPI 관광명소 — 54개 컬럼

정제 전 `data/filtered/gunsan/tourapi_gunsan.csv` → 정제 후 `data/clean/tour_spots.csv` · 비교 레코드 330건 · 값 변경 4 / 신규 34 / 검증만 4 / NO_OP 12 · Skill `jdt-p4-clean` · 단계 `scripts/clean/01_clean_tourapi.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| content_id | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: source_id) | 2568281 | 2568281 | 0 | 검증 통과, 값 변경 없음 |
| name | NO_OP — 정제 불필요, 값 그대로 전달 | 갈비스토리 | 갈비스토리 | 0 | NO_OP |
| name_norm | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | 갈비스토리 | 0 | 검증 통과, 값 변경 없음 |
| addr | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 0 | 검증 통과, 값 변경 없음 |
| lat | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | 35.967925 | 318 | 정제됨 (318/330건 변경) |
| lng | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: longitude) | 126.6982062510 | 126.698206 | 318 | 정제됨 (318/330건 변경) |
| area_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213014400 | — (신규) | 신규 생성 (329/330건에 값) · 실패 1 |
| category | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:food | — (신규) | 신규 생성 (330/330건에 값) |
| tel | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.tel) | 063-454-**** | 063-454-**** | — (신규) | 신규 생성 (4/330건에 값) |
| name_comparison_key | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | 갈비스토리 | — (신규) | 신규 생성 (330/330건에 값) |
| name_parenthetical | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 군산 신흥동 일본식가옥(히로쓰 가옥) | 히로쓰 가옥 | — (신규) | 신규 생성 (18/330건에 값) |
| name_main | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 군산 신흥동 일본식가옥(히로쓰 가옥) | 군산 신흥동 일본식가옥 | — (신규) | 신규 생성 (24/330건에 값) |
| name_legal_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | (빈 값) | — (신규) | 신규 생성 (0/330건에 값) |
| name_facility_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 근대건축관 (구)조선은행군산지점 | 지점 | — (신규) | 신규 생성 (7/330건에 값) |
| addr_norm | [ADDR] 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 0 | 검증 통과, 값 변경 없음 |
| k3_addr_type | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | road | — (신규) | 신규 생성 (330/330건에 값) |
| k3_quality_flag | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | (빈 값) | — (신규) | 신규 생성 (0/330건에 값) |
| k3_official_validation | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | not_validated | — (신규) | 고정값 기록 (330건) |
| k2_status | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | ok | — (신규) | 신규 생성 (330/330건에 값) |
| k2_note | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | (빈 값) | — (신규) | 신규 생성 (0/330건에 값) |
| k2_crs_status | [CRS] 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | (정제 전 컬럼 없음) | declared_wgs84 | — (신규) | 고정값 기록 (330건) |
| routable | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | Y | — (신규) | 신규 생성 (330/330건에 값) |
| k1_code_level | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | dong | — (신규) | 신규 생성 (329/330건에 값) · 실패 1 |
| k1_match_status | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | EXACT | — (신규) | 신규 생성 (330/330건에 값) · 실패 1 |
| k1_beopjeong_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213014400 | — (신규) | 신규 생성 (183/330건에 값) · 실패 1, 보류 146 |
| k1_sigungu_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213000000 | — (신규) | 신규 생성 (329/330건에 값) |
| k1_matched_name | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 나운동 | — (신규) | 신규 생성 (329/330건에 값) |
| k1_evidence | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | road_ref_paren_dong | — (신규) | 신규 생성 (329/330건에 값) |
| k1_note | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 칠성안1길 25 | 주소에 법정동명 없음(도로명만 또는 시군구까지) | — (신규) | 신규 생성 (148/330건에 값) |
| k1_in_gunsan | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | Y | — (신규) | 신규 생성 (329/330건에 값) |
| category_source | NO_OP — 정제 불필요, 값 그대로 전달 (원본: normalized_category) | food | food | 0 | NO_OP |
| k5_skos_concept_id | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:food | — (신규) | 신규 생성 (330/330건에 값) |
| k5_skos_label_ko | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | 음식점 | — (신규) | 신규 생성 (330/330건에 값) |
| k5_parent | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:place | — (신규) | 신규 생성 (330/330건에 값) |
| tourapi_area_code | NO_OP — 정제 불필요, 값 그대로 전달 (원본: area_code) | 37 | 37 | 0 | NO_OP |
| tourapi_sigungu_code | NO_OP — 정제 불필요, 값 그대로 전달 (원본: sigungu_code) | 2 | 2 | 0 | NO_OP |
| tourapi_ldong_regn_cd | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lDongRegnCd) | 52 | 52 | — (신규) | 신규 생성 (329/330건에 값) |
| tourapi_ldong_signgu_cd | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lDongSignguCd) | 130 | 130 | — (신규) | 신규 생성 (329/330건에 값) |
| k1_source_sigungu_check | [K1X] TourAPI 원천의 법정동 시도·시군구 코드를 가져와 주소 기반 K1과 비교 (원본: raw.lDongSignguCd) | 130 | agree | — (신규) | 신규 생성 (330/330건에 값) |
| k4_created_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: created_time) | 20181121202811 | 2018-11-21T20:28:11 | 330 | 정제됨 (330/330건 변경) |
| k4_created_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: created_time) | 20181121202811 | ok | — (신규) | 신규 생성 (330/330건에 값) |
| k4_modified_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: modified_time) | 20250311140711 | 2025-03-11T14:07:11 | 330 | 정제됨 (330/330건 변경) |
| k4_modified_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: modified_time) | 20250311140711 | ok | — (신규) | 신규 생성 (330/330건에 값) |
| contenttypeid | NO_OP — 정제 불필요, 값 그대로 전달 | 39 | 39 | 0 | NO_OP |
| cat1 | NO_OP — 정제 불필요, 값 그대로 전달 | A05 | A05 | 0 | NO_OP |
| cat2 | NO_OP — 정제 불필요, 값 그대로 전달 | A0502 | A0502 | 0 | NO_OP |
| cat3 | NO_OP — 정제 불필요, 값 그대로 전달 | A05020100 | A05020100 | 0 | NO_OP |
| lclsSystm1 | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lclsSystm1) | FD | FD | — (신규) | 신규 생성 (330/330건에 값) |
| lclsSystm2 | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lclsSystm2) | FD01 | FD01 | — (신규) | 신규 생성 (330/330건에 값) |
| lclsSystm3 | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lclsSystm3) | FD010100 | FD010100 | — (신규) | 신규 생성 (330/330건에 값) |
| zipcode | NO_OP — 정제 불필요, 값 그대로 전달 | 54131 | 54131 | 0 | NO_OP |
| first_image | NO_OP — 정제 불필요, 값 그대로 전달 | https://tong.visitkorea.or.kr/cms/resource… | https://tong.visitkorea.or.kr/cms/resource… | 0 | NO_OP |
| source | NO_OP — 정제 불필요, 값 그대로 전달 | TOUR_API | TOUR_API | 0 | NO_OP |
| source_id | NO_OP — 정제 불필요, 값 그대로 전달 | 2568281 | 2568281 | 0 | NO_OP |

### Accessibility 무장애 관광정보 — 105개 컬럼

정제 전 `data/filtered/gunsan/accessibility_gunsan.csv` → 정제 후 `data/clean/accessibility.csv` · 비교 레코드 72건 · 값 변경 6 / 신규 30 / 검증만 5 / NO_OP 64 · Skill `jdt-p4-clean` · 단계 `scripts/clean/02_clean_accessibility.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| content_id | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: source_id) | 2568281 | 2568281 | 0 | 검증 통과, 값 변경 없음 |
| name | NO_OP — 정제 불필요, 값 그대로 전달 | 갈비스토리 | 갈비스토리 | 0 | NO_OP |
| name_norm | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | 갈비스토리 | 0 | 검증 통과, 값 변경 없음 |
| addr | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 0 | 검증 통과, 값 변경 없음 |
| lat | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | 35.967925 | 72 | 정제됨 (72/72건 변경) |
| lng | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: longitude) | 126.698206251 | 126.698206 | 72 | 정제됨 (72/72건 변경) |
| area_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213014400 | — (신규) | 신규 생성 (72/72건에 값) |
| category | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:food | — (신규) | 신규 생성 (72/72건에 값) |
| tel | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| name_comparison_key | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | 갈비스토리 | — (신규) | 신규 생성 (72/72건에 값) |
| name_parenthetical | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 군산 신흥동 일본식가옥(히로쓰 가옥) | 히로쓰 가옥 | — (신규) | 신규 생성 (3/72건에 값) |
| name_main | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 군산 신흥동 일본식가옥(히로쓰 가옥) | 군산 신흥동 일본식가옥 | — (신규) | 신규 생성 (3/72건에 값) |
| name_legal_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | (빈 값) | — (신규) | 신규 생성 (0/72건에 값) |
| name_facility_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | (빈 값) | — (신규) | 신규 생성 (0/72건에 값) |
| addr_norm | [ADDR] 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 0 | 검증 통과, 값 변경 없음 |
| k3_addr_type | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | road | — (신규) | 신규 생성 (72/72건에 값) |
| k3_quality_flag | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | (빈 값) | — (신규) | 신규 생성 (0/72건에 값) |
| k3_official_validation | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | not_validated | — (신규) | 고정값 기록 (72건) |
| k2_status | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | ok | — (신규) | 신규 생성 (72/72건에 값) |
| k2_note | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | (빈 값) | — (신규) | 신규 생성 (0/72건에 값) |
| k2_crs_status | [CRS] 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | (정제 전 컬럼 없음) | declared_wgs84 | — (신규) | 고정값 기록 (72건) |
| routable | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | Y | — (신규) | 신규 생성 (72/72건에 값) |
| k1_code_level | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | dong | — (신규) | 신규 생성 (72/72건에 값) |
| k1_match_status | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | EXACT | — (신규) | 신규 생성 (72/72건에 값) |
| k1_beopjeong_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213014400 | — (신규) | 신규 생성 (32/72건에 값) · 보류 40 |
| k1_sigungu_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213000000 | — (신규) | 신규 생성 (72/72건에 값) |
| k1_matched_name | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 나운동 | — (신규) | 신규 생성 (72/72건에 값) |
| k1_evidence | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | road_ref_paren_dong | — (신규) | 신규 생성 (72/72건에 값) |
| k1_note | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 대학로 558 | 주소에 법정동명 없음(도로명만 또는 시군구까지) | — (신규) | 신규 생성 (40/72건에 값) |
| k1_in_gunsan | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | Y | — (신규) | 신규 생성 (72/72건에 값) |
| category_source | NO_OP — 정제 불필요, 값 그대로 전달 (원본: normalized_category) | food | food | 0 | NO_OP |
| k5_skos_concept_id | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:food | — (신규) | 신규 생성 (72/72건에 값) |
| k5_skos_label_ko | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | 음식점 | — (신규) | 신규 생성 (72/72건에 값) |
| k5_parent | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:place | — (신규) | 신규 생성 (72/72건에 값) |
| tourapi_area_code | [LEGACY] 정규화본 area_code가 구 지역코드 대신 법정동 코드(lDongRegnCd)로 채워진 경우 쓰지 않고, 원천 목록의 areacode·sigungucode를 그대로 기록(없으면 빈 값) (원본: area_code) | 52 | (빈 값) | 46 | 정제됨 (46/72건 변경) |
| tourapi_sigungu_code | [LEGACY] 정규화본 area_code가 구 지역코드 대신 법정동 코드(lDongRegnCd)로 채워진 경우 쓰지 않고, 원천 목록의 areacode·sigungucode를 그대로 기록(없으면 빈 값) (원본: sigungu_code) | 130 | (빈 값) | 46 | 정제됨 (46/72건 변경) |
| tourapi_ldong_regn_cd | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lDongRegnCd) | 52 | 52 | — (신규) | 신규 생성 (72/72건에 값) |
| tourapi_ldong_signgu_cd | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lDongSignguCd) | 130 | 130 | — (신규) | 신규 생성 (72/72건에 값) |
| k1_source_sigungu_check | [K1X] TourAPI 원천의 법정동 시도·시군구 코드를 가져와 주소 기반 K1과 비교 (원본: raw.lDongSignguCd) | 130 | agree | — (신규) | 신규 생성 (72/72건에 값) |
| k4_created_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: created_time) | 20181121202811 | 2018-11-21T20:28:11 | 72 | 정제됨 (72/72건 변경) |
| k4_created_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: created_time) | 20181121202811 | ok | — (신규) | 신규 생성 (72/72건에 값) |
| k4_modified_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: modified_time) | 20250311140711 | 2025-03-11T14:07:11 | 72 | 정제됨 (72/72건 변경) |
| k4_modified_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: modified_time) | 20250311140711 | ok | — (신규) | 신규 생성 (72/72건에 값) |
| lclsSystm1 | NO_OP — 정제 불필요, 값 그대로 전달 | FD | FD | 0 | NO_OP |
| lclsSystm2 | NO_OP — 정제 불필요, 값 그대로 전달 | FD01 | FD01 | 0 | NO_OP |
| lclsSystm3 | NO_OP — 정제 불필요, 값 그대로 전달 | FD010100 | FD010100 | 0 | NO_OP |
| detail_status | NO_OP — 정제 불필요, 값 그대로 전달 | fetched | fetched | 0 | NO_OP |
| source | NO_OP — 정제 불필요, 값 그대로 전달 | KOR_WITH_SERVICE2 | KOR_WITH_SERVICE2 | 0 | NO_OP |
| source_id | NO_OP — 정제 불필요, 값 그대로 전달 | 2568281 | 2568281 | 0 | NO_OP |
| acc_wheelchair_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_wheelchair_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_exit_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 주출입구는 턱이 없어 휠체어 접근 가능함(수동문) | 주출입구는 턱이 없어 휠체어 접근 가능함(수동문) | 0 | NO_OP |
| acc_exit_available | NO_OP — 정제 불필요, 값 그대로 전달 | True | True | 0 | NO_OP |
| acc_elevator_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 장애인 엘리베이터 있음 | 장애인 엘리베이터 있음 | 0 | NO_OP |
| acc_elevator_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_parking_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 장애인 주차장 있음 | 장애인 주차장 있음 | 0 | NO_OP |
| acc_parking_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_restroom_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 대변기, 대변기 등받이 있음, 유아용 보호의자 있음,호출벨 있음 | 대변기, 대변기 등받이 있음, 유아용 보호의자 있음,호출벨 있음 | 0 | NO_OP |
| acc_restroom_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_route_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 출입구까지 턱이 없어 휠체어 접근 가능함 | 출입구까지 턱이 없어 휠체어 접근 가능함 | 0 | NO_OP |
| acc_route_available | NO_OP — 정제 불필요, 값 그대로 전달 | True | True | 0 | NO_OP |
| acc_room_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 장애인 객실 있음 | 장애인 객실 있음 | 0 | NO_OP |
| acc_room_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_ticketoffice_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_ticketoffice_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_promotion_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_promotion_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_braileblock_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 점자블록 있음 (화장실 앞) | 점자블록 있음 (화장실 앞) | 0 | NO_OP |
| acc_braileblock_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_brailepromotion_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 촉지·음성 안내판 있음 | 촉지·음성 안내판 있음 | 0 | NO_OP |
| acc_brailepromotion_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_audioguide_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 음성 버튼(점자 안내판 있음) | 음성 버튼(점자 안내판 있음) | 0 | NO_OP |
| acc_audioguide_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_videoguide_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_videoguide_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_signguide_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_signguide_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_guidesystem_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 경사로 핸드레일 점자 표시 있음 | 경사로 핸드레일 점자 표시 있음 | 0 | NO_OP |
| acc_guidesystem_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_guidehuman_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 안내요원 있음(관광안내소) | 안내요원 있음(관광안내소) | 0 | NO_OP |
| acc_guidehuman_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_helpdog_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 동반 가능 | 동반 가능 | 0 | NO_OP |
| acc_helpdog_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_blindhandicapetc_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_blindhandicapetc_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_hearinghandicapetc_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_hearinghandicapetc_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_hearingroom_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_hearingroom_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_auditorium_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_auditorium_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_publictransport_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_publictransport_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_stroller_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_stroller_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_lactationroom_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_lactationroom_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_babysparechair_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 구비 | 구비 | 0 | NO_OP |
| acc_babysparechair_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_infantsfamilyetc_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 장애인 화장실 내 유아용 보호의자 있음 | 장애인 화장실 내 유아용 보호의자 있음 | 0 | NO_OP |
| acc_infantsfamilyetc_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |
| acc_handicapetc_raw | NO_OP — 정제 불필요, 값 그대로 전달 | 의자식 테이블 있음_무장애 편의시설 | 의자식 테이블 있음_무장애 편의시설 | 0 | NO_OP |
| acc_handicapetc_available | NO_OP — 정제 불필요, 값 그대로 전달 | True | True | 0 | NO_OP |
| acc_bigprint_raw | NO_OP — 정제 불필요, 값 그대로 전달 | (빈 값) | (빈 값) | 0 | NO_OP |
| acc_bigprint_available | NO_OP — 정제 불필요, 값 그대로 전달 | False | False | 0 | NO_OP |

### Foodservice 음식점·카페·제과점 — 48개 컬럼

정제 전 `data/raw/foodservice/foodservice_gunsan_raw.csv` → 정제 후 `data/clean/foodservice.csv` · 비교 레코드 5,975건 · 값 변경 5 / 신규 32 / 검증만 10 / NO_OP 1 · Skill `jdt-p4-clean` · 단계 `scripts/clean/03_clean_foodservice.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| content_id | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: BSN_LCNS_LEDG_NO) | 2002001002178711 | 2002001002178711 | 0 | 검증 통과, 값 변경 없음 |
| name | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: BSSH_NM) | (유)금강장례예식장 | (유)금강장례예식장 | 0 | 검증 통과, 값 변경 없음 |
| name_norm | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: BSSH_NM) | (유)금강장례예식장 | (유)금강장례예식장 | 0 | 검증 통과, 값 변경 없음 |
| addr | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: LOCP_ADDR) | 전북특별자치도 군산시 | 전북특별자치도 군산시 | 0 | 검증 통과, 값 변경 없음 |
| lat | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: SITE_Y) | 35.9834632 | 35.983463 | 5,431 | 정제됨 (5,431/5,975건 변경) · 보류 8 |
| lng | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: SITE_X) | 126.7442689 | 126.744269 | 5,359 | 정제됨 (5,359/5,975건 변경) · 보류 8 |
| area_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | 5213000000 | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| category | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: INDUTY_NM) | 일반음식점 | JDT:food | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| tel | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: TELNO) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| name_comparison_key | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: BSSH_NM) | (유)금강장례예식장 | (유)금강장례예식장 | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| name_parenthetical | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: BSSH_NM) | 1(일) | 일 | — (신규) | 신규 생성 (373/5,975건에 값) |
| name_main | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: BSSH_NM) | (유)금강장례예식장 | 금강장례예식장 | — (신규) | 신규 생성 (464/5,975건에 값) |
| name_legal_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: BSSH_NM) | (유)금강장례예식장 | (유) | — (신규) | 신규 생성 (32/5,975건에 값) |
| name_facility_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: BSSH_NM) | 33떡볶이군산2호점 | 2호점 | — (신규) | 신규 생성 (62/5,975건에 값) |
| addr_norm | [ADDR] 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | 전북특별자치도 군산시 | 0 | 검증 통과, 값 변경 없음 |
| k3_addr_type | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | sigungu_only | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k3_quality_flag | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | (빈 값) | — (신규) | 신규 생성 (0/5,975건에 값) |
| k3_official_validation | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | not_validated | — (신규) | 고정값 기록 (5,975건) |
| k2_status | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: SITE_Y) | 35.9834632 | ok | — (신규) | 신규 생성 (5,975/5,975건에 값) · 보류 8 |
| k2_note | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: SITE_Y) | (빈 값) | 좌표 결측 | — (신규) | 신규 생성 (8/5,975건에 값) |
| k2_crs_status | [CRS] 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | (정제 전 컬럼 없음) | assumed_wgs84_unverified | — (신규) | 고정값 기록 (5,967건) |
| routable | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: SITE_Y) | 35.9834632 | Y | — (신규) | 신규 생성 (5,975/5,975건에 값) · 보류 8 |
| k1_code_level | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | sigungu | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k1_match_status | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | PARTIAL | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k1_beopjeong_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | (빈 값) | — (신규) | 신규 생성 (0/5,975건에 값) · 보류 5,975 |
| k1_sigungu_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | 5213000000 | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k1_matched_name | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | 전북특별자치도 군산시 | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k1_evidence | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | sigungu_token | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k1_note | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | 주소에 법정동명 없음(도로명만 또는 시군구까지) | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k1_in_gunsan | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: LOCP_ADDR) | 전북특별자치도 군산시 | Y | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| category_source | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: INDUTY_NM) | 일반음식점 | 일반음식점 | 0 | 검증 통과, 값 변경 없음 |
| k5_skos_concept_id | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: INDUTY_NM) | 일반음식점 | JDT:food | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k5_skos_label_ko | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: INDUTY_NM) | 일반음식점 | 음식점 | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k5_parent | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: INDUTY_NM) | 일반음식점 | JDT:place | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| normalized_business_type | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: INDUTY_NM) | 일반음식점 | restaurant | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k4_license_date_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: PRMS_DT) | 20020515 | 2002-05-15 | 5,975 | 정제됨 (5,975/5,975건 변경) |
| k4_license_date_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: PRMS_DT) | 20020515 | ok | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k4_created_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: CRET_DTM) | 2015-05-23 02:04:58.522229 | 2015-05-23T02:04:58.522229 | 5,975 | 정제됨 (5,975/5,975건 변경) |
| k4_created_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: CRET_DTM) | 2015-05-23 02:04:58.522229 | ok | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k4_last_updated_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: LAST_UPDT_DTM) | 2024-01-18 18:49:53.645643 | 2024-01-18T18:49:53.645643 | 5,975 | 정제됨 (5,975/5,975건 변경) |
| k4_last_updated_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: LAST_UPDT_DTM) | 2024-01-18 18:49:53.645643 | ok | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k4_last_updated_bulk | [FLAG] 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 (원본: LAST_UPDT_DTM) | 2024-01-18 18:49:53.645643 | Y | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| k4_last_updated_note | [FLAG] 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 (원본: LAST_UPDT_DTM) | 2024-01-18 18:49:53.645643 | 다수 업소가 공유하는 일괄 갱신 시각; 개별 업소 수정일로 해석 금지 | — (신규) | 신규 생성 (5,975/5,975건에 값) |
| hygiene_grade | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: HG_LV) | 적합 | 적합 | 0 | 검증 통과, 값 변경 없음 |
| pet_allowed | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: PET_OUTIN_YN) | N | N | 0 | 검증 통과, 값 변경 없음 |
| license_no | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: LCNS_NO) | 20020484416 | 20020484416 | 0 | 검증 통과, 값 변경 없음 |
| source | [SRC] 출처 표기를 고정 식별자로 기록 | (정제 전 컬럼 없음) | FOOD_SAFETY_I1200 | — (신규) | 고정값 기록 (5,975건) |
| source_id | NO_OP — 정제 불필요, 값 그대로 전달 (원본: BSN_LCNS_LEDG_NO) | 2002001002178711 | 2002001002178711 | 0 | NO_OP |

### Pet Tour 반려동물 동반 관광정보 — 52개 컬럼

정제 전 `data/normalized/tourapi_gunsan_pet_normalized.json` → 정제 후 `data/clean/pet_tour.csv` · 비교 레코드 114건 · 값 변경 2 / 신규 31 / 검증만 14 / NO_OP 5 · Skill `jdt-p4-clean` · 단계 `scripts/clean/04_clean_pet_tour.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| content_id | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: contentid) | 2568281 | 2568281 | 0 | 검증 통과, 값 변경 없음 |
| name | NO_OP — 정제 불필요, 값 그대로 전달 | 갈비스토리 | 갈비스토리 | 0 | NO_OP |
| name_norm | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | 갈비스토리 | 0 | 검증 통과, 값 변경 없음 |
| addr | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 0 | 검증 통과, 값 변경 없음 |
| lat | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | 35.967925 | 114 | 정제됨 (114/114건 변경) |
| lng | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: longitude) | 126.6982062510 | 126.698206 | 114 | 정제됨 (114/114건 변경) |
| area_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213014400 | — (신규) | 신규 생성 (114/114건에 값) |
| category | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:food | — (신규) | 신규 생성 (114/114건에 값) |
| tel | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | (빈 값) | — (신규) | 고정값 기록 (0건) |
| name_comparison_key | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | 갈비스토리 | — (신규) | 신규 생성 (114/114건에 값) |
| name_parenthetical | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 군산 신흥동 일본식가옥(히로쓰 가옥) | 히로쓰 가옥 | — (신규) | 신규 생성 (13/114건에 값) |
| name_main | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 군산 신흥동 일본식가옥(히로쓰 가옥) | 군산 신흥동 일본식가옥 | — (신규) | 신규 생성 (15/114건에 값) |
| name_legal_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 갈비스토리 | (빈 값) | — (신규) | 신규 생성 (0/114건에 값) |
| name_facility_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 근대건축관 (구)조선은행군산지점 | 지점 | — (신규) | 신규 생성 (3/114건에 값) |
| addr_norm | [ADDR] 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 0 | 검증 통과, 값 변경 없음 |
| k3_addr_type | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | road | — (신규) | 신규 생성 (114/114건에 값) |
| k3_quality_flag | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | (빈 값) | — (신규) | 신규 생성 (0/114건에 값) |
| k3_official_validation | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | not_validated | — (신규) | 고정값 기록 (114건) |
| k2_status | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | ok | — (신규) | 신규 생성 (114/114건에 값) |
| k2_note | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | (빈 값) | — (신규) | 신규 생성 (0/114건에 값) |
| k2_crs_status | [CRS] 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | (정제 전 컬럼 없음) | declared_wgs84 | — (신규) | 고정값 기록 (114건) |
| routable | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.9679251522 | Y | — (신규) | 신규 생성 (114/114건에 값) |
| k1_code_level | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | dong | — (신규) | 신규 생성 (114/114건에 값) |
| k1_match_status | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | EXACT | — (신규) | 신규 생성 (114/114건에 값) |
| k1_beopjeong_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213014400 | — (신규) | 신규 생성 (55/114건에 값) · 보류 59 |
| k1_sigungu_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 5213000000 | — (신규) | 신규 생성 (114/114건에 값) |
| k1_matched_name | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | 전북특별자치도 군산시 나운동 | — (신규) | 신규 생성 (114/114건에 값) |
| k1_evidence | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | road_ref_paren_dong | — (신규) | 신규 생성 (114/114건에 값) |
| k1_note | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 개정면 금강로 470 | 읍·면까지만 확인(리 미상) | — (신규) | 신규 생성 (59/114건에 값) |
| k1_in_gunsan | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 하나운1길 15 (나운동) | Y | — (신규) | 신규 생성 (114/114건에 값) |
| category_source | NO_OP — 정제 불필요, 값 그대로 전달 (원본: normalized_category) | food | food | 0 | NO_OP |
| k5_skos_concept_id | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:food | — (신규) | 신규 생성 (114/114건에 값) |
| k5_skos_label_ko | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | 음식점 | — (신규) | 신규 생성 (114/114건에 값) |
| k5_parent | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: normalized_category) | food | JDT:place | — (신규) | 신규 생성 (114/114건에 값) |
| tourapi_ldong_regn_cd | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lDongRegnCd) | 52 | 52 | — (신규) | 신규 생성 (114/114건에 값) |
| tourapi_ldong_signgu_cd | [ENRICH] 정규화 과정에서 빠진 원천 속성을 TourAPI 원본 JSON에서 contentid로 조회 (원본: raw.lDongSignguCd) | 130 | 130 | — (신규) | 신규 생성 (114/114건에 값) |
| k1_source_sigungu_check | [K1X] TourAPI 원천의 법정동 시도·시군구 코드를 가져와 주소 기반 K1과 비교 (원본: raw.lDongSignguCd) | 130 | agree | — (신규) | 신규 생성 (114/114건에 값) |
| k4_status | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | no_time_field | — (신규) | 고정값 기록 (114건) |
| pet_data_status | NO_OP — 정제 불필요, 값 그대로 전달 | NO_DATA | NO_DATA | 0 | NO_OP |
| pet_data_note | [FLAG] 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 (원본: pet_data_status) | NO_DATA | NO_DATA는 동반 불가 확정이 아님; 미확인 상태 | — (신규) | 신규 생성 (110/114건에 값) |
| pet_allowed | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | True | True | 0 | 검증 통과, 값 변경 없음 |
| acmpy_type | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | 전구역 동반가능 | 전구역 동반가능 | 0 | 검증 통과, 값 변경 없음 |
| acmpy_psbl_cpam | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | 전 견종 동반 가능 | 전 견종 동반 가능 | 0 | 검증 통과, 값 변경 없음 |
| acmpy_need_mtr | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | 목줄 착용 | 목줄 착용 | 0 | 검증 통과, 값 변경 없음 |
| etc_acmpy_info | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | - 맹견의 경우, 입마개 착용 필수 ⏎ - 배변봉투 지참 및 배변처리 필수 | - 맹견의 경우, 입마개 착용 필수 ⏎ - 배변봉투 지참 및 배변처리 필수 | 0 | 검증 통과, 값 변경 없음 |
| rela_poses_fclty | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| rela_purc_prdlst | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| rela_rntl_prdlst | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| rela_frnsh_prdlst | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| rela_acdnt_risk_mtr | [TYPE] JSON 값(null·boolean)을 CSV 문자열로 기록, null은 빈 값 | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| source | NO_OP — 정제 불필요, 값 그대로 전달 | TOUR_API | TOUR_API | 0 | NO_OP |
| source_id | NO_OP — 정제 불필요, 값 그대로 전달 (원본: contentid) | 2568281 | 2568281 | 0 | NO_OP |

### 군산시 주차장 — 65개 컬럼

정제 전 `data/normalized/parking_gunsan_normalized.csv` → 정제 후 `data/clean/parking.csv` · 비교 레코드 176건 · 값 변경 3 / 신규 29 / 검증만 30 / NO_OP 3 · Skill `jdt-p4-clean` · 단계 `scripts/clean/05_clean_parking.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| content_id | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: parking_id) | PARK-0001 | PARK-0001 | 0 | 검증 통과, 값 변경 없음 |
| name | NO_OP — 정제 불필요, 값 그대로 전달 | 조촌동 3 | 조촌동 3 | 0 | NO_OP |
| name_norm | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 조촌동 3 | 조촌동 3 | 0 | 검증 통과, 값 변경 없음 |
| addr | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 0 | 검증 통과, 값 변경 없음 |
| lat | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.98609105 | 35.986091 | 74 | 정제됨 (74/176건 변경) · 보류 1 |
| lng | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: longitude) | 126.7336394 | 126.733639 | 81 | 정제됨 (81/176건 변경) · 보류 1 |
| area_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 5213013500 | — (신규) | 신규 생성 (176/176건에 값) |
| category | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: 주차장유형) | 노상 | JDT:parking_on_street | — (신규) | 신규 생성 (176/176건에 값) |
| tel | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 전화번호) | 063-454-**** | 063-454-**** | 0 | 검증 통과, 값 변경 없음 |
| name_comparison_key | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 조촌동 3 | 조촌동3 | — (신규) | 신규 생성 (176/176건에 값) |
| name_parenthetical | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 임시공영주차장(흥남동 5) | 흥남동 5 | — (신규) | 신규 생성 (2/176건에 값) |
| name_main | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 청암산 주차장 | 청암산 | — (신규) | 신규 생성 (6/176건에 값) |
| name_legal_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 조촌동 3 | (빈 값) | — (신규) | 신규 생성 (0/176건에 값) |
| name_facility_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: name) | 청암산 주차장 | 주차장 | — (신규) | 신규 생성 (6/176건에 값) |
| addr_norm | [ADDR] 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 전북특별자치도 군산시 진포로 142 (경장동) | 128 | 정제됨 (128/176건 변경) |
| k3_addr_type | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | road | — (신규) | 신규 생성 (176/176건에 값) |
| k3_quality_flag | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: address) | 전북특별자치도 군산시 회현면 죽동 2길55, (세장리) | road_name_split_suspected | — (신규) | 신규 생성 (18/176건에 값) |
| k3_official_validation | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | not_validated | — (신규) | 고정값 기록 (176건) |
| k2_status | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.971243 | ok | — (신규) | 신규 생성 (176/176건에 값) · 보류 1 |
| k2_note | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | (빈 값) | 좌표 결측 | — (신규) | 신규 생성 (1/176건에 값) |
| k2_crs_status | [CRS] 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | (정제 전 컬럼 없음) | assumed_wgs84_unverified | — (신규) | 고정값 기록 (175건) |
| routable | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: latitude) | 35.971243 | Y | — (신규) | 신규 생성 (176/176건에 값) · 보류 1 |
| k1_code_level | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | dong | — (신규) | 신규 생성 (176/176건에 값) |
| k1_match_status | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | EXACT | — (신규) | 신규 생성 (176/176건에 값) |
| k1_beopjeong_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 5213013500 | — (신규) | 신규 생성 (166/176건에 값) · 보류 10 |
| k1_sigungu_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 5213000000 | — (신규) | 신규 생성 (176/176건에 값) |
| k1_matched_name | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | 전북특별자치도 군산시 경장동 | — (신규) | 신규 생성 (176/176건에 값) |
| k1_evidence | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | road_ref_paren_dong | — (신규) | 신규 생성 (176/176건에 값) |
| k1_note | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 미장서로 152-1 | 주소에 법정동명 없음(도로명만 또는 시군구까지) | — (신규) | 신규 생성 (10/176건에 값) |
| k1_in_gunsan | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: address) | 전북특별자치도 군산시 진포로 142 (경장동 ) | Y | — (신규) | 신규 생성 (176/176건에 값) |
| category_source | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 주차장유형) | 노상 | 노상 | 0 | 검증 통과, 값 변경 없음 |
| k5_skos_concept_id | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: 주차장유형) | 노상 | JDT:parking_on_street | — (신규) | 신규 생성 (176/176건에 값) |
| k5_skos_label_ko | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: 주차장유형) | 노상 | 노상주차장 | — (신규) | 신규 생성 (176/176건에 값) |
| k5_parent | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: 주차장유형) | 노상 | JDT:parking | — (신규) | 신규 생성 (176/176건에 값) |
| parking_division | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 주차장구분) | 공영 | 공영 | 0 | 검증 통과, 값 변경 없음 |
| parking_type | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 주차장유형) | 노상 | 노상 | 0 | 검증 통과, 값 변경 없음 |
| capacity | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 주차구획수) | 16 | 16 | 0 | 검증 통과, 값 변경 없음 |
| grade | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 급지구분) | 기타 | 기타 | 0 | 검증 통과, 값 변경 없음 |
| rotation_rule | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 부제시행구분) | 미시행 | 미시행 | 0 | 검증 통과, 값 변경 없음 |
| open_days | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 운영요일) | 평일+토요일+공휴일 | 평일+토요일+공휴일 | 0 | 검증 통과, 값 변경 없음 |
| weekday_open | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 평일운영시작시각) | 00:00 | 00:00 | 0 | 검증 통과, 값 변경 없음 |
| weekday_close | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 평일운영종료시각) | 23:59 | 23:59 | 0 | 검증 통과, 값 변경 없음 |
| saturday_open | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 토요일운영시작시각) | 00:00 | 00:00 | 0 | 검증 통과, 값 변경 없음 |
| saturday_close | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 토요일운영종료시각) | 23:59 | 23:59 | 0 | 검증 통과, 값 변경 없음 |
| holiday_open | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 공휴일운영시작시각) | 00:00 | 00:00 | 0 | 검증 통과, 값 변경 없음 |
| holiday_close | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 공휴일운영종료시각) | 23:59 | 23:59 | 0 | 검증 통과, 값 변경 없음 |
| fee_type | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 요금정보) | 무료 | 무료 | 0 | 검증 통과, 값 변경 없음 |
| base_time_min | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 주차기본시간) | 0 | 0 | 0 | 검증 통과, 값 변경 없음 |
| base_fee | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 주차기본요금) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| add_unit_time_min | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 추가단위시간) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| add_unit_fee | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 추가단위요금) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| day_ticket_hours | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 1일주차권요금적용시간) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| day_ticket_fee | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 1일주차권요금) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| monthly_fee | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 월정기권요금) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| payment_method | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 결제방법) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| remarks | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 특기사항) | (빈 값) | (빈 값) | 0 | 검증 통과, 값 변경 없음 |
| manager_name | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 관리기관명) | 전북특별자치도 군산시청 | 전북특별자치도 군산시청 | 0 | 검증 통과, 값 변경 없음 |
| disabled_parking | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: 장애인전용주차구역보유여부) | N | N | 0 | 검증 통과, 값 변경 없음 |
| k4_data_ref_date_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: 데이터기준일자) | 2026-04-17 | 2026-04-17 | 0 | 검증 통과, 값 변경 없음 |
| k4_data_ref_date_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: 데이터기준일자) | 2026-04-17 | ok | — (신규) | 신규 생성 (176/176건에 값) |
| k4_hours_format_status | [FLAG] 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 (원본: 평일운영시작시각) | 00:00 | ok | — (신규) | 신규 생성 (176/176건에 값) |
| quality_flags | [FLAG] 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 (원본: source_id) | 307-1-000036 | same_address_and_coord_as_other_lot | — (신규) | 신규 생성 (32/176건에 값) |
| source | NO_OP — 정제 불필요, 값 그대로 전달 | PUBLIC_DATA_PORTAL | PUBLIC_DATA_PORTAL | 0 | NO_OP |
| source_id | NO_OP — 정제 불필요, 값 그대로 전달 | 307-1-000034 | 307-1-000034 | 0 | NO_OP |
| source_id_unique | [FLAG] 결측·중복·이상 조건을 지우지 않고 표시 컬럼으로 기록 (원본: source_id) | 307-1-000034 | Y | — (신규) | 신규 생성 (176/176건에 값) |

### 법정동코드 — 19개 컬럼

정제 전 `data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv` → 정제 후 `data/normalized/beopjeongdong_normalized.csv` · 비교 레코드 20,561건 · 값 변경 0 / 신규 11 / 검증만 5 / NO_OP 3 · Skill `jdt-p4-clean` · 단계 `scripts/clean/00_normalize_beopjeongdong.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| beopjeong_code | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: 법정동코드) | 1100000000 | 1100000000 | 0 | 검증 통과, 값 변경 없음 |
| full_name | [BJ] 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 (원본: 시도명) | 서울특별시 | 서울특별시 | — (신규) | 신규 생성 (20,561/20,561건에 값) |
| level | [BJ] 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 (원본: 법정동코드) | 1100000000 | sido | — (신규) | 신규 생성 (20,561/20,561건에 값) |
| sido_name | [VERIFY] 형식·공백 검사만 하고 값은 그대로 둠 (원본: 시도명) | 서울특별시 | 서울특별시 | 0 | 검증 통과, 값 변경 없음 |
| sigungu_name | [VERIFY] 형식·공백 검사만 하고 값은 그대로 둠 (원본: 시군구명) | 종로구 | 종로구 | 0 | 검증 통과, 값 변경 없음 |
| eupmyeondong_name | [VERIFY] 형식·공백 검사만 하고 값은 그대로 둠 (원본: 읍면동명) | 청운동 | 청운동 | 0 | 검증 통과, 값 변경 없음 |
| ri_name | [VERIFY] 형식·공백 검사만 하고 값은 그대로 둠 (원본: 리명) | 군내리 | 군내리 | 0 | 검증 통과, 값 변경 없음 |
| sido_code | [BJ] 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 (원본: 법정동코드) | 1100000000 | 11 | — (신규) | 신규 생성 (20,561/20,561건에 값) |
| sigungu_code | [BJ] 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 (원본: 법정동코드) | 1111000000 | 11110 | — (신규) | 신규 생성 (20,545/20,561건에 값) |
| parent_code | [BJ] 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 (원본: 법정동코드) | 1111000000 | 1100000000 | — (신규) | 신규 생성 (20,545/20,561건에 값) |
| code_status | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | active_presumed | — (신규) | 고정값 기록 (20,561건) |
| code_status_basis | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | 원천에 폐지여부 컬럼 없음; 현행 법정동 목록으로 판단(폐지 코드 미수록) | — (신규) | 고정값 기록 (20,561건) |
| created_date | NO_OP — 정제 불필요, 값 그대로 전달 (원본: 생성일자) | 1988-04-23 | 1988-04-23 | 0 | NO_OP |
| source_order | NO_OP — 정제 불필요, 값 그대로 전달 (원본: 순번) | 11 | 11 | 0 | NO_OP |
| source_row_no | [BJ] 코드 자릿수와 명칭 유무로 계층·전체 명칭·상위 코드를 파생. 원본 값은 바꾸지 않음 (원본: 법정동코드) | 1100000000 | 1 | — (신규) | 신규 생성 (20,561/20,561건에 값) |
| source_dataset | [SRC] 출처 표기를 고정 식별자로 기록 | (정제 전 컬럼 없음) | BEOPJEONGDONG-KR-20260630 | — (신규) | 고정값 기록 (20,561건) |
| source_version | [SRC] 출처 표기를 고정 식별자로 기록 | (정제 전 컬럼 없음) | 2026-06-30 | — (신규) | 고정값 기록 (20,561건) |
| raw_beopjeong_code | NO_OP — 정제 불필요, 값 그대로 전달 (원본: 법정동코드) | 1100000000 | 1100000000 | 0 | NO_OP |
| normalization_note | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | 값 변경 없음; full_name·level·상위코드만 파생 | — (신규) | 고정값 기록 (20,561건) |

### 지역별 관광명소 — 58개 컬럼

정제 전 `data/normalized/tourist_spots_all_normalized.csv` → 정제 후 `data/clean/tourist_spots_all_sample.csv` · 비교 레코드 500건 · 값 변경 7 / 신규 30 / 검증만 3 / NO_OP 18 · Skill `jdt-column-cleaning-report` · 단계 `scripts/clean/11_clean_tourist_spots_sample.py`

| 컬럼명 | 정제·전처리 내용 | 정제 전 예시 | 정제 후 예시 | 변경 건수 | 결과 |
|---|---|---|---|---:|---|
| content_id | [ID] 앞뒤 공백 제거, 문자열 그대로 보존, 결측·중복 검사 (원본: contentid) | 2750144 | 2750144 | 0 | 검증 통과, 값 변경 없음 |
| name | NO_OP — 정제 불필요, 값 그대로 전달 (원본: title) | 가가상점 | 가가상점 | 0 | NO_OP |
| name_norm | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: title) | 가가상점 | 가가상점 | 0 | 검증 통과, 값 변경 없음 |
| addr | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) (원본: addr1 + addr2) | 부산광역시 부산진구  중앙번영로 (6) | 부산광역시 부산진구 중앙번영로 (6) | 4 | 정제됨 (4/500건 변경) |
| lat | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: mapy) | 36.4528799330 | 36.45288 | 480 | 정제됨 (480/500건 변경) |
| lng | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: mapx) | 127.1216584808 | 127.121658 | 480 | 정제됨 (480/500건 변경) |
| area_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | 4415010100 | — (신규) | 신규 생성 (484/500건에 값) · 실패 1, 보류 16 |
| category | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: contenttypeid) | 38 | JDT:shopping | — (신규) | 신규 생성 (500/500건에 값) |
| tel | [TXT] NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 (정규식 `\\s+`) | 052-255-**** | 052-255-**** | 0 | 검증 통과, 값 변경 없음 |
| name_comparison_key | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: title) | 가가상점 | 가가상점 | — (신규) | 신규 생성 (500/500건에 값) |
| name_parenthetical | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: title) | 가든파이브라이프(Garden5life) | Garden5life | — (신규) | 신규 생성 (23/500건에 값) |
| name_main | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: title) | 가네시 롯데백화점 본점 | 가네시 롯데백화점 | — (신규) | 신규 생성 (35/500건에 값) |
| name_legal_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: title) | 가가상점 | (빈 값) | — (신규) | 신규 생성 (0/500건에 값) |
| name_facility_suffix | [NAME] N1 공백·N2 NFC·N3 괄호 분리·N4 법인격 분리·N5 지점 표기 분리·N6 비교키 (정규식) (원본: title) | 가네시 롯데백화점 본점 | 본점 | — (신규) | 신규 생성 (12/500건에 값) |
| addr_norm | [ADDR] 괄호·쉼표 앞뒤 공백 정리 (정규식). 도로명 자체는 고치지 않음 (원본: addr1 + addr2) | 부산광역시 부산진구  중앙번영로 (6) | 부산광역시 부산진구 중앙번영로 (6) | 5 | 정제됨 (5/500건 변경) |
| k3_addr_type | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | road | — (신규) | 신규 생성 (500/500건에 값) |
| k3_quality_flag | [ADDRTYPE] 정규식과 K1 판정으로 jibun/road/admin_only/sigungu_only 분류, 도로명 분절 의심 표시 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | (빈 값) | — (신규) | 신규 생성 (0/500건에 값) |
| k3_official_validation | [CONST] 검증 상태·출처를 나타내는 고정값 | (정제 전 컬럼 없음) | not_validated | — (신규) | 고정값 기록 (500건) |
| k2_status | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: mapy) | 36.4528799330 | ok | — (신규) | 신규 생성 (500/500건에 값) |
| k2_note | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: mapy) | 36.4528799330 | (빈 값) | — (신규) | 신규 생성 (0/500건에 값) |
| k2_crs_status | [CRS] 원천이 WGS84를 선언했는지에 따라 declared/assumed 기록 | (정제 전 컬럼 없음) | declared_wgs84 | — (신규) | 고정값 기록 (500건) |
| routable | [COORD] 문자열→실수, 국내 범위(위도 33~39, 경도 124~132) 검증, 축 뒤바뀜 교정, 소수 6자리 반올림 (원본: mapy) | 36.4528799330 | Y | — (신규) | 신규 생성 (500/500건에 값) |
| k1_code_level | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | dong | — (신규) | 신규 생성 (484/500건에 값) · 실패 1, 보류 16 |
| k1_match_status | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | EXACT | — (신규) | 신규 생성 (500/500건에 값) · 실패 1, 보류 16 |
| k1_beopjeong_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | 4415010100 | — (신규) | 신규 생성 (178/500건에 값) · 실패 1, 보류 321 |
| k1_sigungu_code | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | 4415000000 | — (신규) | 신규 생성 (484/500건에 값) |
| k1_matched_name | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | 충청남도 공주시 반죽동 | — (신규) | 신규 생성 (484/500건에 값) |
| k1_evidence | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | road_ref_paren_dong | — (신규) | 신규 생성 (484/500건에 값) |
| k1_note | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 부산광역시 부산진구  중앙번영로 (6) | 주소에 법정동명 없음(도로명만 또는 시군구까지) | — (신규) | 신규 생성 (324/500건에 값) |
| k1_in_gunsan | [K1] 주소에 적힌 법정동명을 법정동코드표와 대조해 10자리 코드와 매칭 수준 기록 (원본: addr1 + addr2) | 충청남도 공주시 감영길 3 (반죽동) | N | — (신규) | 신규 생성 (484/500건에 값) |
| category_source | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: contenttypeid) | 38 | shopping | — (신규) | 신규 생성 (500/500건에 값) |
| k5_skos_concept_id | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: contenttypeid) | 38 | JDT:shopping | — (신규) | 신규 생성 (500/500건에 값) |
| k5_skos_label_ko | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: contenttypeid) | 38 | 쇼핑 | — (신규) | 신규 생성 (500/500건에 값) |
| k5_parent | [K5] 원천 분류값을 JDT SKOS 개념(ID·라벨·상위 개념)으로 매핑 (원본: contenttypeid) | 38 | JDT:place | — (신규) | 신규 생성 (500/500건에 값) |
| tourapi_area_code | NO_OP — 정제 불필요, 값 그대로 전달 (원본: areacode) | 38 | 38 | 0 | NO_OP |
| tourapi_sigungu_code | NO_OP — 정제 불필요, 값 그대로 전달 (원본: sigungucode) | 12 | 12 | 0 | NO_OP |
| tourapi_ldong_regn_cd | NO_OP — 정제 불필요, 값 그대로 전달 (원본: lDongRegnCd) | 44 | 44 | 0 | NO_OP |
| tourapi_ldong_signgu_cd | NO_OP — 정제 불필요, 값 그대로 전달 (원본: lDongSignguCd) | 150 | 150 | 0 | NO_OP |
| k1_source_sigungu_check | [K1X] TourAPI 원천의 법정동 시도·시군구 코드를 가져와 주소 기반 K1과 비교 (원본: lDongSignguCd) | 150 | agree | — (신규) | 신규 생성 (500/500건에 값) |
| k4_created_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: createdtime) | 20210928012320 | 2021-09-28T01:23:20 | 500 | 정제됨 (500/500건 변경) |
| k4_created_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: createdtime) | 20210928012320 | ok | — (신규) | 신규 생성 (500/500건에 값) |
| k4_modified_iso | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: modifiedtime) | 20260831150117 | 2026-08-31T15:01:17 | 500 | 정제됨 (500/500건 변경) |
| k4_modified_status | [TIME] 14자리·8자리·공백 구분·소수 초 형식을 ISO-8601로 변환. 시간대는 붙이지 않음 (원본: modifiedtime) | 20260831150117 | ok | — (신규) | 신규 생성 (500/500건에 값) |
| contenttypeid | NO_OP — 정제 불필요, 값 그대로 전달 | 38 | 38 | 0 | NO_OP |
| cat1 | NO_OP — 정제 불필요, 값 그대로 전달 | A01 | A01 | 0 | NO_OP |
| cat2 | NO_OP — 정제 불필요, 값 그대로 전달 | A0101 | A0101 | 0 | NO_OP |
| cat3 | NO_OP — 정제 불필요, 값 그대로 전달 | A01011300 | A01011300 | 0 | NO_OP |
| lclsSystm1 | NO_OP — 정제 불필요, 값 그대로 전달 | SH | SH | 0 | NO_OP |
| lclsSystm2 | NO_OP — 정제 불필요, 값 그대로 전달 | SH05 | SH05 | 0 | NO_OP |
| lclsSystm3 | NO_OP — 정제 불필요, 값 그대로 전달 | SH050200 | SH050200 | 0 | NO_OP |
| zipcode | NO_OP — 정제 불필요, 값 그대로 전달 | 32546 | 32546 | 0 | NO_OP |
| first_image | NO_OP — 정제 불필요, 값 그대로 전달 (원본: firstimage) | https://tong.visitkorea.or.kr/cms/resource… | https://tong.visitkorea.or.kr/cms/resource… | 0 | NO_OP |
| first_image2 | NO_OP — 정제 불필요, 값 그대로 전달 (원본: firstimage2) | https://tong.visitkorea.or.kr/cms/resource… | https://tong.visitkorea.or.kr/cms/resource… | 0 | NO_OP |
| copyright_type | NO_OP — 정제 불필요, 값 그대로 전달 (원본: cpyrhtDivCd) | Type3 | Type3 | 0 | NO_OP |
| mlevel | NO_OP — 정제 불필요, 값 그대로 전달 | 6 | 6 | 0 | NO_OP |
| registration_decision | [DEDUP] 기존 TourAPI와 contentid를 대조한 판정을 싣는다 (원본: contentid) | 2750144 | DUPLICATE_OF_TOURAPI | — (신규) | 신규 생성 (500/500건에 값) |
| source | [SRC] 출처 표기를 고정 식별자로 기록 | 한국관광공사 / TourAPI (전국_전체) | TOUR_API | 500 | 정제됨 (500/500건 변경) |
| source_id | NO_OP — 정제 불필요, 값 그대로 전달 (원본: contentid) | 2750144 | 2750144 | 0 | NO_OP |

## ④ 정제된 데이터셋

원본과 정규화 파일은 그대로 두고 정제 결과를 별도 파일로 둔다. 파이프라인이 실행 전후 SHA-256을 비교한다 (`logs/wk05_input_sha256.csv`, 검증 V01).

| 수집원 | 정제 전 파일 | 정제 전 행 수 | 정제된 사본 | 정제 후 행 수 | 차이 |
|---|---|---:|---|---:|---|
| TourAPI 관광명소 | data/filtered/gunsan/tourapi_gunsan.csv | 330 | data/clean/tour_spots.csv | 330 | 없음 |
| Accessibility 무장애 관광정보 | data/filtered/gunsan/accessibility_gunsan.csv | 72 | data/clean/accessibility.csv | 72 | 없음 |
| Foodservice 음식점·카페·제과점 | data/raw/foodservice/foodservice_gunsan_raw.csv | 18,404 | data/clean/foodservice.csv | 5,975 | 12,429행은 서비스 범위 밖 (data/review/foodservice_excluded.csv). 폐업제외=12051; 업종스코프밖=378; 중복=0 |
| Pet Tour 반려동물 동반 관광정보 | data/normalized/tourapi_gunsan_pet_normalized.json | 115 | data/clean/pet_tour.csv | 114 | 1행은 서비스 범위 밖 (data/review/foodservice_excluded.csv). 원천에 시간 속성 없음; 군산 범위 밖 조회 결과 1건은 review |
| 군산시 주차장 | data/normalized/parking_gunsan_normalized.csv | 176 | data/clean/parking.csv | 176 | 없음 |
| 법정동코드 | data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv | 20,561 | data/normalized/beopjeongdong_normalized.csv | 20,561 | 없음 |
| 지역별 관광명소 | data/normalized/tourist_spots_all_normalized.csv | 500 | data/clean/tourist_spots_all_sample.csv | 500 | 없음 |

- Foodservice는 좌표가 유효한 5,967건만 담은 `data/clean/foodservice_routable.csv`가 따로 있다 (같은 스키마). 좌표가 없는 8건도 `foodservice.csv`에는 남아 있다
- 법정동코드는 장소가 아닌 참조 데이터라 `data/normalized/`에 둔다. 군산 140건은 `data/filtered/gunsan/beopjeongdong_gunsan.csv`
- 지역별 관광명소 500건은 499건이 기존 TourAPI와 같은 contentid라 서비스 장소로 등록하지 않는다. 컬럼 정제 사본만 두고 `registration_decision`에 판정을 실었다
- 제외·보류 행은 지우지 않고 `data/review/`에 사유와 함께 남긴다

## ⑤ 정제 통계 차트

### A. 데이터셋별 정제 수행 현황

![데이터셋별 컬럼 수와 정제 유형](charts/A_columns_by_cleaning_type.png)

| 수집원 | 전체 컬럼 | 값이 바뀐 컬럼 | 새로 만든 컬럼 | 검증만 | NO_OP | 정제 수행 컬럼 (NO_OP 제외) |
|---|---:|---:|---:|---:|---:|---:|
| TourAPI 관광명소 | 54 | 4 | 34 | 4 | 12 | 42 |
| Accessibility 무장애 관광정보 | 105 | 6 | 30 | 5 | 64 | 41 |
| Foodservice 음식점·카페·제과점 | 48 | 5 | 32 | 10 | 1 | 47 |
| Pet Tour 반려동물 동반 관광정보 | 52 | 2 | 31 | 14 | 5 | 47 |
| 군산시 주차장 | 65 | 3 | 29 | 30 | 3 | 62 |
| 법정동코드 | 19 | 0 | 11 | 5 | 3 | 16 |
| 지역별 관광명소 | 58 | 7 | 30 | 3 | 18 | 40 |

### B. 데이터셋별 정제 전후 비교

![정제 전후 레코드 수](charts/B1_records_before_after.png)

![변경된 값의 건수와 비율](charts/B2_changed_values.png)

| 수집원 | 정제 전 행 | 정제 후 행 | 비교 가능한 값 | 변경된 값 | 변경률 | 정제 전 유효값 | 정제 후 유효값 |
|---|---:|---:|---:|---:|---:|---:|---:|
| TourAPI 관광명소 | 330 | 330 | 6,600 | 1,296 | 19.64% | 50.0% | 99.96% |
| Accessibility 무장애 관광정보 | 72 | 72 | 5,400 | 380 | 7.04% | 50.0% | 100.0% |
| Foodservice 음식점·카페·제과점 | 18,404 | 5,975 | 95,600 | 28,715 | 30.04% | 44.43% | 99.99% |
| Pet Tour 반려동물 동반 관광정보 | 115 | 114 | 2,394 | 228 | 9.52% | 66.67% | 100.0% |
| 군산시 주차장 | 176 | 176 | 6,336 | 283 | 4.47% | 60.96% | 99.92% |
| 법정동코드 | 20,561 | 20,561 | 164,488 | 0 | 0.0% | 100.0% | 100.0% |
| 지역별 관광명소 | 500 | 500 | 14,000 | 2,469 | 17.64% | 49.48% | 99.2% |

### C. 컬럼별 정제 수행 결과

왼쪽은 정제 전 컬럼과 1:1로 대응하는 컬럼의 변경 건수와 변경률, 오른쪽은 같은 컬럼의 정제 전·후 결측 건수다. 새로 만든 컬럼은 ③의 표에 생성 건수로 적었다.

![TourAPI 관광명소 컬럼별 변경률](charts/C1_tourapi_columns.png)

![Accessibility 무장애 관광정보 컬럼별 변경률](charts/C1_accessibility_columns.png)

![Foodservice 음식점·카페·제과점 컬럼별 변경률](charts/C1_foodservice_columns.png)

![Pet Tour 반려동물 동반 관광정보 컬럼별 변경률](charts/C1_pet_tour_columns.png)

![군산시 주차장 컬럼별 변경률](charts/C1_parking_columns.png)

![법정동코드 컬럼별 변경률](charts/C1_legal_dong_columns.png)

![지역별 관광명소 컬럼별 변경률](charts/C1_regional_tourism_columns.png)

![품질 규칙별 정제 전후 유효값 비율](charts/C2_validity_by_rule.png)

### D. 데이터셋별 품질 개선

![데이터셋별 유효값 비율 변화](charts/D_quality_improvement.png)

**품질 규칙** — 유효값 비율은 이 규칙이 있는 값만 계산했다. 나머지 컬럼은 명확한 기준이 없어 N/A다.

| 규칙 | 대상 | 유효 조건 |
|---|---|---|
| PK | 식별자 | 비어 있지 않고 데이터셋 안에서 유일 |
| NAME | 이름 | 비어 있지 않고 NFC·앞뒤 공백 없음·연속 공백 없음 |
| K1 | 행정구역 | 법정동코드표에 있는 10자리 코드 |
| K2 | 좌표 | 위도·경도가 모두 실수로 읽히고 국내 범위 안 |
| K3 | 주소 | 비어 있지 않고 정규화 형식(괄호·쉼표 주변 공백 정리)과 같음 |
| K4 | 시간 | ISO-8601 형식 (YYYY-MM-DD 또는 YYYY-MM-DDTHH:MM:SS[.ffffff]) |
| K5 | 분류 | K5 SKOS 매핑표에 있는 JDT 개념 ID (미매핑 제외) |

| 수집원 | PK | NAME | K1 | K2 | K3 | K4 | K5 | 전체 (전 → 후) | 개선 폭 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TourAPI 관광명소 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 99.7 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 0.0 → 100.0 | 50.0% → 99.96% | +49.96%p |
| Accessibility 무장애 관광정보 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 0.0 → 100.0 | 50.0% → 100.0% | +50.00%p |
| Foodservice 음식점·카페·제과점 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 99.9 → 99.9 | 100.0 → 100.0 | 0.0 → 100.0 | 0.0 → 100.0 | 44.43% → 99.99% | +55.56%p |
| Pet Tour 반려동물 동반 관광정보 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 100.0 → 100.0 | 100.0 → 100.0 | N/A | 0.0 → 100.0 | 66.67% → 100.0% | +33.33%p |
| 군산시 주차장 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 99.4 → 99.4 | 27.3 → 100.0 | 100.0 → 100.0 | 0.0 → 100.0 | 60.96% → 99.92% | +38.96%p |
| 법정동코드 | 100.0 → 100.0 | N/A | 100.0 → 100.0 | N/A | N/A | N/A | N/A | 100.0% → 100.0% | +0.00%p |
| 지역별 관광명소 | 100.0 → 100.0 | 100.0 → 100.0 | 0.0 → 96.8 | 100.0 → 100.0 | 95.8 → 96.8 | 0.0 → 100.0 | 0.0 → 100.0 | 49.48% → 99.2% | +49.72%p |

- K1·K4·K5의 정제 전 유효값이 0%에 가까운 것은 값이 틀렸다는 뜻이 아니다. 정제 전에는 표준 형식(10자리 법정동코드, ISO-8601, JDT 개념 ID)이 아니었다는 뜻이다. Foodservice·Pet Tour·주차장은 정제 전에 K1 컬럼 자체가 없다
- K1 유효는 '코드표에 있는 코드를 가졌다'는 뜻이며 수준(동·리/읍면/시군구)은 따지지 않는다. 동·리 수준까지 확정된 비율은 ③의 `k1_beopjeong_code` 보류 건수로 본다
- K2 유효는 값 범위만 본다. Foodservice와 주차장의 좌표계는 공식 확인이 안 된 상태다 (`k2_crs_status` = assumed_wgs84_unverified, 검증 B01·B02 BLOCKED)
- K3 유효는 문자열 형식만 본다. 공식 도로명주소 검증은 하지 않았다 (검증 B03 BLOCKED)
- 지역별 관광명소의 K1·K3가 100%가 아닌 것은 주소가 없는 16건과 코드표에 없는 법정동명 1건 때문이다
