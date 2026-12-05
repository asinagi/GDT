# 04 P0-B 원천 → 정제 → RDF 값 대조

**자료**

| 구분 | 파일 | 내용 |
|---|---|---|
| 증거 | `evidence/source_value_checks_all.csv.gz` | 전체 142,538행 |
| 증거 | `evidence/source_value_checks.csv` | 발췌 397행. 검사마다 일치 예시 몇 행과 불일치·근거 없음·미검증 행 전부 |
| 증거 | `evidence/source_check_coverage.csv` | 검사별 집계 |
| 증거 | `evidence/mapping_coverage.csv` | 어휘표 행별 대조 상태 |
| 검사 결과 | `checks/audit_source_values.json` | |

재현: `py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/audit_source_values.py`

## 1. 방법

레코드 하나마다 두 단계를 따로 판정한다.

| 단계 | 비교 | 판정 방법 |
|---|---|---|
| stage1 원천 → 정제 | 원천 파일 값을 변환한 결과와 정제 파일 값 | 원천 값에 이 감사가 다시 구현한 변환 규칙을 적용해 정제 값과 비교한다. 변환 규칙은 어휘표의 ‘변환 규칙’ 열 문장을 그대로 옮긴 것이다 |
| stage2 정제 → RDF | 정제 값과 그래프의 트리플 | 정제 값이 기대한 주어·술어·자료형·언어로 그래프에 있는지 본다. 원천이 비어 있으면 진술이 없어야 정상이다 |

- 프로젝트의 정제 코드나 이전 검증기는 import하지 않았다.
- 발췌 CSV 한 행이 대조 한 건이다. 열은 다음과 같다.
  - 원천 쪽: 원천 파일·키·열·값
  - 정제 쪽: 정제 열·값
  - 규칙 ID
  - RDF 쪽: 주어·술어·목적어·자료형
  - 판정: 두 단계 판정, 최종 판정, 사유

**변환 규칙 ID**

전체 문장은 `checks/audit_source_values.json`의 `rules`에 있다.

| 규칙 | 내용 |
|---|---|
| R-ID | 같은 문자열 |
| R-NFC | NFC 정규화, 앞뒤 공백 제거, 연속 공백을 1칸으로 |
| R-ADDR12 | addr1과 addr2를 결합 |
| R-COORD6 | 소수 6자리로 반올림. 위경도가 뒤바뀌었으면 교환 |
| R-DT14 / R-D8 / R-DISO | 날짜·시각 형식 변환 |
| R-K5 / R-CLASS | ‘클래스 매핑’ 시트로 분류 개념과 schema 클래스를 정함 |
| R-CRS | 좌표계 상태 |
| R-ADMIN | 법정동 판정 |
| R-LINK | 같은 contentid로 연결 |
| R-HTML | 태그 제거 |
| R-JOIN | 반려동물 문구 결합 |
| R-BOOL-FEE / R-BOOL-YN | 불리언 변환 |
| R-NNI | 음이 아닌 정수 |
| R-PV | 중간 노드 |
| R-PARENT | 법정동코드 자릿수 구조 |
| R-COND | 조건 판정 |
| R-SHA1 | 정제 행 해시 |
| R-HAV | 하버사인 거리 |
| R-SEL-BF | 보조 원천 선별 |
| R-UNSOURCED | 근거 없는 사실 |

**판정 종류**

| 판정 | 뜻 |
|---|---|
| MATCH | 일치 |
| OMITTED_OK | 원천이 비어 있고 진술도 없다(정상) |
| MISMATCH | 값이 다르다 |
| MISSING_IN_RDF | 그래프에 없다 |
| UNEXPECTED_IN_RDF | 원천에 없는데 그래프에 있다 |
| UNSOURCED_FACT | 공식 원천에 없는 값이 사실로 진술됐다 |
| NOT_VERIFIED | 근거가 없어 판정할 수 없다 |

## 2. 결과(SRC-00)

| 판정 | 행 수 |
|---|---|
| MATCH | 141,895 |
| OMITTED_OK | 479 |
| NOT_VERIFIED | 129 |
| MISMATCH | 21 |
| UNSOURCED_FACT | 14 |
| MISSING_IN_RDF · UNEXPECTED_IN_RDF · 원천 → 정제 불일치 | 0 |
| **합계** | **142,538** |

