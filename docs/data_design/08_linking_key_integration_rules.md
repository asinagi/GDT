# 08 K1~K5 연결키별 통합 방법

**작성일**: 2026-10-13

---

## 수업 정의 (K1~K5)

| 연결키 | 의미 |
|--------|------|
| **K1** | 행정구역코드 |
| **K2** | 좌표 (위도/경도) |
| **K3** | 도로명주소 |
| **K4** | 시간/기준일/수정일/수집일 |
| **K5** | 분류/카테고리 |

> **주의**: 코드에 존재하는 `K1_name`, `K2_address`, `K3_latitude`, `K4_longitude`, `K5_category` 컬럼은  
> 수업 K1~K5 정의와 번호 체계가 다른 **구 임시 연결키 컬럼**이다.  
> 수업 정의 기준으로는: K2=좌표(latitude/longitude), K3=주소(address), K4=시간(created_time 등).

---

## 데이터셋별 K1~K5 컬럼 현황

| 연결키 | TourAPI | Accessibility | Foodservice | Pet | 통합 원칙 |
|--------|---------|--------------|------------|-----|---------|
| **K1** (행정구역코드) | `area_code` + `sigungu_code` | `area_code` + `sigungu_code` | **없음** | **없음** | TourAPI/Accessibility만; Foodservice·Pet은 K1 미보유 |
| **K2** (좌표) | `latitude`, `longitude` | `latitude`, `longitude` | `SITE_Y`(위도), `SITE_X`(경도) | `latitude`, `longitude` | Foodservice CRS 미확정 주의 |
| **K3** (도로명주소) | `address` | `address` | `LOCP_ADDR` | `address` | Foodservice 품질 불균일 주의 |
| **K4** (시간) | `created_time`, `modified_time` | `created_time`, `modified_time` | `PRMS_DT`, `LAST_UPDT_DTM` | — | 형식 상이 (YYYYMMDDHHmmss vs YYYYMMDD vs datetime) |
| **K5** (분류) | `normalized_category` (cat1-cat3 기반) | `normalized_category` (cat1-cat3 + lclsSystm1-3) | `INDUTY_NM` | `normalized_category` | 체계 상이 — 직접 매핑 불가 |

---

## K1 — 행정구역코드 처리

- TourAPI: `area_code`(광역시도 코드) + `sigungu_code`(시군구 코드). 전국 62.5% 결측 주의.
- Accessibility: `area_code` + `sigungu_code`. 전국 0% 결측 (TourAPI보다 우수).
- Foodservice: K1 해당 컬럼 없음. `INSTT_NM`(담당기관명)으로 시군구 추정 가능하나 코드 아님.
- Pet: K1 해당 컬럼 없음.

**통합 원칙**: K1은 군산 필터링(37+2)과 행정구역 기반 분석에만 사용. 연결 키로는 보조적 역할.

---

## K2 — 좌표 처리

- TourAPI/Accessibility/Pet: `latitude`(위도), `longitude`(경도). WGS84 확인.
- Foodservice: `SITE_Y`(위도 역할), `SITE_X`(경도 역할). 군산 0.71% 결측. **공식 CRS 미확인** — WGS84 범위와 호환하나 확정 불가.

**통합 원칙**:
- 좌표 기반 거리(m)를 매칭 보조 지표로 사용.
- Foodservice 좌표는 WGS84로 가정하고 사용하되, 공식 확인 전까지 "추정" 표기.
- 좌표 결측 시 K3(주소)로 대체 시도.

---

## K3 — 도로명주소 처리

- TourAPI: `address`. 전국 1.94% 결측; 군산 0%.
- Accessibility: `address`. 전국 0.01% 결측.
- Foodservice: `LOCP_ADDR`. 품질 불균일 — "전북특별자치도 군산시"만 기재된 레코드 존재.
- Pet: `address`. TourAPI에서 복사 (0% 결측).

**통합 원칙**:
- 도로명주소는 fuzzy matching 보조 지표로 사용.
- Foodservice LOCP_ADDR 품질 낮은 레코드는 K2(좌표) 중심으로 매칭.
- 주소 정규화: 공백 제거, 특수문자 정리.

---

## K4 — 시간 처리

| 데이터셋 | 컬럼 | 형식 | 의미 |
|---------|------|------|------|
| TourAPI | `created_time` | YYYYMMDDHHmmss | 최초 등록 |
| TourAPI | `modified_time` | YYYYMMDDHHmmss | 최종 수정 |
| Accessibility | `created_time`, `modified_time` | YYYYMMDDHHmmss | 동일 |
| Foodservice | `PRMS_DT` | YYYYMMDD | 허가일 |
| Foodservice | `LAST_UPDT_DTM` | YYYY-MM-DD HH:MM:SS | 일괄 갱신 (모든 행 동일) |
| Pet | — | — | 해당 컬럼 없음 |

**통합 원칙**:
- 시간 정보는 freshness 판단과 이력 관리에 사용.
- Foodservice `LAST_UPDT_DTM`은 개별 업소 수정일 아님 (일괄 갱신값) — freshness 지표로 부적합.

---

## K5 — 분류 처리

| 데이터셋 | 컬럼 | 체계 | 값 예시 |
|---------|------|------|--------|
| TourAPI | `normalized_category` | 8개 값 | food / accommodation / tourist_attraction 등 |
| TourAPI | `cat1`~`cat3` | A-코드 계층 | A01 / A0101 / A01011300 |
| Accessibility | `normalized_category` | 7개 값 | food / shopping 등 (travel_course 없음) |
| Accessibility | `lclsSystm1`~`3` | KorWithService2 전용 | SH / SH06 / SH060200 |
| Foodservice | `INDUTY_NM` | 3개 값 | 일반음식점 / 휴게음식점 / 제과점영업 |
| Pet | `normalized_category` | TourAPI 동일 | food / accommodation 등 |

**통합 원칙**:
- 서로 다른 분류 체계를 동일 체계로 취급하지 않는다.
- Foodservice는 food 카테고리 장소만 TourAPI와 매칭 대상 (shopping/accommodation 등 제외).
- 크로스 매핑 테이블은 별도 구성 필요 (미구현 **설계안**).

---

근거 audit: `docs/data_audit/03_linking_key_audit.csv`, `04_dataset_linkability_matrix.md`
