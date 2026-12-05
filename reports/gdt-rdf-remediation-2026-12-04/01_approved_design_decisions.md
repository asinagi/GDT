# 01 승인된 설계 결정과 구현 내용

요청서 §2의 추천안을 승인된 결정으로 보고 구현했다. 결정마다 무엇을 어디에 구현했고 무엇으로 확인했는지 적는다.
결정과 실제 구현이 어긋난 곳은 가장 보수적인 쪽으로 구현하고 [09_decision_exceptions.md](09_decision_exceptions.md)에 따로 적었다.

| 번호 | 결정 | 구현 | 확인 |
|---|---|---|---|
| D-01 | 우편번호는 `schema:PostalAddress` 노드에만 둔다. 장소 → `schema:address` → 주소 노드. 주소를 임의로 나누지 않는다 | 장소마다 `{장소 IRI}/address` 노드를 만들고 주소 원문을 그 노드의 `schema:name`(@ko)에 그대로 둔다. TourAPI 우편번호는 그 노드의 `schema:postalCode`. 장소에 직접 붙은 주소 문자열·우편번호는 없앴다 | V-ADDR-01~08, SHACL PlaceShape·PostalAddressShape |
| D-02 | 무장애 음식점 업종은 원천 값대로. 카페·제과점으로 추정하지 않는다 | `일반음식점` → `kogdt:food`. `휴게음식점·제과점`(등) → 원천이 묶어 둔 그대로 새 개념 `kogdt:rest_or_bakery`(상위 `kogdt:food`) | V-BF-01~03, 재감사 OUT-BF-CAT |
| D-03 | 주차장 데이터 기준일은 데이터셋 메타데이터다 | 장소 176곳의 `schema:dateModified`를 없애고 `dataset/PARKING-GUNSAN-20260417`에 `dcterms:modified "2026-04-17"^^xsd:date` 한 번 | V-PARK-01·02, 재감사 K-DATE |
| D-04 | 축제와 장소를 자동으로 잇지 않는다. 공식 근거 없는 축제 사실은 진술하지 않는다 | 축제 이벤트 노드에는 유형·식별자·이름·TourAPI 출처만 남겼다. 기간·설명·장소·이모지 14값은 진술하지 않는다. 일정을 추정하거나 웹에서 찾아 채우지 않았다 | V-FEST-01~06, SHACL FestivalEventShape |
| D-05 | 모든 장소에 `prov:Entity`를 일괄 선언하지 않는다 | 선언을 추가하지 않았다. 장소의 `prov:wasDerivedFrom` 6,614트리플은 그대로이고, PROV 기대 정의역 밖이라는 점은 위반이 아니라 추론 결과로 기록한다 | 재감사 RDF-23(PARTIAL로 유지) |
| D-06 | 식품접객업 포함 기준은 소재지 주소의 군산시. 그 밖은 보류·검토 | 정제 규칙에 ‘주소에 군산시가 없으면 `data/review/foodservice_scope_hold.csv`로 보류’ 추가. 현재 해당 행은 0(주소 비군산 2건은 앞 규칙인 폐업에서 빠진다) | V-FS-01~03(합성 행 시험 포함), 재감사 FS-14 |
| D-07 | IRI를 일괄 변경하지 않는다 | 장소·원천 레코드·후보·근접 관계·조건 판정의 IRI 집합이 수정 전과 같다. 새 IRI는 주소 노드와 개념 1개뿐 | V-KEEP-01~05 |

## 금지 사항 준수

| 금지 | 결과 | 확인 |
|---|---|---|
| 47쌍 후보 자동 병합 | 47쌍 모두 UNDECIDED, 사람 검토 기록 0건 | V-LNK-03·04·06 |
| `owl:sameAs` 신설 | 0건 | V-LNK-01 |
| 좌표계를 ‘확인됨’으로 승격 | TourAPI 밖에서 `declared_wgs84` 0건. 무장애 음식점 129곳은 `assumed_wgs84_unverified` | V-CRS-02, V-BF-04 |
| 주차장 운영시간 확정 | `openingHours` 계열 0건. 조건 판정(INDETERMINATE)으로만 | V-PARK-03 |
| 반려동물 동반 가능·무장애 충족 승격 | 무장애 MET 0, 식품접객업 반려동물 MET 0 | V-LNK-08 |
| 축제 일정 추정 | 진술 0, 웹 검색으로 보충하지 않음 | V-FEST-01·03 |
| 원천 파일 수정·삭제 | 수정 전 감사가 해시를 남긴 원천·정제·계약 파일이 바이트 그대로 | V-RAW-01 |

검사 ID는 `evidence/final_verification_results.csv`(V-…)와 `reaudit/checks/verification_results.md`(재감사)에 있다.
