# 04 Pet Tour 컬럼 명세

**데이터셋 ID**: TOURAPI-GUNSAN-PET-20261006  
**원천**: 한국관광공사 TourAPI (KorService2/detailPetTour2)  
**작성일**: 2026-10-13

---

## 데이터 규모

| 항목 | 값 |
|------|-----|
| 수집 범위 | **군산시만 수집** (전국 미수집) |
| 전국 원본 건수 | 해당 없음 (군산만) |
| 군산 건수 | **115건** (TourAPI 군산 115건 전체 조회) |
| 컬럼 수 | **28** |
| 고유 식별자 | `contentid` (= TourAPI `source_id`) |
| 식별자 중복 | **0건** |
| pet_data_status=AVAILABLE | **4건** (실제 반려동물 정보 등록) |
| pet_data_status=NO_DATA | **111건** (미등록; "불가" 의미 아님) |
| 상세 수집 상태 | 군산 완료; 전국 미수집 |
| 정규화 파일 | `data/normalized/tourapi_gunsan_pet_normalized.json` |

> **핵심**: Pet Tour는 TourAPI 군산 115건을 기준으로 조회한 보완 데이터.  
> `contentid` = TourAPI `source_id`로 115건 100% 직접 연결.  
> Pet 자체에는 `area_code`/`sigungu_code` 없음 → **K1(행정구역코드) 해당 없음**.

---

## 전체 컬럼 명세

| 컬럼명 | 컬럼 의미 | 데이터 타입 | 실제 예시값 | 역할 | 특징/품질 |
|--------|---------|-----------|-----------|------|---------|
| `source` | 원천 식별자 | string | TOUR_API | Provenance | 고정값 |
| `source_id` | TourAPI contentid | string | 2568281 | PK / Source ID | TourAPI와 직접 연결 |
| `contentid` | TourAPI contentid (중복) | string | 2568281 | PK / Source ID | source_id와 동일값 |
| `name` | 원본 장소명 | string | 갈비스토리 | 서비스 속성 | 결측 없음; TourAPI name과 동일 |
| `normalized_name` | 정규화 장소명 | string | 갈비스토리 | MATCH 보조 | 결측 없음 |
| `address` | 주소 | string | 전북특별자치도 군산시 하나운1길 15 | K3 도로명주소 | 결측 없음; TourAPI address와 동일 |
| `normalized_address` | 정규화 주소 | string | 전북특별자치도 군산시 하나운1길 15 | K3 도로명주소 | 결측 없음 |
| `latitude` | 위도 (WGS84) | decimal | 35.9679251522 | K2 좌표 | 결측 없음; TourAPI에서 복사 |
| `longitude` | 경도 (WGS84) | decimal | 126.6982062510 | K2 좌표 | 결측 없음 |
| `normalized_category` | 정규화 분류 | string | food | K5 분류 | 결측 없음; TourAPI와 동일 |
| `pet_data_status` | 반려동물 정보 등록 상태 | string | NO_DATA | — | AVAILABLE(4) / NO_DATA(111) |
| `pet_allowed` | 반려동물 동반 허용 여부 | string/null | (없음) | 서비스 속성 | **96.5% 결측** (NO_DATA 111건) |
| `acmpy_type` | 동반 유형 | string/null | (없음) | 서비스 속성 | 96.5% 결측 |
| `acmpy_psbl_cpam` | 동반 가능 반려동물 | string/null | (없음) | 서비스 속성 | 98.3% 결측 |
| `acmpy_need_mtr` | 동반 시 준비물 | string/null | (없음) | 서비스 속성 | 98.3% 결측 |
| `etc_acmpy_info_raw` | 기타 동반 정보 원문 | string/null | (없음) | 서비스 속성 | 98.3% 결측 |
| `etc_acmpy_info` | 기타 동반 정보 정제 | string/null | (없음) | 서비스 속성 | 98.3% 결측 |
| `rela_poses_fclty` | 관련 편의시설 | string/null | (없음) | 서비스 속성 | **100% 결측** |
| `rela_purc_prdlst` | 구입 가능 용품 | string/null | (없음) | 서비스 속성 | **100% 결측** |
| `rela_rntl_prdlst` | 대여 가능 용품 | string/null | (없음) | 서비스 속성 | **100% 결측** |
| `rela_frnsh_prdlst` | 제공 가능 용품 | string/null | (없음) | 서비스 속성 | **100% 결측** |
| `rela_acdnt_risk_mtr` | 사고 위험 물질 | string/null | (없음) | 서비스 속성 | **100% 결측** |
| `raw_pet_fields` | 원시 API 응답 필드 | JSON/null | (없음) | Provenance | 96.5% 결측 (NO_DATA) |
| `K1_name` | (임시) 정규화 장소명 복사 | string | 갈비스토리 | — | K1(행정구역코드) 아님; 구 임시 컬럼 |
| `K2_address` | (임시) address 복사 | string | 전북특별자치도... | — | 구 임시 컬럼 |
| `K3_latitude` | (임시) latitude 복사 | decimal | 35.9679... | — | 구 임시 컬럼 |
| `K4_longitude` | (임시) longitude 복사 | decimal | 126.698... | — | 구 임시 컬럼 |
| `K5_category` | (임시) normalized_category 복사 | string | food | — | 구 임시 컬럼 |

> ⚠️ Pet은 `area_code`/`sigungu_code` 없음 → **K1(행정구역코드) 없음**.  
> K1_name은 이름 컬럼이므로 K1 해당 없음. 구 임시 컬럼임.

---

## 주요 품질 특징

| 항목 | 군산 (115건) |
|------|------------|
| 결측 (좌표) | 0% |
| 결측 (주소) | 0% |
| 결측 (pet_allowed) | **96.5%** |
| 결측 (rela_* 5개) | **100%** |
| AVAILABLE (실제 데이터) | 4건 (3.5%) |
| NO_DATA (미등록) | 111건 (96.5%) |
| K1 컬럼 | **없음** |

- **NO_DATA 해석**: "동반 불가" 의미 아님. 사업자가 정보를 등록하지 않은 상태. 실제 가능 여부 확인 불가.
- **좌표/주소**: TourAPI에서 복사한 값 — TourAPI 품질과 동일.
- **분류 체계**: TourAPI normalized_category와 동일 체계.
- **전국 미수집**: 군산 115건만 수집. 전국 확장 시 TourAPI 전국 49,613건 기준 재수집 필요.

---

## 다른 데이터와 연결할 때 중요한 컬럼

| 우선순위 | 컬럼 | 활용 |
|---------|------|------|
| 1 | `contentid` / `source_id` | TourAPI와 직접 연결 (100% 일치) |
| 2 | `pet_data_status` | 반려동물 정보 등록 여부 필터 |
| 3 | `pet_allowed` | 실제 동반 허용 여부 (AVAILABLE 4건만 유효) |

---

근거 원본: `data/normalized/tourapi_gunsan_pet_normalized.json`  
근거 audit: `docs/data_audit/_inspection/pet_tour_gunsan.json`  
근거 코드: `scripts/tourapi/06_collect_pet_tour.py`
