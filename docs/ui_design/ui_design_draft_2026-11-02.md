# JDT UI 설계 초안

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**작성일**: 2026-11-02  
**상태**: 초안. 기술 스택은 정하지 않았다.  
**근거**: [로컬 감사 보고서](../data_audit/project_full_audit_2026-11-02.md)의 실측값, 2026-11-02 기준 `data/clean/*`·`data/mapped/*`·`logs/wk05_*`  
**함께 읽을 문서**: [개발 로드맵](../planning/development_roadmap_2026-11-02.md)

---

## 0. 전제

- 저장소에 UI·API·DB 코드가 없다. 재사용할 구현은 없고, 재사용할 자산은 정제 CSV, 매핑·후보 CSV, 컬럼 명세, 검증 로그다.
- 기술 스택은 확정하지 않는다. 11장에 판단 기준만 적었다.
- V0는 지금 파일에 있는 필드만 쓴다. 감사에서 확인한 제약은 다음과 같다.
  - 범위 복구(로드맵 S1) 전에는 군산 TourAPI 장소가 115곳뿐이다. 실제 군산은 330곳이다.
  - 관광지·음식점의 운영시간과 체류시간이 어떤 데이터에도 없다.
  - Foodservice 5,975곳은 주소가 `전북특별자치도 군산시`까지만 있고 전화번호가 없다.
  - Foodservice와 주차장의 좌표계는 WGS84로 가정한 상태다.
  - TourAPI 이미지 URL 82개가 모두 `http://`로 시작한다.

---

## 1. 사용자

| 사용자 | 목표 | 핵심 질문 |
|---|---|---|
| A. 여행자 | 조건에 맞는 군산 당일치기 코스를 만든다 | 이 장소가 내 조건(무장애·반려동물·주차)에 맞는가, 아니면 모르는가 |
| B. 데이터·지식그래프 탐색자 | 팀원·교수·평가자가 데이터 근거를 확인한다 | 이 값은 어느 원천에서 왔고, 얼마나 검증됐고, 무엇과 어떻게 연결되는가 |

---

## 2. 사용자 흐름

### A. 여행자

1. 출발 지점, 방문 장소 수, 관심 분류를 고른다.
2. 무장애·반려동물·주차 조건마다 "필수 / 선호 / 상관없음"을 고른다.
3. 후보 장소를 목록과 지도로 본다. 각 장소에 조건 상태 배지가 붙는다.
4. 장소 상세에서 원문 근거, 출처, 정보 수정일을 확인한다.
5. 코스를 만든다. V0는 직선거리 기준 순서만 정한다.
6. 코스 화면에서 구간 거리, 미확인 항목 요약, 출처를 확인한다.
7. 후반 기능: 코스 수정·저장·공유, 지식그래프 기반 근거 질의.

### B. 탐색자

1. 데이터셋 카탈로그에서 원천·라이선스·건수를 본다.
2. 컬럼 명세에서 컬럼 의미와 자료형을 본다.
3. 품질·검증 화면에서 K1~K5 지표와 검증 결과를 본다.
4. 장소 개체 화면에서 한 장소의 원천 레코드와 연결키 근거를 본다.
5. 연결 관계 화면에서 매칭 상태와 근거를 본다.
6. 로드맵 S3 이후: XML 구조와 XSD 검증 결과를 본다.
7. 로드맵 S5 이후: RDF 그래프를 탐색하고 SPARQL을 실행한다.

---

## 3. 화면 목록

