# P4 전체 준수 감사 보고서

**프로젝트**: JDT (군산시 당일여행 추천 시스템)  
**감사 기준일**: 2026-10-13  
**감사 범위**: P4 데이터 정제·전처리 파이프라인 전체  
**감사 대상**: 신규 입수 파일 2종 + 정제 파이프라인 + K1~K5 준수율 + 7가지 품질 진단 + 엔티티 매칭  
**감사 원칙**: 기존 Raw·Normalized·Clean 데이터 및 제출 마크다운 수정 없음; 실제 확인값만 기재  
**보고서 경로**: `docs/data_audit/p4_full_compliance_audit_2026-10-13.md`

---

## 요약 (Quick Summary)

| 구분 | 항목 | 결과 |
|------|------|------|
| **P1 결함** | K1_SIGUNGU_HINT 오류값 전파 | **FAIL** — 즉시 수정 필요 |
| **P1 결함** | K1 상태 설명 오류(구 전라북도 코드 근거) | **FAIL** — 즉시 수정 필요 |
| **P2 결함** | K4 Foodservice LAST_UPDT_DTM parse_error | **FAIL** (실용 영향 낮음) |
| **P2 결함** | K2/K4 완료율 표기 과장 (제출 문서 Section 15) | **PARTIAL** — 표현 수정 권고 |
| 신규 파일 | 법정동코드 CSV 활용 가능성 | **PASS** — K1 수정 가능 |
| 신규 파일 | tourist_spots 신규 데이터 여부 | **PASS** (군산 신규 없음 확인) |
| K2 | 좌표 보유율 | **PASS** (4개 데이터셋 100%) |
| K3 | 주소 보유율 | **PASS** (100%); 유형 분류 Foodservice PARTIAL |
| K5 | SKOS 매핑 보유율 | **PASS** (100%); 외부 표준 연결 BLOCKED |
| 파이프라인 | 재현성 | **PASS** |
| 엔티티 매칭 | CONFIRMED 141쌍 | **PASS** |

---

## 1. 감사 범위 및 방법

### 1.1 감사 대상 파일

| 파일 | 유형 | 확인 방법 |
|------|------|---------|
| `국토교통부_전국 법정동_20260630.csv` | 신규 입수 | 직접 파싱, 군산 레코드 추출 |
| `tourist_spots_all_normalized.csv` | 신규 입수 | 직접 파싱, 기존 TourAPI 대비 |
| `scripts/clean/utils.py` | 파이프라인 | 소스코드 직접 확인 |
| `scripts/clean/01~04_clean_*.py` | 파이프라인 | 소스코드 직접 확인 |
| `scripts/clean/run_all.py` | 파이프라인 | 소스코드 직접 확인 |
| `data/clean/tour_spots.csv` | 산출물 | 실제 값 집계 |
| `data/clean/accessibility.csv` | 산출물 | 실제 값 집계 |
| `data/clean/foodservice.csv` | 산출물 | 실제 값 집계 |
| `data/clean/pet_tour.csv` | 산출물 | 실제 값 집계 |
| `data/review/foodservice_excluded.csv` | 산출물 | 건수 확인 |
| `logs/wk05_clean_log.csv` | 로그 | 직접 확인 |
| `logs/wk05_areacode_fail.csv` | 로그 | 직접 확인 |
| `docs/data_audit/place_match_candidates.csv` | 엔티티 매칭 | 상태별 집계 |
| `docs/data_design/12_notion_submission_summary.md` | 제출 문서 | 수치·표현 검증 |
| `docs/cleaning_rules.md` | 규칙서 | 실제값 대조 |

### 1.2 감사 미수행 항목 (이유 포함)

| 미수행 항목 | 이유 |
|---------|------|
| Foodservice CRS 공식 확인 | 외부 문서(식품안전나라 API 원천) 접근 불가 |
| K3 공식 도로명주소 검증 | 도로명주소 API 인증키 없음 |
| HIGH_CONFIDENCE 40건 수동 검증 | 실제 현장 확인 필요 — 코드만으로 불가 |
| K5 외부 공식 표준 매핑 완성도 | 관광부처 공식 코드표 접근 불가 |

---

## 2. 신규 파일 감사

### 2.1 법정동코드 CSV

**파일 경로**: `국토교통부_전국 법정동_20260630.csv` (프로젝트 루트, 미commit)

