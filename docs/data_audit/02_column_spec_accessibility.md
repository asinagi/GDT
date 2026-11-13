# 02 컬럼 명세 — DS-ACCESSIBILITY

**데이터셋**: ACCESSIBILITY-KR-20261007  
**파일**: `data/normalized/accessibility_normalized.csv`  
**행 수**: 전국 9,629건 / 군산 26건  
**컬럼 수**: 85  
**감사일**: 2026-10-12

> 컬럼 명세 CSV: `02_column_spec_accessibility.csv`

---

## K1-K5 매핑 결과 (실제 값 확인)

| K 코드 | 컬럼명 | 확인 방법 | 결과 |
|--------|--------|---------|------|
| K1 (행정구역코드) | `area_code`, `sigungu_code` | area_code="37; 43; 41" 등 (숫자 코드) | 확인됨 |
| K1 ❌ (해당 없음) | `K1_name` | 장소명(이름) — 행정구역코드 아님; 구 임시 연결키 체계 잔재 | K1 해당 없음 |
| K2 (도로명주소) | `address`, `K2_address` | "충청북도 청주시 흥덕구 가경동 1438" | 확인됨 (도로명/지번 혼재) |
| K3 (위도) | `latitude`, `K3_latitude` | "36.6286; 34.4354594945" | 확인됨 (WGS84) |
| K4 (경도) | `longitude`, `K4_longitude` | "127.4341; 126.3547412438" | 확인됨 |
| K5 (분류) | `normalized_category`, `K5_category` | "shopping; tourist_attraction; food" 등 7개 값 | 확인됨 |
| K5 (보조분류) | `lclsSystm1-3` | "SH; SH06; SH060200" (KorWithService2 전용) | TourAPI cat1-3와 별도 체계 |

## 무장애 상세 컬럼 (acc_*) — 66개

- `acc_*_raw`: 원문 텍스트 (detailWithTour2 응답)
- `acc_*_available`: True(텍스트 있음) / False(응답됐으나 빈 값) / None(미수집)
- **주의**: `detail_status=not_collected`인 8,649건은 모든 acc_* 컬럼이 None. 서비스 사용 전 수집 완료 필요.

## 주요 품질 이슈

- `detail_status=not_collected`: 8,626건(89.6%) 전국 미수집 — 군산 26건은 완료 (2026-10-13)
- `address` 1건 결측, `latitude`/`longitude` 13건 결측
- `lclsSystm1-3`: TourAPI `cat1-3`와 다른 분류 체계. 동일 contentid에 대해 두 체계 모두 존재.

## 식별자

- `source_id` = TourAPI `contentid`; 9,629건 모두 고유 (중복 0건).
- 9,629건 전체가 TourAPI 49,613건 내에 포함 (Python set intersection 검증 완료).
