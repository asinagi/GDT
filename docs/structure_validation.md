# 구조 검증: JDT 장소 데이터 XML·DTD·XSD·JSON-LD

**단계**: S3-A XML(1~6절), S3-B JSON-LD(7~8절). 강의 산출물 P7 XML·HTML·JSON-LD  
**작성일**: 2026-11-04(S3-A), 2026-11-05(S3-B 추가)  
**입력**: 공식 데이터 계약 `data/contract/`(계약 v1.0.1). `scripts/contract/contract_data.py` 로더로만 읽는다  
**보고서**: [S3-A 보고서](data_audit/s3a_xml_report_2026-11-04.md), [S3-B 보고서](data_audit/s3b_jsonld_report_2026-11-04.md)

이 문서의 예시는 모두 `data/entities-draft.json`·`data/xml/jdt_places_sample.xml`에 실제로 있는 공공데이터 장소다. 강의 실습의 가상 관광지와 섞지 않는다. 강의 PDF 원문은 저장소에 넣지 않는다.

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

## 7. JSON-LD (S3-B)

### 7.1 파일과 실행

| 구분 | 파일 | 내용 |
|---|---|---|
| context | `data/jsonld/jdt_context.jsonld` | 공통 `@context` 원본 하나(손으로 관리). 접두어 6개, 클래스 8개, 속성 용어 58개 |
| 인스턴스 | `data/entities-draft.json` | 초안(강의 실습). 장소 16곳(S3-A 표본과 같은 장소), 들여쓰기 |
| 인스턴스 | `data/entities.json` | 전체. 장소 6,481곳, 노드 한 줄에 하나, 17,282,116바이트 |
| 기록 | `data/jsonld/manifest.json` | 계약 버전, 입력·context·출력 해시, 노드·연결·기대 트리플 수, 명시·계산 가능·제외 범위 |
| 코드 | `scripts/jsonld/jdt_jsonld.py` | 상대 IRI, 로컬 context 문서 로더, 네트워크 차단, RDF 해석(`to_graph`) |
| 코드 | `scripts/jsonld/build_jsonld.py` | 계약 → JSON-LD. 변환 전에 계약과 S3-A XML이 같은지 확인한다 |
| 시험 | `scripts/jsonld/check_jsonld.py` | 검사 J01~J23, 망가뜨린 문서·context 31가지 |

```powershell
python -I -X utf8 scripts/jsonld/build_jsonld.py   # 초안·전체 JSON-LD와 manifest.json
python -I -X utf8 scripts/jsonld/check_jsonld.py   # 검사 J01~J23 → logs/s3b_jsonld/
```

RDF 해석에는 `rdflib`(7.6.0, `requirements.txt`에 고정)를 쓴다. 해석 중에는 네트워크를 막는다.

### 7.2 JSON과 JSON-LD: 금강호 관광지

계약의 `places.csv` 한 행과 `place_source_links.csv` 세 행을 그냥 JSON으로 옮기면 이렇다.

```json
{
  "place_id": "P-tourapi-1624685",
  "name": "금강호 관광지",
  "k5_skos_concept_id": "JDT:tourist_attraction",
  "area_code": "5213037021",
  "lat": "36.018882",
  "routable": "Y",
  "source_record_keys": ["tourapi:1624685", "accessibility:1624685", "pettour:1624685"]
}
```

키는 이 파일 안에서만 뜻이 있는 문자열이다. `"JDT:tourist_attraction"`이 분류인지, `"tourapi:1624685"`가 다른 곳에 있는 무엇을 가리키는지 기계는 알 수 없다. 같은 장소를 `data/entities-draft.json`에서는 이렇게 쓴다(조건 판정 30개는 줄였다).

