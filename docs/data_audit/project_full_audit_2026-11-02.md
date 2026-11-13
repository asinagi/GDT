# JDT 로컬 프로젝트 전수 감사 보고서

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**감사 기준일**: 2026-11-02  
**대상**: `D:\JDT` 작업 트리, Git 이력과 원격 `asinagi/JDT`, 데이터셋 7종, 파이프라인·문서, UI·API·DB, 강의 마일스톤  
**방식**: 읽기 전용 정적 검사, 임시 폴더 복사본에서의 격리 재실행, 프로젝트 코드와 독립된 검사 스크립트(부록 B)  
**변경 범위**: 이 보고서와 함께 쓴 문서 3종만 새로 만들었다. 기존 코드·데이터·문서는 수정하지 않았고 커밋·푸시하지 않았다.  
**함께 읽을 문서**: [개발 로드맵](../planning/development_roadmap_2026-11-02.md) · [UI 설계 초안](../ui_design/ui_design_draft_2026-11-02.md)

---

## 0. 결론 요약

1. **실제 완성 범위는 데이터 수집·정규화와 P4 정제 파이프라인까지다.** 정제와 검증을 격리 복사본에서 다시 돌려도 데이터 산출물이 바이트 단위로 같았고, 검증 결과도 PASS 15 / FAIL 0 / BLOCKED 5로 같았다.
2. **XML·DTD/XSD·JSON-LD, 온톨로지·RDF·SPARQL, 그래프 머신러닝, UI·API·DB, 독립 테스트 스위트는 저장소에 없다.** DB는 관계형 테이블 설계 문서만 있다.
3. **가장 큰 데이터 결함은 군산 추출 범위다.** 구 지역코드(`areacode=37`, `sigungucode=2`)로만 걸러서, 주소·법정동 기준 군산 TourAPI 330건 중 114건, 무장애 72건 중 26건만 들어 있다. 고군산군도, 군산근대역사박물관 같은 핵심 관광지가 빠졌다.
4. **공개 GitHub 저장소의 원격 `main`에 `.env`가 남아 있다.** 그 안의 TourAPI 키는 현재 쓰는 키와 같다.
5. **원격은 2026-10-06 상태다.** 로컬 `main`이 20커밋 앞서 있고, P4 작업 전체를 포함한 115개 경로가 커밋되지 않아 이 PC에만 있다.
6. **P4 문서 생성 단계가 현재 상태에서 실패한다.** 제출 문서 md에서 15절 이후가 사라져 같은 이름의 html과 내용이 다르다.

### 가장 먼저 해결할 문제 5개

| 순위 | 문제 | 근거 | 첫 조치 | 결정·수행 |
|---|---|---|---|---|
| 1 | 공개 저장소에 TourAPI 키 노출 | 원격 `main` 트리에 `.env` 존재, 비인증 요청으로 내려받기 가능, 현재 키와 해시 동일 | 공공데이터포털에서 키 재발급·기존 키 폐기. 이력 정리(강제 푸시)는 팀 합의 후 결정 | 사용자 |
| 2 | P4 작업 전체 미백업 | 원격 10-06, 로컬 20커밋 앞섬, 미커밋 115경로 | 1번 처리 후 비밀·대용량 제외를 확인하고 작업 브랜치로 커밋·푸시 | 사용자 승인 |
| 3 | 군산 추출 범위 누락 | TourAPI 216건, 무장애 46건 누락 | 이미 받은 전국 원천에서 법정동 코드·주소 기준으로 다시 추출 후 재정제. 상세 API 재수집은 승인 후 | 개발 |
| 4 | 문서 자동 생성 실패와 제출 수치 오류 | `10_build_reports.py` 종료코드 1, md 14절과 html 18절 불일치, 6,231건·13절 결론 오류 | 생성기 수정, 제출 문서 재생성·정정 | 개발 |
| 5 | 데이터 계약 이중화 | K1~K5 정의 2벌, 매칭 상태 이름 2벌, `canonical_places.csv`의 미검증 병합, 식별자 소수점 188행, `_available` 의미 | XML·RDF 작업 전에 단일 데이터 계약 확정 | 개발·팀 |

---

## 1. 감사 방법과 한계

### 1.1 수행한 검사

- 파일 구조, Git 상태, 브랜치·워크트리·stash, 원격 헤드(`git ls-remote`, 읽기 전용)를 확인했다.
- 핵심 코드를 직접 읽었다: `scripts/clean/` 전체 구조, `run_all.py`, `09_validate.py`, `10_build_reports.py`, `scripts/mapping/02_build_canonical_places.py`, `scripts/accessibility/02_normalize_accessibility.py`.
- 7개 데이터셋의 전 단계 파일을 부록 B의 독립 스크립트로 다시 계산했다. 이 스크립트는 프로젝트 코드를 불러오지 않는다.
- `.env`와 전국 대용량 파일을 뺀 78MB 복사본을 임시 폴더에 만들고 일회용 Git 저장소로 묶었다. 그 안에서 두 프로젝트 스킬의 명령 7개를 실행하고 산출물 해시를 프로젝트본과 비교했다.
- 외부는 읽기만 했다. GitHub 공개 API로 저장소 공개 여부를 확인했고, `Leonxlnx/taste-skill` 저장소 문서를 열람했다.

### 1.2 하지 않은 것

- 공공데이터 API 호출, 원본·정제 데이터 수정, 프로젝트 폴더 안에서의 파이프라인 실행, 커밋·푸시, 플러그인 설치는 하지 않았다.
- 비밀값은 출력하지 않았다. `.env` 값은 길이와 SHA-256 앞 12자리만 비교했다.

### 1.3 한계

- 강의자료(교안)가 `D:\JDT`, `D:\JDT-data-audit`, `D:\JDT-premerge-backup` 어디에도 없다. 감사 당시에는 6장의 마일스톤 번호를 가정으로 표시했고, 같은 날 사용자가 제공한 공식 정의로 6장을 정정했다.
- TourAPI 좌표계 명세 원문, 식품안전나라·주차장 원천 명세가 저장소에 없다. 좌표계는 메타데이터와 파이프라인 기록만 대조했다.
- 휴리스틱 매칭 51건이 실제로 같은 장소인지는 사람 확인이 필요해 판정하지 않았다.

---

## 2. 실제 프로젝트 현황

### 2.1 경로

| 경로 | 내용 | 상태 |
|---|---|---|
| `D:\JDT` | 주 작업 트리, `main` | 미커밋 115경로 |
| `D:\JDT-data-audit` | `data-audit-prep` 브랜치 워크트리 | `main`에 병합됨, 변경 0 |
| `D:\JDT-premerge-backup` | 수집 문서 7개 + 스크립트 1개(64KB) | P4 이전 문서 사본. P4 백업이 아니다 |

### 2.2 지침과 환경

| 항목 | 확인값 |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, `README` | 없음 |
| 프로젝트 스킬 | `.claude/skills/jdt-p4-clean`, `.claude/skills/jdt-column-cleaning-report` (미커밋) |
| 의존성 명세 | 없음(`requirements.txt`, `pyproject.toml`, `package.json` 모두 없음) |
| 실행 환경 | Python 3.12.1, pandas 2.2.3, numpy 1.26.4, matplotlib 3.8.3, requests 2.34.2, python-dotenv |
| 후반 단계 라이브러리 | lxml, xmlschema, rdflib, pyshacl, networkx, PyG 미설치. Flask 3.0.2는 설치돼 있으나 프로젝트에서 쓰지 않음 |
| Node.js | v20.13.1 |

### 2.3 코드 영역별 실제 구현

Python 파일 44개, 9,704줄이다.

| 영역 | 실제 파일 | 판정 | 근거 |
|---|---|---|---|
| 수집 | `scripts/tourapi/02_collect_*.py`, `06_collect_pet_tour.py`, `scripts/accessibility/01_collect_accessibility.py`, `scripts/foodservice/01_download_foodservice.py` | 구현 | 원시 산출물 존재. 외부 API라 이번에 재실행하지 않음 |
| 정규화 | `scripts/tourapi/03_normalize.py`, `07_normalize_pet_tour.py`, `scripts/foodservice/02_normalize.py`, `scripts/accessibility/02_normalize_accessibility.py` | 구현 | 전국 정규화 행 수가 원시와 같음 |
| 군산 필터 | `scripts/filter/filter_gunsan.py` | 결함 | 구 지역코드 규칙(4.2절) |
| 정제·K1~K5 | `scripts/clean/00~08`, `utils.py`, `k1_beopjeong.py`, `common.py` | 구현 및 검증 완료 | 격리 재실행 산출물 동일 |
| 검증 | `scripts/clean/09_validate.py` | 구현 및 검증 완료 | 20개 항목, 내장 사례 K1 17개·시간 10개 |
| 문서 생성 | `scripts/clean/10_build_reports.py` | 현재 실패 | 4.9절 |
| 문서 생성 | `scripts/docs/generate_column_dictionary.py`, `build_cleaning_results.py` | 동작 | 산출물 동일 |
| 매핑 | `scripts/mapping/01~03` | 구현, 병합 규칙 문제 | 4.6절 |
| 감사 | `scripts/audit/inspect_all_datasets.py`, `generate_candidates.py` | 구현 | 2026-10-12 산출물 |
| XML·JSON-LD·RDF·SPARQL·UI·API·DB·테스트 | 없음 | 미구현 | 파일·코드 검색 0건 |
| 정리 대상 | `scripts/tourapi/05_collect_category_codes.py`(0줄), 루트 `.py`(6줄 코드 조각) | 추적 중인 잔여 파일 | 둘 다 원격에도 있음. `.py`에 비밀값은 없음 |

---

## 3. Git 동기화·백업·보안

