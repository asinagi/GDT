# 01 TourAPI 컬럼 명세

**데이터셋 ID**: TOURAPI-KR-20261006  
**원천**: 한국관광공사 TourAPI (KorService2/areaBasedList2)  
**작성일**: 2026-10-13

---

## 데이터 규모

| 항목 | 값 |
|------|-----|
| 수집 범위 | 전국 (지역 필터 없음) |
| 전국 원본 건수 | **49,613건** |
| 군산 건수 | **115건** (area_code=37, sigungu_code=2) |
| 컬럼 수 | **25** |
| 고유 식별자 | `source_id` (= TourAPI `contentid`) |
| 식별자 중복 | **0건** (전국 49,613건 모두 고유) |
| 상세 수집 상태 | 기본 목록 완료 (별도 상세 API 없음) |
| 정규화 파일 | `data/normalized/tourapi_normalized.csv` |
| 군산 필터 파일 | `data/filtered/gunsan/tourapi_gunsan.csv` |

---

## 전체 컬럼 명세

| 컬럼명 | 컬럼 의미 | 데이터 타입 | 실제 예시값 | 역할 | 특징/품질 |
|--------|---------|-----------|-----------|------|---------|
| `source` | 원천 식별자 | string | TOUR_API | Provenance | 고정값 |
| `source_id` | TourAPI contentid | string | 2568281 | PK / Source ID | 49,613건 100% 고유 |
| `name` | 원본 장소명 | string | 갈비스토리 | 서비스 속성 | 결측 없음 |
| `normalized_name` | 정규화 장소명 | string | 갈비스토리 | MATCH 보조 | 공백/특수문자 제거 |
| `address` | 원본 주소 | string | 전북특별자치도 군산시 하나운1길 15 | K3 도로명주소 | 전국 1.94% 결측 |
| `normalized_address` | 정규화 주소 | string | 전북특별자치도 군산시 하나운1길 15 | K3 도로명주소 | address와 동일 결측률 |
| `latitude` | 위도 (WGS84) | decimal | 35.9679251522 | K2 좌표 | 전국 0.11% 결측; 군산 0% |
| `longitude` | 경도 (WGS84) | decimal | 126.6982062510 | K2 좌표 | 전국 0.11% 결측; 군산 0% |
| `contenttypeid` | TourAPI 콘텐츠 유형 숫자 코드 | string | 39 | K5 분류 | cat1~cat3 기반 체계 |
| `cat1` | TourAPI 대분류 코드 | string | A01 | K5 분류 | 전국 62.2% 결측 주의 |
| `cat2` | TourAPI 중분류 코드 | string | A0101 | K5 분류 | 전국 62.2% 결측 |
| `cat3` | TourAPI 소분류 코드 | string | A01011300 | K5 분류 | 전국 62.2% 결측 |
| `normalized_category` | 정규화 분류 | string | food | K5 분류 | 8개 값; 결측 없음 |
| `area_code` | 광역시도 코드 | string | 37 | K1 행정구역 | **전국 62.5% 결측** — 군산 0% |
| `sigungu_code` | 시군구 코드 | string | 2 | K1 행정구역 | area_code와 함께 사용 |
| `zipcode` | 우편번호 | string | 54093 | 서비스 속성 | 군산 0.87% 결측 |
| `created_time` | 최초 등록 일시 | string | 20210928012320 | K4 시간 | YYYYMMDDHHmmss 형식 |
| `modified_time` | 최종 수정 일시 | string | 20260831150117 | K4 시간 | YYYYMMDDHHmmss 형식 |
| `first_image` | 대표 이미지 URL | string | https://tong.visitkorea... | 서비스 속성 | 군산 28.7% 결측 |
| `copyright_type` | 이미지 저작권 유형 | string | Type3 | Provenance | first_image와 동일 결측률 |
| `K1_name` | (임시) 정규화 장소명 복사 | string | 갈비스토리 | — | K1(행정구역코드) 아님; 이름임; 구 임시 컬럼 |
| `K2_address` | (임시) address 복사 | string | 전북특별자치도 군산시... | — | 구 임시 컬럼 (K2≠주소; 수업 K2=좌표) |
| `K3_latitude` | (임시) latitude 복사 | decimal | 35.9679251522 | — | 구 임시 컬럼 (K3≠위도; 수업 K3=주소) |
| `K4_longitude` | (임시) longitude 복사 | decimal | 126.6982062510 | — | 구 임시 컬럼 (K4≠경도; 수업 K4=시간) |
| `K5_category` | (임시) normalized_category 복사 | string | food | — | 구 임시 컬럼; K5 역할은 normalized_category |

> ⚠️ `K1_name`, `K2_address`, `K3_latitude`, `K4_longitude`, `K5_category`는 과거 임시 연결키 체계에서 생성된 컬럼으로, 수업 K1~K5 정의와 번호 체계가 다름.  
> 실제 K1~K5 역할은 `area_code`/`sigungu_code`(K1), `latitude`/`longitude`(K2), `address`(K3), `created_time`/`modified_time`(K4), `normalized_category`(K5).

---

## 주요 품질 특징

| 항목 | 전국 | 군산 |
|------|------|------|
| 결측 (주소) | 1.94% | 0% |
| 결측 (좌표) | 0.11% | 0% |
| 결측 (area_code) | **62.5%** | 0% |
| 결측 (cat1~cat3) | **62.2%** | 0% |
| 결측 (first_image) | 15.5% | 28.7% |
| 결측 (zipcode) | 2.4% | 0.87% |
| 중복 source_id | 0건 | 0건 |

- **분류 체계**: `contenttypeid` 숫자 코드 + `cat1-cat3` 계층 코드 (A01xxxx 형식). Foodservice의 INDUTY_NM, Accessibility의 lclsSystm1-3과 다른 체계 — 직접 매핑 불가.
- **날짜 형식**: `created_time`/`modified_time`은 YYYYMMDDHHmmss 형식 (ISO 8601 아님). 파싱 필요.
- **좌표계**: WGS84 (명시적 확인).

---

## normalized_category 값 목록

| 값 | 원래 콘텐츠 유형 |
|----|--------------|
| food | 음식점 (39) |
| accommodation | 숙박 (32) |
| tourist_attraction | 관광지 (12) |
| shopping | 쇼핑 (38) |
| leisure_sports | 레포츠 (28) |
| cultural_facility | 문화시설 (14) |
| travel_course | 여행코스 (25) |
| event | 행사/공연/축제 (15) |

---

## 다른 데이터와 연결할 때 중요한 컬럼

| 우선순위 | 컬럼 | 활용 |
|---------|------|------|
| 1 | `source_id` | Accessibility, Pet와 contentid 직접 연결 (100% 일치 확인) |
| 2 | `area_code` + `sigungu_code` | 군산 필터링 (37 + 2); 전국 데이터 62.5% 결측 주의 |
| 3 | `latitude` + `longitude` | Foodservice 좌표 기반 매칭 |
| 4 | `normalized_name` | Foodservice 이름 유사도 매칭 |
| 5 | `normalized_category` | 카테고리 필터 (food 카테고리만 Foodservice 매칭 대상) |

---

근거 원본: `data/normalized/tourapi_normalized.csv`  
근거 audit: `docs/data_audit/_inspection/tourapi_nationwide.json`, `tourapi_gunsan.json`  
근거 코드: `scripts/tourapi/`, `scripts/audit/inspect_all_datasets.py`
