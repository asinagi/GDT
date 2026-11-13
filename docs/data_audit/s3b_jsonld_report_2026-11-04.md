# S3-B 완료 보고서 — JSON-LD 표현과 연결 데이터 검증

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**작성일**: 2026-11-05(요청 기준일 2026-11-04)  
**작업 브랜치**: `s3b-jsonld` (출발점 `s3a-xml-structure` `7f0319d`)  
**범위**: 공식 데이터 계약(v1.0.1)의 JSON-LD 표현, 공통 `@context`, 안정적인 `@id`·`@type`, 장소·출처·관계·이력, 초안·전체 JSON-LD, JSON-LD → RDF 해석 검증, 계약·XML 대조. 정식 온톨로지 파일, Turtle 인스턴스(`kg/*.ttl`), SPARQL, 추천, UI·API, 외부 API 호출, 신규 매칭, 사람 승인은 하지 않았다.  
**설계 문서**: [구조 검증](../structure_validation.md) 7~8장

---

## 1. 결론

- 공식 계약 `data/contract/`를 `contract_data.py` 로더로만 읽었다. 변환 전에 S3-A XML(전체·표본)이 계약과 같은지 S3-A 의미 검사로 확인했다(문제 0).
- 공통 context 원본 하나(`data/jsonld/jdt_context.jsonld`)와 JSON-LD 2개를 만들었다. 전체 `data/entities.json`은 장소 6,481곳, 초안 `data/entities-draft.json`은 S3-A 표본과 같은 16곳이다.
- 문서에는 계약 IRI에서 `{BASE}/`를 뗀 상대 IRI만 쓴다. 새 BASE를 정하지 않았다. RDF로 읽을 때 `BASE + "/"`를 처리 기준으로 주면 계약 IRI와 같아진다.
- rdflib 7.6.0이 네트워크를 막고 로컬 context로 해석한 결과 전체 438,477트리플, 초안 2,309트리플이다. 계약 표에서 따로 센 기대값과 같고, 시험용 기준 IRI 두 개로 읽은 그래프가 기준만 다르고 같다.
- RDF에서 되살린 장소·원천 레코드·연결·명시 판정·근거 관측·공간 관계·동일성 후보가 계약 표·S3-A XML 되읽기와 모든 값이 같다. 관측 없는 판정 181,053건은 RDF 진술이 아니며, 계약 규칙으로 계산하면 명시 판정 14,578건과 합쳐 195,631건이 계약과 같다.
- 미결정 동일성 후보 47건은 후보 노드로만 있고 `owl:sameAs`는 0개다. 미확인 조건의 MET 승격은 0건, 출처 없는 사실 진술은 0개다.
- 검사 J01~J23이 모두 PASS다. 일부러 망가뜨린 문서·context 31가지를 기대한 검출기가 모두 막았다. S3-A XML·계약·산출물·P4 검사의 회귀는 없다. 새 클론에서도 같다(10장).
- P8을 시작할 수 있다(11장). 원격 푸시는 보류한다(13장).

---

## 2. 모델과 어휘 대응

### 2.1 클래스

| JSON-LD `@type` | RDF 클래스 | 근거 | 노드 수(전체) |
|---|---|---|---|
| `Place` | `jdt:Place` | 계약 `KG_CLASSES` | 6,481 |
| `SourceRecord` | `jdt:SourceRecord` | 계약 | 6,667 |
| `AdminArea` | `jdt:AdminArea` | 계약 | 78 |
| `Concept` | `skos:Concept` | 계약 | 12 |
| `ConditionAssertion` | `jdt:ConditionAssertion` | 계약 | 14,578 |
| `SpatialRelation` | `jdt:SpatialRelation` | 계약 | 8,499 |
| `MatchCandidate` | `jdt:MatchCandidate` | 계약 | 47 |
| `Activity` | `prov:Activity` | S3-B(PROV 표준). 근접 주차장 후보 계산 하나(문서 안 빈 노드) | 1 |

- `schema:Place`는 붙이지 않았다. `jdt:Place`에는 행사(4곳)·여행코스(1곳)처럼 물리적 장소가 아닌 TourAPI 콘텐츠가 있어 schema.org의 Place와 정확히 맞지 않는다.
- 원천 레코드와 장소는 서로 다른 자원이다(`place/…` ↔ `source/…`, 충돌 0).

### 2.2 속성

