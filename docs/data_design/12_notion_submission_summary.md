# 실습 — JDT 데이터 통합 및 연결키 검수

**프로젝트**: JDT (군산시 당일여행 추천 시스템)  
**작성일**: 2026-10-13 (2026-11-02 S1-A 군산 범위 복구 결과로 1~14절 수치 갱신)  
**원천 수**: 장소형 5종(TourAPI·무장애·식품접객업·반려동물·주차장) | **고유 장소(병합 전)**: 6,481곳

---

## 1. 데이터 규모

| 데이터셋 | 제공 기관 | 전국 원본 | 군산 범위 | 정제(Clean) | 컬럼 수(정규화) | 고유 식별자 |
|---------|---------|---------|------|------|---------|-----------|
| **TourAPI** | 한국관광공사 | 49,613건 | 330건 | 330건 | 25 | `source_id` (=contentid) |
| **Accessibility** | 한국관광공사 | 9,629건 | 72건 (상세 27건) | 72건 | 85 | `source_id` (=contentid) |
| **Foodservice** | 식품의약품안전처 | 3,160,064건 | 원시 18,404건 | 5,975건 (영업 중·서비스 업종, 좌표 유효 5,967) | 22/21 | `BSN_LCNS_LEDG_NO` |
| **Pet Tour** | 한국관광공사 | 군산 조회 115건 | 조회 115건 중 군산 114건 | 114건 (정보 있음 4) | 28 | `contentid` |
| **주차장** | 군산시 | 제공 파일 176건 | 176건 | 176건 | 41 | `parking_id` |

> 정제 레코드 합계 6,667건은 같은 장소를 여러 원천에서 센 값이다. 무장애·반려동물은 TourAPI와 같은 contentid를 쓰므로 고유 장소는 TourAPI 330 + Foodservice 5,975 + 주차장 176 = **6,481곳**이다. TourAPI 음식점과 Foodservice 사이의 같은 업소는 아직 확정하지 않았다.
>
> 군산 범위는 법정동 코드·주소·구 지역코드 세 근거로 판정한다(2026-11-02). 예전 구 지역코드 규칙은 TourAPI 216건, 무장애 46건을 빠뜨렸다. 근거가 충돌한 1건(새만금무궁화공원, 주소 김제시)은 `data/review/gunsan_scope_review.csv`로 뺐다.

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
**군산**: `data/filtered/gunsan/accessibility_gunsan.csv` (72건, 무장애 상세 **27/72 수집**, 45건은 API 수집 대기)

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

**파일**: `data/normalized/tourapi_gunsan_pet_normalized.json` (2026-10-06 조회 115건, 28컬럼. 군산 범위 114건, 범위 밖 1건)

| 컬럼명 | 의미 | K역할 |
|--------|------|-------|
| `contentid` / `source_id` | TourAPI contentid (동일) | **PK** / TourAPI 직접 연결 |
| `latitude` / `longitude` | 좌표 (TourAPI에서 복사) | K2 좌표 |
| `address` | 주소 (TourAPI에서 복사) | K3 주소 |
| `normalized_category` | 정규화 분류 | K5 분류 |
| `pet_data_status` | 군산 범위 114건: AVAILABLE(4) / NO_DATA(110) | 서비스 속성 |
| `pet_allowed` | 동반 허용 여부 (군산 범위 96.5% 결측) | 서비스 속성 |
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
| K1 | 군산 범위 판정(법정동 코드·주소·구 지역코드); Foodservice는 주소가 시군구까지라 시군구 수준만 |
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
| **CONFIRMED** | **141** | contentid 직접 일치 | TourAPI ↔ Accessibility (26) + TourAPI ↔ Pet (115, 정보 있음 4) |
| **HIGH_CONFIDENCE** | **40** | 이름+좌표 heuristic | TourAPI ↔ Foodservice |
| **REVIEW** | **6** | 이름 유사 + 거리 조건 부분 충족 | TourAPI ↔ Foodservice |
| **NO_MATCH** | **4** | 기준 미충족 | TourAPI ↔ Foodservice |
| **AMBIGUOUS** | **1** | 복수 후보 | TourAPI ↔ Foodservice |
| **합계** | **192** | | |

