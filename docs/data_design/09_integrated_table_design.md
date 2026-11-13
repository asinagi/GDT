# 09 통합 테이블 설계

**작성일**: 2026-10-13  
**단계**: 논리 설계 (현재 구현 = CSV/JSON 파일 기반; 테이블 구조는 설계안)

---

## 현재 구현 상태 vs 설계안

| 구분 | 현재 구현 | 설계안 |
|------|---------|--------|
| 데이터 저장 | CSV / JSON 파일 | 관계형 테이블 |
| 카탈로그 | `data/metadata/datasets.csv` | `datasets` 테이블 |
| 원천 레코드 | 각 normalized CSV/JSON | `source_records` 테이블 |
| 통합 장소 | 미구현 | `places` 테이블 |
| 매핑 결과 | `data/mapped/*.csv` | `place_source_links` 테이블 |
| 매칭 후보 | `docs/data_audit/place_match_candidates.csv` | `place_match_candidates` 테이블 |

---

## 테이블 목록

| 테이블 | 역할 |
|--------|------|
| `datasets` | 데이터셋 카탈로그 (11컬럼) |
| `source_records` | 원천 레코드 (정규화 후) |
| `places` | 통합 장소 Master (설계안) |
| `place_source_links` | 장소-원천 연결 (설계안) |
| `place_match_candidates` | Entity Resolution 후보 |
| `audit_runs` | 감사 실행 이력 (설계안) |

---

## datasets

| 컬럼명 | 의미 |
|--------|------|
| `dataset_id` | PK — TOURAPI-KR-20261006 등 |
| `title` | 데이터셋 한글 제목 |
| `provider` | 제공 기관 |
| `portal_url` | 데이터 포털 URL |
| `api_or_file` | 수집 방법 |
| `license` | 이용 허락 조건 |
| `retrieved_at` | 수집 일자 |
| `row_count` | 레코드 수 |
| `key_columns` | 고유 식별자 컬럼명 |
| `linking_keys` | K1~K5 커버리지 |
| `notes` | SHA-256, scope, 품질 이슈 |

---

## source_records (논리)

| 컬럼명 | 의미 |
|--------|------|
| `record_id` | PK (자동 생성) |
| `dataset_id` | FK → datasets |
| `source_id` | 원천 식별자 (contentid / BSN_LCNS_LEDG_NO) |
| `source` | 원천 문자열 (TOUR_API 등) |
| `name` | 원본 장소명 |
| `normalized_name` | 정규화 장소명 |
| `latitude` | 위도 |
| `longitude` | 경도 |
| `address` | 주소 |
| `normalized_address` | 정규화 주소 |
| `area_code` | 광역시도 코드 (없으면 NULL) |
| `sigungu_code` | 시군구 코드 (없으면 NULL) |
| `normalized_category` | 정규화 분류 |
| `retrieved_at` | 수집 일자 |

---

## places (설계안)

| 컬럼명 | 의미 |
|--------|------|
| `place_id` | PK — 통합 장소 고유 ID (미구현) |
| `canonical_name` | 대표 장소명 |
| `latitude` | 대표 좌표 (위도) |
| `longitude` | 대표 좌표 (경도) |
| `address` | 대표 주소 |
| `area_code` | 행정구역 코드 |
| `normalized_category` | 정규화 분류 |
| `created_at` | 통합 레코드 생성 일시 |

---

## place_source_links

| 컬럼명 | 의미 |
|--------|------|
| `link_id` | PK |
| `place_id` | FK → places (설계안) |
| `dataset_id` | FK → datasets |
| `source_record_id` | 원천 source_id |
| `match_method` | contentid_exact / name_exact+distance / name_sim+distance |
| `evidence` | 매칭 근거 설명 |
| `confidence` | 신뢰도 점수 (0-100) |
| `status` | CONFIRMED / HIGH_CONFIDENCE / REVIEW / NO_MATCH / AMBIGUOUS |

현재 구현: `data/mapped/tourapi_foodservice_mapping.csv` (51건)

---

## place_match_candidates

| 컬럼명 | 의미 |
|--------|------|
| `left_dataset` | 기준 데이터셋 |
| `left_id` | 기준 레코드 source_id |
| `right_dataset` | 연결 대상 데이터셋 |
| `right_id` | 연결 대상 source_id |
| `match_method` | 매칭 방법 |
| `evidence` | 매칭 근거 |
| `distance_m` | 좌표 거리 (미터) |
| `confidence` | 신뢰도 |
| `status` | CONFIRMED / HIGH_CONFIDENCE / REVIEW / NO_MATCH / AMBIGUOUS |

현재 구현: `docs/data_audit/place_match_candidates.csv` (192건)

---

근거 코드: `scripts/audit/generate_candidates.py`, `scripts/mapping/`  
근거 데이터: `data/mapped/tourapi_foodservice_mapping.csv`