| 구분 | 용어(JSON-LD 키 → RDF 술어) | 값 |
|---|---|---|
| 계약 정의(10) | `hasSourceRecord` → `jdt:hasSourceRecord`, `wasDerivedFrom` → `prov:wasDerivedFrom`, `inAdminArea` → `jdt:inAdminArea`, `category` → `jdt:category`, `hasCondition` → `jdt:hasCondition`, `candidateLeft`·`candidateRight`, `relationSubject`·`relationObject`, `adminLevel` | IRI(`adminLevel`만 문자열) |
| 표준 재사용(8) | `identifier` → `dcterms:identifier`, `name` → `schema:name`, `address` → `schema:address`, `latitude`·`longitude` → `schema:latitude`·`schema:longitude`, `prefLabel` → `skos:prefLabel`, `notation` → `skos:notation`, `wasGeneratedBy` → `prov:wasGeneratedBy` | 이름·주소·개념 이름 `@ko`, 좌표 `xsd:decimal`, 식별자·코드 문자열 |
| S3-B 제안(40, `jdt:`) | 장소: `anchorSourceRecord`, `placeStatus`, `crsStatus`, `routable` / 원천 레코드: `sourceSystem`, `sourceId`, `sourceNaturalId`, `datasetId`, `lifecycle`, `cleanFile`, `cleanRowId`, `cleanRowSha1` / 판정: `conditionType`, `conditionStatus`, `reasonCode`, `qualifier`, `conflict`, `resolutionRule`, `observationCount`, `observationId` / 관계·후보: `relationKind`, `relationType`, `relationStatus`, `distanceM`, `rank`, `radiusM`, `evidence`, `matchBasis`, `confidenceGrade`, `ambiguous`, `identityDecision`, `decisionSource`, `reviewState`, `reviewer`, `reviewedAt`, `nameSimilarity`, `addressSimilarity` / 활동: `distanceMethod`, `producer`, `sourceFile` | 계약 열 하나에 용어 하나 |

- 표준 속성이 정확하지 않으면 JDT 속성을 썼다. `dcterms:source`는 자원을 가리키는 속성이라 파일 경로 문자열에 쓰지 않고 `jdt:cleanFile`·`jdt:sourceFile`을 썼다. 상태·사유 코드는 `schema:`·`skos:` 개념에 억지로 맞추지 않고 문자열로 두었다(개념 IRI로 올릴지는 P8).
- `schema:latitude`·`schema:longitude`는 장소에 바로 붙였다(schema.org가 Place에 허용). 좌표계가 확인되지 않은 6,142곳은 `jdt:crsStatus "assumed_wgs84_unverified"`가 함께 있다.
- 공간 관계의 거리 계산 방법·생성기·원천 파일은 8,499건이 모두 같아 관계마다 되풀이하지 않고 `prov:wasGeneratedBy`가 가리키는 활동 하나에 두었다. 관계마다 명시한 진술이며 생략이 아니다.
- 근거 관측은 `jdt:ConditionAssertion`의 `prov:wasDerivedFrom`(원천 레코드)과 `jdt:observationId`로 표현했다. 계약 지식그래프 모델(13 계약 문서 6장)대로 관측을 별도 노드로 만들지 않았다.

### 2.3 값의 형식

| 형식 | 용어 | JSON 표기 | RDF |
|---|---|---|---|
| IRI | 연결·참조 11개(`category`, `hasSourceRecord`, `wasDerivedFrom` 등) | 상대 IRI 문자열(context가 `"@type": "@id"`) | IRI |
| 십진수 | `latitude`, `longitude`, `distanceM`, `nameSimilarity`, `addressSimilarity` | 문자열(어휘형 보존) | `xsd:decimal` |
| 정수 | `rank`, `radiusM`, `observationCount` | JSON 정수 | `xsd:integer` |
| 참거짓 | `routable`, `ambiguous` | JSON 참거짓 | `xsd:boolean` |
| 날짜·시각 | `reviewedAt` | `{"@value", "@type": "xsd:date"·"xsd:dateTime"}` 값 객체 | `xsd:date`·`xsd:dateTime`(분 단위 값은 `:00`을 붙임) |
| 한국어 문자열 | `name`, `address`, `prefLabel`, `evidence`, `distanceMethod` | 문자열 | `@ko` 언어 태그 |
| 문자열 | 식별자·코드·파일 경로 | 문자열(ID를 숫자로 바꾸지 않음) | `xsd:string` |

- 빈 값(계약 표의 빈 문자열)은 진술하지 않는다. 좌표 없는 9곳은 위도·경도 트리플이 없고 `routable` false, 행정구역 코드 없는 1곳은 `inAdminArea`가 없다.
- 현재 시각 값은 0개다(동일성 후보 검토 0건). 시각 형식 처리는 생성기 단위 시험과 context 해석 시험으로 확인했다(J10).