| ID | 화면 | 사용자 | 목적 | 동작 시점 | 데이터 |
|---|---|---|---|---|---|
| T1 | 조건 입력(홈) | 여행자 | 조건과 분류 선택 | V0 | K5 개념 목록, 조건 정의 |
| T2 | 장소 탐색(목록+지도) | 여행자 | 후보 비교 | V0 | `places` |
| T3 | 장소 상세 | 여행자 | 근거 확인 | V0 | `places/{key}` |
| T4 | 추천 코스 | 여행자 | 순서·거리·미확인 확인 | V0(직선거리) | `courses` |
| T5 | 코스 근거·출처 | 여행자 | 왜 이 코스인지 | V0 | `courses` 응답의 근거 |
| D1 | 데이터셋 카탈로그 | 탐색자 | 원천·라이선스·건수 | V0 | `data/metadata/datasets.csv` |
| D2 | 컬럼 명세 | 탐색자 | 컬럼 의미·자료형 | V0 | `docs/data_design/column_dictionary/*_columns.csv` |
| D3 | 품질·검증 결과 | 탐색자 | K1~K5 지표, PASS·BLOCKED | V0 | `logs/wk05_k_metrics.csv`, `logs/wk05_validation.csv` |
| D4 | 장소 개체·출처 | 탐색자 | 원천 레코드와 연결키 근거 | V0 | 정제본 + 매핑 |
| D5 | 연결 관계·검토 큐 | 탐색자 | 매칭 상태·근거 | V0 읽기, V1 검토 입력 | `place_match_candidates.csv`, `parking_nearby_candidates.csv` |
| D6 | XML 구조·검증 결과 | 탐색자 | 요소 트리, XSD 검증 결과 | S3 이후 | XML·XSD 산출물 |
| D7 | RDF 그래프 | 탐색자 | 개체·관계 탐색 | S5 이후 | Turtle |
| D8 | SPARQL 콘솔 | 탐색자 | 질의 실행 | S5 이후 | SPARQL 엔드포인트 |

---

## 4. 컴포넌트 구조

프레임워크와 무관한 논리 구조다.

```text
AppShell
├─ TravelerApp
│  ├─ ConditionForm ── CategoryPicker, ConditionPolicy(무장애·반려동물·주차), StartPointPicker, StopCountInput
│  ├─ PlaceExplorer ── FilterBar, PlaceList > PlaceCard, MapView(장소 마커, 주차 후보 레이어)
│  ├─ PlaceDetail ─── ConditionBadge×3, EvidenceText, ImageWithLicense, NearbyParkingList, SourceAttribution, FreshnessNote
│  ├─ CourseView ──── CourseStopList, LegDistance(직선거리 표기), UnknownSummary
│  └─ CourseRationale ─ RuleExplanation, SourceList
└─ ExplorerApp
   ├─ DatasetCatalog ─ DatasetTable
   ├─ ColumnSpec ──── ColumnTable, TypeBadge
   ├─ QualityReport ─ MetricTable(K1~K5), ValidationList, CoverageChart
   ├─ EntityView ──── SourceRecordTabs, KeyEvidence(K1~K5)
   ├─ LinkView ────── CandidateTable, MatchStatusBadge, EvidencePanel
   ├─ XmlView ─────── (S3) ElementTree, SchemaValidationResult
   ├─ GraphView ───── (S5)
   └─ SparqlConsole ─ (S5) QueryEditor, ResultTable, SavedQueries
공용: ConditionBadge, MatchStatusBadge, SourceAttribution, EmptyState, ErrorState, LoadingState, ScopeNotice
```

- `ScopeNotice`는 데이터 범위 한계를 화면 상단에 알린다. 예: "군산 관광정보 115곳(범위 복구 전)".
- `ConditionBadge`는 5장의 네 가지 상태만 표시한다.

---

## 5. 조건 상태 표시 규칙

### 5.1 상태 어휘

| 상태 | 코드 | 뜻 | 배지 문구 예 |
|---|---|---|---|
| 충족 | `MET` | 원천에 조건을 충족한다는 정보가 있다 | 반려동물 동반 가능(전 구역) |
| 미충족 | `NOT_MET` | 원천이 명시적으로 불가라고 한다 | 반려동물 동반 불가 |
| 미확인 | `UNKNOWN` | 원천을 조회했지만 해당 정보가 없거나 의미가 검증되지 않았다 | 반려동물 정보 없음 |
| 미수집 | `NOT_COLLECTED` | 이 장소에 대해 원천을 조회하지 않았다 | 무장애 정보 미수집 |

