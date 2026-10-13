# 02 Accessibility 컬럼 명세

**데이터셋 ID**: ACCESSIBILITY-KR-20261007  
**원천**: 한국관광공사 KorWithService2 (areaBasedList2 + detailWithTour2)  
**작성일**: 2026-10-13

---

## 데이터 규모

| 항목 | 값 |
|------|-----|
| 수집 범위 | 전국 목록 완료 / 군산 상세 완료 |
| 전국 목록 건수 | **9,629건** |
| 군산 건수 | **26건** (area_code=37, sigungu_code=2) |
| 컬럼 수 | **85** (기본 29 + 무장애 acc_* 56) |
| 고유 식별자 | `source_id` (= TourAPI `contentid`) |
| 식별자 중복 | **0건** |
| 상세 수집 상태 | 군산 **26/26 완료** (2026-10-13); 전국 1,003/9,629 (10.4%) |
| 정규화 파일 | `data/normalized/accessibility_normalized.csv` |
| 군산 필터 파일 | `data/filtered/gunsan/accessibility_gunsan.csv` |

> **핵심**: `source_id` = TourAPI `contentid`이므로 Accessibility 9,629건 전체가 TourAPI 49,613건의 완전 부분집합.  
> 군산 26건 × TourAPI 군산 115건 = 100% contentid 일치 확인.

---

## 전체 컬럼 명세 — 기본 29개

| 컬럼명 | 컬럼 의미 | 데이터 타입 | 실제 예시값 | 역할 | 특징/품질 |
|--------|---------|-----------|-----------|------|---------|
| `source` | 원천 식별자 | string | KOR_WITH_SERVICE2 | Provenance | 고정값 |
| `source_id` | TourAPI contentid | string | 2568281 | PK / Source ID | 100% 고유; TourAPI와 직접 연결 |
| `name` | 원본 장소명 | string | 갈비스토리 | 서비스 속성 | 결측 없음 |
| `normalized_name` | 정규화 장소명 | string | 갈비스토리 | MATCH 보조 | 공백/특수문자 제거 |
| `address` | 원본 주소 | string | 전북특별자치도 군산시... | K3 도로명주소 | 전국 0.01% 결측 (1건) |
| `normalized_address` | 정규화 주소 | string | 전북특별자치도 군산시... | K3 도로명주소 | address와 동일 |
| `latitude` | 위도 (WGS84) | decimal | 35.9679251522 | K2 좌표 | 전국 0.13% 결측 (13건) |
| `longitude` | 경도 (WGS84) | decimal | 126.6982062510 | K2 좌표 | 전국 0.13% 결측 (13건) |
| `contenttypeid` | TourAPI 콘텐츠 유형 코드 | string | 39 | K5 분류 | TourAPI 체계 동일 |
| `cat1` | TourAPI 대분류 코드 | string | A01 | K5 분류 | 전국 58.3% 결측 |
| `cat2` | TourAPI 중분류 코드 | string | A0101 | K5 분류 | 전국 58.3% 결측 |
| `cat3` | TourAPI 소분류 코드 | string | A01011300 | K5 분류 | 전국 58.3% 결측 |
| `lclsSystm1` | KorWithService2 대분류 | string | SH | K5 분류 (보조) | KorWithService2 전용 분류체계 |
| `lclsSystm2` | KorWithService2 중분류 | string | SH06 | K5 분류 (보조) | cat1~cat3와 다른 체계 |
| `lclsSystm3` | KorWithService2 소분류 | string | SH060200 | K5 분류 (보조) | 동일 contentid에 두 분류 체계 공존 |
| `normalized_category` | 정규화 분류 | string | shopping | K5 분류 | 7개 값 (travel_course 없음) |
| `area_code` | 광역시도 코드 | string | 37 | K1 행정구역 | 전국 0% 결측 (TourAPI보다 우수) |
| `sigungu_code` | 시군구 코드 | string | 2 | K1 행정구역 | area_code와 함께 사용 |
| `zipcode` | 우편번호 | string | 54093 | 서비스 속성 | 전국 0.4% 결측 |
| `tel` | 전화번호 | string | (없음) | 서비스 속성 | **전국 100% 결측** |
| `first_image` | 대표 이미지 URL | string | https://tong.visitkorea... | 서비스 속성 | 전국 17.1% / 군산 19.2% 결측 |
| `created_time` | 최초 등록 일시 | string | 20210928012320 | K4 시간 | YYYYMMDDHHmmss 형식 |
| `modified_time` | 최종 수정 일시 | string | 20260813160615 | K4 시간 | YYYYMMDDHHmmss 형식 |
| `detail_status` | 무장애 상세 수집 상태 | string | fetched | — | fetched / not_collected / error; K1~K5 아님 |
| `K1_name` | (임시) 정규화 장소명 복사 | string | 갈비스토리 | — | K1(행정구역코드) 아님; 구 임시 컬럼 |
| `K2_address` | (임시) address 복사 | string | 전북특별자치도... | — | 구 임시 컬럼 |
| `K3_latitude` | (임시) latitude 복사 | decimal | 35.9679... | — | 구 임시 컬럼 |
| `K4_longitude` | (임시) longitude 복사 | decimal | 126.698... | — | 구 임시 컬럼 |
| `K5_category` | (임시) normalized_category 복사 | string | shopping | — | 구 임시 컬럼 |