```json
{
  "@id": "place/tourapi/1624685",
  "@type": "Place",
  "identifier": "P-tourapi-1624685",
  "name": "금강호 관광지",
  "category": "concept/tourist_attraction",
  "inAdminArea": "admin/5213037021",
  "latitude": "36.018882",
  "routable": true,
  "anchorSourceRecord": "source/tourapi/1624685",
  "hasSourceRecord": ["source/accessibility/1624685", "source/pettour/1624685", "source/tourapi/1624685"],
  "wasDerivedFrom": ["source/tourapi/1624685"],
  "hasCondition": [{"@id": "place/tourapi/1624685/condition/PET_ACCOMPANY", "@type": "ConditionAssertion",
                    "conditionStatus": "NO_INFORMATION", "reasonCode": "PET_NO_DATA",
                    "wasDerivedFrom": ["source/pettour/1624685"], "...": "..."}]
}
```

JSON 도구로 그대로 읽을 수 있는 JSON이면서, `@context`(`jsonld/jdt_context.jsonld`)를 따라 읽으면 트리플이 된다. `{BASE}`는 배포 도메인이 정해지면 들어갈 자리다(7.9절).

```
<{BASE}/place/tourapi/1624685> rdf:type jdt:Place .
<{BASE}/place/tourapi/1624685> schema:name "금강호 관광지"@ko .
<{BASE}/place/tourapi/1624685> schema:latitude "36.018882"^^xsd:decimal .
<{BASE}/place/tourapi/1624685> jdt:routable "true"^^xsd:boolean .
<{BASE}/place/tourapi/1624685> jdt:category <{BASE}/concept/tourist_attraction> .
<{BASE}/place/tourapi/1624685> jdt:hasSourceRecord <{BASE}/source/accessibility/1624685> .
<{BASE}/place/tourapi/1624685/condition/PET_ACCOMPANY> prov:wasDerivedFrom <{BASE}/source/pettour/1624685> .
```

| | JSON | JSON-LD |
|---|---|---|
| 키 | 파일 안에서만 뜻이 있는 이름 | context가 전역 IRI로 바꾼다(`name` → `https://schema.org/name`) |
| 사물 | 행. 다른 파일과 이을 열쇠가 문자열 | `@id`로 전역 식별자를 가진 노드 |
| 종류 | 없음(파일 이름으로 짐작) | `@type` → `rdf:type` |
| 값 | 모두 문자열·숫자 | IRI, 십진수·정수·참거짓, 한국어 태그 문자열을 구분 |
| 참조 | `"tourapi:1624685"` 같은 문자열 | 다른 노드를 가리키는 IRI. 그래프로 이어진다 |
| 합치기 | 열 이름을 맞추는 별도 작업 | 같은 IRI는 같은 자원이라 그래프가 그대로 합쳐진다 |

### 7.3 `@context`·`@id`·`@type`의 역할

| 키워드 | 하는 일 | 실제 예 |
|---|---|---|
| `@context` | 키(용어)를 IRI로, 값을 IRI·형식 리터럴·언어 태그 문자열로 해석하는 규칙. 문서는 공통 원본을 가리키기만 한다 | `name` → `schema:name`(값에 `@ko`), `category` → `jdt:category`(값은 IRI), `latitude` → `schema:latitude`(값은 `xsd:decimal`) |
| `@id` | 노드의 전역 식별자. 같은 `@id`는 같은 자원이다 | `place/tourapi/1624685` → `{BASE}/place/tourapi/1624685` |
| `@type` | 노드의 클래스. RDF에서 `rdf:type` 트리플이 된다 | `Place` → `jdt:Place`, `Concept` → `skos:Concept` |

### 7.4 리터럴과 IRI