- 현재 데이터에는 검증된 `NOT_MET` 근거가 없다. V0는 "불가"를 표시하지 않는다.
- 필터 정책: "필수"는 `MET`만 남긴다. "선호"는 `MET`를 앞에 두고 나머지도 보여준다.

### 5.2 실제 필드에서 상태로 바꾸는 규칙

| 조건 | 원천 필드 | 값 | 상태 | 비고 |
|---|---|---|---|---|
| 반려동물 | `pet_tour.pet_data_status` + `acmpy_type` | AVAILABLE + 전구역 동반가능 | `MET` | 1곳 |
| 반려동물 | 같은 필드 | AVAILABLE + 일부구역 동반가능 | `MET`(조건부) | 3곳. 조건 원문 함께 표시 |
| 반려동물 | 같은 필드 | NO_DATA | `UNKNOWN` | 111곳 |
| 반려동물 | TourAPI 장소 중 상세 미조회 | — | `NOT_COLLECTED` | 범위 복구로 추가될 216곳 |
| 반려동물 | `foodservice.pet_allowed` | Y / N | `UNKNOWN` + 원천 표기 | Y 9곳, N 400곳. 공식 의미 확인 전까지 판정에 쓰지 않음 |
| 반려동물 | `foodservice.pet_allowed` | 빈 값 | `UNKNOWN` | 5,566곳 |
| 무장애 | `accessibility.acc_<항목>_available` | True | `MET` + 원문 | 원문이 있다는 뜻. 원문을 반드시 함께 보여준다 |
| 무장애 | 같은 필드 | False | `UNKNOWN` | 상세는 받았지만 그 항목 정보가 없음 |
| 무장애 | 무장애 정제본에 없는 TourAPI 장소 | — | `NOT_COLLECTED` | 현재 89곳 |
| 무장애 | Foodservice·주차장 | — | `NOT_COLLECTED` | 원천 없음 |
| 주차 | `parking_nearby_candidates` | 후보 1~3개 | `MET`(근처 공영주차장 후보) | 직선거리·요금·면수·장애인구역 표시 |
| 주차 | 같은 파일 | 후보 없음 | `UNKNOWN` | "300m 안 공영주차장 후보 없음". 민영·건물 주차 정보는 없음 |
| 운영시간 | 없음 | — | `NOT_COLLECTED` | 모든 관광지·음식점 |

---

## 6. V0 데이터 필드

### 6.1 장소 요약(`PlaceSummary`)

| 필드 | 원천 컬럼 | 가용성 | 표시 규칙 |
|---|---|---|---|
| `place_key` | 데이터셋 + `content_id` | 전부 | `tourapi:2605528`, `foodservice:<영업허가대장번호>`, `parking:<parking_id>` |
| `name` | `name` | 전부 | 원본 그대로 표시. 검색은 `name_comparison_key` |
| `category` | `k5_skos_concept_id`, `k5_skos_label_ko` | 전부 | 내부 개념 14개 |
| `location` | `lat`, `lng`, `routable`, `k2_crs_status` | 지도는 `routable=Y`만 | Foodservice 8곳은 목록에만 표시 |
| `address` | `addr`, `k3_addr_type` | TourAPI·무장애·주차장은 상세 주소 | Foodservice는 "상세 주소 없음" 안내 |
| `admin_area` | `area_code`, `k1_code_level`, `k1_matched_name` | 전부 | 시군구 수준이면 "군산시(동 미확인)" |
| `image` | `first_image` | TourAPI 82/115 | 저작권 유형을 함께 표시해야 하므로 정제본에 `copyright_type` 복원 필요(로드맵 S2-6) |
| `updated_at` | `k4_modified_iso` | TourAPI·무장애 | "정보 수정일"로 표기. 운영시간이 아님 |
| `sources` | `source`, `source_id`, 카탈로그 | 전부 | 데이터셋 ID·라이선스 링크 |

### 6.2 장소 유형별 추가 필드