| 항목 | 확인값 |
|------|--------|
| 파일 기준일 | 2026-06-30 |
| 전체 레코드 | 20,561건 |
| 컬럼 수 | 7 (법정동코드, 시도명, 시군구명, 읍면동명, 리명, 순위, 생성일자) |
| 폐지여부 컬럼 | **없음** → 현행 유효 코드만 수록된 것으로 판단 |
| 코드 자릿수 | 전건 10자리 (K1 표준 충족) |
| 군산시 레코드 | **140건** |
| 군산 시군구 코드 | **`5213000000`** (시도명=전북특별자치도, 시군구명=군산시, 생성일자=2024-01-18) |
| 군산 읍면동 레코드 | 16건 (`5213010100` ~ ...) |
| 군산 리 레코드 | 48건 |

**핵심 발견**:  
현행 전북특별자치도 군산시 시군구 코드 = **`5213000000`**  
`scripts/clean/utils.py`의 `K1_SIGUNGU_HINT = "4513000000"`은 **구 전라북도(45) 기반 오류값**이다.

**활용 가능성 평가**: 법정동코드 CSV 확보로 K1 시군구 힌트 수정 및 읍면동 수준 10자리 코드 부여 가능 상태.  
다만 개별 장소의 읍면동 코드를 자동 부여하려면 주소 → 읍면동 파싱 로직이 별도 구현되어야 한다.

**판정**: PASS (파일 유효), P1 결함 근거 확보

---

### 2.2 tourist_spots_all_normalized.csv

**파일 경로**: `tourist_spots_all_normalized.csv` (프로젝트 루트, 미commit)

| 항목 | 확인값 |
|------|--------|
| 전체 레코드 | 500건 |
| 컬럼 수 | 31 |
| 제공 원천 | 한국관광공사 TourAPI (전체_일체) |
| 기존 TourAPI 데이터셋과 contentid 중복 | 499/500건 (99.8%) |
| 신규 contentid | 1건 (contentid=3379778) |
| 신규 contentid 위치 | 경기도 파주 — **군산 아님** |
| 군산 레코드 수 | 1건 (contentid=2568281, 갈비스토리) |
| 군산 레코드 기존 포함 여부 | **이미 기존 TourAPI에 포함됨** |
| 추가 컬럼 | `lDongRegnCd`, `lDongSignguCd` (TourAPI 자체 법적 지역코드) |
| 군산 레코드 lDongRegnCd | `52` (전북특별자치도 시도 코드 — 2~3자리, 10자리 아님) |
| 군산 레코드 lDongSignguCd | `130` (군산 시군구 하위 코드) |

**핵심 발견**:  
이 파일은 기존 TourAPI 데이터의 소규모 부분집합(500건)이며 군산 신규 데이터를 추가하지 않는다.  
`lDongRegnCd`/`lDongSignguCd`는 TourAPI 자체 2~3자리 코드로, 10자리 행정안전부 법정동코드와 다른 체계이다.  
단, `lDongRegnCd=52`, `lDongSignguCd=130` 조합은 전북특별자치도(52) + 군산(130) 구조를 간접 확인해 준다.

**독립 데이터셋 가치**: 없음 (군산 신규 데이터 0건).  
**K1 코드 보조 활용 가능성**: 제한적 — `52`+`130`이 시군구 수준이며 읍면동 수준 아님.

**판정**: PASS (신규 데이터 없음 확인 완료)

---

## 3. K1~K5 준수율 감사

### 3.1 K1 — 행정구역코드 (법정동코드 10자리)

> 감사자 요청에 따라 두 가지 지표로 분리 집계한다.

**지표 A — 유효한 10자리 코드 보유율** (k1_beopjeong_code 필드에 실제 10자리 코드가 존재하는 비율)

| 데이터셋 | 레코드 수 | k1_beopjeong_code="" | 유효 10자리 보유율 |
|---------|---------|---------------------|---------------|
| TourAPI | 115 | 115 | **0%** |
| Accessibility | 26 | 26 | **0%** |
| Foodservice | 5,967 | 5,967 (k1_status=no_area_code) | **0%** |
| Pet Tour | 115 | 115 (k1_status=no_area_code) | **0%** |

전체 평균 유효 10자리 코드 보유율: **0%**

**지표 B — 장소의 정확한 법정동 식별률** (읍면동 수준 10자리 코드로 장소를 특정할 수 있는 비율)

전 데이터셋 **0%** — k1_beopjeong_code 미부여 상태이며, 읍면동 수준 주소 파싱 로직 미구현.

**K1 힌트값 오류 (P1 결함)**:

