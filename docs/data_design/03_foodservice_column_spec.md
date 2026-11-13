# 03 Foodservice 컬럼 명세

**데이터셋 ID**: FOODSERVICE-KR-20261006  
**원천**: 식품의약품안전처 식품접객업정보 (I1200)  
**작성일**: 2026-10-13

---

## 데이터 규모

| 항목 | 값 |
|------|-----|
| 수집 범위 | 전국 수집 → 군산 추출 |
| 전국 원본 건수 | **3,160,064건** |
| 군산 원시 건수 | **18,404건** (폐업 포함) |
| 군산 활성 건수 | **5,975건** (영업 중만) |
| 컬럼 수 (원시) | **22** |
| 컬럼 수 (정규화) | **21** |
| 고유 식별자 | `BSN_LCNS_LEDG_NO` (원시) / `source_id` (정규화) |
| 식별자 중복 | **0건** |
| 상세 수집 상태 | 해당 없음 (파일 기반 수집) |
| 원시 파일 | `data/raw/foodservice/foodservice_gunsan_raw.csv` |
| 정규화 파일 | `data/normalized/foodservice_gunsan_normalized.csv` |

> ⚠️ **Foodservice는 TourAPI/Accessibility/Pet과 식별자 체계가 다름.**  
> `BSN_LCNS_LEDG_NO` (사업자등록 식품접객업 관리번호) ≠ TourAPI `contentid`.  
> contentid로 직접 연결 불가 — 이름+좌표 heuristic 매칭 필요.

---

## 전체 컬럼 명세 — 원시 (22개)

| 컬럼명 | 컬럼 의미 | 데이터 타입 | 실제 예시값 | 역할 | 특징/품질 |
|--------|---------|-----------|-----------|------|---------|
| `BSN_LCNS_LEDG_NO` | 사업자등록 식품접객업 관리번호 | string | 1999001002176822 | PK / Source ID | 18,404건 100% 고유 |
| `LCNS_NO` | 허가 번호 | string | 19990484140 | 서비스 속성 | 결측 없음 |
| `BSSH_NM` | 업소명 | string | 갈비스토리 | MATCH 보조 | 결측 없음; fuzzy 매칭에 사용 |
| `PRSDNT_NM` | 대표자명 | string | (없음) | — | **100% 결측** (개인정보) |
| `INDUTY_NM` | 업종 | string | 일반음식점 | K5 분류 | 3개 값: 일반음식점/휴게음식점/제과점영업 |
| `PRMS_DT` | 허가일 | string | 19990329 | K4 시간 | YYYYMMDD 형식 |
| `LOCP_ADDR` | 소재지 주소 | string | 전북특별자치도 군산시 하나운1길 15 | K3 도로명주소 | **품질 불균일** — 일부 시군구명만 기재 |
| `TELNO` | 전화번호 | string | (없음) | 서비스 속성 | **100% 결측** |
| `INSTT_NM` | 담당 기관명 | string | 전북특별자치도 군산시 | 서비스 속성 | 결측 없음 |
| `HG_LV` | 위생 등급 | string | (없음) | 서비스 속성 | **98.2% 결측** (지정 업소만 존재) |
| `ASGN_GIGAN_FROM` | 위생등급 부여 시작일 | string | 20250124 | K4 시간 | 98.2% 결측 |
| `ASGN_GIGAN_TO` | 위생등급 부여 종료일 | string | 20270123 | K4 시간 | 98.2% 결측 |
| `PART_GBN` | 구분 | string | (없음) | — | **100% 결측** |
| `JOIN_YMD` | 가입일 | string | (없음) | K4 시간 | **100% 결측** |
| `APPT_YMD` | 지정일 | string | (없음) | K4 시간 | **100% 결측** |
| `CALC_YMD` | 산정일 | string | (없음) | K4 시간 | **100% 결측** |
| `CLSBIZ_DT` | 폐업일 | string | 20010221 | K4 시간 | 34.5% 결측 (= 65.5% 폐업 업소; 영업 중이면 공란) |
| `SITE_X` | 좌표 X (경도 추정) | decimal | 126.7406141 | K2 좌표 | 0.71% 결측; WGS84 범위 호환 확인; **공식 CRS 미확인** |
| `SITE_Y` | 좌표 Y (위도 추정) | decimal | 35.9693869 | K2 좌표 | 0.71% 결측; SITE_X = 경도 역할, SITE_Y = 위도 역할 |
| `LAST_UPDT_DTM` | 최종 갱신 일시 | datetime | 2024-01-17 20:38:22 | K4 시간 | **모든 행 동일값** (일괄 갱신 시점) |
| `CRET_DTM` | 생성 일시 | datetime | 2015-05-23 02:04:58 | K4 시간 | 결측 없음 |
| `PET_OUTIN_YN` | 반려동물 외출 가능 여부 | string | (없음) | 서비스 속성 | **97.2% 결측**; 존재 시 모두 'N' |

