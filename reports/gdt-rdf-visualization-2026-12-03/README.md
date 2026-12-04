# GDT RDF·JSON-LD 다중 뷰 시각화 (2026-12-03)

기존 `docs/data_design/GDT_매핑_보기.html`에 **연동된 다중 뷰 5개 탭**을 덧붙였다. 장소 하나를 고르면 모든 탭이 같은 장소를 따라가고, 탭마다 다음 질문 하나에 답한다.

| 탭 | 이 화면이 답하는 질문 | 주 시각화 |
|---|---|---|
| 기존 매핑 보기 | (2026-11-24 표본 21곳 화면, 손대지 않음) | 원본 컬럼 · LOV 어휘 매핑 · JSON-LD 코드 · 그래프 |
| **E 개요·흐름** | 데이터가 어느 단계에서 얼마나 남았고, RDF의 연결은 어떤 종류인가? | 숫자 범위 카드 3묶음 · 관계 범주 카드 · 단계별 막대 · UpSet 교차표 · 품질 카드 |
| **A 데이터 계보** | 이 JSON-LD 속성은 어디서 왔으며 어떤 변환을 거쳤나? | 원천 → 정제 → 계약 → RDF → JSON-LD 단계형 DAG(속성별 한 줄) |
| **B RDF 관계 그래프** | 선택 장소가 무엇과, 어떤 근거로 연결되는가? | 선택 장소 중심 ego graph(1홉 + 확장), 관계 범주별 선 모양 |
| **C 매핑 매트릭스** | 매핑어휘표의 컬럼 중 실제 JSON-LD까지 연결·검증된 것은 무엇인가? | 설계 축(어휘표) × 실측 축(현행 파일) 히트맵 표 |
| **D 동일 장소 후보** | 왜 같은 장소의 후보이며, 왜 아직 확정되지 않았는가? | 두 레코드 좌우 비교 · 판정 상자 · 미확정 사유 |

## 실행

빌드 없이 브라우저로 연다. 외부 CDN·라이브러리를 쓰지 않으므로 `file://`로 열어도 동작한다.

```powershell
# 저장소 루트에서
start docs\data_design\GDT_매핑_보기.html
```

- 특정 화면 바로 열기(뒤로 가기·공유용 주소): `GDT_매핑_보기.html#v=lineage&id=/kogdt/place/foodservice/2010001002181158`
  - `v` = `overview | lineage | graph | matrix | er`, `id` = 장소 IRI(상대), `c` = 후보 IRI, `s=sample` = 표본 범위
- 기존 화면 주소(`#id=place/...&tab=json`)는 그대로 **기존 매핑 보기** 탭으로 열린다.
- `reports/gdt-rdf-visualization-2026-12-03/visualization/index.html`은 같은 페이지로 이동하는 바로가기다.

### 데이터 다시 만들기(입력이 바뀌었을 때)

```powershell
py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py      # 약 30초
py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_data_consistency.py              # 약 50초, 37개 검사
py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/tests/test_ui_playwright.py                 # 약 40초, 43개 검사 + 캡처
```

- 의존성: 저장소 `requirements.txt`의 `rdflib 7.6.0`·`openpyxl 3.1.5`(빌더·데이터 검사), UI 검사만 `playwright`(설치된 Microsoft Edge를 `channel="msedge"`로 구동. 브라우저를 내려받지 않음, `--channel chrome` 가능).
- 빌더는 입력을 **읽기만** 한다. 출력은 `docs/data_design/GDT_매핑_보기_assets/data/`와 이 폴더의 `DATA_PROVENANCE.json`뿐이다. 실행 후 `git diff --stat`이 비어 있는 것을 확인했다.

## 파일 구성

