# 구조 검증: JDT 장소 데이터 XML·DTD·XSD

**단계**: S3-A (강의 산출물 P7 XML·HTML·JSON-LD 중 XML 부분)  
**작성일**: 2026-11-04  
**입력**: 공식 데이터 계약 `data/contract/`(계약 v1.0.1). `scripts/contract/contract_data.py` 로더로만 읽는다  
**보고서**: [S3-A 보고서](data_audit/s3a_xml_report_2026-11-04.md)

---

## 1. 파일과 실행

| 구분 | 파일 | 내용 |
|---|---|---|
| 스키마 | `data/xml/schema/jdt_places.dtd` | DTD. 요소 구조·순서·반복, 필수 속성, 열거형, ID·IDREF |
| 스키마 | `data/xml/schema/jdt_places.xsd` | XSD. 자료형·패턴·범위·날짜, key·keyref |
| 인스턴스 | `data/xml/jdt_places_sample.xml` | 표본. 학습·발표용 장소 16곳과 고른 이유 |
| 인스턴스 | `data/xml/jdt_places_full.xml` | 전체. 장소 6,481곳 |
| 기록 | `data/xml/manifest.json` | 입력 계약 매니페스트 해시, 스키마·출력 해시 |
| 변환 | `data/xml/export/places.csv`, `place_source_links.csv` | XML에서 만든 CSV. 계약 파일과 바이트가 같다 |
| 변환 | `data/xml/export/places.html`, `places_sample.html` | XML에서 만든 검색·상세 확인 화면(수업 시연·검증용) |
| 코드 | `scripts/xml/jdt_xml.py` | 네임스페이스, 안전한 파서, DTD·XSD 검증, 되읽기, 의미 검사 |
| 코드 | `scripts/xml/build_xml.py` | 계약 → XML 직렬화 |
| 코드 | `scripts/xml/transform_xml.py` | XML → CSV·HTML |
| 시험 | `scripts/xml/check_xml.py` | 정상·오류 사례 검사 X01~X20 |

```powershell
python -I -X utf8 scripts/xml/build_xml.py       # XML 2개와 manifest.json
python -I -X utf8 scripts/xml/transform_xml.py   # CSV 2개와 HTML 2개
python -I -X utf8 scripts/xml/check_xml.py       # 검사 X01~X20 → logs/s3a_xml/
```

DTD·XSD 검증에는 `lxml`(libxml2)을 쓴다. 표준 라이브러리는 DTD·XSD 검증을 하지 않는다. 버전은 `requirements.txt`에 고정했다.

---

## 2. XML 데이터 모델

### 2.1 개체와 대응

| 개체 | XML 요소 | 공식 계약 표 | 향후 RDF 클래스 |
|---|---|---|---|
| 원천 | `source` | `jdt_contract.SOURCES` | (데이터셋 설명) |
| 원천 레코드 | `sourceRecord` | `source_records.csv`, `source_records_out_of_scope.csv` | `jdt:SourceRecord` |
| 장소 | `place` | `places.csv` | `jdt:Place` |
| 장소–원천 연결 | `place/sourceLinks/sourceLink` | `place_source_links.csv` | `jdt:hasSourceRecord` |
| 조건 판정 | `place/conditions/assertion` | `condition_assertions.csv` | `jdt:ConditionAssertion` |
| 원천별 관측 | `assertion/observation` | `condition_observations.csv` | `prov:wasDerivedFrom`의 근거 |
| 조건 정의·기본 판정 | `conditionCatalog/condition` | `CONDITION_APPLICABILITY`, `NO_OBSERVATION_REASON` | (조건 개념) |
| 공간 관계 | `spatialRelation` | `spatial_relations.csv` | `jdt:SpatialRelation` |
| 매칭 평가 이력 | `matchEvaluation` | `match_evaluations.csv` | (평가 이력) |
| 동일성 후보 | `matchCandidate` | `match_candidates.csv` | `jdt:MatchCandidate` |

### 2.2 문서 구조

```
jdtData (contractVersion, scope, contractManifestSha256)
├─ sources/source*                     원천 5종: 데이터셋 ID, 정제 파일, ID 형식, 역할
├─ sampleSelection/selected*           표본에만: 고른 장소와 이유
├─ conditionCatalog/condition*         조건 31개: 적용 대상 유형, 관측이 없을 때의 기본 판정, 제외 이유
├─ sourceRecords/sourceRecord*         원천 레코드(범위 밖 레코드도 lifecycle로 구분해 포함)
├─ places/place*                       장소
│   ├─ name, category, address?, region?, location?
│   ├─ sourceLinks/sourceLink+         연결(record가 원천 레코드를 가리킴)
│   └─ conditions/assertion+           관측이 있는 판정
│       └─ observation+                원천별 관측(원문은 요소 내용)
├─ spatialRelations/spatialRelation*   공간 관계(공통 값은 상위 요소에 한 번)
├─ matchEvaluations/matchEvaluation*   평가 이력
└─ matchCandidates/matchCandidate*     동일성 후보(scores, legacy)
```