> HIGH_CONFIDENCE = heuristic 결과, source ID 일치 아님 — 수동 검증 권장
>
> 이 표는 2026-10-12에 만든 후보 파일(`docs/data_audit/place_match_candidates.csv`)이며 당시 군산 115곳 기준이다. 범위 복구로 늘어난 장소(TourAPI 216곳, 그중 음식점 74곳)는 아직 매칭하지 않았다. contentid가 같은 연결은 현재 TourAPI↔무장애 72쌍, TourAPI↔반려동물 조회 114쌍이다.

---

## 13. 데이터 품질이 결과에 미치는 영향

| 위험 | 실제 결과 | 영향 | 대응 |
|------|---------|------|------|
| TourAPI 구 지역코드 전국 62.5% 결측 | 구 규칙만 쓰면 군산 216건 누락 | 범위 판정을 법정동 코드·주소로 교체(S1-A) | 범위 완전성 검증 V17·V18 |
| 무장애 상세 군산 45/72 미수집 | 군산 상세 27/72 | 무장애 필터는 27곳만 근거 있음 | S1-B에서 detailWithTour2 45회 |
| Foodservice 전화번호 100% 결측 | 전체 없음 | 연락처 제공 불가 | 외부 보완 필요 |
| Foodservice PET_OUTIN_YN 97.2% 결측 | 사실상 불가 | 반려동물 허용 필터 불가 | Pet Tour 4건으로 보완 |
| Foodservice CRS 미확정 | WGS84 범위 호환 확인 | 거리 계산 오류 가능 | 가정 사용 + 이상치 모니터링 |
| HIGH_CONFIDENCE 수동 미검증 | 40건 heuristic | 오연결 위험 | 서비스 전 검토 권장 |
| Pet NO_DATA 110건 (군산 범위 96.5%) | 정보 미등록 | "불가"로 오해 위험 | "미확인" 표시 필요 |
| 반려동물 상세 미조회 216곳 | 범위 복구로 추가된 장소 | 반려동물 조건 판단 불가 | S1-B에서 detailPetTour2 216회 |

---

## 14. 다음 단계

| 우선순위 | 작업 |
|---------|------|
| 높음 | S1-B: 군산 무장애 상세 45곳·반려동물 상세 216곳 수집(키 재발급 후, `data/review/detail_collection_targets.csv`) |
| 높음 | HIGH_CONFIDENCE 40건 + REVIEW 6건 수동 검토, 신규 음식점 74곳 매칭 |
| 중간 | Place Master (`place_id`) 생성 및 통합 레코드 구성 |
| 중간 | Pet Tour 전국 수집 확장 |
| 낮음 | Foodservice CRS 공식 확인 |
| 낮음 | 카테고리 크로스 매핑 테이블 작성 |

---

## 15. P4 교안 충족 현황

> 15절 이후는 `scripts/clean/10_build_reports.py`가 실행 로그에서 생성한다. 실행 시각 2026-12-05T16:04:30.

### 7가지 데이터 품질 진단 결과

