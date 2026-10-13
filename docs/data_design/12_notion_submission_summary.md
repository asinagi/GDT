# 실습 — JDT 데이터 통합 및 연결키 검수

**프로젝트**: JDT (군산시 당일여행 추천 시스템)  
**작성일**: 2026-10-13  
**원천 수**: 4종 | **군산 서비스 대상 레코드**: 6,231건

---

## 1. 데이터 규모

| 데이터셋 | 제공 기관 | 전국 원본 | 군산 | 컬럼 수 | 고유 식별자 |
|---------|---------|---------|------|---------|-----------|
| **TourAPI** | 한국관광공사 | 49,613건 | 115건 | 25 | `source_id` (=contentid) |
| **Accessibility** | 한국관광공사 | 9,629건 | 26건 | 85 | `source_id` (=contentid) |
| **Foodservice** | 식품의약품안전처 | 3,160,064건 | 5,975건 (활성) | 22/21 | `BSN_LCNS_LEDG_NO` |
| **Pet Tour** | 한국관광공사 | 군산만 수집 | 115건 | 28 | `contentid` |

> 군산 서비스 대상: TourAPI 115 + Accessibility 26 + Foodservice 5,975 + Pet 115 = **6,231건**

---

## 2. TourAPI 컬럼 명세

**파일**: `data/normalized/tourapi_normalized.csv` (전국 49,613행, 25컬럼)

| 컬럼명 | 의미 | K역할 |
|--------|------|-------|
| `source_id` | TourAPI contentid | **PK** |
| `area_code` | 광역시도 코드 (군산=37) | K1 행정구역 |
| `sigungu_code` | 시군구 코드 (군산=2) | K1 행정구역 |
| `latitude` | 위도 WGS84 | K2 좌표 |
| `longitude` | 경도 WGS84 | K2 좌표 |
| `address` | 도로명주소 | K3 주소 |
| `created_time` / `modified_time` | 등록·수정 일시 (YYYYMMDDHHmmss) | K4 시간 |
| `normalized_category` | 정규화 분류 (8개 값) | K5 분류 |
| `name` / `normalized_name` | 장소명 / 정규화명 | 서비스 속성 |
| `cat1` ~ `cat3` | TourAPI 계층 분류 코드 | K5 분류 (보조) |
| `first_image` | 대표 이미지 URL | 서비스 속성 |

> `K1_name`, `K2_address`, `K3_latitude`, `K4_longitude`, `K5_category` — 구 임시 컬럼 (수업 K번호와 다름)

---

## 3. Accessibility 컬럼 명세

**파일**: `data/normalized/accessibility_normalized.csv` (전국 9,629행, 85컬럼)  
**군산**: `data/filtered/gunsan/accessibility_gunsan.csv` (26건, 무장애 상세 **26/26 완료**)

| 컬럼명 | 의미 | K역할 |
|--------|------|-------|
| `source_id` | TourAPI contentid (동일) | **PK** / TourAPI 직접 연결 |
| `area_code` / `sigungu_code` | 행정구역 코드 (전국 0% 결측) | K1 행정구역 |
| `latitude` / `longitude` | 좌표 WGS84 | K2 좌표 |
| `address` | 도로명주소 | K3 주소 |
| `created_time` / `modified_time` | 등록·수정 일시 | K4 시간 |
| `normalized_category` | 정규화 분류 (7개 값) | K5 분류 |
| `lclsSystm1`~`3` | KorWithService2 자체 분류 | K5 분류 (보조, 별도 체계) |
| `detail_status` | 무장애 상세 수집 상태 | — |
| `acc_*_raw` (28개) | 무장애 항목 원문 | 서비스 속성 |
| `acc_*_available` (28개) | 무장애 항목 유무 (True/False/None) | 서비스 속성 |

---

## 4. Foodservice 컬럼 명세

**파일**: `data/raw/foodservice/foodservice_gunsan_raw.csv` (군산 18,404행 원시, 22컬럼)  
**정규화**: `data/normalized/foodservice_gunsan_normalized.csv` (활성 5,975건, 21컬럼)

