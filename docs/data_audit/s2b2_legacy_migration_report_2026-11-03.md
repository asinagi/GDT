# S2-B2 완료 보고서 — 구형 데이터 계약 제거와 공식 데이터 경로 전환(M8~M10)

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**작업일**: 2026-11-03~04 (파일 이름은 요청 기준 날짜)  
**작업 브랜치**: `s2b2-legacy-migration` (출발점 `s2b1-contract-materialization` `7839725`)  
**범위**: [S2-B 마이그레이션 계획](../planning/s2b_migration_plan_2026-11-02.md)의 M8~M10과 공식 데이터 접근 경로. 외부 API 수집, 신규 음식점 매칭, 사람의 매칭 승인, XML·RDF·UI는 하지 않았다.  
**계약**: [데이터 계약 v1.0.1](../data_design/13_data_contract_v1.md) 유지(8장)

---

## 1. 결론

- **M8**: 무장애 정규화가 구 지역코드 칸에 법정동 코드를 채우던 동작을 고쳤다. 전국 9,629행 중 혼용 5,637행이 0행이 됐고, 법정동 코드는 새 열 `ldong_regn_cd`·`ldong_signgu_cd`에 원천 값 그대로 있다. 군산 정제본 72건은 바이트 단위로 같다.
- **M9**: 구형 `canonical_places.csv`·`tourapi_foodservice_mapping.csv`를 지우거나 고치지 않고 감사용 LEGACY로 격리했다. 공식 장소 마스터는 `data/contract/places.csv`이고 미승인 병합은 0이다. 구형 ID 51개는 대응표로만 찾는다.
- **M10**: 구형 연결키 이름(`K1_name`~`K5_category`)을 쓰는 코드 15개를 A·B·C로 나눴다. 현재 실행되는 3개는 표준 열과 계약 함수로 바꿨고, 계약 검사 C14가 새 코드의 구형 이름 사용을 막는다.
- **공식 접근 경로**: 읽기 전용 로더 `scripts/contract/contract_data.py`가 계약 버전·해시·키·정렬·참조를 확인한 뒤 공식 표를 문자열 그대로 돌려준다.
- **검사**: 계약 검사 PASS 16·LEGACY 0·FAIL 0(S2-B1: PASS 13·LEGACY 2). 산출물 검사 PASS 18·FAIL 0. P4 검증 PASS 20·BLOCKED 5로 같은 5건이 그대로 BLOCKED다.
- **변경 감사**: 기준 커밋 대비 `data/` 아래 73개 파일 중 예정된 변경 9개, 변경 없음 64개, 예정되지 않은 변경 0개다. 원본 9개, 정제본 7개, S2-B1 계약 산출물 15개는 바이트 단위로 같다.
- S2-C와 S3를 시작할 수 있다(13장). 원격 푸시는 보류한다(14장).

---

## 2. 작업 전 감사와 기준선

| 항목 | 확인 |
|---|---|
| 출발 커밋 | `7839725`(S2-B1 완료). 미커밋 추적 변경 없음 |
| 기준선 검사 | 산출물 검사 PASS 16, 계약 검사 PASS 13·LEGACY 2 |
| 기준선 보존 | 출발 커밋의 추적 파일 262개 blob을 기록. 변경 감사(`scripts/audit/s2b2_change_audit.py`)가 같은 커밋과 비교한다 |
| 루트의 추적하지 않는 파일 4개 | 2026-10-13 생성 사본(정규화본 2, 메타데이터 1, 법정동 원천 1). 해시를 기록하고 건드리지 않음 |
| 정규화 재현성 | 고치기 전 스크립트를 다시 실행하면 커밋된 무장애 정규화본과 같다(로컬 상세 파일 포함). 따라서 수정 후 차이는 수정 때문이다 |
| 바꾸기 전 출력 | 수정할 검증기 2개의 출력과 메타데이터를 저장해 전후를 비교 |

감사한 대상: 계약 문서·계획·S2-B1 보고서, `jdt_contract.py`·`check_contract.py`·생성기·검증기, `scripts/accessibility/02_normalize_accessibility.py`, `scripts/mapping/`, 구형 K 이름을 쓰는 스크립트 전부.

