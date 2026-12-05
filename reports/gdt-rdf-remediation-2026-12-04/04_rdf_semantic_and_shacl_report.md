# 04 RDF 의미 구조와 SHACL 검증

## 1. 바뀐 그래프 구조

접두어: `kogdt:` = `https://knowledgemap.kr/kogdt/def/`, 인스턴스 기준 주소 = `https://knowledgemap.kr/kogdt/`.

### 주소 (결정 D-01)

수정 전

```turtle
<place/tourapi/2784660> schema:address "전북특별자치도 군산시 …"@ko ;
                        schema:postalCode "54021" .
```

수정 후

```turtle
<place/tourapi/2784660> schema:address <place/tourapi/2784660/address> .
<place/tourapi/2784660/address> a schema:PostalAddress ;
    schema:name "전북특별자치도 군산시 …"@ko ;
    schema:postalCode "54021" .
```

- 장소 6,610곳 모두 같은 구조다. 주소 노드는 장소 하나에만 속한다.
- 주소 원문은 나누지 않았다. 시도·시군구까지 든 전체 주소라 `schema:streetAddress`가 아니라 `schema:name`에 둔다. `streetAddress`·`addressLocality`·`addressRegion`은 0건이다(V-ADDR-08).
- 우편번호는 TourAPI 원천에 값이 있는 329곳만 있다. 5건은 옛 6자리 형식 원천 값 그대로다.

### 주차장 기준일 (결정 D-03)

장소 176곳의 `schema:dateModified "2026-04-17"`을 없애고 `<dataset/PARKING-GUNSAN-20260417> dcterms:modified "2026-04-17"^^xsd:date` 한 번으로 옮겼다.

### 축제 (결정 D-04)

```turtle
<event/jjamppong> a schema:Event ;
    dcterms:identifier "jjamppong" ;
    prov:wasDerivedFrom <source/tourapi/3364857> ;
    schema:name "군산짬뽕페스티벌"@ko .
```

`schema:startDate`·`endDate`·`location`·`description`·`disambiguatingDescription`은 진술하지 않는다. 그래프 전체에 `startDate`·`endDate`가 0건이다. 축제와 장소를 잇는 관계도 없다.

### 무장애 음식점 (결정 D-02)

- 분류: `일반음식점` 108곳 → `kogdt:food`. `휴게음식점·제과점`(20) · `휴게음식점·제과점 등`(1) → `kogdt:rest_or_bakery`.
- `kogdt:rest_or_bakery`는 `skos:Concept`, `skos:broader kogdt:food`, 표기 ‘휴게음식점·제과점’, 숨은 표기 ‘휴게음식점·제과점 등’.
- 좌표계 상태: 129곳 모두 `kogdt:crsStatus <concept/crsStatus/assumed_wgs84_unverified>`(미검증 가정). 좌표 값은 원천 그대로다.
- 원천 레코드 129개와 데이터셋에 `dcterms:identifier`를 넣었다(SHACL이 찾은 누락).

### 바꾸지 않은 구조

- 동일성 후보(`kogdt:MatchCandidate`) 47개: 양쪽이 원천 레코드를 가리키고 판정은 모두 UNDECIDED. 장소끼리 직접 잇는 술어 0, `owl:sameAs` 0.
- 근접 주차(`kogdt:SpatialRelation`) 8,499개: 모두 CANDIDATE, `crs_unverified`.
- 조건 판정(`kogdt:ConditionAssertion`) 14,578개: MET은 반려동물 동반을 원천이 명시한 4곳뿐.
- IRI는 일괄 변경하지 않았다(결정 D-07). 새 IRI는 주소 노드 6,610개와 개념 1개다.

## 2. 의미 수준에서 남은 것

