# 06 P1-A RDF 무결성 — 구문·IRI·자료형·참조·정의역

증거: `evidence/rdf_integrity_findings.csv`(발견 15행, 예시 트리플 포함), `rdf_domain_range.csv`(술어 76개의 정의역·치역 판정), `rdf_predicate_profile.csv`, `rdf_iri_namespaces.csv`, `rdf_stats.json`
재현: `py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/audit_rdf_integrity.py` (첫 실행 약 60초, 이후 `_cache/`의 그래프 피클 사용)

## 1. 결론

**‘파싱 PASS’는 맞다.** 구문 수준에서는 문제가 없다.
- Turtle과 JSON-LD가 같은 트리플 집합이다.
- 자료형 오류, 끊긴 내부 참조, 금지 IRI가 모두 0이다.

**그러나 파싱 PASS는 의미가 맞다는 뜻이 아니다.** 의미 수준에서는 PARTIAL이다.
- 정의역 밖 7,138트리플
- 좌표계 상태 없는 좌표 129
- Event·TouristTrip이면서 장소인 노드 5
- 구 접두어 notation 17
- SHACL은 형상 파일이 없어 검증하지 못했다(NOT_VERIFIED).

## 2. 구문·직렬화

| 검사 | 결과 |
|---|---|
| RDF-01·02 해석 | `data/rdf/gdt.ttl` 467,485 · `data/entities.json`(JSON-LD) 467,485 |
| RDF-03 두 직렬화의 동일성 | 트리플 집합 비교. Turtle에만 있는 것 0 · JSON-LD에만 있는 것 0. 빈 노드가 없어 동형 판정 없이 집합 비교로 충분 |
| RDF-04 빈 노드 | 0. 모든 중간 노드(PropertyValue·LocationFeatureSpecification·판정·관계)가 IRI를 가진다 |
| RDF-06 JSON-LD @id 중복 | 0 |
| RDF-17 @context | `@base` = `https://knowledgemap.kr/kogdt/`, kogdt = `…/kogdt/def/`, schema = `https://schema.org/` |

## 3. IRI

| 검사 | 결과 |
|---|---|
| RDF-15 금지 패턴 | example.org·localhost·file:·urn:jdt·http://schema.org·공백 0 |
| RDF-16 schema.org 표기 | https만 |
| RDF-18 내부 참조 | 목적어로 쓰인 `https://knowledgemap.kr/kogdt/…` IRI가 모두 주어로 정의돼 있다. 끊긴 참조 0 |
| RDF-19 kogdt 용어 선언 | 그래프에 쓰인 kogdt 술어·클래스 48/48이 그래프 안 온톨로지에 선언돼 있다 |
| RDF-20 개념 IRI | `concept/…`·분류 개념이 모두 skos:Concept |

IRI 호스트는 knowledgemap.kr, purl.org, schema.org, vocab.datahub.kr, www.w3.org 다섯 개다.

**IRI 형태**

| 노드 | IRI 형태 |
|---|---|
| 장소 | `place/{데이터셋}/{원천 ID}` |
| 원천 레코드 | `source/{데이터셋}/{원천 ID}` |
| 행정구역 | `admin/{법정동코드}` |
| 데이터셋 | `dataset/{카탈로그 ID}` |
| 축제 | `event/{id}` |

- 그 밖에 내부 IRI의 첫 경로 마디는 다음과 같다: 개념 concept/, 어휘 def/, 공간 관계 relation/, 동일성 후보 candidate/, 관계 생성 활동 activity/, 정제 산출물 artifact/, 기관 organization/.
- 그래프에 쓰인 마디는 이 12종뿐이다. 위치별 분포는 `rdf_iri_namespaces.csv`에 있다.
- 원천 ID 부분의 형식(숫자 자릿수 등)은 따로 검사하지 않았다. 원천 ID와 같은지는 [04](04_source_value_reconciliation.md)의 T-ID·F-ID·K-ID 등에서 확인했다.

## 4. 자료형