---

## 3. M8 무장애 정규화 지역코드 혼용 수정

### 3.1 원인과 수정

원천 `accessibility_list.json` 9,629건 중 5,637건은 구 지역코드(`areacode`·`sigungucode`)가 비어 있다. 정규화 스크립트가 `areacode or lDongRegnCd`로 빈 칸을 법정동 코드로 채웠다. 두 체계는 같은 숫자로 다른 지역을 가리킨다.

| 수정 전 `area_code` 값 | 행 | 실제 구성 |
|---|---|---|
| 31 | 789 | 구 체계 경기 692 + 법정동 체계 울산 97. 구별할 수 없었다 |
| 12 | 515 | 모두 법정동 체계(전남광주통합). 구 체계에 없는 값 |
| 41 | 926 | 모두 법정동 체계 경기 |

수정 내용:

- 계약에 `NORMALIZED_REGION_FIELDS`와 `source_region_codes`를 더했다. 구 지역코드와 법정동 코드를 체계별 열에 원천 값 그대로 두고, 한쪽이 비어도 다른 체계 값으로 채우지 않는다.
- 정규화 스크립트는 이 함수만 쓰고 원천 법정동 키를 직접 읽지 않는다.
- 원천 값은 고치지 않는다. 2자리가 아닌 법정동 시도 코드(세종 36110, 61행)도 그대로 둔다.

### 3.2 수정 전후 비교

| 항목 | 수정 전 | 수정 후 |
|---|---|---|
| 행 수·순서 | 9,629 | 9,629, 같은 순서 |
| `area_code`·`sigungu_code` 값 있음 | 9,629 | 3,992(구 지역코드가 있는 행만) |
| 구 지역코드 칸의 법정동 코드(혼용) | 5,637 | 0 |
| `ldong_regn_cd`·`ldong_signgu_cd` | 없음 | 값 9,628, 빈 값 1(원천에 없음) |
| 체계별 열이 원천 값과 다른 행 | — | 0 |
| 바뀐 셀 | — | `area_code` 5,637, `sigungu_code` 5,637. 그 밖의 열은 모두 같음 |
| 군산 필터본(72행) | 46행 혼용(법정동 52·130) | 0, 같은 46행이 빈 값 |
| 군산 정제본 `data/clean/accessibility.csv` | — | 바이트 단위로 같음 |
| S2-B1 계약 산출물 15개 | — | 바이트 단위로 같음 |

행별 기록은 `logs/s2b2_legacy/accessibility_region_code_changes.csv`(5,637행, 원천 값과 군산 필터본 포함 여부)에 있다.

### 3.3 입력·출력 의존성

| 파일 | 관계 | 결과 |
|---|---|---|
| `data/normalized/accessibility_normalized.csv` | 수정 대상 | 위 3.2 |
| `data/filtered/gunsan/accessibility_gunsan.csv` | 정규화 행을 그대로 복사(필터 재실행), P4 불변 입력 | 46행 지역코드, 열 2개 추가. P4 입력 해시 갱신 |
| `data/filtered/gunsan/filter_manifest.json` | 필터 재실행 기록 | `generated_at`만 바뀜 |
| `data/review/accessibility_review.csv` | 정제 단계가 입력 열을 따라 쓰는 빈 검토 파일 | 헤더에 열 2개 추가, 데이터 행 0 |
| `data/clean/accessibility.csv` | 정제는 원천 목록의 구 지역코드를 직접 읽음 | 변화 없음 |
| `data/metadata/accessibility_metadata.json` | 정규화본 설명 | 다시 생성. 열 목록, 체계별 지역 분포, 결측 집계를 표준 열 이름으로. `dataset_id`·`retrieved_at` 유지. 2026-10-13 이후 상세 수집(979→1,003)이 반영되지 않았던 것도 함께 갱신 |
| `data/metadata/datasets.csv` | 현재 카탈로그의 정규화본 SHA-256 기록 | 무장애 행 notes의 해시만 갱신 |
| `docs/datasets.csv` | 구 카탈로그(메타데이터 생성기가 갱신) | 무장애 행의 연결키 표기와 notes |
| 컬럼 명세(설정·생성 문서) | 정규화본 열 설명 | 새 열 2개 의미 확정, 혼용 설명 삭제 |
| 정제 결과 문서·차트 | 무장애 `tourapi_area_code`·`tourapi_sigungu_code` | LEGACY 규칙(46건 변경) → NO_OP(변경 0). 차트 3개 다시 그림 |
| 계약 검사 C03L | 정규화본·필터본·원천 대조 | LEGACY → PASS(7장) |

