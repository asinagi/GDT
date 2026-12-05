# JDT 웹 UI 적용 명세(핸드오프)

- **작성일**: 2026-11-05
- **대상 독자**: JDT 본 프로젝트에서 UI를 구현할 팀원
- **범위**: 화면, 컴포넌트, 데이터 연결. 무엇을 어디서 읽어 어떻게 보여 주는지를 정한다. 기술 스택은 정하지 않는다(초안 11장).
- **상태**: 설계 명세. 이 문서는 JDT 저장소의 어떤 파일도 바꾸지 않았고, 바꾸라고 지시하지도 않는다. 적용 여부와 시점은 팀이 정한다.
- **함께 읽을 문서**: [jdt-ui-blueprint.md](jdt-ui-blueprint.md)(정보구조, 화면 구성, 디자인 시스템)
- **표기**: [확인] 계약·표본·카탈로그에서 확인 / [초안] UI 초안에만 있음 / [가정] 설계자가 정함 / [결정 필요] 팀 결정

---

## 1. 데이터 연결 원칙

### 1.1 공식 표만 읽는다 [확인]

계약 10.1에 따라 UI 데이터는 `data/contract/`의 공식 표에서만 만든다. 구형 파일(`canonical_places.csv`, `tourapi_foodservice_mapping.csv`, 구형 후보 파일)과 `PLACE_000001` 형식 ID는 쓰지 않는다. 표 사이는 `place_id`와 `source_record_key`로만 잇는다(계약 9장).

| 화면에 필요한 것 | 공식 표 |
|---|---|
| 장소 목록·위치·분류·지역 | `places` |
| 장소에 붙은 원천 | `place_source_links`, `source_records` |
| 조건 판정과 근거 | `condition_assertions`, `condition_observations` |
| 조건별 분모 | `condition_coverage` |
| 근처 공영주차장 후보 | `spatial_relations` |
| 동일 장소 후보와 평가 이력 | `match_candidates`, `match_evaluations`, `match_reviews` |
| 주차장 ID | `parking_id_registry` |
| 데이터셋 카탈로그 | `data/metadata/datasets.csv` |

`places.csv`의 열 구성은 실험실에 없다. 아래 2장에서 "출처 열"로 적은 이름은 계약 2장의 표준 필드명이다 [확인]. 실제 `places.csv`에 그 열이 있는지는 확인하지 못했다 [가정].

### 1.2 화면 데이터는 미리 만든다 [가정]

- 판정 195,631행을 브라우저에서 결합하지 않는다. 파이프라인(Python)이 화면용 JSON을 미리 만든다. 초안 7.1의 정적 JSON 방식(`data/export/ui/v0/*.json`)을 기준으로 적었고, HTTP API로 바꿔도 같은 모양을 돌려준다.
- 파일 묶음:

| 파일 | 내용 | 크기 판단 |
|---|---|---|
| `meta.json` | 데이터 버전, 범위 건수, 조건 분모, 기능 등록부 상태 | 작음 |
| `places-index.json` | 장소 6,481곳의 `PlaceSummary`(2.1) | 장소당 300바이트 안팎 목표. 압축 후 수백 KB [가정] |
| `places/{place_id}.json` | 장소 하나의 `PlaceDetail`(2.2) | 필요할 때 읽음 |
| `datasets.json` | 카탈로그 7행 | 작음 |
| `links/*.json` | 연결 관계 화면 탭별 표 | 탭을 열 때 읽음 |
| `formats/{place_id}.json` | 표현 비교용 XML 조각·JSON-LD 조각·대응표 | 표본 16곳 |

- 만드는 쪽은 계약 로더(`scripts/contract/contract_data.py`, 계약 10.2)로 읽는다. 로더가 검사에 실패하면 화면 파일을 만들지 않는다.

### 1.3 데이터 버전 [확인 + 가정]

`meta.json`에 아래를 넣고, 화면은 이 값으로 범위 안내·건수·버전 표시를 만든다. 화면 문구에 숫자를 직접 쓰지 않는다.

```json
{
  "contract_version": "1.0.1",
  "contract_manifest_sha256": "<data/contract/manifest.json의 해시>",
  "generated_at": "<화면 데이터 생성 시각>",
  "scope": {"tourapi": 330, "foodservice": 5975, "parking": 176, "places": 6481},
  "condition_denominators": {"PET_ACCOMPANY": 6305, "PUBLIC_PARKING_WITHIN_300M": 6305, "ACCESSIBILITY.*": 6305, "OPERATING_HOURS": 6481},
  "status_counts": "<condition_coverage.csv의 조건별 상태 건수>",
  "features": [{"id": "graph", "status": "planned", "stage": "S5"}]
}
```

- 건수(330·5,975·176·6,481·6,305)는 계약 5.4와 9장의 값이다 [확인]. `status_counts`는 `condition_coverage.csv`에서 채운다(실험실에 없음).
- 화면이 아는 계약 버전과 `contract_version`이 다르면 장소를 그리지 않고 "데이터 버전이 맞지 않아 표시하지 않습니다"를 보인다.
- XML 표본의 매니페스트 해시는 `b3db769f4f1b33d2d2f3a120f73d17fdd7e33533dbd461085458576ab0155d27`다 [확인, 2026-12-05 정제 R04f를 계약에 반영한 뒤 값. 이전 값 `f9fcf29046b9f9fe…`]. 표현 비교 화면에서 이 값과 `meta.json`의 값이 같은지 보여 준다.

### 1.4 표본과 운영 데이터

- XML·JSON-LD 표본 16곳은 표현 비교 화면과 이 문서의 확인표(7장)에 쓴다.
- 화면 데이터는 CSV 공식 표에서 만든다. XML·JSON-LD를 읽어 화면 데이터를 만들 경우에는 기본 판정 복원(3.1)이 필요하다. 특히 JSON-LD 표본은 조건 원문 값과 기본 판정 카탈로그가 없어 그것만으로는 상세 화면을 만들 수 없다 [확인].

---

## 2. 화면 데이터 모델

### 2.1 `PlaceSummary`(목록·지도·검색)

| 필드 | 출처(표.열) | 규칙 | 표본 예(경암동 철길마을) |
|---|---|---|---|
| `place_id` | `places.place_id` | 그대로. URL에 씀 | `P-tourapi-2605528` |
| `name` | `places`의 이름 | 원천 그대로. 이스케이프만 | `경암동 철길마을` |
| `name_key` | `name_comparison_key` [초안] | 검색 비교용. 없으면 NFC·공백 제거·소문자로 만든다 | |
| `anchor_source` | 기준 원천 코드 | `tourapi`·`foodservice`·`parking` | `tourapi` |
| `category.concept` | `k5_skos_concept_id` | | `JDT:tourist_attraction` |
| `category.label` | `k5_skos_label_ko` | | `관광지` |
| `category.group` | `k5_concept_id`·`k5_parent`에서 계산 | `tour`·`food`·`parking`(4.1) | `tour` |
| `area.code` | `area_code` | 10자리 문자열, 숫자로 바꾸지 않음 | `5213013600` |
| `area.level` | `k1_code_level` | `ri`·`dong`·`eupmyeon`·`sigungu`·`sido`·빈 값 | `dong` |
| `area.group_code` | `area_code` 앞 8자리 | 리는 읍·면으로 묶임. `sigungu` 이상·빈 값은 `null` | `52130136` |
| `area.label` | 법정동 코드표 | 표 연결 전에는 `null` [결정 필요] | (표본에 없음) |
| `address.text` | `addr` | 원천 그대로 | `전북특별자치도 군산시 경촌4길 14 (경암동)` |
| `address.type` | `k3_addr_type` | `road`·`jibun`·`admin_only`·`sigungu_only`·`unknown`·`missing` | (표본에 없음) |
| `location` | `lat`, `lng`, `k2_crs_status`, `routable` | `routable`이 N이면 `null` | `35.981352`, `126.736233`, `declared_wgs84` |
| `sources` | `place_source_links` | 붙은 원천 코드 목록 | `accessibility`, `pettour`, `tourapi` |
| `cond.PET_ACCOMPANY` | `condition_assertions` | `{status, qualifier, reason}`. 적용 대상 아니면 키 없음 | `MET`, `ALL_AREAS`, `PET_EXPLICIT_ALLOWED` |
| `cond.ACCESSIBILITY` | 28항목 판정의 요약(3.3) | `{summary, text_items, items: {항목: status}}` | `INDETERMINATE`, 7 |
| `cond.PUBLIC_PARKING_WITHIN_300M` | 판정 + `spatial_relations` 건수 | `{status, reason, candidate_count}` | `NO_INFORMATION`, 0 |
| `cond.OPERATING_HOURS` | 판정 | `{status, reason}` | `NOT_COLLECTED`, `HOURS_NO_SOURCE_FIELD` |
| `image_thumb` | TourAPI `first_image` [초안] | 없으면 `null` | (표본에 없음) |
| `identity_candidate_count` | `match_candidates` | 이 장소의 원천 레코드가 낀 후보 수 | 0 |

### 2.2 `PlaceDetail`(상세)

`PlaceSummary`에 아래를 더한다.