| 품질 문제 | TourAPI | Accessibility | Foodservice | Pet Tour | Parking |
|---|---|---|---|---|---|
| 결측 | tel 100% | tel 100% | TELNO 100%, 상세주소 100%, 좌표 8건 | pet_allowed 등(NO_DATA 110건) | 좌표 1건, 장애인 구역 여부 2건, 요금 8개 컬럼 100% |
| 중복 | 0건 | 0건 | PK 중복 0건 | 0건 | 관리번호 중복 8행(서로 다른 주차장) |
| 타입 불일치 | 좌표 문자열→숫자 | 동일 | 좌표 문자열→숫자, 소수 초 시각 | JSON→CSV | 구획수 문자열(전부 정수로 유효) |
| 표기 불일치 | 이름 공백·괄호 | 동일 | 법인격 표기 `(유)`·`(주)` | 동일 | 도로명 분절 의심 18건, 괄호 안 공백 |
| 이상치 | 좌표 범위 밖 0건. 지역 근거 충돌 1건은 군산 범위에서 제외(review) | 0건 | 좌표 범위 밖 0건 | TourAPI와 동일 | 좌표 범위 밖 0건 |
| 인코딩 | UTF-8-SIG 정상 | 정상 | 정상 | UTF-8 정상 | UTF-8-SIG 정상 |
| 구조 불일치 | 없음 | 없음 | SITE_X/Y → lng/lat | JSON → 표 | 한글 컬럼명 → 영문 컬럼명 |

### K1 법정동코드 — 실제 부여 결과

기존 문서의 시군구 힌트 `4513000000`은 구 전라북도 코드로 잘못된 값이었다. 공식 코드표 기준 군산시는 `5213000000`(전북특별자치도, 2024-01-18)이며, 이는 시군구 수준 코드다. 장소별 코드는 주소에서 판정했다.

| 데이터셋 | ① 검증된 10자리 코드 보유(수준 무관) | ② 상세 법정동 식별(동·리, EXACT) | 리 | 동 | 읍·면까지 | 시군구까지 | 모호 | 매칭 실패 | 주소 결측 |
|---|---|---|---|---|---|---|---|---|---|
| TourAPI | 330/330 (100.0%) | 183/330 (55.5%) | 22 | 161 | 59 | 88 | 0 | 1 | 0 |
| Accessibility | 72/72 (100.0%) | 32/72 (44.4%) | 2 | 30 | 6 | 34 | 0 | 0 | 0 |
| Foodservice | 5,975/5,975 (100.0%) | 0/5,975 (0.0%) | 0 | 0 | 0 | 5975 | 0 | 0 | 0 |
| PetTour | 114/114 (100.0%) | 55/114 (48.2%) | 9 | 46 | 30 | 29 | 0 | 0 | 0 |
| Parking | 176/176 (100.0%) | 166/176 (94.3%) | 30 | 136 | 1 | 9 | 0 | 0 | 0 |

- ①과 ②는 다른 지표다. ①은 시군구 수준 코드를 포함한다.
- 상세 법정동은 주소에 법정동명이 적힌 경우(지번주소, 도로명주소의 참고항목)에만 부여했다. 도로명만 있는 주소는 시군구 또는 읍·면까지만 기록했다.
- Foodservice 원천 주소는 전 건이 `전북특별자치도 군산시`까지만 있어 상세 식별이 0건이다.
- 공식 주소 API 검증은 하지 않았다(인증키 없음).

### K2 좌표 — 보유율과 좌표계 확인율

| 데이터셋 | 좌표 보유 | 유효 범위 | CRS 선언 확인 | 거리·경로 계산 가능 |
|---|---|---|---|---|
| TourAPI | 330/330 (100.0%) | 330/330 (100.0%) | 330/330 (100.0%) | 330/330 (100.0%) |
| Accessibility | 72/72 (100.0%) | 72/72 (100.0%) | 72/72 (100.0%) | 72/72 (100.0%) |
| Foodservice | 5,967/5,975 (99.9%) | 5,967/5,975 (99.9%) | 0/5,975 (0.0%) | 5,967/5,975 (99.9%) |
| PetTour | 114/114 (100.0%) | 114/114 (100.0%) | 114/114 (100.0%) | 114/114 (100.0%) |
| Parking | 175/176 (99.4%) | 175/176 (99.4%) | 0/176 (0.0%) | 175/176 (99.4%) |

- Foodservice와 주차장은 값 범위가 WGS84와 호환될 뿐, 원천의 좌표계 선언을 확인하지 못했다. 이 좌표로 계산한 거리는 `crs_unverified`로 표시한다.

### K3 주소

