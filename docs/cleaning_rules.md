# JDT 데이터 정제 규칙서 (P4)

**프로젝트**: JDT (군산시 당일여행 추천 시스템)
**파이프라인 버전**: 2.0.0 · **실행 시각**: 2026-12-05T16:04:30
**실행**: `py -I -X utf8 scripts/clean/run_all.py` → `py -I -X utf8 scripts/clean/09_validate.py`

> 이 문서는 `scripts/clean/10_build_reports.py`가 `logs/wk05_*.csv`에서 생성한다. 영향 건수는 모두 실제 실행 결과다.

## 처리 원칙

- 원본·입력 파일은 읽기만 한다(`data/raw/`, `data/filtered/`, `data/normalized/`). 실행 전후 SHA-256을 비교한다.
- 정제 결과는 `data/clean/`, 제외·보류는 `data/review/`, 건수와 지표는 `logs/`에 남긴다.
- 유효한 ID가 있으면 이름·주소·전화·좌표가 없다는 이유만으로 지우지 않는다.
- 근거 없는 값을 채우지 않는다(법정동코드, 요금, 시간대, 좌표계 포함).
- 원본 이름(`name`)과 비교용 이름(`name_norm` 등)을 분리한다.

## 규칙 목록

| 규칙ID | 대상 컬럼 | 조건 | 처리 | 영향 건수 |
|---|---|---|---|---|
| R01 | 전체 / PK(`source_id`, `BSN_LCNS_LEDG_NO`, `contentid`, `parking_id`) | PK 결측 또는 중복 | 정제에서 빼고 `data/review/*_review.csv`에 사유 기록 | 1 |
| R02 | Foodservice `SITE_X`·`SITE_Y`, Parking `latitude`·`longitude` | 좌표 결측 | 삭제하지 않음. 정제 결과에 남기고 `routable=N`; `foodservice_coord_hold.csv`·`parking_review.csv`에 기록 | Foodservice 8 + Parking 1 |
| R03 | 전체 / `lat`, `lng` | 위도 33~39·경도 124~132 밖(축이 뒤바뀐 경우는 교정 후 기록) | 삭제하지 않음. `k2_status=out_of_range`, `routable=N` | 0 |
| R04a | 전체 / `addr` → `area_code`, `k1_*` | 주소에 법정동명이 명시됨(지번주소의 동·리, 도로명주소 참고항목) | 공식 코드표와 유일 일치하면 10자리 코드 부여 `k1_match_status=EXACT` | 436 |
| R04b | 전체 / `addr` → `area_code`, `k1_*` | 도로명만 있거나 읍·면·시군구까지만 있음 | 확인된 상위 수준 코드만 기록 `PARTIAL`; 상세 코드(`k1_beopjeong_code`)는 비움 | 6230 |
| R04c | 전체 / `addr` | 상세 후보 복수 / 코드표에 없는 법정동명 / 주소 결측 | `AMBIGUOUS` / `UNMATCHED` / `MISSING`; `logs/wk05_areacode_fail.csv`에 기록 | 0 / 1 / 0 |
| R04d | TourAPI·Accessibility `area_code`(37)·`sigungu_code`(2) | TourAPI 자체 지역코드 | `tourapi_area_code`·`tourapi_sigungu_code`로 따로 보존(법정동코드로 쓰지 않음) | 402 |
| R04f | TourAPI·Accessibility·PetTour / `lDongRegnCd`·`lDongSignguCd` → `area_code`, `k1_*` | 주소로 시군구를 못 찾음(시도 표기 오기 등) + 원천 항목에 법정동 시도·시군구 코드가 있고 코드표의 시군구와 일치 | 시군구 수준 코드만 기록 `k1_evidence=source_ldong_code`. 주소 판정 상태(`UNMATCHED` 등)는 그대로, 동·리 코드는 비움 | 1 |
| R04e | `scripts/clean/utils.py` 군산 시군구 상수 | 구 전라북도 코드 `4513000000` 사용 | `5213000000`으로 정정. 시군구 수준 코드이며 장소별 상세 코드가 아님 | 정제 셀 0건 잔존 |
| R05 | 전체 / `name` → `name_norm` 외 5개 | N1 공백, N2 NFC, N3 괄호, N4 법인격, N5 지점·부속, N6 비교키 | 원본 `name`은 그대로 두고 별도 컬럼 생성 | 전체 6,667 (N3 409, N4 32, N5 78) |
| R06 | Foodservice `BSN_LCNS_LEDG_NO` | 같은 PK가 여러 행 | 마지막 행 유지, 이전 행은 `foodservice_excluded.csv` | 0 |
| R07 | 전체 / 시간 컬럼 → `k4_*_iso` | 비표준 시간 형식(14자리, 8자리, 공백 구분, 소수 초 1~6자리) | ISO-8601 변환. 시간대는 원천에 없어 붙이지 않음. 실패 시 빈 값 + `parse_error` | 실패 0 |
| R07b | Foodservice `LAST_UPDT_DTM` | 다수 업소가 같은 시각을 공유 | `k4_last_updated_bulk=Y`로 표시(개별 수정일로 해석 금지) | 3423 |
| R08 | 전체 / 좌표 → `k2_crs_status` | 원천 명세가 WGS84를 선언 / 값 범위만 호환 | `declared_wgs84` / `assumed_wgs84_unverified`로 구분 | 516 / 6,142 |
| R09 | 전체 / `addr` → `addr_norm`, `k3_addr_type` | 공백·괄호·쉼표 표기 불일치 | 문자열 정규화만 수행(도로명 자체는 고치지 않음). 유형을 road/jibun/admin_only/sigungu_only로 분류 | 전체 6,667 |
| R09b | Parking `addr` | 도로명이 '동' 뒤에서 끊어진 표기(예: `수송동 로100`, `동 팔마길`) | 원문 유지, `k3_quality_flag=road_name_split_suspected` | 18 |
| R10 | 전체 / 분류 → `k5_skos_concept_id`, `category` | 원천 분류값 | `data/metadata/k5_category_skos_map.csv`의 JDT 개념으로 매핑. 미매핑은 `JDT:unmapped`(성공에서 제외) | 매핑 6,667 / 미매핑 0 |
| R11 | Parking `source_id`(주차장관리번호) | 서로 다른 주차장에 같은 번호 | 두 행 모두 유지, `source_id_unique=N`. PK는 `parking_id` 사용 | 8 |
| R12 | Parking 주소·좌표 | 다른 주차장과 주소·좌표가 완전히 같음(유형·구획수는 다름) | 중복으로 지우지 않고 표시만 | 6 |
| R13 | Parking `fee_type`·`base_fee`, `disabled_parking` | 유료인데 요금 없음 / 장애인 구역 여부 빈 값 | 값을 만들지 않고 표시만 | 2 / 2 |
| R14 | 추가 관광명소 500건 `contentid` | 기존 TourAPI에 같은 `contentid` 존재 / 기존에 없으나 군산 아님 | 새 장소로 등록하지 않음. `data/review/tourist_spots_all_dedup.csv`에 행별 판정 | 499 / 1 |
| SCOPE_closed | Foodservice `CLSBIZ_DT` | 폐업일 있음 | 서비스 대상 아님 → `foodservice_excluded.csv` | 12,051 |
| SCOPE_induty | Foodservice `INDUTY_NM` | 일반음식점·휴게음식점·제과점영업이 아님 | 서비스 대상 아님 → `foodservice_excluded.csv` | 378 |