| 값 | JSON-LD | RDF 해석 |
|---|---|---|
| 장소 이름 | `"name": "금강호 관광지"` | 언어 태그 리터럴 `"금강호 관광지"@ko` |
| 위도 | `"latitude": "36.018882"` | `"36.018882"^^xsd:decimal` |
| 경로 계산 가능 | `"routable": true` | `"true"^^xsd:boolean` |
| 근접 순위 | `"rank": 1` | `"1"^^xsd:integer` |
| 원천 ID | `"sourceId": "1624685"` | 문자열 `"1624685"`(숫자로 바꾸지 않는다) |
| 분류 개념 | `"category": "concept/tourist_attraction"` | IRI `<{BASE}/concept/tourist_attraction>` |
| 분류 코드 | `"notation": "JDT:tourist_attraction"` | 문자열 `"JDT:tourist_attraction"` |
| 원천 레코드 키 | `"identifier": "tourapi:1624685"` | 문자열 `"tourapi:1624685"` |
| 원천 레코드 | `"anchorSourceRecord": "source/tourapi/1624685"` | IRI `<{BASE}/source/tourapi/1624685>` |

- IRI 자리에 `JDT:food`를 쓰면 처리기는 `JDT`를 IRI 체계(scheme)로 읽어 `<JDT:food>`라는 엉뚱한 절대 IRI를 만든다. `tourapi:1624685`도 같다. 개념 코드·원천 레코드 키는 문자열로만 쓰고, 가리킬 때는 `concept/…`·`source/…`를 쓴다(음성 시험 N13).
- 십진수는 문자열로 쓰고 context가 `xsd:decimal`을 붙인다. JSON 숫자로 쓰면 처리기가 배정밀도 실수로 바꿀 수 있어 소수 6자리 어휘형이 보장되지 않는다(N15).
- context에 없는 키는 오류 없이 버려진다(rdflib 7.6.0에서 확인). 키 오타는 RDF에서 조용히 사라지므로 검사 J02가 문서의 모든 키를 context와 대조한다(N16).
- 처리기는 IRI여야 할 값을 `{"@value": …}`로 쓰거나 context에서 `"@type": "@id"`가 빠지면 문자열 리터럴로 만든다. 검사 J07이 IRI 자리·리터럴 자리를 술어마다 나눠 본다(N05·N14).

### 7.5 장소–원천 연결의 트리플과 세 가지 관계

금강호 관광지는 TourAPI·무장애·반려동물 원천 레코드 세 개가 같은 contentid로 이어진 한 장소다.

```
<{BASE}/place/tourapi/1624685> jdt:anchorSourceRecord <{BASE}/source/tourapi/1624685> .
<{BASE}/place/tourapi/1624685> jdt:hasSourceRecord <{BASE}/source/tourapi/1624685> .
<{BASE}/place/tourapi/1624685> jdt:hasSourceRecord <{BASE}/source/accessibility/1624685> .
<{BASE}/place/tourapi/1624685> jdt:hasSourceRecord <{BASE}/source/pettour/1624685> .
<{BASE}/place/tourapi/1624685> prov:wasDerivedFrom <{BASE}/source/tourapi/1624685> .
<{BASE}/source/accessibility/1624685> rdf:type jdt:SourceRecord .
<{BASE}/source/accessibility/1624685> dcterms:identifier "accessibility:1624685" .
```

장소 IRI(`place/…`)와 원천 레코드 IRI(`source/…`)는 다른 자원이다. 연결의 근거(`ANCHOR`·`SHARED_CONTENT_ID`)·결정(`ID_RULE`)·상태(`ACTIVE`)·근거 문구는 트리플로 따로 두지 않았다. `anchorSourceRecord`와 같으면 `ANCHOR`, 아니면 `SHARED_CONTENT_ID`로 계산되며, 검사 J06이 계산 결과를 계약 6열과 대조한다(7.8절).

| 관계 | JSON-LD | 뜻 | 수 |
|---|---|---|---|
| 같은 장소의 여러 원천 | 장소의 `hasSourceRecord` | ID 규칙으로 확정된 연결. 장소는 하나 | 6,667(기준 6,481 + 같은 contentid 186) |
| 공간 근접 | `SpatialRelation` 노드. `relationSubject` → 장소, `relationObject` → 주차장 장소, `relationStatus` CANDIDATE | 300m 안 공영주차장 후보. 동일성·소유 관계가 아니다 | 8,499 |
| 동일성 후보 | `MatchCandidate` 노드. `candidateLeft`·`candidateRight` → 원천 레코드, `identityDecision` UNDECIDED | 확정 아님. 장소를 합치지 않고 `owl:sameAs`를 쓰지 않는다 | 47 |