---

## 전체 컬럼 명세 — 무장애 acc_* 56개

각 무장애 항목마다 `_raw` (원문 텍스트)와 `_available` (True/False/None) 두 컬럼으로 구성.  
총 28개 항목 × 2 = **56 컬럼**.

| acc_* 항목 | 의미 | 역할 |
|-----------|------|------|
| `acc_wheelchair` | 휠체어 접근 | 서비스 속성 |
| `acc_exit` | 출입구 무장애 | 서비스 속성 |
| `acc_elevator` | 엘리베이터 | 서비스 속성 |
| `acc_parking` | 장애인 주차 | 서비스 속성 |
| `acc_restroom` | 장애인 화장실 | 서비스 속성 |
| `acc_route` | 이동 경로 | 서비스 속성 |
| `acc_room` | 장애인 객실 | 서비스 속성 |
| `acc_ticketoffice` | 매표소 | 서비스 속성 |
| `acc_promotion` | 홍보물 | 서비스 속성 |
| `acc_braileblock` | 점자블록 | 서비스 속성 |
| `acc_brailepromotion` | 점자 홍보물 | 서비스 속성 |
| `acc_audioguide` | 오디오 가이드 | 서비스 속성 |
| `acc_videoguide` | 영상 가이드 | 서비스 속성 |
| `acc_signguide` | 수어 가이드 | 서비스 속성 |
| `acc_guidesystem` | 안내 시스템 | 서비스 속성 |
| `acc_guidehuman` | 인적 안내 | 서비스 속성 |
| `acc_helpdog` | 안내견 | 서비스 속성 |
| `acc_blindhandicapetc` | 시각 장애 기타 | 서비스 속성 |
| `acc_hearinghandicapetc` | 청각 장애 기타 | 서비스 속성 |
| `acc_hearingroom` | 청각 장애 객실 | 서비스 속성 |
| `acc_auditorium` | 공연장 | 서비스 속성 |
| `acc_publictransport` | 대중교통 | 서비스 속성 |
| `acc_stroller` | 유모차 | 서비스 속성 |
| `acc_lactationroom` | 수유실 | 서비스 속성 |
| `acc_babysparechair` | 유아 의자 | 서비스 속성 |
| `acc_infantsfamilyetc` | 영유아 가족 기타 | 서비스 속성 |
| `acc_handicapetc` | 장애 기타 | 서비스 속성 |
| `acc_bigprint` | 큰활자 자료 | 서비스 속성 |

> `_raw`: detailWithTour2 API 원문 텍스트 (None = 미수집 또는 응답 없음)  
> `_available`: True(텍스트 있음) / False(응답했으나 빈 값) / None(미수집 또는 해당 없음)

---

## 주요 품질 특징

| 항목 | 전국 (9,629건) | 군산 (26건) |
|------|-------------|-----------|
| 결측 (주소) | 0.01% (1건) | 0% |
| 결측 (좌표) | 0.13% (13건) | 0% |
| 결측 (area_code) | **0%** | 0% |
| 결측 (tel) | **100%** | 100% |
| 결측 (first_image) | 17.1% | 19.2% |
| detail_status=fetched | 1,003건 (10.4%) | **26건 (100%)** |
| detail_status=not_collected | 8,626건 (89.6%) | 0건 |
| acc_* 결측율 | ~89.8% (미수집) | ~92.3% (acc 항목 내 null 포함) |
| 중복 source_id | 0건 | 0건 |

- **acc_* 컬럼 의미**: `detail_status=not_collected`인 행은 acc_* 전체 None.  
  군산 26건은 모두 fetched이므로 acc_* 응답 자체는 있으나, 항목별로 해당 없음이면 False/None.
- **lclsSystm1-3**: KorWithService2 전용 분류. TourAPI cat1-cat3와 다른 체계 — 동일 contentid에 두 분류 공존.

---

## 다른 데이터와 연결할 때 중요한 컬럼

| 우선순위 | 컬럼 | 활용 |
|---------|------|------|
| 1 | `source_id` | TourAPI contentid와 직접 연결 (100% 일치) |
| 2 | `area_code` + `sigungu_code` | 군산 필터링 (37 + 2) |
| 3 | `detail_status` | 무장애 상세 수집 완료 여부 확인 |
| 4 | `acc_*_available` | 무장애 여행 필터 서비스에 사용 |

---

근거 원본: `data/normalized/accessibility_normalized.csv`, `data/filtered/gunsan/accessibility_gunsan.csv`  
근거 audit: `docs/data_audit/_inspection/accessibility.json`, `accessibility_gunsan.json`  
근거 코드: `scripts/accessibility/01_collect_accessibility.py`