| 유형 | 필드 | 실제 분포·주의 |
|---|---|---|
| 음식점(Foodservice) | 업종(`normalized_business_type`), 인허가일(`k4_license_date_iso`), 위생등급(`hygiene_grade`) | 업종 3종. 위생등급은 286곳만 있고 값은 모두 "적합" |
| 공영주차장 | 유형(`parking_type`), 면수(`capacity`), 요금 구분(`fee_type`), 기본요금, 장애인구역(`disabled_parking`), 운영시각, 관리기관, 데이터기준일 | 노외 135·노상 41, 무료 174·유료 2, 장애인구역 Y 39·N 135·빈 값 2, 운영시각은 176곳 모두 00:00~23:59 |
| 무장애 정보 | 항목 28개의 원문(`acc_*_raw`)과 정보 유무 | 정보가 많은 항목: 이동 경로 22곳, 출입구 18곳, 화장실 12곳, 주차 11곳. 휠체어 대여 0곳 |
| 반려동물 정보 | 동반 유형, 가능 견종, 필요 사항, 기타 안내 | 정보 있는 곳 4곳 |

### 6.3 탐색 UI 필드

| 화면 | 원천 | 필드 |
|---|---|---|
| D1 | `data/metadata/datasets.csv` | `dataset_id`, `title`, `provider`, `portal_url`, `api_or_file`, `license`, `retrieved_at`, `row_count`, `key_columns`, `linking_keys`, `notes` |
| D2 | `docs/data_design/column_dictionary/*_columns.csv`, `JDT_column_dictionary_detailed.csv` | 컬럼명, 한글 컬럼명, 자료형·예시 |
| D3 | `logs/wk05_k_metrics.csv`, `logs/wk05_validation.csv` | `dataset`, `key`, `metric`, `numerator`, `denominator`, `rate_pct`, `note` / `check_id`, `item`, `result`, `detail` |
| D5 | `docs/data_audit/place_match_candidates.csv` | `left_dataset`, `left_id`, `right_dataset`, `right_id`, `match_method`, `evidence`, `distance_m`, `confidence`, `status` |
| D5 | `data/mapped/parking_nearby_candidates.csv` | `place_id`, `parking_id`, `distance_m`, `rank`, `relation_status` 등 16개 |

- D3는 "보유율"과 "공식 검증률"을 반드시 다른 열로 보여준다. K1 시군구 코드 보유를 장소별 식별로 표시하지 않는다.
- D5는 매칭 상태 이름이 파일마다 달라 화면에서 하나로 통일해야 한다(로드맵 S2-2).

---

## 7. API 계약 초안

### 7.1 전달 방식

스택을 정하지 않았으므로 같은 스키마를 두 방식으로 낼 수 있게 설계한다.

| 방식 | 내용 | 장점 | 한계 |
|---|---|---|---|
| 정적 JSON | 파이프라인이 `data/export/ui/v0/*.json`을 생성하고 화면이 읽는다 | 서버 불필요, 배포 단순 | 코스 계산을 브라우저에서 해야 함 |
| HTTP API | 아래 엔드포인트 | 코스 계산·SPARQL 연동 쉬움 | 서버 운영 필요 |

### 7.2 엔드포인트(V0)

```text
GET  /api/v0/places?q=&category=&bbox=&near=lat,lng&radius_m=&require=&prefer=&limit=&cursor=
GET  /api/v0/places/{place_key}
GET  /api/v0/places/{place_key}/links
POST /api/v0/courses
GET  /api/v0/datasets
GET  /api/v0/datasets/{dataset_id}/columns
GET  /api/v0/quality
GET  /api/v0/links?status=&left_dataset=&right_dataset=
```

- 모든 응답에 `scope_note`와 `data_version`(파이프라인 실행 시각·입력 해시)을 넣는다.
- `require`·`prefer`는 `accessibility`, `pet`, `parking` 중 쉼표로 고른다.

### 7.3 장소 상세 예시

실제 정제본 값으로 만든 예시다(경암동 철길마을).