| 필드 | 출처 | 규칙 |
|---|---|---|
| `iri` | 계약 3.5 형식 | `{BASE}`는 배포 도메인 결정 전까지 그대로 표시 |
| `place_status` | `places` | `ACTIVE`·`MERGED`·`SPLIT`·`RETIRED`. `MERGED`면 상세 맨 위에 "다른 장소에 합쳐졌습니다" + 남은 장소 링크 |
| `source_records[]` | `source_records` + 카탈로그 | 원천 코드, 데이터셋 ID·이름·제공기관, 원천 ID, 정제 파일·행 ID·행 해시, 생애 상태, 수집일, 이용 조건 |
| `source_links[]` | `place_source_links` | 원천 레코드 키, 근거(`ANCHOR`·`SHARED_CONTENT_ID`), 결정 출처, 근거 문장 |
| `conditions[]` | `condition_assertions` + `condition_observations` | 2.3 |
| `nearby_parking[]` | `spatial_relations` | `{relation_id, parking_place_id, parking_name, parking_category, parking_address, rank, distance_m, crs, evidence}`. 대상 장소를 못 읽으면 `parking_name: null` |
| `parking_of[]` | `spatial_relations`(역방향) | 주차장 상세에서 "이 주차장을 후보로 둔 장소" |
| `identity[]` | `match_candidates` + `match_evaluations` | 2.4 |
| `image` | TourAPI `first_image` + `copyright_type` [초안] | `{url, license: "공공누리 제1유형" 등, width, height}`. 라이선스를 모르면 사진을 보이지 않는다 |
| `updated_at` | `k4_modified_iso` [초안] | 의미 `CONTENT_MODIFIED`와 함께. 화면 이름 "정보 수정일" |
| `verification` | `k2_crs_status`, `k3_official_validation`, `k1_match_status` | 검증 표시(블루프린트 8.5) |
| `parking_attrs` | 정제본 `parking.csv` [초안 6.2] | 주차장만. 유형, 면수, 요금 구분, 기본요금, 장애인 주차구역, 관리기관, 데이터 기준일 |
| `food_attrs` | 정제본 `foodservice.csv` [초안 6.2] | 식품접객업만. 업종, 인허가일, 위생등급 |

`parking_attrs`·`food_attrs`·`image`·`updated_at`은 공식 표가 아니라 정제본에 있다. 계약 9장의 `source_records`가 정제 파일과 행 ID·행 해시를 가지므로, 만드는 쪽에서 그 행을 찾아 붙이고 행 해시가 맞는지 확인한다 [가정].

### 2.3 `ConditionView`

```json
{
  "condition": "PET_ACCOMPANY",
  "status": "MET",
  "qualifier": "ALL_AREAS",
  "reason": "PET_EXPLICIT_ALLOWED",
  "conflict": "NONE",
  "resolution_rule": "SINGLE_OBSERVATION",
  "derived": "observed",
  "observations": [
    {"observation_id": "d01aae9f8c284eeb", "source_record_key": "pettour:2605528",
     "source_field": "acmpy_type", "raw_value": "전구역 동반가능",
     "status": "MET", "reason": "PET_EXPLICIT_ALLOWED", "qualifier": "ALL_AREAS"}
  ]
}
```

- 위 값은 XML 표본 그대로다 [확인].
- `derived`: `observed`(관측에서 나온 판정), `default`(관측 없음, 기본 규칙). 나중에 `inferred`, `predicted`를 더한다(10장).
- `raw_value`는 원천 값 그대로다. 화면은 이 값을 바꾸거나 요약하지 않는다.

### 2.4 `RelationView`

| 종류 | 화면 필드 | 출처 |
|---|---|---|
| 같은 contentid 원천 | `{source_record_key, dataset, basis: "SHARED_CONTENT_ID", decision: "ID_RULE"}` | `place_source_links` |
| 근처 공영주차장 후보 | `nearby_parking[]`(2.2) | `spatial_relations` |
| 동일 장소 후보 | `{candidate_id, other_place_id, other_name, other_source, basis, confidence_grade, ambiguous, identity_decision, review_state, distance_m, name_similarity, legacy_status, legacy_note}` | `match_candidates` |
| 매칭 평가 | `{evaluation_id, state: "EVALUATED"·"NOT_EVALUATED", outcome, method, note}` | `match_evaluations` |

동일 장소 후보는 `identity_decision`이 `SAME`이 아니면 두 장소를 따로 둔다. 화면은 후보를 근거로 두 장소의 정보를 합쳐 보여 주지 않는다.

### 2.5 `DatasetView`

카탈로그 열을 그대로 쓴다: `dataset_id`, `title`, `provider`, `portal_url`, `api_or_file`, `license`, `retrieved_at`, `row_count`, `key_columns`, `linking_keys`, `notes` [확인].

- `row_count`는 원천 전체 건수다(TourAPI 49,613은 전국). 군산 범위 건수는 `notes`에 문장으로만 있다. 화면용으로 `gunsan_count` 열을 따로 만들어 넣는다 [가정: 파이프라인에서 계산].
- `license`가 "파일에 미기재(확인 필요)"이면 `license_status: "unconfirmed"`.
- `TOURAPI-ALL-SAMPLE-20261012`에는 `place_registered: false`.

### 2.6 표본에 없어 연결해야 하는 필드

| 필드 | 화면 | 알려진 출처 | 상태 |
|---|---|---|---|
| 사진 URL·공공누리 유형 | 카드 썸네일, 상세, 홈 히어로 | TourAPI `first_image`, 정규화본 `copyright_type`(초안 7.3, 로드맵 S2-6) | 정제본 복원 필요 [초안] |
| 정보 수정일 | 상세 출처 절 | `k4_modified_iso` | [초안] |
| 주소 종류·공식 검증 | 지도 앱 주소 검색 버튼, 검증 표시 | `k3_addr_type`, `k3_official_validation` | 계약 2.2에 정의 [확인], 값 미확인 |
| 법정동 이름 | 지역 필터, 카드 | `BEOPJEONGDONG-KR-20260630` | 실험실에 없음 |
| 분류 14개와 상위 | 유형 필터 | `k5_category_skos_map.csv`, `k5_parent` | 실험실에 없음 |
| 주차장 속성 | 주차장 상세 | 정제본 `parking.csv` | [초안] |
| 음식점 속성 | 식품접객업 상세 | 정제본 `foodservice.csv` | [초안] |
| 반려동물 상세(견종·필요 사항) | 반려동물 근거 | 반려동물 정제본 | 초안 7.3 예시에만 있음 |
| 무장애 항목 한글명·묶음 | 무장애 원문 목록 | KorWithService2 명세 | [가정] |
| 조건별 상태 건수 | 분포 막대, 조건 집계 | `condition_coverage.csv` | 실험실에 없음 |
| XSD·검증 결과 | 표현 비교 | `schema/jdt_places.xsd`, 검증 로그 | 실험실에 없음 |

---

## 3. 조건 표시 규칙

이 장의 표가 화면 문구의 단일 정의다. 컴포넌트는 상태·사유 코드를 받아 이 표에서 문구를 찾는다. 표에 없는 조합이 오면 문구를 지어내지 않고 "표시 규칙 없음: {status}/{reason}"을 개발 빌드에서 오류로 낸다.

### 3.1 기본 판정 복원

공식 CSV(`condition_assertions`)는 적용 대상의 모든 판정을 담는다. XML·JSON-LD 표본은 관측이 있는 판정만 담는다(16곳 406건 중 166건) [확인]. 표본을 읽을 때는 다음 순서로 복원한다.

```text
적용 대상 = 계약 5.4 (XML이면 conditionCatalog/appliesTo)
조건마다:
  판정이 있으면 → 그 판정, derived = "observed"
  판정이 없고 적용 대상이면 → 기본값(defaultStatus, defaultReason, rule = NO_OBSERVATION), derived = "default"
  적용 대상인데 기본값도 없으면 → 오류(계약 5.4 "관측도 사유도 없는 조합은 오류로 멈춘다")
  적용 대상이 아니면 → 판정 없음. 화면에 행을 만들지 않는다
```

XML `conditionCatalog`의 기본값 [확인]:

| 조건 | 관광정보 | 식품접객업 | 주차장 |
|---|---|---|---|
| `ACCESSIBILITY.*` | `NOT_COLLECTED` / `ACC_NOT_IN_SOURCE` | `NOT_COLLECTED` / `ACC_NOT_IN_SOURCE` | 적용 대상 아님 |
| `PET_ACCOMPANY` | `NOT_COLLECTED` / `PET_NOT_QUERIED` | 기본값 없음(모든 업소에 관측이 있음) | 적용 대상 아님 |
| `PUBLIC_PARKING_WITHIN_300M` | `NOT_COLLECTED` / `PARKING_NOT_ROUTABLE` | `NOT_COLLECTED` / `PARKING_NOT_ROUTABLE` | 적용 대상 아님 |
| `OPERATING_HOURS` | `NOT_COLLECTED` / `HOURS_NO_SOURCE_FIELD` | 같음 | 같음 |

### 3.2 반려동물(`PET_ACCOMPANY`)