```
docs/data_design/
  GDT_매핑_보기.html                 # 기존 화면 + 탭 바·스크립트 태그만 추가 (원본 백업은 아래 backup/)
  GDT_매핑_보기_assets/
    gdtv.js  gdtv.css                # 다중 뷰 코드(바닐라 JS·SVG, IIFE로 기존 전역 함수와 분리)
    data/meta.js index.js matrix.js candidates.js   # 요약(합계 약 1.5 MB, 페이지와 함께 로드)
    data/shards/s000.js … s127.js    # 장소 상세(128개, 평균 약 270 KB) — 장소를 고를 때 그 샤드 하나만 로드
reports/gdt-rdf-visualization-2026-12-03/
  README.md  IMPLEMENTATION_REPORT.md  DATA_PROVENANCE.json  demo_steps.md
  visualization/index.html  visualization/README.md  visualization/tools/build_viz_data.py
  tests/test_data_consistency.py  tests/test_ui_playwright.py  tests/results/*.json|*.log
  screenshots/01_overview.png … 05_entity_comparison.png (+06 기존 화면, 07 좁은 화면, 08 그래프 확장)
  backup/GDT_매핑_보기.original_2026-11-24.html   # 수정 전 원본(sha256 d91bd1a9…ffe220)
```

`GDT_매핑_보기.html`은 사용자 지시(“GDT_매핑_보기.html에 추가할 시각화”)에 따라 제자리에서 확장했다. 바꾼 것은 `<link>` 1줄, 머리말 문구 1줄, 탭 바 `<nav>`, `<main id="legacy-main">` 속성, 빈 `<div id="gdtv">`, 끝의 `<script src>` 5줄이다. 기존 `DATA`·`MAP`·함수는 한 글자도 바꾸지 않았다. 원본은 `backup/`과 `docs/data_design/GDT_매핑어휘표_공유_20261124.zip` 안에 같은 바이트(148,785 B)로 남아 있다.

## 입력 자료 조사 결과

SHA-256 전체 값·바이트·수정 시각은 `DATA_PROVENANCE.json`에 있다. 아래는 앞 16자리.

| 구분 | 경로 | SHA-256(앞 16) | 기준 시점 | 범위 | 사용 |
|---|---|---|---|---|---|
| 기존 시각화 | `docs/data_design/GDT_매핑_보기.html` | `d91bd1a9db3b2e63`(원본) | 2026-11-24 | 표본 21곳 | **재사용**: 기존 탭으로 유지, 선택 장소 공유 |
| 기존 시각화 | `GDT_JSONLD_연결성_품질감사_대시보드.html` | — | — | — | **없음**: 저장소·다운로드·문서 폴더 전체 검색에서 찾지 못함 |
| 감사 결과 | `GDT_JSONLD_FieldChecks.csv`, `_Mapping_Review.csv`, `_Candidates.csv`, `_Issues.csv`, `GDT_JSONLD_감사보고서.md` | — | — | — | **없음**. 같은 역할의 대조는 빌더가 직접 계산(아래 “계보 대조”)하고 *시각화용 규칙 재현*으로 표시 |
| 전체 JSON-LD | `data/entities.json` (= `data/export/graph/gdt.jsonld`) | `150d49dab3a8473d` | 2026-12-01 생성, 커밋 11d81ff | **전체** 467,485 트리플 · Place 6,610 | 사용(주 자료) |
| 전체 Turtle | `data/rdf/gdt.ttl` | `526601769d230202` | 2026-12-01 | 전체 | 검사에서 JSON-LD와 같은 그래프인지 대조 |
| 표본 JSON-LD | `docs/data_design/GDT_매핑_JSON-LD_표본.jsonld` | `f63ee3653be99f1d` | 2026-11-24 | **표본** 21곳 · 735 트리플 | 표본 범위 목록·표본 카드 수치 |
| 매핑 사전 | `docs/data_design/GDT_매핑어휘표.xlsx` ('매핑어휘표' 시트) | `9624e29bb87e63e6` | 2026-12-01 | 79컬럼 행 + 제목 8행 | 매트릭스 설계 축 |
| 매핑 사전(미사용) | `GDT_매핑어휘표_example.org_임시주소.xlsx` | — | — | — | **미사용**: `namespace_config.json`이 사용 금지로 명시 |
| 정제 CSV | `data/clean/{tour_spots,accessibility,foodservice,parking,pet_tour}.csv` | DATA_PROVENANCE | 2026-12-01 | 군산 정제본 | 계보 ② |
| 계약 표 | `data/contract/{places,source_records,place_source_links,match_candidates,match_evaluations,match_reviews}.csv` | DATA_PROVENANCE | 2026-12-01 | 계약 v1.0.1 | 계보 ③ · 후보 비교 |
| 원천 | `data/raw/foodservice/foodservice_gunsan_raw.csv` | `64009f51ca52006e` | 2026-10-06 | 군산 18,404행 | 계보 ① (대표자명·전화 열은 읽은 뒤 버림) |
| 원천 | `data/filtered/gunsan/tourapi_gunsan_source_items.json` | `eb5229a08fcdfb09` | 2026-11-02 | 전국 `tourapi_all.json`에서 뽑은 군산 항목 331개(원래 필드명) | 계보 ① |
| 원천 | `data/raw/accessibility/accessibility_list.json` | `ff00424287bf7dc4` | 2026-10-06 | 전국 9,629 | 계보 ① |
| 원천 | `data/raw/tourapi/pet/pet_tour_gunsan_raw.json` | `3addd07f70382363` | 2026-10-06 | 조회 115 | 계보 ① |
| 원천(정규화본) | `data/normalized/parking_gunsan_normalized.csv` | `3db16141da263806` | 2026-10-13 | 176 | 계보 ① — 포털 원문 미보관 |
| 보조 원천 | `data/disabled_restaurant_gunsan.csv` | `b18cccb6cf7fa2d8` | 2026-12-01 | 243행 → Place 129 | 계보 ①(정제·계약 단계 없음) |
| 단계 수치 | `data/filtered/gunsan/filter_manifest.json`, `logs/wk05_clean_log.csv`, `logs/rdf_migration/validation.json` | DATA_PROVENANCE | 11-04 / 12-01 | — | 개요 단계 막대·파싱 카드 |
| 과거 수치 | `audit/03_rdf_knowledge_graph_audit.md` | `0ec9c90177c4bc89` | 2026-11-10 감사 | 당시 전체 | 개요의 “중간발표·감사 기록(참고)” 카드에만 |

