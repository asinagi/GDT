# 패키지 검사 (자동 생성)

- ZIP: `reports/gdt-continuous-integrity-fix-2026-12-04/dist/gdt-continuous-integrity-fix-2026-12-04.zip` · 3,444,135 B · 파일 100개
- SHA-256: `1cb2c952a04e9454283ae1d3c4dc670fe812f8b1798791c90ebc1f20eca03813`
- 넣지 않은 폴더: __pycache__, _baseline, _cache, _start_snapshot, dist
- 검사: PASS 8 · FAIL 0 · INFO 3

| 검사 | 결과 | 측정 |
|---|---|---|
| ZIP-01 ZIP 무결성(CRC) | **PASS** | 손상 없음 |
| ZIP-02 ZIP 파일 수 = 넣으려던 파일 수 | **PASS** | 100 / 100 |
| ZIP-03 ZIP 안의 파일 = 원본(SHA-256) | **PASS** | 다른 파일 0 |
| ZIP-04 요청서의 필수 파일이 모두 들어 있음 | **PASS** | 15/15 |
| ZIP-05 캡처(before·after) | **PASS** | before 1 · after 7 |
| ZIP-06 제외 폴더가 들어가지 않음 | **PASS** | 없음 |
| PII-01 ZIP 안 글 파일에 사용자명·개인 경로·이메일·키·전화번호 없음 | **PASS** | 글 파일 92개 검사 · 걸린 파일 0 |
| PII-02 식품접객업 전화번호(TELNO) 값이 ZIP에 없음 | **PASS** | 원천 컬럼 ['PRSDNT_NM', 'TELNO'] 값 0종 — 원천 파일에서 두 컬럼이 이미 비어 있다(나갈 값이 없음) |
| PII-03 대표자명 컬럼(PRSDNT_NM) | **INFO** | 컬럼 이름을 언급한 파일 6개(값이 아니라 ‘출력하지 않는 컬럼’으로서의 이름). 3~4자 이름 값은 일반 낱말과 구분할 수 없어 자동 판정하지 않음 — 재감사 스크립트는 이 컬럼을 읽지 않는다 |
| PII-05 공개 관광지 대표 전화 | **INFO** | TourAPI 관광지 대표 전화 4종(그래프의 schema:telephone, 공개 데이터)이 재감사 근거 파일 4개에 대조 값으로 들어 있음 — 개인 연락처가 아니라 허용 |
| PII-04 캡처 이미지 | **INFO** | 이미지 8장은 글자 검사를 하지 못함. 화면은 상대 경로만 표시하며 12-03 데이터 검사가 화면 데이터에 절대경로·사용자명·대표자명·키가 없음을 확인 |

이 파일과 `package_check.json`은 ZIP을 만든 뒤에 쓰므로 ZIP 안에는 없다.
