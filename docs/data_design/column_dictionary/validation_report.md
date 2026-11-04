# 컬럼 명세서 검증 결과

`scripts/docs/generate_column_dictionary.py` 실행 시 자동 작성된다.

- 데이터셋 23개 / 컬럼 769개
- 의미 확정 708개 / 추정 57개 / 의미 확인 필요 4개

## 검증 항목

| 검증 항목 | 결과 | 상세 |
|---|---|---|
| 등록된 모든 데이터 파일 존재 | 통과 |  |
| 필수 데이터셋(법정동코드·지역별 관광명소·주차장 포함) 누락 없음 | 통과 |  |
| Notion CSV: 헤더 고정, 컬럼당 1행, 실제 파일과 순서·이름 일치, 빈 셀 없음 | 통과 |  |
| 상세 CSV 행 수 = 실제 컬럼 수 합계 | 통과 |  |
| HTML 컬럼 명세 표의 행 = Notion CSV 행 (데이터셋별) | 통과 |  |
| Markdown 표의 열 수 일정 | 통과 |  |
| 한글 컬럼명 공란 없음 (미확인은 '의미 확인 필요'로 표기) | 통과 |  |
| 논리 타입 기재 (물리 타입과 별도 컬럼) | 통과 |  |
| 코드·식별자가 숫자 타입으로 표기되지 않음 / 숫자 타입은 실제 숫자 | 통과 |  |
| 예시값이 실제 데이터에 존재 | 통과 |  |
| 전화번호·대표자명 컬럼의 실제 값 비노출 (마스킹 또는 전체 결측) | 통과 |  |
| 동일 스키마로 선언한 파일의 헤더 일치 | 통과 |  |
| 매핑 파일에 실제로 없는 컬럼·데이터셋 없음 | 통과 |  |

## 데이터셋별 실제 컬럼 수

| dataset_id | 파일 | 레코드 수 | 컬럼 수 | 확정 | 추정 | 확인 필요 |
|---|---|---|---|---|---|---|
| tourapi | data/clean/tour_spots.csv | 330 | 54 | 54 | 0 | 0 |
| accessibility | data/clean/accessibility.csv | 72 | 105 | 99 | 6 | 0 |
| foodservice | data/clean/foodservice.csv | 5,975 | 48 | 46 | 2 | 0 |
| pet_tour | data/clean/pet_tour.csv | 114 | 52 | 47 | 5 | 0 |
| parking | data/clean/parking.csv | 176 | 65 | 65 | 0 | 0 |
| regional_tourism_clean | data/clean/tourist_spots_all_sample.csv | 500 | 58 | 58 | 0 | 0 |
| legal_dong | data/normalized/beopjeongdong_normalized.csv | 20,561 | 19 | 18 | 1 | 0 |
| regional_tourism | data/normalized/tourist_spots_all_normalized.csv | 500 | 31 | 26 | 5 | 0 |
| regional_tourism_metadata | data/metadata/tourist_spots_all_metadata.json | 1 | 15 | 15 | 0 | 0 |
| tourapi_normalized | data/normalized/tourapi_normalized.csv | 49,613 | 25 | 25 | 0 | 0 |
| accessibility_normalized | data/normalized/accessibility_normalized.csv | 9,629 | 87 | 81 | 6 | 0 |
| foodservice_raw | data/raw/foodservice/foodservice_gunsan_raw.csv | 18,404 | 22 | 11 | 7 | 4 |
| foodservice_normalized | data/filtered/gunsan/foodservice_gunsan.csv | 18,402 | 23 | 21 | 2 | 0 |
| foodservice_gunsan_normalized | data/normalized/foodservice_gunsan_normalized.csv | 5,975 | 21 | 19 | 2 | 0 |
| pet_tour_normalized | data/normalized/tourapi_gunsan_pet_normalized.json | 115 | 28 | 23 | 5 | 0 |
| legal_dong_raw | data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv | 20,561 | 7 | 6 | 1 | 0 |
| parking_normalized | data/normalized/parking_gunsan_normalized.csv | 176 | 41 | 26 | 15 | 0 |
| place_match_candidates | docs/data_audit/place_match_candidates.csv | 192 | 9 | 9 | 0 | 0 |
| parking_nearby_candidates | data/mapped/parking_nearby_candidates.csv | 8,499 | 16 | 16 | 0 | 0 |
| tourapi_foodservice_mapping | data/mapped/tourapi_foodservice_mapping.csv | 51 | 13 | 13 | 0 | 0 |
| canonical_places | data/mapped/canonical_places.csv | 51 | 11 | 11 | 0 | 0 |
| k5_category_skos_map | data/metadata/k5_category_skos_map.csv | 34 | 8 | 8 | 0 | 0 |
| dataset_catalog | data/metadata/datasets.csv | 7 | 11 | 11 | 0 | 0 |

