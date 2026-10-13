# 06 통합 목적과 기본 원칙

**작성일**: 2026-10-13

---

## 1. 통합 목적

JDT(군산시 당일여행 추천 시스템)의 데이터 통합은 **군산 방문객에게 관광지·맛집·무장애시설·반려동물 동반 가능 여부를 통합 제공**하기 위한 것이다.

4개 원천 데이터가 서로 다른 기관, 식별자 체계, 분류 체계를 사용하므로 통합 장소 레코드(Place Master)를 구성해야 한다.

### 핵심 구조

```
TourAPI (전국 49,613건 / 군산 115건)
├─ Accessibility (전국 9,629건 / 군산 26건)
│   └─ contentid 직접 연결 (100% 일치 확인)
│       군산 무장애 상세: 26/26 fetched
├─ Pet Tour (군산 115건)
│   └─ contentid 직접 연결 (100% 일치 확인)
│       AVAILABLE=4건 / NO_DATA=111건
└─ Foodservice (군산 활성 5,975건)
    └─ 독립 식별자 (BSN_LCNS_LEDG_NO ≠ contentid)
        └─ 이름+주소+좌표+업종 기반 Entity Resolution
           HIGH_CONFIDENCE 40건 / REVIEW 6건 / NO_MATCH 4건
```

---

## 2. 기본 원칙

### 2.1 원본 보존 원칙

- **Raw 원본 데이터는 절대 수정하지 않는다.**  
  `data/raw/**` 하위 파일은 수집 당시 원본 그대로 보존.
- **Source Provenance 보존**: 모든 정규화 레코드에 `source` 컬럼(원천 식별자)을 유지한다.
- **Source Identifier 유지**: `source_id` / `BSN_LCNS_LEDG_NO` / `contentid`는 통합 후에도 반드시 보존한다.

### 2.2 연결 근거 원칙

- **동일 source ID가 가장 강한 연결 근거다.**  
  `contentid` 직접 일치 → CONFIRMED.
- **이름만으로 병합하지 않는다.**  
  장소명이 같아도 다른 위치의 동명 업소일 수 있다.
- **주소만으로 병합하지 않는다.**  
  같은 건물에 여러 업소가 존재할 수 있다.
- **좌표 완전일치만으로 병합하지 않는다.**  
  반올림 오차, 대표 좌표 공유 등으로 오판 가능.

### 2.3 불확실성 관리 원칙

- **불확실한 후보는 REVIEW 상태로 유지한다.**  
  자동으로 CONFIRMED로 승격하지 않는다.
- **다른 원천 분류 체계를 동일하게 취급하지 않는다.**  
  TourAPI cat1-cat3, KorWithService2 lclsSystm1-3, Foodservice INDUTY_NM은 서로 다른 체계다.

### 2.4 Scope 원칙

- **전국(Nationwide) scope와 군산(Gunsan) scope를 항상 명확히 구분한다.**

| Scope | 범위 | 비고 |
|-------|------|------|
| Nationwide | 전국 수집/정규화 데이터 | 49,613 / 9,629 / 3,160,064건 |
| Gunsan | 군산시 필터 또는 군산 전용 수집 | 115 / 26 / 5,975 / 115건 |

---

## 3. Entity Resolution 상태 정의

| 상태 | 정의 | 예시 |
|------|------|------|
| **CONFIRMED** | source identifier 직접 일치 (contentid exact match) | TourAPI ↔ Accessibility ↔ Pet |
| **HIGH_CONFIDENCE** | heuristic 기반 높은 신뢰도 (이름 완전일치+거리≤30m 또는 유사도≥0.75+거리≤5m) | TourAPI ↔ Foodservice |
| **REVIEW** | 조건 부분 충족; 사람 검토 필요 | 이름 유사 + 거리 60m 이내 |
| **NO_MATCH** | 현재 기준 연결 대상 없음 | — |
| **AMBIGUOUS** | 복수 후보 등으로 자동 판단 불가 | 동명이소 가능성 |

> ⚠️ HIGH_CONFIDENCE는 source ID 일치가 아닌 heuristic 결과 — 수동 검증 권장.

---

근거 audit: `docs/data_audit/06_entity_resolution_plan.md`  
근거 코드: `scripts/audit/generate_candidates.py`