| 항목 | 측정 | 판단 |
|---|---|---|
| PROV 기대 정의역 | 장소의 `prov:wasDerivedFrom` 6,614트리플 | `prov:wasDerivedFrom`의 정의역은 `prov:Entity`다. 장소를 `prov:Entity`로 선언하지 않았으므로 RDFS 추론을 하면 장소가 Entity로 추론된다. 모순은 아니다. 결정 D-05에 따라 선언하지 않았다 |
| 이벤트 유형 장소 | 5곳, 속성 19트리플 | `schema:Event`·`schema:TouristTrip`이면서 장소 속성(주소·좌표·전화)을 가진다. schema.org 기대 정의역 밖 |
| `schema:value` 값 형태 | 1술어 | 조건 판정의 값이 불리언·문자열·언어 태그 문자열을 섞어 쓴다 |
| notation의 `JDT:` | 17개 | 계약 코드 문자열. IRI 접두어가 아니다 |
| 주소 분해 | 0 | 구조화 주소 질의(`addressLocality` 등)에는 답하지 못한다 |

정의역 밖 트리플은 수정 전 7,138에서 6,633으로 줄었다. 줄어든 505는 우편번호 329와 기준일 176이 맞는 노드로 옮겨진 것이다.

## 3. SHACL

### 형상

`data/rdf/shapes/gdt_shapes.ttl` — 노드 형상 9개. 추론 없이 검증한다.

| 형상 | 대상 수 | 보는 것 |
|---|---|---|
| PlaceShape | 6,610 | 한국어 이름 1개 이상 · 원천 레코드 연결 · 주소는 PostalAddress 노드 하나로만 · 장소에 우편번호 금지 · 장소에 `dateModified` 금지 · `owl:sameAs` 금지 · 좌표가 있으면 좌표계 상태 · 위도와 경도는 함께 |
| PostalAddressShape | 6,610 | 주소 원문 정확히 1개 · 장소 하나에만 속함 · 우편번호 5자리 형식(경고) |
| PostalCodeOnlyOnAddressShape | 우편번호의 모든 주어 | 주어가 PostalAddress |
| SourceRecordShape | 6,796 | 식별자 · 데이터셋 하나에 속함 |
| DatasetShape | 8 | 식별자 · 기준일이 있으면 `xsd:date` 하나 |
| MatchCandidateShape | 47 | 양쪽이 원천 레코드 · 판정은 UNDECIDED만 |
| SpatialRelationShape | 8,499 | 상태는 CANDIDATE만 |
| ConditionAssertionShape | 14,578 | 조건 유형·판정 상태·사유 코드가 각각 정확히 1개 |
| FestivalEventShape | 8 | 시작일·종료일·장소·이모지 진술 금지 · 한국어 이름 · 출처 연결 |

FestivalEventShape의 대상 8은 `schema:Event` 유형인 노드 전체다(축제 이벤트 노드 4개와, TourAPI가 행사로 분류해 장소이면서 Event인 노드).

### 결과

`logs/rdf_migration/shacl_report.json` · `reaudit/evidence/shacl_results.csv`

- 적합(conforms) · 위반 0 · 경고 5 · 480,780트리플 · pyshacl 0.40.2 · 약 2분.
- 경고 5건은 옛 6자리 우편번호다(예: `573951`, `573-843,11`). 원천 값이라 고치지 않았다.

### SHACL이 찾아낸 것

첫 실행은 위반 229건이었다.

- 130건은 실제 누락이었다. 무장애 음식점 원천 레코드 129개와 그 데이터셋에 `dcterms:identifier`가 없었다. 생성기를 고쳐 넣었다.
- 5건은 옛 형식 우편번호였다. 원천 값이라 위반에서 경고로 낮췄다.
- 나머지 94건은 형상을 잘못 쓴 것이었다(후보의 양쪽을 장소로 가정했는데 실제로는 원천 레코드를 가리킨다). 형상을 고쳤다.

### 형상이 실제로 잡는지 확인

올바른 작은 그래프는 적합하고, 아래 금지 진술을 하나씩 넣으면 모두 위반으로 잡힌다(V-SHACL-01·02, 7/7).

장소에 직접 붙인 우편번호 · 장소에 직접 붙인 주소 문자열 · 장소의 `dateModified` · `owl:sameAs` · 축제 시작일 · UNDECIDED가 아닌 후보 판정 · 좌표계 상태 없는 좌표.

### 한계

형상은 구조와 금지 진술을 본다. **값이 원천과 같은지는 보지 않는다.** 값의 정확성은 재감사의 원천 대조(142,538건)와 독립 검증이 본다. 어휘표 79행을 모두 형상으로 옮기지도 않았다.