### 숫자 범위(섞지 않음)

| 묶음 | 트리플 | 장소 | 같은 contentid 연결 | 동일성 후보 | 출처 |
|---|---|---|---|---|---|
| 현행 전체(2026-12-01) | **467,485** | Place 6,610 (기본 6,481 + 보조 무장애 129) | 186 | 47 (모두 UNDECIDED) | `data/entities.json` rdflib 재해석 |
| 표본(2026-11-24) | 735 | 21 | — | 3 | 표본 JSON-LD 재해석 · IRI 관계 159(문서 내부 157) |
| 중간발표·감사 기록(2026-11-10) | 438,477 | 6,481 | 186 | 47 | `audit/03` 기록값 — 현행 아님 |

화면 상단의 범위 문구, 개요의 세 카드, 그래프 탭의 통계 줄이 이 구분을 그대로 보여 준다. “표본 21곳” 범위로 바꾸면 목록만 표본 IRI로 거르고, 값·계보·그래프는 현행 전체 그래프에서 읽는다는 사실을 상단에 적는다.

## 라이브러리 선택

라이브러리를 쓰지 않았다(바닐라 JS + SVG + CSS Grid).

- **로컬 재현성**: 요청서 4-3(외부 CDN 금지). 저장소 `web/`의 Vite·React 빌드에 넣으면 `npm` 설치와 개발 서버가 필요해지고 기존 배포 체계를 건드리게 된다. 정적 파일 하나를 열면 되는 지금 방식이 발표·질의응답 현장에서 가장 안전하다.
- **데이터 특성별 다른 배치**: 계보는 단계가 고정된 DAG라 CSS Grid의 열 고정 레이아웃(왼쪽→오른쪽 5단계)으로 그렸다. RDF는 선택 장소 중심 ego graph라 결정적 방사형 트리 배치를 직접 계산했다(같은 장소는 항상 같은 그림 → 캡처·영상에 유리, force 시뮬레이션의 흔들림 없음). 매트릭스는 95행이라 가상 스크롤 없이 고정 머리글 표 + 필터로 충분했다.
- **규모 대응**: 6,610곳·46만 트리플을 한 번에 그리지 않는다. 목록 300곳 상한(검색으로 좁힘), 장소 상세는 128개 샤드 중 하나만 지연 로드, 그래프는 노드 상한 160·근접 후보 기본 8개·조건 판정 노드 기본 숨김, 데이터셋·분류·행정구역 허브는 펼치지 않음(공유 허브로 인한 연결 착시 방지).

## 판정 용어