## K1 판정 기준

| 상태 | 뜻 | 코드가 가리키는 수준 |
|---|---|---|
| `EXACT` | 주소에 적힌 법정동명이 공식 코드표와 유일하게 일치 | 동 또는 리 |
| `PARTIAL` | 읍·면 또는 시군구까지만 확인 | 읍·면 / 시군구 |
| `AMBIGUOUS` | 서로 다른 상세 후보가 둘 이상 | 시군구 |
| `UNMATCHED` | 시도·시군구를 못 찾았거나 코드표에 없는 법정동명 | 확인된 상위 수준 또는 없음 |
| `MISSING` | 주소 없음 | 없음 |

- `area_code` = 확인된 가장 상세한 수준의 10자리 코드. `k1_code_level`로 수준을 반드시 함께 본다.
- `k1_beopjeong_code` = `EXACT`일 때만 채운다.
- 주소로 시군구를 못 찾은 TourAPI 계열 행은 원천 항목의 법정동 시도·시군구 코드로 시군구 수준만 기록한다(R04f, `k1_evidence=source_ldong_code`). 상태는 주소 판정 그대로 둔다.
- `EXACT`는 공식 주소 API로 검증한 값이 아니다. 주소 문자열에 적힌 법정동명을 코드표에 대조한 결과다.
- 도로명만으로는 상세 법정동을 정하지 않는다(한 도로가 여러 법정동에 걸칠 수 있음).