---

## 4. M9 장소 마스터 공식 경로 전환

### 4.1 격리·보존 방식

| 항목 | 처리 |
|---|---|
| 구형 파일 | `data/mapped/canonical_places.csv`·`tourapi_foodservice_mapping.csv`를 지우거나 이름을 바꾸지 않음. 2026-10-06 첫 커밋(`3a6af78`) 이후 바뀌지 않았음을 C07L이 확인 |
| 과거 병합 근거 | 파일 안의 47건(EXACT_MATCH 38, HIGH_CONFIDENCE_MATCH 2, REVIEW 6, AMBIGUOUS 1)과 매칭 근거를 그대로 보존 |
| 공식 마스터 | 장소 `data/contract/places.csv`, 원천 연결 `place_source_links.csv`, 휴리스틱 후보 `match_candidates.csv`(47건 모두 UNDECIDED). 미승인 병합 0 |
| 생성기 | `scripts/mapping/01_map_tourapi_foodservice.py`·`02_build_canonical_places.py`·`scripts/audit/generate_candidates.py`는 `--allow-legacy-rebuild` 없이 실행하면 멈춘다(실행 확인: 종료코드 1, 파일 변화 없음) |
| 안내 | `data/mapped/README.md`, 컬럼 명세의 데이터셋 이름에 (LEGACY) 표시, 계약 문서 10.3절, 통합 처리 흐름 문서의 현황 주석 |

### 4.2 구형 파일 사용 위치 전수

코드(파일 이름 참조). 모두 `LEGACY_MASTER_REFERENCES`에 역할과 함께 등록했고, 공식 장소 마스터로 읽는 코드는 없다.

| 코드 | 역할 | 사용 방식 |
|---|---|---|
| `scripts/mapping/01_map_tourapi_foodservice.py` | LEGACY_PRODUCER | 구형 매칭 생성(가드) |
| `scripts/mapping/02_build_canonical_places.py` | LEGACY_PRODUCER | 구형 장소 마스터 생성(가드) |
| `scripts/audit/generate_candidates.py` | LEGACY_PRODUCER | 구형 후보 기록 생성, 구형 매칭을 읽음(가드) |
| `scripts/mapping/03_validate_mapping.py` | LEGACY_VALIDATOR | 구형 파일 자체 검증(P4 V16이 실행) |
| `scripts/clean/run_all.py` | PROTECTED_INPUT | P4 불변 입력 해시 |
| `scripts/clean/09_validate.py` | AUDIT | V20 병합 감사 |
| `scripts/contract/check_contract.py` | AUDIT | C04 식별자 손상, C05 순번 ID 확인, C07L |
| `scripts/contract/materialize_contract.py` | COMPAT_INPUT | 평가 이력 근거, 후보의 `legacy_canonical_place_id`, 구형 ID 대응표 |
| `scripts/contract/jdt_contract.py` | REGISTRY | 등록 목록 |

데이터: `data/contract/match_candidates.csv`의 `legacy_canonical_place_id`(47행), `data/contract/legacy/canonical_place_id_map.csv`(98행), `data/contract/manifest.json`(입력 해시). 모두 호환·감사 열이다.

문서(구형 파일 이름이 나오는 곳 24개):