| 상태 | 사유 | 카드 | 상세 문장 | 근거 펼침 |
|---|---|---|---|---|
| `MET` + `ALL_AREAS` | `PET_EXPLICIT_ALLOWED` | 반려동물 전 구역 | 반려동물과 함께 들어갈 수 있습니다(전 구역). | 원문 "{raw}" · 반려동물 동반여행 정보 `{record}` · `acmpy_type` |
| `MET` + `PARTIAL_AREAS` | `PET_EXPLICIT_ALLOWED` | 반려동물 일부 구역 | 일부 구역만 반려동물과 함께 들어갈 수 있습니다. 전 구역 동반을 원하면 조건에 맞지 않습니다. | 같음 |
| `NOT_MET` | `PET_EXPLICIT_NOT_ALLOWED` | 반려동물 동반 불가 | 원천에 반려동물 동반 불가로 기록되어 있습니다. | 같음 |
| `INDETERMINATE` | `PET_TEXT_UNCLASSIFIED` | 반려동물 판정 불가 | 동반 안내 문구가 있지만 가능·불가로 분류하지 않았습니다. | 원문 "{raw}" |
| `INDETERMINATE` | `PET_SOURCE_MEANING_UNVERIFIED` | 반려동물 판정 불가 | 인허가 자료에 "{raw}"로 적혀 있지만 이 값의 공식 뜻을 확인하지 않아 판정하지 않습니다. | 식품접객업 `{record}` · `pet_allowed` |
| `INDETERMINATE` | `CONFLICTING_OBSERVATIONS` | 반려동물 판정 불가 | 원천끼리 내용이 엇갈려 판정하지 않습니다. | 관측 전부 |
| `NO_INFORMATION` | `PET_NO_DATA` | 반려동물 정보 없음 | 반려동물 동반 정보를 조회했지만 자료가 없습니다. 동반할 수 없다는 뜻이 아닙니다. | 반려동물 동반여행 정보 `{record}` · `pet_data_status` = NO_DATA |
| `NO_INFORMATION` | `PET_FIELD_EMPTY` | 반려동물 정보 없음 | 인허가 자료의 반려동물 칸이 비어 있습니다. | 식품접객업 `{record}` · `pet_allowed` 빈 값 |
| `NOT_COLLECTED` | `PET_NOT_QUERIED` | 반려동물 미수집 | 이 장소는 반려동물 동반 정보를 조회하지 않았습니다. | 기본 규칙(관측 없음) |

- `PET_SOURCE_MEANING_UNVERIFIED`의 원문 "N"을 "불가", "Y"를 "가능"으로 바꿔 쓰지 않는다(계약 5.3).
- `PET_NO_SOURCE`는 v1.0.0 기록 호환용이다. 화면에 오면 3장 서두의 오류 처리.

### 3.3 무장애(`ACCESSIBILITY.<항목>` 28개)

**항목별**

| 상태 | 사유 | 상세 목록 표시 |
|---|---|---|
| `INDETERMINATE` | `ACC_TEXT_PRESENT` | 항목명 + 원문 그대로. 기호 ◐ |
| `NO_INFORMATION` | `ACC_FIELD_EMPTY_AFTER_FETCH` | "정보 없는 항목 n개"로 접어 둠 |
| `NOT_COLLECTED` | `ACC_DETAIL_NOT_COLLECTED` | 묶음 전체를 "무장애 목록에는 있지만 상세를 받지 않았습니다."로 대신함 |
| `NOT_COLLECTED` | `ACC_NOT_IN_SOURCE` | 묶음 전체를 "무장애 여행 정보에 이 장소가 없습니다."로 대신함 |
| `MET` | (규칙 생긴 뒤) | 항목명 + 원문 + "충족" [결정 필요] |

**요약(카드·필터용)**. 계약 판정이 아니라 화면 표시용 요약이다. 순서는 계약 5.2의 `MOST_INFORMATIVE_NON_DECISIVE`(`INDETERMINATE` > `NO_INFORMATION` > `NOT_COLLECTED`)를 따랐다 [가정, 결정 필요].

```text
MET 항목이 있으면        → summary MET,            카드 "무장애 충족 n항목"
아니고 INDETERMINATE가 있으면 → summary INDETERMINATE, 카드 "무장애 원문 n항목"
아니고 NO_INFORMATION이 있으면 → summary NO_INFORMATION, 카드 "무장애 정보 없음"
나머지                   → summary NOT_COLLECTED,  카드 "무장애 미수집"
NOT_MET 항목은 요약에 섞지 않고 상세에서 "미충족 n항목"으로 따로 보인다
```

**항목 묶음과 이름** [가정: KorWithService2 명세로 확인]

| 묶음 | 항목(필드명 → 화면 이름) |
|---|---|
| 이동 편의(12) | `parking` 주차, `route` 접근로, `publictransport` 대중교통, `ticketoffice` 매표소, `promotion` 홍보물, `wheelchair` 휠체어, `exit` 출입통로, `elevator` 엘리베이터, `restroom` 화장실, `auditorium` 관람석, `room` 객실, `handicapetc` 기타 |
| 시각(8) | `braileblock` 점자블록, `helpdog` 보조견 동반, `guidehuman` 안내요원, `audioguide` 오디오 가이드, `bigprint` 큰 활자 홍보물, `brailepromotion` 점자 홍보물·표지판, `guidesystem` 유도 안내 설비, `blindhandicapetc` 기타 |
| 청각(4) | `signguide` 수어 안내, `videoguide` 자막·영상 안내, `hearingroom` 객실, `hearinghandicapetc` 기타 |
| 영유아 동반(4) | `stroller` 유모차, `lactationroom` 수유실, `babysparechair` 유아용 보조의자, `infantsfamilyetc` 기타 |

`helpdog`(보조견)은 반려동물 동반과 다르다. 반려동물 조건에 섞지 않는다.

### 3.4 300m 안 공영주차장(`PUBLIC_PARKING_WITHIN_300M`)

| 상태 | 사유 | 카드 | 상세 문장 |
|---|---|---|---|
| `MET` | `PARKING_CANDIDATE_CRS_DECLARED` | 주차 후보 n곳 | 좌표 기준 반경 300m 안에 공영주차장이 n곳 있습니다. 이 장소의 전용 주차장은 아닙니다. |
| `INDETERMINATE` | `PARKING_CANDIDATE_CRS_UNVERIFIED` | 주차 후보 n곳 | 좌표 기준 반경 300m 안에서 공영주차장 후보 n곳을 찾았습니다. 좌표계가 확인되지 않아 실제 거리, 걸어서 갈 수 있는지, 이용 가능 여부를 보장하지 않습니다. |
| `NO_INFORMATION` | `PARKING_NO_CANDIDATE` | 주차 후보 없음 | 반경 300m 안에서 공영주차장 후보를 찾지 못했습니다. 민영·건물 주차장 정보는 없습니다. |
| `NOT_COLLECTED` | `PARKING_NOT_ROUTABLE` | 주차 미수집 | 이 장소는 좌표가 없어 주차장 후보를 찾지 않았습니다. |

- n은 `spatial_relations`에서 이 장소가 `relationSubject`인 행 수다. XML 관측 원문("3; 최단 51.6m")을 해석해 쓰지 않는다.
- 거리 숫자는 근거 펼침 안에만: "좌표 간 직선 51.6m(좌표계 미확인) · 직선거리 1위(장소당 최대 3곳)". 반올림하지 않고 원천 값 그대로.
- 무장애 `ACCESSIBILITY.parking`(장애인 주차장 원문)은 이 조건과 다르다. 상세에서 두 정보를 한 문장으로 합치지 않는다(초안 7.3 예시의 주석과 같은 원칙).

### 3.5 운영시간(`OPERATING_HOURS`)

| 장소 | 상태·사유 | 카드 | 상세 문장 |
|---|---|---|---|
| 관광정보·식품접객업 | `NOT_COLLECTED` / `HOURS_NO_SOURCE_FIELD` | 표시 안 함 | 운영시간 미수집 · 원천 자료에 운영시간 항목이 없습니다. |
| 주차장 | `INDETERMINATE` / `HOURS_SOURCE_UNIFORM_UNVERIFIED` | 표시 안 함 | 운영시간이 {raw}로 기록되어 있습니다. 모든 공영주차장이 같은 값이라 실제 운영시간인지 확인하지 않았습니다. |

카드에는 운영시간을 넣지 않는다(모든 장소가 같은 상태라 구별 정보가 없다). "정보 수정일"을 운영시간처럼 보이게 두지 않는다.

### 3.6 승격 금지 확인

화면 문구 표가 다음을 지키는지 단위 시험으로 확인한다(계약 C08과 같은 원칙).

- `INDETERMINATE`·`NO_INFORMATION`·`NOT_COLLECTED`에 "가능", "충족", "불가", "있음"(원문 인용 밖)이라는 판정어가 없다.
- `PARTIAL_AREAS`가 "전 구역만" 필터를 통과하지 않는다.
- 근접 주차 문구에 "도보", "분", "가까운", "이용 가능"이 없다.
- 기본 판정(`derived: default`)에는 근거 펼침에 "관측 없음 · 기본 규칙"이 나온다.

---

## 4. 필터와 정렬

### 4.1 판정식

