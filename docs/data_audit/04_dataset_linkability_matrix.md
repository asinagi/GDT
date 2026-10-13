# 04 데이터셋 연결 가능성 행렬 (Linkability Matrix)

**작성일**: 2026-10-12  
**검증 방법**: 실제 contentid 집합 교차 검사 (Python set intersection)

---

## 검증 결과 요약

| 검증 항목 | 결과 |
|----------|------|
| TourAPI 군산 ∩ Accessibility 군산 (contentid) | **26/26 = 100%** 완전 포함 |
| TourAPI 전국 ∩ Accessibility 전국 (contentid) | **9,629/9,629 = 100%** 완전 포함 |
| TourAPI 군산 ∩ Pet Tour (contentid) | **115/115 = 100%** 완전 포함 |
| Pet Tour ∩ Accessibility 군산 (contentid) | **26/26 = 100%** 완전 포함 |
| TourAPI ∩ Foodservice (직접 ID) | **연결 없음** (식별자 체계 상이) |

---

## 6쌍 연결 행렬

### 쌍 1: TourAPI ↔ Accessibility

| 항목 | 내용 |
|------|------|
| **연결 방법** | 직접 ID 매칭 (contentid = source_id) |
| **TourAPI 컬럼** | `source_id` |
| **Accessibility 컬럼** | `source_id` |
| **검증 결과** | 전국: Accessibility 9,629건 모두 TourAPI에 포함 (100%) |
| | 군산: 26건 모두 TourAPI 군산 115건 내에 포함 (100%) |
| **공유 샘플 contentid** | 2568281, 1827859, 126273, 2605528, 913869 |
| **연결 가능성** | 매우 높음 — Accessibility는 TourAPI의 부분집합 |
| **주의사항** | Accessibility 무장애 상세(acc_* 컬럼)는 979건만 수집 완료 (IN_PROGRESS) |

### 쌍 2: TourAPI ↔ Foodservice

| 항목 | 내용 |
|------|------|
| **연결 방법** | 직접 ID 없음; 이름+좌표 기반 간접 매칭 |
| **TourAPI 매칭 컬럼** | `normalized_name` (구 K1_name; 장소명 — K1 해당 없음) + `latitude` + `longitude` |
| **Foodservice 매칭 컬럼** | `BSSH_NM` + `SITE_Y` + `SITE_X` |
| **기존 매칭 결과** | `data/mapped/tourapi_foodservice_mapping.csv` 51쌍 |
| | HIGH_CONFIDENCE: 38쌍 (heuristic: 이름 완전일치 + 거리 ≤30m; source ID 일치 아님) |
| | REVIEW: 6쌍 (이름 유사 + 거리 <60m; 수동 검토 필요) |
| | 매칭 범위: TourAPI 군산 food 카테고리 기준 |
| **샘플** | TourAPI 2568281 "갈비스토리" ↔ Foodservice 2010001002181158 "갈비스토리" (거리 2.2m) |
| **연결 가능성** | 중간 — 이름+좌표 fuzzy 매칭 필요; Foodservice 주소 품질 낮음 |
| **주의사항** | Foodservice INDUTY_NM ≠ TourAPI normalized_category; 분류 체계 직접 매핑 불가 |

### 쌍 3: TourAPI ↔ Pet

| 항목 | 내용 |
|------|------|
| **연결 방법** | 직접 ID 매칭 (contentid) |
| **TourAPI 컬럼** | `source_id` |
| **Pet 컬럼** | `contentid` (= `source_id`) |
| **검증 결과** | Pet 군산 115건 = TourAPI 군산 115건 (100% 일치) |
| **공유 샘플** | 2568281, 2569871, 2605528, 133561 |
| **연결 가능성** | 완전 연결 — Pet은 TourAPI의 supplementary 데이터 |
| **주의사항** | pet_data_status=AVAILABLE 4건만 실제 반려동물 정보 존재 |

### 쌍 4: Accessibility ↔ Foodservice

| 항목 | 내용 |
|------|------|
| **연결 방법** | 직접 ID 없음; 이름+좌표 간접 매칭 |
| **Accessibility 컬럼** | `normalized_name` (구 K1_name; 장소명 — K1 해당 없음) + `latitude` + `longitude` |
| **Foodservice 컬럼** | `BSSH_NM` + `SITE_Y` + `SITE_X` |
| **연결 가능성** | 낮음 — Accessibility food 카테고리 군산 3건; Foodservice 카테고리 미정렬 |
| **주의사항** | Accessibility food + Foodservice 교집합은 TourAPI를 경유한 간접 연결이 현실적 |

### 쌍 5: Accessibility ↔ Pet

| 항목 | 내용 |
|------|------|
| **연결 방법** | 직접 ID 매칭 (contentid) — TourAPI 경유 |
| **Accessibility 컬럼** | `source_id` |
| **Pet 컬럼** | `contentid` |
| **검증 결과** | Accessibility 군산 26건 전체가 Pet 115건 내 포함 (100%) |
| **연결 가능성** | 높음 — 동일 contentid 체계 공유 |
| **활용 방안** | 무장애 장소 중 반려동물 동반 가능 여부 조인 가능 |

### 쌍 6: Foodservice ↔ Pet

| 항목 | 내용 |
|------|------|
| **연결 방법** | 직접 ID 없음; 이름+좌표 간접 매칭 |
| **Pet 컬럼** | `normalized_name` (구 K1_name; 장소명 — K1 해당 없음) + `latitude` + `longitude` |
| **Foodservice 컬럼** | `BSSH_NM` + `SITE_Y` + `SITE_X` |
| **연결 가능성** | 낮음 — Pet AVAILABLE 4건만 food 카테고리 포함 |
| **주의사항** | Foodservice PET_OUTIN_YN 컬럼 존재하나 97.2% 결측; 실질적 정보 없음 |

---

## 연결 구조 다이어그램

```
                         contentid (100%)
DS-TOURAPI (49,613) ←————————————→ DS-ACCESSIBILITY (9,629)
     ↑                                      ↑
     | contentid (100%)          contentid (100%, via TourAPI)
     ↓                                      |
DS-PET (115) ←—————————————————————————————┘

DS-TOURAPI ←——— name+coordinate fuzzy ———→ DS-FOODSERVICE
                  (38 HIGH_CONFIDENCE + 6 REVIEW)
```

---

## 카테고리 호환성 주의

TourAPI와 Foodservice는 분류 체계가 다르다. 직접 매핑은 불가능하다.

| TourAPI normalized_category | Foodservice INDUTY_NM | 매핑 가능 여부 |
|----------------------------|----------------------|--------------|
| food | 일반음식점 | 부분 가능 (식당) |
| food | 휴게음식점 | 부분 가능 (카페/분식 혼재) — 카페 여부 별도 확인 필요 |
| food | 제과점영업 | 가능 (베이커리) |
| accommodation | 숙박업 | 가능 |
| tourist_attraction | — | Foodservice에 관광지 분류 없음 |

> **중요**: Foodservice 휴게음식점이 카페인지 여부는 업소명 또는 Google Places 등 외부 보강이 필요하다.