| 종류 | 문서 | 처리 |
|---|---|---|
| 현재 안내 | `README.md`, `docs/data_design/13_data_contract_v1.md`, `docs/data_design/10_integration_processing_flow.md`, 계획·로드맵 | LEGACY 표시와 공식 경로 안내로 갱신 |
| 컬럼 명세 | 설정 3개(`column_meanings.csv`, `dataset_registry.json`, `schema_snapshot.json`), 생성 문서 6개(명세 md·html·상세 csv, 데이터셋별 csv 2개, 검증 보고) | 데이터셋 이름에 (LEGACY)와 공식 경로를 적고 다시 생성. 데이터셋별 csv의 언급은 열 이름 `canonical_place_id` |
| 생성 문서 | `docs/data_design/12_notion_submission_summary.md`·`.html` | V20 문구가 공식 마스터를 가리키도록 P4 재실행으로 갱신 |
| 역사 기록 | `docs/data_audit/06_entity_resolution_plan.md`, `07_execution_log.md`, `08_submission_guide.md`, `p4_remediation_report_2026-10-13.md`, 전수 감사·S1-A·S2-A·S2-B1 보고서 | 작성 당시 기록이라 고치지 않음 |

### 4.3 구형 ID 대응표

`data/contract/legacy/canonical_place_id_map.csv`는 구형 `PLACE_000001` 형식 ID 51개를 공식 장소에 잇는다. 대응은 동일성을 확정하지 않는다.

| 대응 종류 | 구형 ID | 행 | 의미 |
|---|---|---|---|
| `MERGED_WITHOUT_APPROVAL` | 47 | 94 | 구형 파일이 두 레코드를 한 장소로 합침. 공식 마스터에서는 두 장소이고 후보는 UNDECIDED |
| `SINGLE_RECORD` | 4 | 4 | 구형 장소가 TourAPI 레코드 하나만 가리킴(NO_MATCH) |

공식 장소 ID로 구형 ID를 재사용한 곳은 0이다(M17).

---

## 5. M10 구형 K 컬럼 의존성 정리

### 5.1 분류 결과

| 분류 | 파일 | 처리 |
|---|---|---|
| A 현재 실행 | `scripts/accessibility/04_validate_accessibility.py`, `scripts/accessibility/03_make_metadata.py`, `scripts/mapping/03_validate_mapping.py` | 표준 열·계약 함수로 전환. 구형 이름 0개 |
| B 과거 데이터 호환 | `scripts/accessibility/02_normalize_accessibility.py`, `scripts/tourapi/03_normalize.py`, `scripts/foodservice/02_normalize.py`, `scripts/tourapi/07_normalize_pet_tour.py`, `scripts/contract/jdt_contract.py`, `scripts/contract/check_contract.py` | 정규화본의 구형 열을 쓰거나 해석하는 호환 계층으로 유지. 생성기에는 호환 열이라는 주석만 더함 |
| C 역사적 코드·문서 | `scripts/mapping/01_map_tourapi_foodservice.py`, `scripts/mapping/02_build_canonical_places.py`, `scripts/tourapi/04_make_catalog.py`, `scripts/foodservice/03_make_metadata.py`, `scripts/tourapi/08_make_pet_metadata.py`, `scripts/clean/10_build_reports.py` | 고치지 않고 상태와 실행 금지 여부만 기록. 매핑 생성기 2개는 가드 |

- 구 메타데이터 생성기 3개는 실행하면 `dataset_id`·수집일을 실행 날짜로 바꾼다(확인함). 계약의 데이터셋 ID가 깨지므로 고치기 전 실행 금지로 기록했다.
- `10_build_reports.py`의 구형 이름은 생성 문서에서 구 임시 컬럼명을 지적하는 문장이며 데이터를 읽지 않는다.
- 분류 목록은 `LEGACY_K_CODE_USAGE`, 검사 결과는 `logs/s2a_contract/legacy_k_code_usage.csv`다.

### 5.2 A 분류 수정과 전후 비교

| 파일 | 바꾼 것 | 전후 비교 |
|---|---|---|
| `04_validate_accessibility.py` | 결측 집계·샘플 조건을 표준 열로. 지역 분포를 체계별로 | 결측 값 같음(이름만 표준 열). 정상 샘플 5건은 같은 레코드. 기존 조건은 오타(`K3_longitude`) 때문에 위도만 확인하고 있었다 |
| `03_validate_mapping.py` | 음식점 판정을 `K5_category == "food"`에서 원천 `contenttypeid` + SKOS 매핑표(`TourAPI_contenttypeid` → `JDT:food`)로 | 출력 전체가 같음. 고른 음식점 51곳의 ID 집합이 같음 |
| `03_make_metadata.py` | 결측 집계를 표준 열로, `dataset_id`·`retrieved_at` 유지, 지역 분포 체계별 | 결측 값 같음. 데이터셋 ID 그대로 |