| 컬럼명 | 의미 | K역할 |
|--------|------|-------|
| `BSN_LCNS_LEDG_NO` / `source_id` | 식품접객업 고유번호 | **PK** (TourAPI와 다른 체계) |
| `SITE_Y` / `latitude` | 위도 (WGS84 범위 호환, 공식 CRS 미확인) | K2 좌표 |
| `SITE_X` / `longitude` | 경도 (WGS84 범위 호환) | K2 좌표 |
| `LOCP_ADDR` / `address` | 소재지 주소 (품질 불균일) | K3 주소 |
| `PRMS_DT` / `license_date` | 허가일 (YYYYMMDD) | K4 시간 |
| `INDUTY_NM` / `business_type` | 업종 (일반음식점/휴게음식점/제과점) | K5 분류 |
| `BSSH_NM` / `name` | 업소명 | 서비스 속성 |
| **K1 없음** | area_code/sigungu_code 부재 | K1 해당 없음 |

> 주요 결측: TELNO 100% / PRSDNT_NM 100% / PET_OUTIN_YN 97.2%

---

## 5. Pet Tour 컬럼 명세

**파일**: `data/normalized/tourapi_gunsan_pet_normalized.json` (군산 115건, 28컬럼)

| 컬럼명 | 의미 | K역할 |
|--------|------|-------|
| `contentid` / `source_id` | TourAPI contentid (동일) | **PK** / TourAPI 직접 연결 |
| `latitude` / `longitude` | 좌표 (TourAPI에서 복사) | K2 좌표 |
| `address` | 주소 (TourAPI에서 복사) | K3 주소 |
| `normalized_category` | 정규화 분류 | K5 분류 |
| `pet_data_status` | AVAILABLE(4) / NO_DATA(111) | 서비스 속성 |
| `pet_allowed` | 동반 허용 여부 (96.5% 결측) | 서비스 속성 |
| `acmpy_type` ~ `etc_acmpy_info` | 동반 상세 정보 | 서비스 속성 |
| **K1 없음** | area_code/sigungu_code 부재 | K1 해당 없음 |

---

## 6. 4종 통합 데이터 컬럼명세

### 데이터셋 카탈로그 (`data/metadata/datasets.csv`)

11컬럼 고정: `dataset_id`, `title`, `provider`, `portal_url`, `api_or_file`, `license`, `retrieved_at`, `row_count`, `key_columns`, `linking_keys`, `notes`

### K1~K5 컬럼 비교

| 연결키 | TourAPI | Accessibility | Foodservice | Pet |
|--------|---------|--------------|------------|-----|
| K1 행정구역 | `area_code`+`sigungu_code` | `area_code`+`sigungu_code` | **없음** | **없음** |
| K2 좌표 | `latitude`, `longitude` | `latitude`, `longitude` | `SITE_Y`, `SITE_X` | `latitude`, `longitude` |
| K3 주소 | `address` | `address` | `LOCP_ADDR` | `address` |
| K4 시간 | `created_time`, `modified_time` | `created_time`, `modified_time` | `PRMS_DT`, `LAST_UPDT_DTM` | — |
| K5 분류 | `normalized_category` | `normalized_category` | `INDUTY_NM` | `normalized_category` |

---

## 7. 통합 목적과 기본 원칙

**목적**: 군산 방문객에게 관광지·맛집·무장애시설·반려동물 동반 가능 여부를 통합 제공.

**핵심 연결 구조**:
```
TourAPI ←→ Accessibility  (contentid exact, 100% 일치)
TourAPI ←→ Pet            (contentid exact, 100% 일치)
TourAPI ←→ Foodservice    (이름+좌표 heuristic — 다른 식별자 체계)
```

**기본 원칙**:
- Raw 원본 보존 / Source ID 유지 / Provenance 기록
- 이름만으로 병합 금지 / 주소만으로 병합 금지 / 좌표만으로 병합 금지
- 불확실한 후보 → REVIEW 유지 (자동 승격 금지)
- 서로 다른 분류 체계 동일 취급 금지
- 전국 / 군산 scope 항상 구분

---

## 8. 식별자와 PK 통합 규칙

| 데이터셋 | 원천 식별자 | 통합 연결 방법 |
|---------|-----------|-------------|
| TourAPI | `source_id` (contentid) | Accessibility/Pet와 exact match |
| Accessibility | `source_id` (=TourAPI contentid) | TourAPI와 100% 직접 연결 |
| Foodservice | `BSN_LCNS_LEDG_NO` | TourAPI와 이름+좌표 heuristic |
| Pet Tour | `contentid` (=TourAPI source_id) | TourAPI와 100% 직접 연결 |

---

## 9. K1~K5 연결키별 통합 방법