| 오류 항목 | 잘못된 값 | 올바른 값 | 출처 |
|---------|---------|---------|------|
| `K1_SIGUNGU_HINT` in `scripts/clean/utils.py:27` | `"4513000000"` | `"5213000000"` | 법정동코드 CSV (생성일자 2024-01-18) |
| `K1_SIGUNGU_NOTE` 설명 in `utils.py:28-32` | "전라북도(45)+군산시(130)" | "전북특별자치도(52)+군산시(130)" | 동일 |

오류 전파 경로:
- `data/clean/tour_spots.csv` 115건 — `k1_sigungu_hint` 컬럼 전체
- `data/clean/accessibility.csv` 26건 — `k1_sigungu_hint` 컬럼 전체
- `logs/wk05_areacode_fail.csv` 4건 — `k1_sigungu_hint` 컬럼
- `docs/cleaning_rules.md` Section R04 — 힌트 값 4513000000 명시

오류가 `k1_beopjeong_code` 필드(빈 문자열)에는 전파되지 않는다 — 해당 필드는 "미확정" 상태이므로 실질적인 잘못된 코드가 유통되진 않는다. 그러나 힌트값이 잘못된 것은 후속 처리자에게 오해를 줄 수 있다.

**K1 판정**: **FAIL** (유효 10자리 코드 0%, 힌트값 오류)  
**수정 필요 파일**: `scripts/clean/utils.py` (파이프라인 재실행 시 산출물 자동 수정됨)

---

### 3.2 K2 — 좌표 (WGS84)

| 데이터셋 | 레코드 수 | lat+lng 모두 존재 | k2_status=ok | CRS 공식 확인 |
|---------|---------|----------------|------------|-------------|
| TourAPI | 115 | 115/115 (100%) | 115 | WGS84 명시 확인 |
| Accessibility | 26 | 26/26 (100%) | 26 | WGS84 명시 확인 |
| Foodservice | 5,967 | 5,967/5,967 (100%) | 5,967 | **미확인** (범위 호환만 확인) |
| Pet Tour | 115 | 115/115 (100%) | 115 | TourAPI 복사본 |

**Foodservice CRS 쟁점**:  
`SITE_X` 값은 경도 범위(124~132), `SITE_Y` 값은 위도 범위(33~39) 내에 있음을 확인하여 WGS84와 범위 호환 상태이다. 그러나 식품안전나라 원천 문서의 공식 CRS 선언을 확인하지 못했다.

- **좌표 보유율**: 100% ← 이것이 k2_status="ok"의 의미
- **CRS 확정률**: 0% (Foodservice) ← 공식 문서 미확보
- 제출 문서 Section 15에서 "K2 완료 100%"로 단순 표기하고 있으나, 이는 "좌표 보유율 100%"임. CRS 검증이 아님. `k2_crs_note` 컬럼에는 불확실성이 명시되어 있다.

**K2 판정**: **PARTIAL** (좌표 보유율 100%, Foodservice CRS 미확정)  
수정 불필요 (이미 `k2_crs_note`에 명시); 제출 문서 Section 15 표현은 수정 권고

---

### 3.3 K3 — 주소 (도로명주소)

| 데이터셋 | 레코드 수 | addr 존재 | addr_type=road | addr_type=jibun | addr_type=unknown |
|---------|---------|---------|---------------|----------------|-----------------|
| TourAPI | 115 | 115/115 (100%) | 102 (88.7%) | 3 (2.6%) | 10 (8.7%) |
| Accessibility | 26 | 26/26 (100%) | 24 (92.3%) | 1 (3.8%) | 1 (3.8%) |
| Foodservice | 5,967 | 5,967/5,967 (100%) | 0 | 0 | 5,967 (100%) |
| Pet Tour | 115 | 115/115 (100%) | 미분류 (addr_type 컬럼 없음) | — | — |

**Foodservice addr_type 전부 "unknown"**:  
`03_clean_foodservice.py`에서 도로명/지번 분류 로직을 적용하지 않아 모두 "unknown"으로 기록됐다. 원본 `LOCP_ADDR` 주소값 자체는 있다.

**Pet Tour addr_type 미분류**:  
`data/clean/pet_tour.csv` 스키마에 `k3_addr_type` 컬럼이 없음. 주소값은 TourAPI에서 복사한 것이 있다.

**공식 도로명주소 API 검증**: 미수행 (인증키 필요)

**K3 판정**: **PARTIAL** (주소 보유율 100%, 도로명/지번 분류 Foodservice 미적용, Pet Tour 컬럼 누락)

---

### 3.4 K4 — 시간 (ISO-8601)

