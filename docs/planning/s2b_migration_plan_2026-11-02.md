# S2-B 데이터 마이그레이션 계획 — 계약 v1 적용

**작성일**: 2026-11-02 (S2-A 산출물)  
**근거**: [데이터 계약 v1.0.0](../data_design/13_data_contract_v1.md) · [S2-A 완료 보고서](../data_audit/s2a_data_contract_report_2026-11-02.md)  
**입력 미리보기**: `logs/s2a_contract/`(계약 검사가 만든 변환 결과. 기존 파일은 아직 그대로다)  
**진행 상황 (2026-11-04)**: M1~M7은 S2-B1에서 계약 v1.0.1로 적용했다([S2-B1 보고서](../data_audit/s2b1_migration_report_2026-11-03.md)). M8~M10은 S2-B2에서 적용했다([S2-B2 보고서](../data_audit/s2b2_legacy_migration_report_2026-11-03.md)). 계약 검사 LEGACY는 0이다.

---

## 0. 원칙

- 기존 파일을 덮어쓰지 않고 새 계약 산출물을 옆에 만든다. 구형 파일은 호환 기간 동안 남긴다.
- 새 ID를 임의로 만들지 않는다. `place_id`는 기준 원천 레코드에서 정한다.
- 휴리스틱 후보는 사람 승인 전까지 병합하지 않는다.
- 각 단계는 계약 검사(`scripts/contract/check_contract.py`)와 P4 검증(`scripts/clean/09_validate.py`)을 모두 통과해야 다음으로 넘어간다.

---

## 1. 작업 순서

| 순서 | 작업 | 입력 | 산출물 | 완료 기준 | 검증 | 상태 |
|---|---|---|---|---|---|---|
| M1 | 원천 레코드 표 | `data/clean/*.csv` | `data/contract/source_records.csv`(원천 레코드 키, 원천 코드, source_id, dataset_id, 생명주기) | 원천 레코드 6,667개, 키 중복 0 | C05 | 완료(S2-B1) M01 |
| M2 | 장소 표와 장소–원천 연결 | M1, `logs/s2a_contract/place_source_link_preview.csv` | `data/contract/places.csv`, `place_source_links.csv` | 장소 6,481곳, 보조 원천 고아 0, 재실행 동일 | C05·C10 | 완료(S2-B1) M02·M03 |
| M3 | 손상 식별자 복구 사본 | `logs/s2a_contract/id_repair_plan.csv` | 후보 파일의 복구 사본(원본 파일은 그대로) | 복구 376칸 전부 원천 식별자와 일치, 복구 불가 0 | C04 | 완료(S2-B1) M08 |
| M4 | 매칭 후보 표 | `logs/s2a_contract/match_status_mapping.csv` | `data/contract/match_candidates.csv`(새 모델 필드 + 구형 상태 보존) | 휴리스틱 47·후보 없음 4·평가 안 함 74 모두 UNDECIDED | C06·C07 | 완료(S2-B1) M04 |
| M5 | 검토 기록 양식 | — | `data/contract/match_reviews.csv`(후보 ID, 결정, 검토자, 시각, 근거) | 빈 양식과 입력 규칙 | C07 | 완료(S2-B1) M04 |
| M6 | 조건 단언 표 | 정제본, 주차장 근접 후보 | `data/contract/condition_assertions.csv` | 장소마다 조건 상태 하나, MET은 명시 근거만 | C08·C09 | 완료(S2-B1) M05·M15·M16 |
| M7 | 공간 관계 표 | `data/mapped/parking_nearby_candidates.csv` | `data/contract/spatial_relations.csv` | 8,499행 SPATIAL_NEARBY, 동일성 관계 0 | C06 | 완료(S2-B1) M07 |
| M8 | 정규화 지역코드 혼용 정리 | `scripts/accessibility/02_normalize_accessibility.py` | 원천 구 지역코드와 법정동 코드를 다른 열로 저장하는 정규화 | 혼용 5,637행 → 0, 정제본 변화 0 | C03·C03L | 완료(S2-B2) C03L |
| M9 | `canonical_places.csv` 대체 | M2·M4 | 장소 표로 대체, 구형 파일은 `legacy` 표시 후 보존 | 미승인 병합 0 | C07L → PASS | 완료(S2-B2) C07L·M17 |
| M10 | 구형 K 이름 사용 코드 정리 | 구형 이름을 읽는 스크립트 13개 | 표준 필드 사용 또는 호환 계층 호출 | 새 코드의 구형 이름 0, 기존 산출물 회귀 0 | C01·P4 V16 | 완료(S2-B2) C14 |