---

## 3. IRI 결정

| 항목 | 결정 | 근거 |
|---|---|---|
| 인스턴스 IRI | 계약 `IRI_TEMPLATES`·`iri()`가 만든 `{BASE}/…`에서 `{BASE}/`를 뗀 상대 참조(`place/tourapi/1624685`) | 계약 3.5절: BASE는 배포 도메인이 정해지면 한 곳에서 바꾼다. 문서에 BASE를 넣지 않으면 BASE가 바뀌어도 데이터 문서는 그대로다 |
| BASE | 정하지 않음. 처리 기준 IRI(`BASE + "/"`)를 해석 때 준다(`jdt_jsonld.to_graph(path, base)`) | 이번 작업에서 새 BASE를 도입하지 않는다 |
| 시험용 기준 | `https://jdt-base-a.example/`, `https://jdt-base-b.example/nested/root/` | 예약 도메인(RFC 2606). 검사 안에서만 쓰고 산출물에 넣지 않는다 |
| 인코딩 | 계약 `iri()`의 퍼센트 인코딩(`quote(safe="")`) 그대로 | 현재 값은 숫자·영문·`PARK-`·`.`·`_`라 인코딩되는 글자가 없다 |
| 분류 개념 | `concept_name` = `k5_skos_concept_id`에서 `JDT:`를 뗀 이름(`JDT:food` → `concept/food`) | 계약은 변수 이름만 정했다. UI 설계 S5 행 `{BASE}/concept/{name}`과 같은 해석. P8에서 확정 |
| 조건 판정 | `place/{source}/{source_id}/condition/{condition}` | 계약 템플릿 그대로 |
| 활동 | 빈 노드 `_:spatial-nearby-parking` | 계약에 활동 IRI 템플릿이 없어 새 IRI 규칙을 만들지 않았다 |
| 어휘 `jdt:` | `urn:jdt:vocab#`(임시) | 배포 도메인이 없어 HTTP 네임스페이스를 정할 수 없다. context 한 곳만 바꾸면 된다(데이터 문서는 용어만 쓴다) |
| XML 네임스페이스 | `urn:jdt:place-data:1.0`은 XML 요소 이름에만 쓴다 | RDF IRI와 별개. RDF에 쓰이면 검사가 막는다(N08) |
| schema.org | `https://schema.org/` | schema.org의 현재 표기. P8에서 확인 |

---

## 4. 산출물과 건수

| 파일 | 바이트 | 내용 |
|---|---|---|
| `data/jsonld/jdt_context.jsonld` | 3,706 | 접두어 6, 클래스 8, 속성 58. `@base`·`@vocab`·`@import` 없음, `@protected` |
| `data/entities-draft.json` | 124,283 | 초안 16곳, 노드 228, 트리플 2,309 |
| `data/entities.json` | 17,282,116 | 전체 6,481곳, 노드 36,363, 트리플 438,477 |
| `data/jsonld/manifest.json` | 13,196 | 입력(계약·XML 매니페스트·표본 XML)·context·출력 해시, 노드·연결·기대 트리플 수, 명시·계산 가능·제외 범위 |

**보존 건수**

| 개체 | 계약 | JSON-LD 표현 |
|---|---|---|
| PLACE | 6,481 | `jdt:Place` 6,481 |
| SOURCE RECORD | 6,667 | `jdt:SourceRecord` 6,667(범위 밖 2건은 제외, 5장) |
| PLACE SOURCE LINK | 6,667 | `jdt:hasSourceRecord` 6,667 = `anchorSourceRecord` 6,481 + 같은 contentid 186 |
| ID 직접 연결 | 186 | 위 186(무장애 72, 반려동물 114) |
| MATCH CANDIDATE | 47(UNDECIDED) | `jdt:MatchCandidate` 47, 모두 UNDECIDED·NOT_REVIEWED |
| SPATIAL RELATION | 8,499(CANDIDATE) | `jdt:SpatialRelation` 8,499, 모두 CANDIDATE |
| CONDITION OBSERVATION | 14,578 | 판정의 `observationId` 14,578, `wasDerivedFrom` 14,578(관측 1건 = 판정 1건). 관측의 원천 필드·원문은 제외 |
| CONDITION ASSERTION | 195,631 | 명시 진술 14,578(MET 4, INDETERMINATE 4,612, NO_INFORMATION 8,702, NOT_COLLECTED 1,260) + 계약 규칙으로 계산 181,053(트리플 없음) |