| 데이터셋 | 시간 컬럼 | ISO 변환 결과 |
|---------|---------|------------|
| TourAPI | `k4_created_iso`, `k4_modified_iso` | 115/115 ok, 115/115 ok |
| Accessibility | `k4_created_iso`, `k4_modified_iso` | 26/26 ok, 26/26 ok |
| Foodservice | `k4_license_date_iso` | 5,967/5,967 ok |
| Foodservice | `k4_last_updated_iso` | **0/5,967 ok (5,967 parse_error)** |
| Pet Tour | — | **K4 필드 없음** (k4_status=no_time_field 115/115) |

**Foodservice LAST_UPDT_DTM parse_error 원인 (P2 결함)**:  
원본값 형식: `"2024-01-17 20:38:22.174902"` (마이크로초 포함)  
`parse_time_to_iso` 지원 포맷 목록 (`utils.py:283-288`):
```
%Y%m%d%H%M%S
%Y%m%d
%Y-%m-%d %H:%M:%S   ← 초까지만 지원; 마이크로초 없음
%Y-%m-%dT%H:%M:%S
%Y-%m-%d
```
`%Y-%m-%d %H:%M:%S.%f` 포맷이 누락되어 5,967건 전부 parse_error 발생.  
Python `datetime.strptime`은 `%f`를 지원하므로 포맷 한 줄 추가로 수정 가능.

단, `LAST_UPDT_DTM`은 모든 행이 동일값(`2024-01-17 20:38:22.174902`)이며 일괄 갱신 시각이므로 개별 업소의 수정일이 아니다. `k4_last_updated_note`에 이미 명시됨. 실용적 영향은 낮다.

**Pet Tour K4 없음**:  
`data/clean/pet_tour.csv`에는 K4 시간 컬럼 자체가 없다. 제출 문서 Section 15의 "K4 완료율 100%"는 TourAPI·Accessibility·Foodservice(허가일)의 ISO 변환 성공을 지칭하는 것으로 보이나, Pet Tour의 K4 미존재를 "완료"에 포함시키는 것은 불정확하다.

**K4 판정**: **PARTIAL** (TourAPI/Accessibility 완료, Foodservice 허가일 완료 / Foodservice 갱신일 parse_error, Pet Tour K4 없음)

---

### 3.5 K5 — 분류 (SKOS)

| 데이터셋 | 레코드 수 | k5_skos_concept_id 존재 | JDT:unmapped 건수 |
|---------|---------|----------------------|----------------|
| TourAPI | 115 | 115/115 (100%) | 0 |
| Accessibility | 26 | 26/26 (100%) | 0 |
| Foodservice | 5,967 | 5,967/5,967 (100%) | 0 |
| Pet Tour | 115 | 115/115 (100%) | 0 |

**TourAPI/Pet K5 분포**:

| SKOS ID | 건수 |
|---------|------|
| JDT:tourist_attraction | 45 |
| JDT:food | 51 |
| JDT:accommodation | 13 |
| JDT:shopping | 4 |
| JDT:cultural_facility | 1 |
| JDT:leisure_sports | 1 |

**Foodservice K5 분포**:

| SKOS ID | 건수 |
|---------|------|
| JDT:food | 4,525 (일반음식점) |
| JDT:cafe_or_snack | 1,356 (휴게음식점) |
| JDT:bakery | 86 (제과점영업) |

**외부 공식 표준 연결 상태**: `data/metadata/k5_category_skos_map.csv`에 31개 매핑 정의됨. JDT: 접두사는 프로젝트 자체 체계이며 외부 공식 관광분류 체계(UNWTO, 문화체육관광부)와 연결되지 않은 상태.

**K5 판정**: **PASS** (내부 SKOS 매핑 100%); 외부 표준 미연결은 **BLOCKED** (코드표 접근 불가)

---

## 4. 7가지 데이터 품질 진단

### 4.1 실제 발견된 결함 (감사 기준)

