# S3-A 완료 보고서 — XML 구조화와 DTD·XSD 검증

**프로젝트**: JDT — 군산시 공공데이터 기반 조건형 당일치기 여행 코스 추천  
**작성일**: 2026-11-04  
**작업 브랜치**: `s3a-xml-structure` (출발점 `s2b2-legacy-migration` `6648cdb`)  
**범위**: 공식 데이터 계약(v1.0.1)의 XML 직렬화, DTD·XSD 검증, XML → CSV·HTML 변환, 정상·오류 사례 시험, 선행 결함 2건 수정. JSON-LD·RDF·SPARQL·UI·추천·외부 API 호출·신규 매칭·승인 없는 병합은 하지 않았다.  
**설계 문서**: [구조 검증](../structure_validation.md)

---

## 1. 결론

- 공식 계약 `data/contract/`를 `contract_data.py` 로더로만 읽어 XML 2개를 만들었다. 전체 XML은 장소 6,481곳 전부를, 표본 XML은 학습·발표용 16곳을 담는다.
- DTD와 XSD를 각각 구현했다. 두 XML 모두 DTD 오류 0, XSD 오류 0, Python 의미 검사 문제 0이다.
- 전체 XML을 되읽으면 원천 레코드·장소·연결·관측·판정 195,631건·공간 관계·평가·후보가 공식 계약 표와 모든 값이 같다.
- 일부러 망가뜨린 XML 26가지를 세 층에 넣었다. 모든 사례가 설계대로 막혔다. DTD와 XSD가 함께 막은 것 7건, XSD만 막은 것 10건, 의미 검사만 막은 것 9건이다.
- XML에서 만든 `places.csv`·`place_source_links.csv`는 계약 파일과 바이트 단위로 같다. 정적 HTML은 장소 6,481행을 XML과 같은 순서·이름·원천 수로 보인다.
- 외부 엔터티, 엔터티 폭탄, 네트워크 DTD·매개변수 엔터티를 모두 거부했다. 로컬 시험 서버 접속은 0회였고, 보호를 끈 대조군은 접속했다.
- 선행 결함 2건(무장애 좌표 검사의 경도 누락, 컬럼 명세의 군산 무장애 26건 표기)을 원인 확인 후 최소 수정했다.
- 검사 X01~X20 PASS 20. 계약 검사 PASS 16, 산출물 검사 PASS 18, P4 PASS 20·BLOCKED 5(같은 5건)로 회귀가 없다. 새 클론에서도 같다.
- S3-B를 시작할 수 있다(10장). 원격 푸시는 보류한다(11장).

---

## 2. XML 설계 요약

| 항목 | 결정 | 이유 |
|---|---|---|
| 네임스페이스 | 기본 네임스페이스 `urn:jdt:place-data:1.0`, 요소 접두어 없음, 속성은 네임스페이스 없음 | 같은 인스턴스를 DTD·XSD 양쪽으로 검증. URN이라 내려받을 주소로 오해되지 않음. 끝의 1.0은 스키마 판 |
| 개체 | `sourceRecord`, `place`, `sourceLink`, `assertion`, `observation`, `spatialRelation`, `matchEvaluation`, `matchCandidate` | 공식 계약 표 하나에 요소 하나. 원천 레코드와 장소를 다른 요소로 둔다 |
| 식별자 | 계약 값 그대로(`P-tourapi-2605528`, `tourapi:2605528`, 16진수 16자리) | 계약·향후 RDF와 같은 키 |
| 1:N | 장소 안에 연결·판정·관측을 중첩, 공간 관계·후보는 최상위 목록에서 참조 | 관계와 후보는 어느 한 장소에 속하지 않는다. 후보는 장소를 합치지 않는다 |
| 요소와 속성 | 이름·주소·원문·설명은 요소 내용, 식별자·코드·열거형·수치는 속성 | 사람이 읽는 값과 기계가 검사하는 값을 나눈다 |
| 되풀이 줄이기 | 관측 없는 판정은 조건 목록의 기본 판정, 공간 관계 공통 값은 상위 요소, 데이터셋·정제 파일은 원천 목록 | 약 30MB 절약(43MB → 12.8MB). 되읽으면 정확히 되살아난다 |

자세한 설계는 [구조 검증](../structure_validation.md) 2장에 있다.

---

## 3. 산출물과 크기