`K5_category`는 문자열로 치환하지 않았다. TourAPI 정규화본의 food는 contenttypeid 39의 라벨이라 원천 코드로 판정했고, Foodservice 정규화본의 food는 업종 구분이 없어 `INDUTY_NM`(`Foodservice_INDUTY_NM`: 일반음식점·휴게음식점·제과점이 서로 다른 개념)을 쓰도록 계약 문서에 적었다.

---

## 6. 공식 데이터 접근 경로

XML·JSON-LD·RDF·UI·분석 코드는 아래 표만 읽는다. 단일 정의는 `OFFICIAL_DATA_PATHS`·`SUPPORT_DATA_PATHS`다.

| 구분 | 표 | 행 |
|---|---|---|
| 공식 | `source_records` | 6,667 |
| 공식 | `places` | 6,481 |
| 공식 | `place_source_links` | 6,667 |
| 공식 | `parking_id_registry` | 176 |
| 공식 | `match_evaluations` | 125 |
| 공식 | `match_candidates` | 47 |
| 공식 | `match_reviews` | 0 |
| 공식 | `condition_observations` | 14,578 |
| 공식 | `condition_assertions` | 195,631 |
| 공식 | `condition_coverage` | 31 |
| 공식 | `spatial_relations` | 8,499 |
| 감사·호환 | `source_records_out_of_scope` | 2 |
| 감사·호환 | `id_repair_log` | 376 |
| 감사·호환 | `legacy_canonical_place_id_map` | 98 |

로더 `scripts/contract/contract_data.py`(DB·API 없음)가 보장하는 것:

| 성질 | 방법 | 확인 |
|---|---|---|
| 식별자 문자열 | CSV 값을 변환하지 않음 | 문자열 아닌 값 0 |
| 참조 무결성 | 장소·원천·연결·관측·판정·후보·평가·검토·공간 관계·대응표 사이 참조 | 망가뜨린 사본 거부 |
| 계약 버전 | 매니페스트 버전 ≠ 코드 버전이면 거부 | 망가뜨린 사본 거부 |
| 결정론적 정렬 | 파일 순서 그대로, 표마다 정렬 키 확인 | 순서 바꾼 사본 거부 |
| 원천·장소·후보 구분 | 다른 표로 돌려줌. 후보를 장소에 합치지 않음 | 공식 표 목록 |
| 관측·판정 구분 | 다른 표, 판정은 근거 관측 ID를 가짐 | 참조 검사 |
| 빈 값·미확인 상태 | 빈 문자열과 상태 값을 그대로 | 변환 없음 |

산출물 검사 M18이 버전·해시·참조·기본키·정렬을 하나씩 망가뜨린 사본 5개를 로더가 모두 거부하는지 확인한다(5/5). K5 원천 코드표 해석(`k5_concept_map`)도 함께 시험한다.

---

## 7. C03L·C07L 처리 결과

| 검사 | S2-B1 | S2-B2 | 완료 기준과 근거 |
|---|---|---|---|
| C03L | LEGACY(혼용 5,637) | PASS | 정규화 코드가 계약 함수를 쓰고 원천 법정동 키를 직접 읽지 않음, 다시 만든 정규화본의 체계별 열이 원천 값과 모두 같음, 혼용 0, 군산 필터본 72행이 정규화본과 같음, 합성 시험 3/3 |
| C07L | LEGACY(병합 47) | PASS | 공식 장소 마스터의 미승인 병합 0(기준 레코드가 하나가 아닌 장소 0, 식별자 규칙 아닌 연결 0, 후보 두 레코드가 한 장소에 묶임 0, 검토 없는 SAME 0), 구형 파일 참조 코드 9개 모두 등록, 로더의 참조 0, 생성기 가드 3/3, 대응표 51개 ID |