### 2.3 요소와 속성의 구분

| 원칙 | 적용 |
|---|---|
| 사람이 읽는 문장·이름·원문은 요소 내용 | `name`, `address`, `category`(한글 라벨), `observation`(원천 원문), `exclusion`, `note`, `excluded` |
| 식별자·코드·열거형·수치는 속성 | `id`, `record`, `status`, `reason`, `lat`, `lng`, `distanceM`, `rank` |
| 여러 번 나오거나 하위 구조가 있는 것은 요소 | `sourceLink`, `assertion`, `observation` |
| 묶음으로 의미가 있는 수치는 빈 요소의 속성 묶음 | `location(lat, lng, crs)`, `region(code, level)`, `scores` |
| 값이 없으면 선택 요소·속성을 쓰지 않는다 | 좌표 없는 9곳은 `location`이 없다. 빈 문자열 속성을 만들지 않는다 |

### 2.4 1:N 관계

| 관계 | 표현 | 이유 |
|---|---|---|
| 장소 1 : 연결 N | 장소 안에 중첩 | 연결은 장소에 속한다. 장소를 읽으면 원천이 함께 보인다 |
| 연결 N : 원천 레코드 1 | `sourceLink@record` 참조 | 원천 레코드는 장소와 다른 개체다. 범위 밖 레코드처럼 장소 없이도 있다 |
| 장소 1 : 판정 N : 관측 N | 두 단계 중첩 | 판정의 근거가 그 판정 바로 아래 있다 |
| 장소 N : 장소 N(공간 관계) | 최상위 목록 + `subject`·`object` 참조 | 관계는 어느 한쪽 장소에 속하지 않는다 |
| 원천 레코드 N : N(후보) | 최상위 목록 + `left`·`right` 참조 | 후보는 확정되지 않은 관계라 장소 안에 넣지 않는다 |

원천 레코드와 장소를 다른 요소로 둔 것이 핵심이다. 동일성 후보는 장소를 합치지 않고 두 원천 레코드를 가리키기만 한다.

### 2.5 식별자와 참조

식별자 값은 공식 계약 값 그대로다(`P-tourapi-2605528`, `tourapi:2605528`, 16진수 16자리). 그래서 두 스키마의 방식이 다르다.

| | DTD | XSD |
|---|---|---|
| 장소·원천 레코드 ID | `ID` 형(문서 안 고유) | `key`(값 패턴까지 검사) |
| 연결·관측·관계·후보의 참조 | `IDREF`(대상 존재만, 종류는 모름) | `keyref`(어느 key를 가리키는지 지정) |
| 관측·관계·후보·평가 ID(16진수) | `CDATA`. 숫자로 시작할 수 있어 XML 이름 규칙상 `ID` 형을 쓸 수 없다 | `key`로 고유성 검사 |
| 원천 레코드 키(`tourapi:2605528`) | `ID` 형 가능(DTD 이름은 콜론 허용) | `xs:ID`는 콜론을 허용하지 않아 문자열 패턴 + `key` |

### 2.6 네임스페이스

- 기본 네임스페이스 `urn:jdt:place-data:1.0` 하나를 쓰고 요소에 접두어를 붙이지 않는다. 속성은 네임스페이스가 없다.
- 접두어가 없어야 같은 인스턴스를 DTD(네임스페이스를 모름)와 XSD(네임스페이스로 검사) 양쪽으로 검증할 수 있다. DTD는 `xmlns`를 `#FIXED` 속성으로 선언한다.
- URL이 아닌 URN을 써서 네임스페이스가 네트워크 주소로 오해되거나 내려받히지 않게 했다. 끝의 `1.0`은 스키마 판이다. 구조가 호환되지 않게 바뀌면 판을 올린다.
- 루트의 `xsi:schemaLocation`은 편집기용 안내다. 검증 코드는 이 값을 따라가지 않고 저장소의 XSD 파일을 직접 읽는다.
- RDF로 넘어갈 때 장소 IRI는 `place@iri`(`{BASE}/place/...`)를 쓴다. XML 네임스페이스와 RDF 어휘 네임스페이스는 다른 것이다.

### 2.7 같은 정보를 되풀이하지 않는 표현

