# 03 의미 검토 대상 6,633트리플 분류

이전 재감사(RDF-23)는 “어휘가 기대하는 정의역 밖의 주어”를 가진 진술 6,633개를 PARTIAL로 남겼다.
이번에는 6,633개를 하나도 빼지 않고 술어 × 주어 유형 × 원천 × 생성 규칙으로 나눠 각각 무엇인지 판정했다.
전체 표는 `evidence/semantic_predicate_class_matrix.csv`, 계산은 `scripts/round2_checks.py`(R2-SEM-01~05)다.

## 1. 결론

| 분류 | 트리플 | 뜻 |
|---|---|---|
| 오류(값이 틀렸거나 형식 모순) | 0 | 6,633개 모두 값이 원천·계약과 같고, 형식 모순도 없다 |
| 합법적 모델링 | 6,614 | 장소·축제 노드의 `prov:wasDerivedFrom`. PROV의 정의역은 함의일 뿐 제약이 아니다 |
| 재정의 필요(팀 정책 결정) | 19 | TourAPI 행사·여행코스 5곳에 붙은 주소·좌표·전화. schema.org 권고 정의역 밖 |
| 미확인 | 0 | — |
| **합계** | **6,633** | R2-SEM-01 PASS |

2차 수정으로 같은 기준에 4개가 더해졌다(반려동물 특징 노드 → 판정 노드의 출처 연결). 같은 종류의 합법적 모델링이며, 숫자를 줄이려고 출처 연결을 빼지 않았다. 이전 기준으로 다시 세면 6,637이다.

## 2. 세 종류의 규칙을 구분한다

이전 검사는 성격이 다른 세 가지를 한 숫자로 합쳤다. 이번에 나눴다.

| 규칙 | 성격 | 어기면 | 이번 결과 |
|---|---|---|---|
| W3C 형식 의미론(RDFS·PROV-O) | `rdfs:domain`은 “이 술어의 주어는 이 클래스다”라는 **함의**다. 금지가 아니다. 함의 결과가 서로소 선언(`prov:Entity` ↔ `prov:Activity`)과 부딪힐 때만 모순이다 | 그래프가 논리적으로 모순 | 함의된 Entity 36,544개와 Activity 1개의 겹침 0 (RDF-23a, R2-SEM-03) |
| schema.org `domainIncludes` | 어떤 유형에 쓰기를 **권고**하는지 적은 것. 형식 제약이 아니다 | 검색엔진·검증 도구가 경고할 수 있음 | 권고 밖 19 (RDF-23) |
| 프로젝트 SHACL 형상 | 팀이 정한 구조 규칙. 실제로 위반을 판정한다 | 검증 실패 | 위반 0 · 경고 5 |

## 3. 분류표

| 술어 | 주어 유형 | 원천 | 생성 규칙 | 트리플 | 분류 |
|---|---|---|---|---|---|
| `prov:wasDerivedFrom` | Place + FoodEstablishment | 식품접객업 | 장소의 출처 = 기준 원천 레코드 | 5,889 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + Bakery | 식품접객업 | 같음 | 86 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + ParkingFacility | 주차장 | 같음 | 176 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + FoodEstablishment | TourAPI | 같음 | 125 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + TouristAttraction | TourAPI | 같음 | 115 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + Store | TourAPI | 같음 | 56 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + LodgingBusiness | TourAPI | 같음 | 29 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + Event | TourAPI | 같음 | 4 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + TouristTrip | TourAPI | 같음 | 1 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Place + FoodEstablishment | 무장애 음식점(보조) | 보조 원천 레코드 연결 | 129 | 합법적 모델링 |
| `prov:wasDerivedFrom` | Event (`event/…`) | 축제(보조) | 축제 이름의 출처(TourAPI 레코드) | 4 | 합법적 모델링 |
| **소계** | | | | **6,614** | |
| `schema:address` | Place + Event / TouristTrip | TourAPI | 정제본 주소 → 주소 노드 | 4 + 1 | 재정의 필요 |
| `schema:latitude` | Place + Event / TouristTrip | TourAPI | 정제본 좌표 | 4 + 1 | 재정의 필요 |
| `schema:longitude` | Place + Event / TouristTrip | TourAPI | 정제본 좌표 | 4 + 1 | 재정의 필요 |
| `schema:telephone` | Place + Event | TourAPI | 정제본 전화번호 | 4 | 재정의 필요 |
| **소계** | | | | **19** | |

## 4. 6,614개가 오류가 아닌 근거

1. 값이 맞다. 핵심 장소 6,481곳의 출처 연결은 모두 그 장소의 기준 원천 레코드 하나와 같다(R2-SEM-05). 무장애 음식점 129곳과 축제 4개의 출처도 입력 파일에서 다시 만든 기대값과 같다(전수 대조).
2. 출처 연결의 대상 6,805개가 모두 그래프에 유형과 함께 있다. 끊어진 출처가 없다(R2-SEM-04).
3. 형식 모순이 없다. `prov:wasDerivedFrom`의 정의역은 `prov:Entity`이므로 장소가 Entity로 함의된다. PROV에서 Entity는 물리적·개념적 사물 모두를 가리키므로 장소가 Entity인 것은 허용된다. Activity와 겹치지 않는다.
4. 남는 것은 표현 선택이다. 엄밀히는 “장소가 레코드에서 파생됐다”가 아니라 “장소에 대한 기술이 레코드에서 왔다”가 정확하다. 장소를 `prov:Entity`로 명시 선언하지 않는다는 1차 결정(D-05)을 유지했다. 바꾸려면 팀 결정이 필요하다.

상위 속성 선언을 반영하면서 `kogdt:anchorSourceRecord`(6,610)도 `prov:hadPrimarySource`를 거쳐 같은 함의를 갖게 됐다. 주어가 이미 `prov:wasDerivedFrom`으로 같은 함의를 받고 있어 새로 Entity가 되는 노드는 없다. 이 선언은 어휘표 ‘신규정의’ 시트가 요구한 것이고, 유지 여부는 어휘표 비고에 검토 대상으로 적어 두었다.

## 5. 19개가 정책 결정인 이유

TourAPI는 행사(contenttypeid 15) 4건과 여행코스(25) 1건을 다른 관광지와 같은 목록으로 준다. 생성기는 이들도 장소 노드로 만들고 어휘표 ‘클래스 매핑’대로 `schema:Event`·`schema:TouristTrip` 유형을 붙인다. 그 노드의 주소·좌표·전화는 원천 값 그대로지만 schema.org는 이 속성들을 Event·TouristTrip에 권고하지 않는다.

어휘표는 이 두 분류를 `NOT_PLACE`로, `kogdt:Place ⊑ schema:Place` 선언을 `DEFERRED`(보류)로 적어 두었다. 승인된 설계안이 없어서 고치지 않았다. 선택지는 `05_remaining_unknowns.md` U-01에 있다.

대상 5곳: `place/tourapi/3483210`, `1846797`, `2853719`, `3364857`(행사) · `2786998`(여행코스).

덧붙여, 행사 4건은 축제 보조 원천에도 있어 `event/{id}` 노드가 따로 있다. 같은 TourAPI 레코드를 가리키는 노드가 둘인 셈이다. 둘을 `owl:sameAs`로 잇지 않았고, 정리 방법도 같은 정책 결정에 묶여 있다.
