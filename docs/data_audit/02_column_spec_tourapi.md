# 02 컬럼 명세 — DS-TOURAPI

**데이터셋**: TOURAPI-KR-20261006  
**파일**: `data/normalized/tourapi_gunsan_normalized.csv` (군산 기준; 전국은 `data/normalized/tourapi_normalized.csv`)  
**행 수**: 군산 115건 / 전국 49,613건  
**컬럼 수**: 25  
**감사일**: 2026-10-12  

> 컬럼 명세 CSV: `02_column_spec_tourapi.csv`

---

## K1-K5 매핑 결과 (실제 값 확인)

| K 코드 | 컬럼명 | 확인 방법 | 결과 |
|--------|--------|---------|------|
| K1 (행정구역코드) | `area_code`, `sigungu_code` | area_code="37" = 전북특별자치도; sigungu_code="2" = 군산시 | 확인됨 |
| K1 ❌ (해당 없음) | `K1_name` | 장소명(이름) — 행정구역코드 아님; 구 임시 연결키 체계의 잔재 | K1 해당 없음 |
| K2 (도로명주소) | `address`, `normalized_address`, `K2_address` | "전북특별자치도 군산시 하나운1길 15 (나운동)" | 확인됨 (도로명 형식) |
| K3 (위도) | `latitude`, `K3_latitude` | "35.9679251522" (33-38° 범위 내) | 확인됨 |
| K4 (경도) | `longitude`, `K4_longitude` | "126.6982062510" (126-130° 범위 내) | 확인됨 |
| K5 (분류) | `normalized_category`, `contenttypeid`, `K5_category` | "food", "accommodation", "tourist_attraction" 등 8개 값 | 확인됨 |
| K4 (시간) | `created_time`, `modified_time` | "20181121202811" (YYYYMMDDHHmmss) | 확인됨 |

## 주요 품질 이슈

- `area_code`: 전국 49,613건 중 30,990건(62.4%) 공란. 군산 115건은 area_code=37 모두 정상.
- `first_image` / `copyright_type`: 군산 115건 중 33건(28.7%) 결측.
- `address` (K2): 전국 965건(1.94%) 결측.
- `latitude`/`longitude` (K3/K4): 전국 52건(0.11%) 결측.

## 식별자

- `source_id` = TourAPI `contentid`; 49,613건 모두 고유 (중복 0건).
- 군산 115건 모두 고유.