| 연결키 | 활용 |
|--------|------|
| K1 | 군산 필터링(37+2); Foodservice/Pet은 K1 없으므로 직접 필터 불가 |
| K2 | 좌표 거리(m) 계산 → Foodservice 매칭 보조; Foodservice CRS 추정 주의 |
| K3 | 주소 유사도 매칭 (보조); Foodservice 품질 불균일 주의 |
| K4 | 시간 정보는 freshness 판단용; Foodservice `LAST_UPDT_DTM` 일괄값 주의 |
| K5 | 분류 체계 상이 — 직접 매핑 불가; normalized_category 중심 |

---

## 10. 통합 테이블 구성

| 테이블 | 역할 | 현황 |
|--------|------|------|
| `datasets` | 데이터셋 카탈로그 | `data/metadata/datasets.csv` (구현) |
| `source_records` | 정규화 원천 레코드 | `data/normalized/*.csv,*.json` (구현) |
| `places` | 통합 장소 Master | **설계안** (미구현) |
| `place_source_links` | 장소-원천 연결 | `data/mapped/*.csv` (부분 구현) |
| `place_match_candidates` | Entity Resolution 후보 | `docs/data_audit/place_match_candidates.csv` (192건 구현) |

---

## 11. 통합 처리 흐름

```
Raw 수집 → 원본 보존 → Dataset Inventory → 컬럼/결측 검사
→ K1~K5 검사 → 군산 subset 생성 → 정규화
→ contentid exact match (CONFIRMED 141건)
→ Foodservice heuristic match (HIGH_CONFIDENCE 40 / REVIEW 6 / ...)
→ place_match_candidates.csv (192건)
→ [설계안] Place Master → Knowledge Graph
```

---

## 12. 실제 연결 결과

| 상태 | 건수 | 방법 | 데이터셋 쌍 |
|------|------|------|-----------|
| **CONFIRMED** | **141** | contentid 직접 일치 | TourAPI ↔ Accessibility (26) + TourAPI ↔ Pet (115) |
| **HIGH_CONFIDENCE** | **40** | 이름+좌표 heuristic | TourAPI ↔ Foodservice |
| **REVIEW** | **6** | 이름 유사 + 거리 조건 부분 충족 | TourAPI ↔ Foodservice |
| **NO_MATCH** | **4** | 기준 미충족 | TourAPI ↔ Foodservice |
| **AMBIGUOUS** | **1** | 복수 후보 | TourAPI ↔ Foodservice |
| **합계** | **192** | | |

> HIGH_CONFIDENCE = heuristic 결과, source ID 일치 아님 — 수동 검증 권장

---

## 13. 데이터 품질이 결과에 미치는 영향

| 위험 | 실제 결과 | 영향 | 대응 |
|------|---------|------|------|
| TourAPI area_code 전국 62.5% 결측 | 군산 0% 결측 | 군산 서비스는 영향 없음 | 전국 확장 시 결측 처리 기준 필요 |
| Accessibility 전국 상세 89.6% 미수집 | 군산 **100% 완료** | 군산 무장애 필터 즉시 가능 | 전국 서비스 시 추가 수집 필요 |
| Foodservice 전화번호 100% 결측 | 전체 없음 | 연락처 제공 불가 | 외부 보완 필요 |
| Foodservice PET_OUTIN_YN 97.2% 결측 | 사실상 불가 | 반려동물 허용 필터 불가 | Pet Tour 4건으로 보완 |
| Foodservice CRS 미확정 | WGS84 범위 호환 확인 | 거리 계산 오류 가능 | 가정 사용 + 이상치 모니터링 |
| HIGH_CONFIDENCE 수동 미검증 | 40건 heuristic | 오연결 위험 | 서비스 전 검토 권장 |
| Pet NO_DATA 111건 (96.5%) | 정보 미등록 | "불가"로 오해 위험 | "미확인" 표시 필요 |

---

## 14. 다음 단계

| 우선순위 | 작업 |
|---------|------|
| 높음 | Accessibility 전국 무장애 상세 수집 (현재 10.4% → 완료 목표) |
| 높음 | HIGH_CONFIDENCE 40건 + REVIEW 6건 수동 검토 |
| 중간 | Place Master (`place_id`) 생성 및 통합 레코드 구성 |
| 중간 | Pet Tour 전국 수집 확장 |
| 낮음 | Foodservice CRS 공식 확인 |
| 낮음 | 카테고리 크로스 매핑 테이블 작성 |

---

**제출 파일 경로**: `docs/data_design/12_notion_submission_summary.md`  
**근거 파일**: `docs/data_audit/`, `data/metadata/datasets.csv`, `docs/data_audit/place_match_candidates.csv`