| 항목 | 확인값 | 근거 |
|---|---|---|
| 현재 브랜치 | `main` @ `b6d31d9` (2026-10-13 16:31) | `git branch -vv` |
| 원격 `main` | `7e60719` (2026-10-06 17:56) | `git ls-remote origin` (2026-11-02 조회) |
| 로컬과 원격 차이 | 로컬이 20커밋 앞섬. 원격에만 있는 커밋 0 | `origin/main`이 로컬 `main`의 조상 |
| 원격 브랜치 | `main` 하나 | `git ls-remote` |
| `data-audit-prep` | `53b22f7`, `4c89b94`에서 `main`에 병합. 워크트리 변경 0 | `git branch --merged main` |
| 미커밋 | 115경로(수정 1: `data/metadata/datasets.csv`, 신규 114) | `git status --porcelain -uall` |
| 미커밋 분포 | `docs/data_design` 55, `data/*` 25, `scripts/clean` 18, `logs` 6, `.claude/skills` 2, `scripts/docs` 2, `docs/data_audit` 2, `docs/cleaning_rules.md` 1, 루트 파일 4 | 같은 명령 |
| git 제외 대용량 | `foodservice_raw.csv` 699MB, `foodservice_normalized.csv` 992MB, `tourapi_all.json` 44MB와 페이지 50개, 무장애 페이지·상세 1,013개 | `.gitignore` |
| stash | 없음 | `git stash list` |
| 백업 | `D:\JDT-premerge-backup`에 P4 산출물 없음 | 파일 8개 |
| `.env` 추적 이력 | 첫 커밋 `fcad983`에 포함, `950a547`에서 추적 제거. `950a547`은 아직 푸시되지 않음 | `git log --all -- .env` |
| 원격의 `.env` | 원격 `main` 트리에 있음. 저장소가 공개 상태(비인증 API 응답 200), raw 파일 응답 200 | `git ls-tree 7e60719 -- .env`, HTTP 상태 코드만 확인 |
| 키 교체 여부 | `TOUR_API_KEY`의 길이(64)와 SHA-256 앞 12자리가 원격 `.env`와 현재 `.env`에서 같음 → 미교체 | 값 미출력 비교 |
| 다른 키 | `FOOD_SAFETY_API_KEY`, `ACCESSIBLE_TOUR_API_KEY`는 Git 이력에 없음 | 이력의 `.env`에는 키 1개뿐 |
| 루트 중복 파일 | `parking_gunsan_normalized.csv`, `tourist_spots_all_normalized.csv`, `data_metadata_tourist_spots_all_metadata.json`, `국토교통부_전국 법정동_20260630.csv`가 `data/` 사본과 SHA-256 동일 | 해시 비교 |
| 카탈로그 2벌 | `docs/datasets.csv`(4행, 원격에 있음)와 `data/metadata/datasets.csv`(7행, 수정됨)가 다름. 후자의 Foodservice 제목에 오타 `식품접각업정보` | 파일 비교 |

**판정**: 현재 원격은 P4 이전 상태이므로 이 PC가 손상되면 P4 작업이 사라진다. 다만 `.env`를 지운 커밋(`950a547`)을 푸시해도 원격 이력에는 키가 남는다. 따라서 키 재발급이 푸시보다 먼저다.

---

## 4. 데이터셋별 검증 결과

모든 수치는 2026-11-02에 최신 파일에서 다시 계산했다. 계산 코드는 부록 B에 있다.

### 4.1 단계별 건수와 전국·군산 구분

| 데이터셋 | 전국 원천 | 전국 정규화 | 군산 추출(현재 규칙) | 정제(Clean) | 위치 계산 가능 | 핵심 파일 |
|---|---|---|---|---|---|---|
| TourAPI | 49,613 | 49,613 | 115 (구 지역코드 37/2) | 115 | 115 | `data/raw/tourapi/tourapi_all.json`, `data/clean/tour_spots.csv` |
| Accessibility | 9,629 | 9,629 | 26 (구 지역코드 37/2) | 26 | 26 | `data/raw/accessibility/accessibility_list.json`, `data/clean/accessibility.csv` |
| Foodservice | 3,160,064 (git 제외, 로컬만) | 3,160,064 (git 제외) | 원천 18,404 / 주소 필터 18,402 | 5,975 | 5,967 | `data/raw/foodservice/foodservice_gunsan_raw.csv`, `data/clean/foodservice.csv` |
| Pet Tour | 수집 안 함(군산만) | — | 115 조회 (정보 있음 4) | 115 | 115 | `data/raw/tourapi/pet/pet_tour_gunsan_raw.json`, `data/clean/pet_tour.csv` |
| 군산시 주차장 | 원시 파일 없음 | 176 (제공된 정규화 파일) | 176 | 176 | 175 | `data/normalized/parking_gunsan_normalized.csv`, `data/clean/parking.csv` |
| 법정동코드(참조) | 20,561 | 20,561 | 140 | 참조 데이터(장소 아님) | — | `data/raw/beopjeongdong/…_20260630.csv`, `data/normalized/beopjeongdong_normalized.csv` |
| 지역별 관광명소(500) | 원시 파일 없음 | 500 | 1 (구 지역코드 37/2) | 표본 500 (장소 미등록) | — | `data/normalized/tourist_spots_all_normalized.csv`, `data/clean/tourist_spots_all_sample.csv` |

- 전국 원천과 군산 추출본은 파일이 분리돼 있다. 전국본은 `data/raw/`·`data/normalized/`, 군산본은 `data/filtered/gunsan/`, 정제본은 `data/clean/`이다.
- Foodservice 군산본은 두 갈래다. 군산 전용 원천 `foodservice_gunsan_raw.csv`(18,404행)를 정제가 쓰고, 전국 정규화본을 주소로 거른 `foodservice_gunsan.csv`(18,402행)는 정제에 쓰이지 않고 컬럼 명세에만 등록돼 있다. 2행 차이는 관리기관이 군산시이지만 주소가 성남시·완주군인 폐업 업소 2곳이다. 둘 다 폐업이라 정제본 5,975건에는 영향이 없다.
- Pet Tour는 목록 API가 없어 군산 TourAPI 115곳만 상세 조회했다. 전국 수집 스크립트(`scripts/acquisition/collect_pet_nationwide.py`)는 문서상 미실행이고 산출물도 없다.
- 주차장과 지역별 관광명소는 원시 파일이 없다. 제공된 정규화 파일이 가장 앞 단계다.

### 4.2 군산 추출 범위 결함

| 원천 | 전국 레코드 | 구 지역코드 비어 있음 | 현재 규칙(37/2) | 법정동 52/130 | 주소에 '군산시' | 법정동 또는 주소 | 현재 군산본에 없는 군산 레코드 |
|---|---|---|---|---|---|---|---|
| TourAPI | 49,613 | 30,990/49,613 (62.5%) | 115 | 329 | 330 | 330 | 216 |
| Accessibility | 9,629 | 5,637/9,629 (58.5%) | 26 | 72 | 72 | 72 | 46 |

| 원천 | 누락 레코드의 콘텐츠 유형 |
|---|---|
| TourAPI | 음식점 74, 쇼핑 52, 관광지 49, 숙박 16, 레포츠 11, 문화시설 9, 축제·행사 4, 여행코스 1 |
| Accessibility | 음식점 17, 관광지 13, 쇼핑 7, 문화시설 4, 숙박 4, 레포츠 1 |

- 현재 군산본은 `area_code=37 AND sigungu_code=2` 규칙으로 만들었다(`data/filtered/gunsan/filter_manifest.json`). 그런데 전국 TourAPI의 62.5%, 무장애의 58.5%는 구 지역코드가 비어 있고 법정동 코드(`lDongRegnCd`, `lDongSignguCd`)만 있다.
- 그 결과 TourAPI 군산 330건 중 114건만 들어왔다. 현재 115건 중 1건(`2743296` 새만금무궁화공원)은 주소가 김제시다.
- 빠진 TourAPI 예: 군산근대역사박물관, 고군산군도, 고군산섬잇길, 국립군산대학교 박물관, 군산 3·1운동 100주년 기념관. 빠진 무장애 예: 군산근대역사박물관, 군산근대미술관, 군산 공설시장.
- 무장애 상세는 실제 군산 72곳 중 27곳만 캐시에 있다. 반려동물 상세는 빠진 216곳을 조회한 적이 없다.
- 과거 검증(`docs/data_acquisition/04_gunsan_derivation_status.md`)은 같은 구 지역코드로 받은 두 결과를 비교해 "일치"로 판정했다. 이 방식으로는 누락을 찾을 수 없다.
- 전국 원천을 이미 갖고 있으므로 목록 재추출에는 API 호출이 필요 없다. 무장애 45곳과 반려동물 216곳의 상세만 새로 받아야 한다.

### 4.3 기본키·중복·결측·자료형·좌표계·출처

| 데이터셋(정제본) | 행 × 열 | 기본키·고유 | 중복 | 주요 결측 | 좌표 범위(위도/경도) | 좌표계 상태 | 출처·라이선스(메타데이터 기준) |
|---|---|---|---|---|---|---|---|
| TourAPI | 115 × 54 | content_id 고유 115 | 0 | tel 115, 대표이미지 33 | 35.79964~36.02468 / 126.39451~126.85871 | WGS84 선언(원천 명세 기준) | 한국관광공사 KorService2, 이용허락범위 제한 없음; 이미지는 공공누리 유형별 |
| Accessibility | 26 × 105 | content_id 고유 26 | 0 | tel 26 | 35.81021~36.02243 / 126.41241~126.76705 | WGS84 선언(원천 명세 기준) | 한국관광공사 KorWithService2, 이용허락범위 제한 없음 |
| Foodservice | 5,975 × 48 | BSN_LCNS_LEDG_NO 고유 5,975 | 원천 PK 중복 0 (LCNS_NO는 3건 중복) | 좌표 8, tel 5,975(전부), 위생등급 5,689 | 35.79742~36.11935 / 125.97977~126.91361 | WGS84 가정·미확인 | 식약처 I1200, 이용허락범위 제한 없음 |
| Pet Tour | 115 × 52 | content_id 고유 115 | 0 | 반려동물 정보 없음 111 | TourAPI와 동일 | WGS84 선언(TourAPI 복사) | 한국관광공사 detailPetTour2, 이용허락범위 제한 없음 |
| 군산시 주차장 | 176 × 65 | parking_id 고유 176 | 주차장관리번호 4개 번호가 2행씩(8행) | 좌표 1, 장애인구역 미상 2 | 35.80212~36.03004 / 126.39909~126.87489 | WGS84 가정·미확인 | 출처 문자열 PUBLIC_DATA_PORTAL뿐, URL·라이선스 미기재 |
| 법정동코드 | 20,561 × 19 | beopjeong_code 고유 20,561 | 0 | 폐지여부 컬럼 없음 | — | — | 국토교통부 파일, 상세 URL·라이선스 미기재 |
| 지역별 관광명소(500) | 500 × 31 | contentid 고유 500 | 전국 TourAPI와 중복 499 | 구 지역코드 비어 있음 274 | TourAPI와 같은 원천 | WGS84(TourAPI) | 메타데이터에 라이선스 없음, raw_file 경로 부재 |

