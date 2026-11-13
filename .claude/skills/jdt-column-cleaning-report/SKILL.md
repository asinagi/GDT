---
name: jdt-column-cleaning-report
description: JDT 수집원별 컬럼 명세와 컬럼별 정제·전처리 수행 결과표, 정제 전후 통계 차트, Notion 제출 문서를 다시 만든다. "컬럼 명세 갱신", "컬럼별 정제 결과표 다시 만들어줘", "정제 전후 차트 다시 그려줘", "과제 제출 문서 갱신"처럼 정제 결과를 컬럼 단위로 보고할 때 사용한다. 정제 자체를 다시 돌릴 때는 jdt-p4-clean을 먼저 쓴다.
---

# JDT 컬럼 명세·정제 결과 보고

정제 파이프라인(`jdt-p4-clean`)이 만든 산출물을 읽어 컬럼 단위 보고 자료를 만든다.
이 Skill은 기존 정제 결과를 고치지 않는다. 새로 쓰는 데이터 파일은 지역별 관광명소의 컬럼 정제 사본 하나뿐이다.

## 실행 순서

프로젝트 루트(`D:\JDT`)에서 순서대로 실행하고 **마지막 요약 출력만** 읽는다.

```
py -I -X utf8 scripts/clean/11_clean_tourist_spots_sample.py   # 1. 지역별 관광명소 500건 컬럼 정제 사본
py -I -X utf8 scripts/docs/generate_column_dictionary.py       # 2. 컬럼 명세(3열 CSV·md·html) 재생성 + 검증
py -I -X utf8 scripts/docs/build_cleaning_results.py           # 3. 컬럼별 정제 결과표·통계·차트·제출 문서
```

- 1번은 `data/review/tourist_spots_all_dedup.csv`(파이프라인 06 단계 산출물)가 있어야 한다.
- 2번이 실패(종료 코드 1)하면 3번으로 넘어가지 않는다. 새 컬럼이 생겼다면 `--add-missing`으로 매핑에 추가하고 `config/column_meanings.csv`에 의미를 채운다.
- 3번은 컬럼 계획이 실제 정제 파일과 다르면 멈춘다. 그때는 `build_cleaning_results.py`의 `SOURCES` 계획을 정제 스키마에 맞춘다.

## 산출물

| 위치 | 내용 |
|---|---|
| `data/clean/tourist_spots_all_sample.csv` | 지역별 관광명소 컬럼 정제 사본 (장소 미등록, `registration_decision` 참조) |
| `docs/data_design/column_dictionary/<dataset>_columns.csv` | Notion 가져오기용 컬럼 명세 (이름, 한글 컬럼명, 데이터 타입/예시) |
| `docs/data_design/cleaning_results/JDT_p4_cleaning_submission.md` · `.html` | 제출 문서: ①컬럼 명세 ②Skill·Agent ③컬럼별 결과 ④정제 데이터셋 ⑤차트 |
| `docs/data_design/cleaning_results/column_cleaning_results_all.csv` | 전 컬럼 결과 (규칙ID·실행 코드·Skill·변경·실패·보류 건수) |
| `docs/data_design/cleaning_results/charts/*.png` | 통계 차트 |

## 집계 규칙 (바꾸지 말 것)

- 정제 전 = 파이프라인 입력 파일, 정제 후 = 정제 산출물. 같은 식별자의 레코드끼리만 비교한다.
- 변경 건수는 정제 전 컬럼과 1:1로 대응하는 컬럼에서만 센다. 새로 만든 컬럼은 '신규'로 적고 생성 건수를 따로 적는다.
- 폐업·서비스 밖 업종으로 빠진 행은 컬럼 정제 건수에 넣지 않는다.
- 유효값 비율은 `QUALITY_RULES`에 규칙이 있는 값만 계산한다. 규칙이 없으면 N/A다. 변경률을 품질 개선율로 쓰지 않는다.
- 정제가 필요 없는 컬럼은 `NO_OP`로 적는다. NO_OP인데 값이 달라지면 스크립트가 멈춘다.

## 지켜야 할 규칙

- `data/raw/`, `data/filtered/`, `data/normalized/`는 읽기만 한다.
- 제출 문서의 Skill·Agent 실행 여부는 사실대로 적는다. Python 명령을 직접 실행했으면 Skill 도구 호출로 적지 않는다 (`build_cleaning_results.py`의 `SKILL_REPORT_STATUS`).
- 커밋·푸시는 사용자가 따로 지시할 때만 한다.
