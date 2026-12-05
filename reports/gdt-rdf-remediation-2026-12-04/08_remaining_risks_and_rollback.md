# 08 남은 위험과 되돌리는 방법

## 1. 남은 위험

수정으로 없어지지 않은 것만 적는다. 수치의 근거는 `reaudit/checks/verification_results.md`와 `evidence/final_verification_results.csv`에 있다.

| 번호 | 남은 것 | 왜 남았나 | 발표·서비스에 미치는 영향 | 다음 단계 |
|---|---|---|---|---|
| R-01 | **변경이 커밋되지 않았다.** 그래프·어휘표·뷰어가 작업 폴더에만 있다 | 요청이 커밋·푸시·병합을 금지했다 | 저장소를 새로 받으면 수정 전 그래프(467,485)와 수정 전 화면이 나온다. 발표 PC가 이 작업 폴더가 아니면 수치가 다르다 | 팀이 검토한 뒤 브랜치 `gdt-rdf-remediation-2026-12-04`를 커밋할지 정한다 |
| R-02 | 축제 4개의 기간·장소가 없다 | 공식 원천이 없다. 추정·웹 검색으로 채우지 않았다 | 서비스 화면의 축제 카드는 ‘기간 미확인’으로 나온다. 축제 기간으로 거르는 기능은 결과가 없다 | 공식 일정 원천(TourAPI 행사 상세 또는 군산시 공고)을 수집 단계에 추가 |
| R-03 | 좌표계가 여전히 미확인이다(식품접객업 5,975 · 주차장 176 · 무장애 음식점 129) | 원천에 좌표계 선언이 없다 | 거리·근접 주차 후보 8,499건은 전부 추정치다 | 제공 기관의 좌표계 명세 확보 |
| R-04 | 동일성 후보 47쌍이 모두 미결정이다 | 자동 병합은 금지 사항이다. 주소가 시군구 수준이라 확인할 근거가 없다 | “같은 곳”이라고 말할 수 없다 | 상세 주소 또는 사람 검토 기록 |
| R-05 | 주소를 도로명·번지로 나누지 않았다 | 결정 D-01(임의로 나누지 않는다) | 주소 노드는 전체 주소 한 줄(`schema:name`)만 가진다. `schema:streetAddress`·`addressLocality`로 질의하면 결과가 없다 | 주소 정제 단계가 생기면 분해 |
| R-06 | 장소의 `prov:wasDerivedFrom`이 PROV 기대 정의역 밖이다(재감사 RDF-23 PARTIAL) | 결정 D-05(`prov:Entity` 일괄 선언 안 함) | RDFS 추론기를 돌리면 장소가 `prov:Entity`로 추론된다. 위반은 아니다 | 선언 여부 결정 |
| R-07 | 어휘표 35행(반려동물 MET → `schema:amenityFeature`)이 구현되지 않았다(재감사 MAP-08 PARTIAL) | 구현 결정이 없다 | 어휘표 비고에 ‘미구현’이라고 적혀 있다 | 구현 여부 결정 |
| R-08 | 이벤트 유형(행사·코스) 5곳이 장소로 들어 있다(재감사 RDF-09 PARTIAL) | 결정 D-04 범위 밖 | 장소 수 6,610에 포함된다 | 클래스 매핑 결정 |
| R-09 | SHACL 형상이 최소 범위다 | 형상 9개는 구조와 금지 진술을 본다. 어휘표 79행을 모두 형상으로 옮기지 않았다 | “SHACL로 값이 맞는지 검증했다”고 말하면 틀린다. 값의 정확성은 원천 대조(재감사)가 본다 | 79행 형상화 |
| R-10 | 옛 6자리 우편번호 5건(SHACL 경고) | TourAPI 원천 값 그대로 | 우편번호 형식이 섞여 있다 | 원천 갱신 시 |
| R-11 | 무장애 음식점 데이터셋에 발행 기관·수집일이 없다 | 근거가 저장소에 없다 | 이 데이터셋의 출처를 물으면 파일명과 선별 규칙까지만 답할 수 있다 | 제공 기관·수집일 확인 후 `data/metadata/datasets.csv`에 등록 |
| R-12 | 식품접객업 원천 CSV의 포털 원본이 없다 | 수집 시 원본을 보관하지 않았다 | 18,404행이 포털 값과 같은지 확인할 수 없다(정제 이후는 확인됨) | 원본 파일 보관 |
| R-13 | 12-04 시각화 설계 문서(01~05)가 수정 전 수치를 담고 있다 | 비교 기준 문서라 보존했다 | 그 문서의 대사를 그대로 읽으면 틀린다(“19행”, “12-01 그래프”, “62개”) | [07_FINAL_TEAM_HANDOFF.md](07_FINAL_TEAM_HANDOFF.md)를 쓴다 |
| R-14 | 뷰어를 사람에게 평가받지 않았다 | 자동화 과업과 수치 재계산만 했다 | “사용자 검증을 했다”고 말할 수 없다 | 팀 시연 리허설 |
| R-15 | 서비스 화면(web/)은 단위 시험·타입 검사만 다시 돌렸다. 브라우저 전체 시험은 이번에 돌리지 않았다 | 범위와 시간 | 축제 화면이 ‘기간 미확인’으로 나오는 것은 단위 시험으로만 확인했다 | 발표 전 화면을 한 번 열어 본다 |