- M1~M7은 새 파일만 만든다. M8~M10은 기존 코드를 고치므로 회귀 시험을 먼저 준비한다.
- S2-B2 결과: M8은 정규화 스크립트를 고치고 무장애 정규화본·군산 필터본을 다시 만들었다(혼용 5,637행 → 0, 정제본 변화 0). M9는 구형 파일을 지우거나 이름을 바꾸지 않고 감사용 LEGACY로 격리하고 공식 장소 마스터를 `data/contract/places.csv`로 정했다. M10은 구형 이름을 쓰는 코드를 A·B·C로 나누고 현재 실행되는 3개를 표준 열로 바꿨다(나머지는 호환 계층 6개, 실행 금지 기록 6개).
- S2-B1 적용 중 계약을 v1.0.1로 보완했다. 조건 적용 대상(분모), 원천별 관측과 장소 판정 분리, 반려동물 요구 수준, 매칭 평가 이력, 검토 기록 검증, 주차장 ID 등록부가 더해졌다. 상태 열의 M01~M16은 `scripts/contract/check_materialization.py`의 검사 번호다.
- M6 산출물은 `condition_observations.csv`(관측), `condition_assertions.csv`(판정), `condition_coverage.csv`(분모)로 나뉘었다. M4에는 `match_evaluations.csv`(평가 이력)가 더해졌고 M2에는 `parking_id_registry.csv`(주차장 ID 등록부)가 더해졌다.
- `data/contract/`는 P4 보호 대상 디렉터리가 아니다. 계약 산출물이므로 `run_all.py` 입력 해시 목록에는 넣지 않는다.

---

## 2. 검토가 필요한 결정

| 결정 | 선택지 | 영향 |
|---|---|---|
| 반려동물 필수 조건의 기본 요구 수준 | v1.0.1에서 `ANY_AREA`·`ALL_AREAS`로 나눔. 화면 기본값은 팀 결정 | `ANY_AREA` 4곳, `ALL_AREAS` 1곳 |
| 무장애 원문 분류 규칙 | 규칙 없이 INDETERMINATE 유지 / 문구 규칙 + 사람 검토 후 MET | 무장애 필수 조건 결과 0곳 → 수십 곳 |
| `data/contract/` 파일을 커밋할지 생성물로 둘지 | S2-B1에서 커밋으로 정함. 주차장 ID 등록부는 커밋해야 ID가 고정되고, 나머지는 매니페스트 해시로 재현을 확인한다 | 조건 판정 파일 약 22MB |
| 신규 TourAPI 음식점 74곳의 휴리스틱 매칭 | S2-B2 이후. 결과는 후보(`UNDECIDED`)로만 기록 | 평가 이력 `NOT_EVALUATED` 74 → `EVALUATED` |
| 휴리스틱 47건 검토 담당과 일정 | — | 그래프 병합(P12) 시작 시점 |

---

## 3. 위험

| 위험 | 대응 |
|---|---|
| 장소 ID를 바꾸면 이후 RDF IRI가 깨짐 | 계약 v1의 ID 규칙을 바꿀 때는 버전을 올리고 `jdt:mergedInto` 같은 이력을 남긴다 |
| 구형 스크립트 수정 중 기존 산출물 변경 | M8·M10 전에 레코드 단위 회귀 비교(S1-A와 같은 방식)를 준비한다 |
| 조건 상태가 대부분 NOT_COLLECTED | S1-B 상세 수집(261회) 후 M6을 다시 실행한다 |
| 주차장 원천을 다시 받아 행 순서가 바뀜 | 등록부가 자연키로 기존 ID에 대응시킨다. 새 행은 `--register-new-parking`, 모호한 행은 사람이 확인할 때까지 산출물 생성을 멈춘다 |