| 필터 값 | 남기는 장소 |
|---|---|
| 유형 `tour` | 기준 원천 `tourapi`이고 분류가 음식점 묶음이 아님 [가정: 묶음은 `k5_parent`로] |
| 유형 `food` | 분류가 `JDT:food` 묶음. `fs=0`이면 기준 원천 `foodservice` 제외 |
| 유형 `parking` | 기준 원천 `parking` |
| 지역 `area=52130136,…` | `area.group_code`가 목록에 있음. `area_unknown=1`이면 `group_code`가 `null`인 장소도 |
| 반려동물 `pet=only` | `PET_ACCOMPANY.status = MET`(계약 `satisfies_requirement`, 요구 수준 `ANY_AREA`) |
| `pet=only&pet_scope=all` | `MET` + `ALL_AREAS`(요구 수준 `ALL_AREAS`) |
| 무장애 `acc=only` | 28항목 중 하나 이상이 `MET` 또는 (`INDETERMINATE` + `ACC_TEXT_PRESENT`) |
| `acc=only&acc_items=route,exit` | 고른 항목 모두가 위 조건 |
| 주차 `parking=only` | `MET` 또는 (`INDETERMINATE` + `PARKING_CANDIDATE_CRS_UNVERIFIED`) |
| `*=first` | 거르지 않음. 정렬 점수에 1을 더함(4.5) |
| 지도 영역 `bbox=` | `location`이 있고 영역 안 |

- 필터끼리 AND, 한 필터 안의 여러 값은 OR(유형 세부 분류, 지역).
- 무장애·주차의 `only`는 자료 유무로 거르는 것이다. 코스 기능에서 "필수 조건"으로 쓰지 않는다. 코스의 필수 조건은 `MET`만이다(계약 5.3).

### 4.2 적용 대상 제외

`pet`·`acc`·`parking` 중 하나라도 `only`이면 주차장(적용 대상 아님)은 결과에서 빠진다. 결과 줄에 "주차장 n곳은 이 조건의 적용 대상이 아니라 빠졌습니다."를 보인다. n은 다른 필터를 적용한 상태에서 빠진 주차장 수다. `first`이면 주차장은 남고 정렬 뒤쪽으로 간다.

### 4.3 선택지 건수

- 선택지 옆 건수 = 그 필터를 제외한 나머지 필터와 검색어를 적용한 집합에서 그 선택지를 골랐을 때의 수.
- 6,481곳 요약을 브라우저에 둔다면 브라우저에서 계산한다. API 방식이면 응답에 `facets`를 넣는다.
- 결과 0곳일 때 완화 제안: 걸린 필터를 하나씩 풀거나 `only`를 `first`로 바꿔 건수를 계산하고, 가장 많이 늘어나는 하나를 제안한다.

### 4.4 URL 파라미터

| 파라미터 | 값 | 기본 |
|---|---|---|
| `q` | 검색어 | 없음 |
| `type` | `all`·`tour`·`food`·`parking` | `all` |
| `cat` | 분류 개념 ID 쉼표 목록 | 없음 |
| `fs` | `1`·`0`(식품접객업 포함) | `1` |
| `area` | 법정동 앞 8자리 쉼표 목록 | 없음 |
| `area_unknown` | `1`·`0` | `1` |
| `pet` | `first`·`only` | 없음 |
| `pet_scope` | `all` | 없음 |
| `acc` | `first`·`only` | 없음 |
| `acc_items` | 항목 필드명 쉼표 목록 | 없음 |
| `parking` | `first`·`only` | 없음 |
| `sort` | `default`·`name` | `default` |
| `bbox` | `서경,남위,동경,북위` | 없음 |
| `view` | `map`·`list`(휴대폰) | `map` |

상세는 경로(`/places/{place_id}`)이고, 쿼리는 그대로 따라간다. 상세에서 목록으로 돌아오면 같은 필터가 남아 있다.

### 4.5 정렬

```text
기본순(default):
  1) "first"로 고른 조건 중 맞는 개수(많은 순)
  2) 기준 원천 순서: tourapi → foodservice → parking   [가정, 결정 필요]
  3) 이름: 한국어 정렬(Intl.Collator('ko'), 문장부호 무시)
  4) place_id(같은 이름의 결정적 순서)
이름순(name): 3) → 4)
```

문장부호 무시가 없으면 "[군산 구불길] 구불1길 비단강길"이 대괄호 때문에 맨 앞에 온다.

### 4.6 초안 API와의 대응

초안 7.2의 `GET /api/v0/places?…&require=&prefer=`는 무장애·주차의 자료 기준 필터와 반려동물 요구 수준을 나타내지 못한다. API 방식을 쓴다면 아래를 더하자고 제안한다 [가정].

| 화면 | 초안 API | 제안 |
|---|---|---|
| 반려동물 동반 가능만 | `require=pet` | `require=pet&pet_level=ANY_AREA` |
| 전 구역만 | 없음 | `pet_level=ALL_AREAS` |
| 무장애 원문 있는 곳만 | `require=accessibility`(MET만이라 결과 0) | `evidence=accessibility_text&acc_items=` |
| 주차 후보 있는 곳만 | `require=parking` | `evidence=parking_candidate` |
| 먼저 보기 | `prefer=` | 그대로, `evidence_prefer=`를 더함 |

---

## 5. 화면 명세

각 화면의 완료 기준은 표본 16곳으로 확인할 수 있게 적었다(7장).

### 5.1 홈 `/`

| 항목 | 내용 |
|---|---|
| 영역 | 헤더, 히어로, 장소 목록과 상세(앱 프레임), 정보 상태 다섯 가지, 연결된 자료, 공공데이터 6종, 마감·푸터 |
| 컴포넌트 | HeaderSearch(홈 변형), ConditionBadge, PlaceCard(큰 변형), RelationHub(정지), DatasetTable(요약 변형) |
| 데이터 | `meta.json`(건수·수집일), `places/P-tourapi-2605528.json`, `places/P-tourapi-129509.json`, `datasets.json`, 앱 프레임용 장소 9곳 요약 |
| 상태 | 히어로 사진 없음 → 조건 카드 확대판(블루프린트 6.1) |
| 완료 기준 | 1440×900에서 첫 화면에 히어로만 보임. 모든 섹션이 한 화면. h1·부제·버튼 문구가 블루프린트 6.1과 같음. 화면의 숫자가 모두 `meta.json`에서 옴. 사진 아래에 글자 없음 |

### 5.2 장소 찾기 `/places`

| 항목 | 내용 |
|---|---|
| 영역 | 헤더(검색), 필터 막대, 목록 패널(결과 줄, 범위 안내, 카드, 위치 없는 장소 묶음), 지도(마커, 묶음, 컨트롤, 범례, 이 지역 보기 버튼) |
| 컴포넌트 | HeaderSearch, TypeSegment, FilterChip, FilterPanel, FilterSheet, ResultBar, SortMenu, ActiveFilterChips, ScopeNotice, PlaceList, PlaceCard, NoLocationGroup, MapView, PlaceMarker, ClusterMarker, MapLegend, AreaSearchButton, MapPreviewCard |
| 데이터 | `meta.json`, `places-index.json` |
| 상태 | 불러오는 중, 결과 없음(완화 제안), 지도 실패(목록 유지), 버전 불일치 |
| 완료 기준 | 7.2의 표본 필터 결과와 건수가 같음. 필터를 바꾸면 목록·지도·건수가 함께 바뀜. URL만으로 같은 상태가 다시 열림. 키보드만으로 검색 → 필터 → 장소 선택이 됨. 390에서 가로 스크롤 없음 |

### 5.3 장소 상세 `/places/{place_id}`

| 항목 | 내용 |
|---|---|
| 영역 | 머리, 사진, 행동, 조건 요약, 무장애 원문, 근처 공영주차장 후보, 같은 장소일 수 있는 기록, 연결된 자료, 출처와 검증 상태, 원천 데이터 링크 |
| 컴포넌트 | PlacePanel, PlaceHeader, SourceChips, ImageWithLicense, ConditionRow, EvidenceDisclosure, AccessibilityList, NearbyParkingList, IdentityCandidateNote, RelationHub(작은 변형), SourceAttribution, VerificationTag |
| 데이터 | `places/{place_id}.json` |
| 지도(데스크톱) | 선택 마커 강조, 주차 후보 마커 P1~P3, 반경 300m 점선 원, 후보 레코드 마커의 점선 고리 |
| 상태 | 없는 `place_id` → "이 장소를 찾을 수 없습니다" + 장소 찾기 링크. `RETIRED` → "원천에서 사라진 장소입니다" + 마지막 기록. `MERGED` → 남은 장소 링크 |
| 완료 기준 | 7장의 곳별 기대 표시와 문구가 같음. 적용 대상 아닌 조건의 행이 없음. 주차 거리 숫자는 근거 펼침에만 있음. 두 동일 장소 후보가 합쳐 보이지 않음 |

### 5.4 장소 원천 데이터 `/places/{place_id}/data`