`prov:wasDerivedFrom` 값은 장소 6,481, 판정 14,578, 공간 관계 16,998(양 끝 기준 레코드), 동일성 후보 94(두 레코드)다.

---

## 5. 표현 범위: 명시·계산 가능·제외

**명시 진술(RDF 트리플이 있다)**: 장소 열 11개, 원천 레코드 10열, 행정구역(코드·수준), 분류 개념(코드·이름), 관측이 있는 판정 9열, 공간 관계 14열, 동일성 후보 15열.

**계약 규칙으로 계산 가능(트리플이 없다)**

| 대상 | 건수 | 규칙 | 검사 |
|---|---|---|---|
| 관측 없는 조건 판정 | 181,053 | `CONDITION_APPLICABILITY`의 적용 대상 중 관측 없는 쌍 → `resolve_condition([], NO_OBSERVATION_REASON[(조건 종류, 장소 유형)])`: NOT_COLLECTED, 충돌 NONE, 규칙 NO_OBSERVATION | J12가 계산 결과 + 명시 판정 = 계약 195,631건(누락·중복 0) |
| 연결 근거·결정·상태·근거 문구 | 6,667 | `anchorSourceRecord`와 같으면 ANCHOR, 아니면 SHARED_CONTENT_ID. 결정 ID_RULE, 상태 ACTIVE. 근거 문구는 계약 생성기와 같은 틀 | J06이 계약 6열과 대조 |
| 장소의 파생 열 | 6,481 | 기준 원천 = 기준 레코드의 `sourceSystem`, 원천 수 = `hasSourceRecord` 수, 분류 이름 = 개념 `prefLabel`, 행정구역 수준 = `adminLevel`, `place_iri` = BASE + `/` + `@id` | J05·J16 |
| 근거 관측의 ID·레코드·상태·사유·한정어 | 14,578 | 관측 1건 판정이라 판정 값과 같다 | J09 |

진술이 없는 것은 "그 판정을 RDF로 진술했다"와 다르다. 예를 들어 금강호 관광지(`P-tourapi-1624685`)의 운영시간 판정(NOT_COLLECTED, HOURS_NO_SOURCE_FIELD)은 RDF에 없고 규칙으로만 계산된다. 생성기는 관측 없는 판정이 규칙과 다르거나, ID 규칙·ACTIVE 밖의 연결이 있거나, ACTIVE가 아닌 장소가 있으면 빼지 않고 멈춘다.

**제외(JSON-LD에 없다)**

| 대상 | 건수 | 이유 |
|---|---|---|
| 관측의 `source_field`·`raw_value` | 14,578 | 해석하지 않은 원문. 판정의 `observationId`로 계약 표에서 찾는다 |
| 후보의 `evaluation_id`·`legacy_*` 6열 | 47 | 평가 이력·구형 매칭 열(S2-B2 격리) |
| `match_evaluations` | 125 | 평가 이력(이번 단계 클래스 밖) |
| `match_reviews` | 0 | 검토 없음. 후보의 `reviewState`로 대신 |
| `condition_coverage` | 31 | 판정에서 계산되는 집계 |
| `parking_id_registry` | 176 | ID 고정용 등록부. 원천 ID 대응은 `sourceNaturalId`에 있다 |
| `source_records_out_of_scope` | 2 | 활성 장소에 연결하지 않는 감사용 레코드(XML에는 있음) |
| `id_repair_log`, `legacy/canonical_place_id_map.csv`, `repaired/*` | 376, 98, 192·192 | 감사·호환 표 |
| 분류 개념 체계(`skos:broader`, ConceptScheme), 행정구역 이름 | — | P8(S5-2). 계약 표에 행정구역 이름이 없다 |

---

## 6. RDF 해석 결과와 핵심 트리플

| 항목 | 결과 |
|---|---|
| 처리기 | rdflib 7.6.0(`requirements.txt`), 해석 중 소켓 연결·이름 조회 차단 |
| context | 문서의 `"@context": "jsonld/jdt_context.jsonld"`를 로컬 파일 내용으로 바꿔 넣는다. 다른 참조·원격 URL·문서 안 context는 거부 |
| 전체 | 438,477트리플 = 계약에서 센 기대값 = 매니페스트 기대값. 빈 노드는 활동 하나, `file:` IRI 0 |
| 초안 | 2,309트리플 = 기대값 |
| 기준 무관성 | 기준 A·B로 읽은 그래프를 기준 자리만 바꿔 비교하면 같음(정렬 트리플 SHA-256 일치) |
| 모양 | 클래스마다 필수·단일 값·허용 술어·가리키는 노드의 클래스 위반 0 |
| IRI·리터럴 | IRI 자리 값 104,429개 모두 IRI, 리터럴 자리 값 297,685개 모두 리터럴 |