---

## 전체 컬럼 명세 — 정규화 (21개)

| 컬럼명 | 컬럼 의미 | 원시 컬럼 | 역할 |
|--------|---------|---------|------|
| `source` | 원천 식별자 | — | Provenance |
| `source_id` | BSN_LCNS_LEDG_NO 복사 | BSN_LCNS_LEDG_NO | PK / Source ID |
| `license_no` | 허가 번호 | LCNS_NO | 서비스 속성 |
| `name` | 업소명 | BSSH_NM | MATCH 보조 |
| `normalized_name` | 정규화 업소명 | BSSH_NM | MATCH 보조 |
| `address` | 소재지 주소 | LOCP_ADDR | K3 도로명주소 |
| `normalized_address` | 정규화 주소 | LOCP_ADDR | K3 도로명주소 |
| `latitude` | 위도 | SITE_Y | K2 좌표 |
| `longitude` | 경도 | SITE_X | K2 좌표 |
| `business_type` | 업종 원본값 | INDUTY_NM | K5 분류 |
| `normalized_business_type` | 정규화 업종 | INDUTY_NM | K5 분류 |
| `phone` | 전화번호 | TELNO | 서비스 속성 |
| `hygiene_grade` | 위생 등급 | HG_LV | 서비스 속성 |
| `pet_allowed` | 반려동물 허용 | PET_OUTIN_YN | 서비스 속성 |
| `license_date` | 허가일 | PRMS_DT | K4 시간 |
| `last_updated` | 최종 갱신 | LAST_UPDT_DTM | K4 시간 |
| `K1_name` | (임시) 업소명 복사 | BSSH_NM | — (구 임시 컬럼; K1 아님) |
| `K2_address` | (임시) address 복사 | LOCP_ADDR | — (구 임시 컬럼) |
| `K3_latitude` | (임시) latitude 복사 | SITE_Y | — (구 임시 컬럼) |
| `K4_longitude` | (임시) longitude 복사 | SITE_X | — (구 임시 컬럼) |
| `K5_category` | (임시) normalized_business_type 복사 | INDUTY_NM | — (구 임시 컬럼) |

> Foodservice에 K1(행정구역코드) 없음: `area_code`, `sigungu_code` 컬럼 부재.

---

## 주요 품질 특징

| 항목 | 군산 원시 (18,404건) |
|------|-------------------|
| 결측 (PRSDNT_NM) | **100%** |
| 결측 (TELNO) | **100%** |
| 결측 (PET_OUTIN_YN) | **97.2%** |
| 결측 (HG_LV) | **98.2%** |
| 결측 (SITE_X/Y) | 0.71% (131건) |
| 폐업 업소 (CLSBIZ_DT 있음) | **67.5%** (12,429건) |
| 활성 업소 | 32.5% (5,975건) |
| 중복 BSN_LCNS_LEDG_NO | 0건 |

- **SITE_X = 경도, SITE_Y = 위도**: 샘플 값(SITE_X=126.74, SITE_Y=35.97)으로 확인. 수학 X/Y 관례와 일치. TourAPI는 `latitude`/`longitude`으로 명시적 표기.
- **좌표계**: WGS84 범위(33-38°N, 126-130°E)와 호환 확인. **공식 CRS 원천 문서는 미확인** — WGS84로 확정 불가.
- **LAST_UPDT_DTM 동일값**: 2024-01-17 20:38:22 — 일괄 파일 갱신 시점. 개별 업소 수정 일시 아님.
- **분류 체계**: INDUTY_NM (일반음식점/휴게음식점/제과점영업) ≠ TourAPI normalized_category.

---

## 다른 데이터와 연결할 때 중요한 컬럼

| 우선순위 | 컬럼 | 활용 |
|---------|------|------|
| 1 | `normalized_name` | TourAPI name+좌표 heuristic 매칭 |
| 2 | `latitude` + `longitude` | 좌표 기반 거리 계산 (매칭 보조) |
| 3 | `address` / `LOCP_ADDR` | 주소 유사도 매칭 (품질 불균일 주의) |
| 4 | `business_type` | food 카테고리 필터 (TourAPI normalized_category=food와 비교) |

---

근거 원본: `data/raw/foodservice/foodservice_gunsan_raw.csv`  
근거 audit: `docs/data_audit/_inspection/foodservice_gunsan_raw.json`  
근거 코드: `scripts/mapping/01_map_tourapi_foodservice.py`