- 자료형: 모든 정제 CSV는 UTF-8-SIG이고, 좌표 칸 중 숫자로 읽히지 않는 값은 0개다. 법정동코드는 20,561행 전부 10자리 숫자 문자열이다.
- 전국 TourAPI 정규화본에는 좌표 결측 52건, 숫자가 아닌 좌표 2칸, 한국 범위 밖 좌표(0,0 포함) 55건이 있다. 군산 정제본에는 없다.
- Foodservice 원천 주소는 18,404행 중 18,402행의 값이 `전북특별자치도 군산시` 그대로다. 업소별 상세 주소가 원천에 없다.
- 전화번호는 TourAPI·무장애·Foodservice 정제본에서 모두 비어 있다. 화면에 연락처를 보여줄 수 없다.
- TourAPI 정규화본에 있던 이미지 저작권 유형(`copyright_type`: Type1 20, Type3 62, 빈 값 33)이 정제본 `tour_spots.csv`에는 없다. 이미지를 화면에 쓰려면 이 값을 되살려야 한다.

### 4.4 Foodservice 5,975건과 5,967건의 관계

| 단계 | 건수 | 내용 |
|---|---|---|
| 군산 원천 | 18,404 | `BSN_LCNS_LEDG_NO` 고유 18,404 |
| 폐업 제외 | 12,051 | `CLSBIZ_DT` 있음 → `data/review/foodservice_excluded.csv` |
| 업종 범위 밖 제외 | 378 | 유흥주점·단란주점·위탁급식 등 → 같은 파일 |
| 정제본 | 5,975 | 일반음식점 4,531, 휴게음식점 1,358, 제과점 86 |
| 위치 계산 가능 | 5,967 | `routable=Y`, `data/clean/foodservice_routable.csv` |
| 좌표 결측 보존 | 8 | 정제본에 남고 `routable=N`, 좌표 빈 값. 음식점 6, 휴게음식점 2. `data/review/foodservice_coord_hold.csv` |

- 18,404 = 5,975 + 12,429가 성립하고 제외 파일과 정제본의 식별자는 겹치지 않는다.
- 결측 8건은 삭제되지 않았고 위치 계산에서만 빠진다. 2026-10-13 첫 감사의 "정제 5,967, 제외 12,437"은 조치 후 "정제 5,975, 제외 12,429"로 바뀌었고 현재 파일도 그렇다.

### 4.5 연결키 K1~K5

| 데이터셋 | 레코드 | K1 코드표에 있는 코드 | K1 동·리 수준 확정 | K1 시군구 수준만 | K2 좌표 유효 | K2 CRS 공식 확인 | K3 주소 문자열 | K3 도로명·지번 상세주소 | K3 공식 주소 검증 | K4 변환 성공 | K5 내부 개념 매핑 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TourAPI | 115 | 115/115 (100.0%) | 55/115 (47.8%) | 29/115 (25.2%) | 115/115 (100.0%) | 115/115 (100.0%) | 115/115 (100.0%) | 112/115 (97.4%) | 0/115 (0.0%) | created ok 115; modified ok 115 | 115/115 (100.0%) |
| Accessibility | 26 | 26/26 (100.0%) | 15/26 (57.7%) | 8/26 (30.8%) | 26/26 (100.0%) | 26/26 (100.0%) | 26/26 (100.0%) | 26/26 (100.0%) | 0/26 (0.0%) | created ok 26; modified ok 26 | 26/26 (100.0%) |
| Foodservice | 5,975 | 5,975/5,975 (100.0%) | 0/5,975 (0.0%) | 5,975/5,975 (100.0%) | 5,967/5,975 (99.9%) | 0/5,975 (0.0%) | 5,975/5,975 (100.0%) | 0/5,975 (0.0%) | 0/5,975 (0.0%) | license_date ok 5,975; created ok 5,975; last_updated ok 5,975 | 5,975/5,975 (100.0%) |
| PetTour | 115 | 115/115 (100.0%) | 55/115 (47.8%) | 29/115 (25.2%) | 115/115 (100.0%) | 115/115 (100.0%) | 115/115 (100.0%) | 112/115 (97.4%) | 0/115 (0.0%) | 시간 속성 없음 | 115/115 (100.0%) |
| Parking | 176 | 176/176 (100.0%) | 166/176 (94.3%) | 9/176 (5.1%) | 175/176 (99.4%) | 0/176 (0.0%) | 176/176 (100.0%) | 176/176 (100.0%) | 0/176 (0.0%) | data_ref_date ok 176; hours_format ok 176 | 176/176 (100.0%) |

- **K1 두 지표는 반드시 따로 읽어야 한다.** "코드표에 있는 코드 100%"에는 시군구 코드 `5213000000`만 가진 레코드가 포함된다. 장소별 법정동(동·리)을 확정한 비율은 TourAPI 47.8%, 무장애 57.7%, 주차장 94.3%, Foodservice 0%다. Foodservice는 원천 주소가 시군구까지라 주소로는 더 나아갈 수 없다.
- **K2**: 좌표 존재·범위 유효와 좌표계 공식 확인은 다르다. TourAPI 계열은 원천 명세의 WGS84 선언을 근거로 확인 처리돼 있으나 명세 원문 사본은 저장소에 없다. Foodservice와 주차장은 값 범위만 맞는 가정 상태다.
- **K3**: 주소 문자열 정규화는 전부 됐지만 공식 주소 검증은 0건이다. 주소 API 인증키가 `.env`에 없다.
- **K4**: 날짜 변환은 값이 있는 행에서 모두 성공한다. 그러나 시간 속성의 의미는 제한적이다.
  - TourAPI `created_time`·`modified_time`은 콘텐츠 등록·수정 시각이고 운영시간이 아니다.
  - Foodservice `LAST_UPDT_DTM`은 일괄 갱신 시각이다. 정제본 3,423건이 일괄 갱신 시각을 공유하고, 군산 원천에서는 10,073건이 `2024-01-17 20:38:22.174902` 하나를 공유한다. 업소별 최신성 지표로 쓸 수 없다. `CRET_DTM`의 의미는 확인되지 않았다.
  - 주차장 데이터기준일자는 전 행 2026-04-17이고, 운영시각은 176곳 모두 평일·공휴일 00:00~23:59다. 구분력이 없다.
  - 코스 추천에 필요한 관광지·음식점 운영시간과 체류시간은 어떤 데이터셋에도 없다.
- **K5**: 내부 개념 매핑은 100%지만 세 가지 단서가 붙는다. 개념은 URI 없는 `JDT:` 내부 식별자 14개이고 실제 SKOS·RDF가 아니다. Foodservice 3개 업종의 매핑 신뢰도는 `close`다. 매핑할 수 없는 업종은 정제 전에 범위 밖 378건으로 빠지므로 성공률이 구성상 100%가 된다.

### 4.6 개체 매칭

| 구분 | 파일 | 건수 | 상태 분포 | 판정 |
|---|---|---|---|---|
| 정확 ID 매칭 | `docs/data_audit/place_match_candidates.csv` | 141 | TourAPI↔Accessibility 26, TourAPI↔Pet 115 (그중 반려동물 정보 있음 4) | 구현 및 검증 완료(같은 contentid). 고유 TourAPI 장소 115곳 |
| 휴리스틱 후보 | `docs/data_audit/place_match_candidates.csv` | 51 | HIGH_CONFIDENCE 40, REVIEW 6, NO_MATCH 4, AMBIGUOUS 1 | 수동 검토 0건. 자동 승격 없음 |
| 같은 51건의 매핑 파일 | `data/mapped/tourapi_foodservice_mapping.csv` | 51 | EXACT_MATCH 38, REVIEW 6, NO_MATCH 4, HIGH_CONFIDENCE_MATCH 2, AMBIGUOUS 1 | 상태 이름이 후보 파일과 다름 |
| 통합 장소(부분) | `data/mapped/canonical_places.csv` | 51 | 2개 출처 병합 47 (REVIEW·AMBIGUOUS 포함), 단일 4 | 미검증 병합 포함 |
| 주차장 근접 후보 | `data/mapped/parking_nearby_candidates.csv` | 8,206 | 전부 CANDIDATE; 반경 300m, 장소당 최대 3 | 후보 관계(직선거리) |
| K1 재확인 | `data/review/place_match_k1_recheck.csv` | 192 | same_code 104, same_sigungu_only 84, not_comparable 4; 상태 변경 0 | 상태 보존 확인 |

