# JDT — 군산시 조건형 당일치기 여행 코스 추천

2026-12-01 데이터 기준: **`data/entities.json`**이 프로젝트 공통 JSON-LD 원본이다.
절대 경로는 `D:\JDT\data\entities.json`이며, RDF 직렬화는 `data/rdf/gdt.ttl`에 있다.
`docs/data_design/GDT_매핑어휘표.xlsx`를 기준으로 만들고 `example.org` 임시 파일은 사용하지 않는다.
네임스페이스는 사용자 승인 `https://knowledgemap.kr/kogdt/`(개체), `https://knowledgemap.kr/kogdt/def/`(어휘)이며
`data/jsonld/namespace_config.json`에서 관리한다. 이 IRI 지정은 원격 서버에 데이터를 게시하는 작업과 별개다.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -I -X utf8 scripts/clean/run_all.py
py -3.12 -I -X utf8 scripts/contract/materialize_contract.py
py -3.12 -I -X utf8 scripts/jsonld/build_jsonld.py
py -3.12 -I -X utf8 scripts/jsonld/check_jsonld.py
py -3.12 -I -X utf8 scripts/course/api_server.py
# 별도 터미널, web 폴더에서 npm run dev
```

생성 순서는 정제 → 계약 입력 → **RDF 그래프 → JSON-LD/Turtle → RDF 재해석 전수 검증**이다.
화면의 장소·조건·관계와 코스 추천은 이 JSON-LD를 읽는다. 화면의 원문 근거·검토 이력·사진 이용 조건은 기존 자료를 보조 사용한다.
기존 원격의 코스·메뉴·축제 검색 동작은 유지하며, 추가 원격 자료의 매핑 정책은 namespace 설정과 manifest에 명시한다.
값확인필요/제외 항목, CRS 미선언, 일정 미확인, 날짜만 있는 수집시각을 추정해 채우지 않는다.

시각화에서 읽는 주소는 백엔드 실행 시 `http://127.0.0.1:8765/api/data/graph.jsonld`,
Vite 실행 시 `/graph/gdt.jsonld`다. 두 주소는 공통 파일의 같은 바이트를 제공한다.
전체 그래프에는 기본 장소 외에 원격에서 추가한 무장애 음식점과 축제 노드도 들어 있다.
`npm run dev/build/test`는 RDF와 화면·추천 데이터를 순서대로 준비한다. 생성용 Python에는 requirements 패키지가 필요하다.
OpenRefine 실습 자료는 제거했으며 기존 `GDT_매핑_보기.html`은 후속 시각화 편집을 위해 보존했다.

군산시 공공데이터(관광정보, 무장애 정보, 식품접객업, 반려동물 동반 정보, 공영주차장, 법정동코드)를 모아 정제하고, 조건(무장애·반려동물·주차)에 맞는 당일치기 코스를 추천하는 팀 프로젝트다.

