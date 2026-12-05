# 검사 결과표 (자동 생성)

- 생성: 2026-12-05 17:43:56 · 전체 418초 · 실행: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/run_all.py`
- 환경: {"python": "3.12.1", "platform": "Windows 11", "rdflib": "7.6.0", "openpyxl": "3.1.5"}
- 상태: PASS(분모 전부 기대대로) · FAIL(불일치 있음) · PARTIAL(일부만 확인 또는 의도 확인 필요) · NOT_VERIFIED(검증 수단·자료 없음) · INFO(측정값 기록)
- **검증할 수 없었던 것은 성공으로 세지 않는다.** NOT_VERIFIED는 이유와 필요한 증거를 함께 적었다.

## §1 입력 스냅숏 목록·해시 — `scripts/audit_inventory.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_inventory.py` · 41.1초 · PASS 4, INFO 2

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| INV-01 | 인벤토리 대상 파일 존재 | **PASS** | 74 | 74 있음 · 0 NOT FOUND |  | evidence/file_manifest.csv |
| INV-02 | 루트 사본 parking_gunsan_normalized.csv = data/normalized/parking_gunsan_normalized.csv | **PASS** | 1 | 같은 바이트 |  | evidence/file_manifest.csv |
| INV-02 | 루트 사본 국토교통부_전국 법정동_20260630.csv = data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv | **PASS** | 1 | 같은 바이트 |  | evidence/file_manifest.csv |
| INV-03 | 생성 manifest의 입력·출력 해시 = 현재 파일 | **PASS** | 32 | 32/32 일치 | 32/32 | evidence/generator_manifest_hash_check.csv |
| INV-04 | 생성 manifest 트리플 수 | **INFO** |  | 480811 |  | data/jsonld/manifest.json |
| INV-05 | 감사 시점 저장소 HEAD | **INFO** |  | c395c2d |  |  |

## §5 P1-A RDF 해석·IRI·자료형·참조 무결성 — `scripts/audit_rdf_integrity.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_rdf_integrity.py` · 272.0초 · PASS 30, INFO 5

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| RDF-01 | Turtle 해석 | **PASS** |  | 480,811 트리플, 17초 |  | data/rdf/gdt.ttl |
| RDF-02 | JSON-LD 해석 | **PASS** |  | 480,811 트리플, 19초 |  | data/entities.json |
| RDF-03 | JSON-LD ≡ Turtle (같은 2026-12-01 스냅숏) | **PASS** | 480,811 | 트리플 집합 비교(빈 노드 0): Turtle에만 0 · JSON-LD에만 0 | 동일 |  |
| RDF-04 | 빈 노드 수 | **PASS** |  | Turtle 0 · JSON-LD 0 |  |  |
| RDF-05 | rdflib ill_typed 리터럴 | **PASS** | 480811 | 0 | 0 |  |
| RDF-06 | JSON-LD @graph 노드 @id 중복 | **PASS** | 49769 | 0 | 0 |  |
| RDF-07 | kogdt:Place 노드 | **INFO** |  | 6,610 = foodservice 5975 + tourapi 330 + parking 176 + barrierfree 129 |  |  |
| RDF-08 | 장소마다 schema 클래스 1개 이상 | **PASS** | 6610 | 6610 | 6610 |  |
| RDF-09 | 장소이면서 schema:Event/TouristTrip | **PASS** | 6610 | 0 | 0 |  |
| RDF-11 | 술어별 값 형태가 주어 유형마다 한 가지 | **PASS** | 74 | 74/74 |  |  |
| RDF-12 | 형식 붙은 리터럴의 어휘 형식(xsd:date·dateTime·decimal·integer·boolean·anyURI) | **PASS** | 60874 | 0 | 0 |  |
| RDF-13 | 시간대 없는 xsd:dateTime | **INFO** |  | 804 |  |  |
| RDF-14 | 리터럴의 구 네임스페이스·예시값·자리값 문자열(계약 코드로 확인된 것 제외) | **PASS** | 17 | 설명 안 되는 것 0 · 계약 코드로 확인 17 | 설명 안 되는 것 0 | data/metadata/k5_category_skos_map.csv |
| RDF-15 | IRI에 example.org·localhost·file:·urn:jdt·http://schema.org·공백 없음 | **PASS** | 480811 | 0 | 0 | evidence/rdf_iri_namespaces.csv |
| RDF-16 | schema.org 표기(https만) | **PASS** |  | http://schema.org 0 | 0 |  |
| RDF-17 | JSON-LD @context의 @base·kogdt·schema | **PASS** |  | @base=https://knowledgemap.kr/kogdt/ kogdt=https://knowledgemap.kr/kogdt/def/ schema=https://schema.org/ |  |  |
| RDF-18 | 내부 IRI 참조의 대상 정의 | **PASS** | 258588 | 0 | 0 |  |
| RDF-19 | kogdt 술어·클래스가 그래프 안 온톨로지에 선언 | **PASS** | 48 | 48/48 |  |  |
| RDF-20 | 개념 IRI(concept/…, 분류 def/…)가 skos:Concept | **PASS** | 82 | 0 | 0 |  |
| RDF-21 | 좌표 범위(국내·군산 외곽 사각형) | **PASS** | 6601 | 사각형 밖 0 |  |  |
| RDF-22 | 좌표가 있는 장소의 좌표계 상태(crsStatus) 진술 | **PASS** | 6601 | crsStatus 없음 0 |  |  |
| RDF-23a | W3C 형식 검사: RDFS 함의로 얻은 prov:Entity ∩ prov:Activity = ∅ (PROV-O 서로소) | **PASS** | 36546 | 겹침 0 · 함의된 Entity 36,545(유형 선언 29,926 + 함의만 6,619) · Activity 1 | 겹침 0 | evidence/rdf_domain_range.csv |
| RDF-23b | PROV 정의역 함의: 유형 선언 없이 prov:Entity로 함의되는 주어의 진술(기록) | **INFO** | 480811 | 6,619트리플 |  | evidence/rdf_domain_range.csv |
| RDF-23 | schema.org 권고 정의역(domainIncludes) 안의 주어 | **PASS** | 480811 | 권고 정의역 밖 0트리플 (schema 0 · 기타 0) — 이전 집계 6,619 = PROV 함의 6,619 + 이 값 | 0 | evidence/rdf_domain_range.csv |
| RDF-24 | 어휘표 기대 치역 안의 값 | **PASS** | 480811 | 0 | 0 | evidence/rdf_domain_range.csv |
| RDF-25 | kogdt 용어의 Object/Datatype·SKOS·자료형 규칙 | **PASS** | 41 | 0 |  |  |
| RDF-26 | SHACL 형상 검증(pyshacl, 추론 없음) | **PASS** | 형상 13개 · 트리플 480,811 | 위반 0 · 경고 5 | 위반 0 | evidence/shacl_results.csv |
| RDF-27 | owl:sameAs 없음 | **PASS** | 480811 | 0 | 0 |  |
| RDF-28 | 동일성 판정이 모두 UNDECIDED | **PASS** | 47 | {'UNDECIDED': 47} |  |  |
| RDF-29 | 공간 관계 상태가 모두 CANDIDATE | **PASS** | 8499 | {'CANDIDATE': 8499} |  |  |
| RDF-30 | MET 판정은 명시적 원천 근거에서만 | **PASS** | 14578 | pettour/PET_EXPLICIT_ALLOWED 4 |  |  |
| RDF-31 | 무장애 원문 텍스트를 MET로 승격하지 않음 | **PASS** |  | 0 | 0 |  |
| RDF-32 | 무장애 상세를 schema:amenityFeature로 진술하지 않음(어휘표 이슈사항 행 22) | **PASS** |  | 0 | 0 |  |
| RDF-33 | 식품접객업 schema:address의 정밀도 | **INFO** | 5975 | 'https://knowledgemap.kr/kogdt/place/foodservice/2025001000255733/address' 1; 'https://knowledgemap.kr/kogdt/place/foodservice/2025001000059164/address' 1; 'https://knowledgemap.kr/kogdt/place/foodservice/2005001002179855/address' 1 |  |  |
| RDF-34 | 11-24 표본의 경계 참조(표본 안에 정의 없음)를 전체 그래프에서 다시 확인 | **INFO** | 2 | 전체 그래프에 있음 2 · 없음 0 |  |  |

## §3 P0-B 원천 → 정제 → RDF 값 대조 — `scripts/audit_source_values.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_source_values.py` · 33.9초 · PASS 81, INFO 1

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| SRC-00 | 원천값 대조 행 수(전체) | **INFO** |  | 142,542 행 · MATCH 142,050, OMITTED_OK 492 |  | evidence/source_value_checks_all.csv.gz |
| T-ID | [행 1] contentid → kogdt:sourceId | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-NAME-P | [행 2] title → 장소 schema:name | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-NAME-R | [행 2] title → 원천 레코드 schema:name | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-ADDR | [행 3] addr1+addr2 → schema:address | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-ZIP | [행 4] zipcode → schema:postalCode | **PASS** | 330 | MATCH 329, OMITTED_OK 1 |  | evidence/source_check_coverage.csv |
| T-TEL | [행 5] tel → schema:telephone | **PASS** | 330 | MATCH 4, OMITTED_OK 326 |  | evidence/source_check_coverage.csv |
| T-LAT | [행 6] mapy → schema:latitude | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-LNG | [행 6] mapx → schema:longitude | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-ADMIN | [행 7] 주소 판정 → kogdt:inAdminArea | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-CAT | [행 8] contenttypeid → kogdt:category | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-CLASS | [행 8] contenttypeid → rdf:type schema 클래스 | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-CREATED | [행 11] createdtime → dcterms:created | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-MODIFIED | [행 12] modifiedtime → dcterms:modified | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-CRS | [행 15] 좌표 판정 → kogdt:crsStatus | **PASS** | 330 | MATCH 330 |  | evidence/source_check_coverage.csv |
| T-SCOPE | [행 1] 원천에 있으나 정제 범위 밖 TourAPI 항목이 그래프에 없어야 함 | **PASS** | 1 | OMITTED_OK 1 |  | evidence/source_check_coverage.csv |
| A-LINK | [행 20] contentid → TourAPI 장소 kogdt:hasSourceRecord | **PASS** | 72 | MATCH 72 |  | evidence/source_check_coverage.csv |
| A-NAME | [행 21] title → 원천 레코드 schema:name | **PASS** | 72 | MATCH 72 |  | evidence/source_check_coverage.csv |
| A-CREATED | [행 23] createdtime → dcterms:created | **PASS** | 72 | MATCH 72 |  | evidence/source_check_coverage.csv |
| A-MODIFIED | [행 23] modifiedtime → dcterms:modified | **PASS** | 72 | MATCH 72 |  | evidence/source_check_coverage.csv |
| A-DETAIL | [행 24] 상세 수집 여부 → 무장애 판정 kogdt:reasonCode | **PASS** | 72 | MATCH 72 |  | evidence/source_check_coverage.csv |
| A-OBS | [행 22] 무장애 상세 원문 → 관측 raw_value → kogdt:ConditionAssertion(상태·사유) | **PASS** | 756 | MATCH 756 |  | evidence/source_check_coverage.csv |
| P-TYPE | [행 31] acmpyTypeCd → 반려동물 판정 상태·한정 | **PASS** | 4 | MATCH 4 |  | evidence/source_check_coverage.csv |
| P-STATUS | [행 33] 조회 결과 status → 반려동물 판정 사유 | **PASS** | 110 | MATCH 110 |  | evidence/source_check_coverage.csv |
| F-PET | [행 44] PET_OUTIN_YN → 반려동물 판정 | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| K-HOURS | [행 59] 운영시각 → 운영시간 판정 | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| X-PARKOBS | [행 (범위 밖)] 근접 주차장 후보 수 → 공영주차장 300m 판정(계약 계산값) | **PASS** | 6297 | MATCH 6297 |  | evidence/source_check_coverage.csv |
| COND-COUNT | [행 (범위 밖)] RDF 판정 노드 = 계약 명시 판정(관측 1건 이상) | **PASS** | 1 | MATCH 1 |  | evidence/source_check_coverage.csv |
| P-LINK | [행 30] contentid → TourAPI 장소 kogdt:hasSourceRecord | **PASS** | 114 | MATCH 114 |  | evidence/source_check_coverage.csv |
| P-DESC | [행 32] acmpyPsblCpam·acmpyNeedMtr·etcAcmpyInfo → schema:description | **PASS** | 114 | MATCH 2, OMITTED_OK 112 |  | evidence/source_check_coverage.csv |
| P-NAME | [행 (어휘표 없음)] 반려동물 원천 레코드 schema:name(원천에 제목 없음 — TourAPI 제목) | **PASS** | 114 | MATCH 114 |  | evidence/source_check_coverage.csv |
| F-ID | [행 36] BSN_LCNS_LEDG_NO → kogdt:sourceId | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-LCNS | [행 37] LCNS_NO → schema:identifier → PropertyValue | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-NAME-P | [행 38] BSSH_NM → 장소 schema:name | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-NAME-R | [행 38] BSSH_NM → 원천 레코드 schema:name | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-CAT | [행 39] INDUTY_NM → kogdt:category | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-CLASS | [행 39] INDUTY_NM → rdf:type | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-ADDR | [행 40] LOCP_ADDR → schema:address | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-LAT | [행 41] SITE_Y → schema:latitude | **PASS** | 5975 | MATCH 5967, OMITTED_OK 8 |  | evidence/source_check_coverage.csv |
| F-LNG | [행 41] SITE_X → schema:longitude | **PASS** | 5975 | MATCH 5967, OMITTED_OK 8 |  | evidence/source_check_coverage.csv |
| F-LDATE | [행 42] PRMS_DT → kogdt:licenseDate | **PASS** | 5975 | MATCH 5975 |  | evidence/source_check_coverage.csv |
| F-CRS | [행 (어휘표 없음)] 좌표 → kogdt:crsStatus(선언 미확인) | **PASS** | 5975 | MATCH 5967, OMITTED_OK 8 |  | evidence/source_check_coverage.csv |
| K-ID | [행 51] parking_id → kogdt:sourceId | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-NID | [행 52] 주차장관리번호 → kogdt:sourceNaturalId | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-NAME | [행 53] 주차장명 → schema:name | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-ADDR | [행 54] 소재지주소 → schema:address | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-LAT | [행 55] 위도 → schema:latitude | **PASS** | 176 | MATCH 175, OMITTED_OK 1 |  | evidence/source_check_coverage.csv |
| K-LNG | [행 55] 경도 → schema:longitude | **PASS** | 176 | MATCH 175, OMITTED_OK 1 |  | evidence/source_check_coverage.csv |
| K-CAT | [행 56] 주차장유형 → kogdt:category | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-CLASS | [행 56] 주차장유형 → rdf:type | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-CAP | [행 58] 주차구획수 → schema:additionalProperty → PropertyValue | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-FEE | [행 60] 요금정보 → schema:isAccessibleForFree | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-DIS | [행 65] 장애인전용주차구역보유여부 → schema:amenityFeature → LocationFeatureSpecification | **PASS** | 176 | MATCH 174, OMITTED_OK 2 |  | evidence/source_check_coverage.csv |
| K-DATE | [행 66] 데이터기준일자 → schema:dateModified | **PASS** | 176 | MATCH 176 |  | evidence/source_check_coverage.csv |
| K-CRS | [행 (어휘표 없음)] 좌표 → kogdt:crsStatus | **PASS** | 176 | MATCH 175, OMITTED_OK 1 |  | evidence/source_check_coverage.csv |
| B-CODE | [행 69] 법정동코드 → kogdt:AdminArea admin/{code} · dcterms:identifier | **PASS** | 141 | MATCH 141 |  | evidence/source_check_coverage.csv |
| B-NAME | [행 70] 시도·시군구·읍면동·리명 → schema:name | **PASS** | 141 | MATCH 141 |  | evidence/source_check_coverage.csv |
| B-PARENT | [행 71] 코드 구조 → schema:containedInPlace | **PASS** | 141 | MATCH 140, OMITTED_OK 1 |  | evidence/source_check_coverage.csv |
| B-CREATED | [행 72] 생성일자 → dcterms:created | **PASS** | 141 | MATCH 141 |  | evidence/source_check_coverage.csv |
| C-ID | [행 73] dataset_id → dataset/{id} dcterms:identifier | **PASS** | 7 | MATCH 7 |  | evidence/source_check_coverage.csv |
| C-TITLE | [행 74] title → schema:name | **PASS** | 7 | MATCH 7 |  | evidence/source_check_coverage.csv |
| C-PUB | [행 75] provider → schema:publisher → Organization schema:name | **PASS** | 7 | MATCH 7 |  | evidence/source_check_coverage.csv |
| C-URL | [행 77] portal_url → schema:url(xsd:anyURI, URL 형식일 때만) | **PASS** | 7 | MATCH 5, OMITTED_OK 2 |  | evidence/source_check_coverage.csv |
| C-PARTOF | [행 73] 원천 레코드 dcterms:isPartOf = 계약 dataset_id | **PASS** | 6667 | MATCH 6667 |  | evidence/source_check_coverage.csv |
| SR-ROWID | [행 (어휘표 없음)] kogdt:cleanRowId = 정제 행 content_id | **PASS** | 6667 | MATCH 6667 |  | evidence/source_check_coverage.csv |
| SR-SHA1 | [행 (어휘표 없음)] kogdt:cleanRowSha1 = 정제 행 해시 | **PASS** | 6667 | MATCH 6667 |  | evidence/source_check_coverage.csv |
| SR-NID | [행 (어휘표 없음)] kogdt:sourceNaturalId = 계약 source_natural_id | **PASS** | 6667 | MATCH 6667 |  | evidence/source_check_coverage.csv |
| SR-ART | [행 (어휘표 없음)] prov:wasDerivedFrom = 정제 파일 산출물 | **PASS** | 6667 | MATCH 6667 |  | evidence/source_check_coverage.csv |
| OUT-BF-SEL | [행 (어휘표 없음)] 보조 원천 243행 중 그래프에 넣을 행 선별 | **PASS** | 243 | MATCH 243 |  | evidence/source_check_coverage.csv |
| OUT-BF-NAME | [행 (어휘표 없음)] faclNm → schema:name | **PASS** | 129 | MATCH 129 |  | evidence/source_check_coverage.csv |
| OUT-BF-ADDR | [행 (어휘표 없음)] lcMnad → schema:address | **PASS** | 129 | MATCH 129 |  | evidence/source_check_coverage.csv |
| OUT-BF-LAT | [행 (어휘표 없음)] faclLat → schema:latitude | **PASS** | 129 | MATCH 129 |  | evidence/source_check_coverage.csv |
| OUT-BF-LNG | [행 (어휘표 없음)] faclLng → schema:longitude | **PASS** | 129 | MATCH 129 |  | evidence/source_check_coverage.csv |
| OUT-BF-CAT | [행 (어휘표 없음)] faclTyCd → kogdt:category(원천 업종 값 그대로) | **PASS** | 129 | MATCH 129 |  | evidence/source_check_coverage.csv |
| OUT-BF-CRS | [행 (어휘표 없음)] 좌표계 상태 | **PASS** | 129 | MATCH 129 |  | evidence/source_check_coverage.csv |
| OUT-FEST-NAME | [행 (어휘표 없음)] 축제 name → schema:name(TourAPI 제목과 대조) | **PASS** | 4 | MATCH 4 |  | evidence/source_check_coverage.csv |
| OUT-FEST-PROV | [행 (어휘표 없음)] 축제 → prov:wasDerivedFrom TourAPI 원천 레코드 | **PASS** | 4 | MATCH 4 |  | evidence/source_check_coverage.csv |
| OUT-FEST-LOC | [행 (어휘표 없음)] 축제 → schema:location = 같은 TourAPI 레코드(유형 15)의 장소 노드 | **PASS** | 4 | MATCH 4 |  | evidence/source_check_coverage.csv |
| OUT-FEST-FACT | [행 (어휘표 없음)] start·end·desc·venue·emoji는 공식 원천이 없어 진술하지 않는다(schema:startDate·endDate·description·location·disambiguatingDescription 부재 확인) | **PASS** | 20 | OMITTED_OK 20 |  | evidence/source_check_coverage.csv |
| REL-DIST | [행 (어휘표 없음)] kogdt:distanceM = 하버사인 재계산(두 장소 RDF 좌표) | **PASS** | 8499 | MATCH 8499 |  | evidence/source_check_coverage.csv |
| REL-RADIUS | [행 (어휘표 없음)] 거리 ≤ kogdt:radiusM | **PASS** | 8499 | MATCH 8499 |  | evidence/source_check_coverage.csv |
| REL-RANK | [행 (어휘표 없음)] 주어 장소별 rank = 거리 순위 | **PASS** | 3913 | MATCH 3913 |  | evidence/source_check_coverage.csv |

## §3b 행정구역 판정 독립 재도출(2차 점검 추가) — `scripts/audit_admin_rederive.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_admin_rederive.py` · 2.9초 · INFO 3, PASS 2

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| ADM-01 | 주소 → 법정동 독립 재도출 = 정제본 area_code (5개 정제본 전 행) | **PASS** | 6667 | 6667 | 6667 | evidence/admin_rederivation.csv |
| ADM-02 | 독립 재도출 = 그래프 kogdt:inAdminArea (핵심 장소 전부, 없음도 비교) | **PASS** | 6481 | 6481 | 6481 | evidence/admin_rederivation.csv |
| ADM-03 | 재도출 수준 분포(기록) | **INFO** | 6667 | sigungu 6135 · dong 373 · eupmyeon 96 · ri 63 |  |  |
| ADM-05 | R04f 원천 법정동 코드로 시군구를 정한 행(기록) | **INFO** | 6667 | 1행: tourapi:2929425 |  |  |
| ADM-04 | 코드를 주지 못한 행(기록) | **INFO** | 6667 | 0행:  |  |  |

## §2 P0-A 매핑어휘표 79행 ↔ 실제 RDF — `scripts/audit_mapping.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_mapping.py` · 5.5초 · PASS 10, INFO 4

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| MAP-01 | 어휘표 번호 행 수 | **PASS** | 매핑어휘표 시트 | 79 | 79 | evidence/mapping_79_rows.csv |
| MAP-02 | 설계 어휘가 측정 명세에서 빠짐 없이 측정됨 | **PASS** | 설계 어휘 | 누락 0 | 누락 0 | evidence/mapping_79_rows.csv |
| MAP-03 | 실제 생성 상태 분포(데이터셋 귀속·값 일치 기준) | **INFO** | 79 | GENERATED 45, NOT_GENERATED 30, AS_CONDITION 2, VALUE_ELSEWHERE 2 |  | evidence/mapping_79_rows.csv |
| MAP-04 | 설계 어휘로 생성된 행(GENERATED·PARTIAL) = 어휘표가 반영으로 적은 행 | **PASS** | 79 | 생성 45 · O열 반영됨 44 · O열 분포 반영됨 44, — 21, 비고 참조 12, 미반영 2 | 불변식(고정 수치 아님) | evidence/mapping_79_rows.csv |
| MAP-04b | 설계 어휘 없이 조건 판정으로만 들어간 행(기존 보고는 '생성 안 됨'으로 셈) | **INFO** | 79 | 2행: 25(detail.<항목 28개, 판정 756), 65(운영요일·운영시각 (평일운, 판정 176) |  | evidence/mapping_79_rows.csv |
| MAP-05 | O열(반영됨/미반영)만으로 본 기재≠실제 | **PASS** | O열이 반영됨·미반영인 46행 | 0 | 0 | evidence/mapping_prior_rules_compare.csv |
| MAP-06 | 12-04 뷰어 화면 데이터(D-2)의 불일치 목록과 같은 행인가 | **PASS** | 0 | 차이 [] · 뷰어 목록 0행 | 차이 없음 | evidence/mapping_prior_rules_compare.csv |
| MAP-07 | 12-03 화면 데이터(matrix.js)의 불일치 표시 행 | **INFO** | 12-03 화면 데이터 matrix.js | 0행 · 이 감사에만 없는 행 [] · 12-03에 없는 행 [] |  | evidence/mapping_prior_rules_compare.csv |
| MAP-08 | 비고의 '그래프:' 문장과 부분 생성까지 넣은 불일치(확장) | **PASS** | 79 | 0행 =  |  | evidence/mapping_discrepancies.csv |
| MAP-09 | naive 판정(술어가 그래프 어딘가에 있음)이 틀리는 행 | **INFO** | 79 | 11(skos:notation), 12(skos:notation), 50(dcterms:created), 51(dcterms:modified), 52(schema:telephone), 69(schema:telephone) |  | evidence/mapping_79_rows.csv |
| MAP-10 | 생성기 manifest의 자기 기술(workbook_graph_reflection)과 어휘표 O열·실제 생성 상태의 차이 | **PASS** | 79 | 0행  | 0 | evidence/mapping_generator_manifest_compare.csv |
| MAP-11 | 생성된 행 중 원천 대조 안 된 행 | **PASS** | 47 | 0 | 0 | evidence/mapping_coverage.csv |
| MAP-12 | 생성된 행 중 원천 대조 불일치 행 | **PASS** | 47 | 0 | 0 | evidence/source_check_coverage.csv |
| MAP-13 | 어휘표 ⊑ 상위 선언이 그래프 어휘에 있음 | **PASS** | 10 | 10 | 10 | evidence/mapping_79_rows.csv |

## §4 P0-C 식품접객업 18,404 ↔ 18,402 — `scripts/audit_foodservice_rows.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_foodservice_rows.py` · 40.0초 · PASS 12, INFO 2

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| FS-01 | 군산 원천 행·고유 키 | **PASS** | data/raw/foodservice/foodservice_gunsan_raw.csv | 행 18404 · 고유 키 18404 | 18,404 · 18,404 | evidence/foodservice_file_counts.csv |
| FS-02 | 필터 기록 파일(18,402) 행·고유 키 | **PASS** | data/filtered/gunsan/foodservice_gunsan.csv | 18402 | 18402 | evidence/foodservice_file_counts.csv |
| FS-03 | 전국 원천에서 '주소 또는 기관명에 군산시' 재현 = 군산 원천 키 집합 | **PASS** | 전국 원천 3,160,064행 | 재현 18404 · 차이 0 | 18,404 · 차이 0 | evidence/foodservice_row_difference.csv |
| FS-04 | 전국 원천에서 '주소에 군산시'만 재현 | **INFO** | 전국 원천 3,160,064행 | 18402 |  | evidence/foodservice_row_difference.csv |
| FS-05 | 전국 정규화에서 필터 규칙(address에 '군산시') 재현 = 필터 기록 키 집합 | **PASS** | 전국 정규화 3,160,064행 | 재현 18402 · 차이 0 | 18,402 · 차이 0 | evidence/foodservice_row_difference.csv |
| FS-06 | 군산 원천 − 필터 기록(키 차집합) | **INFO** | 키 집합 | 2건: 2008001002180781, 2020001000468284 · 반대 방향 0건 |  | evidence/foodservice_row_difference.csv |
| FS-07 | 18,404 = 정제 5,975 + 폐업 12,051 + 업종 밖 378(서로소·합집합) | **PASS** | 18404 | 5975 + 12051 + 378 = 18404 · 서로소 True · 합집합=원천 True · R01 0 · R06 0 | 5,975 + 12,051 + 378 = 18,404 | evidence/foodservice_partition.csv |
| FS-08 | 정제 규칙 독립 재현(키 집합 일치) | **PASS** | 6단계 | 군산 원천 18404, PK 결측(R01) 0, 폐업(SCOPE_closed) 12051, 업종 밖(SCOPE_induty) 378, 같은 PK 앞 행(R06) 0, 정제본(clean) 5975 |  | evidence/foodservice_partition.csv |
| FS-09 | 그래프 식품접객업 장소·원천 레코드 = 정제본 키 | **PASS** | 5975 | 장소 5975 · 원천 레코드 5975 · 차이 0/0 | 5,975 · 차이 0 | evidence/foodservice_partition.csv |
| FS-10 | 차집합 2건 = 군산 원천 중 주소에 군산시 없는 행(키로 동일성 확인) | **PASS** | 키 집합 | 차집합 ['2008001002180781', '2020001000468284'] · 주소 비군산 ['2008001002180781', '2020001000468284'] | 같은 2건 | evidence/foodservice_row_difference.csv |
| FS-11 | 차이 2건의 최종 상태 | **PASS** | 2 | SCOPE_closed 2 · 정제본 0 · 그래프 0 | 정제본·그래프에 없어야 함(군산 밖) | evidence/foodservice_row_difference.csv |
| FS-12 | 계약 source_records(foodservice) = 정제본 키 | **PASS** | 5975 | 5975 · 차이 0 | 5,975 | evidence/foodservice_file_counts.csv |
| FS-13 | normalized/foodservice_gunsan_normalized.csv(10-06) = 정제본 키 | **PASS** | 5975 | 5975 · 차이 0 |  | evidence/foodservice_file_counts.csv |
| FS-14 | 주소 범위 규칙: 정제본에 주소 비군산 행 0 · 보류 파일 = 규칙 재현 결과 | **PASS** | 5975 | 정제본 주소 비군산 0 · 보류 파일 0행 · 재현 보류 0행 · 주소 비군산 원천 2건 중 폐업 아닌 행 0 | 정제본 0 · 보류 파일 = 재현 | evidence/foodservice_row_difference.csv |

## §6 P1-B 연결 유형·동일성 후보 47쌍 — `scripts/audit_linkage.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_linkage.py` · 4.6초 · PASS 13, INFO 5

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| LNK-01 | 확정 원천 연결(기준 아닌 hasSourceRecord) 수 / 장소 수 | **PASS** | 장소 6610 | 186 연결 / 160 장소 (무장애 72, 반려동물 114) | 186 / 160 | evidence/source_links_186.csv |
| LNK-02 | TourAPI 330곳 연결 조합 | **PASS** | 330 | 없음 170 · 반려동물만 88 · 무장애만 46 · 둘 다 26 | 170/88/46/26 | evidence/source_links_186.csv |
| LNK-03 | 연결 근거 = 같은 contentid(ID_RULE) | **PASS** | 186 | 186 · 계약 근거 {('SHARED_CONTENT_ID', 'ID_RULE'): 186} | 186 | evidence/source_links_186.csv |
| LNK-04 | 무장애 연결 72건의 이름 일치(보조 근거) | **PASS** | 72 | 72 | 72 | evidence/source_links_186.csv |
| LNK-05 | 동일성 후보 수·결정 | **PASS** | 47 | 47 · {'UNDECIDED': 47} | 47 · UNDECIDED 47 | evidence/match_candidates_47_review.csv |
| LNK-06 | 후보 거리 재계산 — 원천 좌표(반올림 전) 하버사인을 0.1 m로 반올림 = 저장값 | **PASS** | 47 | 47 | 47 | evidence/match_candidates_47_review.csv |
| LNK-06b | 같은 후보 거리를 RDF 좌표(소수 6자리)로 재계산 — 차이가 반올림 오차 상한 안 | **PASS** | 47 | 최대 차 0.120 m · 상한 0.195 m 초과 0건 | ≤ 0.195 m | evidence/match_candidates_47_review.csv |
| LNK-07 | 이름 유사도(저장값 vs 이 감사 재계산) | **INFO** | 47 | 저장 1.0 40 · 재계산 1.0 32 · 정규화 이름 같음 32 |  | evidence/match_candidates_47_review.csv |
| LNK-08 | 미확정 세 이유(주소 비교 불가·좌표계 미확인·법정동 비교 불가)가 47쌍 모두에 해당 | **PASS** | 47 | 셋 다 47 · 조합 {(True, True, True): 47} | 47 | evidence/match_candidates_47_review.csv |
| LNK-09 | 검토 이력·결정 근거 | **PASS** | 47 | 검토 기록 0 · match_reviews.csv 행 0 · decision_source {'NONE': 47} | 검토 0 · NONE | evidence/match_candidates_47_review.csv |
| LNK-10 | ambiguous 표시 근거 | **INFO** | 47 | 저장 true 1 · 47쌍 안에서 한쪽이 겹치는 후보 0 · true인 후보: a59e81269264c1ff 같은 이름 식품접객업 2곳(500 m 안 2) · name_exact+distance_2m+ambiguous(2nd_score=100,name=새만금횟집) |  | evidence/match_candidates_47_review.csv |
| LNK-11 | 공간 관계 수·상태 | **PASS** | 8499 | 8499 · {('NEARBY_PARKING', 'CANDIDATE', 'crs_unverified'): 8499} · 주어 {'foodservice': 8043, 'tourapi': 456} · 목적 {'parking': 8499} | 8,499 · 전부 CANDIDATE | evidence/spatial_relation_profile.csv |
| LNK-12 | 관계 evidence 문구의 순위가 rank와 같음 | **PASS** | 8499 | 불일치 0 | 0 | evidence/spatial_relation_profile.csv |
| LNK-13 | 300m 공영주차장 조건의 관측값 = 그 장소의 공간 관계 수 | **PASS** | 6297 | 불일치 0 · {('NO_INFORMATION', 'PARKING_NO_CANDIDATE', '관계 없음', '관측 후보 수=관계 수', '최단거리=최소 distanceM'): 2384, ('INDETERMINATE', 'PARKING_CANDIDATE_CRS_UNVERIFIED', '관계 있음', '관측 후보 수=관계 수', '최단거리=최소 distanceM'): 3913} | 0 | evidence/spatial_relation_profile.csv |
| LNK-14 | owl:sameAs·장소↔장소 직접 연결 | **PASS** | 장소 6610 | sameAs 0 · 직접 0 {} | 0 · 0 | evidence/entity_link_types.csv |
| LNK-15 | 연결 요소 — 허브 포함(모든 IRI 연결) | **INFO** | 장소 6610 | 요소 1 · 고립 장소 0 · 2곳 이상 요소 1 · 최대 6610곳 |  | evidence/connected_components.csv |
| LNK-16 | 연결 요소 — 허브 제외(행정구역·개념·데이터셋·산출물 노드 제외) | **INFO** | 장소 6610 | 요소 2558 · 고립 장소 2510 · 2곳 이상 요소 48 · 최대 3159곳 |  | evidence/connected_components.csv |
| LNK-17 | 연결 요소 — 개체 연결만(원천 연결·후보·공간 관계) | **INFO** | 장소 6610 | 요소 2558 · 고립 장소 2510 · 2곳 이상 요소 48 · 최대 3159곳 |  | evidence/connected_components.csv |

## §7 P2 12-04 뷰어 수치·문구 — `scripts/audit_viewer_claims.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/audit_viewer_claims.py` · 3.2초 · PASS 2

| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |
|---|---|---|---|---|---|---|
| VW-01 | 뷰어 수치·문구 대조 | **PASS** | 15 | CONSISTENT 13, CONSISTENT_WITH_NOTE 2 |  | evidence/viewer_corrections.csv |
| VW-02 | 뷰어 핵심 수치(170/88/46/26·186·0·47·8,499·18,404 분할·후보 47 상세)가 독립 결과와 같음 | **PASS** | 수치 항목 | INCORRECT 0 | 0 | evidence/viewer_corrections.csv |

## 자동 테스트 — `scripts/test_audit_rules.py`

재현: `py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/reaudit/scripts/test_audit_rules.py` · 종료 코드 0 · Ran 14 tests in 0.085s  OK

규칙 단위 테스트 9개(정규화·날짜·HTML·좌표 반올림·하버사인·어휘 파싱·기재 판정·CURIE·경로 차단) + 결론 회귀 테스트 5개.

## 합계

PASS 154, INFO 22

## 감사 스크립트 해시

| 파일 | SHA-256 |
|---|---|
| scripts/_common.py | `63ae3f9d1081c3b3a62a4e2241fb3c29781285451a1fac7a44628037b2428f65` |
| scripts/audit_admin_rederive.py | `f601ae37029626b604a992122c9db930eeb3593c789b014748bf9fb82c959618` |
| scripts/audit_foodservice_rows.py | `c62d806e56478bc0458db2c4b1e2b1d4021c7b88e190aa7a16c0af1b7178297c` |
| scripts/audit_inventory.py | `6d09ae37e00550f22d12cde2ffa1759fd75f8edf9927df8e477bc5120895e1aa` |
| scripts/audit_linkage.py | `0c25487d60696cefb3d02f8ff0245782c30dac815dfad87bc962baef5a8a7ab4` |
| scripts/audit_mapping.py | `05ca60b01971661b1dc87c8c72fec9a708d232f428b23514f2eb75a0adc28cbb` |
| scripts/audit_rdf_integrity.py | `c1f621a3679a374386a7d199512a74de38ced53e5ceb63a23888df4f0ecfaabc` |
| scripts/audit_source_values.py | `e3562a810ec03e88f6c6292089b08678e318accb83eaeb2a4f209c0e8a3c91e8` |
| scripts/audit_viewer_claims.py | `238b183a94226b34c8091140b42a1e04f70e3147e617a3a18c49b7aacc6fdb99` |
| scripts/run_all.py | `749670d0b04594834faebbac183f3ce78e21037359411c8b5bd319eb1d0882cc` |
| scripts/test_audit_rules.py | `51bfcc371c015194cc1e8dc3e2cf53d41c7bfafd11a7511b75f76ac3bf3b322f` |

입력 파일 해시·크기·행 수는 `evidence/file_manifest.csv`.