| 파일 | 바이트 | 내용 |
|---|---|---|
| `data/xml/jdt_places_full.xml` | 12,843,264 | 전체 XML, 요소 109,978개, 150,832줄 |
| `data/xml/jdt_places_sample.xml` | 101,592 | 표본 XML |
| `data/xml/schema/jdt_places.dtd` | 10,606 | DTD |
| `data/xml/schema/jdt_places.xsd` | 30,920 | XSD |
| `data/xml/manifest.json` | 1,176 | 입력 계약 매니페스트 해시, 스키마·출력 해시 |
| `data/xml/export/places.csv` | 1,695,224 | 장소 목록(계약 파일과 같은 바이트) |
| `data/xml/export/place_source_links.csv` | 695,845 | 장소–원천 연결(계약 파일과 같은 바이트) |
| `data/xml/export/places.html` | 6,665,010 | 전체 장소 검색·상세 화면 |
| `data/xml/export/places_sample.html` | 38,905 | 표본 화면 |

| 처리 | 최대 작업 메모리 | 시간 |
|---|---|---|
| 전체 XML 직렬화(계약 표 적재 포함, 스트리밍 쓰기) | 약 222MB | 1.5초 |
| 전체 XML 파싱 + DTD + XSD 검증 | 약 181MB | 0.7초 |

---

## 4. 데이터 건수

| 개체 | 전체 XML | 공식 계약 | 표본 XML |
|---|---|---|---|
| 장소 `place` | 6,481 | 6,481 | 16 |
| 원천 레코드 `sourceRecord` | 6,667 + 범위 밖 2 | 6,667 + 범위 밖 2 | 27 + 범위 밖 2 |
| 장소–원천 연결 `sourceLink` | 6,667 | 6,667 | 27 |
| 관측 `observation` | 14,578 | 14,578 | 166 |
| 판정 `assertion`(관측이 있는 것) | 14,578 | — | 166 |
| 판정(기본 판정 펼침) | 195,631 | 195,631 | 406 |
| 공간 관계 `spatialRelation` | 8,499 | 8,499 | 3 |
| 매칭 평가 `matchEvaluation` | 125 | 125 | 3 |
| 동일성 후보 `matchCandidate` | 47(모두 UNDECIDED) | 47 | 2 |
| 조건 `condition` | 31 | 31 | 31 |

- 장소 유형: 관광지 330, 음식점 5,975, 주차장 176. 좌표 없는 9곳은 `location`이 없고, 법정동 코드가 없는 1곳은 `region`이 없다.
- 판정 상태(펼침 후): NOT_COLLECTED 182,313, NO_INFORMATION 8,702, INDETERMINATE 4,612, MET 4. 미확인 조건을 충족으로 올린 판정은 0이다.

---

## 5. 정상·오류 사례 시험

| 검사 | 내용 | 결과 |
|---|---|---|
| X01 | XML 처리 환경(lxml 6.1.3, libxml2 2.11.9), 스키마 로드 | PASS |
| X02 | 파싱, 모든 요소가 네임스페이스 안, schemaLocation·DOCTYPE·UTF-8 | PASS |
| X03 | 정상 XML 2개의 DTD·XSD·의미 검사 오류 0 | PASS |
| X04 | 망가뜨린 XML 26가지가 기대한 층에서 막힘 | PASS |
| X05 | 위도·경도 범위 밖, 상태 열거형 위반 차단 | PASS |
| X06 | XSD 열거형 20종·DTD 열거 속성 9종이 계약 정의와 같음 | PASS |
| X07 | 전체 장소 6,481곳 집합 일치, 원천·연결 값 일치 | PASS |
| X08 | 판정 195,631건·관측 14,578건 값 일치, 승격 0 | PASS |
| X09 | 공간 관계·평가·후보 값 일치, 무단 확정 0, 병합 시도 차단 | PASS |
| X10 | 표본 선정 이유와 닫힘 | PASS |
| X11 | XML → CSV(계약과 바이트 같음)·HTML 정합성 | PASS |
| X12 | 한글·스크립트 태그·&·따옴표·빈 값의 XML·HTML 이스케이프 왕복 | PASS |
| X13 | 반복 실행·입력 순서 섞기 후 바이트 동일 | PASS |
| X14 | 외부 엔터티·엔터티 폭탄·네트워크 참조 차단 | PASS |
| X15 | 공식 계약 데이터 변경 0 | PASS |
| X16 | 계약 검사 PASS 16, 산출물 검사 PASS 18 | PASS |
| X17 | 신규 비밀정보 노출 0 | PASS |
| X18 | 선행 결함 1 시험(6가지 좌표) | PASS |
| X19 | 선행 결함 2 시험(군산 건수) | PASS |
| X20 | 크기·시간·메모리 | PASS |

오류 사례 26가지(`logs/s3a_xml/negative_cases.csv`):