- 현재 단계: 정제·계약·매핑어휘표 RDF·JSON-LD 생성과 웹/코스 백엔드 연결이 동작한다. 기본 서비스 범위는 TourAPI 330곳, Foodservice 5,975곳, 주차장 176곳이다.
- 다음 단계: 미수집 상세정보 보강과 새 공통 JSON-LD를 사용하는 후속 시각화다. 장기 계획은 [개발 로드맵](docs/planning/development_roadmap_2026-11-02.md)을 참고한다.
- 남은 데이터 공백: 무장애 상세 45곳, 반려동물 상세 216곳은 API로 받아야 한다(`data/review/detail_collection_targets.csv`).
- **웹 UI만 실행하려면** [9장](#9-웹-uiui-v0)으로 바로 간다. 생성에 필요한 Python 패키지는 위의 requirements 설치 명령으로 준비한다. API 키는 필수가 아니다.

---

## 1. 저장소 구조

| 경로 | 내용 |
|---|---|
| `scripts/tourapi/`, `scripts/accessibility/`, `scripts/foodservice/` | 원천 수집·정규화(공공데이터 API 키 필요) |
| `scripts/filter/` | 전국 정규화본에서 군산 추출 |
| `scripts/mapping/`, `scripts/audit/` | TourAPI↔Foodservice 매칭, 데이터 점검 |
| `scripts/clean/` | P4 정제 파이프라인(00~11 단계, 검증·보고서) |
| `scripts/docs/` | 컬럼 명세·정제 결과 문서 생성 |
| `scripts/security/` | 비밀정보 차단 검사(Git 훅이 실행) |
| `scripts/contract/`, `scripts/xml/`, `scripts/jsonld/` | 데이터 계약 정의·적용·공식 로더(S2), XML·DTD·XSD(S3-A), JSON-LD·RDF 해석 검증(S3-B) |
| `data/raw/` → `data/normalized/` → `data/filtered/gunsan/` → `data/clean/` | 원천 → 정규화 → 군산 추출 → 정제 |
| `data/contract/` → `data/xml/`, `data/jsonld/`·`data/entities*.json` | 공식 계약 산출물 → XML, JSON-LD(context·매니페스트, 초안·전체) |
| `scripts/ui/` → `data/export/ui/v0/` → `web/` | 웹 UI 화면 데이터 생성·검사(UI-V0) → 정적 JSON(Git 제외, 다시 만든다) → React 웹 앱(9장) |
| `popup.html` | 축제 선택 팝업 시안(팀원 작업, 한 파일짜리 페이지, 9.6절) |
| `data/무장애데이터`, `data/disabled_restaurant.json`, `data/disabled_restaurant_gunsan.csv` | 군산 무장애 음식점 243곳(팀원 작업, 같은 데이터의 세 형식). 계약·UI에는 아직 넣지 않았다. 검토 노트 `data/metadata/disabled_restaurant_gunsan_notes.md` |
| `data/review/`, `data/mapped/`, `data/metadata/` | 보류·제외 레코드, 연결 후보, 메타데이터·카탈로그 |
| `logs/` | 정제 실행 로그(`wk05_*`) |
| `docs/` | 수집·감사·설계·계획 문서 |
| `.claude/skills/` | 정제·문서 갱신 절차(Claude Code 스킬) |

---

## 2. 설치

Windows PowerShell 기준이다. Python 3.12.1에서 확인했다.

```powershell
git clone https://github.com/asinagi/GDT.git JDT
cd JDT
git config core.hooksPath .githooks          # 필수: 비밀정보 차단 훅을 켠다(클론마다 한 번)

py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\Activate.ps1                   # 이후 python 은 가상환경의 Python
```

수집 스크립트를 실행할 때만 API 키가 필요하다. 정제(5장)에는 키가 필요 없다.

```powershell
Copy-Item .env.example .env                  # 그다음 .env에 발급받은 키를 넣는다
```

| `.env` 키 | 서비스 | 사용하는 스크립트 |
|---|---|---|
| `TOUR_API_KEY` | 한국관광공사 국문 관광정보 KorService2 | `scripts/tourapi/02_collect_*.py`, `06_collect_pet_tour.py`, `scripts/acquisition/collect_pet_nationwide.py` |
| `ACCESSIBLE_TOUR_API_KEY` | 한국관광공사 무장애 여행 정보 KorWithService2 | `scripts/accessibility/00_probe_api.py`, `01_collect_accessibility.py` |
| `FOOD_SAFETY_API_KEY` | 식품의약품안전처 식품접객업 I1200 | `scripts/foodservice/01_download_foodservice.py` |

---

## 3. 보안 규칙

- `.env`는 절대 커밋하지 않는다. `.gitignore`가 `.env`, `.env.*`를 제외하고 `.env.example`만 허용한다.
- `git config core.hooksPath .githooks`를 켜면 두 훅이 동작한다.
  - `pre-commit`: 스테이징한 파일에 `.env` 파일, 로컬 `.env`의 실제 키 값(원문·URL 인코딩), 키 형태 할당문, PDF가 있으면 커밋을 멈춘다.
  - `pre-push`: 원격에 없는 새 커밋 전부를 같은 기준으로 다시 검사한다. `--no-verify`로 만든 커밋도 여기서 걸린다.
- 훅 출력에는 키 값이 나오지 않는다. 파일 경로와 키 이름만 나온다.
- 훅을 우회하는 `--no-verify`는 쓰지 않는다.
- 수강생 전용 교안 PDF는 저장소에 넣지 않는다. `.gitignore`가 `*.pdf`를 제외한다. 공개해도 되는 PDF만 `git add -f`로 추가하고 `JDT_ALLOW_PDF=1`을 설정해 커밋·푸시한다.
- 전체 점검: 작업 트리와 전체 Git 이력에서 현재 `.env` 값을 찾는다.

```powershell
python -I -X utf8 scripts/security/check_secrets.py --all
python -I -X utf8 scripts/security/check_secrets.py --tree HEAD    # 현재 커밋의 추적 파일
python -I -X utf8 scripts/security/check_secrets.py --history      # 설치 의존성·생성물 없이 Git 이력만
```

- 알려진 이력: 첫 커밋 `fcad983`부터 통합 전 원격 `main`(`30edcfe`)까지 `.env`가 추적되어 있었다. 통합 트리에서는 `.env`를 제외하며 과거 커밋의 값은 남는다. 2026-11-13 사용자는 저장소를 비공개로 유지하고 기존 키는 추후 폐기·교체하기로 하면서 main 통합을 명시적으로 요청했다. 이번 통합은 키를 변경하지 않는다. 파일 삭제만으로 과거 노출이 해결되는 것은 아니며 키 교체는 남은 작업이다.

---

## 4. 데이터: Git에 있는 것과 없는 것

P4 정제에 필요한 입력 14개는 모두 Git에 들어 있다. 새로 클론해도 API 호출 없이 정제를 다시 돌릴 수 있다.

Git에서 제외한 파일과 다시 얻는 방법은 다음과 같다.

| 파일 | 크기 | 다시 얻는 방법 | 필요한 곳 |
|---|---|---|---|
| `data/raw/tourapi/tourapi_all.json`, `tourapi_all_page_*.json` 50개 | 약 44MB + 50MB | `scripts/tourapi/02_collect_all.py`(TOUR_API_KEY) | TourAPI 전국 재정규화(`03_normalize.py`). 정규화 결과 `data/normalized/tourapi_normalized.csv`는 Git에 있음 |
| `data/raw/foodservice/foodservice_raw.csv` | 약 699MB | `scripts/foodservice/01_download_foodservice.py`(FOOD_SAFETY_API_KEY) | 전국 재정규화 |
| `data/normalized/foodservice_normalized.csv` | 약 992MB | `scripts/foodservice/02_normalize.py` | `scripts/filter/filter_gunsan.py`, 컬럼 명세 검사 |
| `data/raw/accessibility/pages/`, `details/` | 약 13MB | `scripts/accessibility/01_collect_accessibility.py`(ACCESSIBLE_TOUR_API_KEY) | 무장애 재정규화. 목록·상세 캐시 JSON은 Git에 있음 |

- 수집·정규화 스크립트는 스크립트 파일에서 저장소 루트를 찾아 입력·출력과 `.env` 경로를 정한다. 다른 드라이브나 폴더에 클론해도 개인 PC 경로를 수정할 필요가 없다. 전국 재정규화에 필요한 대용량 원천은 별도로 재수집해야 한다.
- `data/raw/foodservice/foodservice_gunsan_raw.csv`(군산 원천)는 Git에 있다. 지금 수집 스크립트는 전국을 받으므로 이 파일은 커밋 `950a547` 시점의 스크립트로 만든 고정 입력이다.
- 군산 범위 재추출(`scripts/filter/filter_gunsan.py`)은 전국 TourAPI 원천 `tourapi_all.json`이 있어야 한다. 그 결과(`data/filtered/gunsan/`의 군산본, 판정 근거 `gunsan_scope_*.csv`, TourAPI 원천 항목 `tourapi_gunsan_source_items.json`)는 Git에 있으므로 정제에는 전국 원천이 필요 없다.
- 주차장(`data/normalized/parking_gunsan_normalized.csv`), 지역별 관광명소 500건, 법정동코드 원본은 제공받은 파일이라 수집 스크립트가 없다. 주차장과 법정동코드는 출처 URL·라이선스가 파일에 적혀 있지 않다.

---

## 5. P4 정제 실행

가상환경을 켠 상태에서 프로젝트 루트에서 실행한다. `-I`(격리 모드)에서는 환경변수가 무시되므로 한글 출력을 위해 `-X utf8`을 붙인다.

군산 범위를 바꿀 때(전국 원천을 새로 받았을 때 등)만 먼저 범위를 다시 추출하고 그 결과를 커밋한다. 검증 V01은 커밋된 입력이 정제 중에 바뀌지 않았는지를 Git으로 확인한다.

```powershell
python -I -X utf8 scripts/filter/filter_gunsan.py --only tourapi,accessibility   # 0. 군산 범위 판정(필요할 때만)
```

```powershell
python -I -X utf8 scripts/clean/run_all.py                    # 1. 정제(00~08 단계)
python -I -X utf8 scripts/clean/09_validate.py                # 2. 검증
python -I -X utf8 scripts/clean/10_build_reports.py           # 3. 규칙서·보고서·제출 문서
python -I -X utf8 scripts/clean/summary.py                    # 4. 요약
python -I -X utf8 scripts/clean/11_clean_tourist_spots_sample.py   # 5. 관광명소 500건 컬럼 정제 사본
python -I -X utf8 scripts/docs/generate_column_dictionary.py       # 6. 컬럼 명세
python -I -X utf8 scripts/docs/build_cleaning_results.py           # 7. 컬럼별 정제 결과·차트
```

같은 순서가 `.claude/skills/jdt-p4-clean`, `.claude/skills/jdt-column-cleaning-report`에 적혀 있다.

---

## 6. 검증과 기대 결과

2026-11-02 S1-A 이후, 새로 클론한 저장소와 `requirements.txt`로 만든 새 가상환경에서 위 7개 명령을 실행해 확인한 결과다. 7개 모두 종료코드 0이다.

| 명령 | 기대 결과 |
|---|---|
| 1. `run_all.py` | 종료코드 0. "입력 18개 파일 해시 불변 확인". TourAPI 330, 무장애 72, Foodservice 5,975, 반려동물 114, 주차장 176 |
| 2. `09_validate.py` | 종료코드 0. PASS 20, BLOCKED 5, FAIL 0. V17·V18이 군산 범위를 원천에서 다시 도출해 필터본·정제본과 ID 단위로 대조한다 |
| 3. `10_build_reports.py` | 종료코드 0. 제출 문서 1절 건수가 실행 결과와 다르거나 md·html 수치가 다르면 멈춘다 |
| 4. `summary.py` | 종료코드 0 |
| 5. `11_clean_tourist_spots_sample.py` | 종료코드 0 |
| 6. `generate_column_dictionary.py` | 종료코드 0. 동일 스키마로 선언한 파일이 없으면(전국 Foodservice 파일, 루트 사본) 커밋된 헤더 스냅샷으로 컬럼 이름·순서만 대조하고, 내용·결측률·중복은 검증하지 않았다고 결과에 적는다 |
| 7. `build_cleaning_results.py` | 종료코드 0 |

**회귀 확인**: 실행 후 `git status`에서 `data/` 아래 파일은 바뀌지 않아야 한다. 바뀌어도 되는 것은 `logs/wk05_*`와 생성 문서의 실행 시각, 다시 그린 차트 PNG(픽셀은 같음), 전국 원천 유무에 따라 달라지는 V17 근거 출처 문구와 6번 검사의 대조 방식 문구, 스키마가 바뀐 직후 첫 실행과 다음 실행 사이에 바뀌는 컬럼 명세 `validation_report.md`의 변경 목록뿐이다. 그 밖의 변경은 회귀로 본다.

**데이터 계약 검사**: 연결키·식별자·매칭 상태·조건 상태 계약(v1.0.1, `docs/data_design/13_data_contract_v1.md`)을 확인한다. 기존 파일은 바꾸지 않고 결과를 `logs/s2a_contract/`에 쓴다.

```powershell
python -I -X utf8 scripts/contract/check_contract.py
```

기대 결과는 종료코드 0, PASS 16·FAIL 0이다. S2-B1까지 LEGACY였던 C03L(정규화 지역코드 혼용)과 C07L(`canonical_places.csv`의 미승인 병합)은 S2-B2에서 원인을 고쳐 완료 기준을 직접 검사한다. C14는 구형 K 이름을 쓰는 코드를 분류 목록과 대조한다.

**계약 산출물 생성·검사**: 정제본과 기존 매핑 파일을 읽어 `data/contract/`에 원천 레코드, 장소, 연결, 매칭 평가·후보, 조건 관측·판정, 공간 관계, 주차장 ID 등록부, `manifest.json`을 만든다(S2-B1, M1~M7). 원본·정규화·정제·매핑 파일은 바꾸지 않는다.

```powershell
python -I -X utf8 scripts/contract/materialize_contract.py
python -I -X utf8 scripts/contract/check_materialization.py
```

기대 결과는 두 명령 모두 종료코드 0이다. 생성은 산출물 16개(S2-B2의 구형 ID 대응표 포함)와 `manifest.json`을 쓰며, 커밋된 파일과 바이트 단위로 같아야 한다(`git status data/contract`가 깨끗함). 검사는 M01~M18 PASS 18·FAIL 0이며 결과를 `logs/s2b1_contract/materialization_check.csv`에 쓴다. 주차장 원천을 다시 받아 등록부에 없는 주차장이 생기면 생성이 멈춘다. 새 주차장이면 `--register-new-parking`으로 다음 번호를 주고, 모호하면 사람이 등록부를 확인한다.

**공식 데이터 접근(S2-B2)**: XML·JSON-LD·RDF·UI·분석 코드는 `data/contract/`의 공식 표만 읽는다. 구형 파일(`data/mapped/canonical_places.csv`, 정규화본의 `K1_name`~`K5_category`)을 직접 읽지 않는다. 읽기 전용 로더 `scripts/contract/contract_data.py`가 계약 버전, 매니페스트 해시, 기본키, 정렬, 표 사이 참조를 확인한 뒤 값을 문자열 그대로 돌려준다.

```python
from scripts.contract import contract_data as CD
data = CD.load()          # {"places": [...], "condition_assertions": [...], ...}
```

```powershell
python -I -X utf8 scripts/contract/contract_data.py      # 검사만 하고 표마다 행 수 출력
python -I -X utf8 scripts/audit/s2b2_change_audit.py   # S2-B1 기준 대비 data/ 변경 감사
```

공식 표와 구형 파일 격리 규칙은 `docs/data_design/13_data_contract_v1.md` 10장에 있다. 구형 산출물 생성기(`scripts/mapping/01`·`02`, `scripts/audit/generate_candidates.py`)는 `--allow-legacy-rebuild` 없이 실행하면 멈춘다.

**XML 구조화·검증(S3-A)**: 공식 계약을 XML로 직렬화하고 DTD·XSD·의미 검사로 검증한 뒤 CSV·HTML로 변환한다. 설계와 검증 범위는 `docs/structure_validation.md`에 있다.

```powershell
python -I -X utf8 scripts/xml/build_xml.py       # data/xml/jdt_places_sample.xml, jdt_places_full.xml, manifest.json
python -I -X utf8 scripts/xml/transform_xml.py   # data/xml/export/ CSV 2개·HTML 2개
python -I -X utf8 scripts/xml/check_xml.py       # X01~X20 → logs/s3a_xml/
```

기대 결과는 세 명령 모두 종료코드 0이다. 다시 만든 XML·CSV·HTML은 커밋된 파일과 바이트 단위로 같고, 내보낸 CSV 2개는 `data/contract/`의 같은 이름 파일과 바이트가 같다. 검사는 PASS 20·FAIL 0이며, 일부러 망가뜨린 XML 26가지를 DTD·XSD·의미 검사가 설계대로 막는지도 본다. DTD·XSD 검증에는 `lxml`이 필요하다(`requirements.txt`).

**현재 RDF·JSON-LD 생성**: 공식 정제/계약 입력과 최신 매핑어휘표로 RDF 그래프를 만든 뒤 JSON-LD와 Turtle로 직렬화한다. JSON-LD에는 승인된 `@base`와 공통 context를 내장한다. 허가일·허가번호·분류·자료형·원천값을 전수 대조하며, 클래스·상태·출처는 `kogdt` IRI를 사용한다. `docs/structure_validation.md`의 S3-B 장은 이전 임시 어휘 단계의 이력이다.

```powershell
python -I -X utf8 scripts/jsonld/build_jsonld.py   # data/entities-draft.json, data/entities.json, data/jsonld/manifest.json
python -I -X utf8 scripts/jsonld/check_jsonld.py   # 현재 매핑/원천/해시 검사 → logs/rdf_migration/validation.json
```

기대 결과는 두 명령 모두 종료코드 0이다. 생성기는 JSON-LD 재해석 후 RDF 그래프가 같은지 확인하고 저장한다. 현재 건수·검사·적용/보류 매핑은 `data/jsonld/manifest.json`에서 확인한다. 과거의 438,477트리플·J01~J23 로그는 이전 계약 그래프의 기록이다. 관측 없는 조건 판정은 계속 계약 규칙으로 계산하며 임의의 실제 관측으로 만들지 않는다.

---

## 7. 강의 마일스톤

강의 산출물 번호(P0~P13)와 개발 우선순위는 다른 체계다. 개발 작업 순서와 우선순위는 [개발 로드맵](docs/planning/development_roadmap_2026-11-02.md)을 따른다.

| 산출물 | 내용 | 상태(2026-12-01 갱신) |
|---|---|---|
| P0 | 실행 환경 | `requirements.txt`, 이 README, 보안 훅 마련. 새 클론·새 가상환경 재현 확인 |
| P1 | 저장소 | 작업 브랜치(`s0-stabilization` → `s1a-gunsan-scope` → `s2a-data-contract` → `s2b1-contract-materialization` → `s2b2-legacy-migration` → `s3a-xml-structure` → `s3b-jsonld`)에 보존. 원격 푸시는 키 교체 후 |
| P2 | 기획서 | 저장소에 없음(확인 필요) |
| P3 | 수집·카탈로그 | 수집 완료, 카탈로그 `data/metadata/datasets.csv`. 군산 범위 복구 완료(S1-A). 상세정보 261건 수집 대기 |
| P4 | 정제 | 군산 범위 복구 후 재정제·검증 완료(PASS 20, BLOCKED 5). 보고서 생성 정상 |
| P5 | EDA·개체 관계 후보 | 공식 장소 마스터 `data/contract/places.csv`(미승인 병합 0)와 계약 산출물: 정확 ID 연결 186(현재 원천 기준), 동일성 후보 47(모두 미확정)·후보 없음 4·평가 안 함 74, 주차장 근접 8,499. 구형 `canonical_places.csv`는 감사용 LEGACY. EDA는 정제 품질 차트뿐 |
| P6 | 대시보드 | 미구현 |
| P7 | XML·HTML·JSON-LD | XML·DTD·XSD 구현과 검증, XML → CSV·HTML 변환(S3-A). JSON-LD 초안(16곳)·전체(6,481곳)와 RDF 해석 검증(S3-B) |
| P8 | 온톨로지 | 매핑어휘표 기반 클래스·속성 정의 `data/rdf/kogdt_ontology.ttl`. 전역 Place 상속은 보류 유지 |
| P9 | RDF 그래프·중간발표 | RDF 인스턴스 `data/rdf/gdt.ttl`, 공통 JSON-LD `data/entities.json` 생성·검증. 발표물은 별도 |
| P10 | SPARQL | 미구현 |
| P11 | 그래프 ML | 미구현 |
| P12 | 그래프 병합·추론·GraphRAG | 미구현 |
| P13 | 웹 UI·배포 | UI-V0 구현(브랜치 `ui-v0`, 9장): 장소 찾기·상세·원천 데이터·데이터 영역·홈·표시 기준. 배포는 미정 |

---

## 8. 문서

| 문서 | 경로 |
|---|---|
| 전수 감사 보고서(2026-11-02) | `docs/data_audit/project_full_audit_2026-11-02.md` |
| S1-A 군산 범위 복구 보고서 | `docs/data_audit/s1a_gunsan_scope_report_2026-11-02.md` |
| 데이터 계약 v1.0.1 | `docs/data_design/13_data_contract_v1.md` |
| S2-A 데이터 계약 보고서 | `docs/data_audit/s2a_data_contract_report_2026-11-02.md` |
| S2-B 마이그레이션 계획 | `docs/planning/s2b_migration_plan_2026-11-02.md` |
| S2-B1 계약 적용 보고서 | `docs/data_audit/s2b1_migration_report_2026-11-03.md` |
| S2-B2 구형 계약 정리 보고서 | `docs/data_audit/s2b2_legacy_migration_report_2026-11-03.md` |
| XML·JSON-LD 구조 검증 | `docs/structure_validation.md` |
| S3-A XML 보고서 | `docs/data_audit/s3a_xml_report_2026-11-04.md` |
| S3-B JSON-LD 보고서 | `docs/data_audit/s3b_jsonld_report_2026-11-04.md` |
| 개발 로드맵 | `docs/planning/development_roadmap_2026-11-02.md` |
| UI 설계 초안 | `docs/ui_design/ui_design_draft_2026-11-02.md` |
| UI 설계 확정본(청사진·적용 명세) | `docs/ui_design/jdt-ui-blueprint.md`, `docs/ui_design/jdt-ui-handoff.md` |
| UI-V0 개발 보고서·검수 캡처 | `docs/ui_design/ui_v0_report_2026-11-05.md`, `docs/ui_design/review/ui_v0/` |
| 정제 규칙서 | `docs/cleaning_rules.md` |
| P4 감사·조치 보고서 | `docs/data_audit/p4_full_compliance_audit_2026-10-13.md`, `p4_remediation_report_2026-10-13.md` |
| 컬럼 명세·정제 결과 | `docs/data_design/column_dictionary/`, `docs/data_design/cleaning_results/` |
| 수집 범위·이력 | `docs/data_acquisition/` |

---

## 9. 웹 UI(UI-V0)

최신 `main`을 클론한 뒤 아래 절차로 UI를 실행한다. GitHub 저장소의 현재 이름은 `asinagi/GDT`이며, 명령에서 로컬 폴더를 `JDT`로 지정한다. 초기 검증 결과와 통합 결정은 [통합 보고서](docs/data_audit/release_integration_2026-11-13.md)에 있다.

공식 계약 산출물(`data/contract/`)로 화면 데이터를 만든 뒤 React 웹 앱으로 본다. 화면 데이터(`data/export/ui/v0/`, 약 65MB·6,500여 개 파일)와 빌드 결과(`web/dist/`)는 Git에 넣지 않는다. 저장소에 있는 파일만으로 클론마다 같은 바이트로 다시 만들어진다. 자세한 설계와 검증은 [UI-V0 개발 보고서](docs/ui_design/ui_v0_report_2026-11-05.md)에 있다.

UI만 실행할 때는 2장의 가상환경·`pip install`과 `.env`(API 키)가 필요 없다. 화면 데이터 생성기는 Python 표준 라이브러리만 쓴다.

### 9.1 준비물(PC마다 한 번)

| 도구 | 버전 | 확인 명령 |
|---|---|---|
| Git | 아무 버전 | `git --version` |
| Node.js | **24 LTS 권장**. 22.22 이상 또는 26 이상(Node 20은 안 된다: react-router 8·vitest 5 요구) | `node --version` |
| Python | 3.12 권장(3.10 이상). python.org 설치본의 `py` 런처 포함 | `py -3 --version` |
| Microsoft Edge | Windows 기본 설치본 | 브라우저 시험(`npm run e2e`)에만 필요 |

### 9.2 새 PC에서 실행(Windows PowerShell)

```powershell
git clone https://github.com/asinagi/GDT.git JDT
cd JDT
git config core.hooksPath .githooks     # 이 PC에서 커밋할 거라면 켠다(3장)
cd web
npm.cmd ci --ignore-scripts             # 의존성 설치(package-lock.json 그대로, 설치 스크립트 실행 안 함)
npm.cmd run dev                         # 화면 데이터가 없으면 먼저 만든다(약 10초) → http://localhost:5173
```

- 터미널에 `Local: http://localhost:5173/`이 나오면 브라우저로 연다. 홈에서 시작하고, 위쪽 **장소 찾기**에서 검색·필터·지도·상세를 본다. 끌 때는 터미널에서 `Ctrl+C`.
- `npm run dev`·`npm run build`·`npm test`는 시작 전에 `web/scripts/ui-data.mjs`가 화면 데이터를 확인한다. 없거나 `git pull` 뒤 계약·생성기·입력이 바뀌었으면 Python으로 다시 만든다. 상세 JSON까지 파일 수·SHA-256을 확인하므로 일부 파일 누락·손상도 다시 생성한다. 강제로 다시 만들 때는 `npm run data`, 확인만 할 때는 `npm run data:check`.
- 표본 16곳만 보려면 `http://localhost:5173/places?dataset=sample`(핸드오프 7장 인수 시험과 같은 장소). `?dataset=full`로 되돌린다.
- 지도는 OpenFreeMap(키 없음)을 쓴다. 공급자는 `web/src/config.ts` 또는 `VITE_MAP_STYLE_URL`로 바꾼다. 비밀 키를 브라우저 코드에 넣지 않는다.

### 9.3 검사·시험

```powershell
# web 폴더에서
npm test                                    # 단위 시험 26개
npm run test:scripts                        # 상세 JSON 누락·손상·추가, 메타데이터 손상 검사
npm run build                               # 형 검사 + 배포용 빌드(web/dist)
npm run e2e                                 # 자동 빌드 후 브라우저 시험 63개(시스템 Edge, 4173 포트)
# 저장소 루트에서
py -I -X utf8 scripts/ui/check_ui_data.py   # 화면 데이터 의미 검사 PASS 20(약 3분) → logs/ui_v0/ui_data_check.csv
```

- 2026-11-13 새 클론에서 확인: 의미 검사 PASS 20, 단위 시험 26, 브라우저 시험 63.
- 브라우저 시험은 자기 빌드의 서버를 새로 띄운다. 4173 포트를 쓰는 서버가 있으면 그 서버를 먼저 끈다.
- `npm run e2e`는 검수 캡처(`docs/ui_design/review/ui_v0/*.jpg`)를, 의미 검사는 `logs/ui_v0/ui_data_check.csv`를 다시 쓴다. 바꿀 생각이 없으면 커밋 전에 `git restore docs/ui_design/review/ui_v0 logs/ui_v0`로 되돌린다.

### 9.4 문제 해결

| 증상 | 해결 |
|---|---|
| `npm.ps1 파일을 로드할 수 없습니다`(PowerShell 실행 정책) | `npm.cmd ci --ignore-scripts`처럼 `npm.cmd`로 실행하거나, `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`를 한 번 실행한다 |
| `npm ci`에서 `EBADENGINE`, 개발 서버가 뜨지 않음 | Node가 낮다. Node 24 LTS를 설치하고 새 터미널을 연다 |
| `[ui-data] 화면 데이터를 만들 Python ... 을 찾지 못했다` | Python 3.12를 설치한다. 이미 있으면 `$env:JDT_PYTHON = "C:\경로\python.exe"` 뒤 다시 실행한다 |
| 화면에 "자료 파일이 없습니다" | 화면 데이터가 없다. `web`에서 `npm run data`. `npx vite`로 직접 띄우면 확인 단계가 빠진다 |
| "데이터 버전이 맞지 않아 표시하지 않습니다" | 화면 데이터가 웹 코드와 다른 계약 버전으로 만들어졌다. `npm run data` |
| `Port 5173 is already in use` | 다른 개발 서버를 끄거나 `npm run dev -- --port 5174` |
| 지도 자리에 "지도를 불러오지 못했습니다" | 지도 타일 서버(OpenFreeMap)에 닿지 못했다(인터넷·방화벽). 목록·상세는 그대로 쓴다 |
| `npm run e2e`에서 Edge를 찾지 못함 | `npx playwright install chromium` 뒤 `$env:JDT_E2E_CHANNEL = "chromium"`으로 실행한다 |

### 9.5 맞춤 코스 추천(장소 찾기 화면에 겹침)

**자차 당일치기** 기준이다. 기존 장소 찾기 화면(`/places`, 데스크톱 1024px 이상)을 그대로 쓰고 그 위에 겹친다.

1. 위쪽 기존 검색창에 **여행 문장**(예: "아이와 반려동물을 데리고 갈 수 있는 산책")을 넣는다. 장소 이름이면 지금처럼 이름 찾기, 여행 문장이면 코스 추천이다. 맞는 이름이 없거나, 띄어 쓴 여러 낱말에 여행 의도 단어(부모님·역사·산책 등)가 있고 어떤 장소 이름과도 거의 같지 않으면 문장으로 본다(예: "역사 박물관"은 코스, "경암동 철길마을"은 이름 찾기). 규칙은 `web/src/course/searchMode.ts`.
2. 지도 오른쪽에 **경로 1·2·3** 패널(관광지 4곳 + 점심 1곳)이 뜬다. 기존 필터 칩(유형·반려동물·무장애·주차)이 그대로 추천에 들어간다.
   - 문장에 **가게·장소 이름**이 있으면(예: "고래설렁탕 들렀다가 메가커피 가고 불꽃축제 가고싶어") 그 장소를 **말한 순서대로 모든 경로에 고정**하고 남은 자리를 근처 추천으로 채운다. 이름은 코스 후보·장소 찾기 데이터 6,481곳·축제 목록에서 찾고, 지점이 여럿이면(메가커피) 앞뒤에 말한 장소와 가장 가까운 지점을 고른다. 흔히 부르는 이름(메가커피 → 메가엠지씨커피)은 `web/src/course/anchors.ts`의 `ALIASES`에 더한다. 데이터에 없는 이름(불꽃축제)은 패널에 "찾지 못한 곳"으로 알린다. 이 고정 코스는 브라우저 엔진이 만들고, Python 서버가 켜져 있으면 AI가 읽은 의도만 받아 쓴다.
3. 경로를 누르면 같은 지도에 자동차 도로를 따라 초록 선(`#16a34a`)과 경유지 순서가 그려지고, 구간별 운전 거리·시간과 경유지마다 댈 주차장이 나온다. 패널을 닫거나(✕) 장소 이름을 검색하면 원래 화면으로 돌아간다.
4. 패널 안 **경유지 이름·주차장 이름**(또는 지도 순서 마커)을 누르면 왼쪽에 기존 장소 상세가 열린다(코스 패널은 그대로). 코스 장소는 관광정보 content_id, 주차장 id, 무장애 음식점은 이름·좌표로 장소 찾기 데이터와 잇는다. 장소 찾기 데이터에 같은 곳이 없는 일부 무장애 음식점은 누를 수 없다.

URL 값: `cq`=여행 문장, `route`=고른 경로, `fest`=넣은 축제. 예전 주소 `/course?q=…`는 이 화면으로 넘긴다.

- **축제 팝업**: 장소 찾기 화면에 들어오면 군산 축제 카드가 뜬다("오늘 하루 보지 않기"면 생략, 지도 왼쪽 위 **🎉 군산 축제** 버튼이나 코스 패널의 **축제** 칩으로 다시 연다). 팀 시안 `popup.html`의 모양을 옮겼고 "코스에 추가하기" TODO를 이었다. **코스에 추가하기**로 담은 축제는 검색으로 만든 경로 1~3에 모두, 각 경로에서 운전이 가장 덜 늘어나는 자리에 들어가고 도로 경로를 다시 받는다(`?fest=jjamppong`으로 URL에 남는다). 지난 축제는 '종료'로 표시하되 넣을 수 있다.
- 축제 목록은 `data/festivals/gunsan_festivals.csv`에서 고친다(`start`·`end`는 YYYY-MM-DD, 좌표가 비면 TourAPI 행사 `content_id`의 좌표). 시간여행축제·짬뽕페스티벌 기간은 popup.html 시안 값이고, 수제맥주&블루스·은파벚꽃야시장은 기간 미확인이다. 불꽃축제처럼 데이터에 없는 축제는 `lat`·`lng`까지 넣으면 추가된다.

- **추가 서버 없이 동작한다.** `npm run dev`·`npm run build`가 `scripts/course/recommender.py --export`로 `data/export/course/v1/places.json`(Git 제외)을 만들고, 브라우저가 같은 규칙(`web/src/course/engine.ts`)으로 경로를 계산한다. Live Server로 `web/dist`를 띄워도 된다.
- Python 추천 서버를 쓰려면(개발 서버에서만 자동 사용) 저장소 루트에서 `py -3 -I -X utf8 scripts/course/api_server.py`를 켠다. Vite가 `/api`를 8765로 넘긴다.
- **(선택) AI 문장 해석**: 저장소 루트 `.env`에 `GEMINI_API_KEY`(Google AI Studio 무료 등급 키)를 넣고 위 Python 추천 서버를 켜면, Gemini가 검색 문장에서 ① 의도(산책·무장애 등, "무릎이 안 좋으신데" 같은 표현도)와 ② 가고 싶은 장소 이름을 말한 순서대로(예: "은파 → 고래설렁탕 → 메가커피") 뽑는다. 의도는 단어 목록 결과와 합치고, 장소 이름은 웹이 공공데이터 장소와 맞춰 코스에 고정한다(AI가 데이터에 없는 이름을 말하면 "찾지 못한 곳"으로만 알리고 넣지 않는다). 패널에 "읽은 의도(AI)", "AI가 문장에서 찾음"으로 표시. 동선·거리 계산은 우리 규칙 그대로다. 키가 없거나 실패·한도 초과면 자동으로 단어 목록 방식. 키는 Python 서버만 읽고 브라우저 코드에는 들어가지 않으므로, Live Server로 띄운 화면은 늘 단어 목록 방식이다. 코드 `scripts/course/ai_intent.py`, 시험 `py -3 -I -X utf8 scripts/course/test_ai_intent.py -v`(실제 키·네트워크 없이 돈다).
- 콘솔에서 확인: `py -3 -I -X utf8 scripts/course/recommender.py "문장" --acc first`. 두 구현이 같은 경로를 내는지는 `npm test`(course.test.ts)가 확인한다.
- 도로 경로는 OSRM(OpenStreetMap 기반, 키 없음) 공개 데모 서버(`router.project-osrm.org`)에서 받는다. 소량·비상업 용도 서버라 시연용이며, 팀 서버로 바꿀 때는 `VITE_OSRM_URL`(웹)·`JDT_OSRM_URL`(Python)을 쓴다. 받지 못하면 직선과 어림 시간(직선 × 1.35, 시속 35km)으로 그린다. 실시간 교통은 반영하지 않는다.
- 동선은 **한 동네로 묶는다**: 코스의 모든 장소를 출발 장소에서 직선 3km 안(`cluster_km`), 다음 장소까지 3km 안(무장애 동행 2.5km)에서 고르고, 1km당 감점으로 가까운 곳을 먼저 고른다. 3곳 미만으로 묶이는 동네는 코스로 내지 않는다. 문장 10개 기준 코스 운전 거리 평균 약 4km. 검색어에 이름을 말한 장소끼리는 멀어도 그대로 잇는다.
- 조정값(동네 반경, 구간 최대 거리, 주차 가중치, 체류 시간 등)은 `scripts/course/recommender.py`의 `CAR` 한 곳에서 바꾼다. 브라우저 계산도 places.json으로 같은 값을 받는다. 점수는 공공데이터 원문 기반 참고값이다.

### 9.6 축제 팝업 시안(`popup.html`)

저장소 루트의 `popup.html`은 팀원이 만든 축제 선택 팝업 시안이다(커밋 `30edcfe`). React 앱과 별개인 한 파일짜리 페이지라 브라우저로 바로 연다(`start popup.html`). "코스에 추가하기" 버튼의 `addCourse()`는 아직 안내창만 띄우며, 추천 가중치 연결은 남은 작업이다(파일 안 TODO).