| 데이터셋 | 주소 문자열 보유 | 상세주소(도로명·지번) | 도로명 | 지번 | 행정구역명만 | 시군구까지만 | 공식 주소 검증 | 품질 표시 |
|---|---|---|---|---|---|---|---|---|
| TourAPI | 330/330 (100.0%) | 326/330 (98.8%) | 296 | 30 | 4 | 0 | 0/330 (0.0%) | 0 |
| Accessibility | 72/72 (100.0%) | 71/72 (98.6%) | 68 | 3 | 1 | 0 | 0/72 (0.0%) | 0 |
| Foodservice | 5,975/5,975 (100.0%) | 0/5,975 (0.0%) | 0 | 0 | 0 | 5975 | 0/5,975 (0.0%) | 0 |
| PetTour | 114/114 (100.0%) | 111/114 (97.4%) | 101 | 10 | 3 | 0 | 0/114 (0.0%) | 0 |
| Parking | 176/176 (100.0%) | 176/176 (100.0%) | 167 | 9 | 0 | 0 | 0/176 (0.0%) | 18 |

- 수행한 것은 문자열 정규화(공백·괄호·쉼표)다. 공식 도로명주소 표준화는 하지 않았다.

### K4 시간

| 데이터셋 | 시간 속성 | 값 존재 | ISO-8601 변환 성공(분모=값 있는 행) | 의미·출처 |
|---|---|---|---|---|
| TourAPI | created_time | 330/330 (100.0%) | 330/330 (100.0%) | TourAPI 등록일시 |
| TourAPI | modified_time | 330/330 (100.0%) | 330/330 (100.0%) | TourAPI 수정일시 |
| Accessibility | created_time | 72/72 (100.0%) | 72/72 (100.0%) | 등록일시 |
| Accessibility | modified_time | 72/72 (100.0%) | 72/72 (100.0%) | 수정일시 |
| Foodservice | PRMS_DT | 5,975/5,975 (100.0%) | 5,975/5,975 (100.0%) | 허가일 |
| Foodservice | CRET_DTM | 5,975/5,975 (100.0%) | 5,975/5,975 (100.0%) | 레코드 생성시각(의미 미검증) |
| Foodservice | LAST_UPDT_DTM | 5,975/5,975 (100.0%) | 5,975/5,975 (100.0%) | 갱신시각; 일괄 갱신 행 별도 표시 |
| Parking | 데이터기준일자 | 176/176 (100.0%) | 176/176 (100.0%) | 데이터 기준일(전 행 동일) |
| Parking | 운영시각 6종 | 176/176 (100.0%) | 176/176 (100.0%) | HH:MM 형식 점검 |
| PetTour | (없음) | 0/114 (0.0%) | 해당 없음 | 원천에 시간 속성 없음 |

- `LAST_UPDT_DTM` 파싱 실패 5,967건은 소수 초 형식 누락이 원인이었고 수정 후 실패는 0건이다. 이 값 중 3,423건은 같은 일괄 갱신 시각이라 개별 업소 수정일로 쓰지 않는다.
- 시간대는 원천에 없어 붙이지 않았다.

### K5 분류

| 데이터셋 | 실제 개념에 매핑 | 미매핑·기타 | 매핑표에 정의된 개념 |
|---|---|---|---|
| TourAPI | 330/330 (100.0%) | 0 | 330/330 (100.0%) |
| Accessibility | 72/72 (100.0%) | 0 | 72/72 (100.0%) |
| Foodservice | 5,975/5,975 (100.0%) | 0 | 5,975/5,975 (100.0%) |
| PetTour | 114/114 (100.0%) | 0 | 114/114 (100.0%) |
| Parking | 176/176 (100.0%) | 0 | 176/176 (100.0%) |

- `JDT:unmapped`·`JDT:other`는 성공으로 세지 않는다. 개념은 프로젝트 자체 체계이며 외부 공식 분류와 연결하지 않았다.

### 데이터셋별 정제 전후 건수

