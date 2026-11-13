# 05 4종 통합 데이터 컬럼명세

**작성일**: 2026-10-13  
**목적**: JDT 4개 원천 데이터셋의 공통 카탈로그 컬럼 + 통합 장소 레코드 설계

---

## 데이터셋 카탈로그 공통 컬럼

현재 `data/metadata/datasets.csv` 의 고정 **11개 컬럼**.

| 컬럼명 | 의미 | 타입 | 작성 규칙 |
|--------|------|------|---------|
| `dataset_id` | 데이터셋 고유 식별자 | string | `{SOURCE}-{SCOPE}-{YYYYMMDD}` 형식 |
| `title` | 데이터셋 한글 제목 | string | 공식 데이터 명칭 사용 |
| `provider` | 제공 기관 | string | 기관 공식 명칭 |
| `portal_url` | 데이터 포털 URL | string | data.go.kr 또는 원천 URL |
| `api_or_file` | 수집 방법 | string | OpenAPI 서비스명 또는 file |
| `license` | 이용 허락 조건 | string | 공공누리 유형 또는 이용허락범위 |
| `retrieved_at` | 수집/갱신 일자 | string | YYYY-MM-DD |
| `row_count` | 레코드 수 | int/string | 실제 행 수; 미완료 시 IN_PROGRESS |
| `key_columns` | 고유 식별자 컬럼명 | string | 실제 컬럼명 |
| `linking_keys` | 연결키 집합 | string | K1~K5 중 해당 값 세미콜론 구분 |
| `notes` | 비고 | string | SHA-256, scope, 주요 품질 이슈 |

### 현재 데이터셋 목록

| dataset_id | title | row_count | key_columns | linking_keys |
|-----------|-------|-----------|------------|-------------|
| TOURAPI-KR-20261006 | 한국관광공사 TourAPI 전국 | 49,613 | source_id | K1;K2;K3;K4;K5 |
| ACCESSIBILITY-KR-20261007 | 무장애 여행 정보 전국 | 9,629 | source_id | K1;K2;K3;K4;K5 |
| FOODSERVICE-KR-20261006 | 식품접객업정보 전국 | 3,160,064 | source_id | K2;K3;K4;K5 |
| TOURAPI-GUNSAN-PET-20261006 | 반려동물 동반여행 군산 | 115 | contentid | K2;K3;K4;K5 |

---

## 통합 장소 레코드 설계

현재 audit 결과와 코드 구조를 기반으로 한 **통합 Place Master 컬럼 후보** 정리.  
★ = 현재 코드에서 실제 사용 중 | ☆ = 설계안 (미구현)

| 컬럼명 | 의미 | 타입 | 현황 | 비고 |
|--------|------|------|------|------|
| `place_id` | 통합 장소 고유 식별자 | string | ☆ 설계안 | 향후 생성; 현재 미존재 |
| `dataset_id` | 원천 데이터셋 ID | string | ★ | datasets.csv의 dataset_id |
| `source_record_id` | 원천 레코드 ID | string | ★ | source_id 또는 BSN_LCNS_LEDG_NO |
| `source_content_id` | TourAPI contentid | string | ★ | TourAPI/Accessibility/Pet에서 사용 |
| `source` | 원천 식별자 문자열 | string | ★ | TOUR_API / KOR_WITH_SERVICE2 / FOOD_SAFETY_I1200 |
| `name` | 원본 장소명 | string | ★ | 원본 그대로 보존 |
| `normalized_name` | 정규화 장소명 | string | ★ | 공백/특수문자 제거 |
| `latitude` | 위도 (K2 좌표) | decimal | ★ | WGS84; Foodservice는 SITE_Y |
| `longitude` | 경도 (K2 좌표) | decimal | ★ | WGS84; Foodservice는 SITE_X |
| `coordinate_status` | 좌표 품질 상태 | string | ☆ 설계안 | valid / missing / out_of_range |
| `address` | 도로명주소 (K3) | string | ★ | 원본 그대로 보존 |
| `normalized_address` | 정규화 주소 | string | ★ | 공백 정규화 |
| `area_code` | 광역시도 코드 (K1) | string | ★ | TourAPI/Accessibility만; Foodservice/Pet 없음 |
| `sigungu_code` | 시군구 코드 (K1) | string | ★ | area_code와 함께 사용 |
| `source_category` | 원천 분류 | string | ★ | cat1-cat3 / lclsSystm1-3 / INDUTY_NM |
| `normalized_category` | 정규화 분류 | string | ★ | food / accommodation 등 8개 값 |
| `created_time` | 원천 등록 일시 (K4) | string | ★ | YYYYMMDDHHmmss 또는 YYYYMMDD |
| `modified_time` | 원천 수정 일시 (K4) | string | ★ | YYYYMMDDHHmmss |
| `retrieved_at` | 수집 일자 (K4) | string | ★ | YYYY-MM-DD |
| `match_method` | 매칭 방법 | string | ★ | contentid_exact / name_exact+distance / name_sim+distance |
| `confidence` | 매칭 신뢰도 (0-100) | int | ★ | place_match_candidates.csv |
| `match_status` | 매칭 상태 | string | ★ | CONFIRMED / HIGH_CONFIDENCE / REVIEW / NO_MATCH / AMBIGUOUS |
| `provenance` | 원천 추적 정보 | string | ★ | dataset_id + source_record_id |

---

## 4종 원천 컬럼 매핑 요약

| 통합 컬럼 | TourAPI | Accessibility | Foodservice | Pet |
|---------|---------|--------------|------------|-----|
| source_record_id | source_id | source_id | BSN_LCNS_LEDG_NO | contentid |
| source_content_id | source_id | source_id | — | contentid |
| name | name | name | BSSH_NM | name |
| latitude | latitude | latitude | SITE_Y | latitude |
| longitude | longitude | longitude | SITE_X | longitude |
| address | address | address | LOCP_ADDR | address |
| area_code | area_code | area_code | **없음** | **없음** |
| sigungu_code | sigungu_code | sigungu_code | **없음** | **없음** |
| source_category | cat1~cat3 | cat1~cat3 + lclsSystm1-3 | INDUTY_NM | normalized_category |
| created_time | created_time | created_time | PRMS_DT | — |
| modified_time | modified_time | modified_time | LAST_UPDT_DTM | — |

---

근거 원본: `data/metadata/datasets.csv`  
근거 audit: `docs/data_audit/03_linking_key_audit.csv`  
근거 코드: `scripts/audit/generate_candidates.py`