예: 동국사(군산)(`P-tourapi-129509`)는 근접 주차장 후보 3곳(삼학동 1·월명동 2·월명동 11)과 공간 관계로 이어지지만 같은 장소가 아니다. 해송(`P-tourapi-2569129`)과 해송(`P-foodservice-2008001002180707`)은 이름이 같고 2.1m 떨어진 동일성 후보지만 두 장소로 남는다.

### 7.6 XML 네임스페이스와 JSON-LD context

| | XML 네임스페이스(S3-A) | JSON-LD context(S3-B) |
|---|---|---|
| 값 | `urn:jdt:place-data:1.0` | `data/jsonld/jdt_context.jsonld`, 어휘 `jdt:` = `urn:jdt:vocab#` |
| 이름 붙이는 대상 | XML 요소 이름(문서 형식) | RDF 클래스·속성(의미 어휘)과 값의 해석(IRI·형식·언어) |
| 개체 식별자 | 없다. `ID`·`IDREF`는 문서 안에서만 유효 | `@id`가 전역 IRI(BASE 아래 상대 참조) |
| 바꾸는 곳 | 문서·DTD·XSD | context 한 곳(데이터 문서는 그대로) |
| 검증 | DTD·XSD가 구조를 검증 | JSON 문법 + RDF로 해석한 뒤 그래프를 검사 |

두 값 모두 네트워크 주소로 오해되지 않도록 URN이지만 문자열도 역할도 다르다. 검사는 RDF 어휘에 XML 네임스페이스가 쓰이면 막는다(N08).

### 7.7 JSON-LD 검증과 XSD 검증의 목적

| | XSD(S3-A) | JSON-LD 검사(S3-B) |
|---|---|---|
| 묻는 것 | 문서가 정해진 구조·형식에 맞는가 | 문서가 뜻하는 트리플이 의도한 그래프와 같은가 |
| 틀렸을 때 | 검증 오류로 멈춘다 | 처리기는 거의 멈추지 않는다. 모르는 키는 버리고, IRI 자리의 잘못된 값은 리터럴이나 엉뚱한 IRI가 된다 |
| 수단 | 스키마 하나 | JSON 단계(문법·키·값 형식) + RDF 단계(rdflib 해석 뒤 클래스별 모양·범위·계약 대조) |
| 범위·형식 | `xs:decimal`·범위·패턴 | 형식 리터럴(`xsd:decimal` 등)과 `ill_typed`, 좌표·거리 범위 |
| 계약 대조 | Python 의미 검사 | Python 검사(계약 표·계약 규칙이 기대값) |
| 다음 단계 | — | 클래스별 모양 검사(J14)를 P9에서 SHACL 형상으로 옮길 수 있다 |

JSON-LD에는 XSD 같은 표준 스키마 검증이 없다. "해석이 성공했다"는 것만으로는 아무것도 보장되지 않아서, 해석 결과의 트리플 수가 계약에서 센 기대값(438,477)과 같은지, 핵심 트리플이 실제로 있는지까지 본다.

### 7.8 표현 범위: 명시 진술, 계약 규칙으로 계산, 제외

| 범위 | 대상 | 건수 | RDF |
|---|---|---|---|
| 명시 진술 | 장소, 원천 레코드, 행정구역, 분류 개념, 관측이 있는 조건 판정, 공간 관계(후보), 동일성 후보(미결정) | 6,481·6,667·78·12·14,578·8,499·47 | 트리플 438,477 |
| 계약 규칙으로 계산 | 관측 없는 조건 판정(NOT_COLLECTED) | 181,053 | 트리플 없음 |
| 계약 규칙으로 계산 | 연결 근거·결정·상태·근거 문구, 장소의 파생 열(기준 원천, 원천 수, 분류 이름, 행정구역 수준, 계약 IRI) | 6,667 연결 등 | 트리플 없음 |
| 제외 | 관측의 원천 필드·원문, 매칭 평가 이력, 후보의 평가 ID·구형 열, 감사·호환 표 | | 없음 |