- 두 검사는 범위를 줄이거나 결과를 바꿔 통과시킨 것이 아니다. LEGACY 기록의 원인을 고친 뒤, 사용자가 정한 완료 기준을 직접 검사하고 기준을 못 지키면 FAIL을 낸다.
- 구형 파일의 과거 위반은 C07L 결과에 따로 적는다. 구형 파일 보존(첫 커밋 이후 변경 없음)과 `canonical_places.csv`의 과거 미승인 병합 47건(EXACT_MATCH 38, HIGH_CONFIDENCE_MATCH 2, REVIEW 6, AMBIGUOUS 1)이다.
- 새 검사 C14는 구형 K 이름을 쓰는 코드가 분류 목록과 맞는지 본다. 12개 파일(B 6, C 6)에서 쓰고, A 3개에는 0개다.

---

## 8. 계약 v1.0.1 유지 여부

v1.0.1을 유지한다. 식별자·상태·관계 모델과 기존 산출물의 의미를 바꾸지 않았다.

| 더한 것 | 성격 |
|---|---|
| `NORMALIZED_REGION_FIELDS`·`source_region_codes` | 이미 있던 규칙(원천 지역코드와 법정동코드 구분, 2.3절)을 정규화 계층에 적용 |
| `OFFICIAL_DATA_PATHS`·`SUPPORT_DATA_PATHS`·`CONTRACT_MANIFEST` | 기존 산출물의 경로 정의 |
| `LEGACY_MASTER_FILES`·`LEGACY_MASTER_REFERENCES`·`LEGACY_REFERENCE_ROLES` | 구형 파일 통제 |
| `LEGACY_K_CODE_USAGE`·`LEGACY_CODE_CLASSES` | 구형 이름 통제 |
| `LEGACY_ID_CORRESPONDENCE`와 구형 ID 대응표 | 호환 표(공식 모델 아님) |

계약 문서 0장에 S2-B2 추가 사항을 버전 변경 없이 적었다. 매니페스트의 `contract_version`은 1.0.1 그대로다.

---

## 9. 검증

| 요구 검증 | 결과 | 근거 |
|---|---|---|
| 1. 원천 데이터 변조 0 | PASS | 변경 감사: `data/raw` 9개 바이트 동일 |
| 2. 무장애 전국 정규화 혼용 0 | PASS | C03L: 9,629행 중 0 |
| 3. TourAPI 군산 330 | PASS | M01, P4 |
| 4. 무장애 군산 72 | PASS | M01, P4, 필터 재실행 72 |
| 5. Foodservice 5,975 | PASS | M01, P4 |
| 6. 주차장 176 | PASS | M01, P4 |
| 7. 원천 레코드 6,667 무결성 | PASS | M01 |
| 8. 장소 6,481 무결성 | PASS | M02 |
| 9. 정확 ID 연결 186 | PASS | M03 |
| 10. 미승인 확정 병합 0 | PASS | M04, C07L |
| 11. 휴리스틱 후보 47 모두 UNDECIDED | PASS | M04, M17 |
| 12. 관측·판정 분리 | PASS | M15, M16, M18 |
| 13. 공간 관계 8,499 | PASS | M07 |
| 14. 주차장 ID 등록부 보존 | PASS | M06, 변경 감사(등록부 바이트 동일) |
| 15. 공식 계약 출력 재생성 일치 | PASS | M10, 기존 15개 바이트 동일, 새 클론 재생성 동일 |
| 16. P4 검증 FAIL 0 | PASS | PASS 20, BLOCKED 5 |
| 17. BLOCKED 5건 근거 없는 해제 금지 | PASS | 전후 같은 5건(B01~B04, V03), 상태 변경 0 |
| 18. 계약 검사 회귀 0 | PASS | PASS 16, FAIL 0(C03L·C07L은 LEGACY→PASS, C14 신규) |
| 19. 새 클론 재현 | PASS(범위 표시) | 10장 |
| 20. 비밀정보 노출 0 | PASS | M14, 커밋 훅, 푸시 전 검사 모의 |