| 검사 | 결과 | 설명 |
|---|---|---|
| RDF-05 rdflib ill-typed | 0 | |
| RDF-12 어휘 형식 | 0 | xsd:date·dateTime·decimal·integer·boolean·anyURI 리터럴을 정규식으로 다시 검사 |
| RDF-11 술어별 값 형태 | 75/76 일관 | **schema:value 하나만 섞여 있다.** 식품접객업 인허가번호 5,975는 plain 문자열, 주차장 장애인 구역 174는 xsd:boolean, 주차구획수 176은 xsd:nonNegativeInteger다. 세 경우 모두 PropertyValue 노드의 값이라 schema 규칙상 허용된다. 질의할 때는 자료형을 구분해야 한다. dcterms:created는 법정동 xsd:date 141, TourAPI·무장애 xsd:dateTime 402로 주어 유형마다 한 형태라 의도된 혼용으로 본다 |
| RDF-13 시간대 없는 dateTime | 804 | dcterms:created 402 + modified 402. 원천에 시간대가 없어 붙이지 않았다. 추정해 붙이지 않는다(ISS-22) |
| RDF-14 자리값·구 접두어 | 17 | K5 개념 17개의 skos:notation이 ‘JDT:food’처럼 구 접두어다. 접두어는 kogdt로 바뀌었다(ISS-12) |

## 5. 클래스·정의역·치역

**기준**
- schema.org의 domainIncludes와 RDFS domain은 추론 규칙이지 제약이 아니다. 그래서 ‘위반’이라고 하지 않고 ‘기대 정의역 밖’이라고 쓴다.
- 기대 정의역은 어휘표 ‘어휘 검증’ 시트에 적힌 값이다.

**결과**
- RDF-24 치역 밖 0, RDF-25 kogdt 용어 규칙 위반 0.
- RDF-23 정의역 밖은 7술어 7,138트리플이다.

| 술어 | 정의역 밖 | 기대 정의역 | 실제 주어 | 이슈 |
|---|---|---|---|---|
| prov:wasDerivedFrom | 6,614 / 44,951 | prov:Entity | 장소 6,610 + 축제 이벤트 4. kogdt:Place가 prov:Entity로 선언되지 않았다 | ISS-11(결정) |
| schema:postalCode | 329 / 329 | PostalAddress 등 | TourAPI 장소에 직접 진술 | ISS-03 |
| schema:dateModified | 176 / 176 | CreativeWork·DataFeedItem | 주차장 장소. 데이터셋 기준일 | ISS-07 |
| schema:address · latitude · longitude | 5 · 5 · 5 | Place 등 | 장소이면서 schema:Event 4 · TouristTrip 1 | ISS-10 |
| schema:telephone | 4 | Place 등 | 장소이면서 schema:Event 4 | ISS-10 |

**schema:disambiguatingDescription·startDate·endDate**
- 어휘표 규칙이 없는 술어라 정의역을 판정하지 않았다.
- 모두 축제 이벤트에만 쓰였고 값의 출처 문제가 있다(ISS-01).

**장소 클래스(RDF-07·08)**

장소 6,610곳은 모두 schema 클래스를 1개 이상 가진다.

| 데이터셋 | 장소 수 | schema 클래스 분포 |
|---|---|---|
| 식품접객업 | 5,975 | FoodEstablishment 5,889 · Bakery 86 |
| TourAPI | 330 | TouristAttraction 115 · FoodEstablishment 125 · Store 56 · LodgingBusiness 29 · Event 4 · TouristTrip 1 |
| 주차장 | 176 | ParkingFacility |
| 무장애 음식점 | 129 | FoodEstablishment |

**RDF-09·10 이벤트**
- TourAPI 행사 4곳과 코스 1곳이 kogdt:Place이면서 schema:Event·TouristTrip이다.
  - 어휘표 ‘클래스 매핑’의 NOT_PLACE 등급과 같은 사실이다.
  - kogdt:Place ⊑ schema:Place 선언이 보류돼 있어 논리 모순은 아니다.