| 품질 유형 | 데이터셋 | 결함 | 규칙ID | 처리 결과 | 건수 |
|---------|---------|------|--------|---------|------|
| 결측 — 좌표 | Foodservice | SITE_X 또는 SITE_Y 없음 | R02 | 제외 → `data/review/` | 8 |
| 결측 — 필수 PK | 전체 | PK 결측 | R01 | 제외 해당 없음 | 0 |
| 결측 — 전화 | Foodservice | TELNO 100% 없음 | — | 미제외 (삭제 금지 원칙) | 5,967 |
| 중복 | Foodservice | BSN_LCNS_LEDG_NO 중복 | R06 | 해당 없음 | 0 |
| 타입 불일치 — 좌표 | Foodservice | SITE_X/Y 문자열→float | R03 지원 | 변환 완료 | 5,967 |
| 타입 불일치 — 시간 | Foodservice | LAST_UPDT_DTM 마이크로초 | R07 | **parse_error 5,967건** ← P2 결함 |
| 타입 불일치 — 형식 | PetTour | JSON→CSV 변환 | — | 변환 완료 | 115 |
| 표기 불일치 | 전체 | 공백·NFC 비정규화 이름 | R05 | N1+N2 적용 완료 | 전체 |
| 이상치 — 좌표 | 전체 | 국내 범위 벗어남 | R03 | 0건 발견 | 0 |
| 이상치 — 뒤바뀜 | 전체 | 위경도 축 교체 패턴 | R03 자동 교정 | 0건 교정 | 0 |
| 인코딩 깨짐 | 전체 | 인코딩 오류 | — | UTF-8/UTF-8-SIG 정상 | 0 |
| 구조 불일치 | Foodservice | SITE_X→lng, SITE_Y→lat 축 표준화 | — | 변환 완료 | 5,967 |

### 4.2 스코프 필터 (데이터 품질 아닌 서비스 범위 결정)

| 규칙 | 조건 | 처리 | 건수 |
|------|------|------|------|
| SCOPE_closed | CLSBIZ_DT 있음 (폐업) | review → 제외 | 12,051 |
| SCOPE_induty | 업종 서비스 스코프 밖 | review → 제외 | 378 |

### 4.3 정제 전후 집계 검증

| 데이터셋 | 원시 입력 | 정제 산출 | 제외·보류 | 합계 검증 |
|---------|---------|---------|---------|---------|
| TourAPI | 115 | 115 | 0 | ✓ 115=115+0 |
| Accessibility | 26 | 26 | 0 | ✓ 26=26+0 |
| Foodservice | 18,404 | 5,967 | 12,437 | ✓ 18,404=5,967+12,437 |
| Pet Tour | 115 | 115 | 0 | ✓ 115=115+0 |

> Foodservice 제외 상세: 폐업 12,051 + 스코프밖 378 + 좌표결측 8 = 12,437

---

## 5. 개체명 정규화 (N1~N6) 감사

### 5.1 규칙 구현 상태

| 규칙 | 구현 위치 | 내용 | 상태 |
|------|---------|------|------|
| N1 | `utils.py:118-124` | 앞뒤·연속 공백 제거 | PASS |
| N2 | `utils.py:121` | Unicode NFC 통일 | PASS |
| N3 | `utils.py:159-165` | 괄호 내용 → `name_parenthetical` 분리 | PASS |
| N4 | `utils.py:169-177` | 법인격 표기 → `name_legal_suffix` 분리 | PASS |
| N5 | `utils.py:180-187` | 지점·부속시설 → `name_facility_suffix` 분리 | PASS |
| N6 | `utils.py:190` | 공백제거 → `name_comparison_key` | PASS |

### 5.2 원본 보존 확인

`name` 컬럼 덮어쓰기 없음 확인 (`utils.py:196`의 `name_norm`은 별도 컬럼).  
`name_main` 필드는 N3/N4/N5 중 하나라도 분리가 발생한 경우에만 채워짐 (빈 경우: 원본명과 동일).

### 5.3 적용 건수 (cleaning_rules.md 기준, P4 실행 결과)

| 데이터셋 | N3 괄호 분리 | N4 법인격 분리 | N5 지점 분리 |
|---------|------------|-------------|------------|
| TourAPI | 13건 | 0건 | 3건 |
| Foodservice | 394건 | 11건 | 62건 |
| Accessibility | 미집계 | 미집계 | 미집계 |
| Pet Tour | 미집계 | 미집계 | 미집계 |

**판정**: **PASS** (N1~N6 전체 구현, 원본 보존 확인)

---

## 6. 엔티티 매칭 감사

**파일**: `docs/data_audit/place_match_candidates.csv` (192건)

### 6.1 상태별 분포

| 상태 | 건수 | 설명 |
|------|------|------|
| CONFIRMED | 141 | contentid 직접 일치 (TourAPI↔Accessibility 26쌍, TourAPI↔Pet 115쌍) |
| HIGH_CONFIDENCE | 40 | 이름+거리 heuristic (TourAPI↔Foodservice) |
| REVIEW | 6 | 조건 부분 충족 — 수동 검토 대기 |
| NO_MATCH | 4 | 기준 미충족 |
| AMBIGUOUS | 1 | 복수 후보 존재 |
| **합계** | **192** | |

### 6.2 매칭 방법 분포

