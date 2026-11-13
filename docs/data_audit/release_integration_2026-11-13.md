# JDT main 통합 및 UI 재현성 검증 (2026-11-13)

이 문서는 최초 로컬 통합·신규 클론 검증 결과를 보존한 기록이다. 당시에는 원격 main의 `.env`에 실제 `TOUR_API_KEY` 값이 있어 푸시·PR·병합을 보류했다. 키 값은 이 보고서와 검증 로그에 기록하지 않았다.

**2026-11-13 추가 결정:** 사용자가 기존 키는 일단 유지하고 나중에 교체하며, 비공개 저장소의 main에 즉시 병합하라고 명시적으로 요청했다. GitHub API로 저장소가 비공개이며 현재 정식 이름은 `asinagi/GDT`임을 확인했다(기존 JDT 주소는 같은 저장소로 연결). 아래 BLOCKED와 main 작업 전후 SHA는 이 추가 요청 전의 로컬 검증 시점 기록이다. 현재 통합은 `.env`가 없는 추적 트리를 검증한 뒤 PR을 통해 진행하며 기존 키·Git 이력을 변경하지 않는다. 최신 실행 절차는 README 9장을 따른다.

## Git 감사와 통합

| 대상 | 확인한 SHA / 결과 |
|---|---|
| 원격 main, 작업 전 | `30edcfef056b5d5da566a5a18a3baa11ecdad781` |
| 원격 main, 최초 로컬 검증 직후 | 동일 SHA, 당시 원격 변경 없음 |
| 로컬 ui-v0 최신 | `fb769a35e2689e173747d832667de1301e9fd17e` |
| 팀원 데이터 브랜치 최신 | `2915390111175ab551b21fe244948d019dc7a3cf` |
| 기존 로컬 integration/gdt-release | `3d57095eb106178aa59d6fa01362eb8f60446019` |
| 이번 기능 수정 | `edf0c0b0553fdc9717daef518ef9827d5583a2ff` |
| 로컬 main | `b6d31d9`, 원격과 분기된 기존 상태를 보존 |

`git status`, `git branch -avv`, `git fetch origin`, `git log --all --graph`로 확인했다. 원격 ui-v0 브랜치는 없으며 로컬 ui-v0가 위 SHA다. 이미 별도 작업 트리 `D:/JDT-integration`에 같은 이름의 통합 브랜치가 있어 새로 덮어쓰지 않고 기존 작업을 이어받았다. `D:/JDT/audit/release-2026-11-13/integration`에 독립 복제본을 만들어 수정·시험했다. 원래 `D:/JDT`의 ui-v0 체크아웃, 수정 중인 UI 설계 초안, 미추적 audit·발표 자료·CSV·메타데이터는 건드리지 않았다.

이미 포함되어 있던 통합 커밋:

| 커밋 | 포함 내용 |
|---|---|
| `dc4c961` | ui-v0(`fb769a3`)에 origin/main(`30edcfe`) 병합. `580c55e`의 무장애 원본과 `30edcfe`의 popup.html 보존 |
| `73d9b15` | 팀원 브랜치 `haechan무장애-데이터(군산만)`의 `2915390` 병합. JSON·CSV 2개 보존 |
| `7e7acbb` | 무장애 음식점 데이터 품질·중복·출처 검토 노트 |
| `e0f5060` | UI 입력으로 쓰는 검사 로그의 바이트를 CRLF 변환에서 보호 |
| `bc96cca` | npm dev/build/test 전에 화면 데이터 자동 준비 |
| `217be82` | 브라우저 버전 불일치 시험의 비동기 route 정리 |
| `3d57095` | 새 클론용 README 안내 |

두 병합은 이미 완료되어 있었다. 부모 커밋으로 `git merge-tree --write-tree`를 재계산한 결과 충돌 없이 기존 병합 커밋의 트리와 일치했다. main과 팀원 데이터 브랜치 모두 통합 HEAD의 조상임을 확인했다. 이력 재작성, 강제 푸시, 브랜치 삭제, `git reset --hard`는 하지 않았다.

## UI 실행 복구와 이번 수정

- React·TypeScript 소스, index.html, Vite·TypeScript·Vitest·Playwright 설정, package.json·package-lock.json이 모두 추적된다. `npm ci --ignore-scripts`가 두 독립 클론에서 성공했다. 패키지 버전은 바꾸지 않았다.
- `web/scripts/ui-data.mjs`가 Python을 찾아 공식 계약과 커밋된 입력으로 화면 JSON을 만든다. Python 표준 라이브러리만 쓰므로 UI 실행에는 pip·API 키·`.env`가 필요 없다.
- `web/scripts/ui-data-integrity.mjs`를 추가했다. meta.json의 파일 수와 output_digest를 이용해 모든 상세·데이터 JSON을 검사한다. 일부 파일 누락·내용 변경·잘못된 메타데이터를 감지하면 다시 생성한다. 생성 시각 등이 있는 build.json은 내용 해시에서 제외한다.
- `npm run e2e`가 최신 데이터를 포함해 먼저 빌드한다. 기존 포트의 다른 서버를 재사용하지 않아 시험 대상이 분명하다.
- TourAPI 수집·정규화 스크립트 4개의 `D:\JDT` 경로를 `Path(__file__).resolve().parents[2]` 기준으로 바꿨다. 오류 안내 2곳의 개인 경로도 제거했다. 이들 수집기는 컴파일·경로 정적 검사만 수행했으며 노출 키로 API를 호출하지 않았다.
- 보안 검사에 `--tree REF`와 `--history`를 추가했다. 현재 추적 트리와 과거 이력을 구별해 검사할 수 있다. 기존 커밋·푸시 훅은 유지했다.

