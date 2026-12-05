# GDT 최종 정합성 확정 (2026-12-05, 4차)

1~3차 감사·수정(480,810 트리플, 재감사 FAIL 0·PARTIAL 0, 남은 문제 13건)을 이어받아 남은 문제를 전수 분류하고, 확인된 명세 누락 3건을 고치고, 전체를 다시 생성·검증한 기록이다.

**발표·시연 준비자는 `05_FINAL_REPORT.md`와 `06_TEAM_HANDOFF.md`만 읽으면 된다.** `06`은 이전의 모든 인계서를 대신한다.

## 결과 한 줄

그래프 **480,811 트리플**. 확인할 수 있는 실제 오류 **0**. 남은 13건 중 명세 누락 3건을 고쳤고(데이터 변화는 행정구역 연결 1개), 나머지 10건은 원천에 없는 정보·사람이 정할 일·재현 안 되는 현상이다. 전체 검증 **29단계 모두 PASS**(재감사 176항목 FAIL 0 · PARTIAL 0, 전수 대조 480,811 = 480,811, SHACL 위반 0). 서비스 화면 브라우저 시험 63/63.

## 문서

| 파일 | 내용 |
|---|---|
| `01_backup_and_hashes.md` | 시작 시점 백업(저장소 밖)과 해시, Git 보존 |
| `02_issue_classification.md` | 남은 13건을 다섯 갈래로 분류. 실제 오류 0 |
| `03_fixes.md` | 고친 3건(FX-01 행정구역 1곳, FX-02·FX-03 어휘표 규칙 기재)과 바뀐 트리플 전부 |
| `04_regeneration_and_verification.md` | 재생성과 전체 검증 결과(단계별), 서비스 화면 시험 |
| `05_FINAL_REPORT.md` | **발표 준비자용 최종 보고** |
| `06_TEAM_HANDOFF.md` | **단일 최신 인계서**: 최종 수치, 낡은 수치 대조표, 시연 방법, 다시 돌리기, Git 위치 |

## 근거 파일

| 폴더 | 내용 |
|---|---|
| `evidence/issue_classification.csv` | 13건의 분류·측정값·조치·상태 |
| `evidence/remaining_issues_recheck.csv` | 13건을 다시 잰 값 |
| `evidence/rdf_delta.csv` | 3차 확정 그래프 대비 바뀐 트리플 3개 |
| `evidence/mapping_workbook_changes_round4.csv` | 어휘표에서 바뀐 17칸의 이전·새 값 |
| `evidence/cumulative/` | 1차 수정 전(Git `4290341`) 대비 누적 차이 분류 |
| `evidence/sha256_manifest.csv` | 이 폴더와 4차에서 바뀐 저장소 파일의 SHA-256 |
| `checks/` | 단계별 검사 결과(`run_all_checks.md`가 요약) |
| `reaudit/` | 원천 → 정제 → RDF 재감사 스크립트와 결과 |
| `independent_audit/` | 생성기·검증기를 보지 않고 따로 짠 원천 대조 |
| `screenshots/after/` | 수정 뒤 화면(수정 전은 3차 폴더 `screenshots/after/`) |
| `scripts/` | 이 폴더의 모든 결과를 만드는 스크립트 |

## 다시 돌리기

```bash
# 저장소 루트에서. 정제 검증 → 계약 검사 → 그래프 재생성 → 검증 → SHACL → 재감사 → 뷰어 → 서비스 화면 단위 시험
# → 전수 대조 → 회차·누적 검사 → 별도 작성자 원천 대조 → 교차 검사 → 결정성
py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/run_all_checks.py
py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/remaining_issues_recheck.py   # 남은 문제 재측정
py -3.12 -X utf8 reports/gdt-final-integrity-2026-12-05/scripts/package.py                     # 해시 목록·ZIP·민감정보 검사
```

정제(`scripts/clean/run_all.py`)와 계약 재생성(`scripts/contract/materialize_contract.py`)은 이 실행기가 돌리지 않는다. 이미 커밋된 정제·계약 결과를 검사만 한다. 다시 정제하려면 `.claude/skills/jdt-p4-clean` 순서를 따른다.

서비스 화면 브라우저 시험(`web/`에서 `npm run e2e`)은 추적 중인 캡처 38장과 로그 1개를 덮어쓴다. 절차는 `06_TEAM_HANDOFF.md` 4절.

`_cache/`(Git에서 꺼낸 비교 기준 사본)와 `dist/`(ZIP)는 Git에 넣지 않는다(`.gitignore`). 스크립트가 다시 만든다.