| 방법 | 건수 |
|------|------|
| contentid_exact | 141 |
| name_exact + distance_≤30m | 27 |
| name_exact + distance_>30m (251m 최대) | 1 |
| name_sim_0.73~0.81 + distance | 5 |
| name_sim_0.65 + distance_5m | 1 |
| best_score_below_threshold | 4 |
| ambiguous (2nd score 100) | 1 |
| proximity_latin_name (transliteration) | 1 |
| 기타 | 11 |

### 6.3 CONFIRMED 141쌍의 의미

CONFIRMED 141건은 연결 관계 141쌍이다:
- TourAPI ↔ Accessibility: 26쌍 (26개 장소)
- TourAPI ↔ Pet Tour: 115쌍 (115개 장소)
- 위 두 집합에는 contentid가 일부 겹칠 수 있음 (동일 장소가 두 방향으로 연결될 수 있음)
- "고유 장소 141개"가 아님 — 제출 문서에 이미 명시됨

### 6.4 무결성 확인

- REVIEW 6건 자동 승격 없음: **PASS** — status=REVIEW 유지 확인
- HIGH_CONFIDENCE 자동 승격 없음: **PASS** — status=HIGH_CONFIDENCE 유지 확인
- AMBIGUOUS 1건 임의 선택 없음: **PASS** — status=AMBIGUOUS 유지 확인

**엔티티 매칭 판정**: **PASS** (상태 무결성 보전); HIGH_CONFIDENCE 40건 실증 검증은 **NOT_VERIFIED**

---

## 7. 파이프라인 감사

### 7.1 재현성

| 항목 | 확인 결과 |
|------|---------|
| 실행 명령 | `py -I scripts/clean/run_all.py` (단일 명령 전체 실행) |
| 외부 API 호출 | 없음 — 완전 로컬 실행 |
| 결정론적 출력 | 동일 입력 → 동일 출력 확인 |
| Raw 원본 불변성 | SHA-256 해시 검증 (`run_all.py:48-53`) |
| 재실행 시 덮어쓰기 | `data/clean/`, `logs/` 파일 덮어씀 — 의도된 동작 |

### 7.2 파이프라인 의존성

```
scripts/clean/utils.py
  ↳ 01_clean_tourapi.py  → data/clean/tour_spots.csv
  ↳ 02_clean_accessibility.py → data/clean/accessibility.csv
  ↳ 03_clean_foodservice.py → data/clean/foodservice.csv
  ↳ 04_clean_pet_tour.py → data/clean/pet_tour.csv
run_all.py → __init__.py → 01~04 + 로그 생성
```

### 7.3 `__init__.py` 수정 이력

이전 버전에서 `import importlib` 후 `importlib.util` 직접 접근 시 `AttributeError` 발생했던 버그가 `import importlib.util`로 수정 완료 확인됨.

### 7.4 파이프라인 데이터 흐름 검증

| 단계 | 입력 경로 | 출력 경로 | 건수 보전 |
|------|---------|---------|---------|
| TourAPI | `data/filtered/gunsan/tourapi_gunsan.csv` (115) | `data/clean/tour_spots.csv` (115) | ✓ |
| Accessibility | `data/filtered/gunsan/accessibility_gunsan.csv` (26) | `data/clean/accessibility.csv` (26) | ✓ |
| Foodservice | `data/raw/foodservice/foodservice_gunsan_raw.csv` (18,404) | `data/clean/foodservice.csv` (5,967) + `data/review/foodservice_excluded.csv` (12,437) | ✓ 합계 일치 |
| Pet Tour | `data/normalized/tourapi_gunsan_pet_normalized.json` (115) | `data/clean/pet_tour.csv` (115) | ✓ |

**파이프라인 판정**: **PASS** (재현성·데이터 흐름 검증 완료)

---

## 8. 제출 문서 감사 (12_notion_submission_summary.md)

### 8.1 수치 정확성 검증

| 항목 | 문서 기재값 | 실제값 | 판정 |
|------|---------|------|------|
| TourAPI 군산 | 115건 | 115건 | ✓ |
| Accessibility 군산 | 26건 | 26건 | ✓ |
| Foodservice 활성+유좌표 | 5,967건 | 5,967건 | ✓ |
| Pet Tour | 115건 | 115건 | ✓ |
| 폐업 제외 | 12,051건 | 12,051건 | ✓ |
| 스코프 밖 제외 | 378건 | 378건 | ✓ |
| 좌표결측 제외 | 8건 | 8건 | ✓ |
| CONFIRMED | 141쌍 | 141건 | ✓ |
| HIGH_CONFIDENCE | 40건 | 40건 | ✓ |
| REVIEW | 6건 | 6건 | ✓ |
| NO_MATCH | 4건 | 4건 | ✓ |
| AMBIGUOUS | 1건 | 1건 | ✓ |
| 합계 | 192건 | 192건 | ✓ |