```json
{
  "place_key": "tourapi:2605528",
  "name": "경암동 철길마을",
  "category": {"id": "JDT:tourist_attraction", "label": "관광지"},
  "location": {"lat": 35.981352, "lng": 126.736233, "crs": "EPSG:4326",
               "crs_status": "declared_wgs84", "routable": true},
  "address": {"text": "전북특별자치도 군산시 경촌4길 14 (경암동)", "type": "road",
              "official_validation": "not_validated"},
  "admin_area": {"code": "5213013600", "level": "dong",
                 "name": "전북특별자치도 군산시 경암동", "match": "EXACT"},
  "image": {"url": "http://tong.visitkorea.or.kr/cms/resource/50/3080250_image2_1.JPG",
            "license": "공공누리 Type3", "license_source": "tourapi_gunsan_normalized.copyright_type"},
  "updated_at": {"value": "2025-07-11T10:00:57", "meaning": "TourAPI 콘텐츠 수정 시각"},
  "conditions": {
    "pet": {"status": "MET", "summary": "전구역 동반가능",
            "evidence": ["전 견종 동반 가능", "목줄 착용", "맹견의 경우, 입마개 착용 필수"],
            "source": "TOURAPI-GUNSAN-PET-20261006:2605528"},
    "accessibility": {"status": "MET", "info_items": 7, "total_items": 28,
                      "items": {"parking": {"status": "MET", "text": "장애인 주차장 있음"},
                                "route": {"status": "MET", "text": "출입구까지 단차가 없어 휠체어 접근 가능함"},
                                "wheelchair": {"status": "UNKNOWN"}},
                      "source": "ACCESSIBILITY-KR-20261007:2605528"},
    "parking": {"status": "UNKNOWN", "nearby_public_lots": [],
                "note": "300m 안 공영주차장 후보 없음. 무장애 정보의 장애인 주차장 원문은 별도"},
    "opening_hours": {"status": "NOT_COLLECTED"}
  },
  "sources": [
    {"dataset_id": "TOURAPI-KR-20261006", "source_id": "2605528"},
    {"dataset_id": "ACCESSIBILITY-KR-20261007", "source_id": "2605528"},
    {"dataset_id": "TOURAPI-GUNSAN-PET-20261006", "source_id": "2605528"}
  ],
  "scope_note": "군산 TourAPI 115곳 기준(범위 복구 전)"
}
```

- `image.license`는 현재 정제본에 없어 정규화본에서 가져온 값이다. 로드맵 S2-6 이후에는 정제본에서 바로 읽는다.
- 무장애 `items`는 예시로 3개만 적었다. 실제 응답은 28개 항목을 모두 넣는다.

### 7.4 코스 요청·응답

```json
{
  "start": {"place_key": "tourapi:2605528"},
  "sequence": ["JDT:tourist_attraction", "JDT:food", "JDT:cafe_or_snack", "JDT:tourist_attraction"],
  "conditions": {"accessibility": "required", "pet": "preferred", "parking": "preferred"},
  "max_leg_m": 3000
}
```

```json
{
  "algorithm": "v0-nearest-straight-line",
  "data_version": "<파이프라인 실행 시각>",
  "stops": [
    {"order": 1, "place_key": "tourapi:2605528", "name": "경암동 철길마을",
     "leg_from_previous_m": null, "conditions": {"accessibility": "MET", "pet": "MET", "parking": "UNKNOWN"}}
  ],
  "total_straight_line_m": "<구간 직선거리 합, 정수(m)>",
  "unknowns": ["모든 장소의 운영시간 미수집", "1번 장소 근처 공영주차장 후보 없음"],
  "limits": ["직선거리이며 도로 거리·이동시간이 아님", "운영시간·휴무·체류시간을 반영하지 않음"],
  "rationale": ["무장애 필수: 무장애 정보가 있는 장소만 사용", "반려동물 선호: 동반 가능 장소를 먼저 고름"]
}
```

- 응답 예시는 첫 장소만 적었다. 실제 응답은 요청한 장소 수만큼 `stops`를 채운다.

---

## 8. 추천 코스 V0의 범위