**불일치·근거 없음·미검증 164행(21 + 14 + 129)은 모두 매핑어휘표에 행이 없는 보조 데이터에서 나왔다.** 어휘표 행에 대응하는 검사는 모두 일치한다. 법정동 판정 1건만 PARTIAL이다(§4).

## 3. 기존 ‘미대조 14행’ — 모두 대조, 불일치 0

12-04 뷰어는 ‘JSON-LD에 생성됐으나 원천 대조 없음’으로 14행을 들었다. 행 번호는 `viewer/data/sceneD.js`의 d2 행 목록에서 읽었다.

| 엑셀 행 | 번호 | 원천 → RDF | 이 감사의 검사 | 비교 수 | 결과 |
|---|---|---|---|---|---|
| 23 | 20 | 무장애 contentid → TourAPI 장소 kogdt:hasSourceRecord | A-LINK | 72 | 72 MATCH |
| 27 | 24 | 무장애 상세 수집 여부 → 판정 kogdt:reasonCode | A-DETAIL | 72 | 72 MATCH |
| 34 | 30 | 반려동물 contentid → kogdt:hasSourceRecord | P-LINK | 114 | 114 MATCH |
| 35 | 31 | acmpyTypeCd → 판정 상태·한정 | P-TYPE | 4 | 4 MATCH |
| 37 | 33 | 조회 결과 status → 판정 사유 | P-STATUS | 110 | 110 MATCH |
| 49 | 44 | 식품접객업 PET_OUTIN_YN → 반려동물 판정 | F-PET | 5,975 | 5,975 MATCH |
| 76 | 69 | 법정동코드 → admin/{code} · dcterms:identifier | B-CODE | 141 | 141 MATCH |
| 77 | 70 | 시도~리명 → schema:name | B-NAME | 141 | 141 MATCH |
| 78 | 71 | 코드 구조 → schema:containedInPlace | B-PARENT | 141 | 140 MATCH, 1 OMITTED_OK(최상위 시도) |
| 79 | 72 | 생성일자 → dcterms:created | B-CREATED | 141 | 141 MATCH |
| 81 | 73 | dataset_id → dataset/{id}, 원천 레코드 dcterms:isPartOf | C-ID · C-PARTOF | 7 · 6,667 | 모두 MATCH |
| 82 | 74 | title → schema:name | C-TITLE | 7 | 7 MATCH |
| 83 | 75 | provider → schema:publisher → Organization | C-PUB | 7 | 7 MATCH |
| 85 | 77 | portal_url → schema:url | C-URL | 7 | 5 MATCH, 2 OMITTED_OK(URL 형식 아님) |

**원천 값이 그래프에 들어간 47행은 모두 대조했다(MAP-11·12, 미대조 0, 불일치 0).**
- 기존 보고의 생성 행은 45였다.
- 이 감사는 조건 판정으로만 들어간 2행을 더 대조했다.
  - 엑셀 25행: A-OBS, 756건
  - 엑셀 65행: K-HOURS, 176건

## 4. 어휘표 행별 결과 요약