핵심 트리플 25개를 초안·전체 양쪽에서 확인했다(`logs/s3b_jsonld/key_triples.txt`). 일부:

```
<{BASE}/place/tourapi/1624685> rdf:type jdt:Place .
<{BASE}/place/tourapi/1624685> schema:name "금강호 관광지"@ko .
<{BASE}/place/tourapi/1624685> jdt:category <{BASE}/concept/tourist_attraction> .
<{BASE}/place/tourapi/1624685> schema:latitude "36.018882"^^xsd:decimal .
<{BASE}/place/tourapi/1624685> prov:wasDerivedFrom <{BASE}/source/tourapi/1624685> .
<{BASE}/place/tourapi/1624685> jdt:hasSourceRecord <{BASE}/source/accessibility/1624685> .
<{BASE}/place/tourapi/2605528/condition/PET_ACCOMPANY> jdt:conditionStatus "MET" .
<{BASE}/place/tourapi/2605528/condition/PET_ACCOMPANY> jdt:qualifier "ALL_AREAS" .
<{BASE}/place/tourapi/2605528/condition/PET_ACCOMPANY> prov:wasDerivedFrom <{BASE}/source/pettour/2605528> .
<{BASE}/relation/dfa8695395e5a2b0> jdt:relationStatus "CANDIDATE" .
<{BASE}/relation/dfa8695395e5a2b0> jdt:relationObject <{BASE}/place/parking/PARK-0040> .
<{BASE}/candidate/02cabbc568bad817> jdt:identityDecision "UNDECIDED" .
```

해석 성공만으로는 판단하지 않았다. rdflib는 context에 없는 키를 오류 없이 버리고, `@protected` 용어의 재정의도 오류 없이 무시한다(이번에 확인). 그래서 문서의 모든 키를 context와 대조하고(J02), 해석된 트리플 수와 모양, 계약 값까지 확인한다.

---

## 7. 계약·XML과의 일치

| 비교 | 결과 |
|---|---|
| 장소 ID 집합 | 공식 계약 6,481 = XML 되읽기 6,481 = JSON-LD 6,481. 장소 IRI에 기준을 넣어 풀면 계약 `place_iri`와 같음 |
| 장소 16열(이름·좌표·분류·주소·행정구역 포함) | XML·계약과 다른 행 0 |
| 원천 레코드 10열 | 다른 행 0(6,667) |
| 장소–원천 연결 6열 | 다른 행 0(6,667, 계산 규칙으로 되살린 근거·상태·문구 포함) |
| 명시 판정 9열 | 다른 행 0(14,578) |
| 근거 관측 7열 | 다른 행 0(14,578) |
| 공간 관계 14열 | 다른 행 0(8,499) |
| 동일성 후보 15열 | 다른 행 0(47) |
| 판정 전체 | 명시 14,578 + 규칙 계산 181,053 = 계약 195,631(누락·중복 0) |
| 표본 XML ↔ 초안 | 다른 행 0 |

이름·좌표·분류 불일치가 없어 조사할 것이 없었다. 세 관계를 섞지 않았다: 같은 장소의 여러 원천은 `hasSourceRecord`(장소 하나), 공간 근접은 `SpatialRelation`(장소 → 주차장 장소, 후보), 동일성 후보는 `MatchCandidate`(원천 레코드 두 개, 미결정). 후보 47건의 두 레코드는 모두 서로 다른 장소에 연결돼 있다.

---

## 8. 크기와 비용

| 항목 | 값 |
|---|---|
| 생성(계약 적재 포함) | 최대 작업 메모리 약 334MB, 약 2.4초 |
| 전체 JSON-LD rdflib 해석 | 약 694MB, 약 10~12초(실행마다 9.1~11.6초), 438,477트리플 |
| 검사 전체(`check_jsonld.py`) | 주 프로세스 최대 작업 메모리 1,231MB, 102초 |
| 관측 없는 판정까지 모두 노드로 펼친 JSON-LD(만들어 재기만 함) | 70,078,696바이트(50MB 초과), 1,886,901트리플(+1,448,424) |
| 위 문서의 rdflib 해석(1/20·1/10 표본으로 선형 추정) | 약 2.7GB, 약 34~40초. 같은 식으로 지금 전체를 추정하면 658MB·8~9초로 실측(694MB·9.6~11.6초)보다 작게 나오므로 실제로는 이보다 크다 |