| 항목 | 내용 |
|---|---|
| 탭 | 요약, 원천 레코드, 조건 관측, 관계, XML, JSON-LD |
| 데이터 | `places/{place_id}.json`, 표본이면 `formats/{place_id}.json` |
| 규칙 | 좌표·IRI·해시는 Mono, 복사 버튼. 기본 판정 행에는 "관측 없음 · 기본 규칙". 운영 데이터에 XML·JSON-LD가 없으면 그 탭을 빼지 않고 "이 장소의 XML은 아직 만들지 않았습니다" |
| 완료 기준 | 경암동 철길마을의 조건 관측 탭에 31행(28 + 반려동물 + 주차 + 운영시간), 그중 운영시간 1행이 기본 규칙 |

### 5.5 데이터셋 `/data/datasets`

| 항목 | 내용 |
|---|---|
| 데이터 | `datasets.json`(카탈로그 7행) |
| 규칙 | 이용 조건 원문 그대로. "확인 필요"·"장소 미등록" 표시. 비고는 펼침. 포털 링크는 새 탭 |
| 완료 기준 | 7행 모두 보임. 공영주차장·법정동의 이용 조건에 "확인 필요" 표시 |

### 5.6 연결 관계 `/data/links`

| 탭 | 행 | 열 | 기본 거르기 |
|---|---|---|---|
| 원천 연결 | 186(공유 contentid) | 장소, 원천 레코드, 근거, 결정 출처 | 원천별(무장애 72·반려동물 114) |
| 동일 장소 후보 | 47 | 양쪽 레코드, 근거, 신뢰 등급, 모호, 결정, 검토 상태, 구형 상태 | 모호한 것 먼저 |
| 매칭 평가 | 125 | 대상 레코드, 평가 상태, 결과, 방법, 기록일 | 평가 안 함 74 |
| 주차 근접 | 8,499 | 기준 장소, 주차장, 순위, 거리(직선, 좌표계 미확인) | 기준 장소 이름순 |

- 행 수는 계약 4.4·9장 값이다 [확인]. 화면은 표에서 센다.
- 상태 이름 통일(블루프린트 8.4). 원래 코드는 마지막 열에 Mono로.
- 주차 근접 탭의 거리 열 머리는 "좌표 간 직선거리(좌표계 미확인)"로 쓴다. 이 탭은 탐색자 화면이라 숫자를 열로 둔다.
- 8,499행은 가상 스크롤 또는 페이지 나눔(100행).

### 5.7 표현 비교 `/data/formats`

| 항목 | 내용 |
|---|---|
| 데이터 | `formats/{place_id}.json`: `{xml_fragment, jsonld_fragment, field_map[], meta: {xml_contract_version, xml_manifest_sha256, jsonld_context, validation: null}}` |
| 만드는 법 | XML에서 그 장소의 `place` 요소와 관련 `sourceRecord`·`spatialRelation`·`matchEvaluation`·`matchCandidate`를 뽑는다. JSON-LD에서 그 장소 노드와 그것이 가리키는 노드(`SourceRecord`, `AdminArea`, `Concept`, `SpatialRelation`, `MatchCandidate`, `Activity`)를 뽑는다. 줄 번호 범위를 대응표에 기록한다 |
| 규칙 | 검증 결과가 `null`이면 "XSD 검증 결과 미연결". 차이만 보기 켜면 "같음" 행을 숨김 |

**대응표** [확인: 두 표본에서 직접 대조]

| 정보 | XML | JSON-LD | 비교 |
|---|---|---|---|
| 장소 ID | `place/@id` | `identifier` | 같음 |
| 장소 IRI | `place/@iri`(`{BASE}/place/tourapi/2605528`) | `@id`(`place/tourapi/2605528`, 상대 IRI) | 표현 다름 |
| 장소 상태 | `place/@status` | `placeStatus` | 같음 |
| 기준 원천 | `place/@type`, `@anchorRecord`(`tourapi:2605528`) | `anchorSourceRecord`(`source/tourapi/2605528`) | 표현 다름 |
| 이름 | `name` | `name`(`@language: ko`) | 같음 |
| 분류 | `category/@concept` + 본문 라벨 | `category` → `Concept`의 `notation`·`prefLabel` | 표현 다름 |
| 주소 | `address` | `address` | 같음 |
| 행정구역 | `region/@code`·`@level` | `inAdminArea` → `AdminArea`의 `identifier`·`adminLevel` | 표현 다름 |
| 좌표 | `location/@lat`·`@lng` | `latitude`·`longitude` | 같음 |
| 좌표계 상태 | `location/@crs` | `crsStatus` | 같음 |
| 위치 계산 가능 | 없음(`location` 유무로만) | `routable` | JSON-LD에만 |
| 원천 연결 | `sourceLink/@record`·`@basis`·`@decision`·`@evidence` | `hasSourceRecord` | XML이 더 많음 |
| 원천 레코드 | `sourceRecord/@lifecycle`·`@cleanRowSha1`, `name` | `SourceRecord`의 `datasetId`·`cleanFile`·`cleanRowId`·`cleanRowSha1`·`sourceNaturalId`·`lifecycle` | 표현 다름 |
| 조건 판정 | `assertion/@condition`·`@status`·`@reason`·`@qualifier`·`@conflict`·`@rule` | `ConditionAssertion`의 `conditionType`·`conditionStatus`·`reasonCode`·`qualifier`·`conflict`·`resolutionRule`·`observationCount` | 같음 |
| 조건 원문 값 | `observation` 본문과 `@field` | `observationId`만 | XML에만 |
| 기본 판정 | `conditionCatalog/condition/appliesTo@defaultStatus` | 없음 | XML에만 |
| 출처 | `observation/@record`, `sourceLink/@record` | `wasDerivedFrom`(장소·판정·관계마다) | 표현 다름 |
| 근처 주차장 | `spatialRelation/@subject`·`@object`·`@distanceM`·`@rank`·`@crs` + 묶음 속성 | `SpatialRelation`(+ `evidence`, `radiusM`, `wasGeneratedBy` → `Activity`) | 표현 다름 |
| 동일 장소 후보 | `matchCandidate` + `scores` + `legacy` | `MatchCandidate`(`distanceM`, `nameSimilarity`) | XML이 더 많음 |
| 매칭 평가 | `matchEvaluation` | 없음 | XML에만 |
| 범위 밖 레코드 | `sourceRecord@lifecycle="OUT_OF_SCOPE"` + `exclusion` | 없음 | XML에만 |
| 계약 버전 | 루트 `@contractVersion`·`@contractManifestSha256` | 없음 | XML에만 |
| 표본 선정 이유 | `sampleSelection/selected` | 없음 | XML에만 |

### 5.8 자료 필요 화면(조건 집계, 컬럼 명세, 품질·검증)

| 화면 | 필요한 파일 | 연결 전 표시 |
|---|---|---|
| 조건 집계 `/data/coverage` | `data/contract/condition_coverage.csv` | "조건 집계 파일이 연결되지 않았습니다. 필요한 파일: condition_coverage.csv" |
| 컬럼 명세 `/data/columns` | `docs/data_design/column_dictionary/*_columns.csv`, `JDT_column_dictionary_detailed.csv`(초안 6.3) | 같은 형식 |
| 품질·검증 `/data/quality` | `logs/wk05_k_metrics.csv`, `logs/wk05_validation.csv`(초안 6.3) 또는 계약 검사 로그 | 같은 형식. 연결 뒤 "보유율"과 "공식 검증률"을 다른 열로 |

### 5.9 예정 화면(지식그래프, SPARQL, 추론·질의응답)

| 항목 | 내용 |
|---|---|
| 컴포넌트 | PlannedFeature 하나 |
| 내용 | 할 일 한 문장, "아직 만들지 않았습니다", 필요한 산출물과 단계, 계약 6장 관계 모델 표, 역량 질문 문장(결과 없음) |
| 금지 | 입력란, 실행 버튼, 결과 표, 그래프 그림, 대기열·진행률, "곧 제공" 배너 |
| 완료 기준 | 이 페이지에 상호작용 요소가 링크 외에 없음 |

### 5.10 표시 기준 `/guide`

블루프린트 6.5의 6개 절. 상태 문구는 3장의 표와 같은 원본에서 만든다(문구를 두 번 쓰지 않는다).

---

## 6. 컴포넌트 명세

각 컴포넌트는 역할, 받는 값, 상태, 접근성, 규칙만 적는다. 크기·색은 블루프린트 9장의 토큰을 쓴다.

### 6.1 앱 틀

**AppShell** — 헤더 + 본문. 헤더 높이 64/56 고정, 불투명, 아래 1px 선. 본문은 화면 종류별 배치(블루프린트 9.4). 받는 값: `variant: home | explore | data | doc`.

**HeaderSearch** — 장소 이름 입력과 제안 목록.
- 받는 값: `query`, `onSubmit`, `onPick(place_id)`, `variant: hero | header`.
- 상태: 비어 있음, 입력 중(300ms 지연), 제안 있음(최대 8, 유형별 묶음), 제안 없음("일치하는 장소 없음").
- 접근성: `role="combobox"`, 제안은 `listbox`, ↑↓·Enter·Esc. 입력란 위에 보이는 라벨 "장소 이름".
- 규칙: 히어로 변형의 버튼 문구 "장소 찾기". 헤더 변형은 버튼 없이 Enter.

**ScopeNotice** — 범위 안내 한 줄. 받는 값: `meta.scope`, `meta.contract_version`. 13px 보조색. 링크 "범위 안내"(→ `/guide`).

