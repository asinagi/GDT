# GDT 행사·여행코스 유형 분리와 독립 감사 보강 (2026-12-05, 3차)

2차 점검(`reports/gdt-continuous-integrity-fix-2026-12-04/`)에 이은 작업이다. 그래프는 480,810 트리플이고 재감사는 175항목 중 FAIL 0 · PARTIAL 0이다.

**커밋·푸시·병합하지 않았다. 결과는 모두 이 PC의 작업 폴더에만 있다.**

## 읽는 순서

| 문서 | 내용 |
|---|---|
| `05_FINAL_RESULT.md` | 결론: 고친 것, 고치지 못한 것 |
| `07_UPDATED_TEAM_HANDOFF.md` | 발표·시연 담당자용 인계서(이전 인계서와 달라진 점) |
| `01_file_preservation_incident_audit.md` | 2차 작업 때의 파일 덮어쓰기·`node_modules` 삭제 사고 조사 |
| `02_event_trip_type_separation.md` | 행사 4건·여행코스 1건의 분리 |
| `03_independent_audit_reinforcement.md` | 생성기와 검증기의 오류 공유 점검 |
| `04_regeneration_and_regression.md` | 재생성, 트리플 증감의 근거, 실패한 검사의 처리 |
| `06_remaining_unknowns.md` | 미해결 13건과 검증하지 못한 것 |

## 폴더

| 폴더 | 내용 |
|---|---|
| `scripts/` | 실행·검증 스크립트. 시작점은 `run_all_checks.py` |
| `checks/` | 실행 결과(JSON·MD) |
| `evidence/` | 이슈 대장, 변경 트리플, 어휘표 변경, 결함 주입, 보존 조사 |
| `reaudit/` | 재감사 스크립트와 결과(175항목) |
| `independent_audit/` | 코드를 보지 않은 별도 작성자의 원천 → 그래프 대조 |
| `screenshots/` | 뷰어·서비스 화면 캡처(전·후) |
| `dist/` | 이 폴더의 ZIP과 SHA-256 |
| `_start_snapshot/` | 작업 시작 시점의 주요 파일 사본(ZIP에 넣지 않음) |

## 다시 돌리기

```bash
py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/run_all_checks.py
```

23단계, 약 37분. 브라우저 시험은 따로 돌리며 추적 파일을 덮어쓰므로 `07` 문서 2절의 순서를 지킨다.