| 구분 | 내용 |
|---|---|
| 할 수 있는 것 | 조건 필터(필수·선호), 분류 순서 지정, 직선거리 최근접 순서, 구간 직선거리, 주차 후보 표시, 근거·출처 출력 |
| 할 수 없는 것 | 운영시간·휴무 반영, 체류시간, 도로 거리·이동시간, 혼잡도, 가격(주차 요금 제외), 평점 |
| 화면 규칙 | 할 수 없는 항목은 코스마다 `limits`로 표시한다. 계산하지 않은 값을 추정해 보여주지 않는다 |
| 필요한 후속 데이터 | 운영시간(관광 상세 정보 수집), 도로 거리(경로 API 또는 도로망), 장소별 체류시간 기준 |

---

## 9. 후반 기능의 데이터 계약

| 단계 | 산출물 | 계약 |
|---|---|---|
| S3 XML | `places.xml`, `jdt-place.xsd`, `jdt-place.dtd` | 루트 `places`, 장소 요소 `place@key@dataset`. 하위 `name`, `category@concept`, `location@crs@crsStatus`(`lat`, `lng`), `address@type`, `adminArea@code@level`, `condition@type@status`, `source@dataset@id`. XSD 제약: 법정동코드 10자리 숫자, 위도 33~39, 경도 124~132, 상태 열거형 4종(조건)·6종(매칭). 네임스페이스 URI는 팀이 정한다 |
| S3 JSON-LD | `places.jsonld`, 카탈로그 JSON-LD | `@context`에 schema.org(`TouristAttraction`, `Restaurant`, `ParkingFacility`, `GeoCoordinates`, `PostalAddress`)와 `jdt:` 어휘. 조건 상태는 `jdt:ConditionAssertion`으로 표현. 카탈로그는 DCAT 어휘 |
| S5 RDF | Turtle, SHACL 형상 | 장소 URI `{BASE}/place/{dataset}/{id}`, 개념 URI `{BASE}/concept/{name}`(SKOS `prefLabel`·`broader`), 출처는 PROV-O `wasDerivedFrom`. `owl:sameAs`는 CONFIRMED와 사람이 확정한 매칭에만. 후보는 `jdt:MatchCandidate` 노드에 상태·방법·점수·거리 |
| S5 SPARQL | 역량 질문 질의 | 예: "무장애 정보가 있는 관광지 중 300m 안 공영주차장 후보가 있는 곳", "반려동물 동반 가능 장소에서 가까운 음식점" |
| S6 GraphRAG | 질의응답 응답 | `{answer, citations[{triple 또는 source_id}], unknowns[]}`. `UNKNOWN`을 "불가"로 답하지 않는다 |
| S6 그래프 ML | 예측 결과 | 예측 링크는 `CANDIDATE` 상태와 점수·모델 버전으로 저장하고 자동 승격하지 않는다 |

---

## 10. Taste Skill 적용 계획

### 10.1 준비 상태(2026-11-02 확인)

| 항목 | 요구 | 현재 | 판정 |
|---|---|---|---|
| Claude Code | 스킬·플러그인 지원 | 2.1.314. VS Code 확장에 들어 있는 실행 파일이며 터미널 PATH에는 `claude`가 없음 | 충족 |
| 스킬 | `design-taste-frontend` | 미설치. 설치된 플러그인 없음, 사용자 스킬 없음, 프로젝트 스킬은 `jdt-*` 2개뿐 | 미충족 |
| Node.js | 브라우저 검사(`inspect.mjs`)는 22 이상, `draw`·`lint`·`assets`는 18 이상 | v20.13.1 | 부분 충족 |
| 브라우저 | Chrome·Edge·Chromium 중 하나 | Chrome 156.0.8078.74, Edge 156.0.4314.58 | 충족 |
| 적용할 화면 | 실제 UI 코드 | 없음 | 미충족 |
| 실제 데이터 | 스킬이 자리표시 데이터·꾸민 수치를 실패로 처리 | V0 계약 초안만 있음 | 미충족 |

