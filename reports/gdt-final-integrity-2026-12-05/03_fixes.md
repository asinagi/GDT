# 03 이번에 고친 것 (FX-01 · FX-02 · FX-03)

세 건 모두 **명세 누락**이었다. 값이 틀린 오류는 아니었다. 원천에 없는 값을 새로 만든 것은 없다.

| ID | 남은 문제 | 고친 곳 | 그래프 변화 |
|---|---|---|---|
| FX-01 | RM-02 법정동 코드가 있는데 행정구역이 없는 1곳 | 정제 규칙 → 정제본 → 계약 → 그래프 → 어휘표 | +2 −1 트리플 |
| FX-02 | RM-13 파생 값 규칙이 어휘표에 없음 (RM-04의 좌표계 판정 근거 포함) | 어휘표 8칸 | 없음 |
| FX-03 | RM-11 두 거리 값의 입력 좌표가 다르다는 사실이 어휘표에 없음 | 어휘표 1칸 | 없음 |

## FX-01 행정구역 연결 1곳 (RM-02)

### 무엇이 문제였나

`place/tourapi/2929425` 한 곳만 행정구역(`kogdt:inAdminArea`)이 없었다.

- 원천 TourAPI 항목: `lDongRegnCd=52`, `lDongSignguCd=130`. 이 둘을 이은 `52130`은 법정동 코드표에서 **군산시**(`5213000000`)다.
- 같은 항목의 주소: ‘**전북특별자치시** 군산시 …’. 시도 이름이 틀렸다(올바른 이름은 전북특별자치도).
- 정제의 주소 판정(R04c)은 시도 이름을 코드표에서 못 찾으면 행정구역을 붙이지 않는다. 그래서 이 1곳이 비었다.
- 원천이 준 법정동 코드를 쓰는 규칙은 명세에 없었다. 3차까지는 이 규칙이 없어서 근거만 남기고 고치지 않았다.

### 규칙이 맞는지 먼저 확인했다

규칙을 더하기 전에, 주소와 원천 코드를 둘 다 가진 TourAPI 계열 행에서 두 값이 같은지 셌다.

- 주소로 시군구를 찾았고 원천 코드도 있는 행 514개: 두 시군구가 모두 같다(불일치 0).
- 주소로 시군구를 못 찾은 행: 1개(2929425).

### 고친 내용

| 단계 | 파일 | 바뀐 것 |
|---|---|---|
| 정제 규칙 | `scripts/clean/common.py` `tourapi_region_fields()` | **R04f**: 주소로 시군구를 못 찾은 TourAPI 계열 행이고 원천 `lDongRegnCd`+`lDongSignguCd`가 코드표의 시군구이면, 그 **시군구 코드만** 기록한다. 상세 법정동 코드는 만들지 않는다. 주소 판정 상태(`UNMATCHED`)는 그대로 둔다. 근거 열 `k1_evidence=source_ldong_code` |
| 정제 검증 | `scripts/clean/09_validate.py` V05b(새 검사) | 채운 행은 ① 주소로 시군구를 못 찾았고 ② 코드가 시군구 수준이고 ③ 상세 코드가 없어야 한다. 채우지 않은 행은 주소 판정 결과와 같아야 하고, 채울 수 있는데 안 채운 행이 없어야 한다. 결과 **PASS**: 채운 1행, 비교 가능 514행 일치·불일치 0 |
| 정제 지표 | `scripts/clean/08_metrics.py` · `10_build_reports.py` | 새 지표 `sigungu_from_source_ldong_code`. TourAPI K1 코드 보유 329/330 → **330/330**, 시군구 수준 87 → 88 |
| 정제 문서 | `docs/cleaning_rules.md` 등(생성물) | R04f 행 추가 |
| 정제본 | `data/clean/tour_spots.csv` | 2929425 한 행의 K1 열만 바뀜(`area_code=5213000000`, 수준 sigungu) |
| 계약 | `data/contract/places.csv` · `source_records.csv` · `manifest.json`, `scripts/contract/jdt_contract.py`(열 설명 1줄), `docs/data_design/13_data_contract_v1.md` | `P-tourapi-2929425`의 `area_code`·`k1_code_level`, 같은 레코드의 정제 행 해시. 계약 검사 M01~M16 FAIL 0 |
| 그래프 | `data/rdf/gdt.ttl` · `data/entities.json` · `data/jsonld/manifest.json` | 아래 표 |
| 어휘표 | `docs/data_design/GDT_매핑어휘표.xlsx` | 7칸(값 329→330, 6480→6481, 규칙 기재) |

### 그래프에서 바뀐 트리플(전부)

`evidence/rdf_delta.csv`

