# GDT 지도로 보기 — 발표용 시각화 재설계 (2026-12-05)

대상: GDT 팀원(최종 발표 준비)

12-04 검증 뷰어는 RDF 관계를 정확히 보여 주지만 글이 많고 발표 장표로 쓰기 어려웠다. 이번에는 같은 데이터(2026-12-05 재생성 그래프, 트리플 480,811)를 **지도 중심·질문 하나·답 한 문장**으로 다시 그렸다. 기술 검증 화면(12-04 뷰어)은 그대로 두고 링크로 잇는다.

## 바로 쓰기

- **발표 이미지**: `ppt_images/` — 3840×2160 PNG 7장. 어느 장표에 쓰는지와 발표 한 줄은 `ppt_images/README.md`.
- **뷰어**: `viewer/index.html`을 더블클릭해 브라우저(Edge·Chrome)로 연다. 서버가 필요 없다. 배경 지도는 인터넷이 있어야 보이고, 없으면 데이터 점만 보인다.
  - 화면: 한눈에 · 어디에 있나 · 주변에 무엇이 · 정보가 빈 곳 · 같은 장소일까
  - 발표 모드: 주소 끝에 `?ppt=1`(탭·버튼·목록 숨김). 예: `index.html?ppt=1#B/2605927`
  - 바로 가기: `#A`, `#B/<contentid>`, `#C/all|acc|pet`, `#D`, `#S`

## 폴더

| 경로 | 내용 |
|---|---|
| `ppt_images/` | 발표 이미지 7장 + README(파일명 · 제목 · 용도 · 핵심 메시지 · 발표 한 줄) |
| `viewer/` | 지도 뷰어(`index.html` · `style.css` · `app.js`, `data/`, `vendor/` MapLibre) |
| `docs/01_data_semantics.md` | 수집원별 컬럼 의미 → 보여 줄 것 → 시각화 선택 |
| `docs/02_screen_design.md` | 재설계 철학, 화면별 질문·답·구성·이전 대비, 색·선·상태 규칙 |
| `docs/03_checks.md` | 검사 결과와 검사가 보장하지 않는 것 |
| `scripts/` | 다시 만드는 스크립트 |
| `checks/` | 수치 대조(`data_numbers.json`), 캡처 기록(`ppt_capture.json`), 뷰어 검사(`viewer_check.json`) |

## 다시 만들기

저장소 루트에서 아래 순서로 실행한다. 원천·계약 파일은 읽기만 한다.

```
py -3.12 -X utf8 reports/gdt-visual-redesign-2026-12-05/scripts/build_vendor.py   # web/node_modules의 MapLibre를 file://용으로 변환(처음 한 번)
py -3.12 -X utf8 reports/gdt-visual-redesign-2026-12-05/scripts/build_data.py     # 화면 데이터 + 최종 보고 수치 21개 대조(다르면 멈춤)
py -3.12 -X utf8 reports/gdt-visual-redesign-2026-12-05/scripts/capture_ppt.py    # 발표 이미지 7장(Edge, 인터넷 필요)
py -3.12 -X utf8 reports/gdt-visual-redesign-2026-12-05/scripts/check_viewer.py   # 검사 14개(FAIL이면 종료코드 1)
```

필요한 것: Python 3.12, Playwright(Python)와 Microsoft Edge, `web/node_modules`(build_vendor만).

## 지켜 둔 것

- 새 사실을 만들지 않았다. 화면의 모든 수치는 계약·정제 파일에서 다시 계산했고 최종 보고서와 같다.
- 동일 장소 후보 47쌍은 후보로만 보여 준다(owl:sameAs 0, 승격 없음).
- 없음 · 미수집 · 판정 보류 · 미검증 · 보류를 서로 다른 상태로 표시한다.
- 밀집 구역·300 m 안 식음료 수 같은 값은 "화면 계산"으로 표시하고 그래프 관계와 섞지 않았다.