| 층 | 사례 | 의미 |
|---|---|---|
| DTD·XSD 둘 다 차단 | 필수 속성 누락, 요소 순서, 선언되지 않은 요소, 상태 열거형, 장소 ID 중복, 없는 레코드 참조, 필수 요소 누락 | 구조·열거형·ID |
| XSD만 차단 | 위도 40.5, 경도 140.5, 날짜 2026-13-45, ID 패턴, 16진수 관계 ID 중복, 없는 평가 이력 참조, 거리 350m, 순위 4, 검토 시각 "어제", 같은 조건 두 번 | DTD로는 범위·날짜·패턴·16진수 키를 표현할 수 없다 |
| 의미 검사만 차단 | 건수 불일치, 주차장이 아닌 관계 대상, 장소 유형·기준 레코드 불일치, 승인 없는 SAME, 좌표계 미확인 근접 주차 MET, 무장애 MET, 범위 밖 레코드 연결, 계약과 다른 값, 필수 관측 판정 삭제 | XSD 1.0으로는 의미 규칙과 계약 대조를 표현할 수 없다 |

---

## 6. DTD·XSD 검증 범위와 한계

| | DTD | XSD |
|---|---|---|
| 검증함 | 요소 구조·순서·반복, 필수 속성, 열거형 속성, 장소·원천 레코드 ID 고유성, IDREF 대상 존재 | DTD가 하는 것 전부와 식별자 패턴, 위도 33~39·경도 124~132, 거리 0~300, 순위 1~3, 날짜·검토 시각, key·keyref, 장소마다 조건 하나 |
| 못 함 | 수치 범위, 날짜, 패턴, 16진수 ID(숫자로 시작할 수 있어 ID 형 불가), 참조 대상의 종류 | 참조 대상의 종류, 판정과 관측의 규칙 일치, 승격 금지, 승인 근거, 건수, 공식 계약과의 값 대조 |
| 보완 | XSD | `jdt_xml.semantic_problems`(Python) |

- DTD는 네임스페이스를 모르므로 `xmlns`를 `#FIXED`로 선언하고, 요소에 접두어를 쓰지 않게 설계했다.
- libxml2는 XSD 1.1(assert 등)을 지원하지 않는다. 그래서 의미 규칙은 Python 검사로 둔다.

---

## 7. 공식 데이터 계약과의 대응

| XML | 계약 표·정의 | 되읽기 규칙 |
|---|---|---|
| `sources/source` | `jdt_contract.SOURCES`, `ATTRIBUTE_SOURCES` | 데이터셋 ID·정제 파일을 원천 레코드에 채운다 |
| `sourceRecord` | `source_records.csv`, `source_records_out_of_scope.csv` | `naturalId`·`cleanRowId`가 없으면 `sourceId` |
| `place` | `places.csv` | `location` 유무로 `routable`, 연결 수로 `source_record_count` |
| `sourceLink` | `place_source_links.csv` | 그대로 |
| `conditionCatalog` | `CONDITION_APPLICABILITY`, `NO_OBSERVATION_REASON` | 명시 판정이 없는 적용 조건은 기본 판정 |
| `assertion`·`observation` | `condition_assertions.csv`, `condition_observations.csv` | 관측 ID는 정렬해 `;`로 잇는다 |
| `spatialRelations`·`spatialRelation` | `spatial_relations.csv` | 공통 속성을 펼치고 근거 문장의 `{rank}`를 채운다 |
| `matchEvaluation`·`matchCandidate` | `match_evaluations.csv`, `match_candidates.csv` | 빈 선택 속성은 빈 값 |

- 구형 `canonical_places.csv`나 정규화본의 구형 K 열은 읽지 않았다. 계약 검사 C07L·C14가 XML 코드의 구형 파일·이름 사용이 0임을 확인한다.
- 매칭 후보는 확정 연결로 올리지 않았다. 후보는 두 원천 레코드를 가리킬 뿐 장소를 합치지 않는다.
- 조건 상태 5종의 의미를 그대로 둔다. 판정은 관측을 계약 규칙(`resolve_condition`)으로 다시 판정한 결과와 같아야 한다.

---

## 8. 선행 결함 수정

| 결함 | 원인 | 수정 | 시험 |
|---|---|---|---|
| 무장애 좌표 검사의 경도 누락 | 정상 샘플 조건이 없는 구형 경도 열 이름을 잘못 적은 오타 때문에 위도만 보았다(S2-B2에서 표준 열로 바꿔 해소). 결측 샘플 조건은 경도를 아예 보지 않았다 | `04_validate_accessibility.py`가 위도·경도를 각각 값 유무와 범위(계약 FIELD_CHECKERS)로 보고, 결과 요약을 출력한다. 시험용 `--input` 추가 | 정상·위도 범위 밖·경도 범위 밖·경도 없음·위도 없음·좌표 없음 6가지가 각각 분류됨. 정상 샘플에는 정상 행만. 실제 전국 9,629행: 정상 9,616, 좌표 없음 13 |
| 컬럼 명세의 군산 무장애 26건 | 명세 생성기가 전국 정규화본의 군산 건수를 S1-A 이전 규칙(구 지역코드 37·2)으로 셌다. 같은 원인으로 TourAPI는 115건이었다 | 범위 판정 파일의 IN 집합으로 세는 `in_scope` 조건을 더하고, 건수 옆에 기준을 적는다 | 무장애 72건, TourAPI 330건. 전국 9,629·49,613과 기준을 함께 표기. 26건 표기 0 |

