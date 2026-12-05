# 09 수정 권고 — 패치 제안(적용하지 않음)

이 문서의 변경은 **모두 제안**이다.
- 이번 감사에서 프로젝트 파일(원천·정제·어휘표·생성기·RDF·뷰어)은 하나도 고치지 않았다.
- 줄 번호는 감사 시점 HEAD 4290341 기준이다.

전체 목록은 `evidence/issue_register.csv`에 있다. ISS-01~22는 수정 필요, NF-01~08은 수정 금지다.

## 0. 적용 순서

| 순서 | 할 일 | 이유 |
|---|---|---|
| 1 | ISS-01 축제 진술 중단 | P0. 근거 없는 사실이 공식 원천 출처로 표시돼 있다 |
| 2 | ISS-02 어휘표 O열 19칸 · ISS-08 비고 3행 | 문서만 고치면 된다. 발표 수치(19행)와 바로 연결된다 |
| 3 | ISS-05 보조 원천 좌표계 상태 | 생성기 한 줄. 다른 원천과 규칙을 맞춘다 |
| 4 | ISS-03·04·07·10·11·12 | **팀 결정이 먼저 필요하다.** 결정 전에는 고치지 않는다 |
| 5 | 나머지 P2(기록·문서·도구) | |

고친 뒤 재검증하는 방법은 §4에 있다.

## 1. P0·P1

### ISS-01 [P0] 축제 이벤트의 근거 없는 사실 14값

**상황**
- `scripts/jsonld/mapping_graph.py` 307–323행은 `data/festivals/gunsan_festivals.csv`의 start·end·desc·venue·emoji를 schema:startDate·endDate·description·location·disambiguatingDescription으로 진술한다.
- 같은 노드에 `prov:wasDerivedFrom <source/tourapi/{content_id}>`가 붙어 있다.
- CSV note 열은 이 값들의 출처를 ‘popup.html 시안(커밋 30edcfe)’·‘기간 미확인’으로 적고 있다.

**권고안 A(권장): 공식 원천이 붙기 전까지 진술하지 않는다**

```diff
     for r in read_rows(ROOT / "data/festivals/gunsan_festivals.csv"):
         s = URIRef(base + "event/" + quote(r["id"], safe=""))
-        p = URIRef(base + "place/tourapi/" + r["content_id"])
         g.add((s, RDF.type, SCHEMA.Event));g.add((s, DC.identifier, Literal(r["id"])))
         g.add((s, SCHEMA.name, Literal(r["name"], lang="ko")))
         g.add((s, PROV.wasDerivedFrom, URIRef(base + "source/tourapi/" + r["content_id"])))
-        for key, pred in (("start", SCHEMA.startDate), ("end", SCHEMA.endDate)):
-            if r.get(key):
-                g.add((s, pred, Literal(r[key], datatype=XSD.date)))
-        if r.get("desc"):
-            g.add((s, SCHEMA.description, Literal(r["desc"], lang="ko")))
-        if r.get("venue"):
-            g.add((s, SCHEMA.location, Literal(r["venue"], lang="ko")))
-        # Emoji is display metadata from the remote fixture, not a facility fact.
-        if r.get("emoji"):
-            g.add((s, SCHEMA.disambiguatingDescription, Literal(r["emoji"])))
+        # 기간·설명·행사장은 공식 원천(TourAPI 행사 상세 eventstartdate·eventenddate·eventplace 또는
+        # 군산시 공고)을 입력에 붙이고 그 출처를 prov로 진술할 수 있을 때만 넣는다. 이모지는 화면 전용.
```

- 함께 `data/jsonld/namespace_config.json`의 `supplementary_sources.festivals` 정책 문구도 고친다.
  - 지금은 ‘실제 입력된 시작/종료 날짜…’다.
  - 바꿀 문구: ‘이름과 TourAPI 레코드 연결만. 기간·설명·행사장은 공식 원천 확보 전 진술하지 않음’
  - 이 문구는 manifest의 `supplementary_mapping_policy`에도 그대로 들어간다.