화면 JSON 경로는 `data/export/ui/v0/{full,sample}/`이다. Vite의 publicDir가 `data/export/`를 읽어 개발 서버에서 `/ui/v0/`로 제공하고, 빌드 때 `web/dist/ui/v0/`로 복사한다. 현재 클라이언트는 이 정적 JSON을 읽으며 별도 백엔드 API 서버가 필요 없다. 지도·사진은 외부 인터넷 연결을 사용한다.

full은 6,481곳(관광정보 330, 식품접객업 5,975, 주차장 176), sample은 16곳이다. 결정론 비교 대상은 6,553개 파일이고, 실행 정보 build.json 2개를 포함하면 JSON 6,555개다. 생성물은 약 65MB이며 Git 제외를 유지했다. 사진은 기존 생성기의 https·공공누리 Type1/Type3 확인 규칙을 유지한다. 대용량 전국 원천, 개인 파일, `.env`, node_modules, 빌드·생성물은 추가하지 않았다.

## 팀원 데이터·팝업 보존

| 파일 | 크기 | 확인 |
|---|---:|---|
| `data/무장애데이터` | 97,829 B | main에 있던 JSON 배열 243건 |
| `data/disabled_restaurant.json` | 97,828 B | 같은 배열, 끝 줄바꿈만 다름 |
| `data/disabled_restaurant_gunsan.csv` | 38,885 B | 243행·11열, JSON과 행 순서·모든 값 일치 |
| `popup.html` | 5,757 B | origin/main의 Git blob과 동일 |

원격 각 원본과 네 파일의 Git blob SHA가 모두 같다. 데이터는 전부 군산 주소이고 faclInfId 243개가 고유하다. wfcltId 중복 7쌍, 0·0 좌표 56건, 군산 범위 밖 좌표 3건이 있다. 자세한 검토는 `data/metadata/disabled_restaurant_gunsan_notes.md`에 있다.

출처·라이선스와 기존 음식점의 동일성 매칭 근거가 확인되지 않아 공식 계약과 화면 데이터에는 아직 편입하지 않았다. 저장소에서 원본을 보존하는 통합과 공식 장소 데이터로 편입하는 작업을 구분해야 한다. 이 단계에서 이름만으로 병합하거나 좌표를 보정하지 않았다.

팝업은 브라우저로 직접 열어 두 축제 카드, 선택 시 안내창, 닫기, 오늘 하루 숨기기와 재로드 후 유지까지 확인했다. React 앱과 별개인 시안이며 코스 추천 알고리즘 연결은 원래 TODO 상태다.

## 검증 결과

환경: Windows, Python 3.12, Node 26.13.0, npm 11.20.0, 시스템 Microsoft Edge. 두 번째 복제본 `D:/JDT/audit/release-2026-11-13/fresh-clone`은 수정 커밋 edf0c0b에서 `--no-hardlinks`, `core.autocrlf=true`로 만들었다. 기존 node_modules·화면 JSON·`.env`를 복사하지 않았다.