| 데이터셋 | 원본·정규화 | 군산 대상 | 정제(Clean) | 범위 밖·제외(Review) | 위치 계산 가능 |
|---|---|---|---|---|---|
| TourAPI | 49,613 (전국 정규화) | 330 (근거 충돌 검토 1) | 330 | 0 | 330 |
| Accessibility | 9,629 (전국 정규화) | 72 (상세 수집 27) | 72 | 0 | 72 |
| Foodservice | 18,404 (군산 원시) | 5,975 (영업 중·서비스 업종) | 5,975 | 12,429 (폐업 12,051 + 업종 밖 378) | 5,967 (좌표 없는 8건은 정제 결과에 남기고 위치 계산에서만 보류) |
| Pet Tour | 115 (2026-10-06 군산 조회분) | 114 (정보 있음 4) | 114 | 1 (군산 범위 밖) | 114 |
| Parking | 176 (제공된 정규화 파일; 원시 파일 없음) | 176 | 176 | 0 | 175 (좌표 없는 1건 보존) |

### 군산 범위 판정

판정 규칙: 법정동 코드(lDongRegnCd·lDongSignguCd), 주소의 시군구, 구 지역코드(37·2)를 각각 판정한다. 군산 근거가 있고 다른 지역 근거가 없으면 포함하고, 근거가 충돌하면 원본은 두고 검토 대상으로 뺀다. 행별 근거는 `data/filtered/gunsan/gunsan_scope_*.csv`에 있다.

| 원천 | 전국 레코드 | 구 지역코드(37·2) 레코드 | 군산 범위 | 판정 신뢰 수준 | 구 규칙 대비 복구 | 근거 충돌 → 검토 |
|---|---|---|---|---|---|---|
| TourAPI | 49,613 | 115 | 330 | 높음 328 · 중간 2 · 낮음 0 | 216 | 1 |
| Accessibility | 9,629 | 26 | 72 | 높음 72 · 중간 0 · 낮음 0 | 46 | 0 |

| 데이터셋 | contentid | 이름 | 주소 | 판정 근거 |
|---|---|---|---|---|
| TourAPI | 2743296 | 새만금무궁화공원 | 전북특별자치도 김제시 진봉면 새만금로 1502 | 근거 충돌: 군산=legacy, 다른 지역=legal+address |

### 건수 구분

| 구분 | 건수 | 설명 |
|---|---|---|
| 전국 레코드 | TourAPI 49,613 · 무장애 9,629 | 전국 정규화본. 군산 판정의 모집단 |
| 군산 범위 레코드 | TourAPI 330 · 무장애 72 · 반려동물 조회 114 · Foodservice 5,975 · 주차장 176 | 합계 6,667건은 같은 장소를 여러 원천에서 센 값이다 |
| 고유 장소(병합 전) | 6,481 | contentid 장소 330 + Foodservice 5,975 + 주차장 176. TourAPI와 Foodservice 사이 중복은 아직 확정하지 않았다 |
| contentid 동일 연결 | TourAPI↔무장애 72 · TourAPI↔반려동물 조회 114(정보 있음 4) | 같은 식별자이므로 확정 연결 |
| 기존 매칭 후보 파일 | 192건(CONFIRMED 141 · 휴리스틱 51) | 2026-10-12 생성. 당시 군산 115곳 기준이며 상태는 바꾸지 않았다. 신규 장소는 매칭하지 않았다 |
| 주차장 근접 후보 | 8,499 | 반경 300m·최대 3곳, 전부 CANDIDATE |
| 정제에서 제외·보류 | Foodservice 12,429 · 반려동물 범위 밖 1 · 지역 근거 충돌 1 | 원본에서 지우지 않고 data/review/에 남김 |
| 상세정보 수집 대상 | 무장애 45 · 반려동물 216 | API 호출이 필요해 수집하지 않음(data/review/detail_collection_targets.csv) |

