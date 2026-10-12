# 06 다음 단계 Handoff

작성일: 2026-10-12  
프로젝트: D:\JDT — 군산시 당일여행 추천

---

## 현재 상태 요약

### 바로 사용 가능한 파일

| 파일 | 내용 | 행수 | 비고 |
|---|---|---:|---|
| `data/raw/tourapi/tourapi_all.json` | TourAPI 전국 원본 | 49,613 | JSON, 41.68MB |
| `data/raw/tourapi/tourapi_all_page_001~050.json` | TourAPI 페이지별 원본 | — | 50개 파일 |
| `data/raw/foodservice/foodservice_raw.csv` | 식품접객업 전국 원본 | 3,160,064 | CSV CP949, 667MB |
| `data/raw/accessibility/accessibility_list.json` | 무장애 관광정보 목록 원본 | 9,629 | JSON |
| `data/raw/accessibility/pages/list_page_*.json` | 무장애 목록 페이지별 원본 | — | 10개 파일 |
| `data/raw/accessibility/details/{contentid}.json` | 무장애 상세 원본 | 1,003건 | 개별 JSON |
| `data/raw/tourapi/pet/pet_tour_gunsan_raw.json` | 반려동물 군산 원본 | 115건(4 AVAILABLE) | JSON |
| `data/filtered/gunsan/tourapi_gunsan.csv` | TourAPI 군산 필터본 | 115 | CSV |
| `data/filtered/gunsan/foodservice_gunsan.csv` | 식품접객업 군산 필터본 | 18,402 | CSV |
| `data/filtered/gunsan/accessibility_gunsan.csv` | 무장애 군산 필터본 | 26 | CSV (상세 포함) |

---

## 다음 단계 예정 작업

이번 단계에서 수행하지 않은 작업들:

### 1. 데이터 품질 검사
- 좌표(mapx, mapy) 값 분포 및 이상값 확인
- 주소 결측 비율
- 필수 필드 결측 현황
- 인코딩 일관성

### 2. datasets.csv 카탈로그 (11열)
- `docs/datasets.csv` 현재 존재하나 완성 필요
- 각 데이터셋의 공식 메타데이터 기재

### 3. K1~K5 연결키 판정
다음 컬럼들이 연결키 후보로 관찰됨 (이번 단계에서는 판정 안 함):

| K | 후보 컬럼 | 원천 | 비고 |
|---|---|---|---|
| K1 | `title` (TourAPI), `BSSH_NM` (식품) | 전체 | 이름 기반 |
| K2 | `addr1` (TourAPI), `LOCP_ADDR` (식품) | 전체 | 주소 기반 |
| K3 | `mapy` (TourAPI/무장애) | TourAPI, 무장애 | 위도 |
| K4 | `mapx` (TourAPI/무장애) | TourAPI, 무장애 | 경도 |
| K5 | `cat1/2/3`, `lclsSystm1~3` (TourAPI) | TourAPI, 무장애 | 분류 체계 |

- 식품접객업의 좌표: `SITE_X`, `SITE_Y` (좌표계 확인 필요 — WGS84인지 확인)
- TourAPI ↔ 무장애 관광정보: `contentid` 중복 여부 확인 필요

### 4. 정규화 (컬럼 명세)
- 원본 컬럼 → 정규화 컬럼 매핑 명세 작성
- 현재 `data/normalized/` 파일은 이미 존재하나 스키마 문서 없음

### 5. 데이터셋 간 연결 가능성 분석
- TourAPI ↔ 무장애 관광정보: contentid 동일 여부
- TourAPI ↔ 식품접객업: 주소 / 좌표 / 이름 기반 매핑 가능성
- TourAPI ↔ 반려동물: contentid 공유

### 6. Entity Resolution
- 같은 장소를 지칭하는 레코드 통합 (fuzzy matching)
- 식품접객업과 TourAPI 간 동일 업소 판별

---

## 반려동물 전국 수집 (의도적 제외 — 향후 확장용 보존)

수집 범위 정책에 따라 전국 수집 **미실행**.

- 전국 예상 소요: 약 51일 > 24시간 상한 초과
- 현재 군산 4건 AVAILABLE로 JDT MVP 서비스 가능
- 향후 필요 시: `py scripts/acquisition/collect_pet_nationwide.py` (매일 1회, ~51일)
- checkpoint: `data/raw/tourapi/pet/nationwide/pet_cache.json`

---

## 수집 범위 정책 요약

| 데이터셋 | scope | 사유 |
|---|---|---|
| TourAPI 기본 목록 | nationwide | 24시간 이내 수집 가능 |
| 무장애 목록 | nationwide | 24시간 이내 수집 가능 |
| 무장애 상세 | Gunsan | 전국 ~10일, 24시간 초과 |
| 식품접객업 | nationwide | 파일 다운로드, 30분 |
| 반려동물 상세 | Gunsan | 전국 ~51일, 24시간 초과 |

## 알려진 이슈

| 이슈 | 상태 | 비고 |
|---|---|---|
| 식품접객업 첫 컬럼 BOM 이슈 | 원본 그대로 보존 | 정규화 시 처리 필요 |
| 무장애 상세 8,603건 미수집 | 의도적 scope=Gunsan | 전국 확장 시 10일 실행 |
| 반려동물 전국 수집 미실행 | 의도적 scope=Gunsan | 전국 확장 시 ~51일 실행 |
| 식품접객업 SITE_X/Y 좌표계 미확인 | 좌표값 원본 보존 | WGS84 여부 정제 단계에서 확인 |
| 무장애 detailWithTour2 타임아웃 1건 | error로 기록됨 | 재수집 가능 |