수정 대상이 아닌 산출물은 기준 커밋과 git blob으로 비교했다(`logs/s2b2_legacy/data_file_hashes.csv`). 바뀐 파일의 행·열·원인은 `logs/s2b2_legacy/data_file_changes.csv`에 있다.

---

## 10. P4·S2-B1 회귀와 재현성

**작업 폴더**

| 단계 | 결과 |
|---|---|
| P4 명령 7개 | 모두 종료코드 0, PASS 20·BLOCKED 5 |
| `data/` | 변경 0 |
| P4 로그·생성 문서 | 실행 시각, `accessibility_gunsan.csv` 입력 해시, V16 컴파일 대상 수(49 → 53, S2-B1·S2-B2에서 더한 스크립트 4개), V20 문구, 무장애 정제 결과 2열(NO_OP), 컬럼 명세 2열 |
| 산출물 검사 | M01~M18 PASS 18(34초). M17·M18은 S2-B2에서 더함 |
| 정규화·필터 재실행 | 정규화본·필터본 바이트 동일(필터 매니페스트 날짜만 바뀌어 되돌림) |

**새 클론**(`requirements.txt`로 만든 가상환경, Python 3.12.1)

| 단계 | 결과 |
|---|---|
| 계약 산출물 재생성 | 커밋된 파일과 바이트 동일 |
| 계약 검사·산출물 검사·로더·변경 감사 | PASS 16, PASS 18, 통과, 예정되지 않은 변경 0 |
| P4 명령 7개 | 모두 종료코드 0, PASS 20·BLOCKED 5, `data/` 변경 0 |
| 차트 PNG 12개 | 바이트는 다르나 픽셀 동일 12/12 |
| 무장애 정규화 재실행(상세 파일 없음) | 상세 항목 열이 달라짐(975줄). 지역코드 열은 C03L PASS |
| 무장애 정규화 재실행(로컬 상세 파일 사본 넣음) | 커밋된 정규화본과 바이트 동일 |

- 재현 범위: 무장애 상세 원문 `data/raw/accessibility/details/`(1,003개)는 저장소에 없다(.gitignore). 새 클론은 지역코드 수정은 재현하지만 정규화본 전체는 상세 파일이 있어야 재현한다.
- 컬럼 명세 `validation_report.md`의 변경 목록은 스키마가 바뀐 첫 실행에서 "추가"를, 다음 실행부터 "변경 없음"을 적는다. 다음 실행 상태로 커밋했고 README의 허용 차이에 적었다.

---

## 11. 수정된 파일 목록

| 구분 | 파일 |
|---|---|
| 계약 | `scripts/contract/jdt_contract.py`, `check_contract.py`, `materialize_contract.py`, `check_materialization.py`, 새 `contract_data.py` |
| M8 | `scripts/accessibility/02_normalize_accessibility.py`, `03_make_metadata.py`, `04_validate_accessibility.py`, `scripts/clean/02_clean_accessibility.py`(설명), `scripts/docs/build_cleaning_results.py` |
| M9 | `scripts/mapping/01_map_tourapi_foodservice.py`·`02_build_canonical_places.py`·`scripts/audit/generate_candidates.py`(가드), `scripts/clean/09_validate.py`(V20 문구), 새 `data/mapped/README.md` |
| M10 | `scripts/mapping/03_validate_mapping.py`, `scripts/tourapi/03_normalize.py`·`07_normalize_pet_tour.py`·`scripts/foodservice/02_normalize.py`(호환 열 주석) |
| 감사 도구 | 새 `scripts/audit/s2b2_change_audit.py` |
| 데이터 | 3.3절의 7개, `data/contract/manifest.json`, 새 `data/contract/legacy/canonical_place_id_map.csv` |
| 문서 | 계약 문서, 통합 처리 흐름, 컬럼 명세 설정 2개와 생성 문서, 정제 결과 문서·차트 3개, README, 계획, 로드맵, 이 보고서 |
| 로그 | `logs/wk05_*`(P4), `logs/s2a_contract/`, `logs/s2b1_contract/`, 새 `logs/s2b2_legacy/` |

