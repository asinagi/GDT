# GDT RDF·JSON-LD P0~P2 수정 · 재생성 · 재감사 (2026-12-04)

수정 전 감사(`reports/gdt-jsonld-integrity-audit-2026-12-04/`)가 찾은 문제를 고치고, 그래프를 다시 만들고, 독립적으로 다시 검증한 기록이다.

## 결과

- **종합 판정: PARTIAL.** P0(근거 없는 축제 사실)는 해소했다. 검사 FAIL은 0이다. 결정 대기와 원천 한계 때문에 PARTIAL 7건이 남아 전체 PASS는 아니다.
- 그래프: 467,485 → **480,780 트리플**. 주소를 주소 노드로 옮겨 늘었고 새 사실이 늘어난 것은 아니다.
- 이슈 22건: 해소 9 · 부분 해소 3 · 결정에 따라 보류 2 · 문서로만 정리 3 · 기록만 4 · 근거 없어 미해소 1. 금지 사항 8건은 모두 지켰다.
- 검증: 실행 19단계 통과 · 재감사 168항목(PASS 143 · PARTIAL 7 · FAIL 0 · INFO 18) · 독립 검증 70항목(PASS 67 · INFO 3) · SHACL 위반 0, 경고 5.
- **커밋·푸시·병합을 하지 않았다.** 변경은 작업 폴더(브랜치 `gdt-rdf-remediation-2026-12-04`, 기준 커밋 4290341)에만 있다.

## 먼저 읽을 문서

| 목적 | 문서 |
|---|---|
| 발표·시연을 준비한다 | [07_FINAL_TEAM_HANDOFF.md](07_FINAL_TEAM_HANDOFF.md) |
| 이전 인계서와 무엇이 달라졌는지 본다 | [06_DETAILED_HANDOFF_BEFORE_AFTER.md](06_DETAILED_HANDOFF_BEFORE_AFTER.md) |
| 무엇을 고쳤는지 본다 | [02_p0_p2_change_log.md](02_p0_p2_change_log.md) |
| 남은 문제와 되돌리는 법 | [08_remaining_risks_and_rollback.md](08_remaining_risks_and_rollback.md) |

## 폴더 구성

| 파일 | 내용 |
|---|---|
| `00_baseline_manifest.json` | 수정 직전 상태: Git, 모델, 기준 문서·파일 해시 |
| `01_approved_design_decisions.md` | 승인된 결정 D-01~07과 구현, 금지 사항 준수 |
| `02_p0_p2_change_log.md` | 이슈별 처리와 바뀐 파일 |
| `03_after_metrics_and_validations.md` | 전후 지표, 검증 결과, 확인하지 못한 것 |
| `04_rdf_semantic_and_shacl_report.md` | 바뀐 그래프 구조, SHACL 형상과 결과 |
| `05_viewer_refresh_and_visual_qa.md` | 뷰어 갱신 내용과 화면 확인 |
| `06_DETAILED_HANDOFF_BEFORE_AFTER.md` | 인계서 작성 시점과 지금의 상세 비교 |
| `07_FINAL_TEAM_HANDOFF.md` | 최신 팀원 인계서 |
| `08_remaining_risks_and_rollback.md` | 남은 위험 15건, 되돌리는 방법 |
| `09_decision_exceptions.md` | 추천안과 다르게 구현했거나 보류한 것 14건 |
| `evidence/` | 아래 표 |
| `checks/` | `run_final_checks.md`·`.json`(19단계 실행 결과) · `verify_after_remediation.json` |
| `reaudit/` | 수정 전 감사를 새 그래프에 다시 돌린 스크립트·결과·근거 |
| `scripts/` | `run_final_checks.py`(`.cmd`·`.sh`) · `verify_after_remediation.py` · `patch_workbook.py` · `build_evidence.py` · `package.py`(해시 목록·ZIP·민감정보 검사 → `checks/package_check.md`) |
| `screenshots/before/` · `after/` | 12-04 뷰어 수정 전 8장 · 수정 후 25장 |
| `dist/` | 이 폴더의 ZIP과 그 SHA-256 |

### evidence/

| 파일 | 내용 |
|---|---|
| `before_after_comparison.csv` | 인계서 주장별 전후 비교(28행, 14개 열) |
| `baseline_handoff_inventory.csv` | 이전 인계서 문장 발췌(54문장: 문서·절·줄·요지·수치·근거) |
| `baseline_metrics.csv` | 수정 전 지표 |
| `after_metrics.json` | 수정 후 지표(검사 결과에서 읽은 값) |
| `issue_resolution_register.csv` | 이슈 30건의 처리와 전후 검사 결과 |
| `final_verification_results.csv` | 독립 검증 70항목 |
| `rdf_triple_delta.csv` | 트리플 증감: 범주별·술어별·유형별 |
| `festival_assertions_removed.csv` | 없앤 축제 진술 14값 |
| `mapping_workbook_changes.csv` | 어휘표에서 바뀐 셀의 전후 값 |
| `source_value_diffs.csv` | 원천과 그래프 값이 다른 곳(없음) |
| `input_files_before_after_sha256.csv` | 수정 전 감사가 해시를 남긴 73개 파일의 전후 해시 |
| `sha256_manifest.csv` | 이 폴더 파일과 저장소에서 바뀐 주요 파일의 SHA-256 |

## 요청서의 파일명과 다른 곳

- 기준 문서 C(12-03 최종발표 인계서)는 저장소에 없다. `reports/gdt-rdf-visualization-2026-12-03/demo_steps.md`를 ‘C 대용’으로만 썼다.
- 수정 전 파일의 사본(`_baseline/`)은 이 작업 폴더에만 있고 ZIP에는 넣지 않았다(그래프 사본이 커서). 같은 내용을 `git show 4290341:경로`로 꺼낼 수 있다.
- 실제 코드·어휘표·그래프·뷰어는 저장소의 원래 위치에서 고쳤다. 경로는 02 문서 3절, 해시는 `evidence/sha256_manifest.csv`.

## 다시 돌리기

```bash
# 저장소 루트에서 (약 20분)
py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/run_final_checks.py
# 증거 표 다시 만들기(위 명령 뒤에)
py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/build_evidence.py
```

## 작업 환경

모델 `claude-fable-5-2`. 요청된 추론 수준은 중간이었으나 설정값을 세션 안에서 확인할 방법이 없어 ‘미확인’으로 남긴다. Python 3.12.1 · rdflib 7.6.0 · openpyxl 3.1.5 · pyshacl 0.40.2 · Playwright(Edge).