이 PC(물리 메모리 15.7GB, 측정 때 여유 약 1.4GB)에서 펼친 문서 전체를 rdflib 메모리 저장소로 읽으면 디스크 교체가 일어날 수 있어 표본으로 추정했다. 판정 전체 JSON-LD는 만들지 않았다.

**분리 제안**: 명시 진술만 담은 `data/entities.json`(17MB)은 그대로 커밋한다. 관측 없는 판정이 RDF로 필요하면 (1) P9에서 계약 규칙(조건 31개 × 장소 유형)을 규칙 노드나 SPARQL `FILTER NOT EXISTS`로 계산하거나, (2) 별도 파일로 생성 스크립트만 두고 산출물은 Git에 넣지 않는다(약 70MB, 메모리 2.7GB 이상이므로 N-Triples 스트리밍이나 디스크 기반 저장소 필요). 중간발표용 그래프에는 (1)을 권한다.

---

## 9. 시험 결과

`scripts/jsonld/check_jsonld.py`. 기대값은 생성기 코드가 아니라 계약 표·계약 규칙·XML 되읽기·검사 쪽 어휘 대응표에서 만든다. 생성기를 부르는 곳은 J10의 시각 단위 시험, J17·J18 재생성, J23 측정뿐이다.

| ID | 항목 | 결과 |
|---|---|---|
| J01 | JSON 문법(UTF-8·BOM 없음·LF·중복 키·NaN 없음) | PASS |
| J02 | `@context` 유효성(대응표 대조, rdflib 해석 대조, 문서 키 전수 대조) | PASS |
| J03 | 장소 `@id` 고유성 | PASS |
| J04 | PLACE·SOURCE RECORD IRI 충돌 0 | PASS |
| J05 | 6,481 장소 집합 일치(계약·XML·JSON-LD) | PASS |
| J06 | 링크 집합 일치(연결·공간 관계·후보) | PASS |
| J07 | IRI·문자열 리터럴 구분 | PASS |
| J08 | 분류 개념 IRI | PASS |
| J09 | `prov:wasDerivedFrom` | PASS |
| J10 | 좌표·시각 datatype | PASS |
| J11 | 미결정 동일성 확정 0 | PASS |
| J12 | 미확인 조건 MET 승격 0 | PASS |
| J13 | 출처 없는 사실 진술 탐지 | PASS |
| J14 | JSON-LD → RDF 해석·핵심 트리플 | PASS |
| J15 | 음성 시험 31가지 | PASS |
| J16 | XML·JSON-LD 공통 속성 일치 | PASS |
| J17 | 재생성 바이트 동일 | PASS |
| J18 | 입력 순서 무관 | PASS |
| J19 | 공식 계약 데이터 변경 0 | PASS |
| J20 | S3-A XML 회귀 0 | PASS |
| J21 | P4·계약·산출물 검사 회귀 0 | PASS |
| J22 | 신규 비밀정보 노출 0 | PASS |
| J23 | 크기·시간·메모리·판정 전체 펼침 비용 | PASS |

**음성 시험**(`logs/s3b_jsonld/negative_cases.csv`): 31가지 모두 기대한 검출기가 막았다.

| 묶음 | 사례 |
|---|---|
| context | 원격 URL·다른 로컬 파일·문서에 덧붙인 재정의·노드 안 context(N01~N04), `category`의 `@id` 형 누락(N05), `@base`(N06)·`@vocab`(N07) 주입, `jdt:`를 XML 네임스페이스로(N08), 위도를 `xsd:string`으로(N09) |
| 식별자 | `@id` 삭제(N10), 같은 `@id` 재정의(N11), 장소 IRI = 원천 레코드 IRI(N12), 장소 `@type` 삭제(N28) |
| IRI·리터럴·형식 | `JDT:food`를 IRI 자리에(N13), 원천 연결을 문자열 값 객체로(N14), 위도를 JSON 숫자로(N15), 정의 안 된 키(N16), 범위 밖 위도(N31) |
| 동일성·조건 | 후보 레코드 사이 `owl:sameAs`(N17), 후보 SAME(N18), INDETERMINATE → MET(N19), 공간 관계 CONFIRMED(N20), 기본 판정을 명시 노드로 추가(N27) |
| 출처 | 장소 `wasDerivedFrom` 삭제(N21), 없는 레코드를 가리킴(N22), 무장애 판정 근거를 기준 레코드로(N29) |
| 해석 | 기준 IRI 없이(N23, `file:///D:/JDT/…`로 풀림), 기준 끝 `/` 누락(N24), 정책을 건너뛴 원격 context(N30, 네트워크 시도 1회 차단) |
| 값 | 연결 하나 삭제(N25), 이름 변경(N26) |