- **정확 ID 매칭 141쌍**은 같은 `contentid`라는 점에서 사실이다. 다만 TourAPI↔Pet 115쌍 중 반려동물 정보가 실제로 있는 쌍은 4쌍이다. 추가 정보가 붙는 연결은 무장애 26쌍과 반려동물 4쌍, 합계 30쌍이다. 141쌍이 가리키는 고유 장소는 TourAPI 115곳이다.
- **휴리스틱 후보 51건**은 군산 TourAPI 음식점(`contenttypeid=39`) 51곳 전부를 Foodservice와 대조한 결과다. Foodservice 식별자가 있는 47건은 모두 정제본 5,975건에 있다. 30m 이내가 44건, 최대 거리는 250.6m다. 수동 검토 기록은 없다.
- **상태 이름이 파일마다 다르다.** 후보 파일의 HIGH_CONFIDENCE 40건이 매핑·통합 파일에서는 EXACT_MATCH 38건과 HIGH_CONFIDENCE_MATCH 2건으로 적혀 있다.
- **`canonical_places.csv`는 미검증 매칭을 병합했다.** `scripts/mapping/02_build_canonical_places.py` 51행이 REVIEW와 AMBIGUOUS를 매칭 성공으로 묶어, REVIEW 6건과 AMBIGUOUS 1건이 출처 2개짜리 통합 장소가 됐다. "자동 승격 금지" 원칙과 충돌한다. `match_status` 컬럼이 남아 있어 걸러낼 수는 있다.
- 후보 파일 192행 중 188행의 `right_id`가 `2568281.0` 형식이다. 원본은 그대로 두고 재확인 사본에서만 정수로 조인하고 있다.
- 주차장 근접 후보 8,206행은 전부 CANDIDATE이고 직선거리 300m 이내, 장소당 최대 3개다. 관광지 68/115곳, 음식점 3,711/5,967곳이 후보를 가진다.

### 4.7 "정보 없음"과 "불가"의 구분

| 데이터 | 필드 | 실제 값 | 판정 |
|---|---|---|---|
| Pet Tour 정제본 | `pet_data_status`, `pet_allowed` | NO_DATA 111건은 `pet_allowed` 빈 값과 "동반 불가 확정이 아님; 미확인" 주석. AVAILABLE 4건은 True(전구역 1, 일부구역 3) | 구분 유지 |
| Foodservice 정제본 | `pet_allowed`(원천 `PET_OUTIN_YN`) | 빈 값 5,566, N 400, Y 9 | N의 공식 의미 미확인. "불가"로 단정하면 안 됨 |
| 무장애 정제본 | `acc_*_available` | 원문이 있으면 True, 상세를 받았지만 항목이 비면 False, 상세 미수집이면 None(`02_normalize_accessibility.py` 230~231행) | True=정보 있음, False=정보 없음. 시설 유무가 아님 |
| 주차장 근접 후보 | 후보 유무 | 300m 안에 공영주차장 후보가 없으면 행이 없음 | "주차 불가"가 아니라 "근처 공영주차장 후보 없음" |

- 군산 무장애 26곳의 항목 728칸 중 True 110칸, False 618칸이다. 원문에 "없음·불가" 같은 부정 표현이 있는 칸은 0개다.
- 휠체어 대여 정보는 26곳 모두 없다. 정보가 가장 많은 항목은 이동 경로 22곳, 출입구 18곳, 화장실 12곳, 주차 11곳이다.

### 4.8 기존 검증 PASS 15 / FAIL 0 / BLOCKED 5의 후속 상태

| ID | 항목 | 2026-10-13 | 2026-11-02 재실행 | 해결에 필요한 것 |
|---|---|---|---|---|
| V03 | 법정동 현존·폐지 코드 구분 | BLOCKED | BLOCKED | 폐지 이력이 들어 있는 코드표 |
| B01 | Foodservice 좌표계 공식 확인 | BLOCKED | BLOCKED | 식품안전나라 원천 명세 |
| B02 | 주차장 좌표계 공식 확인 | BLOCKED | BLOCKED | 주차장 원시 파일과 표준데이터 명세 |
| B03 | 공식 도로명주소 검증 | BLOCKED | BLOCKED | 주소 API 인증키(현재 `.env`에 없음) |
| B04 | 도로명만 있는 주소의 상세 법정동 | BLOCKED | BLOCKED | 주소 API 또는 법정동 경계 데이터 |

- 2026-10-13 21:55 이후 프로젝트 파일 변경이 없다. 5건 모두 후속 해결이 없었다.
- 첫 감사의 P1·P2 결함은 해결 상태가 유지된다. 정제·검토·매핑·로그 파일에 구 코드 `4513…`이 0건이고, `LAST_UPDT_DTM` 변환은 5,975/5,975 성공이다.
- 이 20개 검증 항목에는 4.2절의 범위 결함을 잡는 항목이 없다.

### 4.9 격리 재실행 결과

| 명령 | 종료코드 | 결과 |
|---|---|---|
| `scripts/clean/run_all.py` | 0 | `data/clean`, `data/review`, `data/mapped`, 법정동 산출물이 프로젝트본과 SHA-256 동일. 로그 2개는 실행 시각만 다름 |
| `scripts/clean/09_validate.py` | 0 | PASS 15, BLOCKED 5, FAIL 0. 로그의 V16 컴파일 대상 수만 42개에서 44개로 다름(문서 스크립트 2개가 나중에 추가됨) |
| `scripts/clean/10_build_reports.py` | 1 | 규칙서는 같게, 조치 보고서는 V16 수치만 다르게 생성. 제출 문서 md에 `## 15. `가 없어 중단되어 제출 md·html과 카탈로그를 갱신하지 못함 |
| `scripts/clean/summary.py` | 0 | 요약 동일 |
| `scripts/clean/11_clean_tourist_spots_sample.py` | 0 | 표본 500건 동일 |
| `scripts/docs/generate_column_dictionary.py` | 1 | 산출물 27개 동일. 전국 대용량 파일 2개가 없는 환경에서는 헤더 일치 검사가 실패함 → 새로 클론한 환경에서는 재현 불가 |
| `scripts/docs/build_cleaning_results.py` | 0 | CSV, 차트 12개, md·html 동일 |

- `docs/data_design/12_notion_submission_summary.md`는 2026-10-13 21:55에 저장됐고 내용이 커밋 `b6d31d9`과 같다(1~14절). 같은 이름의 html은 18:26 생성본이라 15~18절이 있다.

---

## 5. 기능별 완료 상태

판정 기준: 구현 및 검증 완료 / 구현됐으나 검증 부족 / 일부 구현 / 설계만 존재 / 미구현 / 확인 불가

| 기능 | 판정 | 근거 |
|---|---|---|
| TourAPI 전국 목록 수집 | 구현 및 검증 완료 | 49,613건 = `totalCount`, `contentid` 고유 |
| 무장애 전국 목록 수집 | 구현 및 검증 완료 | 9,629건 고유 |
| 무장애 상세 수집 | 일부 구현 | 전국 1,003/9,629, 실제 군산 27/72 |
| Foodservice 수집 | 구현됐으나 검증 부족 | 전국 3,160,064건은 로컬에만 있음. 원천 좌표계·상세 주소 없음 |
| 반려동물 상세 수집 | 일부 구현 | 군산 115곳 조회·정보 4건. 누락 군산 216곳 미조회 |
| 주차장 | 구현됐으나 검증 부족 | 제공된 정규화 파일만 있음. 원시 대조 불가 |
| 법정동코드 참조 | 구현 및 검증 완료 | 20,561건 고유, 군산 140건 |
| 지역별 관광명소 500 | 구현 및 검증 완료(검증용) | 499건 중복, 1건 신규(서울 송파구) |
| 전국 정규화 | 구현 및 검증 완료 | 행 수가 원시와 같고 키 고유 |
| 군산 범위 추출 | 일부 구현 | 구 지역코드 규칙으로 TourAPI 216건·무장애 46건 누락 |
| P4 정제 | 구현 및 검증 완료 | 격리 재실행 산출물 동일 |
| K1 행정구역 | 일부 구현 | 장소별 동·리 확정: TourAPI 47.8%, Foodservice 0% |
| K2 좌표 | 구현됐으나 검증 부족 | Foodservice·주차장 좌표계 공식 확인 0 |
| K3 주소 | 구현됐으나 검증 부족 | 문자열 정규화만, 공식 검증 0 |
| K4 시간 | 일부 구현 | 변환은 성공, 운영시간 없음, 일괄 갱신 시각 |
| K5 분류 | 일부 구현 | 내부 개념 14개, URI·외부 표준 없음 |
| 정확 ID 매칭 | 구현 및 검증 완료 | 141쌍 |
| 휴리스틱 매칭 | 구현됐으나 검증 부족 | 51건 미검토 |
| 통합 장소 마스터 | 일부 구현 | 음식점 51곳만, 미검증 병합 포함 |
| 주차장 근접 연결 | 구현 및 검증 완료(후보 수준) | 8,206행 |
| 컬럼 명세 | 구현 및 검증 완료 | 23개 데이터셋 767컬럼(확정 706, 추정 57, 확인 필요 4) |
| EDA·시각화 | 일부 구현 | 정제 전후 품질 차트 12개만 있음 |
| XML·DTD·XSD | 미구현 | 파일·코드 0건 |
| JSON | 일부 구현 | 원천 응답·메타데이터 JSON만 있음 |
| JSON-LD | 미구현 | — |
| 온톨로지 | 미구현 | K5 매핑표와 논리 ERD만 있음 |
| RDF·SPARQL | 미구현 | — |
| 그래프 ML·추론·GraphRAG | 미구현 | — |
| DB | 설계만 존재 | `docs/data_design/09_integrated_table_design.md` |
| API·UI | 미구현 | — |
| 추천 코스 로직 | 미구현 | — |
| 테스트 | 일부 구현 | 검증 스크립트 내장 사례만 있음. 독립 테스트 없음 |
| 문서 자동 생성 | 일부 구현 | `10_build_reports.py` 실패 |
| 재현 환경 명세 | 미구현 | 의존성 파일·README 없음 |

---

## 6. 강의 마일스톤 대조

### 6.1 강의자료 상태

