# 독립 재계산 검증 결과

- 실행: 2026-12-05T18:12:26+0900 · 26초 · **67/67 PASS**
- 방법: build_redesign_data.py·12-03 엔진을 import하지 않음. 원천·계약 CSV, xlsx, Turtle(rdflib)에서 재계산 후 화면 파생 파일과 비교.

| 묶음 | 검사 | 기대 | 실제 | 결과 | 계산 방법 |
|---|---|---|---|---|---|
| A | TourAPI 장소 수(분모) | 330 | 330 | PASS | places.csv anchor_source=tourapi |
| A | 같은 contentid 연결 수 | 186 | 186 | PASS | place_source_links.csv link_basis=SHARED_CONTENT_ID |
| A | 연결이 붙은 장소 수 | 160 | 160 | PASS | SHARED_CONTENT_ID 링크의 서로 다른 place_id |
| A | 연결 장소가 모두 TourAPI 장소 | True | True | PASS | place_id ⊂ TourAPI 330 |
| A | 조합(없음/반려만/무장애만/둘 다) | [170, 88, 46, 26] | [170, 88, 46, 26] | PASS | 장소별 연결 데이터셋 집합 |
| A | 장소별 조합 ID 단위 일치(화면 CSV) | 0 | 0 | PASS | sceneA_tourapi_places.csv combo vs 재계산 |
| A | 화면 세그먼트 합(조합 행) | 330 | 330 | PASS | sceneA_segments.csv |
| A | 무장애 연결 장소 | 72 | 72 | PASS | 무장애만 46 + 둘 다 26 |
| A | 무장애 상세 미수집(연결 장소 중) | 45 | 45 | PASS | detail_collection_targets Accessibility not_collected |
| A | 무장애 서술 있음(판정 불가) 장소 | 27 | 27 | PASS | condition_assertions ACC_TEXT_PRESENT 장소 수 |
| A | 무장애 '충족' 판정 장소 | 0 | 0 | PASS | condition_assertions ACCESSIBILITY.* MET |
| A | 무장애 상태 합 = 330 | 330 | 330 | PASS | 목록에 없음 + 미수집 + 서술 + 충족 |
| A | 반려동물 조회하지 않음 | 216 | 216 | PASS | detail_collection_targets PetTour not_queried ∩ TourAPI |
| A | 반려동물 상태(미조회/정보 없음/동반 가능) | [216, 110, 4] | [216, 110, 4] | PASS | condition_assertions PET_ACCOMPANY |
| A | 반려동물 조회 응답 ∩ TourAPI | 114 | 114 | PASS | tourapi_gunsan_pet_normalized.json(115) ∩ TourAPI |
| A | 조회했으나 응답 없음(queried_absent) | 0 | 0 | PASS | 조회 응답 − 반려 연결 장소 |
| B | 전체 트리플(생성 로그 = 독립 해석) | 480811 | 480811 | PASS | logs/rdf_migration/validation.json triples vs rdflib len(Graph) — data/rdf/gdt.ttl |
| B | Place 노드 | 6610 | 6610 | PASS | rdf:type kogdt:Place |
| B | MatchCandidate | 47 | 47 | PASS | rdf:type kogdt:MatchCandidate |
| B | SpatialRelation | 8499 | 8499 | PASS | rdf:type kogdt:SpatialRelation |
| B | ConditionAssertion | 14578 | 14578 | PASS | rdf:type kogdt:ConditionAssertion |
| B | owl:sameAs 트리플 | 0 | 0 | PASS | 술어 owl:sameAs |
| B | 장소→장소 직접 술어 | 0 | 0 | PASS | 주어·목적어가 모두 Place인 트리플 |
| B | hasSourceRecord 중 무장애·반려동물 레코드 | 186 | 186 | PASS | 목적어 source/accessibility|pettour/ |
| B | 그 연결이 붙은 장소 | 160 | 160 | PASS | 서로 다른 주어 |
| B | identityDecision 값 | {'UNDECIDED': 47} | {'UNDECIDED': 47} | PASS | kogdt:identityDecision 목적어 분포 |
| B | 화면 상단 4개 수(186·0·47·8,499) | [186, 0, 47, 8499] | [186, 0, 47, 8499] | PASS | sceneB_global.json vs 위 재계산 |
| D1 | 후보 수 | 47 | 47 | PASS | match_candidates.csv |
| D1 | 판정 분포 | {'UNDECIDED': 47} | {'UNDECIDED': 47} | PASS | identity_decision |
| D1 | 신뢰 등급 | {'HIGH': 40, 'MEDIUM': 7} | {'HIGH': 40, 'MEDIUM': 7} | PASS | confidence_grade |
| D1 | 검토 상태 | {'NOT_REVIEWED': 47} | {'NOT_REVIEWED': 47} | PASS | review_state |
| D1 | 사람 검토 기록 | 0 | 0 | PASS | match_reviews.csv 데이터 행 |
| D1 | 후보별 등급·판정·거리 일치(화면 CSV) | 0 | 0 | PASS | sceneD1_candidates.csv vs match_candidates.csv(거리는 재계산하지 않은 원천 값) |
| D1 | 오른쪽(식품접객업) 법정동이 시군구 수준 | 47 | 47 | PASS | places.csv k1_code_level=sigungu |
| D1 | 좌표계 미검증이 한쪽 이상 | 47 | 47 | PASS | places.csv k2_crs_status ≠ declared_wgs84 |
| D2 | 어휘표 컬럼 행(분모) | 79 | 79 | PASS | 주 시트 '번호'가 있는 행 |
| D2 | 데이터셋 제목 행(분모 제외) | 8 | 8 | PASS | '번호'가 빈 행 |
| D2 | ① 그래프 반영 기재(반영됨/미반영/기타) = 화면 축 | [44, 2, 33] | [44, 2, 33] | PASS | 어휘표 '그래프 반영' 열을 다시 셈 vs sceneD2_summary.json |
| D2 | 검토 표시 행(이슈사항·값확인필요) | 27 | 27 | PASS | '검토상황' 열 |
| D2 | 행별 생성 트리플 수 일치(화면 CSV) | 0 | 0 | PASS | Turtle 독립 귀속 vs sceneD2_mapping_rows.csv triples |
| D2 | ② 생성됨 행 = 화면 축 | 45 | 45 | PASS | 트리플 > 0 |
| D2 | '기재≠실제' 행(불변식: 없어야 함) | 0 | 0 | PASS | (반영됨 ∧ 0) ∨ (미반영 ∧ >0) |
| D2 | '기재≠실제' 행 번호 일치(화면 CSV) | [] | [] | PASS | 행 번호 집합 |
| D2 | 예외 표의 claim 행 수 = 다시 센 값 | 0 | 0 | PASS | sceneD2_exceptions.csv |
| D2 | 조건 판정으로만 반영된 행과 판정 수(화면 CSV) | [(25, 756), (65, 176)] | [(25, 756), (65, 176)] | PASS | ConditionAssertion을 Turtle에서 다시 셈 — 무장애 상세(미수집 제외)·주차 운영시간 |
| D2 | '재감사에서 대조·일치' 표시 행이 재감사 증거와 맞음 | [] | [] | PASS | reaudit/evidence/mapping_coverage.csv source_verified·불일치 0 |
| D2 | 생성됐는데 어느 쪽 대조도 없는 행 | [] | [] | PASS | gen ∈ {yes, cond} ∧ ver = none |
| P1 | 원천 행 | 18404 | 18404 | PASS | data/raw/foodservice/foodservice_gunsan_raw.csv |
| P1 | 원천 키 중복 없음 | 18404 | 18404 | PASS | BSN_LCNS_LEDG_NO 고유 |
| P1 | 포함/폐업/업종 제외 | [5975, 12051, 378] | [5975, 12051, 378] | PASS | 정제본 source_id · 제외 파일 excl_reason |
| P1 | 포함 ∩ 제외 = ∅ | 0 | 0 | PASS | 키 교집합 |
| P1 | 포함 ∪ 제외 = 원천 | True | True | PASS | 키 합집합 |
| P1 | 제외 행 키 중복 없음 | 12429 | 12429 | PASS | 한 행에 사유 하나 |
| P1 | 업종 제외 내역(값 분포) | [233, 89, 56] | [233, 89, 56] | PASS | INDUTY_NM 값별 행 수 — 이름: 유흥주점영업 233 · 위탁급식영업 89 · 단란주점 56 |
| P1 | 화면 흐름 합 = 원천 | 18404 | 18404 | PASS | p1_foodservice_flow.csv |
| scope | full · data/entities.json sha256 | 19df307d25eabe3c | 19df307d25eabe3c | PASS | 앞 16자리 비교 |
| scope | full · data/rdf/gdt.ttl sha256 | 27585b639dd7cee4 | 27585b639dd7cee4 | PASS | 앞 16자리 비교 |
| scope | sample · docs/data_design/GDT_매핑_JSON-LD_표본.jsonld sha256 | f63ee3653be99f1d | f63ee3653be99f1d | PASS | 앞 16자리 비교 |
| scope | midterm · audit/03_rdf_knowledge_graph_audit.md sha256 | 0ec9c90177c4bc89 | 0ec9c90177c4bc89 | PASS | 앞 16자리 비교 |
| scope | midterm · docs/presentations/midterm_2026/captures/facts_check.md sha256 | e76b50a660dbb189 | e76b50a660dbb189 | PASS | 앞 16자리 비교 |
| privacy | 로컬 절대경로 없음 | [] | [] | PASS | 드라이브:\Users\ · /home/ · /Users/ 패턴 |
| privacy | 로컬 사용자명 없음 | [] | [] | PASS | 환경변수에서 읽은 사용자명(파일에 적지 않음) |
| privacy | 식품접객업 노드에 전화번호 형식 없음 | 0 | 0 | PASS | 0NN-NNNN-NNNN 패턴을 직전 @id 경로로 귀속 — 나머지는 JSON-LD에 이미 있는 공개 시설 연락처(schema:telephone): {"tourapi": 13, "parking": 7} |
| privacy | 대표자명(PRSDNT_NM) 값이 화면 데이터의 문자열 값으로 없음 | 0 | 0 | PASS | 원천 PRSDNT_NM 값 집합 ∩ 화면 데이터 JSON 문자열 — 상호명이 우연히 같은 경우도 셈 |
| privacy | 전화(TELNO) 값이 화면 데이터에 없음 | 0 | 0 | PASS | 원천 TELNO 값 집합 ∩ 화면 데이터 문자열 |
| privacy | API 키 형태 문자열 없음 | [] | [] | PASS | service·Key= 쿼리 · api_key 할당 패턴 |
| privacy | .env 값이 산출물에 없음 | [] | [] | PASS | .env 각 값(12자 이상)이 산출물 문자열에 있는지 — 값은 출력하지 않음 |