금강호 관광지에 적용되는 조건은 31개다. 무장애 28·반려동물·근접 주차 30개는 관측이 있어 명시 판정이고, 운영시간은 관측이 없어 RDF에 진술이 없다. 계약 규칙(`NO_OBSERVATION_REASON`)으로 계산하면 `NOT_COLLECTED`·`HOURS_NO_SOURCE_FIELD`가 된다. **트리플이 없다는 것은 "NOT_COLLECTED라고 진술했다"와 같지 않다.** SPARQL로 이 판정이 필요하면 P9에서 규칙을 적용해 트리플을 만들거나(약 145만 개 추가) 규칙으로 계산해야 한다. 판정을 모두 노드로 펼친 JSON-LD는 70MB를 넘어 이번에 만들지 않았다(보고서 8절).

### 7.9 BASE와 IRI

- 계약 IRI `{BASE}/place/tourapi/1624685`에서 `{BASE}/`를 떼 문서에는 `place/tourapi/1624685`만 쓴다. BASE 값은 정하지 않았다(배포 도메인 미정, 계약 3.5절).
- RDF로 읽을 때 처리 기준 IRI로 `BASE + "/"`를 준다(`jdt_jsonld.to_graph(path, base)`). 검사는 예약 도메인 두 개(`https://jdt-base-a.example/`, `https://jdt-base-b.example/nested/root/`)로 읽어 기준만 다르고 그래프가 같음을 확인한다. 이 둘은 시험값이고 BASE가 아니며 어떤 산출물에도 들어가지 않는다.
- 기준 없이 읽으면 파일 위치가 기준이 되어 `file:///D:/JDT/place/…`처럼 실행 위치마다 IRI가 달라진다(N23). 기준 끝에 `/`가 없으면 마지막 경로 조각이 버려진다(RFC 3986). `to_graph()`는 둘 다 거부한다(N24).
- 문서는 context를 상대 참조로 가리킨다. 검사·해석은 이 참조를 로컬 파일 내용으로 바꿔 넣고 네트워크를 막는다. 다른 참조·원격 URL·문서 안 context는 거부하고, 정책을 건너뛰어도 네트워크 차단이 원격 내려받기를 막는다(N01~N04, N30).
- 분류 개념 IRI의 `concept_name`은 `k5_skos_concept_id`에서 `JDT:`를 뗀 이름이다(`JDT:food` → `concept/food`). UI 설계 문서의 S5 행(`{BASE}/concept/{name}`)과 같은 해석이며 P8에서 확정한다.

### 7.10 초안 16곳과 고른 이유

`data/entities-draft.json`은 S3-A 표본(`data/xml/jdt_places_sample.xml`의 `sampleSelection`)과 같은 장소를 같은 규칙으로 담는다. 고른 장소의 연결·판정을 빠짐없이 담고, 공간 관계·동일성 후보는 양 끝이 초안 안에 있는 것만 담는다. 범위 밖 원천 레코드 2건은 JSON-LD에 넣지 않는다(7.8절 제외).