날짜에 따라 dataset ID를 바꾸는 구형 메타데이터 생성기 3개는 실행하지 않았다.

---

## 9. 회귀와 재현성

**작업 폴더**

| 검증 | 결과 |
|---|---|
| P4 명령 7개 | 모두 종료코드 0, PASS 20·BLOCKED 5(B01~B04·V03 그대로, 상태 변경 0) |
| `data/` | 새 `data/xml/` 외 변경 0 |
| P4 로그·생성 문서 | 실행 시각과 V16 컴파일 대상 수(53 → 58, `scripts/xml` 5개) |
| 계약 검사·산출물 검사 | PASS 16, PASS 18 |
| 공식 계약 데이터 | 변경 0. XML 루트의 계약 매니페스트 해시가 현재 매니페스트와 같음 |
| 비밀정보 | `data/xml` 신규 노출 0, 커밋 훅 통과, 푸시 전 검사 모의 신규 노출 0(커밋 37개) |

**새 클론**(`requirements.txt`로 만든 가상환경, Python 3.12.1)

| 단계 | 결과 |
|---|---|
| `pip install -r requirements.txt` | lxml 6.1.3 설치 |
| `build_xml.py`·`transform_xml.py` | 커밋된 XML·CSV·HTML과 바이트 단위로 같음 |
| `check_xml.py` | PASS 20 |
| P4 명령 7개 | 모두 종료코드 0, PASS 20·BLOCKED 5, `data/` 변경 0 |
| 차트 PNG 12개 | 바이트는 다르나 픽셀 동일 12/12(README 허용 차이) |

---

## 10. 남은 위험과 S3-B 착수 가능 여부

| 위험·한계 | 영향 | 대응 |
|---|---|---|
| 관측 없는 판정을 기본 판정으로만 표현 | XML을 직접 읽는 쪽이 기본 판정을 펼치지 않으면 NOT_COLLECTED 판정 181,053건을 놓친다 | `jdt_xml.read_tables`·`expand_assertions`로 읽는다. 설계 문서 2.7절에 규칙을 적음 |
| XSD 1.0 한계 | 의미 규칙을 스키마만으로 강제할 수 없다 | Python 의미 검사를 함께 돌린다 |
| 전체 XML 12.8MB·HTML 6.7MB를 커밋 | 계약이 바뀌면 다시 만들어야 한다 | 매니페스트의 입력 해시와 X13·X15가 어긋남을 잡는다 |
| 정적 HTML은 시연용 | 추천 UI가 아니다 | UI는 S4 이후 |
| 새 의존성 lxml | 설치 필요 | `requirements.txt`에 고정, 새 클론 확인 |
| 구형 메타데이터 생성기 3개 | 실행하면 dataset ID가 바뀐다 | 실행하지 않음. 재수집 전에 고친다(후속) |
| 무장애 상세 원문이 저장소에 없음(S2-B2부터) | 정규화본 전체 재현에 로컬 파일 필요 | 후속 결정 |
| 원격 키 미교체 | 푸시 불가 | 키 재발급 |

**S3-B 착수**: 시작할 수 있다. XML과 되읽기 함수가 계약과 같은 표를 돌려주고, 네임스페이스·IRI·클래스 대응(설계 문서 2.1·7장)이 정해져 있다. JSON-LD는 같은 되읽기 결과에서 만들면 값이 계약과 같게 시작한다. 이번 단계에서 JSON-LD·RDF·SPARQL은 만들지 않았다.

---

## 11. Git

| 커밋 | 내용 |
|---|---|
| `a6d975a` | 선행 결함 2건 수정(좌표 검사, 컬럼 명세 군산 건수)과 다시 만든 컬럼 명세 |
| `52e9180` | XML 직렬화·스키마·검증·변환·시험, XML 산출물, `requirements.txt`·`.gitattributes`, 설계 문서 |
| `ba73f52` | P4 재실행 로그와 생성 문서 |
| (이 보고서와 함께 커밋) | 이 보고서, README, 로드맵, XML 검사 로그 |

- 원격 푸시는 하지 않았다. 원격 `main`(`7e60719`) 트리의 `.env`에 있는 TourAPI 키가 지금 쓰는 키와 같다. 두 값이 같은지만 비교했고 값은 기록하지 않았다.
- 실행 명령: `build_xml.py` → `transform_xml.py` → `check_xml.py`(README 6장).