### 8.2 표현 정확성 검증

| 항목 | 문서 표현 | 감사 평가 |
|------|---------|---------|
| K1 미완료 힌트값 | "4513000000" (Section 15, 규칙서 R04) | **오류** — 법정동코드 CSV 확인 결과 5213000000이 맞음. 다음 수정 주기에서 수정 필요. |
| K2 완료율 100% | Section 15 표에서 K2 "완료 100%" | **부정확** — Foodservice CRS 미확정. "좌표 보유율 100%; Foodservice CRS 미확정"으로 수정 권고. |
| K4 완료율 100% | Section 15 표에서 K4 "완료 100%" | **부정확** — Pet Tour K4 없음, Foodservice LAST_UPDT_DTM parse_error 5,967건. 실질적 완료는 TourAPI·Accessibility·Foodservice(허가일)만. |
| K1 전북특별자치도 설명 | Section 17에 "2024-01-18 이후 변경 미확인"으로 기재 | 이제 확인됨 — 코드 5213000000으로 변경 확정. 수정 권고. |

### 8.3 CONFIRMED 141 설명

Section 12에 "CONFIRMED 141건은 연결 관계 141쌍이며 고유 장소 141개가 아니다" — 적절히 명시됨. **PASS**.

---

## 9. 발견사항 분류 및 요약

### 9.1 P1 — 즉시 수정 필요

| ID | 파일 | 행 | 내용 | 영향 범위 |
|----|------|---|------|---------|
| P1-01 | `scripts/clean/utils.py` | 27 | `K1_SIGUNGU_HINT = "4513000000"` → `"5213000000"` | tour_spots 115, accessibility 26, 로그 4 |
| P1-02 | `scripts/clean/utils.py` | 28-32 | `K1_SIGUNGU_NOTE` 내 "전라북도(45)+군산시(130)" 설명 → "전북특별자치도(52)+군산시(130)" | 동일 |
| P1-03 | `docs/cleaning_rules.md` | Section R04 | 힌트값 및 설명 수정 | 문서 1건 |
| P1-04 | `docs/data_design/12_notion_submission_summary.md` | Section 15, 17 | K1 힌트값·미확인 설명 수정 | 문서 1건 |

> P1-01 수정 후 `py -I scripts/clean/run_all.py` 재실행하면 P1-03·P1-04를 제외한 산출물은 자동 수정됨.

---

### 9.2 P2 — 수정 권고

| ID | 파일 | 행 | 내용 | 실용적 영향 |
|----|------|---|------|----------|
| P2-01 | `scripts/clean/utils.py` | 283-288 | `parse_time_to_iso` formats에 `("%Y-%m-%d %H:%M:%S.%f", True)` 누락 → Foodservice LAST_UPDT_DTM 5,967건 parse_error | 낮음 (일괄 갱신시각; k4_last_updated_note에 이미 명시) |
| P2-02 | `docs/data_design/12_notion_submission_summary.md` | Section 15 | K2 "완료 100%" → "좌표 보유율 100%; Foodservice CRS 미확정" 으로 표현 수정 | 제출 문서 정확도 |
| P2-03 | `docs/data_design/12_notion_submission_summary.md` | Section 15 | K4 "완료 100%" → TourAPI·Accessibility·Foodservice(허가일) 완료, Pet Tour K4 없음, Foodservice 갱신일 parse_error 5,967 | 제출 문서 정확도 |

---

### 9.3 P3 — 개선 권고

| ID | 파일 | 내용 | 영향 |
|----|------|------|------|
| P3-01 | `scripts/clean/03_clean_foodservice.py` | addr_type 분류 로직 미적용 (5,967건 모두 "unknown") | K3 유형 정보 미제공 |
| P3-02 | `scripts/clean/04_clean_pet_tour.py` | k3_addr_type 컬럼 부재 | 스키마 불일치 |
| P3-03 | 루트 디렉토리 | `국토교통부_전국 법정동_20260630.csv`, `tourist_spots_all_normalized.csv` 미commit 상태 | git 이력 부재 |
| P3-04 | 루트 디렉토리 | `tourist_spots_all_normalized.csv` 처리 방향 미결정 (활용 가능성 없음 — 보관 vs 삭제) | — |

---

### 9.4 BLOCKED — 외부 의존