| 데이터셋 | 검사 | 결과 |
|---|---|---|
| TourAPI 330 | T-ID·NAME·ADDR·ZIP·TEL·LAT·LNG·CAT·CLASS·CREATED·MODIFIED·CRS | 전부 MATCH. 원천 빈 값은 OMITTED_OK(우편번호 1, 전화 326) |
| TourAPI 범위 | T-SCOPE | 원천 331 중 정제 범위 밖 1건이 그래프에 없음 |
| TourAPI 법정동 판정 | **T-ADMIN** | **PARTIAL.** 정제 area_code → kogdt:inAdminArea는 329/329 일치(1건은 판정 없음). 원천 주소 → 법정동 판정 알고리즘은 다시 구현하지 않았다. 대신 타당성을 확인했다: 코드가 법정동 표에 있고, 군산(52130)이며, 동·리 이름이 주소에 있다 |
| 무장애 72 | A-LINK·NAME·CREATED·MODIFIED·DETAIL·OBS | 전부 MATCH. A-OBS 756은 관측 원문(R-HTML)과 판정 노드의 상태·사유·한정·충돌·규칙·관측 수·관측 ID를 대조한 수 |
| 반려동물 114 | P-LINK·TYPE·STATUS·DESC·NAME | 전부 MATCH. P-DESC는 값이 있는 2곳만 진술, 112는 OMITTED_OK |
| 식품접객업 5,975 | F-ID·LCNS·NAME·CAT·CLASS·ADDR·LAT·LNG·LDATE·CRS·PET | 전부 MATCH. 좌표 없는 8곳은 좌표·좌표계 진술 없음(OMITTED_OK) |
| 주차장 176 | K-ID·NID·NAME·ADDR·LAT·LNG·CAT·CLASS·CAP·FEE·DIS·DATE·CRS·HOURS | 전부 MATCH. 좌표 없는 1곳, 장애인 구역 빈 값 2곳은 OMITTED_OK |
| 법정동 141 | B-CODE·NAME·PARENT·CREATED | 전부 MATCH |
| 카탈로그 7 | C-ID·TITLE·PUB·URL·PARTOF | 전부 MATCH |
| 원천 레코드 6,667 | SR-ROWID·SHA1·NID·ART | 정제 행 ID·정제 행 해시·자연 ID·정제 산출물 연결 전부 MATCH(SR-SHA1: 6,667개 정제 행의 해시를 다시 계산) |
| 판정 노드 | X-PARKOBS 6,297 · COND-COUNT | 근접 주차장 판정과 계약 판정이 일치한다. RDF 판정 노드 수 = 계약에 명시된 판정 수(관측 1건 이상) |
| 공간 관계 8,499 | REL-DIST·RADIUS·RANK | 두 장소의 RDF 좌표로 하버사인 거리를 다시 계산했다. 결과는 모두 ±0.051 m 안이며 반경 안이다. 순위는 거리 순(동률 허용, 주어 3,913곳) |

**규칙 해석에서 정한 것**

같은 판단이 스크립트 주석에도 남아 있다.

- **R-COORD6**
  - 어휘표가 반올림 방식을 정하지 않았다. 그래서 두 결과 중 하나와 같으면 일치로 본다.
    - Python 부동소수 `round(x, 6)`
    - 원천 문자열의 Decimal 사사오입(ROUND_HALF_UP)
  - 둘 중 어느 쪽으로 일치했는지는 따로 세지 않았다. 반올림 규칙을 하나로 정하는 것은 [09](09_fix_recommendations.md)의 문서 보완 항목이다.
- **A-OBS**
  - 계약 raw_value는 원문의 줄바꿈을 한 칸 공백으로 접은 값이다(4건). 이를 N1·N2 변환으로 인정했다.
- **REL-RANK**
  - 같은 거리의 동률이 39건 있다. 그래서 ‘순위가 올라갈 때 거리가 줄지 않는가’로 판정했다.

## 5. 어휘표 밖 보조 데이터

### 5.1 무장애 음식점(보조 원천 `data/raw/barrierfree/…` 243행 → 그래프 129곳)

| 검사 | 결과 | 설명 |
|---|---|---|
| OUT-BF-SEL | 243/243 재현 | 선별 규칙을 다시 구현하니 같은 129곳이 나왔다. 규칙: 폐업 제외, 이름 없음 제외, 편의점·약국 등 이름 패턴 제외, 군산 사각형 밖 제외 |
| OUT-BF-NAME·ADDR·LAT·LNG | 129/129 MATCH | 좌표는 원천 문자열을 실수로 바꾼 값 그대로다. 다른 원천처럼 소수 6자리 규칙을 쓰지 않았다 |
| **OUT-BF-CAT** | **108 MATCH, 21 MISMATCH** | 원천 업종이 ‘휴게음식점·제과점(등)’인 21곳이 kogdt:food로 분류됐다. kogdt:food는 식품접객업 K5 규칙에서 일반음식점 개념이다. 생성기는 129곳 전부를 food로 고정했다(mapping_graph.py 294–296행). 식품접객업 규칙이라면 휴게음식점은 cafe_or_snack, 제과점영업은 bakery다. 그런데 원천 코드가 둘을 묶고 있어 하나로 정할 수 없다(NF-08) |
| **OUT-BF-CRS** | **129 NOT_VERIFIED** | 좌표는 진술됐지만 kogdt:crsStatus가 없다. 원천에 좌표계 선언이 없다. 다른 원천은 좌표마다 declared_wgs84 또는 assumed_wgs84_unverified를 붙인다 |