**DataNav** — 데이터 영역 보조 메뉴. 기능 등록부를 읽어 사용 가능 → 자료 필요 → 예정 순으로 묶는다. 예정 항목은 회색, 단계 표시, 호버 반응 없음.

**SkipLinks** — "목록으로 건너뛰기", "지도 건너뛰기". 초점을 받기 전에는 보이지 않는다.

### 6.2 찾기

**TypeSegment** — 전체·관광지·음식점·주차장. 하나 선택. 선택된 칸 `--g-alt` 바탕 + 잉크 글자. `role="radiogroup"`.

**FilterChip** — 지역·반려동물·무장애·주차.
- 상태: 기본(테두리 `--field-line`), 열림, 적용됨(잉크 테두리 + 값 요약, 예 "반려동물: 동반 가능만").
- 높이 36, 터치 영역 44. 누르면 FilterPanel.

**FilterPanel**(데스크톱) / **FilterSheet**(휴대폰)
- 받는 값: `filter`, `value`, `counts`, `onChange`.
- 내용: 라디오 3개(상관없음·먼저·만) + 보조 선택(전 구역만, 무장애 항목) + 선택지별 건수 + 고정 안내 문장(블루프린트 7.2).
- 데스크톱은 고르는 즉시 적용, Esc·바깥 클릭으로 닫음. 휴대폰 시트는 전체 화면, 아래 "n곳 보기" 버튼(채운 버튼), 위 "모두 지우기".
- 접근성: 패널 열리면 첫 선택지로 초점, 닫으면 칩으로. 건수 변화는 `aria-live`.

**ResultBar** — "장소 n곳", 적용 대상 제외 안내(4.2), 지도 영역 칩, SortMenu.

**SortMenu** — 기본순·이름순. 옆 "정렬 기준" 툴팁에 4.5 규칙.

**ActiveFilterChips**(휴대폰 목록) — 적용된 값마다 지울 수 있는 칩. 여러 줄로 감싼다. 가로 스크롤 없음.

### 6.3 목록

**PlaceList** — 카드 목록. 6,481곳이면 가상 스크롤. 상세에서 돌아오면 스크롤 위치 복원.

**PlaceCard**
- 받는 값: `PlaceSummary`, `selected`, `highlighted`.
- 구성: 이름(17/26·500), 유형 · 지역(14, 보조색), 상태 줄 3개(반려동물·무장애·주차, 적용 대상만), 붙은 원천 표시(13), 오른쪽 사진 88×66(있을 때만).
- 주차장 카드: 상태 줄 대신 "노외주차장 · 근접 후보로 연결된 장소 n곳"(역방향 관계 수).
- 좌표 없음: 유형 줄 끝에 "지도 위치 없음".
- 상태: 기본, 호버(2px 위, 테두리 진하게), 지도 마커 호버로 강조(테두리만), 선택(테두리를 강조색 1px로. 왼쪽 색 막대는 쓰지 않음).
- 카드 전체가 하나의 링크(`/places/{place_id}`). 안에 다른 링크를 두지 않는다.
- 화면 낭독: "경암동 철길마을, 관광지, 경암동. 반려동물 충족 전 구역. 무장애 판정 불가, 원문 7항목. 주차 정보 없음, 300m 안 후보 없음."

**NoLocationGroup** — 목록 끝 접힌 묶음 "지도 위치가 없는 장소 n곳". 지도 영역으로 거를 때는 "지도 영역으로 걸러 위치 없는 n곳이 빠졌습니다."

### 6.4 지도

**MapView** — 공급자 중립 래퍼(8장). 받는 값: 장소 요약 목록, 선택 `place_id`, 표시 층(주차 후보, 반경 원), 화면 가림 영역(패널 폭). 내보내는 사건: 마커 누름·호버, 이동 끝, 묶음 누름.

**PlaceMarker**
- 모양: 원(관광지·레저·음식점, 안에 유형 기호), 둥근 사각형(주차장, "P").
- 테두리: 실선 = `declared_wgs84`, 점선 = `assumed_wgs84_unverified`.
- 상태: 기본(흰 바탕, 잉크 기호), 호버(2px 잉크 고리), 선택(강조색 바탕, 흰 기호, 1.25배, 위로), "먼저" 필터에 안 맞음(불투명도 0.45).
- 초점 가능, `aria-label`은 PlaceCard의 낭독 문장과 같음.

**ClusterMarker** — 잉크 바탕 원 + 흰 숫자. 누르면 확대. 선택 장소는 묶지 않음.

**ParkingCandidateMarker** — 둥근 사각형 "P1"·"P2"·"P3"(순위), 테두리 점선(좌표계 미확인). 누르면 주차장 상세.

**SearchRadiusRing** — 선택 장소 둘레 반경 300m 측지 원, 1.5px 점선 잉크 40%, 채움 없음. 장소와 주차장을 잇는 선을 그리지 않는다.

**MapLegend** — 접힘 기본. 마커 모양 3종, 실선·점선 테두리, 점선 원, P 순위. 선택 장소에 후보가 있을 때만 점선 원·P 항목을 보인다.

**AreaSearchButton** — 지도 이동 뒤 "이 지역 장소 보기". 누르면 `bbox` 적용.

**MapPreviewCard**(휴대폰) — 화면 아래 고정, `--shadow-map`. 이름, 유형·지역, 상태 기호 3개, 사진(있으면), "상세 보기"(채운 버튼).

### 6.5 상태

**StatusGlyph** — 받는 값: `status`. 5종 기호(블루프린트 8.1). 16/20px. 장식이 아니라 의미이므로 `aria-hidden`으로 숨기고 옆 문구가 상태를 말한다.

**ConditionBadge** — 기호 + 13px/500 짧은 문구(3장의 "카드" 열). 바탕 없음. `NO_INFORMATION`·`NOT_COLLECTED` 문구는 보조색.

**ConditionRow**(상세) — 조건 이름(18·500) | 기호 20px + 상세 문장(16) | "근거" 펼침. 사유별 부제(블루프린트 8.1).

**EvidenceDisclosure** — `<details>` 기반. 내용: 원문 값(있으면 그대로), 원천 이름과 레코드 키(Mono), 원천 필드, 사유를 쉬운 말로, 해소 규칙("관측 1개", "관측 없음 · 기본 규칙"), 관측 ID(Mono, 복사). 높이를 움직이는 애니메이션 없이 즉시 펼친다.

**VerificationTag** — 13px 회색 테두리 표시. 값: 확정, 후보, 가정, 확인 전, 확인 필요, 검증 결과 미연결. 색 없음.

**StatusDistributionBar** — 블루프린트 9.2의 막대 명세. 받는 값: 조건, 분모, 상태별 건수. 표 보기 전환. 툴팁은 초점으로도 열림.

### 6.6 상세

**PlacePanel** — 데스크톱 상세 틀(폭 440/400). 위 "← 목록"(또는 "← {돌아갈 장소}"), 오른쪽 "링크 복사". 열릴 때 장소 이름에 초점.

**PlaceHeader** — 이름(24/34), 유형 · 지역, SourceChips.

**SourceChips** — 붙은 원천만, 13px 테두리 표시. 눌러도 동작 없음(출처 절에 상세가 있다).

**ImageWithLicense** — 받는 값: `image{url, license, width, height}`. 원본 비율 틀, `object-fit: contain`, 캡션 없음. `license`가 없으면 그리지 않음. 제3유형은 호버 확대 없음. 실패하면 자리를 거둔다(빈 틀 금지). 라이선스 문구는 SourceAttribution이 쓴다.

**AccessibilityList** — 네 묶음, 묶음마다 원문 있는 항목 먼저, 정보 없는 항목은 "정보 없는 항목 n개" 펼침. 맨 위 고정 문장 "원문은 시설 안내를 옮긴 것이며, 조건 충족을 판정한 것이 아닙니다." 묶음 전체가 미수집이면 3.3의 대체 문장 하나.

**NearbyParkingList** — 순위 순 행: 순위 표시, 주차장 이름, 유형, 주소, 행 링크. 아래 고정 문장(3.4 `INDETERMINATE`). 각 행 근거 펼침에 직선거리와 관계 근거 문장. 대상 장소를 못 읽으면 "주차장 정보를 불러오지 못했습니다(relation {id})".

**IdentityCandidateNote** — 후보마다: "{원천} 기록 ‘{이름}’이 같은 장소일 수 있습니다." + 근거(이름 유사도, 좌표 차이 m) + 상태("미검토", 모호하면 "같은 점수의 다른 후보가 있어 모호함") + 상대 장소 링크. 평가 안 함이면 "인허가 정보와 대조하지 않았습니다." 구형 상태 이름(`EXACT_MATCH`)은 근거 펼침에만, 계약의 설명 문장과 함께.

**RelationHub** — 정지 허브 그림. 가운데 이 장소, 실선 가지(같은 contentid 원천), 점선 가지(주차 후보, 동일 장소 후보), 선 없는 점선 원(미수집 원천). 노드 8개까지, 넘으면 "외 n건". 바탕 무늬·펄스·글로우 없음. 대체 글은 같은 내용을 문장으로. 홈 4절 변형은 560×340, 상세 변형은 392×220 [가정].

