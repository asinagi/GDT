---
name: jdt-p4-clean
description: JDT(군산 당일여행) P4 데이터 정제·전처리 파이프라인을 실행하고 검증·문서 갱신까지 수행한다. "P4 정제 다시 돌려줘", "정제 파이프라인 재실행", "K1~K5 지표 다시 계산", "제출 문서 갱신", 새 원천 데이터를 추가한 뒤 재정제할 때 사용한다.
---

# JDT P4 정제 파이프라인

데이터 파일을 직접 열어 읽지 말고 아래 명령을 순서대로 실행한 뒤 **요약 출력만** 읽는다.
모든 수치는 스크립트가 `logs/`에 기록하고, 문서는 그 로그에서 생성된다. 수치를 손으로 옮겨 적지 않는다.

## 군산 범위를 바꿀 때만: 범위 재추출

전국 원천을 새로 받았거나 판정 규칙을 바꿨을 때만 먼저 실행하고, 결과를 커밋한 뒤 아래 순서로 넘어간다.
검증 V01은 커밋된 입력이 정제 중에 바뀌지 않았는지 Git으로 확인하므로, 커밋 전에 정제를 돌리면 V01이 실패한다.

```
py -I -X utf8 scripts/filter/filter_gunsan.py --only tourapi,accessibility
```

판정 규칙(법정동 코드·주소·구 지역코드, 충돌 시 검토)은 `scripts/filter/filter_gunsan.py` 머리말에 있다. 근거가 충돌한 장소는 `data/review/gunsan_scope_review.csv`로 빠지며 원본에서 지우지 않는다.

## 실행 순서

프로젝트 루트(`D:\JDT`)에서 실행한다. `-I`(격리 모드)에서는 환경변수가 무시되므로 한글 출력을 위해 `-X utf8`을 붙인다.

```
py -I -X utf8 scripts/clean/run_all.py          # 1. 정제 (00~08 단계)
py -I -X utf8 scripts/clean/09_validate.py      # 2. 검증 (FAIL이 있으면 종료코드 1)
py -I -X utf8 scripts/clean/10_build_reports.py # 3. 규칙서·조치보고서·제출문서(md/html)·카탈로그 생성
py -I -X utf8 scripts/clean/summary.py          # 4. 요약 출력 — 이것만 읽는다
```

`py`가 없으면 `python`으로 바꾼다. 2번이 실패하면 3번으로 넘어가지 말고 원인을 고친다.

정제 결과(`data/clean/`, `data/review/`, `data/mapped/`)가 바뀌었으면 그 결과를 먼저 커밋한 뒤 데이터 계약 산출물을 다시 만들고 검사한다. `check_materialization.py`의 M12는 P4 산출물이 커밋된 상태와 다르거나 매니페스트 입력 해시와 다르면 FAIL이다.

```
py -I -X utf8 scripts/contract/materialize_contract.py     # data/contract/ 재생성
py -I -X utf8 scripts/contract/check_materialization.py    # M01~M16, FAIL이 있으면 종료코드 1
```

주차장 등록부에 없는 주차장이 생기면 재생성이 멈춘다. 새 주차장이면 `--register-new-parking`을 붙여 다시 실행하고, 모호하다고 나오면 `data/contract/parking_id_registry.csv`를 사람이 확인한다.

## 결과 확인 방법

1. `summary.py` 출력으로 건수·K1~K5·검증 결과를 본다.
2. 검증에서 FAIL이 나오면 `logs/wk05_validation.csv`의 해당 행 `detail`만 읽는다.
3. 특정 레코드가 궁금할 때만 해당 파일을 Grep으로 좁혀서 본다. 정제 CSV 전체를 읽지 않는다.

## 단계와 산출물