---

## 10. 회귀와 재현성

**작업 폴더**

| 검증 | 결과 |
|---|---|
| S3-A XML(J20) | `data/xml` 변경 0, XML·스키마 해시 = XML 매니페스트, 표본·전체 DTD·XSD 통과, 계약 대조·표본 닫힘 문제 0 |
| 계약 검사·산출물 검사·P4 검증(J21) | PASS 16, PASS 18, PASS 20·BLOCKED 5(B01~B04·V03 그대로) |
| P4 로그 | V16 컴파일 대상 수만 바뀜(58 → 62, `scripts/jsonld` 4개). 커밋 `175bdf0` |
| 공식 계약 데이터(J19) | 변경 0. 매니페스트의 계약 매니페스트 해시가 현재와 같음 |
| `data/` | 새 `data/jsonld/`, `data/entities*.json` 외 변경 0 |
| 비밀정보(J22) | S3-B 파일에 로컬 `.env` 값·키 형태 문자열 0, 추적되는 `.env` 0, 커밋 훅 통과, 푸시 전 검사 모의(푸시하지 않고 `check_secrets.py --pre-push`에 ref만 넘김) 원격에 없는 커밋 42개 신규 노출 0 |

**새 클론**(`requirements.txt`로 만든 가상환경, Python 3.12.1, 커밋 `30969e4`)

| 단계 | 결과 |
|---|---|
| `pip install -r requirements.txt` | rdflib 7.6.0 설치(lxml 6.1.3 그대로) |
| `build_jsonld.py` | 커밋된 JSON-LD 2개·매니페스트와 바이트 단위로 같음(작업 트리 변경 0) |
| `check_jsonld.py` | PASS 23 |
| `check_xml.py` | PASS 20 |
| P4 명령 7개 | 모두 종료코드 0, PASS 20·BLOCKED 5, `data/` 변경 0 |
| P4 로그·생성 문서 | 실행 시각, 측정 시간, 클론에 `.env`가 없어 검사한 키 수(3 → 0), 클론에 없는 전국 TourAPI 원천 때문에 바뀌는 V17 설명 문구만 다름. 차트 PNG 12개는 바이트가 다르나 픽셀 동일 12/12 |

첫 새 클론 실행(커밋 `175bdf0`)에서 `check_xml.py` X16이 실패했다. 원인은 `check_jsonld.py` J21이 P4 검증기를 돌리면서 추적 중인 `logs/wk05_validation.csv`를 바꾼 것이다. 클론에는 Git에서 뺀 전국 원천 `tourapi_all.json`이 없어 V17 설명 문구가 달라지고, 그 뒤 실행한 산출물 검사 M12가 "P4 로그 변경"으로 잡았다. 데이터 회귀가 아니라 검사의 부작용이므로, J21이 이번 실행 결과로 판정한 뒤 로그를 실행 전 바이트로 되돌리게 고쳤다(`30969e4`). 고친 뒤 새 클론에서 위 표처럼 모두 통과했다.

---

## 11. P8에 넘길 어휘·IRI 결정 사항