**SourceAttribution** — 원천 레코드마다 한 행: 데이터셋 이름, 제공기관, 원천 ID(Mono), 수집일, 이용 조건(+ VerificationTag). 사진 행: "사진: 한국관광공사, 공공누리 제{n}유형(조건)". 시간 행: 정보 수정일(운영시간 아님), 데이터 기준일(주차장). 검증 행: 위치 좌표계, 주소 공식 검증, 지역 수준.

### 6.7 데이터

**DatasetTable** — 블루프린트 6.4. 행 펼침으로 비고. 휴대폰은 카드.

**LinkTable** + **EvidencePanel** — 5.6. 탭(클릭 전환, 인디케이터 240ms 이동), 표, 오른쪽 근거 패널(휴대폰은 행 아래 펼침).

**FormatCompare** = **FieldMapTable** + **CodePane** ×2
- FieldMapTable: 5.7 대응표. 행 선택 → 두 CodePane의 해당 줄 범위를 `--g-alt` 바탕으로 강조하고, 각 창 안에서만 스크롤.
- CodePane: Mono 13/20, 줄 번호, 접기, 복사. 문법 색은 잉크·보조색·강조색 세 단계만. 창 안 가로 스크롤 허용.
- 휴대폰: 탭 "대응표 | XML | JSON-LD". 대응표 행을 누르면 해당 탭으로 가서 줄로 이동.

**SourceRecordTabs** — 5.4의 탭 묶음.

**PlannedFeature** — 5.9.

### 6.8 공용

**Button** — 채운(주 행동, 화면에 하나), 테두리(보조). 높이 44, 반경 8, 글자 16. 호버·누름은 블루프린트 9.8. 화살표가 필요한 버튼만 `arrow-up-right`(바깥 링크).

**Link** — 강조색 글자, 1px 연한 밑줄이 호버 때 잉크로 그려짐. 바깥 링크에 `arrow-up-right`.

**EmptyState / ErrorState / LoadingState** — 블루프린트 8.6의 문구와 행동. 그림을 넣지 않는다.

---

## 7. 표본 16곳 확인표

구현 뒤 표본을 화면 데이터로 만들어 아래와 같이 보이는지 확인한다. 값은 모두 XML·JSON-LD 표본에서 확인했다 [확인]. "기본"은 3.1의 기본 판정 복원 결과다. 지역 이름은 주소에서 읽은 것이라 [가정]이다.

### 7.1 곳별 기대 표시

| 장소(`place_id`) | 지도 | 지역 | 반려동물 | 무장애 | 주차 | 운영시간 | 연결·후보 | 확인할 점 |
|---|---|---|---|---|---|---|---|---|
| 충남옥 `P-foodservice-1973001002173391` | 없음(좌표 없음) | 군산시(동 미확인) | ○ 정보 없음(`PET_FIELD_EMPTY`) | ◌ 미수집(기본 `ACC_NOT_IN_SOURCE`) | ◌ 미수집(기본 `PARKING_NOT_ROUTABLE`) | ◌ 미수집(기본) | 없음 | 목록 끝 "지도 위치 없음" 묶음. 주소 검색 버튼 없음(시군구 주소) |
| 발렌타인 `P-foodservice-1989001002173857` | 점선 테두리 | 군산시(동 미확인) | ◐ 판정 불가, 원천 표기 "N" | ◌ 미수집(기본) | ◐ 후보 3곳 | ◌ 미수집(기본) | 후보 주차장 3곳이 표본에 없음 | "N"을 "불가"로 쓰지 않음. 후보 목록에 "주차장 정보를 불러오지 못했습니다" |
| 씨앤와이컴퍼니(C&Y COMPANY) `P-foodservice-1999001002176924` | 점선 | 군산시(동 미확인) | ○ 정보 없음 | ◌ 미수집(기본) | ◐ 후보 3곳 | ◌ 미수집(기본) | 없음 | 이름의 `&`·괄호가 카드·제목·URL·XML 조각에서 깨지지 않음 |
| 새만금횟집 `P-foodservice-2008001002180648` | 점선 | 군산시(동 미확인) | ○ 정보 없음 | ◌ 미수집(기본) | ○ 후보 없음 | ◌ 미수집(기본) | 동일 장소 후보 ↔ `P-tourapi-2568786`: MEDIUM, 모호, 미검토 | 두 새만금횟집이 따로 나옴. "같은 점수의 다른 후보가 있어 모호함" |
| 해송 `P-foodservice-2008001002180707` | 점선 | 군산시(동 미확인) | ○ 정보 없음 | ◌ 미수집(기본) | ◐ 후보 1곳 | ◌ 미수집(기본) | 동일 장소 후보 ↔ `P-tourapi-2569129`: HIGH, 이름 유사도 1.0, 2.1m, 미검토 | 두 해송이 따로 나옴. 근거 펼침에 구형 상태 `EXACT_MATCH`와 "식별자 일치가 아니므로 SAME이 아니다" |
| 삼학동 1 `P-parking-PARK-0040` | 점선, 사각 P | 금광동 | 행 없음 | 행 없음 | 행 없음 | ◐ 00:00~23:59, 확인 전 | 동국사(군산)의 후보 1 | 주소 원문 "전북특별자치도 군산시 동 국사길19, (금광동 , 베르하임)" 그대로 |
| 월명동 11 `P-parking-PARK-0090` | 점선, P | 월명동 | 행 없음 | 행 없음 | 행 없음 | ◐ 확인 전 | 동국사(군산)의 후보 3 | |
| 월명동 2 `P-parking-PARK-0162` | 점선, P | 명산동 | 행 없음 | 행 없음 | 행 없음 | ◐ 확인 전 | 동국사(군산)의 후보 2 | 이름은 "월명동"이지만 지역은 명산동 코드. 이름을 고치지 않음 |
| [군산 구불길] 구불1길 비단강길 `P-tourapi-1034132` | 실선 | 내흥동 | ○ 정보 없음(`PET_NO_DATA`) | ◌ 미수집(기본) | ○ 후보 없음 | ◌ 미수집(기본) | 반려동물 원천 실선 | "동반할 수 없다는 뜻이 아닙니다" 문장. 이름순에서 대괄호 무시 |
| 동국사(군산) `P-tourapi-129509` | 실선 | 금광동 | ◌ 미수집(기본 `PET_NOT_QUERIED`) | ◌ 미수집(기본 `ACC_NOT_IN_SOURCE`) | ◐ 후보 3곳 | ◌ 미수집(기본) | 후보 1 삼학동 1(51.6m), 2 월명동 2(206.9m), 3 월명동 11(230.6m) | 지도에 P1~P3와 300m 점선 원. 거리 숫자는 근거 펼침에만. 잇는 선 없음 |
| 등대로 `P-tourapi-1305903` | 실선 | 비응도동 | ◌ 미수집(기본) | ◌ 미수집(`ACC_DETAIL_NOT_COLLECTED`, 28항목) | ○ 후보 없음 | ◌ 미수집(기본) | 무장애 원천 실선. 매칭 평가 안 함 | "무장애 목록에는 있지만 상세를 받지 않았습니다." "인허가 정보와 대조하지 않았습니다." |
| 금강호 관광지 `P-tourapi-1624685` | 실선 | 성산면 성덕리 | ○ 정보 없음(`PET_NO_DATA`) | ◐ 원문 5항목 | ○ 후보 없음 | ◌ 미수집(기본) | 무장애·반려동물 원천 실선(원천 3개) | 지역이 리 수준 → 성산면으로 묶임. 원문: 점자블록, 출입통로, 주차, 화장실, 접근로 |
| 새만금횟집 `P-tourapi-2568786` | 실선 | 군산시(동 미확인) | ○ 정보 없음 | ◐ 원문 5항목 | ○ 후보 없음 | ◌ 미수집(기본) | 동일 장소 후보 ↔ 식품접객업 새만금횟집, 모호 | 도로명 주소가 있지만 지역 코드는 시군구 수준. 주소 검색 버튼은 보이고 지역은 "동 미확인" |
| 해송 `P-tourapi-2569129` | 실선 | 군산시(동 미확인) | ○ 정보 없음 | ◌ 미수집(기본) | ◐ 후보 1곳 | ◌ 미수집(기본) | 동일 장소 후보 ↔ 식품접객업 해송, HIGH | 식품접객업 해송과 좌표가 다름(서로 2.1m) |
| 경암동 철길마을 `P-tourapi-2605528` | 실선 | 경암동 | ● 전 구역 | ◐ 원문 7항목 | ○ 후보 없음 | ◌ 미수집(기본) | 무장애·반려동물 원천 실선 | 홈 히어로·앱 프레임의 기준 장소. 무장애 `parking` 원문 "장애인 주차장 있음"과 주차 "후보 없음"을 한 문장으로 합치지 않음 |
| 금강습지생태공원 `P-tourapi-2606117` | 실선 | 성산면 성덕리 | ● 일부 구역 | ◐ 원문 3항목 | ○ 후보 없음 | ◌ 미수집(기본) | 무장애·반려동물 원천 실선 | "전 구역만"에서 빠짐. `helpdog` 원문 "동반가능_시각장애인 편의시설"이 반려동물 조건에 섞이지 않음 |