- 장소형 정제 레코드 합계 **6,667건**(원천 간 중복 포함, 고유 장소 수 아님).
- Foodservice의 좌표 없는 8건은 지우지 않았다. 전체는 `foodservice.csv`, 좌표가 유효한 업소만 `foodservice_routable.csv`에 있다.

---

## 16. 추가 데이터셋

### 법정동코드 (K1 참조 데이터)

| 항목 | 내용 |
|---|---|
| 원본 | `data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv` (국토교통부, 기준 2026-06-30) |
| 정규화 | `data/normalized/beopjeongdong_normalized.csv` 20,561행 / 군산 `data/filtered/gunsan/beopjeongdong_gunsan.csv` 140행(시군구 1, 읍면동 63, 리 76) |
| PK | `beopjeong_code` (10자리 문자열) |
| 주요 컬럼 | `full_name`, `level`, `sido_name`, `sigungu_name`, `eupmyeondong_name`, `ri_name`, `parent_code`, `code_status`, `created_date`, `source_row_no` |
| 한계 | 원천에 폐지여부가 없어 `code_status=active_presumed`. 상세 URL·라이선스는 파일에 없어 미확인 |

### 지역별 관광명소 500건

| 항목 | 내용 |
|---|---|
| 파일 | `data/normalized/tourist_spots_all_normalized.csv`, 메타데이터 `data/metadata/tourist_spots_all_metadata.json` |
| 원천 | 한국관광공사 TourAPI `areaBasedList2` (기존 TourAPI와 같은 원천, PK `contentid`) |
| 대조 결과 | 기존과 중복 499건, 신규 1건(서울 송파구), 군산 신규 0건 |
| 반영 | 장소로 등록하지 않음. 행별 판정은 `data/review/tourist_spots_all_dedup.csv` |

### 군산시 공영주차장

| 항목 | 내용 |
|---|---|
| 파일 | 입력 `data/normalized/parking_gunsan_normalized.csv` → 정제 `data/clean/parking.csv` (176행) |
| PK | `content_id`(=`parking_id`). `source_id`(주차장관리번호)는 4개 번호가 중복되어 PK로 쓰지 않음 |
| 연결키 | K1 `area_code`, K2 `lat`·`lng`, K3 `addr`, K4 `k4_data_ref_date_iso`·운영시각, K5 `k5_skos_concept_id`(노외·노상) |
| 서비스 속성 | `parking_type`, `capacity`, `fee_type`, `open_days`, 운영시각 6종, `disabled_parking`, `manager_name`, `tel` |
| 한계 | 원시 파일·좌표계 선언·라이선스 없음. 요금은 유료 2곳도 비어 있음. 실시간 주차 대수 없음 |
| 관계 후보 | `data/mapped/parking_nearby_candidates.csv`: 장소별 반경 300m 이내 최대 3곳. 직선거리 후보일 뿐 전용 주차장이 아님 |

---

## 17. 재현성 및 검증 결과

```
py -I -X utf8 scripts/clean/run_all.py
py -I -X utf8 scripts/clean/09_validate.py
py -I -X utf8 scripts/clean/10_build_reports.py
```

검증 26개 항목: PASS 21, FAIL 0, BLOCKED 5.