- 강의자료는 저장소와 관련 폴더에 없다. P4 조치 보고서도 "교안 원문은 저장소에 없어 요청서의 요구사항 목록을 기준으로 평가했다"고 적었다.
- **2026-11-02 정정**: 감사 당시에는 요청서의 진도 순서로 P0~P13을 가정해 배정했으나 틀린 배정이었다. 같은 날 사용자가 공식 정의를 제공해 아래 표를 공식 정의로 바꿨다. 교안 PDF는 수강생 전용이라 저장소에 두지 않는다.
- 강의 산출물 번호와 개발 우선순위는 다른 체계다. 로드맵은 우선순위를 "긴급·중간·최종"으로 표기한다.
- 상태는 감사 시점 기준이다. P0·P1은 같은 날 S0 작업 결과를 함께 적었다.

### 6.2 P0~P13 상태표(공식 정의)

| 산출물 | 공식 정의 | 실제 파일 | 상태 | 실행 증거 | 누락 사항 | 후속 조치(로드맵 ID) |
|---|---|---|---|---|---|---|
| P0 | 실행 환경 | `requirements.txt`, `README.md`(S0에서 작성) | 구현 및 검증 완료 | 새 클론·새 가상환경에서 README 명령 재현 | 프로젝트 지침 파일 | S0-4 |
| P1 | 저장소 | Git 저장소, `.githooks/`, `scripts/security/` | 일부 구현 | P4 작업을 작업 브랜치에 커밋, 차단 훅 시험 통과 | 키 재발급, 원격 푸시, 서버 측 보호 | S0-1, S0-3, S0-8 |
| P2 | 기획서 | 저장소에 없음 | 확인 불가 | — | 기획서 위치·공개 여부 | S0-7 |
| P3 | 수집·카탈로그 | `data/raw/**`, `data/metadata/datasets.csv`, `data/metadata/*.json` | 일부 구현 | 원천 7종 확보, 카탈로그 7행 | 군산 범위 결함, 라이선스 미기재 2종, 카탈로그 2벌 | S1-1, S1-3, S1-8, S0-6 |
| P4 | 정제 | `scripts/clean/*`, `data/clean/*`, `logs/wk05_*` | 일부 구현(정제 로직은 검증 완료) | 격리 재실행 동일, PASS 15 | 문서 생성 실패, BLOCKED 5, 연결키 정의 2벌 | S1, S2-1, S2-4 |
| P5 | EDA·개체 관계 후보 | `docs/data_audit/place_match_candidates.csv`, `data/mapped/*`, 정제 품질 차트 | 일부 구현 | 정확 매칭 141쌍, 휴리스틱 후보 51, 주차장 근접 8,206 | 공간·분류·조건 EDA, 상태 어휘 통일, 장소 마스터 | S2-2, S2-3, S4-1, S4-2 |
| P6 | 대시보드 | 정적 html 보고서뿐 | 미구현 | — | 대화형 대시보드 | S4-3 |
| P7 | XML·HTML·JSON-LD | 원천·메타데이터 JSON, 생성 html 3개 | 일부 구현 | 파일 존재 | XML, 네임스페이스, DTD·XSD, JSON-LD | S3 |
| P8 | 온톨로지 | `data/metadata/k5_category_skos_map.csv`(선행 자산) | 미구현 | — | 클래스·속성·URI 설계 | S5-1, S5-2 |
| P9 | RDF 그래프·중간발표 | 없음 | 미구현 | — | 트리플 생성·SHACL 검증, 발표 자료 | S5-3, S5-4 |
| P10 | SPARQL | 없음 | 미구현 | — | 질의·엔드포인트 | S5-5 |
| P11 | 그래프 ML | 없음 | 미구현 | — | 전부 | S6-1 |
| P12 | 그래프 병합·추론·GraphRAG | `data/mapped/canonical_places.csv`(미검증 병합 포함, 그래프 아님) | 미구현 | — | 수동 검토 후 병합, 추론, GraphRAG | S2-5, S5-6, S6-2, S6-3 |
| P13 | 웹 UI·배포 | 없음 | 미구현 | — | 전부 | S4-4, S5-7, S6-4 |

### 6.3 XML 진도(P7)에서 발표할 수 있는 실제 성과와 후반 계획

- 강의 진도는 P7이지만 P5·P6 산출물(EDA, 대시보드)도 아직 없다. 중간발표는 P9(RDF 그래프)이므로 P5~P9를 모두 준비해야 한다(로드맵 4장).

**지금 실물로 보여줄 수 있는 것**

- 7종 데이터의 수집·정규화·정제 흐름과 격리 재실행으로 확인한 재현성
- 컬럼 명세 767개와 정제 전후 통계 차트
- K1~K5를 "보유율"과 "공식 검증률"로 나눈 실측표
- 원천 API 응답 JSON과 메타데이터 JSON의 계층 구조. XML 트리·요소·속성 개념을 설명하는 실제 예시로 쓸 수 있다
- 이번 감사에서 찾은 군산 범위 결함과 보정 계획. 데이터 품질 문제의 실제 사례다

**실물이 없어 성과로 발표하면 안 되는 것**

- XML·DTD·XSD·JSON-LD 산출물, 온톨로지, RDF, 추천 기능, UI

**후반에 구현할 계획**은 로드맵 S3~S6에 선행조건과 완료 기준을 적었다.

---

## 7. 오류·위험·미확인 항목

| ID | 심각도 | 내용 | 증거 | 조치 |
|---|---|---|---|---|
| SEC-01 | 치명 | 공개 저장소에 TourAPI 키 노출, 미교체 | 3장 | 재발급, 이력 정리 여부 결정 |
| GIT-01 | 높음 | P4 전체 미커밋·미푸시 | 3장 | 키 처리 후 커밋·푸시 |
| GIT-02 | 중간 | 루트 중복 4개, 빈 스크립트, 루트 `.py`, 카탈로그 2벌 | 2.3절, 3장 | 정리 방침 결정 |
| DATA-01 | 높음 | 군산 범위 누락(TourAPI 216, 무장애 46) | 4.2절 | 재추출·재정제·상세 재수집 |
| DATA-02 | 높음 | 코스 추천에 필요한 운영시간·체류시간 없음 | 4.5절 | 상세 정보 수집 계획 또는 V0 범위 제한 |
| DATA-03 | 중간 | K1~K5 정의 2벌(정규화 `K1_name…K5_category` vs 정제 `k1` 법정동…`k5` 분류) | 정규화·정제 헤더 | 단일 용어집과 변환 규칙 |
| DATA-04 | 중간 | 매칭 상태 이름 2벌 | 4.6절 | 어휘 통일 |
| DATA-05 | 중간 | `canonical_places.csv`의 REVIEW·AMBIGUOUS 병합 | 4.6절 | 병합 기준 수정 |
| DATA-06 | 낮음 | 후보 파일 `right_id` 소수점 188행 | 4.6절 | 생성 스크립트 수정 |
| DATA-07 | 중간 | `_available`·`pet_allowed=N`의 의미가 이름과 다름 | 4.7절 | 조건 상태 어휘 도입 |
| DATA-08 | 중간 | 141쌍 중 111쌍은 반려동물 정보 없는 연결 | 4.6절 | 보고 표현 정정 |
| DATA-09 | 낮음 | 주차장 원시 없음, 관리번호 중복 4개, 운영시각 전부 동일 | 4.3절, 4.5절 | 원천 확인 |
| DATA-10 | 중간 | 정제본에서 이미지 저작권 유형 누락 | 4.3절 | 정제 컬럼 추가 |
| DATA-11 | 낮음 | Foodservice 상세 주소 없음, 전화번호 전부 없음 | 4.3절 | 화면에서 숨김·안내 |
| DOC-01 | 높음 | `10_build_reports.py` 실패 | 4.9절 | 생성기 수정 |
| DOC-02 | 높음 | 제출 문서 md 14절과 html 18절 불일치 | 4.9절 | 재생성 |
| DOC-03 | 중간 | 6,231건 표기와 13절 "영향 없음" 결론 오류 | 8장 | 정정 |
| REP-01 | 중간 | 의존성 명세·README 없음 | 2.2절 | 작성 |
| REP-02 | 중간 | 컬럼 명세 검증이 git 제외 대용량 파일에 의존 | 4.9절 | 헤더 스냅샷 사용 또는 SKIP 처리 |
| TEST-01 | 중간 | 독립 테스트 스위트 없음, 범위 검증 항목 없음 | 4.8절 | 테스트 추가 |
| BLK-01~05 | — | BLOCKED 5건 | 4.8절 | 외부 자료 확보 |
| UNV-01 | — | 휴리스틱 51건의 실제 동일성 | 4.6절 | 사람 검토 |
| UNV-02 | — | TourAPI 좌표계 명세 원문 | 4.5절 | 명세 사본 보관 |

---

## 8. 과거 진행 보고와 다른 내용