| 번호 | 결정할 것 | 지금 상태 |
|---|---|---|
| 1 | BASE(배포 도메인) | 미정. 문서는 상대 IRI라 바뀌어도 그대로, 처리 기준 IRI 한 곳만 정하면 된다 |
| 2 | `jdt:` 어휘 네임스페이스 | `urn:jdt:vocab#`(임시). BASE 아래 HTTP 네임스페이스로 바꾸면 context 한 줄만 바뀐다 |
| 3 | 클래스 위계 | `jdt:Place`만 씀. 행사·여행코스 때문에 `schema:Place` 하위로 둘지, 분류별 하위 클래스를 둘지 |
| 4 | 속성 58개의 정의역·치역·기수 | 검사의 클래스별 모양 표(`check_jsonld.SHAPES`, `RANGES`)가 초안. SHACL로 옮길 수 있다 |
| 5 | 코드 값(상태·사유·한정어·관계 종류·근거)을 문자열로 둘지 SKOS 개념 IRI로 올릴지 | 문자열 |
| 6 | K5 개념 체계 | 장소가 쓰는 개념 12개만 있음(notation·prefLabel). 14개 전체·`skos:broader`(`JDT:place`)·ConceptScheme IRI(계약에 템플릿 없음) |
| 7 | `concept_name` 규칙 | `JDT:` 뗀 이름(해석). 계약 문서에 적을지 |
| 8 | 행정구역 이름 | 계약 표에 없음. 법정동코드 원천을 계약에 들일지 |
| 9 | 근거 관측 모델 | 판정의 `wasDerivedFrom`·`observationId`. 원천 필드·원문이 필요하면 PROV 한정 파생(qualified derivation)이나 관측 클래스(계약에 관측 IRI 템플릿 없음) |
| 10 | 연결 자체의 속성 | 지금은 모두 ID 규칙·ACTIVE라 계산으로 충분. S2-C 이후 사람 승인 연결이 생기면 한정 연결 노드가 필요 |
| 11 | 활동·데이터셋 IRI | 활동은 빈 노드, 데이터셋은 `datasetId` 문자열. IRI 템플릿 필요 여부(DCAT 카탈로그 포함) |
| 12 | 관측 없는 판정 | 트리플로 펼칠지(약 145만) 규칙으로 계산할지(8장) |
| 13 | 시각 | 검토 시각에 시간대가 없다(계약 형식). 시간대 규칙 |
| 14 | 병합 이력 | `jdt:mergedInto`는 계약에 있으나 MERGED 장소가 없어 쓰지 않았다. 병합이 생기면 표현 추가(생성기는 지금 멈춘다) |

**P8 착수**: 시작할 수 있다. 클래스·속성 목록과 IRI 규칙이 context 원본 한 곳에 있고, 해석 결과가 계약·XML과 같으며, 무엇을 진술했고 무엇을 계산·제외했는지 매니페스트와 이 보고서에 있다.

---

## 12. 남은 위험과 한계

| 위험·한계 | 영향 | 대응 |
|---|---|---|
| 관측 없는 판정이 RDF에 없다 | SPARQL에서 NOT_COLLECTED 판정을 바로 물을 수 없다 | 규칙으로 계산(5·8장), P9에서 결정 |
| JSON-LD 처리기 하나(rdflib)만 씀 | 처리기마다 `@protected`·오류 처리 차이가 있다 | 문서 규칙(J02)을 처리기와 따로 검사. 다른 처리기(pyld 등) 교차 확인은 후속 |
| 시험용 기준 IRI | BASE로 오해될 수 있다 | 예약 도메인만 쓰고 산출물에 넣지 않음. 보고서·설계 문서에 명시 |
| 좌표계 미확인 좌표에 `schema:latitude` | WGS84로 읽힐 수 있다 | `jdt:crsStatus`를 함께 둠. P8에서 표현 재검토 |
| 전체 JSON-LD 17MB를 커밋 | 계약이 바뀌면 다시 만들어야 한다 | 매니페스트 입력 해시, J17·J19가 어긋남을 잡는다 |
| 펼친 판정 문서 해석에 메모리 2.7GB 이상 | rdflib 메모리 저장소의 한계 | 만들지 않음. 필요하면 스트리밍 변환 |
| 새 의존성 rdflib | 설치 필요 | `requirements.txt`에 고정, 새 클론 확인 |
| 이전 단계 후속 과제 | 구형 메타데이터 생성기 3개, 무장애 상세 원문 미보관, 원격 키 미교체 | 그대로 유지(실행하지 않음, 후속 결정, 키 재발급) |

---

## 13. Git

| 커밋 | 내용 |
|---|---|
| `6194486` | JSON-LD 생성기·공통 모듈·검사, context 원본, 초안·전체 JSON-LD, 매니페스트, `requirements.txt`(rdflib)·`.gitattributes` |
| `175bdf0` | P4 검증 재실행 로그(V16 컴파일 대상 수) |
| `30969e4` | J21이 P4 검증기를 돌린 뒤 추적 로그를 실행 전 바이트로 되돌림(새 클론에서 찾은 검사 부작용, 10장) |
| `b04a082` | 이 보고서, 구조 검증 문서 7~8장, README, 로드맵, JSON-LD 검사 로그 |
| (그다음 커밋) | 이 표의 문서 커밋 해시와 푸시 전 검사 모의 결과 기록 |

- 원격 푸시는 하지 않았다. 원격 `main`(`7e60719`) 트리의 `.env`에 있는 TourAPI 키가 지금 쓰는 키와 같다(2026-11-05 확인). 두 값이 같은지만 비교했고 값은 기록하지 않았다.
- 실행 명령: `build_jsonld.py` → `check_jsonld.py`(README 6장).