| ID | 검증 항목 | 결과 | 근거 |
|---|---|---|---|
| V01 | Raw·입력 파일 SHA-256 불변 | PASS | 실행 전후 해시 동일 18/18; git 추적 원본·정규화·매핑 변경 0건(P4 산출물 3개 제외) [] |
| V02 | 법정동코드 10자리·원본 일치 | PASS | 정규화 20561행, 고유 20561, 원본 20561행; 군산 140행 |
| V03 | 현존·폐지 코드 구분 | BLOCKED | 원천에 폐지여부 컬럼이 없어 폐지 코드 이력을 확인할 수 없음. code_status={'active_presumed': 20561} |
| V04 | 구 전라북도 군산 코드(4513…) 제거 | PASS | 정제 셀 0건, 코드 대입 스크립트 [], 코드표 45계열 0건 |
| V05 | K1 매칭 수준·성공률 산출 | PASS | 코드표에 없는 area_code 0건; EXACT↔상세코드 불일치 0건; 매처 단위시험 17/17 통과 [] |
| V05b | R04f 원천 법정동 시군구 코드 보완 범위 | PASS | 보완 1행 ['2929425']; 조건 위반 []; 보완 밖 행의 주소 판정 불일치·누락 []; 주소·원천 시군구 비교 가능 행 일치 514 / 불일치 0 |
| V06 | K2 좌표 보유율과 CRS 확인율 분리 | PASS | Foodservice CRS 선언 확인 0건(미확인이므로 0이어야 함); routable 범위 밖 0건 |
| V07 | K3 주소 정규화·실패 로그 | PASS | 주소 유형 미분류 0건; K1 상세 미확정 로그 6553행(장소 6231) |
| V08 | K4 Foodservice 날짜 파싱 수정 | PASS | LAST_UPDT_DTM 실패 0/5975(수정 전 5,967/5,967); 원본과 값 불일치 0건; ISO 형식 위반 0건; 임의 시간대 0건; 파서 회귀시험 10/10 |
| V09 | K5 실제 분류 매핑 | PASS | 미매핑(JDT:unmapped/other) 0/6667; 매핑표에 없는 개념 0건 |
| V10 | Foodservice 좌표 결측 업소 보존 | PASS | 원시 18404 = 정제 5975 + 범위 밖 12429 + 주소 범위 보류 0; 정제 주소 전부 군산시; 위치계산 가능 5967; 좌표 보류 8건 전부 정제 결과에 존재 |
| V11 | 추가 관광명소 중복 검증 | PASS | {'DUPLICATE_OF_TOURAPI': 499, 'NEW_OUT_OF_SCOPE': 1}; tour_spots 식별자 집합 = 군산 필터본 330건(관광명소 500건에서 장소 추가 없음) |
| V12 | 주차장 PK·주소·좌표·분류 | PASS | 176행, PK 고유 176; 좌표 유효 175; 관리번호 중복 행 8 |
| V13 | 기존 192건 매칭 상태 보존 | PASS | {'CONFIRMED': 141, 'HIGH_CONFIDENCE': 40, 'REVIEW': 6, 'NO_MATCH': 4, 'AMBIGUOUS': 1}; 원본 파일 git 변경 없음; 주차장 근접 8499행 전부 CANDIDATE |
| V14 | 전체 건수 정합(입력=정제+제외) | PASS | TourAPI 330=330+0; Accessibility 72=72+0; Foodservice 18404=5975+12429; PetTour 115=114+1; Parking 176=176+0 |
| V15 | 동일 입력 재실행 결정론 | PASS | 산출물 24개 재실행 후 해시 동일 24개 [] |
| V16 | 기존 수집·정규화·매핑 회귀 | PASS | 스크립트 77개 컴파일 실패 []; 기존 검증기 종료코드 {'scripts/mapping/03_validate_mapping.py': 0, 'scripts/accessibility/04_validate_accessibility.py': 0}; 기존 산출물 변경 0건 |
| V17 | TourAPI 군산 범위 완전성(원천→필터→정제 ID 대응) | PASS | 독립 도출 군산 330건(법정동 근거: data/raw/tourapi/tourapi_all.json(전국 원천); 주소는 정규화본; 구 지역코드는 원천, 원천이 없으면 정규화본), 필터본 330건, 정제본 330건; 누락 0 [], 범위 밖 포함 0 [], 중복 0; 근거 충돌 1건 ['2743296']은 review와 일치; 판정 파일·필터본·정제본 집합 일치 |
| V18 | Accessibility 군산 범위 완전성(원천→필터→정제 ID 대응) | PASS | 독립 도출 군산 72건(법정동 근거: data/raw/accessibility/accessibility_list.json(전국 원천); 주소는 정규화본; 구 지역코드는 원천, 원천이 없으면 정규화본), 필터본 72건, 정제본 72건; 누락 0 [], 범위 밖 포함 0 [], 중복 0; 근거 충돌 0건 []은 review와 일치; 판정 파일·필터본·정제본 집합 일치 |
| V19 | 상세정보 미수집 상태 보존·수집 대상 목록 | PASS | 반려동물 조회 115건 = 정제 114 + 범위 밖 review 1(정보 있음 4); 무장애 상세 받은 곳 27/72, 정규화본과 값 일치 예; 수집 대상 무장애 45·반려동물 216(기대 45·216) |
| V20 | 미검증 장소 자동 병합 0건 | PASS | 이번 실행의 신규 병합 0건(신규 TourAPI 216곳 중 병합 파일 등장 0); 기존 매칭 상태 변경 0건; 병합 파일 변경 없음; 참고: 기존 canonical_places.csv의 휴리스틱 병합 47건(그중 REVIEW·AMBIGUOUS 7건)은 사람 검토 전 상태로 남아 있으며 P4가 읽지 않음. S2-B2에서 감사용 LEGACY로 격리했고 공식 장소 마스터는 data/contract/places.csv |
| V21 | 정제본 기본키 중복·결측 0건 | PASS | tour_spots.csv 330행 중복·결측 0; accessibility.csv 72행 중복·결측 0; foodservice.csv 5975행 중복·결측 0; pet_tour.csv 114행 중복·결측 0; parking.csv 176행 중복·결측 0; foodservice_routable.csv -행 중복·결측 0 |
| B01 | Foodservice 좌표계 공식 확인 | BLOCKED | 원천(식품안전나라) CRS 선언 문서 미확보. 값 범위와 이름 일치 쌍 거리로만 정합 확인 |
| B02 | 주차장 좌표계 공식 확인 | BLOCKED | 입력 파일·메타데이터에 CRS 선언 없음. 원시 파일과 표준데이터 명세 확인 필요 |
| B03 | 공식 도로명주소 검증(K3) | BLOCKED | 주소 API 인증키 없음(.env에 관광·식품안전 키만 존재) |
| B04 | 도로명만 있는 주소의 상세 법정동(K1) | BLOCKED | 도로명→법정동은 주소 API 또는 경계 데이터가 있어야 확정 가능 |