| 변화 | 주어 | 술어 | 목적어 |
|---|---|---|---|
| 추가 | `place/tourapi/2929425` | `kogdt:inAdminArea` | `admin/5213000000`(군산시, 이미 있던 노드) |
| 삭제 | `source/tourapi/2929425` | `kogdt:cleanRowSha1` | `7bd2727b…`(바뀌기 전 정제 행 해시) |
| 추가 | `source/tourapi/2929425` | `kogdt:cleanRowSha1` | `e58d2fec…`(새 정제 행 해시 = 계약 `source_records.csv`의 값) |

전체 **480,810 → 480,811**. 주어 노드 수와 행정구역 노드 수는 그대로다. 계약 장소 6,481곳 모두 행정구역이 있다(이전 6,480).

### 하지 않은 것

- 상세 법정동(동·리) 코드는 만들지 않았다. 주소 ‘전북특별자치시 군산시 미장안7길 9 1층’은 도로명 주소라 법정동 이름이 없고, 원천 코드도 시군구(52·130)까지만 준다. 상세 코드의 근거가 없다.
- 원천 주소 문자열(‘전북특별자치시’)은 고치지 않았다. 원천 값 그대로 둔다.
- 주소 판정 상태를 `MATCHED`로 바꾸지 않았다. 주소로는 찾지 못한 것이 사실이다.

## FX-02 파생 값 규칙 기재 (RM-13, RM-04 일부)

원천 값이 아니라 계약·매핑 코드가 만드는 값의 규칙을 어휘표 ‘신규정의(kogdt)’ 시트 비고(N열)에 코드 위치와 함께 적었다. **값은 하나도 바뀌지 않았다.**

| 칸 | 속성 | 적은 내용(요지) |
|---|---|---|
| N8 | `kogdt:placeStatus` | 원천 값이 아니다. 계약이 장소를 만들 때 ACTIVE. ‘병합·분리·폐기 이력 없음’이지 영업 중 확인이 아니다. 현재 6,481곳 모두 ACTIVE |
| N13 | `kogdt:crsStatus` | `declared_wgs84`(516)의 근거는 TourAPI 공식 명세를 옮긴 `docs/data_design/01_tourapi_column_spec.md`. 나머지는 선언 없음 |
| N23 | `kogdt:lifecycle` | 정제본에 남은 레코드 PRESENT, 범위 밖 OUT_OF_SCOPE(그래프에 없음). 현재 6,667건 모두 PRESENT |
| N29 | `kogdt:conflict` | 계약 `CONFLICT_TYPES`. 지금은 장소·조건당 관측 최대 1건이라 모두 NONE |
| N30 | `kogdt:resolutionRule` | 계약 `RESOLUTION_RULES` 6종. 계약 검사 M16이 독립 재유도해 차이 0 |
| N37 | `kogdt:confidenceGrade` | 계약 `LEGACY_STATUS_MAP`. 휴리스틱 등급이지 동일성 판정이 아니다. HIGH 40 · MEDIUM 7 |
| N38 | `kogdt:ambiguous` | 상위 두 후보 점수 차 15 미만 등(`AMBIG_SCORE_DIFF`) |
| N45 | `kogdt:nameSimilarity` | `scripts/mapping/01_map_tourapi_foodservice.py`의 `clean_for_match`·`name_sim` 규칙 |

## FX-03 두 거리 값의 입력 기재 (RM-11)

| 칸 | 속성 | 적은 내용(요지) |
|---|---|---|
| N44 | `kogdt:distanceM` | 근접 주차 거리는 정제본의 6자리 좌표로 `scripts/clean/07_link_candidates.py`가 잰다. 동일성 후보 거리는 이전 매핑 단계가 반올림 전 좌표로 잰 값을 그대로 옮긴다. 그래서 후보 거리를 그래프 좌표로 다시 재면 0.1 m 안팎 다를 수 있다(입력 차이이며 계산 오류가 아니다) |

두 값 모두 각자의 규칙대로 계산됐다. 어느 한쪽으로 통일할지는 정책 사안이라 바꾸지 않았다.

## 어휘표 변경 기록

17칸(FX-01 7칸 · FX-02 8칸 · FX-03 1칸 · 변경 기록 1칸). 모든 칸의 이전 값과 새 값은 `evidence/mapping_workbook_changes_round4.csv`에 있다. 원본은 Git `0907779`의 어휘표이고, `scripts/patch_workbook_round4.py`가 시트 XML의 해당 칸만 바꾼다. 바꾼 뒤 openpyxl로 전후를 대조해 기록에 없는 칸이 바뀌지 않았음을 확인했다(누적 검증 V-WB-02).