- 같은 축제 레코드에서 `event/…` 노드 4개가 따로 만들어진다.
  - 장소 노드와 잇는 술어가 없다.
  - 생성기 309행에서 장소 IRI 변수를 만들지만 쓰지 않는다.

## 6. 좌표

| 검사 | 결과 |
|---|---|
| RDF-21 범위 | 좌표가 있는 6,601곳 모두 위도 35.70~36.20, 경도 125.90~127.00 안. 어청도를 포함하는 느슨한 경계라 밖에 있어도 검토 대상일 뿐 오류로 단정하지 않는다 |
| RDF-22 좌표계 상태 | TourAPI 330 declared_wgs84 · 식품접객업 5,967과 주차장 175 assumed_wgs84_unverified · **무장애 음식점 129 없음**(ISS-05) |

## 7. 판정 노드의 안전 규칙

[04](04_source_value_reconciliation.md)의 값 대조와 별개로, 그래프가 확정하지 말아야 할 것을 확정하지 않았는지 따로 봤다.

| 검사 | 결과 |
|---|---|
| RDF-27 owl:sameAs | 0 |
| RDF-28 동일성 판정 | 47 모두 UNDECIDED |
| RDF-29 공간 관계 상태 | 8,499 모두 CANDIDATE |
| RDF-30 MET 판정 | 반려동물 명시 허용(PET_EXPLICIT_ALLOWED) 4건뿐 |
| RDF-31 무장애 원문 | MET으로 승격 0 |
| RDF-32 무장애 상세 | schema:amenityFeature 진술 0. 어휘표 22행 이슈사항 준수 |

**판정 노드 14,578개**

모두 무장애 원문·식품접객업 Y/N은 INDETERMINATE로 남아 있다.

| 원천 | 상태 · 사유 | 수 |
|---|---|---|
| 무장애 | INDETERMINATE · ACC_TEXT_PRESENT | 114 |
| 무장애 | NOT_COLLECTED | 1,260 |
| 무장애 | NO_INFORMATION | 642 |
| 식품접객업 | INDETERMINATE · 근접 주차 좌표계 미확인 | 3,711 |
| 식품접객업 | INDETERMINATE · 반려동물 Y/N 의미 미확인 | 409 |
| 식품접객업 | NO_INFORMATION · 근접 주차 후보 없음 | 2,256 |
| 식품접객업 | NO_INFORMATION · 반려동물 빈 값 | 5,566 |
| 주차장 | INDETERMINATE · 운영시간 일률값 | 176 |
| 반려동물 | MET | 4 |
| 반려동물 | NO_INFORMATION | 110 |
| TourAPI | INDETERMINATE · 근접 주차 | 202 |
| TourAPI | NO_INFORMATION · 근접 주차 | 128 |

## 8. 확인하지 못한 것

| 항목 | 이유 | 대신 한 것 | 필요한 것 |
|---|---|---|---|
| SHACL 형상 검증(RDF-26) | 저장소에 형상 파일이 없고 pyshacl이 설치돼 있지 않다 | 어휘표 ‘어휘 검증’ 시트의 정의역·치역·자료형 규칙으로 RDF-23~25를 검사 | 어휘표 79행과 계약 규칙을 옮긴 SHACL 형상. 이를 CI에서 돌린다(ISS-13) |
| 11-24 JSON-LD 표본(735트리플) | 다른 스냅숏 | 표본 안에서 정의되지 않은 경계 참조 2개가 현행 그래프에 있는지만 확인(RDF-34, 2/2 있음) | — |

## 9. 참고 — 식품접객업 주소 정밀도(RDF-33)

- 식품접객업 5,975곳의 schema:address는 모두 ‘전북특별자치도 군산시’다.
  - 원천 LOCP_ADDR가 시군구까지만 있다.
  - 원천에 충실한 값이고 어휘표 40행 비고와도 같다.
- 하지만 상세 주소가 아니다.
  - 그래서 동일성 후보 판단에서 주소를 비교할 수 없다([07](07_linkage_and_identity_candidates.md)).