| 규칙 | 줄어든 크기 | 되살리는 방법 |
|---|---|---|
| 관측이 없는 판정 181,053건(모두 `NOT_COLLECTED`)을 `conditionCatalog`의 기본 판정으로만 표현 | 약 26.5MB | 장소 유형마다 적용 조건 중 명시 판정이 없는 것은 기본 판정 |
| 공간 관계 8,499건이 모두 같은 값(종류·상태·반경·거리 계산 방식·출처·생성기·근거 문장 틀) | 약 3.5MB | `spatialRelations` 속성을 관계마다 펼치고 근거 문장의 `{rank}`를 순위로 바꾼다 |
| 데이터셋 ID·정제 파일은 원천마다 하나 | 약 0.5MB | `sources`에서 찾는다 |
| `naturalId`·`cleanRowId`는 `sourceId`와 다를 때만 | 작음 | 없으면 `sourceId` |
| 장소의 원천 수·경로 가능 여부·좌표계 빈 값 | 작음 | 연결 수, `location` 유무 |

- 생략했다고 정보가 없어진 것이 아니다. 되읽기(`jdt_xml.read_tables`·`expand_assertions`)가 계약 표와 같은 행을 정확히 되살리고, 검사 X07~X09가 195,631개 판정을 포함한 모든 행을 계약과 대조한다.
- 직렬화기는 규칙에 맞지 않는 입력(기본 판정과 다른 무관측 판정, 공통 값과 다른 공간 관계)을 만나면 생략하지 않고 멈춘다.
- 계약이 기본 판정을 두지 않은 조합(음식점의 반려동물 조건)은 기본 판정 속성을 쓰지 않는다. 그 유형의 장소는 명시 판정이 반드시 있어야 하고, 없으면 의미 검사가 막는다.

### 2.8 크기와 메모리

| 항목 | 값 |
|---|---|
| 전체 XML | 12,843,264바이트, 요소 109,978개(되풀이를 줄이지 않았으면 약 43MB) |
| 표본 XML | 101,592바이트 |
| 직렬화 | 장소·레코드·관계를 하나씩 만들어 바로 쓰는 스트리밍(lxml `xmlfile`). 계약 표 적재를 포함한 최대 작업 메모리 약 222MB, 1.5초 |
| 전체 XML 파싱 + DTD + XSD 검증 | 최대 작업 메모리 약 181MB, 0.7초 |

---

## 3. 표본 XML

학습·발표용으로 기준마다 장소 ID 순으로 처음 맞는 장소를 고른다. 같은 입력이면 같은 장소가 뽑힌다. 고른 이유는 `sampleSelection`에 있다.

| 기준 |
|---|
| 무장애·반려동물 원천이 같은 contentid로 함께 연결된 TourAPI 장소 |
| 반려동물 동반 MET·일부 구역, 전 구역 |
| 반려동물 조회 결과 정보 없음(NO_INFORMATION, 동반 불가 아님) |
| 매칭을 평가하지 않은 신규 TourAPI 음식점 |
| Foodservice 반려동물 값 의미 미검증(INDETERMINATE) |
| 좌표가 없어 근접 주차 판정을 못 한 장소 |
| 이름에 &·괄호가 든 장소 |
| 동일성 후보(EXACT_MATCH, AMBIGUOUS)의 양쪽 장소. 병합하지 않은 두 장소 |
| 근접 공영주차장 후보 3곳이 있는 장소와 그 주차장 3곳 |

표본은 닫혀 있다. 고른 장소의 연결·관측·판정을 빠짐없이 담고, 공간 관계와 후보는 양 끝이 표본 안에 있는 것만 담는다. 범위 밖 원천 레코드 2건은 예시로 항상 넣는다.

---

## 4. 검증 범위와 한계

### 4.1 층별 역할

| 제약 | DTD | XSD | Python 의미 검사 |
|---|---|---|---|
| 요소 구조·순서·반복, 필수 요소 | O | O | |
| 필수 속성, 열거형(상태·사유·관계 종류 등) | O | O | |
| 장소·원천 레코드 ID 고유성, 참조 대상 존재 | O | O | |
| 16진수 ID 고유성, 참조할 키 종류 지정 | | O | |
| 식별자 패턴(원천별 ID 형식) | | O | |
| 위도 33~39·경도 124~132, 거리 0~300, 순위 1~3 | | O | |
| 날짜(`recordedOn`)·검토 시각 형식 | | O | |
| 한 장소에 같은 조건 판정 하나 | | O | |
| 참조 대상의 종류(공간 관계 대상은 주차장) | | | O |
| 장소 유형 = 기준 레코드 원천, 장소 ID·IRI 규칙 | | | O |
| 판정 = 관측을 계약 규칙으로 다시 판정한 결과, 미확인 조건 승격 금지 | | | O |
| 적용 대상 조건만 판정, 관측이 필수인 조합의 판정 존재 | | | O |
| 후보의 승인 근거, 후보 두 레코드의 병합 금지 | | | O |
| 범위 밖 레코드 연결 금지, 원천 레코드마다 연결 하나 | | | O |
| 건수 속성 = 실제 요소 수 | | | O |
| 공식 계약 산출물과 값·집합 일치(195,631 판정 포함) | | | O |