**권고안 B: 남길 경우**
- 다음을 모두 함께 한다.
  - 출처를 화면 시안 산출물로 바꾼다. 예: `prov:wasDerivedFrom <artifact/data/festivals/gunsan_festivals.csv>`
  - TourAPI 레코드 연결은 이름 근거로만 남긴다.
  - 미검증 상태를 진술한다.
- 다만 새 술어가 필요하다. 그러려면 어휘표에 행을 먼저 추가해야 한다.

**확인하지 못한 영향**
- 축제 팝업 화면이 기간을 그래프에서 읽는지 CSV에서 직접 읽는지는 확인하지 않았다.
- 적용 전에 화면 코드를 확인해야 한다.

**하지 말 것(NF-07)**
- 공식 일정을 추정해 채우지 않는다.

### ISS-02 [P1] 어휘표 O열 19칸

**고칠 곳:** `docs/data_design/GDT_매핑어휘표.xlsx` 매핑어휘표 시트 O열

**제안 내용**
- 엑셀 6·7·13·14·26·36·42·47·64·66·71·72·77·78·79·81·82·83·85행: ‘미반영’ → ‘반영됨’.
- 비고(R열)에 실제 경로와 건수를 덧붙인다. 예: 6행 ‘그래프: 장소에 직접 schema:postalCode 329(PostalAddress 노드 아님 — ISS-03)’.
- 셀 단위 전체 제안(현재 값 → 제안 값, 근거)은 **`evidence/workbook_patch_proposal.csv`**에 있다(23행).
  - O열 19칸
  - R열 비고 3칸(25·35·65행, ISS-08)
  - 88행 비고 1칸(ISS-20)

**함께 할 일**
- 어휘표 파일 수정 시각이 생성기보다 앞서지 않도록 한다. 그래프를 다시 만든 뒤에 어휘표를 저장한다.
- 그러면 19행 같은 불일치가 다시 생기지 않는다.

### ISS-05 [P1] 무장애 음식점 129곳 좌표계 상태 없음

`scripts/jsonld/mapping_graph.py` 300–301행 근처:

```diff
         g.add((p, SCHEMA.latitude, Literal(str(lat), datatype=XSD.decimal)))
         g.add((p, SCHEMA.longitude, Literal(str(lng), datatype=XSD.decimal)))
+        g.add((p, kg.crsStatus, URIRef(base + "concept/crsStatus/assumed_wgs84_unverified")))
```

- 개념 IRI는 식품접객업·주차장이 쓰는 것과 같다.
- **소수 자릿수 규칙은 결정이 필요하다.**
  - 원천 좌표는 6~8자리이고, 지금은 실수 변환 문자열을 그대로 쓴다.
  - 다른 원천처럼 6자리로 맞추면 7~8자리인 값이 바뀐다.
  - 맞출 경우 어휘표에 규칙을 함께 적는다.

### ISS-03 [P1, 결정] schema:postalCode 경로

| 안 | 내용 | 영향 |
|---|---|---|
| A | 어휘표 비고대로 PostalAddress 노드를 만든다(`place/…/address`에 schema:postalCode·streetAddress) | schema:address가 문자열에서 노드로 바뀐다. 장소 6,610곳의 주소 질의와 화면이 모두 바뀐다 |
| B(권장) | 장소 직접 진술을 유지한다. 어휘표 6행 비고를 ‘장소에 직접(정의역 밖, 의도)’으로 고친다 | 그래프 변경 없음. 정의역 밖 329트리플이 문서화된 예외가 된다 |

### ISS-04 [P1, 결정] 무장애 음식점 21곳 분류

- 생성기 296행은 129곳 전부를 `kogdt:food`로 고정한다.
- 원천 faclTyCd ‘휴게음식점·제과점(등)’은 K5 규칙의 cafe_or_snack과 bakery를 한데 묶은 코드다.
- **둘 중 하나로 임의 배정하지 않는다(NF-08).**