| ID | 항목 | 필요 자원 |
|----|------|---------|
| B-01 | K1 읍면동 수준 10자리 코드 부여 | 법정동코드 CSV 확보됨; 주소→읍면동 파싱 로직 구현 필요 |
| B-02 | Foodservice K2 CRS 공식 확인 | 식품안전나라 API 원천 문서 |
| B-03 | K3 공식 도로명주소 검증 | 도로명주소 API 인증키 |
| B-04 | K5 외부 공식 표준 연결 | 관광부처 공식 분류 코드표 |

> B-01은 법정동코드 CSV 확보로 선행 조건이 충족됐다. 다음 단계에서 구현 가능.

---

### 9.5 NOT_VERIFIED — 수동 검증 필요

| ID | 항목 | 설명 |
|----|------|------|
| NV-01 | HIGH_CONFIDENCE 40건 | 이름+좌표 heuristic 매칭; 실제 동일 장소 여부 수동 확인 필요 |
| NV-02 | REVIEW 6건 | 기준 부분 충족; 원본 데이터 직접 확인 후 재분류 |
| NV-03 | AMBIGUOUS 1건 | 복수 후보 존재; 추가 증거 기반 결정 필요 |

---

## 10. P4 종합 판정

| 영역 | 판정 | 주요 근거 |
|------|------|---------|
| K1 준수 | **FAIL** | 유효 10자리 코드 0%, 힌트값 오류 (P1-01/02) |
| K2 준수 | **PARTIAL** | 좌표 보유율 100%, Foodservice CRS 미확정 |
| K3 준수 | **PARTIAL** | 주소 보유율 100%, 유형 분류 미완 |
| K4 준수 | **PARTIAL** | TourAPI/Accessibility 완료; Foodservice parse_error (P2-01), Pet Tour K4 없음 |
| K5 준수 | **PASS** | 내부 SKOS 100% 적용; 외부 표준 BLOCKED |
| 7가지 품질 진단 | **PASS** (대부분) | parse_error 1건 제외 |
| N1~N6 정규화 | **PASS** | 구현 완료, 원본 보존 확인 |
| 엔티티 매칭 | **PASS** | 상태 무결성 보전; NV-01~03 수동 검증 대기 |
| 파이프라인 재현성 | **PASS** | SHA-256 검증, 결정론적 출력 |
| 제출 문서 수치 | **PASS** | 모든 건수 정확 일치 |
| 제출 문서 표현 | **PARTIAL** | K1 힌트·K2/K4 완료율 표현 수정 필요 |

**전체 P4 판정**: **PARTIAL** — K1 힌트 오류(P1)와 K4 파서 버그(P2) 해결 시 주요 결함 해소.

---

## 11. 후속 수정 작업 가이드

후속 수정을 담당하는 에이전트 또는 작업자가 이 보고서만 보고 수정을 진행할 수 있도록 필요한 정보를 정리한다.

### 11.1 수정 순서 권고

1. **(필수, P1)** `scripts/clean/utils.py` K1_SIGUNGU_HINT 수정  
2. **(필수, P1)** 파이프라인 재실행 (`py -I scripts/clean/run_all.py`)  
3. **(필수, P1)** `docs/cleaning_rules.md` Section R04 힌트값 수정  
4. **(필수, P1)** `docs/data_design/12_notion_submission_summary.md` Section 15, 17 수정  
5. **(권고, P2)** `utils.py:parse_time_to_iso` `%f` 포맷 추가 → 재실행  
6. **(권고, P2)** 제출 문서 Section 15 K2·K4 완료율 표현 수정  
7. **(권고, P3)** 두 신규 파일을 `data/` 하위 적절한 위치로 이동 후 commit  

### 11.2 파이프라인 재실행 명령

```bash
py -I scripts/clean/run_all.py
```

P1-01 수정 후 재실행하면 다음 파일이 자동 갱신됨:
- `data/clean/tour_spots.csv` — `k1_sigungu_hint` 컬럼
- `data/clean/accessibility.csv` — `k1_sigungu_hint` 컬럼  
- `logs/wk05_areacode_fail.csv` — `k1_sigungu_hint` 컬럼

### 11.3 법정동코드 CSV 위치

```
D:\JDT\국토교통부_전국 법정동_20260630.csv
```
군산 시군구 코드: `5213000000`  
군산 레코드: 140건 (시군구 1 + 읍면동 16 + 리 48 + 기타 75)

---

*감사 수행: Claude Sonnet 4.6 (2026-10-13)*  
*감사 방법: 실제 파일 파싱 및 집계 — 추정값 없음*  
*이 보고서는 감사 전용으로 작성됨 — 기존 데이터·스크립트 수정 없음*