| 장소 ID | 이름 | 분류 | 고른 이유 |
|---|---|---|---|
| `P-foodservice-1973001002173391` | 충남옥 | 음식점 | 좌표가 없어 근접 주차 판정이 NOT_COLLECTED(PARKING_NOT_ROUTABLE). 위도·경도 진술이 없고 `routable` false |
| `P-foodservice-1989001002173857` | 발렌타인 | 음식점 | Foodservice 반려동물 값(PET_OUTIN_YN)의 의미 미검증으로 INDETERMINATE |
| `P-foodservice-1999001002176924` | 씨앤와이컴퍼니(C&Y COMPANY) | 음식점 | 이름에 &와 괄호(JSON 문자열과 RDF 리터럴에서 그대로 유지) |
| `P-foodservice-2008001002180648` | 새만금횟집 | 음식점 | 복수 후보로 모호한 동일성 후보(AMBIGUOUS, UNDECIDED)의 Foodservice 쪽. 병합하지 않은 별도 장소 |
| `P-foodservice-2008001002180707` | 해송 | 음식점 | 동일성 후보 EXACT_MATCH(이름 일치+거리 휴리스틱, UNDECIDED)의 Foodservice 쪽. 병합하지 않은 별도 장소 |
| `P-parking-PARK-0040` | 삼학동 1 | 노외주차장 | 근접 관계 1순위 대상 주차장(운영시간 INDETERMINATE) |
| `P-parking-PARK-0090` | 월명동 11 | 노외주차장 | 근접 관계 3순위 대상 주차장 |
| `P-parking-PARK-0162` | 월명동 2 | 노상주차장 | 근접 관계 2순위 대상 주차장 |
| `P-tourapi-1034132` | [군산 구불길] 구불1길 비단강길 | 레저/스포츠 | 반려동물 조회 결과 정보 없음(PET_NO_DATA). 동반 불가가 아니라 NO_INFORMATION |
| `P-tourapi-129509` | 동국사(군산) | 관광지 | 300m 안 공영주차장 후보 3곳(좌표계 미확인이라 INDETERMINATE). 공간 관계 3건의 기준 장소 |
| `P-tourapi-1305903` | 등대로 | 음식점 | 범위 복구로 추가돼 매칭을 평가하지 않은(NOT_EVALUATED) TourAPI 음식점 |
| `P-tourapi-1624685` | 금강호 관광지 | 관광지 | 무장애·반려동물 원천이 같은 contentid로 연결된 장소(원천 레코드 3개). 7.2·7.5절 예시 |
| `P-tourapi-2568786` | 새만금횟집 | 음식점 | 모호한 동일성 후보의 TourAPI 쪽 |
| `P-tourapi-2569129` | 해송 | 음식점 | EXACT_MATCH 동일성 후보의 TourAPI 쪽 |
| `P-tourapi-2605528` | 경암동 철길마을 | 관광지 | 반려동물 동반 MET·전 구역(ALL_AREAS) |
| `P-tourapi-2606117` | 금강습지생태공원 | 관광지 | 반려동물 동반 MET·일부 구역(PARTIAL_AREAS). 전 구역 요구를 만족하지 않는다 |

초안에는 노드 228개(장소 16, 원천 레코드 27, 행정구역 8, 분류 개념 5, 조건 판정 166, 공간 관계 3, 활동 1, 동일성 후보 2)가 있고 트리플 2,309개가 된다.

---

## 8. P8·P9 확장 계획

| 단계 | JSON-LD에서 이어지는 것 | P8·P9에서 정할 것 |
|---|---|---|
| P8 온톨로지 | context의 클래스 8개·속성 58개가 어휘 목록이다. 계약에 정의된 것(`KG_CLASSES`·`KG_PROPERTIES`)과 S3-B가 제안한 것을 보고서 2절에 나눠 두었다 | `jdt:` 네임스페이스와 BASE 확정, 정의역·치역과 기수, 상태·사유 코드를 개념 IRI로 올릴지, SKOS 개념 체계(`skos:broader`·ConceptScheme, 개념 14개), 행정구역 이름의 출처 |
| P9 RDF 인스턴스 | `to_graph(data/entities.json, BASE + "/")`가 트리플 438,477개를 만든다. 검사의 클래스별 모양 표가 SHACL 형상의 초안이다 | 관측 없는 판정을 트리플로 펼칠지(약 145만 개, 해석 메모리 약 2.7GB 추정) 규칙으로 계산할지, Turtle 파일 나누기, `kg/links.ttl`에 넣을 관계 |

S3-B에서도 온톨로지 파일·Turtle 인스턴스·SPARQL·UI·추천은 만들지 않았다.