선택지는 다음과 같다.
1. 원천 세부 업종을 확보한다. 같은 업소가 식품접객업 인허가에 있으면 그 INDUTY_NM을 쓴다. 단 동일성 확정이 먼저 필요하다.
2. ‘휴게·제과’를 묶는 개념을 어휘표에 정의해 쓴다.
3. 당분간 food를 유지한다. 이때 ‘보조 원천은 업종 세분 안 함’을 어휘표에 적는다.

### ISS-06 [P2] 보조 원천이 어휘표·카탈로그에 없음

- 어휘표에 무장애 음식점 데이터셋 제목 행을 추가한다.
- 추가할 행은 faclInfId·faclNm·lcMnad·faclLat·faclLng·faclTyCd와 선별 규칙(243 → 129)이다.
- `data/metadata/datasets.csv`에 등록하고 publisher를 채운다.

## 2. P2 — 결정 필요

| ID | 내용 | 선택지 | 권장 |
|---|---|---|---|
| ISS-07 | 주차장 데이터 기준일을 장소 176곳의 schema:dateModified로 진술 | 데이터셋 노드(`dataset/PARKING-…`)의 dcterms:modified로 옮김 / 유지하고 어휘표에 예외 기재 | 옮김. 데이터셋 수준 값이다 |
| ISS-10 | TourAPI 행사 4곳·코스 1곳이 장소이면서 Event·TouristTrip. 축제 event/* 노드와 연결 없음 | event 노드에 schema:location으로 장소 노드 연결(생성기 309행의 미사용 변수 `p` 활용) / 두 노드 통합 | 연결. 통합은 장소 정의를 바꾼다 |
| ISS-11 | kogdt:Place가 prov:Entity가 아니어서 prov:wasDerivedFrom 6,614가 정의역 밖 | 온톨로지 선언부(337행 근처)에 `kogdt:Place rdfs:subClassOf prov:Entity` 추가 / 장소에서 wasDerivedFrom을 빼고 원천 레코드에만 둠 | 선언 추가. 이미 SourceRecord 등 4클래스에 같은 선언이 있다 |
| ISS-12 | skos:notation ‘JDT:food’ 17개 | 계약 k5_skos_concept_id 변경 / 유지하고 ‘notation은 계약 코드 문자열’로 어휘표에 기재 | 유지·기재. 생성기는 계약 값을 그대로 넣는다(230행). 계약 변경은 영향이 넓다 |
| ISS-08(35행) | 반려동물 MET 4곳에 amenityFeature 파생 없음 | 파생 구현 / 어휘표 비고에서 파생 문장 삭제 | 팀 결정 |
| ISS-16 | 식품접객업 정제에 주소 범위 규칙 없음 | `scripts/clean/03_clean_foodservice.py`에 SCOPE_outside_gunsan 추가 / 문서만 | 추가. 현재 영향 0이지만 다음 수집의 위험을 막는다 |

## 3. P2 — 문서·기록·도구

| ID | 고칠 곳 | 권고 |
|---|---|---|
| ISS-08(25·65행) | 어휘표 R열 | ‘설계 어휘(amenityFeature·openingHoursSpecification)는 없음. 원천 값은 조건 판정 756·176건으로만 반영’ |
| ISS-09 | 생성기 manifest 작성부(438행) | `held_rules`를 실제 생성 여부로 만들거나 이름을 `review_flagged_rows`로 바꾼다. 지금은 검토상황 열을 옮긴 것이라 7행이 실제와 다르다 |
| ISS-13 | (새 파일) | 어휘표 79행·계약 규칙을 SHACL 형상으로 옮겨 CI에서 돌린다 |
| ISS-14 | 동일성 후보 생성부 | 후보 노드에 거리 산출 좌표(원천)와 방법을 적는다 |
| ISS-15 | `data/contract/match_candidates.csv` | 2순위 후보 레코드 ID를 남긴다 |
| ISS-16 | `data/filtered/gunsan/filter_manifest.json`, 수집 문서 | 원천 추출(주소 또는 기관명)과 필터 기록(주소만) 두 조건을 함께 적는다 |
| ISS-17 | 관측 raw_value 생성부 | 원문 보존이 목적이면 줄바꿈을 유지한다(4건) |
| ISS-18 | 수집 단계 | 공영주차장 포털 원본과 내려받은 날짜를 보관한다 |
| ISS-19 | 정제 문서 | 주소 → 법정동 판정 규칙을 명세로 적는다 |
| ISS-20 | 어휘표 88행 | ‘카탈로그 노드만 있음’ 기재 또는 카탈로그 생성에서 제외 |
| ISS-21 | 12-04 뷰어·문서 | `evidence/viewer_corrections.csv`의 권고 문구 7건 |
| ISS-22 | 문서 | 시간대 없는 dateTime 804 — 추정해 붙이지 않는다. 비교할 때 주의만 적는다 |
| (R-COORD6) | 어휘표 변환 규칙 | 좌표 반올림 방식(부동소수 round / 사사오입)을 한 가지로 적는다 |

## 4. 고친 뒤 재검증

1. 생성기를 다시 실행해 그래프를 만든다. 생성기 실행 방법은 프로젝트 문서를 따른다.
2. 이 감사를 다시 돌린다.
   ```
   py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/run_all.py
   ```
   - 그래프 해시가 바뀌면 `_cache/`는 자동으로 새로 만들어진다.
3. 확인할 검사

| 수정 | 검사 | 기대 |
|---|---|---|
| ISS-01 | OUT-FEST-FACT | UNSOURCED_FACT 0 |
| ISS-02 | MAP-05 | measured 0행 |
| ISS-05 | OUT-BF-CRS · RDF-22 | NOT_VERIFIED 0 · crsStatus 없음 0 |
| ISS-03(안 B) | (그래프 변화 없음) | 어휘표 6행 비고 |
| ISS-07 | RDF-23 dateModified | 정의역 밖 0 |
| ISS-11 | RDF-23 wasDerivedFrom | 정의역 밖 0(장소) |
| ISS-16 | FS-14 | 그대로 PASS. 규칙이 생기면 note 갱신 |

**주의: 일부 검사의 기대값은 이번 스냅숏을 재현하려고 고정한 값이다.**
- 예: MAP-05 = 19, MAP-04 = 45, MAP-07의 12-03 행 목록.
- 수정 후에는 이 검사들이 FAIL로 바뀌는 것이 정상이다.
- 상태 대신 `measured` 값을 보고, 기대값은 새 스냅숏에 맞게 고친다.
- 단위 시험 `scripts/test_audit_rules.py`의 결론 회귀 5건도 같다.

## 5. 고치면 안 되는 것

[01](01_executive_audit.md) §4의 NF-01~08이다.

| ID | 하지 말 것 |
|---|---|
| NF-01 | 동일성 후보 47쌍 병합 · owl:sameAs 생성 |
| NF-02 | 무장애 상세 서술을 MET으로 승격 |
| NF-03 | 식품접객업 PET_OUTIN_YN을 ‘동반 가능’으로 진술 |
| NF-04 | 주차장 00:00~23:59를 실제 운영시간으로 진술 |
| NF-05 | 식품접객업·주차장·무장애 음식점 좌표를 WGS84 확인으로 승격 |
| NF-06 | 근접 주차 8,499를 CANDIDATE에서 확정으로 승격 |
| NF-07 | 축제 일정 추정 |
| NF-08 | 휴게·제과 임의 배정 |

- 모두 근거가 생기기 전에는 바꾸지 않는다.
- 지금 그래프는 이것들을 미확정으로 두고 있으며, 그것이 맞다(RDF-27~32 PASS).
