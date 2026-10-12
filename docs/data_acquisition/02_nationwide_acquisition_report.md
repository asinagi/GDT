# 02 전국 원본 확보 보고서 (Nationwide Acquisition Report)

작성일: 2026-10-12  
프로젝트: D:\JDT — 군산시 당일여행 추천

---

## 요약

| 원천 | 전국 확보 | 행수 | 컬럼수 | 페이지/파일 | 비고 |
|---|---|---:|---:|---:|---|
| TourAPI | ✅ 완료 | 49,613 | 25 | 50페이지 | 2026-10-06 수집 |
| 무장애 관광정보 (목록) | ✅ 완료 | 9,629 | 25 | 10페이지 | 2026-10-06 수집 |
| 무장애 관광정보 (상세) | ⚠️ 부분 | 1,003 / 9,629 | 29 | 개별 JSON | 군산 26건 완료, 나머지 8,626건 미수집 |
| 식품접객업 | ✅ 완료 | 3,160,064 | 22 | 단일 파일 | 2026-10-06 수집, 666MB |
| 반려동물 동반 (Pet) | ❌ 미확보 | 4 (군산) | 9 | — | 전국 수집 스크립트 신규 작성 |

---

## 1. TourAPI

### 수집 방법
- Endpoint: `areaBasedList2`, `numOfRows=1000`
- areaCode/sigunguCode 파라미터 없음 (전국)
- 총 50페이지 × 1,000 = 마지막 페이지 613건 = 49,613건

### 검증 결과
- 파일 존재: ✅
- 0 byte 아님: ✅ (41.68MB)
- 행수 일치: ✅ (49,613건)
- 전국 areacode 종류: 18개 (1~40, 빈값 포함)
- 군산 재현: ✅ areacode=37 AND sigungucode=2 → 115건 (이전 군산 수집과 동일)
- SHA-256(앞 16자): `9407a2150f89cec5`
- 저장 경로: `data/raw/tourapi/tourapi_all.json` + `tourapi_all_page_001~050.json`

### 페이지 파일 보존 현황
50개 페이지 원본 JSON 모두 존재.

---

## 2. 무장애 관광정보 (KorWithService2)

### 수집 방법 — 목록 (Phase 1)
- Endpoint: `areaBasedList2`, `numOfRows=1000`
- 총 10페이지 × 1,000 = 마지막 페이지 629건 = 9,629건

### 수집 방법 — 상세 (Phase 2)
- Endpoint: `detailWithTour2`, contentid별 1건씩 호출
- 개발 계정 쿼터: 1,000회/일 → 실행당 980건
- 현재 수집: 1,003건 (군산 26건 포함)
  - 군산시(areacode=37, sigungucode=2): 26건 완료
  - 군산 외 기타: 977건 수집
  - 미수집: 8,626건

### 향후 전국 상세 수집 계획
- 전국 9,629건 완료를 위해 약 9일 추가 필요 (`py scripts/accessibility/01_collect_accessibility.py` 매일 실행)
- 단, 이번 과제에서 군산 서비스에는 군산 26건으로 충분
- 전국 상세가 필요하면 스크립트에서 군산시 필터(`GUNSAN_AREA`, `GUNSAN_SIGUNGU`) 제거 후 재실행

### 검증 결과
- 목록 파일 존재: ✅ (8.07MB)
- 목록 행수 일치: ✅ (9,629건)
- 전국 areacode 종류: 18개
- 군산(37/2): 26건
- SHA-256(앞 16자): `ff00424287bf7dc4`
- 저장 경로: `data/raw/accessibility/accessibility_list.json` + `pages/list_page_0001~0010.json`

---

## 3. 식품접객업

### 수집 방법
- 공공데이터포털 파일 다운로드 (CSV)
- 전국 전체 원본 파일 직접 저장
- 지역/상태/업종 필터 없음

### 검증 결과
- 파일 존재: ✅
- 0 byte 아님: ✅ (666.87MB)
- 행수: 3,160,064건 (헤더 제외)
- 컬럼수: 22개
- 인코딩: CP949 (한국 표준, 원본 특성)
- 첫 컬럼 BOM 이슈: 첫 컬럼명이 `癤풪CNS_NO`로 표시 (실제: `CNS_NO`). 원본 그대로 보존.
- SHA-256(앞 16자): `e9d9cdc4273f8a7e`
- 저장 경로: `data/raw/foodservice/foodservice_raw.csv`

### 페이지 파일 보존
단일 CSV 파일 다운로드 방식이므로 별도 페이지 파일 없음. 원본 단일 파일을 authoritative raw로 취급.

---

## 4. 반려동물 동반 관광정보 (detailPetTour2)

### API 구조 분석
`detailPetTour2`는 **목록 API가 아닌 상세 API**다.
- 반려동물 동반 가능 장소의 contentid를 별도로 얻는 목록 API가 KorService2에 없음
- 전략: 전국 TourAPI contentid(49,613건) 전체에 `detailPetTour2` 호출 → AVAILABLE인 것 추출

### 예상 수집 규모
- 전체 호출 수: 49,613건
- 개발 계정 쿼터: 1,000회/일 (실행당 980건)
- 완료까지 소요: 약 51일 (49,613 / 980)
- 군산 115건 기준 AVAILABLE 비율: 4 / 115 = 3.5%
- 전국 예상 AVAILABLE: 49,613 × 3.5% ≈ 1,700~2,000건 (추정치)

### 현재 상태
- 군산 115건만 수집 완료 (4건 AVAILABLE, 111건 NO_DATA)
- 전국 수집 스크립트: `scripts/acquisition/collect_pet_nationwide.py` 신규 작성 완료
  - checkpoint/resume 지원 (`data/raw/tourapi/pet/nationwide/pet_cache.json`)
  - AVAILABLE인 항목은 `data/raw/tourapi/pet/nationwide/{contentid}.json` 저장

### 수집 시작 방법
```
py scripts/acquisition/collect_pet_nationwide.py
```
매일 1회 실행. 완료까지 약 51일.

### 제약사항
- 전국 수집이 현실적으로 장기간 소요됨
- 군산 서비스 목적에는 현재 군산 4건으로 서비스 가능
- 전국 데이터가 필요한 경우 매일 실행 필요
