# 07 식별자와 PK 통합 규칙

**작성일**: 2026-10-13

---

## 식별자 계층 구조

| 레벨 | 식별자 | 범위 | 역할 |
|------|--------|------|------|
| 데이터셋 | `dataset_id` | 전체 카탈로그 | 어떤 데이터셋인지 식별 |
| 원천 레코드 | `source_id` / `BSN_LCNS_LEDG_NO` / `contentid` | 원천 내에서 고유 | 원본 레코드 추적 |
| 통합 장소 | `place_id` | 통합 Place Master | 향후 생성 예정 (현재 미구현) |

---

## 데이터셋별 식별자 상세

| 데이터셋 | 원천 식별자 컬럼 | 고유성 | 통합 시 역할 | 비고 |
|---------|--------------|-------|------------|------|
| TourAPI | `source_id` (= `contentid`) | 전국 49,613건 100% 고유 | contentid exact match 기준 | Accessibility/Pet와 직접 연결 |
| Accessibility | `source_id` (= TourAPI `contentid`) | 전국 9,629건 100% 고유 | contentid exact match 기준 | TourAPI 49,613건의 완전 부분집합 |
| Foodservice | `BSN_LCNS_LEDG_NO` → 정규화 후 `source_id` | 군산 18,404건 100% 고유 | heuristic 매칭 | TourAPI contentid와 직접 연결 불가 |
| Pet Tour | `contentid` (= `source_id`) | 군산 115건 100% 고유 | contentid exact match 기준 | TourAPI 군산 115건 전체와 일치 |

---

## contentid 연결 관계 (확인 완료)

```
TourAPI source_id == Accessibility source_id  (9,629건 전국 100%)
TourAPI source_id == Accessibility source_id  (26건 군산 100%)
TourAPI source_id == Pet contentid            (115건 군산 100%)
TourAPI source_id ≠ Foodservice BSN_LCNS_LEDG_NO  (다른 체계)
```

---

## 원칙

1. `dataset_id`는 데이터셋 수준 식별자 (레코드 식별 불가).
2. `source_id`는 원본 레코드 식별자 — 통합 후에도 보존.
3. `place_id`는 향후 통합 장소 식별자 (현재 미구현 **설계안**).
4. `source_id`는 `place_id` 생성 후에도 반드시 함께 보존.
5. 동일 `contentid`는 exact match 근거 → CONFIRMED.
6. heuristic match는 별도 상태(HIGH_CONFIDENCE / REVIEW)로 관리.

---

근거 audit: `docs/data_audit/03_linking_key_audit.csv`, `place_match_candidates.csv`
