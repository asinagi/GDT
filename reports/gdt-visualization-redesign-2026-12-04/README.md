# GDT RDF·JSON-LD 시각화 — 의미 중심 재설계 (2026-12-04)

데이터를 더 많이 보여 주는 대신, **연결 공백 · 관계의 확실성 · 사실의 계보 · 판단 보류와 매핑 불일치**를 질문별 화면으로 나눠 결론부터 보여 주는 별도 뷰어. 기존 데이터·JSON-LD·매핑어휘표·12-03 화면은 수정하지 않았다.

## 바로 열기

`viewer/index.html`을 브라우저(Edge·Chrome)로 연다. 서버·인터넷 불필요.

| 탭 | 질문 | 결론(현행 전체 그래프, 2026-12-01) |
|---|---|---|
| A 연결 공백(첫 화면) | 어느 관광지에 보완 정보가 있으며 어디가 비어 있나? | TourAPI 330곳 중 170곳(51.5%)은 무장애·반려동물 원천과 연결이 없다 |
| B 관계 확실성 | 이 장소는 무엇과 어떤 확실성으로 연결되나? | 확정 연결은 같은 contentid 186건(→160곳)뿐, 장소 간 확정 동일성 0 |
| C 사실 검증 | 사실 하나를 원천 파일·행까지 되짚을 수 있나? | 원천 → 정제·계약 → 어휘표 → JSON-LD → 대조 5단계, 명세 없는 사실은 NOT VERIFIED |
| D 판단 보류·불일치 | 왜 확정하지 못했고, 어휘표와 실제는 어디가 다른가? | 후보 47쌍 모두 같은 세 이유로 미결정 · 어휘표 79행 중 19행 기재≠실제 |
| P1 보조 | 무엇이 빠졌고 어디 남아 있나? | 식품접객업 18,404행 → 포함 5,975 · 폐업 12,051 · 업종 제외 378(보존) |

## 폴더 구성

```
01_visualization_research.md        연구 근거, 기법 선택·배제 이유, 12-03과의 차이
02_insight_questions_and_metrics.md 화면별 질문·지표 정의·분모·출처·검증
03_wireframe_and_design_decisions.md 와이어프레임, 색·선 의미, 상태별 동작
04_visual_qa_and_accuracy.md        검증 결과, QA 발견·수정(전후 이미지), 미검증 항목
05_team_visualization_handoff.md    팀원 인계: 시연 경로, 60~90초 녹화 시나리오, 갱신 방법
viewer/                             뷰어(index.html · app.js · app.css · data/)
data/build_redesign_data.py         화면 데이터 생성기
data/verify_redesign_data.py        독립 재계산 검증(생성기를 쓰지 않음)
data/derived/                       파생 CSV·JSON
data/verification/                  검증 결과(67/67 PASS)
data/PROVENANCE.json                입력 파일·SHA-256·생성 시각
tests/test_viewer_tasks.py          실제 브라우저(Edge) 과업 시나리오
tests/results/                      시나리오 결과(62/62 PASS)
screenshots/before/                 12-03 화면(비교 기준)
screenshots/qa1_before_fix/         1차 구현 — QA 수정 전
screenshots/qa2_intermediate/       2차 중간 확인
screenshots/after/                  최종(기본 화면·클릭 상태·가장자리 사례·420px)
dist/gdt-visualization-redesign-2026-12-04.zip  이 폴더 전체 압축(팀 전달용, 7.7 MB) — .gitignore의 dist/ 규칙으로 저장소에는 없음
```

압축본을 풀어 `viewer/index.html`을 열면 레포 없이도 동작한다. 단, ‘이전 화면(12-03) 열기’ 링크는 레포 안의 `docs/data_design/`을 가리키므로 압축본만으로는 열리지 않는다.

## 다시 만들기·검증

저장소 루트에서:

```powershell
py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py
py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py
py -3.12 -X utf8 reports/gdt-visualization-redesign-2026-12-04/tests/test_viewer_tasks.py
```

필요 패키지: `rdflib`, `openpyxl`, `playwright`(Edge 채널).

새로 클론한 저장소에서:

- 뷰어는 커밋된 `viewer/data/`로 바로 열린다. 다시 만들 필요 없음.
- 검증 스크립트의 범위 해시 검사 중 중간발표 기준 파일 2개(`audit/…`, `docs/presentations/…`)는 저장소에 올리지 않은 로컬 파일이라 **SKIP**으로 표시되고 PASS로 세지 않는다. 나머지 검사는 모두 저장소 안의 파일로 돈다.
- 생성기는 12-03 엔진을 거쳐 Git 제외 산출물(`data/export/graph/manifest.json`)과 로컬 감사 파일도 읽으므로, 그 파일들이 있는 작업 폴더에서 다시 만든다.

## 범위와 원칙

- 모든 차트는 **현행 전체 그래프**(`data/entities.json` = `data/rdf/gdt.ttl`, 2026-12-01, 커밋 11d81ff) 하나만 쓴다. 표본(11-24)·중간발표(11-10) 수치는 범위 대화상자와 접힌 상세에만 있다.
- 브라우저는 통계를 계산하지 않는다. 수치는 생성기가 만들고 검증 스크립트가 따로 다시 센다.
- 새 데이터·관계를 만들지 않는다. owl:sameAs·병합·승인 기능 없음.
- 식품접객업 대표자명·전화는 화면 데이터에 없다. 로컬 경로·사용자명·키 없음(검증 스크립트가 확인).
- **실제 사용자 평가는 하지 않았다.** 04 문서 §5에 남은 검증 과제가 있다.