### 4.2 오류 사례 시험

`check_xml.py`가 표본을 일부러 망가뜨린 26가지 사례를 세 층에 모두 넣고, 막혀야 할 층이 막고 통과해야 할 층(그 층으로 표현할 수 없는 제약)이 통과하는지 확인한다. 결과는 `logs/s3a_xml/negative_cases.csv`.

| 사례 | DTD | XSD | 의미 |
|---|---|---|---|
| 필수 속성 누락, 요소 순서 위반, 선언되지 않은 요소, 상태 열거형 위반, 장소 ID 중복, 없는 원천 레코드 참조, 필수 요소 누락 | 차단 | 차단 | 일부 차단 |
| 위도·경도 범위 밖, 날짜 형식, 장소 ID 패턴, 공간 관계 ID 중복, 없는 평가 이력 참조, 거리 300m 초과, 순위 4, 검토 시각 형식, 같은 조건 판정 두 번 | 통과 | 차단 | 차단 |
| 건수 불일치, 대상이 주차장이 아닌 공간 관계, 장소 유형과 기준 레코드 불일치, 승인 없는 SAME, 좌표계 미확인 근접 주차의 MET, 무장애 원문의 MET, 범위 밖 레코드 연결, 계약과 다른 값, 필수 관측 판정 삭제 | 통과 | 통과 | 차단 |

DTD만으로는 범위·날짜·패턴·16진수 키를 막지 못하고, XSD로도 의미 규칙과 계약 대조는 막지 못한다. 그래서 세 층을 모두 돌린다.

---

## 5. 보안

| 위협 | 처리 | 시험(X14) |
|---|---|---|
| 외부 엔터티로 파일 읽기(XXE) | 엔터티 치환 끔, 엔터티 참조가 있는 문서 거부 | 시험 파일 내용이 치환되지 않고 거부 |
| 엔터티 폭탄 | 내부 DTD 부분집합이 있는 문서 거부 | 거부 |
| 네트워크 외부 DTD·매개변수 엔터티 | 네트워크 끔, DTD 자동 로드 끔, 우리 DTD가 아닌 DOCTYPE 거부 | 로컬 시험 서버 접속 0회(보호를 끈 대조군은 접속) |
| 스키마를 따라 원격 파일 로드 | 검증 코드는 저장소의 DTD·XSD만 직접 읽는다 | `xsi:schemaLocation`을 따르지 않음 |
| HTML 주입 | 모든 값을 HTML 이스케이프, 외부 자원 없음 | 스크립트 태그를 넣은 이름이 문자로만 표시 |

---

## 6. XML → CSV·HTML 변환

| 출력 | 입력 | 일치 확인 |
|---|---|---|
| `places.csv` | 전체 XML | 계약 `places.csv`와 바이트 단위로 같음 |
| `place_source_links.csv` | 전체 XML | 계약 `place_source_links.csv`와 바이트 단위로 같음 |
| `places.html` | 전체 XML | 행 6,481개의 장소 ID·순서·이름·원천 수가 XML과 같음 |
| `places_sample.html` | 표본 XML | 같은 화면 |

- HTML은 수업 시연·검증용이다. 여행 추천 화면이 아니며 UI 프레임워크를 쓰지 않는다. 검색 상자와 유형 필터만 있다.
- 한글, &·꺾쇠·따옴표, 빈 값은 XML 이스케이프 → 되읽기 → CSV·HTML 이스케이프 → 되읽기를 거쳐도 원래 문자열과 같다(X11·X12).

---

## 7. 향후 확장

| 다음 단계 | XML에서 이어지는 것 |
|---|---|
| JSON-LD | 같은 되읽기 결과(`read_tables`)를 쓰면 계약 표와 같은 값으로 시작한다 |
| 온톨로지 | 요소 ↔ 클래스 대응(2.1절), 조건 상태 열거형, 관측과 판정의 구분 |
| RDF 지식그래프 | `place@iri`, `sourceLink`(hasSourceRecord), `observation`(wasDerivedFrom), 후보는 장소를 합치지 않는 별도 노드 |

이번 단계에서는 JSON-LD·RDF·SPARQL·UI·추천을 만들지 않았다.