| 축 | 값 | 뜻 |
|---|---|---|
| 동일성 | `UNDECIDED` | 원천 JSON-LD의 `identityDecision` 그대로. 47건 전부. 신뢰등급 HIGH/MEDIUM은 후보 생성 규칙의 등급이며 확정이 아니다. 병합·owl:sameAs 없음 |
| 계보 | PASS / 부분 검증 / MISMATCH / 추적 불가 / 값 없음 | 이 화면의 빌더가 원천·정제·계약·JSON-LD 값을 규칙으로 다시 비교한 결과. 법정동 판정처럼 재현하지 않은 규칙이 끼면 “부분 검증” |
| 매트릭스 설계 축 | 기반연계 / 신규정의 / 값확인필요 / 이슈사항 / 제외 | 매핑어휘표에 사람이 적은 값(그대로 표시) |
| 매트릭스 실측 축 | 있음 / 머리글에 없음 / 트리플 N / PASS·부분·대조 없음 | 현행 파일에서 센 값. 설계 축과 독립 |

## Known limitations

1. **품질감사 대시보드·FieldChecks 등 감사 CSV가 저장소에 없다.** 재사용하지 못했고, 대신 빌더가 43개 계보 명세로 원천→JSON-LD 대조를 직접 계산했다. 이것은 시각화용 규칙 재현이며 전수 감사가 아니다.
2. **계보 명세는 43개(주요 속성)뿐이다.** 매핑어휘표 79행 중 31행만 대조가 연결되고 48행은 “대조 없음(미검증)”으로 표시된다(무장애 상세 28항목, 조건 판정, 위생등급, 운영시간 등).
3. **법정동 판정(K1)은 재현하지 않았다.** 그래서 `inAdminArea` 계보 6,481줄은 모두 “부분 검증”이다(정제→계약→JSON-LD는 일치).
4. **MISMATCH가 0건이라** 불일치 표시는 실제 사례로 시연할 수 없다(코드 경로만 있음).
5. 주차장은 공공데이터포털 원문이 저장소에 없어 군산 정규화 CSV를 원천으로 삼았다. TourAPI는 전국 원천(`tourapi_all.json`, Git 제외 파일)이 아니라 거기서 원래 필드명 그대로 뽑은 군산 추출본과 비교했다.
6. Foodservice 군산 범위가 두 추출본에서 다르다(정제 입력 18,404행 vs 필터 매니페스트 18,402행). 개요에 둘 다 출처와 함께 적었고 원인은 조사하지 않았다.
7. 후보 거리(`distanceM`)는 원천 산출값 그대로이며 다시 계산하지 않았다. Foodservice·Parking 좌표계는 미검증으로 표시만 한다. 지도·좌표 산점도는 만들지 않았다(선택 항목, 좌표계 미검증).
8. SpatialRelation 노드는 JSON-LD 원문을 싣지 않고 요약 필드(거리·순위·상태·좌표계)만 싣는다. 장소당 가까운 순 최대 400건(주차장은 수백 건이 대상이 됨).
9. 그래프에서 다른 장소를 여러 번 확장하면 선이 교차한다(방사형 트리 배치의 한계). 라벨은 12~17자에서 자르고 전체 이름은 마우스 오버·증거 패널에 있다.
10. 매트릭스의 “RDF 사용(해당 데이터셋)”은 IRI 경로가 그 데이터셋(`place/{src}/`, `source/{src}/`)인 노드의 트리플을 센다. 한 행에 어휘가 여러 개면 합계로 보인다(예: `kogdt:category, rdf:type 3,780`). 원천 컬럼 존재 확인은 머리글 이름 대조라 “운영요일·운영시각 (…)”처럼 서술형 행은 부정확할 수 있다.
11. 화면 데이터는 약 36 MB(132개 파일)다. 다시 만들 수 있는 산출물이므로 커밋 전 `.gitignore` 여부를 팀이 정해야 한다(이번 작업은 커밋하지 않음).
12. 밝은 테마만 있다(다크 모드 없음). 브라우저 검사는 Microsoft Edge(Chromium)로만 했다.
13. 기존 매핑 보기 탭의 원천값은 11-24 HTML에 내장된 값이다. 확장 탭의 계보 원천값은 빌더가 원천 파일에서 직접 읽은 값이며, 두 화면의 값이 다를 수 있다(시점·어휘 차이).