## 직전 실행 대비 스키마 변경

- accessibility_normalized 추가: ldong_regn_cd, ldong_signgu_cd

## 의미 확인 필요 컬럼

| dataset_id | 컬럼 | 현재 기재 | 사유 |
|---|---|---|---|
| foodservice_raw | PART_GBN | 의미 확인 필요 | 값은 '지정' 3건뿐. 기존 문서는 '구분'과 '참여구분'으로 서로 다르게 적었고 공식 명세로 확인하지 못함 |
| foodservice_raw | JOIN_YMD | 의미 확인 필요 | 전체 결측. 이름으로는 가입·참여 일자로 보이나 확인 불가 |
| foodservice_raw | APPT_YMD | 의미 확인 필요 | 전체 결측. 이름으로는 지정 일자로 보이나 확인 불가 |
| foodservice_raw | CALC_YMD | 의미 확인 필요 | 전체 결측. 이름으로는 산정 일자로 보이나 확인 불가 |

## 추정으로 기재한 컬럼

| dataset_id | 컬럼 | 추정 한글명 | 근거·한계 |
|---|---|---|---|
| accessibility | acc_signguide_raw | 수어 안내 — 원문 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 |
| accessibility | acc_signguide_available | 수어 안내 — 정보 유무 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 |
| accessibility | acc_hearingroom_raw | 청각장애인 객실 — 원문 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 |
| accessibility | acc_hearingroom_available | 청각장애인 객실 — 정보 유무 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 |
| accessibility | acc_bigprint_raw | 큰 활자 홍보물 — 원문 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 2건만 값 있고 내용이 위치 안내라 명칭과 값의 대응이 약함 |
| accessibility | acc_bigprint_available | 큰 활자 홍보물 — 정보 유무 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 |
| foodservice | hygiene_grade | 위생등급 (추정) | 값은 '적합'뿐. 원천 HG_LV의 정확한 의미가 미확정 |
| foodservice | pet_allowed | 반려동물 출입 가능 여부 (추정) | 원천 의미가 추정 상태. 대부분 결측 |
| pet_tour | rela_poses_fclty | 관련 구비 시설 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour | rela_purc_prdlst | 관련 구매 가능 품목 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour | rela_rntl_prdlst | 관련 대여 가능 품목 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour | rela_frnsh_prdlst | 관련 비치 품목 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour | rela_acdnt_risk_mtr | 관련 사고 대비사항 | 군산 전체 결측이라 값으로 대조하지 못함 |
| legal_dong | source_order | 원본 순번 | 원본 '순번'의 공식 정의는 미확인 |
| regional_tourism | K1_name | (구 임시) 장소명 복사 | 교안 K1(행정구역 코드)이 아님 |
| regional_tourism | K2_address | (구 임시) 주소 결합 |  |
| regional_tourism | K3_latitude | (구 임시) 위도 복사 |  |
| regional_tourism | K4_longitude | (구 임시) 경도 복사 |  |
| regional_tourism | K5_category | (구 임시) 관광타입 ID 복사 | 메타데이터는 '한글 카테고리로 변환'이라고 적었지만 실제 값은 12, 39 같은 숫자 코드 그대로다 |
| accessibility_normalized | acc_signguide_raw | 수어 안내 — 원문 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 |
| accessibility_normalized | acc_signguide_available | 수어 안내 — 정보 유무 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 |
| accessibility_normalized | acc_hearingroom_raw | 청각장애인 객실 — 원문 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 전체 결측이라 값으로 의미를 대조하지 못함. 수집 스크립트 주석 기준 |
| accessibility_normalized | acc_hearingroom_available | 청각장애인 객실 — 정보 유무 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 |
| accessibility_normalized | acc_bigprint_raw | 큰 활자 홍보물 — 원문 | 무장애 여행정보 상세 API가 준 설명 원문. 전국 2건만 값 있고 내용이 위치 안내라 명칭과 값의 대응이 약함 |
| accessibility_normalized | acc_bigprint_available | 큰 활자 홍보물 — 정보 유무 | True는 원문 설명이 있다는 뜻이고, False는 '시설 없음 확정'이 아니라 '원천에 기재 없음'이다. CSV에는 True/False 문자열로 저장 |
| foodservice_raw | HG_LV | 위생등급 (추정) | 값은 '적합' 한 종류(333건)뿐이다. 위생등급제의 등급명(매우우수/우수/좋음)과 맞지 않아 실제로는 지정·평가 결과일 가능성이 있다. 공식 명세 확인 필요 |
| foodservice_raw | ASGN_GIGAN_FROM | 지정기간 시작일 (추정) | HG_LV 값이 있는 행에만 존재. 무엇의 지정기간인지 공식 명세 미확인 |
| foodservice_raw | ASGN_GIGAN_TO | 지정기간 종료일 (추정) | ASGN_GIGAN_FROM과 짝 |
| foodservice_raw | SITE_X | X좌표 (경도로 사용) | 값 범위가 경도(126~127)와 맞아 경도로 쓴다. 원천의 공식 좌표계(CRS) 선언은 확인하지 못함 |
| foodservice_raw | SITE_Y | Y좌표 (위도로 사용) | 값 범위가 위도(35~36)와 맞아 위도로 쓴다. 공식 CRS 미확인 |
| foodservice_raw | BSN_LCNS_LEDG_NO | 영업 인허가 대장 번호 | 16자리 숫자 모양의 고유 식별자. 18,404건 모두 고유. 정확한 공식 한글명은 미확인 |
| foodservice_raw | PET_OUTIN_YN | 반려동물 출입 가능 여부 (추정) | Y 9건, N 508건, 나머지 결측. 이름으로 추정한 의미이며 공식 명세 미확인 |
| foodservice_normalized | hygiene_grade | 위생등급 (추정) | 값은 '적합'뿐. HG_LV의 의미 자체가 미확정 |
| foodservice_normalized | pet_allowed | 반려동물 출입 가능 여부 (추정) | 원천 의미가 추정 상태 |
| foodservice_gunsan_normalized | hygiene_grade | 위생등급 (추정) | 값은 '적합'뿐. HG_LV의 의미 자체가 미확정 |
| foodservice_gunsan_normalized | pet_allowed | 반려동물 출입 가능 여부 (추정) | 원천 의미가 추정 상태 |
| pet_tour_normalized | rela_poses_fclty | 관련 구비 시설 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour_normalized | rela_purc_prdlst | 관련 구매 가능 품목 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour_normalized | rela_rntl_prdlst | 관련 대여 가능 품목 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour_normalized | rela_frnsh_prdlst | 관련 비치 품목 | 군산 전체 결측이라 값으로 대조하지 못함 |
| pet_tour_normalized | rela_acdnt_risk_mtr | 관련 사고 대비사항 | 군산 전체 결측이라 값으로 대조하지 못함 |
| legal_dong_raw | 순번 | 순번 (상위 행정구역 안의 정렬 순서로 추정) | 같은 상위 구역 안에서 1부터 매겨지는 것으로 보이나 공식 정의는 미확인. 272건 결측 |
| parking_normalized | source | 원천 시스템 식별자 | 정규화 스크립트가 저장소에 없어 생성 규칙은 값으로 추정 |
| parking_normalized | parking_id | 주차장 고유번호 (JDT 부여) | 176건 모두 고유. 관광지·음식점과 잇는 키가 아니라 주차장 자체 식별자 |
| parking_normalized | source_id | 주차장관리번호 (원천) | 172종. 307-2-000125~000128 4개 번호가 서로 다른 주차장 2곳씩에 중복 부여되어 PK로 쓸 수 없음 |
| parking_normalized | name | 주차장명 |  |
| parking_normalized | normalized_name | 정규화 주차장명 |  |
| parking_normalized | address | 소재지 주소 | 괄호 안 법정동 표기 뒤에 공백이 남아 있음 (예: '(경장동 )') |
| parking_normalized | normalized_address | 정규화 주소 |  |
| parking_normalized | latitude | 위도 (WGS84로 추정) | 1건(PARK-0175 구암) 결측. 원천 CRS 선언 미확인 |
| parking_normalized | longitude | 경도 (WGS84로 추정) | 1건 결측 |
| parking_normalized | normalized_category | 정규화 분류 (주차장유형) | 노외 135건, 노상 41건 |
| parking_normalized | K1_name | (구 임시) 주차장명 복사 | 교안 K1(행정구역 코드)이 아님 |
| parking_normalized | K2_address | (구 임시) 주소 복사 |  |
| parking_normalized | K3_latitude | (구 임시) 위도 복사 |  |
| parking_normalized | K4_longitude | (구 임시) 경도 복사 |  |
| parking_normalized | K5_category | (구 임시) 분류 복사 |  |