## 2. 되돌리는 방법

커밋이 없으므로 Git으로 전부 되돌릴 수 있다. 아래 명령은 **이 작업의 변경을 지운다.** 실행 전에 필요한 파일을 따로 복사해 둔다.

### 전부 되돌리기

```bash
# 저장소 루트에서. 추적 중인 파일을 시작 시점(커밋 4290341)으로 되돌린다
git checkout 4290341 -- data/entities.json data/entities-draft.json data/rdf/gdt.ttl data/jsonld \
  logs/rdf_migration/validation.json docs/data_design/GDT_매핑어휘표.xlsx docs/data_design/GDT_매핑_보기_assets \
  scripts/jsonld scripts/course/graph_places.py scripts/clean web/tests/unit/festival.test.ts \
  reports/gdt-rdf-visualization-2026-12-03 reports/gdt-visualization-redesign-2026-12-04
# 이 작업이 새로 만든 파일(추적 안 됨)
#   data/rdf/shapes/  scripts/jsonld/validate_shacl.py  data/review/foodservice_scope_hold.csv
#   logs/rdf_migration/shacl_report.json  logs/rdf_migration/shacl_report.ttl
#   reports/gdt-rdf-remediation-2026-12-04/
```

`git checkout … -- scripts/jsonld`는 새로 만든 `validate_shacl.py`를 지우지 않는다(추적 안 됨). 남겨 둬도 다른 스크립트에 영향이 없다.

되돌린 뒤 확인: `py -3.12 -X utf8 scripts/jsonld/validate_mapping.py`가 467,485 트리플을 보고하면 수정 전 상태다.

### 일부만 되돌리기

| 되돌릴 것 | 고칠 곳 | 뒤따라 할 일 |
|---|---|---|
| 주소 노드(D-01) | `scripts/jsonld/mapping_graph.py` `prepare_nodes()`의 주소 분기, 어휘표 5·45·60행 | 그래프 재생성, 12-03 엔진의 주소 명세 3종, SHACL PostalAddress 형상 |
| 무장애 음식점 분류(D-02) | 같은 파일 `add_supplementary()` | 그래프 재생성 |
| 주차 기준일(D-03) | 같은 파일의 주차 데이터셋 부분, 어휘표 72행 | 그래프 재생성, 12-03 엔진 `parking.dateModified` 명세 |
| 축제 사실 | 되돌리지 않기를 권한다(근거 없는 진술이 다시 나간다). 공식 원천을 구하면 그 값으로 새로 넣는다 | `scripts/jsonld/validate_mapping.py`의 축제 검사, SHACL FestivalEventShape, `web/tests/unit/festival.test.ts` |
| 어휘표 | `_baseline/docs/GDT_매핑어휘표.xlsx`가 수정 전 파일이다(ZIP에는 없다. 이 작업 폴더에만 있다). 셀 단위 변경은 `evidence/mapping_workbook_changes.csv` | 12-04 뷰어 재빌드 |
| 식품접객업 범위 규칙(D-06) | `scripts/clean/03_clean_foodservice.py`의 `SCOPE_address_hold` 분기, `scripts/clean/09_validate.py` | 현재는 해당 행이 0이라 정제본에 차이가 없다 |

어느 경우든 마지막에 `reports/gdt-rdf-remediation-2026-12-04/scripts/run_final_checks.py`를 돌려 그래프·뷰어·검사가 서로 맞는지 확인한다.

## 3. 수정 전 상태를 다시 보려면

- 수정 전 그래프·어휘표: `git show 4290341:data/rdf/gdt.ttl` 등 Git에서 꺼낸다.
- 수정 전 감사 결과: `reports/gdt-jsonld-integrity-audit-2026-12-04/`(고치지 않았다).
- 수정 전 화면 캡처: `screenshots/before/`.
- 수정 전후 트리플 차이: `evidence/rdf_triple_delta.csv`.
