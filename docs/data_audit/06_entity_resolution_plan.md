# 06 개체 연결 계획 (Entity Resolution Plan)

**작성일**: 2026-10-12  
**목적**: 4개 데이터셋 간 동일 장소 식별 및 연결 방법 정의

---

## 1. 연결 우선순위

| 우선순위 | 방법 | 적용 데이터셋 쌍 | 결과 |
|---------|------|--------------|------|
| 1 | **직접 contentid 일치** | TourAPI ↔ Accessibility | 100% 일치 (9,629건 전국) |
| 1 | **직접 contentid 일치** | TourAPI ↔ Pet | 100% 일치 (115건 군산) |
| 2 | 이름 + 좌표 유사도 | TourAPI ↔ Foodservice | 51건 시도; 38 HIGH_CONFIDENCE + 6 REVIEW |
| 3 | 이름 + 주소 | TourAPI ↔ Foodservice | 우선순위 2에 포함 |
| 4 | 이름 + 거리 + 카테고리 호환성 | 나머지 쌍 | 미시도 |

---

## 2. 직접 ID 연결 결과 (검증 완료)

### 2.1 TourAPI ↔ Accessibility

```
검증 일시: 2026-10-12
검증 방법: Python set intersection (source_id 집합 교차)

[전국]
  TourAPI source_ids: 49,613개
  Accessibility source_ids: 9,629개
  교집합: 9,629개 (100.0%)
  결론: Accessibility는 TourAPI의 완전 부분집합

[군산시]
  TourAPI 군산 source_ids: 115개
  Accessibility 군산 source_ids: 26개
  교집합: 26개 (100.0%)
  공유 contentid 샘플: 2568281, 1827859, 2605528, 913869, 226923

  실제 예시:
    contentid=2568281 → TourAPI: "갈비스토리", Accessibility: "갈비스토리"
    contentid=2605528 → TourAPI: "경암동 철길마을", Accessibility: "경암동 철길마을"
    contentid=1827859 → TourAPI: "복성루", Accessibility: "복성루"
```

### 2.2 TourAPI ↔ Pet Tour

```
검증 일시: 2026-10-12

[군산시]
  TourAPI 군산 source_ids: 115개
  Pet Tour contentids: 115개
  교집합: 115개 (100.0%)
  결론: Pet Tour는 TourAPI 군산 115건 전체에 대한 supplementary 데이터

  pet_data_status 분포:
    AVAILABLE: 4건 (실제 반려동물 정보 보유)
    NO_DATA: 111건 (미등록)
```

---

## 3. 이름+좌표 간접 연결 결과 (TourAPI ↔ Foodservice)

```
기준 파일: data/mapped/tourapi_foodservice_mapping.csv (51건)
생성 스크립트: scripts/mapping/01_map_tourapi_foodservice.py

매칭 결과:
  HIGH_CONFIDENCE: 38건 (heuristic: 이름 완전일치 + 거리 ≤30m; source ID 일치 아님 — 수동 검증 권장)
  HIGH_CONFIDENCE: 2건 (heuristic: 이름 유사도≥0.75 + 거리 ≤5m)
  REVIEW: 6건 (이름 유사 + 거리 <60m; 수동 검토 필요)
  AMBIGUOUS: 1건 (동명이소 가능성)
  NO_MATCH: 4건

예시:
  TourAPI 2568281 "갈비스토리" ↔ Foodservice 2010001002181158 "갈비스토리" (2.2m, score=100)
  TourAPI 133561 "계곡가든꽃게장" ↔ Foodservice 1991001002174062 "계곡가든" (1.9m, score=85) [REVIEW]
  TourAPI 2778852 "공감선유" ↔ Foodservice 2019001000139017 "공감선유" (29.6m, score=95.5)

주의: 매칭 범위는 TourAPI 군산 food 카테고리 (53건) 기준임.
      TourAPI shopping/accommodation 등은 Foodservice와 매칭 대상 아님.
```

---

## 4. 후보 매칭 파일

**파일**: `docs/data_audit/place_match_candidates.csv`

| 컬럼 | 설명 |
|------|------|
| left_dataset | DS-TOURAPI / DS-ACCESSIBILITY / DS-PET / DS-FOODSERVICE |
| left_id | 왼쪽 데이터셋 source_id |
| right_dataset | 연결 대상 데이터셋 |
| right_id | 오른쪽 데이터셋 source_id |
| match_method | contentid_exact / name_exact+distance_Xm / name_sim_Y+distance_Zm |
| evidence | 매칭 근거 (이름, 점수, contentid) |
| distance_m | 좌표 기반 거리 (미터) |
| confidence | 매칭 신뢰도 점수 (0-100) |
| status | CONFIRMED / HIGH_CONFIDENCE / REVIEW / NO_MATCH / AMBIGUOUS |

**status 정의**:
- CONFIRMED: source ID 직접 일치 (contentid exact match)
- HIGH_CONFIDENCE: heuristic 이름+좌표 매칭 — 이름 완전일치+거리≤30m 또는 이름 유사도≥0.75+거리≤5m; 수동 검증 권장
- REVIEW: 이름 유사 + 거리 조건 부분 충족; 수동 검토 필요
- AMBIGUOUS: 동명이소 등 매칭 대상 복수
- NO_MATCH: 기준 미충족

**통계 (2026-10-12 기준)**:
- 전체 후보: 192건
- contentid_exact: 141건 (CONFIRMED)
- name+distance 매칭: 51건
  - HIGH_CONFIDENCE: 40건 (이전 EXACT_MATCH 38 + HIGH_CONFIDENCE_MATCH 2 통합)
  - REVIEW: 6건 (수동 검토 필요)
  - AMBIGUOUS: 1건
  - NO_MATCH: 4건

---

## 5. REVIEW 항목 수동 검토 계획

| TourAPI ID | TourAPI 이름 | Foodservice 이름 | 거리 | 검토 이유 |
|----------|------------|----------------|------|---------|
| 133561 | 계곡가든꽃게장 | 계곡가든 | 1.9m | 이름 일부 일치 (score=85) |
| (매핑 파일 참조) | — | — | — | name_sim <0.9 |

검토 방법:
1. 도로명주소 비교
2. 네이버/카카오 지도 검색 확인
3. 전화번호 추가 확인 (Foodservice TELNO 결측으로 어려움)

---

## 6. 향후 연결 확장 계획

| 단계 | 작업 | 우선순위 |
|------|------|---------|
| 1 | Accessibility 무장애 상세 수집 완료 후 TourAPI 전국과 조인 | 높음 |
| 2 | Pet Tour 전국 확장 수집 후 TourAPI 전국과 조인 | 중간 |
| 3 | Foodservice 전국 데이터와 TourAPI 전국 food 카테고리 매칭 | 중간 |
| 4 | canonical_places.csv에 accessibility/pet 정보 추가 | 중간 |
| 5 | 카테고리 크로스 매핑 테이블 작성 (TourAPI ↔ Foodservice) | 낮음 |
