# 01 데이터셋 목록 (Dataset Inventory)

**프로젝트**: JDT — 군산시 당일여행 추천 시스템  
**작성일**: 2026-10-12  
**브랜치**: data-audit-prep  
**감사 범위**: 전국 정규화 데이터 4종 + 군산 필터링 결과

---

## 1. 데이터셋 요약표

| 항목 | DS-TOURAPI | DS-ACCESSIBILITY | DS-FOODSERVICE | DS-PET |
|------|-----------|-----------------|----------------|--------|
| **Dataset ID** | TOURAPI-KR-20261006 | ACCESSIBILITY-KR-20261007 | FOODSERVICE-KR-20261006 | TOURAPI-GUNSAN-PET-20261006 |
| **제공기관** | 한국관광공사 | 한국관광공사 | 식품의약품안전처 | 한국관광공사 |
| **API/서비스** | KorService2/areaBasedList2 | KorWithService2/areaBasedList2 + detailWithTour2 | 식품안전나라 I1200 | KorService2/detailPetTour2 |
| **수집일** | 2026-10-06 | 2026-10-07 | 2026-10-06 | 2026-10-06 |
| **범위** | 전국 | 전국 | 전국 | 군산시 115건 |
| **수집 상태** | 완료 | 목록 완료; 상세 IN_PROGRESS | 완료 | 완료 |

---

## 2. 파일별 상세

### DS-TOURAPI (한국관광공사 TourAPI 전국 관광정보)

| 항목 | 값 |
|------|----|
| Dataset ID | TOURAPI-KR-20261006 |
| 정규화 파일 | `data/normalized/tourapi_normalized.csv` |
| 군산 필터 파일 | `data/filtered/gunsan/tourapi_gunsan.csv` |
| 형식 | CSV (UTF-8-SIG) |
| 전국 행 수 | **49,613** |
| 군산시 행 수 | **115** (area_code=37, sigungu_code=2) |
| 컬럼 수 | 25 |
| 범위 | 전국 (지역 필터 없음) |
| 수집 상태 | 완료 |
| SHA-256 (normalized) | `e7245f108fccd5ff962218cdfb9dc39e309e17421a416259aaf3cd792fef33dc` |
| SHA-256 (gunsan raw — `data/raw/tourapi/tourapi_gunsan_all.json`) | `e650b7448a440d2cb4fd6f1e473940ce89d870ad88fd4c312e01125202e31495` |
| 고유 식별자 | `source_id` (= TourAPI `contentid`) |
| 중복 source_id | 0 |

### DS-ACCESSIBILITY (한국관광공사 무장애여행정보)

| 항목 | 값 |
|------|----|
| Dataset ID | ACCESSIBILITY-KR-20261007 |
| 정규화 파일 | `data/normalized/accessibility_normalized.csv` |
| 군산 필터 파일 | `data/filtered/gunsan/accessibility_gunsan.csv` |
| 형식 | CSV (UTF-8-SIG) |
| 전국 행 수 | **9,629** |
| 군산시 행 수 | **26** |
| 컬럼 수 | 85 (기본 19 + 무장애 acc_* 66) |
| 범위 | 전국 (지역 필터 없음) |
| 수집 상태 | 목록 완료; 상세(detailWithTour2) IN_PROGRESS (전국: 979/9,629 수집 완료, 8,649 미수집; 군산: fetched=2건, not_collected=24건) |
| SHA-256 (normalized) | `26011ab979b91f8c468db252d67623a0edd58b78a7ed313415580f50c14bd0b6` |
| SHA-256 (gunsan filtered) | `ebeeb7feac9125a0a09f43c50a77287d2a5631d2334153a541e3a076d79da883` |
| 고유 식별자 | `source_id` (= TourAPI `contentid`) |
| 중복 source_id | 0 |
| **중요**: contentid 100% TourAPI 포함 | 전국 9,629건 전체가 TourAPI 49,613건 내에 포함됨 (완전 부분집합) |

### DS-FOODSERVICE (식품의약품안전처 식품접객업정보)

