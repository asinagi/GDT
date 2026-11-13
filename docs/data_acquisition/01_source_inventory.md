# 01 데이터 원천 인벤토리 (Source Inventory)

작성일: 2026-10-12  
프로젝트: D:\JDT — 군산시 당일여행 추천

---

## 분류 기준

- **A. 전국 원본** — 필터 없는 전국 전체 원본 데이터
- **B. 군산 필터본** — 전국 원본에서 군산시 조건으로 필터링한 파생본
- **C. API 응답 일부** — 전국 수집 미완료, 일부만 수집
- **D. 정규화 결과** — 컬럼 정리/타입 변환 등 처리된 결과물
- **E. 메타데이터만** — 실제 데이터 없음, 메타데이터 파일만 존재

---

## 1. TourAPI (한국관광공사 관광정보)

| 항목 | 내용 |
|---|---|
| 제공기관 | 한국관광공사 |
| 서비스명 | KorService2 |
| 수집 endpoint | areaBasedList2 |
| 수집 방식 | REST API (JSON) |
| 수집 범위 | 전국 전체 (areaCode 필터 없음) |

### 현재 보유 파일

| 파일 | 분류 | 행수 | 컬럼수 | 비고 |
|---|---|---:|---:|---|
| `data/raw/tourapi/tourapi_all.json` | **A. 전국 원본** | 49,613 | 25 | JSON authoritative raw |
| `data/raw/tourapi/tourapi_all_page_001~050.json` | **A. 전국 원본** | — | — | 페이지별 원본, 50파일 |
| `data/raw/tourapi/tourapi_gunsan_all.json` | **B. 군산 필터본** | 115 | — | 이전 군산 전용 수집 |
| `data/raw/tourapi/tourapi_gunsan_page_001~002.json` | **B. 군산 필터본** | — | — | 군산 페이지 원본 |
| `data/normalized/tourapi_normalized.csv` | **D. 정규화 결과** | 49,613 | — | 전국 정규화본 |
| `data/filtered/gunsan/tourapi_gunsan.csv` | **B. 군산 필터본** | 115 | — | 서비스 계층 필터 결과 |

**판정: ✅ 전국 원본 확보 완료**

---

## 2. 무장애 관광정보 (한국관광공사 KorWithService2)

| 항목 | 내용 |
|---|---|
| 제공기관 | 한국관광공사 |
| 서비스명 | KorWithService2 |
| 수집 endpoint (목록) | areaBasedList2 |
| 수집 endpoint (상세) | detailWithTour2 |
| 수집 방식 | REST API (JSON) |

### 현재 보유 파일

| 파일 | 분류 | 행수/건수 | 컬럼수 | 비고 |
|---|---|---:|---:|---|
| `data/raw/accessibility/accessibility_list.json` | **A. 전국 원본** | 9,629 | 25 | 목록 전국 전체 |
| `data/raw/accessibility/pages/list_page_0001~0010.json` | **A. 전국 원본** | — | — | 페이지별 원본, 10파일 |
| `data/raw/accessibility/details/{contentid}.json` | **C. API 응답 일부** | 1,003 | 29 | 전체 9,629건 중 10.4% |
| `data/raw/accessibility/detail_cache.json` | 보조 | 1,004항목 | — | checkpoint 파일 |
| `data/normalized/accessibility_normalized.csv` | **D. 정규화 결과** | 9,629 | — | 상세 미수집분은 not_collected |
| `data/filtered/gunsan/accessibility_gunsan.csv` | **B. 군산 필터본** | 26 | — | 군산 상세 포함 |

**판정: ✅ 목록 전국 원본 확보 완료 / ⚠️ 상세(detailWithTour2) 10.4% 수집 (군산 26건은 완료)**

---

## 3. 식품접객업 정보

| 항목 | 내용 |
|---|---|
| 제공기관 | 식품의약품안전처 (파일 다운로드) |
| 파일명 | foodservice_raw.csv |
| 수집 방식 | CSV 파일 직접 다운로드 |
| 수집 범위 | 전국 전체 (지역/상태/업종 필터 없음) |

### 현재 보유 파일

| 파일 | 분류 | 행수 | 컬럼수 | 비고 |
|---|---|---:|---:|---|
| `data/raw/foodservice/foodservice_raw.csv` | **A. 전국 원본** | 3,160,064 | 22 | 원본 CP949, 666MB |
| `data/raw/foodservice/foodservice_gunsan_raw.csv` | **B. 군산 필터본** | — | — | 이전 군산 전용 |
| `data/normalized/foodservice_normalized.csv` | **D. 정규화 결과** | 3,160,064 | — | 946MB |
| `data/filtered/gunsan/foodservice_gunsan.csv` | **B. 군산 필터본** | 18,402 | — | 서비스 계층 필터 결과 |

**주의:** 원본 CSV 첫 번째 컬럼명이 CP949 BOM 으로 인해 `癤풪CNS_NO` 로 표시됨 (실제 컬럼명: `CNS_NO`). 원본 파일 자체의 인코딩 특성이므로 원본 그대로 보존.

**판정: ✅ 전국 원본 확보 완료**

---

## 4. 반려동물 동반 관광정보 (detailPetTour2)

| 항목 | 내용 |
|---|---|
| 제공기관 | 한국관광공사 |
| 서비스명 | KorService2 |
| 수집 endpoint | detailPetTour2 |
| 수집 방식 | REST API (JSON), contentid별 호출 |
| API 구조 | 목록 API 없음 → TourAPI contentid → 상세 호출 구조 |

### 현재 보유 파일

| 파일 | 분류 | 행수/건수 | 컬럼수 | 비고 |
|---|---|---:|---:|---|
| `data/raw/tourapi/pet/pet_tour_gunsan_raw.json` | **B. 군산 필터본** | 115 요청, 4 AVAILABLE | 9 | 군산 전용 |
| `data/normalized/tourapi_gunsan_pet_normalized.json` | **D. 정규화 결과** | 4 | — | 군산 AVAILABLE만 |

**판정: ❌ 전국 원본 미확보 — 군산 데이터만 존재**

전국 수집 전략 및 제한사항은 `02_nationwide_acquisition_report.md` 참조.