### 10.2 공식 저장소에서 확인한 사실

- `Leonxlnx/taste-skill`은 MIT 라이선스이고 최신 변경 기록은 2.1.5(2026-10-25)다. 이 저장소에는 스킬 하나(`design-taste-frontend`, 폴더 `skills/taste-skill`)만 있고 예전 스킬들은 다른 저장소로 옮겨졌다.
- 페이지와 앱 화면을 구분한다. 대시보드·분석·목록·상세·설정 화면은 앱 화면 절차를 따른다. `draw.mjs --app`으로 스타일을 배정하고, `lint.mjs --app`과 `inspect.mjs --app`으로 1440·768·390px에서 검사한 뒤, 스크린샷을 보고 상위 문제 3개를 고친다. 이 과정은 최대 3회 반복한다.
- 앱 스타일은 7종, 제품 종류(`--kind`)는 analytics·report·workspace·devtools 등 13종, 화면 유형은 overview·analytics·list·detail·settings·wallet·builder·inbox·home·report 10종이다.
- 기존 화면을 다룰 때는 먼저 현재 상태를 `.taste-skill/before`에 기록한다. 리뷰만 요청하면 거기서 멈추고 개선점 3개를 제시한다. 스택·콘텐츠는 유지하고 프레임워크를 바꾸지 않는다.
- 작업 파일은 프로젝트 루트의 `.taste-skill/`에 생긴다.
- README 기준으로 페이지 하나를 만드는 데 30~45분과 수십만 토큰이 든다.
- Node 22가 없으면 `lint`만 돌리고 검사기를 못 돌렸다고 보고하도록 되어 있다.

### 10.3 설치 방법(이번 감사에서는 설치하지 않음)

```text
# A. Claude Code 플러그인. 스킬 이름이 taste-skill: 아래로 들어가 다른 스킬과 겹치지 않는다
/plugin marketplace add Leonxlnx/taste-skill
/plugin install taste-skill@taste-skill

# B. skills CLI
npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"

# C. 저장소에 복사해 팀이 같은 버전을 쓴다
.claude/skills/design-taste-frontend/
```

- 개인 사용은 A가 간단하고 `/plugin update`로 갱신된다. 팀이 같은 버전을 써야 하면 C를 쓰되 스킬 폴더의 파일 39개가 저장소에 들어간다.

### 10.4 적용 시점

| 시점 | 할 일 | 이유 |
|---|---|---|
| 지금~로드맵 S3 | 적용하지 않음 | 화면이 없고 데이터 계약이 확정되지 않았다 |
| S4-3·S4-4에서 V0가 실제 데이터로 동작한 뒤 | 리뷰 전용 실행으로 현재 상태 기록과 개선점 3개 확보 | 코드 변경 없이 기준선을 남긴다 |
| 팀 승인 후 | 스택을 유지한 채 스타일 정리(restyle) | 프레임워크 교체 없이 위험이 낮다 |
| S6-4 배포 전 | 다시 검사해 FAIL 0 확인 | 최종 품질 확인 |

- 탐색 UI(D1~D5)는 `--kind analytics` 또는 `report`에 화면 overview·list·detail·report가 맞다.
- 여행자 UI(T1~T5)는 화면 home·list·detail이 맞다. 지도는 외부 타일·라이브러리 스타일이 섞여 검사 결과를 해석해야 하고, 허용한 규칙은 `--allow`와 근거를 기록한다.
- 장소 사진은 TourAPI 원천 이미지를 쓴다. 스킬이 찾아주는 공개 사진으로 바꾸지 않는다. 공공누리 Type3(출처표시·변경금지) 이미지는 출처를 붙여 원형대로 보여준다. 자르기·필터가 변경에 해당하는지는 팀이 확인한다.

### 10.5 예상 변경 범위와 비용