| 항목 | 값 |
|------|----|
| Dataset ID | FOODSERVICE-KR-20261006 |
| 원시 파일 (군산) | `data/raw/foodservice/foodservice_gunsan_raw.csv` |
| 정규화 파일 (군산) | `data/normalized/foodservice_gunsan_normalized.csv` |
| 형식 | CSV (UTF-8-SIG) |
| 원시 행 수 (군산 전체) | **18,404** (폐업 포함) |
| 정규화 행 수 (군산 활성) | **5,975** (폐업일 없는 영업 중 업소만) |
| 전국 행 수 | **3,160,064** (metadata 기준) |
| 컬럼 수 (원시) | 22 |
| 컬럼 수 (정규화) | 21 |
| 범위 | 전국 수집; 군산 추출 제공 |
| 수집 상태 | 완료 |
| SHA-256 (gunsan raw) | `64009f51ca52006e2fd1912c02d2561e89f5895b7a861ec03b5c2334c784a017` |
| SHA-256 (gunsan normalized) | `8ec2abcf599d05fd82432280dc241ae7c573a8a09c2613d8301815fb933302f2` |
| 고유 식별자 | `source_id` (= 원본 `BSN_LCNS_LEDG_NO`) |
| 중복 source_id | 0 |

> **주의**: 원시 파일 18,404행에는 폐업 업소 포함. 정규화 후 군산시 영업 중(일반음식점, 휴게음식점, 제과점) = 5,975건.

### DS-PET (TourAPI 반려동물 동반여행정보)

| 항목 | 값 |
|------|----|
| Dataset ID | TOURAPI-GUNSAN-PET-20261006 |
| 원시 파일 | `data/raw/tourapi/pet/pet_tour_gunsan_raw.json` |
| 정규화 파일 | `data/normalized/tourapi_gunsan_pet_normalized.json` |
| 형식 | JSON (UTF-8) |
| 행 수 | **115** (군산시 TourAPI 115건 전체에 대해 조회) |
| 컬럼 수 | 28 |
| 범위 | 군산시 (TourAPI 군산시 115건 기반) |
| 수집 상태 | 완료 |
| pet_data_status=AVAILABLE | 4건 (반려동물 정보 실제 등록) |
| pet_data_status=NO_DATA | 111건 (미등록, 불가라는 의미 아님) |
| SHA-256 (normalized) | `274166ed9061b3b8c32b5388c5f07a4b3d80ffb1acfba6c0f7194a2578d3b95e` |
| SHA-256 (raw) | `3addd07f703823634929d4ba88b2c034020b0ad027a181e5b7e55eeb17a24325` |
| 고유 식별자 | `contentid` (= TourAPI source_id) |
| 중복 contentid | 0 |
| **중요**: contentid 100% TourAPI 포함 | 115건 전체가 DS-TOURAPI 군산 115건과 일치 |

---

## 3. 연결 관계 요약

```
DS-TOURAPI (전국 49,613 / 군산 115)
    ├── DS-ACCESSIBILITY ← contentid 100% 포함 (9,629건 전국 / 26건 군산)
    │                       무장애 상세 IN_PROGRESS: 979/9,629 수집
    ├── DS-PET ← contentid 100% 일치 (군산 115건)
    └── DS-FOODSERVICE ← contentid 직접 연결 없음
                          name+좌표 기반 매칭 필요
                          군산 활성업소 5,975건
                          기존 매칭 결과: HIGH_CONFIDENCE 38건, REVIEW 6건
```

---

## 4. 전국 수집 현황

| 데이터셋 | 전국 수집 상태 | 재수집 필요 여부 |
|---------|------------|--------------|
| TourAPI | 완료 (49,613건) | 없음 |
| Accessibility 목록 | 완료 (9,629건) | 없음 |
| Accessibility 상세 | **IN_PROGRESS** (979/9,629 = 10.2%) | 재실행 시 checkpoint resume 가능 |
| Foodservice | 완료 (전국 3,160,064건) | 없음 |
| Pet Tour | 완료 (군산 115건) | 전국 확장 시 신규 수집 필요 |
