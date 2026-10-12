# 02 전국 원본 확보 보고서 (Nationwide Acquisition Report)

작성일: 2026-10-12  
프로젝트: D:\JDT — 군산시 당일여행 추천

> **수집 범위 정책**: 전국 수집 예상 시간 ≤ 24시간이면 전국 확보, 초과하면 군산만 수집.  
> 상세 정책: `docs/data_acquisition/00_collection_scope_policy.md` 참조.

---

## 수집 범위 의사결정 요약

| 데이터셋 | 전국 가능 여부 | 예상 소요시간 | 실제 수집 범위 | 제한 사유 |
|---|---|---|---|---|
| TourAPI 기본 목록 | ✅ 가능 | ~1분 | **전국** | — |
| 무장애 목록 | ✅ 가능 | ~1분 | **전국** | — |
| 무장애 상세 | ❌ 초과 | ~10일 (쿼터) | **군산** (26건) | API 쿼터 1,000/일 |
| 식품접객업 | ✅ 가능 | ~30분 | **전국** | — |
| 반려동물 상세 | ❌ 초과 | ~51일 (쿼터) | **군산** (4건 유효) | API 쿼터 1,000/일 |

---

## 확보 현황

| 원천 | 전국 확보 | 행수 | 컬럼수 | 페이지/파일 | 비고 |
|---|---|---:|---:|---:|---|
| TourAPI | ✅ 완료 | 49,613 | 25 | 50페이지 | 2026-10-06 수집 |
| 무장애 관광정보 (목록) | ✅ 완료 | 9,629 | 25 | 10페이지 | 2026-10-06 수집 |
| 무장애 관광정보 (상세) | scope=Gunsan | 26 / 9,629 | 29 | 개별 JSON | 정책상 군산만 (10일 초과) |
| 식품접객업 | ✅ 완료 | 3,160,064 | 22 | 단일 파일 | 2026-10-06 수집, 666MB |
| 반려동물 동반 (Pet) | scope=Gunsan | 4 (군산 유효) | 9 | — | 정책상 군산만 (51일 초과) |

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

### 수집 범위 판정: 군산만 (정책 적용)
- 전국 9,629건 × detailWithTour2 = 9,629 API 호출
- 개발계정 쿼터 1,000/일 → 약 10일 소요 > **24시간 초과 → 군산만 수집**
- 군산 26건 완료로 JDT MVP 서비스 범위 충족
- 향후 전국 확장: `GUNSAN_AREA/SIGUNGU` 필터 제거 후 매일 실행 (약 10일)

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
- 전국 수집을 위해서는 TourAPI contentid 49,613건 전체에 대해 호출 필요

### 수집 범위 판정: 군산만 (정책 적용)
- 전체 호출 수: 49,613건
- 개발 계정 쿼터: 1,000회/일 → **약 51일 소요** > **24시간 초과 → 전국 수집 제외**
- `scripts/acquisition/collect_pet_nationwide.py` 는 향후 확장용 코드로만 보존, **현재 미실행**

반려동물 상세정보는 장소별 상세 API 호출 구조로 인해
전국 수집 예상시간이 약 51일로 산정되었다.
본 프로젝트의 서비스 범위와 과제 수행 기간을 고려하여
전국 상세 수집에서 제외하고 군산 대상 데이터만 수집하였다.

### 현재 상태 (군산, scope=Gunsan)
- 군산 TourAPI 115건 → detailPetTour2 호출 완료
- 결과: 4건 AVAILABLE, 111건 NO_DATA
- 저장 위치: `data/raw/tourapi/pet/pet_tour_gunsan_raw.json`
- JDT MVP 서비스에는 이 4건을 사용

### 향후 전국 확장 (선택사항)
- 스크립트 준비됨: `scripts/acquisition/collect_pet_nationwide.py`
- checkpoint/resume 지원 → 매일 1회 실행, 약 51일 후 완료
- 전국 예상 AVAILABLE: ~1,700건 (군산 비율 3.5% 기준 추정)