| 구분 | 내용 |
|---|---|
| 새 파일 | `.taste-skill/`(검사 스크린샷·스타일 시트), UI의 스타일·컴포넌트 파일 |
| 수정 파일 | `.gitignore`에 `.taste-skill/` 추가, UI 소스 |
| 바뀌지 않는 것 | 데이터·파이프라인·문서 |
| 시간·토큰 | 실행당 30~45분, 수십만 토큰(README의 페이지 기준). 화면 수만큼 늘어난다 |
| 검증 | 3개 폭 검사 FAIL 0, WARN은 근거 기록, before·after 수치 비교 |

### 10.6 준비 체크리스트

1. Node 22 LTS 이상을 설치한다. 기존 v20을 함께 쓰려면 버전 관리자를 쓴다.
2. UI 기술 스택을 정하고 V0 화면을 실제 데이터로 동작시킨다.
3. `.gitignore`에 `.taste-skill/`를 추가한다.
4. 설치 방식(A·B·C)을 정한다.
5. 이미지 라이선스 표시 규칙을 정한다.
6. 브라우저가 기본 경로에 있으므로 `CHROME_PATH`는 보통 필요 없다. 검사기가 브라우저를 못 찾을 때만 설정한다.

---

## 11. 기술 스택 판단 기준(미확정)

| 기준 | 질문 |
|---|---|
| 팀 숙련도 | 팀이 바로 다룰 수 있는 언어·프레임워크인가 |
| 배포 | 정적 호스팅으로 충분한가, 서버가 필요한가 |
| 지도 | 지도 API 키·약관·타일 사용 정책을 지킬 수 있는가 |
| 파이프라인 연결 | Python 정제 결과를 어떻게 넘기는가(정적 JSON 또는 API) |
| 후반 기능 | SPARQL 엔드포인트·GraphRAG 서버와 붙이기 쉬운가 |
| HTTPS | `http://` 이미지 URL을 HTTPS 페이지에서 어떻게 처리하는가 |
| Taste Skill | 스킬은 스택과 무관하므로 제약이 되지 않는다 |

후보는 세 가지다. 정적 사이트(HTML·JS + JSON), Python API(Flask·FastAPI 등) + 프런트, 프런트 프레임워크 + 정적 JSON 후 API 전환. 결정은 팀이 한다.

---

## 12. 현재 동작 기능과 향후 기능

| 기능 | 지금 데이터로 가능 | 필요한 선행 작업 |
|---|---|---|
| 장소 검색·분류 필터 | 가능(TourAPI 115·Foodservice 5,975·주차장 176) | 범위 복구 후 TourAPI 330 |
| 지도 표시 | 가능(위치 계산 가능 레코드) | Foodservice·주차장 좌표계 확인 |
| 무장애 조건 배지 | 26곳만 가능 | 상세 재수집(군산 72곳) |
| 반려동물 조건 배지 | 4곳 `MET`, 나머지 `UNKNOWN` | 상세 재수집(216곳), Foodservice 원천 필드 의미 확인 |
| 근처 공영주차장 | 가능(300m·최대 3개, 직선거리) | 없음 |
| 직선거리 코스 | 가능 | 없음 |
| 운영시간 반영 코스 | 불가 | 운영시간 데이터 수집 |
| 출처·라이선스 표시 | 가능(이미지 라이선스는 정규화본 참조) | 정제본에 `copyright_type` 복원 |
| 데이터셋·컬럼·품질 화면 | 가능 | 없음 |
| 매칭 관계 화면 | 가능(읽기) | 상태 이름 통일 |
| XML 구조·검증 화면 | 불가 | XML·XSD 산출(S3) |
| RDF 그래프·SPARQL | 불가 | S5 |
| GraphRAG 질의 | 불가 | S6 |

---

## 13. 결정이 필요한 사항

1. UI 기술 스택과 배포 방식
2. 지도 서비스 선택과 키 관리 방식
3. 정적 JSON과 HTTP API 중 V0 전달 방식
4. Taste Skill 설치 방식과 적용 시점
5. XML·RDF 네임스페이스 URI 기준(도메인)
6. Foodservice `pet_allowed` Y·N을 판정에 쓸지 여부(공식 의미 확인 후)
