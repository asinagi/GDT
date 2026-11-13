# 05 실행 로그 (Execution Log)

작성일: 2026-10-12  
프로젝트: D:\JDT — 군산시 당일여행 추천

---

## TourAPI 전국 수집

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-06 |
| 스크립트 | `scripts/tourapi/02_collect_all.py` |
| 입력 | TOUR_API_KEY (.env) |
| 출력 | `data/raw/tourapi/tourapi_all.json` (41.68MB) + `tourapi_all_page_001~050.json` |
| 결과 | ✅ 성공 |
| 행수 | 49,613건 |
| 페이지수 | 50페이지 |
| 특이사항 | 없음 |

---

## TourAPI 전국 정규화

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-06 |
| 스크립트 | `scripts/tourapi/03_normalize.py` |
| 입력 | `data/raw/tourapi/tourapi_all.json` |
| 출력 | `data/normalized/tourapi_normalized.csv` (21.48MB) |
| 결과 | ✅ 성공 |
| 행수 | 49,613건 |

---

## 식품접객업 전국 다운로드

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-06 |
| 스크립트 | `scripts/foodservice/01_download_foodservice.py` |
| 출력 | `data/raw/foodservice/foodservice_raw.csv` (666.87MB) |
| 결과 | ✅ 성공 |
| 행수 | 3,160,064건 |
| 인코딩 | CP949 |
| 특이사항 | 첫 컬럼명 CP949 BOM 이슈 (`癤풪CNS_NO` → 실제 `CNS_NO`) |

---

## 식품접객업 전국 정규화

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-06 |
| 스크립트 | `scripts/foodservice/02_normalize.py` |
| 입력 | `data/raw/foodservice/foodservice_raw.csv` |
| 출력 | `data/normalized/foodservice_normalized.csv` (946MB) |
| 결과 | ✅ 성공 |
| 행수 | 3,160,064건 |

---

## 무장애 관광정보 목록 수집 (Phase 1)

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-06 |
| 스크립트 | `scripts/accessibility/01_collect_accessibility.py` |
| Endpoint | KorWithService2 / areaBasedList2 |
| 출력 | `data/raw/accessibility/accessibility_list.json` (8.07MB) + `pages/list_page_0001~0010.json` |
| 결과 | ✅ 성공 |
| 행수 | 9,629건 |
| 특이사항 | API 키 더블인코딩 이슈 발견 및 수정 (`urllib.parse.unquote` 적용) |

---

## 무장애 관광정보 상세 수집 (Phase 2) — 1차

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-06 |
| 스크립트 | `scripts/accessibility/01_collect_accessibility.py` |
| Endpoint | KorWithService2 / detailWithTour2 |
| 수집 대상 | 전국 9,629건 중 980건 |
| 결과 | ✅ 성공 |
| 수집 건수 | fetched=979, no_data=0, errors=1 (연결 타임아웃) |
| 특이사항 | 타임아웃 오류 1건(contentid 3451580), 로그에 API 키 노출됨 (이후 마스킹 코드 추가) |

---

## 무장애 관광정보 상세 수집 — 군산 완료 (2차)

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-12 |
| 스크립트 | `scripts/accessibility/01_collect_accessibility.py` |
| 수집 범위 변경 | Phase 2를 군산시(areacode=37, sigungucode=2)로 한정 |
| 수집 대상 | 군산 26건 중 미수집 24건 |
| 결과 | ✅ 성공 |
| 수집 건수 | fetched=24, no_data=0, errors=0 |
| 스크립트 변경 | `GUNSAN_AREA`, `GUNSAN_SIGUNGU` 상수 추가, `detail_pending` 계산식 수정 |

---

## 무장애 관광정보 정규화

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-12 |
| 스크립트 | `scripts/accessibility/02_normalize_accessibility.py` |
| 결과 | ✅ 성공 |
| 행수 | 9,629건 (fetched=1,003, not_collected=8,625, error=1) |
| 출력 | `data/normalized/accessibility_normalized.csv` (5.42MB) |

---

## 군산 필터 실행

| 항목 | 내용 |
|---|---|
| 실행일 | 2026-10-12 |
| 스크립트 | `scripts/filter/filter_gunsan.py` |
| 결과 | ✅ 성공 |
| TourAPI 군산 | 115건 |
| 식품접객업 군산 | 18,402건 |
| 무장애 군산 | 26건 |
| 출력 | `data/filtered/gunsan/` |

---

## 반려동물 전국 수집 스크립트 작성

| 항목 | 내용 |
|---|---|
| 작성일 | 2026-10-12 |
| 스크립트 | `scripts/acquisition/collect_pet_nationwide.py` |
| 상태 | 작성 완료, 미실행 |
| 예상 소요 | 약 51일 (49,613건 / 980건/일) |
| 출력 예정 | `data/raw/tourapi/pet/nationwide/` |

---

## Git 커밋 이력 (관련)

| 커밋 | 내용 |
|---|---|
| `52fc7b4` | service-layer Gunsan filter script and filtered outputs |
| `8c710cd` | KorWithService2 accessibility pipeline (Phase 1 complete, Phase 2 10%) |
| `7d2039d` | refactor pipelines to nationwide scope |
| `b771803` | TourAPI detailPetTour2 pet tour pipeline |
| `3a6af78` | TourAPI x foodservice mapping pipeline |
| `fcd90eb` | scope accessibility detail collection to Gunsan city only |