## 정제 산출물

| 파일 | 내용 | 행 수 |
|---|---|---|
| `data/normalized/beopjeongdong_normalized.csv` | 법정동코드 참조(전국) | 20,561 |
| `data/filtered/gunsan/beopjeongdong_gunsan.csv` | 법정동코드 참조(군산) | 140 |
| `data/clean/tour_spots.csv` | TourAPI 군산 | 330 |
| `data/clean/accessibility.csv` | Accessibility 군산 | 72 |
| `data/clean/foodservice.csv` | Foodservice 영업 중·서비스 업종 전체 | 5,975 |
| `data/clean/foodservice_routable.csv` | 위 중 좌표가 유효한 업소 | 5,967 |
| `data/clean/pet_tour.csv` | Pet Tour 군산 범위 조회분 | 114 |
| `data/review/pet_tour_review.csv` | 군산 범위 밖 반려동물 조회분(삭제하지 않음) | 1 |
| `data/review/gunsan_scope_review.csv` | 지역 근거가 충돌해 군산 범위에서 뺀 장소 | 1 |
| `data/review/detail_collection_targets.csv` | API로 받아야 할 상세정보 목록(호출 안 함) | 261 |
| `data/clean/parking.csv` | 군산 공영주차장 | 176 |
| `data/review/foodservice_excluded.csv` | Foodservice 서비스 범위 밖 | 12,429 |
| `data/review/foodservice_coord_hold.csv` | 좌표 없어 위치 계산 보류(정제 결과에는 존재) | 8 |
| `data/review/parking_review.csv` | 품질 표시가 붙은 주차장(정제 결과에는 존재) | 로그 참조 |
| `data/review/tourist_spots_all_dedup.csv` | 추가 관광명소 판정 | 500 |
| `data/review/place_match_k1_recheck.csv` | 기존 연결 후보 + K1·거리 신뢰 수준(상태 불변) | 192 |
| `data/mapped/parking_nearby_candidates.csv` | 장소별 반경 300m 주차장 후보(전부 CANDIDATE) | 8,499 |
| `logs/wk05_clean_log.csv` | 단계별 건수 로그 | 9 |
| `logs/wk05_k_metrics.csv` | K1~K5·N 지표(이 문서 수치의 출처) | 225 |
| `logs/wk05_areacode_fail.csv` | 상세 법정동을 얻지 못한 레코드 | 로그 참조 |
| `logs/wk05_input_sha256.csv` | 입력 파일 실행 전후 해시 | 18 |
| `logs/wk05_validation.csv` | 검증 결과 | 26 |

## 외부 근거가 없어 확정하지 못한 항목

| ID | 항목 | 결과 | 사유 |
|---|---|---|---|
| V03 | 현존·폐지 코드 구분 | BLOCKED | 원천에 폐지여부 컬럼이 없어 폐지 코드 이력을 확인할 수 없음. code_status={'active_presumed': 20561} |
| B01 | Foodservice 좌표계 공식 확인 | BLOCKED | 원천(식품안전나라) CRS 선언 문서 미확보. 값 범위와 이름 일치 쌍 거리로만 정합 확인 |
| B02 | 주차장 좌표계 공식 확인 | BLOCKED | 입력 파일·메타데이터에 CRS 선언 없음. 원시 파일과 표준데이터 명세 확인 필요 |
| B03 | 공식 도로명주소 검증(K3) | BLOCKED | 주소 API 인증키 없음(.env에 관광·식품안전 키만 존재) |
| B04 | 도로명만 있는 주소의 상세 법정동(K1) | BLOCKED | 도로명→법정동은 주소 API 또는 경계 데이터가 있어야 확정 가능 |