| 과거 보고 | 출처 | 실제 | 증거 |
|---|---|---|---|
| 군산 TourAPI 115건, 무장애 26건, "군산 무장애 상세 100% 완료" | `12_notion_submission_summary.md` 1·13절, 커밋 `6dba768` | 주소·법정동 기준 군산은 TourAPI 330건, 무장애 72건. 무장애 상세는 27/72 | 4.2절 |
| "TourAPI area_code 전국 62.5% 결측 — 군산 서비스 영향 없음" | 같은 문서 13절 | 그 결측 때문에 군산 216건이 빠졌다 | 4.2절 |
| 군산 파생본이 이전 군산 수집과 일치(✅) | `docs/data_acquisition/04_gunsan_derivation_status.md` | 두 결과 모두 같은 구 지역코드 기준이라 완전성 검증이 아니다 | 4.2절 |
| 군산 서비스 대상 레코드 6,231건 | 같은 제출 문서 1절 | TourAPI·무장애·Pet이 같은 115곳을 세 번 센 합계다. 고유 장소 수가 아니다 | 4.6절 |
| 정확 ID 매칭 141쌍 | 제출 문서 12절 | ID 일치는 맞다. 다만 추가 정보가 붙는 연결은 30쌍이다 | 4.6절 |
| HIGH_CONFIDENCE 40건, 자동 승격 없음 | 조치 보고서 | 매핑 파일은 EXACT_MATCH 38 + HIGH_CONFIDENCE_MATCH 2로 표기. 통합 장소 파일은 REVIEW·AMBIGUOUS를 병합 | 4.6절 |
| `jdt-p4-clean` 4단계로 문서까지 갱신 | 스킬 정의, 조치 보고서 | 현재 3단계가 실패한다 | 4.9절 |
| 연결키 K1~K5 = 이름·주소·위도·경도·분류 | 정규화 파일 헤더, 초기 메타데이터 | P4 이후 문서는 K1 행정구역·K2 좌표·K3 주소·K4 시간·K5 분류. 두 정의가 공존한다 | 4.5절, 7장 |
| 검증 V16: 스크립트 42개 컴파일 | `logs/wk05_validation.csv` | 현재 44개. 로그가 문서 스크립트 추가 전 기록이다 | 4.9절 |
| 원격 `main`은 2026-10-06까지 | 요청서 | 2026-11-02에도 같다 | 3장 |

첫 감사(2026-10-13)의 오류 중 조치 보고서가 이미 정정한 항목(신규 contentid 위치, 법정동 계층 수, Foodservice 정제 건수 등)은 현재 파일과 일치함을 다시 확인했다.

---

## 9. 증거 파일

| 증거 | 경로 |
|---|---|
| 정제·검증 로그 | `logs/wk05_clean_log.csv`, `logs/wk05_validation.csv`, `logs/wk05_k_metrics.csv`, `logs/wk05_k1_summary.csv`, `logs/wk05_areacode_fail.csv`, `logs/wk05_input_sha256.csv` |
| 군산 필터 규칙 | `data/filtered/gunsan/filter_manifest.json`, `scripts/filter/filter_gunsan.py` |
| 범위 판정 원천 | `data/raw/tourapi/tourapi_all.json`, `data/raw/accessibility/accessibility_list.json`, `data/raw/accessibility/detail_cache.json` |
| Foodservice 관계 | `data/clean/foodservice.csv`, `data/clean/foodservice_routable.csv`, `data/review/foodservice_coord_hold.csv`, `data/review/foodservice_excluded.csv` |
| 매칭 | `docs/data_audit/place_match_candidates.csv`, `data/mapped/tourapi_foodservice_mapping.csv`, `data/mapped/canonical_places.csv`, `scripts/mapping/02_build_canonical_places.py` |
| 정보 없음 처리 | `data/clean/pet_tour.csv`, `data/clean/accessibility.csv`, `scripts/accessibility/02_normalize_accessibility.py` |
| 문서 불일치 | `docs/data_design/12_notion_submission_summary.md`, `docs/data_design/12_notion_submission_summary.html`, `scripts/clean/10_build_reports.py` |
| 이전 감사 | `docs/data_audit/p4_full_compliance_audit_2026-10-13.md`, `docs/data_audit/p4_remediation_report_2026-10-13.md` |

---

## 부록 A. 실행한 명령

```text
# Git (읽기 전용)
git status --porcelain=v1 -uall
git branch -a -vv ; git worktree list --porcelain ; git stash list
git log --all --graph --date=iso
git ls-remote --heads --tags origin
git ls-tree 7e60719 -- .env
git log --all --oneline -- .env

# 공개 여부 (HTTP 상태 코드만 확인, 본문 폐기)
GET https://api.github.com/repos/asinagi/JDT          -> 200
GET https://raw.githubusercontent.com/asinagi/JDT/main/.env -> 200

# 독립 재계산 (프로젝트 루트에서, 출력은 임시 폴더)
py -I -X utf8 a2_data_audit.py      D:/JDT <출력>/a2_data_audit.json
py -I -X utf8 a2b_scope_coverage.py D:/JDT <출력>/a2b_scope_coverage.json

# 격리 재실행 (.env와 git 제외 대용량 파일을 뺀 복사본, 일회용 git 저장소)
py -I -X utf8 scripts/clean/run_all.py
py -I -X utf8 scripts/clean/09_validate.py
py -I -X utf8 scripts/clean/10_build_reports.py
py -I -X utf8 scripts/clean/summary.py
py -I -X utf8 scripts/clean/11_clean_tourist_spots_sample.py
py -I -X utf8 scripts/docs/generate_column_dictionary.py
py -I -X utf8 scripts/docs/build_cleaning_results.py
```

## 부록 B. 독립 검사 코드

두 스크립트 모두 프로젝트 파일을 읽기만 하고, 결과를 인자로 받은 경로 하나에만 쓴다. 프로젝트 코드를 불러오지 않는다.

### B-1. 군산 범위 판정 (`a2b_scope_coverage.py`)

```python
"""Read-only check: how many Gunsan records does each nationwide list contain under three scope rules?
Rule A (current pipeline): areacode == 37 and sigungucode == 2 (legacy TourAPI area code)
Rule B: lDongRegnCd == 52 and lDongSignguCd == 130 (legal-dong code of Gunsan, 5213000000)
Rule C: addr1 contains '군산시'
Writes JSON to OUT only."""
import json
import os
import sys
from collections import Counter

ROOT, OUT = sys.argv[1], sys.argv[2]
os.chdir(ROOT)


def load_items(path):
    return json.load(open(path, encoding="utf-8-sig"))["items"]


def rule_a(i):
    return str(i.get("areacode")) == "37" and str(i.get("sigungucode")) == "2"


def rule_b(i):
    return str(i.get("lDongRegnCd")) == "52" and str(i.get("lDongSignguCd")) == "130"


def rule_c(i):
    return "군산시" in str(i.get("addr1", ""))


res = {}
for name, path in [("TourAPI", "data/raw/tourapi/tourapi_all.json"),
                   ("Accessibility", "data/raw/accessibility/accessibility_list.json")]:
    items = load_items(path)
    A = {str(i["contentid"]) for i in items if rule_a(i)}
    B = {str(i["contentid"]) for i in items if rule_b(i)}
    C = {str(i["contentid"]) for i in items if rule_c(i)}
    union_bc = B | C
    missing = [i for i in items if str(i["contentid"]) in (union_bc - A)]
    res[name] = {
        "nationwide_items": len(items),
        "areacode_empty": sum(1 for i in items if str(i.get("areacode", "")) in ("", "None")),
        "rule_A_legacy_area_code": len(A),
        "rule_B_legal_dong_52_130": len(B),
        "rule_C_addr_gunsan": len(C),
        "B_or_C": len(union_bc),
        "A_minus_(B_or_C)": sorted(A - union_bc),
        "(B_or_C)_minus_A": len(union_bc - A),
        "missing_by_contenttypeid": dict(Counter(str(i.get("contenttypeid")) for i in missing)),
        "missing_examples": [(str(i["contentid"]), i.get("title")) for i in missing[:12]],
    }

dc = json.load(open("data/raw/accessibility/detail_cache.json", encoding="utf-8-sig"))
acc_items = load_items("data/raw/accessibility/accessibility_list.json")
acc_gunsan = {str(i["contentid"]) for i in acc_items if rule_b(i) or rule_c(i)}
res["Accessibility"]["detail_cached_among_gunsan_B_or_C"] = sum(1 for c in acc_gunsan if c in dc)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in res.items():
    print(k, {kk: vv for kk, vv in v.items() if kk not in ("missing_examples",)})
```

### B-2. 데이터셋·연결키·매칭 재계산 (`a2_data_audit.py`)