---

## 12. 남은 위험과 후속 작업

| 위험·발견 | 영향 | 후속 |
|---|---|---|
| 무장애 상세 원문이 저장소에 없음 | 새 클론에서 정규화본 전체를 재현하지 못함 | 상세 파일을 커밋할지, 해시 목록만 둘지 결정(S2-C) |
| 구 메타데이터 생성기 3개가 실행 날짜로 dataset_id를 만듦 | 다시 실행하면 데이터셋 ID가 깨짐 | 실행 금지로 기록. 재수집 전에 무장애 생성기처럼 고친다 |
| 컬럼 명세의 무장애 정규화본 "군산 레코드 수 26건" | 구 지역코드 규칙(37·2)의 숫자. 실제 군산 범위는 72건 | 명세 생성기가 범위 판정 파일을 쓰도록 고친다(문서 정정) |
| 구 카탈로그 `docs/datasets.csv`와 현재 카탈로그 공존 | 두 카탈로그가 다를 수 있음 | 로드맵 S0-6 결정 |
| 카탈로그의 정규화본 SHA-256은 CRLF 작업본 기준 | 체크아웃 환경에 따라 값이 다름 | 계약 매니페스트처럼 LF 기준으로 통일 검토 |
| 원천의 새 시도 코드(전남광주통합 12, 세종 36110) | 군산 범위에는 영향 없음. 전국 정제로 넓힐 때 법정동 대조 필요 | 확장 시 처리 |
| 가드는 실행 인자로 풀 수 있음 | 감사 목적으로 구형 파일을 다시 만들 수 있음 | P4 V01·V20과 C07L 보존 검사가 변경을 잡는다 |
| 사람 검토 47건, 반려동물 기본 요구 수준, 상세 수집 261회 | 동일성 확정·조건 판정이 미정 | S2-C·S1-B |
| 원격 키 미교체 | 푸시 불가 | 키 재발급 |

이번 범위에서 하지 않은 것: 신규 TourAPI 음식점 74곳 매칭, 47건 사람 승인, 무장애 45·반려동물 216 수집, 반려동물 정책 결정, XML·DTD·XSD·JSON-LD, RDF·SPARQL, 추천·UI, 관계없는 리팩터링.

---

## 13. S2-C·S3 착수 가능 여부

시작할 수 있다.

- **S3(XML·HTML·JSON-LD)**: 공식 표와 로더가 정해졌고, 장소·원천·조건 판정·공간 관계를 검증된 상태로 읽을 수 있다. 장소 IRI는 `places.csv`의 `place_iri`, 조건은 `condition_assertions.csv`(근거 관측 포함)를 쓴다. 구형 파일을 읽을 필요가 없다.
- **S2-C(신규 음식점 매칭·사람 검토)**: 평가 이력 `match_evaluations.csv`(평가 안 함 74), 후보 `match_candidates.csv`, 검토 양식 `match_reviews.csv`와 검증 규칙이 있다. 새 매칭 결과는 생성기를 거쳐 후보(UNDECIDED)로만 들어가야 하고 구형 매핑 파일을 다시 만들지 않는다.
- 두 단계 모두 산출물을 바꾸면 계약 검사·산출물 검사·변경 감사를 함께 돌린다.

---

## 14. Git

| 커밋 | 내용 |
|---|---|
| `e33bb3d` | M8~M10 코드·데이터, 공식 로더, 계약 문서, 구형 ID 대응표 |
| `1a8c1b2` | P4 재실행 로그와 생성 문서 |
| (이 보고서와 함께 커밋) | 이 보고서, README, 계획, 로드맵, 통합 처리 흐름 현황 주석, 검사·감사 로그, 컬럼 명세 검증 보고 |

- 원격 푸시는 하지 않았다. 원격 `main`(`7e60719`) 트리의 `.env`에 있는 TourAPI 키가 지금 쓰는 키와 같다. 두 값이 같은지만 비교했고 값은 기록하지 않았다.
- 커밋마다 pre-commit 비밀정보 검사를 통과했다. 푸시 전 검사 모의 결과는 커밋 후 보고한다.
