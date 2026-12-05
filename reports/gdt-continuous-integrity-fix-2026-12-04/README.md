# GDT 전체 데이터 재감사 · 발견 즉시 수정 · 독립 재검증 (2026-12-04 ~ 12-05)

1차 수정(`reports/gdt-rdf-remediation-2026-12-04/`) 뒤에 남은 PARTIAL 7건과 의미 검토 대상 6,633트리플을 원천부터 다시 조사하고, 찾은 오류를 고치고, 전체를 다시 검증한 기록이다.

## 결과

- **종합 판정: PARTIAL.** FAIL 0. 고칠 수 있는 오류는 더 찾지 못했다. 팀 정책 결정이 필요한 PARTIAL 2건이 남았다.
- 이슈 26건: 수정 16 · 남음 10(공식 원천 부족 6 · 정책 결정 3 · 원인 미확정 1).
- 이전 PARTIAL 7건: 5건 PASS · 1건 그대로 · 1건 축소(6,633 → 19).
- 6,633트리플: 오류 0 · 합법적 모델링 6,614 · 재정의 필요 19 · 미확인 0.
- 그래프: 480,780 → **480,800 트리플**(+24 −4). 입력 파일에서 다시 만든 기대 트리플과 전부 일치.
- 검증: 22단계 PASS · 재감사 174항목(PASS 151 · PARTIAL 2 · FAIL 0 · INFO 21) · SHACL 위반 0, 경고 5 · 서비스 화면 브라우저 시험 63/63.
- **커밋·푸시·병합·배포를 하지 않았다.** 변경은 작업 폴더(브랜치 `gdt-rdf-remediation-2026-12-04`, HEAD 4290341)에만 있다.

## 먼저 읽을 문서

| 목적 | 문서 |
|---|---|
| 발표·시연을 준비한다 | [07_UPDATED_TEAM_HANDOFF.md](07_UPDATED_TEAM_HANDOFF.md) |
| 결론만 본다 | [06_FINAL_AUDIT_RESULT.md](06_FINAL_AUDIT_RESULT.md) |
| 무엇을 고쳤는지 본다 | [04_changes_and_revalidation.md](04_changes_and_revalidation.md) |
| 남은 문제를 본다 | [05_remaining_unknowns.md](05_remaining_unknowns.md) |

## 폴더 구성

| 파일 | 내용 |
|---|---|
| `01_current_issues_and_root_causes.md` | 찾은 이슈 26건과 원인 분류(A~F) |
| `02_full_pipeline_audit.md` | 원천 → 정제 → 계약 → 그래프 → 화면 재점검(요청서 A~G) |
| `03_schema_6633_semantic_review.md` | 6,633트리플의 술어·유형별 분류와 근거 |
| `04_changes_and_revalidation.md` | 고친 것, 전후 차이, 재검증 결과, 작업 중 실수와 복구 |
| `05_remaining_unknowns.md` | 남은 문제 17항목: 원인·필요한 증거·위험도 |
| `06_FINAL_AUDIT_RESULT.md` | 종합 판정 |
| `07_UPDATED_TEAM_HANDOFF.md` | 최신 팀원 인계서(이전 인계서와 달라진 점 포함) |
| `evidence/issue_register.csv` | 이슈 대장(이 작업의 유일한 대장) |
| `evidence/semantic_predicate_class_matrix.csv` | 6,633 분류표 |
| `evidence/source_coverage.csv` | 술어 패턴 231종의 근거 파일과 확인 수준(`_start`는 시작 시점) |
| `evidence/rdf_delta.csv` | 바뀐 28트리플 |
| `evidence/full_population_diff.csv` | 전수 대조의 차이(최종 0행, `_start`는 시작 시점 28행) |
| `evidence/linkage_recount.csv` · `postal_code_warnings.csv` · `mapping_workbook_changes_round2.csv` | 연결 재집계 · 우편번호 경고 5개 · 어휘표 9칸 |
| `evidence/cumulative/` | HEAD 기준선 대비 누적 검증의 근거 |
| `checks/` | `run_all_checks.md`(22단계)와 검사별 결과 JSON, `package_check.md` |
| `reaudit/` | 재감사 스크립트·결과·근거(174항목) |
| `scripts/` | 아래 |
| `screenshots/before/` · `after/` | 수정 전 1장 · 수정 후 7장 |
| `dist/` | 이 폴더의 ZIP과 SHA-256 |

`_start_snapshot/`(시작 시점 사본)과 `reaudit/_cache/`는 ZIP에 넣지 않는다.

## 실행

저장소 루트에서.

```bash
py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/run_all_checks.py                 # 22단계, 약 34분
py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/run_all_checks.py --skip-generate # 검증만
py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/scripts/run_all_checks.py --only=shacl,full_population
```

| 스크립트 | 하는 일 |
|---|---|
| `run_all_checks.py` | 생성부터 검증까지 22단계. 옵션 `--skip-generate` · `--skip-web` · `--only=` |
| `full_population_check.py` | 입력 파일에서 기대 트리플을 다시 만들어 그래프와 1:1 대조 |
| `round2_checks.py` | 차이 분류·의미 분류표·연결 재집계·축제·우편번호·새 형상 검사 23항목 |
| `verify_cumulative.py` | HEAD 기준선 대비 누적 변경 검증 70항목 |
| `check_determinism.py` | 조건을 바꿔 2회 빌드해 바이트 비교(약 10분) |
| `patch_workbook_round2.py` | 어휘표 9칸 수정(이미 적용됨. 다시 돌릴 필요 없음) |
| `capture_screens.py` · `repeat_web_unit.py` | 화면 캡처 · vitest 반복 실행 |
| `package.py` | 해시 목록·ZIP·민감정보 검사 |

서비스 화면 브라우저 시험은 `web/`에서 `npm run e2e`로 따로 돌린다. 추적 중인 캡처 38장과 로그 1개를 덮어쓰므로 끝나면 되돌린다(`07` 2절).