### 7.2 표본 필터 결과

| 필터 | 결과 | 곳 |
|---|---:|---|
| 없음 | 16 | 지도 마커 15(충남옥 제외) |
| 유형 관광지 | 5 | 경암동 철길마을, 금강습지생태공원, 금강호 관광지, 동국사(군산), 구불1길 비단강길 |
| 유형 음식점 | 8 | TourAPI 3 + 식품접객업 5 |
| 유형 음식점, 식품접객업 제외 | 3 | 등대로, 새만금횟집, 해송(TourAPI) |
| 유형 주차장 | 3 | |
| 지역 "동 미확인"만 | 7 | 식품접객업 5 + 새만금횟집·해송(TourAPI) |
| 반려동물 동반 가능만 | 2 | 경암동 철길마을, 금강습지생태공원. 안내 "주차장 3곳은 이 조건의 적용 대상이 아니라 빠졌습니다." |
| 반려동물 전 구역만 | 1 | 경암동 철길마을 |
| 무장애 원문 있는 곳만 | 4 | 금강호 관광지, 새만금횟집(TourAPI), 경암동 철길마을, 금강습지생태공원 |
| 무장애 항목 접근로 | 4 | 위 4곳 |
| 무장애 항목 화장실 | 2 | 금강호 관광지, 경암동 철길마을 |
| 무장애 항목 엘리베이터 | 1 | 새만금횟집(TourAPI) |
| 주차 후보 있는 곳만 | 5 | 발렌타인, 씨앤와이컴퍼니(C&Y COMPANY), 해송(식품접객업), 동국사(군산), 해송(TourAPI) |
| 반려동물 동반 가능만 + 무장애 원문 있는 곳만 | 2 | 경암동 철길마을, 금강습지생태공원 |
| 위 + 주차 후보 있는 곳만 | 0 | 완화 제안이 나와야 함(예: 주차를 "먼저"로 → 2곳) |
| 반려동물 먼저(거르지 않음) | 16 | 경암동 철길마을·금강습지생태공원이 맨 앞, 주차장 3곳이 맨 뒤 |

---

## 8. 지도 연동 요구

지도 공급자는 정하지 않았다 [결정 필요]. 어느 공급자든 아래를 만족해야 한다.

| 항목 | 요구 |
|---|---|
| 좌표 | 원천 좌표(EPSG:4326 가정)를 변환하지 않고 그대로 찍는다. 좌표계 상태는 마커 모양으로만 넘긴다 |
| 바탕 지도 | 무채색에 가까운 스타일. 공급자의 가게·관광지 아이콘(POI)은 숨긴다. JDT 마커와 다른 정보가 섞이면 출처가 흐려진다. 도로명·동 이름은 한국어로 둔다 |
| 마커 | HTML 또는 벡터 마커로 실선·점선 테두리, 선택 상태, 초점 가능, `aria-label` |
| 묶음 | 6,481점을 브라우저에서 묶는다. 선택 장소는 묶지 않는다 |
| 도형 | 반경 300m 측지 원(점선). 선(경로)은 그리지 않는다 |
| 화면 맞춤 | 데스크톱에서 목록 패널이 가리는 왼쪽 440px을 빼고 맞춘다 |
| 사건 | 마커 누름·호버·초점, 이동 끝, 묶음 누름 |
| 움직임 | 이동 600ms 이내. 움직임 줄이기 설정이면 즉시 |
| 출처 표기 | 공급자 약관대로 지도 모서리 + 푸터 출처 한 줄 |
| 키 | 비밀 키를 브라우저 코드에 넣지 않는다. 도메인 제한 키 또는 서버 경유 [결정 필요] |
| 길찾기 | 지도 앱 연결은 주소 문자열 검색으로만(좌표·경로 없이). 도로명·지번 주소가 있을 때만 |

---

## 9. 접근성과 성능 기준

### 9.1 접근성

- WCAG 2.2 AA를 목표로 한다. 글자 대비 4.5:1(블루프린트 9.1·9.2 계산값), 비텍스트 3:1(입력란 테두리 `--field-line` 3.49:1).
- 상태는 기호 모양 + 문구. 색만으로 구별하지 않는다.
- 모든 기능을 키보드로 쓸 수 있다. 지도는 목록이 대신할 수 있다.
- 터치 영역 44×44. 초점 고리 2px 강조색.
- 결과 건수 변화 `aria-live="polite"`. 패널 열고 닫을 때 초점 이동(블루프린트 7.6).
- 움직임 줄이기 설정 존중.
- 한글 줄바꿈 `keep-all`(제목·라벨·버튼).

### 9.2 성능 [가정]

| 항목 | 기준 |
|---|---|
| `places-index.json` | 압축 후 500KB 이하 목표. 넘으면 필드 축약(키 짧게, 무장애는 원문 있는 항목 이름만) |
| 첫 화면 | 장소 찾기에서 목록이 지도보다 먼저 그려진다. 지도는 목록 뒤에 초기화 |
| 목록 | 가상 스크롤. 카드 썸네일 `loading="lazy"`, 크기 지정으로 흔들림 없음 |
| 서체 | Google Fonts 한글 분할 파일(유니코드 범위) 사용, `display=swap` |
| 홈 | 히어로 사진 1장만 즉시, 나머지 지연. 실시간 지도 없음 |

---

## 10. 확장 인터페이스

아래는 언어와 무관한 모양이다. 구현 언어로 옮겨 쓴다.

```text
FeatureEntry {
  id: "graph" | "sparql" | "reasoning" | "coverage" | ...
  route: "/data/graph"
  label: "지식그래프"
  status: "live" | "needs-data" | "planned"
  stage: "S5" | "S6" | null
  needs: ["Turtle", "SHACL 형상"]          # 자료 필요·예정일 때 보여 줄 것
}

RelationProvider {
  placeRelations(place_id) -> RelationView   # 지금: 화면 JSON. 나중: SPARQL 결과를 같은 모양으로
}

Provenance = "observed" | "default" | "inferred" | "predicted"
  inferred:  규칙 ID와 전제 판정 목록을 함께. 상태 기호 옆 "추론" 표시
  predicted: 모델 버전과 점수. 상태는 항상 후보(CANDIDATE). 자동으로 확정하지 않는다(초안 9장)

AnswerView {                                  # S6 질의응답
  answer, citations[{triple | source_record_key}], unknowns[]
  규칙: unknowns를 숨기지 않는다. NOT_COLLECTED·NO_INFORMATION을 "불가"로 바꾸지 않는다
}
```

- 메뉴·라우팅은 `FeatureEntry`만 읽는다. 상태를 `planned`에서 `live`로 바꾸면 메뉴에 나타나고, 그 전에는 설명 페이지만 열린다.
- 상세의 연결 절, 연결 관계 화면은 `RelationProvider`만 부른다. 데이터 출처를 바꿔도 컴포넌트는 그대로다.
- 3장의 문구 표에 `inferred`·`predicted` 행을 더할 자리를 둔다. 지금은 비어 있고, 그 값이 오면 3장 서두의 오류 처리.

---

## 11. 적용 순서 제안

코드 변경은 팀이 정한다. 위험이 낮은 순서로 적었다.

1. **화면 데이터 만들기**: 1.2의 파일 묶음, 3장 문구 표, 3.1 기본 판정 복원. 7장 표본으로 단위 시험(3.6 포함).
2. **목록과 필터(지도 없이)**: 장소 찾기의 목록·필터·검색·URL. 7.2 결과 확인.
3. **장소 상세**: 조건·근거·연결·출처. 7.1 확인.
4. **지도**: 공급자 결정 뒤 8장 요구로 연결.
5. **데이터 영역**: 데이터셋, 연결 관계, 표현 비교, 원천 데이터. 자료 필요·예정 화면.
6. **홈과 표시 기준**.
7. **Taste 검사**: 검사기 사용을 승인하면 실험실 CLAUDE.md의 절차로 필요한 스크립트만 켜서 1440·1024·820·768·390을 확인한다. 승인 전에는 블루프린트 12장 체크리스트로 사람이 본다.

---

## 12. 미해결 사항

블루프린트 13장의 가정·결정 목록에 더해, 구현 쪽에서 확인할 것:

| 질문 | 왜 필요한가 |
|---|---|
| `places.csv`에 계약 2장 표준 필드(`addr`, `k1_*`, `k2_*`, `k3_*`, `k5_*`)가 그대로 있는가 | 2.1의 출처 열 |
| 사진·정보 수정일·주차장·음식점 속성을 정제본에서 붙일 때 행 해시 대조를 어디서 하는가 | 2.2 |
| 화면 JSON 생성을 계약 산출물 생성과 같은 결정성(같은 입력 → 같은 바이트)으로 만들 것인가 | 데이터 버전 비교, 캐시 |
| 무장애 요약 규칙(3.3)을 계약에 넣을 것인가, 화면 규칙으로 둘 것인가 | 필터 결과의 근거 |
| 식품접객업 `PET_OUTIN_YN` 공식 의미가 확인되면 문구 표를 어떻게 바꿀 것인가 | 3.2 |
| `{BASE}` 도메인 | IRI 표시, 표현 비교 |