예: `<place/barrierfree/20155752009>`. 원천 faclTyCd는 ‘휴게음식점·제과점’인데 그래프에서는 `kogdt:category kogdt:food`이고, `kogdt:crsStatus`는 없다.

### 5.2 축제 이벤트(`data/festivals/gunsan_festivals.csv` 4행 → event 4개)

| 검사 | 결과 |
|---|---|
| OUT-FEST-NAME | 4/4 MATCH(TourAPI 제목과 같음) |
| OUT-FEST-PROV | 4/4 MATCH. 각 이벤트가 prov:wasDerivedFrom으로 TourAPI 원천 레코드를 가리킨다 |
| **OUT-FEST-FACT** | **UNSOURCED_FACT 14, OMITTED_OK 6** |

근거 없는 사실 14값은 다음과 같다.

| 이벤트 | 값 | 수 |
|---|---|---|
| `event/time_travel` | startDate "2026-10-09", endDate "2026-10-11", description, location "시간여행마을 일원", 이모지 | 5 |
| `event/jjamppong` | startDate "2026-10-16", endDate "2026-10-18", description, location "짬뽕특화거리", 이모지 | 5 |
| `event/beer_blues` | location "해망로 일원(장미동)", 이모지 | 2 |
| `event/cherry_night` | location "은파호수공원", 이모지 | 2 |

**근거가 없다고 본 이유**
- 입력 CSV의 출처 메모(note 열)는 ‘기간·설명: popup.html 시안(커밋 30edcfe)’과 ‘기간 미확인’이다.
- RDF가 유래 근거로 가리키는 TourAPI 원천 항목에는 행사 기간·설명·장소 필드가 없다.
  - 군산 TourAPI 원천 항목(`data/filtered/gunsan/tourapi_gunsan_source_items.json`)의 필드는 addr1·contentid·createdtime·mapx·mapy·tel·title·zipcode 등 25개다. 행사 기간 필드(eventstartdate·eventenddate)는 없다.
- 그래서 그래프만 읽는 사람은 이 날짜를 ‘TourAPI에서 온 공식 일정’으로 오인할 수 있다.
- 생성기 manifest의 `supplementary_mapping_policy`도 ‘실제 입력된 시작/종료 날짜’라고만 쓰고 출처는 밝히지 않는다.

**이 감사가 하지 않는 것**
- 이 날짜가 틀렸다고 판정하지 않는다. 판정할 원천이 없다.
- 맞는 값으로 보정하지도 않는다(NF-07).
- 문제는 **출처가 화면 시안인 값을 공식 원천에서 유래한 사실로 진술한 것**이다.

## 6. 확인하지 못한 것

| 항목 | 이유 | 필요한 것 |
|---|---|---|
| 주차장 포털 원본 → 제공 파일 | 저장소의 최초 입력(`data/raw/parking/…` 176행)이 이미 정규화된 제공 파일이다. 이 감사는 제공 파일부터 대조했다 | 포털 원본과 내려받은 날짜 |
| 주소 → 법정동 판정(T-ADMIN) | 타당성만 확인 | 판정 규칙 명세 |
| 무장애 음식점 좌표계 | 원천 선언 없음 | 제공 기관 명세 |
| 축제 기간·장소 | 공식 원천 없음 | TourAPI 행사 상세(detailIntro) 또는 군산시 공고 |

## 7. 개인정보

- 식품접객업 원천의 대표자명(PRSDNT_NM)과 전화번호(TELNO)는 대조에도 증거 CSV에도 넣지 않았다.
- 두 열은 군산 원천(`data/raw/foodservice/foodservice_gunsan_raw.csv`, 18,404행)에 있지만 값이 있는 행이 0이다.
  - TELNO는 군산 필터 파일(18,402행)에서도 빈 값 아닌 행이 0이다.
  - 값은 출력하지 않고 빈 값이 아닌 행 수만 셌다.
- 압축 전 검사(`scripts/build_dist.py`)는 감사 폴더에서 사용자 경로·전자우편·키·대표자명 키=값 형태를 찾는다. 찾은 것은 0이다(`checks/dist_verification.json`). 그래프에도 식품접객업 전화 진술은 없다.
- 발췌 CSV의 원천 값은 이름·주소·코드처럼 공개 데이터 필드만 담는다.