```python
"""Independent read-only data audit for JDT.
Does not import project code. Reads project files, writes one JSON to OUT (scratchpad)."""
import json
import os
import re
import sys
from collections import Counter

import pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
os.chdir(ROOT)
R = {}


def rd(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def miss(df, cols):
    return {c: int((df[c].str.strip() == "").sum()) for c in cols if c in df.columns}


def dups(s):
    s = s[s.str.strip() != ""]
    return {"rows_in_dup_groups": int(s.duplicated(keep=False).sum()), "extra_dups": int(s.duplicated().sum())}


def coord_stats(df, lat, lng):
    la = pd.to_numeric(df[lat], errors="coerce")
    lo = pd.to_numeric(df[lng], errors="coerce")
    present = la.notna() & lo.notna()
    inr = present & la.between(33, 39) & lo.between(124, 132)
    nonnum = int(((df[lat].str.strip() != "") & la.isna()).sum() + ((df[lng].str.strip() != "") & lo.isna()).sum())
    out = {"present": int(present.sum()), "in_kr_range": int(inr.sum()), "non_numeric_cells": nonnum}
    if present.any():
        out.update(lat_min=round(float(la[present].min()), 5), lat_max=round(float(la[present].max()), 5),
                   lng_min=round(float(lo[present].min()), 5), lng_max=round(float(lo[present].max()), 5))
    return out


TEN = re.compile(r"^[0-9]{10}$")

# ---------------- Beopjeongdong (legal-dong code table)
bj_raw = rd("data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv")
bj = rd("data/normalized/beopjeongdong_normalized.csv")
bj_g = rd("data/filtered/gunsan/beopjeongdong_gunsan.csv")
codes = set(bj["beopjeong_code"])
gr = bj_raw[bj_raw["시군구명"] == "군산시"]


def level_of(r):
    if r["읍면동명"] == "":
        return "sigungu"
    if r["리명"] != "":
        return "ri"
    n = r["읍면동명"]
    if n.endswith("읍") or n.endswith("면"):
        return "eupmyeon"
    return "dong"


R["beopjeongdong"] = {
    "raw_rows": len(bj_raw), "raw_cols": list(bj_raw.columns),
    "raw_code_10digit": int(bj_raw["법정동코드"].str.match(TEN).sum()), "raw_code_dups": dups(bj_raw["법정동코드"]),
    "norm_rows": len(bj), "norm_code_unique": int(bj["beopjeong_code"].nunique()),
    "code_45xx_count": int(bj["beopjeong_code"].str.startswith("45").sum()),
    "gunsan_raw_rows": len(gr), "gunsan_filtered_rows": len(bj_g),
    "gunsan_level_from_raw": dict(Counter(level_of(r) for _, r in gr.iterrows())),
    "gunsan_sigungu_code": gr[gr["읍면동명"] == ""]["법정동코드"].tolist(),
    "gunsan_created_dates": dict(Counter(gr["생성일자"])),
    "code_status": dict(Counter(bj["code_status"])),
    "norm_levels_gunsan": dict(Counter(bj_g["level"])),
}

# ---------------- TourAPI
ta_all = json.load(open("data/raw/tourapi/tourapi_all.json", encoding="utf-8-sig"))
items = ta_all["items"]
cids = [str(i.get("contentid")) for i in items]
tn = rd("data/normalized/tourapi_normalized.csv")
tg_raw = json.load(open("data/raw/tourapi/tourapi_gunsan_all.json", encoding="utf-8-sig"))["items"]
tg = rd("data/filtered/gunsan/tourapi_gunsan.csv")
tc = rd("data/clean/tour_spots.csv")
gun_ids_raw = {str(i["contentid"]) for i in tg_raw}
R["tourapi"] = {
    "raw_nat_items": len(items), "raw_nat_totalCount": ta_all.get("totalCount"), "raw_nat_unique_contentid": len(set(cids)),
    "raw_nat_gunsan_37_2": sum(1 for i in items if str(i.get("areacode")) == "37" and str(i.get("sigungucode")) == "2"),
    "raw_nat_lDong_52_130": sum(1 for i in items if str(i.get("lDongRegnCd")) == "52" and str(i.get("lDongSignguCd")) == "130"),
    "norm_nat_rows": len(tn), "norm_nat_source_id_unique": int(tn["source_id"].nunique()),
    "norm_nat_gunsan_37_2": int(((tn["area_code"] == "37") & (tn["sigungu_code"] == "2")).sum()),
    "norm_nat_missing": miss(tn, ["name", "address", "latitude", "longitude", "contenttypeid", "created_time", "modified_time", "first_image"]),
    "norm_nat_coords": coord_stats(tn, "latitude", "longitude"),
    "gunsan_raw_items": len(tg_raw), "gunsan_raw_unique": len(gun_ids_raw), "gunsan_filtered_rows": len(tg), "clean_rows": len(tc),
    "clean_ids_eq_filtered": set(tc["content_id"]) == set(tg["source_id"]),
    "filtered_ids_eq_gunsan_raw": set(tg["source_id"]) == gun_ids_raw,
    "gunsan_raw_ids_subset_of_nat": gun_ids_raw <= set(cids),
    "clean_contenttypeid": dict(Counter(tc["contenttypeid"])),
    "clean_missing": miss(tc, ["name", "addr", "lat", "lng", "tel", "category", "first_image"]),
    "clean_coords": coord_stats(tc, "lat", "lng"),
    "k1_in_gunsan": dict(Counter(tc["k1_in_gunsan"])),
    "k1_not_in_gunsan_rows": tc[tc["k1_in_gunsan"] != "Y"][["content_id", "name", "addr"]].values.tolist(),
}

# ---------------- Accessibility
al = json.load(open("data/raw/accessibility/accessibility_list.json", encoding="utf-8-sig"))
an = rd("data/normalized/accessibility_normalized.csv")
ag = rd("data/filtered/gunsan/accessibility_gunsan.csv")
ac = rd("data/clean/accessibility.csv")
avail_cols = [c for c in ac.columns if c.endswith("_available")]
an_avail_cols = [c for c in an.columns if c.endswith("_available")]
R["accessibility"] = {
    "raw_list_items": len(al["items"]), "raw_list_unique": len({str(i.get("contentid")) for i in al["items"]}),
    "detail_files": len(os.listdir("data/raw/accessibility/details")) if os.path.isdir("data/raw/accessibility/details") else None,
    "norm_rows": len(an), "norm_unique": int(an["source_id"].nunique()),
    "norm_rows_with_any_detail_value": int((an[an_avail_cols] != "").any(axis=1).sum()),
    "gunsan_rows": len(ag), "clean_rows": len(ac),
    "clean_ids_subset_tourapi_gunsan": set(ac["content_id"]) <= set(tc["content_id"]),
    "detail_status": dict(Counter(ac["detail_status"])),
    "clean_available_value_dist": dict(Counter(v for c in avail_cols for v in ac[c])),
    "clean_n_available_cols": len(avail_cols),
    "clean_coords": coord_stats(ac, "lat", "lng"),
    "clean_missing": miss(ac, ["name", "addr", "lat", "lng", "tel"]),
}

# ---------------- Foodservice
fr = rd("data/raw/foodservice/foodservice_gunsan_raw.csv")
ff = rd("data/filtered/gunsan/foodservice_gunsan.csv")
fn = rd("data/normalized/foodservice_gunsan_normalized.csv")
fc = rd("data/clean/foodservice.csv")
frt = rd("data/clean/foodservice_routable.csv")
fx = rd("data/review/foodservice_excluded.csv")
fh = rd("data/review/foodservice_coord_hold.csv")
raw_ids, flt_ids = set(fr["BSN_LCNS_LEDG_NO"]), set(ff["source_id"])
only_raw, only_flt = sorted(raw_ids - flt_ids), sorted(flt_ids - raw_ids)


def short(r, cols):
    return {c: str(r[c])[:50] for c in cols}


R["foodservice"] = {
    "raw_gunsan_rows": len(fr), "raw_cols": list(fr.columns),
    "raw_pk_BSN_LCNS_LEDG_NO_unique": int(fr["BSN_LCNS_LEDG_NO"].nunique()), "raw_pk_dups": dups(fr["BSN_LCNS_LEDG_NO"]),
    "raw_LCNS_NO_unique": int(fr["LCNS_NO"].nunique()),
    "raw_closed_CLSBIZ_DT": int((fr["CLSBIZ_DT"].str.strip() != "").sum()),
    "raw_induty": dict(Counter(fr["INDUTY_NM"]).most_common(15)),
    "raw_missing": miss(fr, ["BSSH_NM", "LOCP_ADDR", "SITE_X", "SITE_Y", "TELNO", "PRMS_DT", "LAST_UPDT_DTM", "CRET_DTM", "PET_OUTIN_YN", "HG_LV"]),
    "raw_PET_OUTIN_YN": dict(Counter(fr["PET_OUTIN_YN"])),
    "raw_addr_distinct": int(fr["LOCP_ADDR"].nunique()), "raw_addr_top": dict(Counter(fr["LOCP_ADDR"]).most_common(3)),
    "raw_last_updt_top": dict(Counter(fr["LAST_UPDT_DTM"]).most_common(2)),
    "filtered_gunsan_rows": len(ff), "filtered_unique": int(ff["source_id"].nunique()),
    "n_only_raw": len(only_raw), "n_only_filtered": len(only_flt),
    "only_in_raw_gunsan": [short(fr[fr["BSN_LCNS_LEDG_NO"] == i].iloc[0], ["BSN_LCNS_LEDG_NO", "BSSH_NM", "INDUTY_NM", "LOCP_ADDR", "CLSBIZ_DT", "INSTT_NM"]) for i in only_raw][:10],
    "only_in_filtered": [short(ff[ff["source_id"] == i].iloc[0], ["source_id", "name", "address", "business_status"]) for i in only_flt][:10],
    "norm_gunsan_rows": len(fn), "norm_unique": int(fn["source_id"].nunique()),
    "norm_business_type": dict(Counter(fn["business_type"])), "norm_coords": coord_stats(fn, "latitude", "longitude"),
    "norm_pet_allowed": dict(Counter(fn["pet_allowed"])),
    "clean_rows": len(fc), "clean_unique": int(fc["content_id"].nunique()),
    "clean_ids_eq_norm": set(fc["content_id"]) == set(fn["source_id"]),
    "clean_routable": dict(Counter(fc["routable"])), "routable_rows": len(frt),
    "routable_ids_eq_clean_Y": set(frt["content_id"]) == set(fc[fc["routable"] == "Y"]["content_id"]),
    "hold_rows": len(fh), "hold_ids_in_clean": int(fh["BSN_LCNS_LEDG_NO"].isin(fc["content_id"]).sum()),
    "hold_ids_in_routable": int(fh["BSN_LCNS_LEDG_NO"].isin(frt["content_id"]).sum()),
    "hold_reason": dict(Counter(fh["hold_reason"])), "hold_kept_in_clean": dict(Counter(fh["kept_in_clean"])),
    "hold_category": dict(Counter(fc[fc["content_id"].isin(fh["BSN_LCNS_LEDG_NO"])]["normalized_business_type"])),
    "hold_clean_latlng_empty": int(((fc["content_id"].isin(fh["BSN_LCNS_LEDG_NO"])) & (fc["lat"] == "") & (fc["lng"] == "")).sum()),
    "clean_category": dict(Counter(fc["normalized_business_type"])), "clean_k5": dict(Counter(fc["k5_skos_concept_id"])),
    "routable_k5": dict(Counter(frt["k5_skos_concept_id"])), "clean_coords": coord_stats(fc, "lat", "lng"),
    "clean_missing": miss(fc, ["name", "addr", "lat", "lng", "tel", "hygiene_grade", "pet_allowed"]),
    "clean_pet_allowed": dict(Counter(fc["pet_allowed"])),
    "excluded_rows": len(fx), "excluded_cols": list(fx.columns),
    "excluded_plus_clean_eq_raw": len(fx) + len(fc) == len(fr),
    "excluded_ids_disjoint_clean": not (set(fx["BSN_LCNS_LEDG_NO"]) & set(fc["content_id"])) if "BSN_LCNS_LEDG_NO" in fx.columns else None,
}
rc = [c for c in fx.columns if any(t in c.lower() for t in ("reason", "scope", "exclu", "rule"))]
R["foodservice"]["excluded_reason_cols"] = {c: dict(Counter(fx[c]).most_common(6)) for c in rc}

# ---------------- Pet tour
pc = rd("data/clean/pet_tour.csv")
R["pet"] = {
    "clean_rows": len(pc), "pet_data_status": dict(Counter(pc["pet_data_status"])),
    "pet_allowed_by_status": {s: dict(Counter(pc[pc["pet_data_status"] == s]["pet_allowed"])) for s in sorted(set(pc["pet_data_status"]))},
    "acmpy_type_available": pc[pc["pet_data_status"] == "AVAILABLE"][["content_id", "name", "acmpy_type"]].values.tolist(),
    "ids_eq_tourapi_clean": set(pc["content_id"]) == set(tc["content_id"]),
    "k4_status": dict(Counter(pc["k4_status"])),
    "pet_data_note_top": Counter(pc["pet_data_note"]).most_common(2),
}

# ---------------- Parking
pn = rd("data/normalized/parking_gunsan_normalized.csv")
pk = rd("data/clean/parking.csv")
pnear = rd("data/mapped/parking_nearby_candidates.csv")
R["parking"] = {
    "raw_dir_entries": [f for f in os.listdir("data/raw") if "park" in f.lower()],
    "norm_rows": len(pn), "norm_parking_id_unique": int(pn["parking_id"].nunique()),
    "norm_source_id_dups": dups(pn["source_id"]),
    "norm_dup_source_ids": sorted(pn[pn["source_id"].duplicated(keep=False)]["source_id"].unique().tolist()),
    "norm_coords": coord_stats(pn, "latitude", "longitude"), "norm_source": dict(Counter(pn["source"])),
    "norm_ref_date": dict(Counter(pn["데이터기준일자"])), "norm_manager": dict(Counter(pn["관리기관명"])),
    "clean_rows": len(pk), "clean_disabled_parking": dict(Counter(pk["disabled_parking"])),
    "clean_fee_type": dict(Counter(pk["fee_type"])), "clean_parking_type": dict(Counter(pk["parking_type"])),
    "clean_crs_status": dict(Counter(pk["k2_crs_status"])), "clean_quality_flag_rows": int((pk["quality_flags"] != "").sum()),
    "clean_source_id_unique_flag": dict(Counter(pk["source_id_unique"])),
    "nearby_rows": len(pnear), "nearby_status": dict(Counter(pnear["relation_status"])),
    "nearby_max_dist": float(pd.to_numeric(pnear["distance_m"]).max()), "nearby_max_rank": int(pd.to_numeric(pnear["rank"]).max()),
    "nearby_place_dataset": dict(Counter(pnear["place_dataset"])),
}

# ---------------- Regional tourist spots (500)
ts = rd("data/normalized/tourist_spots_all_normalized.csv")
tsd = rd("data/review/tourist_spots_all_dedup.csv")
tss = rd("data/clean/tourist_spots_all_sample.csv")
nat_ids = set(tn["source_id"])
R["tourist_spots_all"] = {
    "raw_file_exists": os.path.exists("data/raw/tourist_spots_all_raw.csv"),
    "norm_rows": len(ts), "norm_unique_contentid": int(ts["contentid"].nunique()),
    "in_tourapi_nat": int(ts["contentid"].isin(nat_ids).sum()),
    "not_in_tourapi_nat": ts[~ts["contentid"].isin(nat_ids)][["contentid", "title", "addr1"]].values.tolist(),
    "gunsan_37_2": ts[(ts["areacode"] == "37") & (ts["sigungucode"] == "2")][["contentid", "title"]].values.tolist(),
    "areacode_top": dict(Counter(ts["areacode"]).most_common(6)),
    "K5_category_top": dict(Counter(ts["K5_category"]).most_common(5)),
    "dedup_decision": dict(Counter(tsd["decision"])),
    "sample_rows": len(tss),
    "sample_registration": dict(Counter(tss["registration_decision"])) if "registration_decision" in tss.columns else None,
}

# ---------------- K1~K5 recomputed from the clean place files
skos = rd("data/metadata/k5_category_skos_map.csv")
concepts = set(skos["skos_concept_id"])
K = {}
for name, df in [("TourAPI", tc), ("Accessibility", ac), ("Foodservice", fc), ("PetTour", pc), ("Parking", pk)]:
    det = df[df["k1_beopjeong_code"] != ""]
    k = {
        "n": len(df), "K1_level": dict(Counter(df["k1_code_level"])),
        "K1_area_code_present": int((df["area_code"] != "").sum()), "K1_area_code_in_table": int(df["area_code"].isin(codes).sum()),
        "K1_detail_code_present": len(det), "K1_detail_code_in_table": int(det["k1_beopjeong_code"].isin(codes).sum()),
        "K1_detail_only_dong_ri": bool(set(det["k1_code_level"]) <= {"dong", "ri"}),
        "K1_area_eq_5213000000": int((df["area_code"] == "5213000000").sum()),
        "K1_match_status": dict(Counter(df["k1_match_status"])),
        "K2": coord_stats(df, "lat", "lng"), "K2_crs_status": dict(Counter(df["k2_crs_status"])), "K2_routable": dict(Counter(df["routable"])),
        "K3_addr_present": int((df["addr"] != "").sum()), "K3_addr_type": dict(Counter(df["k3_addr_type"])),
        "K3_official_validation": dict(Counter(df["k3_official_validation"])),
        "K5_concepts": dict(Counter(df["k5_skos_concept_id"])), "K5_in_map": int(df["k5_skos_concept_id"].isin(concepts).sum()),
        "K5_unmapped_or_other": int(df["k5_skos_concept_id"].isin(["JDT:unmapped", "JDT:other"]).sum()),
        "K4_status": {c: dict(Counter(df[c])) for c in df.columns if c.startswith("k4_") and c.endswith("_status")},
    }
    K[name] = k
if "k4_last_updated_bulk" in fc.columns:
    K["Foodservice"]["K4_last_updated_bulk"] = dict(Counter(fc["k4_last_updated_bulk"]))
R["K"] = K
R["skos_map"] = {"rows": len(skos), "concepts": len(concepts), "source_vocab": dict(Counter(skos["source_vocab"])),
                 "confidence": dict(Counter(skos["mapping_confidence"])), "http_uri_concepts": int(skos["skos_concept_id"].str.contains("http").sum()),
                 "concept_prefixes": dict(Counter(c.split(":")[0] for c in concepts))}

# ---------------- Matching / entity resolution
pm = rd("docs/data_audit/place_match_candidates.csv")
tfm = rd("data/mapped/tourapi_foodservice_mapping.csv")
cp = rd("data/mapped/canonical_places.csv")
rk = rd("data/review/place_match_k1_recheck.csv")
conf = pm[pm["status"] == "CONFIRMED"]
pet_av = set(pc[pc["pet_data_status"] == "AVAILABLE"]["content_id"])
pm_pet = conf[conf["right_dataset"].str.lower().str.contains("pet")]
nc = pm[pm["status"] != "CONFIRMED"]
strip0 = lambda s: s.str.replace(r"[.]0$", "", regex=True)
R["matching"] = {
    "pm_rows": len(pm), "pm_cols": list(pm.columns), "pm_status": dict(Counter(pm["status"])),
    "pm_pairs": {f"{a}->{b}": n for (a, b), n in Counter(zip(pm["left_dataset"], pm["right_dataset"])).items()},
    "pm_method_by_status": {s: dict(Counter(pm[pm["status"] == s]["match_method"])) for s in sorted(set(pm["status"]))},
    "pm_confirmed_by_right": dict(Counter(conf["right_dataset"])),
    "pm_pet_confirmed_total": len(pm_pet),
    "pm_pet_confirmed_with_pet_data_AVAILABLE": int(strip0(pm_pet["right_id"]).isin(pet_av).sum()),
    "pm_right_id_float_like": int(pm["right_id"].str.match(r"^[0-9]+[.]0$").sum()),
    "pm_left_id_float_like": int(pm["left_id"].str.match(r"^[0-9]+[.]0$").sum()),
    "pm_unique_left_in_confirmed": int(conf["left_id"].nunique()),
    "pm_nonconfirmed": len(nc),
    "pm_nonconfirmed_left_eq_tfm_tourapi": set(strip0(nc["left_id"])) == set(tfm["tourapi_source_id"]),
    "tfm_rows": len(tfm), "tfm_status": dict(Counter(tfm["match_status"])), "tfm_unique_tourapi": int(tfm["tourapi_source_id"].nunique()),
    "tfm_foodservice_id_present": int((tfm["foodservice_source_id"] != "").sum()),
    "tfm_distance_le_30": int((pd.to_numeric(tfm["distance_m"], errors="coerce") <= 30).sum()),
    "tfm_distance_max": float(pd.to_numeric(tfm["distance_m"], errors="coerce").max()),
    "tfm_foodservice_ids_in_clean": int(tfm["foodservice_source_id"][tfm["foodservice_source_id"] != ""].isin(fc["content_id"]).sum()),
    "tfm_tourapi_ids_in_clean": int(tfm["tourapi_source_id"].isin(tc["content_id"]).sum()),
    "tourapi_clean_food_ct39": int((tc["contenttypeid"] == "39").sum()),
    "cp_rows": len(cp), "cp_status": dict(Counter(cp["match_status"])), "cp_source_count": dict(Counter(cp["source_count"])),
    "rk_rows": len(rk), "rk_status_changed": dict(Counter(rk["status_changed"])), "rk_k1_agreement": dict(Counter(rk["k1_agreement"])),
}

json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("OK", len(json.dumps(R, default=str)))
```
