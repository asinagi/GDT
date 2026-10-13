# 02 컬럼 명세 — DS-PET

**데이터셋**: TOURAPI-GUNSAN-PET-20261006  
**파일**: `data/normalized/tourapi_gunsan_pet_normalized.json`  
**행 수**: 115건  
**컬럼 수**: 28  
**감사일**: 2026-10-12

> 컬럼 명세 CSV: `02_column_spec_pet.csv`

---

## K1-K5 매핑 결과 (실제 값 확인)

| K 코드 | 컬럼명 | 확인 방법 | 결과 |
|--------|--------|---------|------|
| K1 (행정구역코드) | `K1_name` | DS-TOURAPI K1_name에서 복사 | 확인됨 |
| K2 (도로명주소) | `address`, `K2_address` | DS-TOURAPI address에서 복사; 결측 없음 | 확인됨 |
| K3 (위도) | `latitude`, `K3_latitude` | DS-TOURAPI latitude에서 복사; 결측 없음 | 확인됨 |
| K4 (경도) | `longitude`, `K4_longitude` | DS-TOURAPI longitude에서 복사; 결측 없음 | 확인됨 |
| K5 (분류) | `normalized_category`, `K5_category` | DS-TOURAPI normalized_category에서 복사 | 확인됨 |

## 반려동물 전용 컬럼

| 컬럼 | 의미 | 참고 |
|------|------|------|
| `pet_data_status` | API 응답 상태 | AVAILABLE(4) / NO_DATA(111) |
| `pet_allowed` | 동반 가능 여부 | AVAILABLE 건에서만 유효; null = 정보 부족 |
| `acmpy_type` | 동반 유형 | AVAILABLE 건에서만 유효 |
| `acmpy_psbl_cpam` | 동반 가능 반려동물 종류 | |
| `acmpy_need_mtr` | 동반 필요 사항 | |
| `etc_acmpy_info` | 기타 동반 정보 | |
| `raw_pet_fields` | 원본 API 응답 전체 (JSON) | AVAILABLE 건에만 존재 |

## 주요 품질 이슈

1. **NO_DATA 96.5%**: pet_data_status=NO_DATA 111건. TourAPI detailPetTour2 미등록 = 반려동물 불가가 아님.
2. **전국 범위 미수집**: 군산 115건만. 전국 49,613건으로 확장 필요.

## 식별자

- `contentid` = `source_id` = DS-TOURAPI `source_id`; 115건 모두 고유.
- 115건 전체가 DS-TOURAPI 군산 115건과 1:1 대응 (Python set intersection 검증 완료).