---

## 18. 미완료 사항 및 후속 단계

| 항목 | 상태 | 필요 조건 |
|---|---|---|
| 도로명만 있는 주소의 상세 법정동(K1) | 시군구·읍면까지만 기록 | 도로명주소 API 인증키 또는 법정동 경계 데이터 |
| Foodservice·주차장 좌표계 | 값 범위만 호환 | 원천의 좌표계 선언 문서 |
| 공식 도로명주소 검증(K3) | 미수행 | 도로명주소 API 인증키 |
| 법정동코드 폐지 이력 | 확인 불가 | 폐지 코드가 포함된 코드표 |
| K5 외부 표준 연결 | 자체 체계만 | 외부 분류 코드표 |
| HIGH_CONFIDENCE 40 · REVIEW 6 · AMBIGUOUS 1 | 상태 유지(자동 승격 없음) | 사람의 검토 |
| Place Master · Knowledge Graph | 미구현 | 다음 주차 |

다음 단계에 넘기는 입력: `data/clean/` 6개 파일, `docs/data_audit/place_match_candidates.csv`(192건), `data/mapped/parking_nearby_candidates.csv`, `data/normalized/beopjeongdong_normalized.csv`, `data/metadata/datasets.csv`.

---

**제출 파일**: `docs/data_design/12_notion_submission_summary.md` · HTML `docs/data_design/12_notion_submission_summary.html`
**정제 규칙서**: `docs/cleaning_rules.md` · **조치 보고서**: `docs/data_audit/p4_remediation_report_2026-10-13.md`
**파이프라인**: `scripts/clean/run_all.py` · **실행 절차**: `.claude/skills/jdt-p4-clean/SKILL.md`