| 검사 | 결과 | 근거 |
|---|---|---|
| npm 고정 의존성 설치 | PASS | 두 클론 모두 82개 설치, npm 보고 취약점 0 |
| 신규 Python 가상환경 | PASS | requirements.txt 고정 의존성 설치 성공 |
| 프런트엔드 단위 시험 | PASS 26/26 | 두 클론에서 재확인 |
| JSON 무결성 회귀 | PASS | 누락·변조·추가 파일, 깨진 meta, build 누락 검출 |
| 실제 상세 파일 누락 후 복구 | PASS | data:check 종료코드 1, 자동 재생성 후 0, 기존 output_digest와 같음 |
| TypeScript·Vite 빌드 | PASS | 두 클론 모두 성공, 정적 JSON 포함 |
| Edge 브라우저 시험 | PASS 63/63 | 필터·키보드 검색·지도·상세·오류 상태·반응형 |
| 실제 개발 서버 | PASS | 두 클론의 5173·5174 포트에서 홈·전체 목록·검색·지도·상세·데이터·가이드 표시 |
| 개발 서버 오류 점검 | PASS | 클론별 JSON 응답 15건, 로컬 요청 실패·pageerror·콘솔 오류 각 0 |
| UI 의미 검사 | PASS 20/20 | 판정 195,631건 계약 대조, 미확인→MET 승격 0, 사진 이용 조건 검사 |
| UI 결정론 | PASS | 두 번 더 생성한 6,553개 파일이 기존 결과와 동일. CRLF 클론도 같은 digest |
| P4 정제·기존 회귀 | PASS 20 / BLOCKED 5 | 입력 18개 해시 불변, 정제·관계 산출물 재실행 동일, 기존 검증기 성공 |
| 계약 정의 검사 | PASS 16/16 | check_contract.py |
| 계약 재생성·산출물 검사 | PASS 18/18 | materialize_contract.py, check_materialization.py |
| 공식 데이터 로더 | PASS | 계약 버전·해시·참조 검사 |
| XML 생성·변환·검사 | PASS 20/20 | DTD·XSD·의미 검사 포함 |
| JSON-LD 생성·검사 | PASS 23/23 | RDF 438,477트리플 해석 포함 |
| 공식 데이터 산출물 변경 | PASS | P4·계약·XML·JSON-LD 재생성 후 data/의 Git 변경 없음 |
| 팀원 기여 보존 | PASS | 네 파일 blob 동일, 팝업 브라우저 동작 확인 |
| 개인 절대경로 의존 | PASS(이번 범위) | UI·정제는 다른 폴더에서 실행, TourAPI 4개 경로 수정·컴파일 확인 |
| 현재 통합 추적 트리·스테이징 보안 | PASS | 금지 파일·키 패턴 및 확인한 노출 키 값의 신규 포함 없음 |
| 원격 main·과거 이력 보안 | FAIL | .env 경로와 실제 TOUR_API_KEY 값 노출 |
| 원격 푸시·PR·main 병합 | BLOCKED | 기존 키 폐기·재발급 완료 확인 필요 |

계약 산출물 검사 첫 실행은 M12에서 실패했다. 바로 앞의 P4 재실행이 갱신한 실행 시각·검증 근거 로그 3개를 Git 변경으로 판단했기 때문이다. 입력 해시와 정제 데이터에는 차이가 없었다. 시험 로그를 별도 보관하고 이 독립 복제본의 기준 로그를 복원한 뒤 재실행하여 18개 모두 PASS를 확인했다. 검사 기준을 완화하지 않았다. 이후 검사 로그는 .env 보유 여부·성능 측정값 등 환경별 차이가 있어 원본과 별도 보관하고 Git에 추가하지 않았다.

P4의 기존 BLOCKED 5개: 현존·폐지 법정동코드 구분(V03), 식품접객업 CRS(B01), 주차장 CRS(B02), 공식 주소 검증(B03), 도로명 주소의 상세 법정동 확정(B04). 전국 원천과 무장애 상세 원문 일부는 Git 제외 상태이므로 신규 API 수집·전국 재정규화까지 검증한 것은 아니다.

## 팀원 실행 절차

아래 GitHub clone 절차는 통합 PR이 main에 병합된 다음 사용한다. 원격 저장소 이름과 로컬 폴더 이름을 명시해 README와 동일한 경로에서 실행한다.

```powershell
git clone https://github.com/asinagi/GDT.git JDT
cd JDT
git config core.hooksPath .githooks
cd web
npm.cmd ci --ignore-scripts
npm.cmd run dev
```

Node 24 LTS(또는 package.json의 engines 범위), Python 3.10 이상·권장 3.12와 py 런처를 준비한다. 브라우저에서 `http://localhost:5173/`을 연다. Python을 자동으로 못 찾으면 `$env:JDT_PYTHON = '설치한 python.exe의 경로'`를 지정한다. 빌드는 `npm.cmd run build`, 빌드 확인은 `npm.cmd run preview`, 시험은 `npm.cmd test`, `npm.cmd run test:scripts`, `npm.cmd run e2e`다.

현재 PC에서 검증한 신규 클론은 다음 명령으로 실행한다.

```powershell
cd D:\JDT\audit\release-2026-11-13\fresh-clone\web
npm.cmd run dev -- --port 5174
```

## 키 교체 후속 작업과 통합 절차

기존 키 폐기·재발급은 사용자가 추후 진행하기로 했다. 이번 요청에 따라 기존 키를 유지하며, 새 비밀값을 Git에 넣지 않는다. 파일 삭제·.gitignore만으로 과거 커밋의 노출은 해결되지 않으며 Git 이력은 재작성하지 않는다.

사용자의 명시적 통합 요청에 따라 최신 origin/main 재조회 → 추적 트리·푸시 대상 커밋 재점검 → 통합 브랜치 일반 푸시 → main 대상 PR 생성 → 변경 파일·검증 결과·병합 가능 상태 확인 → PR 병합 → 원격 main 신규 클론 재검증 순서로 진행한다. 최종 SHA는 병합 PR과 GitHub main에서 확인한다. 실행 증거와 결과는 로컬 audit/release-2026-11-13/에 추가 보관한다.

검증 로그·Git 그래프·파일 목록·데이터 비교 JSON·브라우저 캡처는 현재 PC의 `D:/JDT/audit/release-2026-11-13/`에 별도 보관했다. 비밀값은 기록하지 않았다.