| 단계 | 스크립트 | 산출물 |
|---|---|---|
| 00 | `00_normalize_beopjeongdong.py` | `data/normalized/beopjeongdong_normalized.csv`, `data/filtered/gunsan/beopjeongdong_gunsan.csv` |
| 01~05 | `01_clean_tourapi` ~ `05_clean_parking` | `data/clean/*.csv`, `data/review/*` |
| 05a | `05a_detail_collection_targets.py` | `data/review/detail_collection_targets.csv` (API 호출 없음, 수집 대상 목록) |
| 06 | `06_check_tourist_spots.py` | `data/review/tourist_spots_all_dedup.csv` (장소 추가 없음) |
| 07 | `07_link_candidates.py` | `data/mapped/parking_nearby_candidates.csv`, `data/review/place_match_k1_recheck.csv` |
| 08 | `08_metrics.py` | `logs/wk05_k_metrics.csv`, `wk05_k1_summary.csv`, `wk05_areacode_fail.csv` |
| 09 | `09_validate.py` | `logs/wk05_validation.csv` |
| 10 | `10_build_reports.py`(제출 문서 15절이 없으면 14절 뒤에 생성, 1절 건수·md/html 수치 불일치 시 중단) | `docs/cleaning_rules.md`, `docs/data_audit/p4_remediation_report_2026-10-13.md`, `docs/data_design/12_notion_submission_summary.md`(15절 이후)·`.html`, `data/metadata/datasets.csv` |

공통 모듈: `utils.py`(이름·좌표·시간 정규화), `k1_beopjeong.py`(주소 → 법정동코드), `common.py`(공통 행 스키마).

## 지켜야 할 규칙

- `data/raw/`, `data/filtered/`, `data/normalized/`의 기존 파일과 `docs/data_audit/place_match_candidates.csv`는 읽기만 한다. `run_all.py`가 실행 전후 해시를 비교한다.
- 근거 없는 값을 채우지 않는다. 특히 법정동코드: 주소에 법정동명이 없으면 상세 코드를 주지 않는다. `5213000000`은 군산시 시군구 코드이지 장소별 코드가 아니다.
- 좌표·주소·전화가 없다는 이유로 레코드를 지우지 않는다. `routable=N` 같은 표시로 남긴다.
- HIGH_CONFIDENCE·REVIEW·AMBIGUOUS 매칭을 자동으로 승격하지 않는다. 새 관계는 전부 `CANDIDATE`다. V20이 이번 실행의 신규 병합 0건을 확인한다.
- API가 필요한 상세정보는 수집하지 않고 `05a` 목록에만 올린다. 이미 받은 무장애 상세·반려동물 조회 결과는 그대로 둔다(V19).
- 제출 문서 1~14절의 건수를 바꾸면 1절 표의 `정제(Clean)` 열을 실행 결과와 맞춘다. 맞지 않으면 10단계가 멈춘다.
- 검증 기준을 낮춰서 통과시키지 않는다. 외부 근거가 없으면 `BLOCKED`로 둔다.
- 커밋·푸시는 사용자가 따로 지시할 때만 한다.

## 새 데이터셋을 추가할 때

1. 원본을 `data/raw/<source>/`(또는 제공된 정규화 파일이면 `data/normalized/`)에 복사하고 해시를 확인한다. 루트의 원본은 지우지 않는다.
2. `scripts/clean/NN_clean_<name>.py`를 만들고 `common.place_head()`로 공통 컬럼을 채운다.
3. `run_all.py`의 `STAGES`와 `IMMUTABLE_INPUTS`, `08_metrics.py`의 `DATASETS`·`TIME_FIELDS`, `09_validate.py`의 `PLACE_FILES`에 등록한다.
4. 새 분류값은 `data/metadata/k5_category_skos_map.csv`와 `utils.K5_SKOS_MAP`에 함께 추가한다.
5. 위 실행 순서를 다시 돌린다.

## 문서 수정 범위

- `12_notion_submission_summary.md`의 1~14절은 사람이 쓴 설명이라 스크립트가 건드리지 않는다. 15절 이후는 `10_build_reports.py`가 매번 덮어쓰므로 직접 고치지 말고 스크립트를 고친다.
- `docs/cleaning_rules.md`와 조치 보고서도 전체가 생성물이다.
