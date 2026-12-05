# 07 최신 팀원 인계서 — GDT RDF·JSON-LD (2026-12-05 3차 작업 후)

대상: 최종 발표 자료와 시연 영상을 만들 GDT 팀원.

이 문서가 `reports/gdt-continuous-integrity-fix-2026-12-04/07_UPDATED_TEAM_HANDOFF.md`(이하 ‘이전 인계서’)를 대신한다. 달라진 곳은 1절에 모았다. 1절에 없는 수치·시연 순서·금지 문장은 이전 인계서 그대로 유효하다.

**이 작업의 결과는 모두 이 PC의 작업 폴더에만 있다. 커밋·푸시·병합하지 않았다.**

## 1. 이전 인계서와 달라진 점

### 숫자

| 항목 | 이전 인계서 | 지금 | 이유 |
|---|---|---|---|
| 전체 트리플 | 480,800 | **480,810** | 행사·여행코스 분리(+15 −5) |
| 주어 노드 | 49,768 | **49,769** | 여행코스 개체 1개 |
| 재감사 | 174항목: PASS 151 · PARTIAL 2 · INFO 21 | **175항목: PASS 154 · PARTIAL 0 · FAIL 0 · INFO 21** | PARTIAL 2건 해소, 검사 1개 추가 |
| SHACL 형상 | 11개 | **13개**(위반 0 · 경고 5는 같음) | 여행코스·장소 유형 형상 추가 |
| 전수 대조 | 480,800 = 480,800 | **480,810 = 480,810** | |
| 원천 값 대조 | 142,538건 불일치 0 | **142,542건** 불일치 0 | 행사 위치 4건 |
| 의미 검토 6,633 | 합법 6,614 · 결정 필요 19 | 합법 6,614 · **해소 19** | 분리 |
| 누적 검증 | 70항목: PASS 67 · INFO 3 | 71항목: PASS 68 · INFO 3 | |
| 실행 단계 | 22단계 약 34분 | **23단계 약 37분** | 교차 검사 단계 추가 |

바뀌지 않은 숫자: 장소 6,610 · 원천 레코드 6,796 · 주소 노드 6,610 · 조건 판정 14,578 · 근접 관계 8,499 · 후보 47쌍 · 행정구역 141 · 186건 → 160곳 · 분류·열거 개념 85 · 반려동물 특징 4개 · 뷰어 67/67·64/64, 37/37·43/43 · 서비스 화면 단위 49/49·브라우저 63/63.

### 새로 말할 수 있는 숫자

| 숫자 | 뜻 | 근거 |
|---|---|---|
| 10/10 | 그래프 사본에 일부러 넣은 오류 10종을 전수 대조가 모두 잡았다 | `evidence/mutation_tests.csv` |
| 140,485건 중 다름 2 | 생성기·검증기를 보지 않고 따로 짠 대조. 다름 2건은 이미 알던 문제 | `independent_audit/results.json` |
| 480,810 = 480,810 (해석기 독립) | rdflib을 쓰지 않는 판독기로 읽은 결과가 같다 | `checks/independent_crosscheck.json` |

### 구조

```
place/tourapi/1846797   a kogdt:Place, schema:Place   주소 · 좌표 · 전화   (IRI 그대로)
event/time_travel        a schema:Event                schema:location → 위 장소
place/tourapi/2786998   a kogdt:Place, schema:Place   주소 · 좌표          (IRI 그대로)
trip/tourapi/2786998     a schema:TouristTrip          dcterms:spatial → 위 장소   (새 노드)
```

- TourAPI가 행사로 분류한 4건과 여행코스 1건의 장소 노드는 이제 `schema:Place`다. 행사·여행은 별도 개체이고 같은 레코드의 장소를 가리킨다.
- `kogdt:Place`가 `schema:Place`의 하위 클래스로 선언됐다.
- 기간, 행사장 이름, 설명, 경유지는 여전히 없다. 원천에 없어서다.
- 어휘표 96칸을 고쳤다(분리 관련 20칸과 새 6행, 낡은 기재 30칸).

### 시연 경로

- 순서와 화면은 그대로다.
- **범위 칩에 ‘트리플 480,810’이 보여야 한다.** 480,800이면 2차 수정본, 480,780이면 1차 수정본, 467,485면 수정 전 파일이다.
- 뷰어는 유형과 행사·여행 개체를 그리지 않는다. 분리 구조를 보여 주려면 Turtle을 직접 연다.

### 금지 문장

| 이전 인계서 | 지금 |
|---|---|
| “480,800 트리플” | **480,810** |
| “PARTIAL 2건이 있다” | “재감사 FAIL 0 · PARTIAL 0. 미해결 13건은 원천에 없는 정보와 팀 결정 사안” |
| “19개는 유형을 어떻게 둘지 결정 대기” | “19개는 분리로 해소” |

새로 조심할 문장:

| 하지 말 것 | 이유 | 대신 |
|---|---|---|
| “축제 행사장은 ○○이다”(5곳의 장소 이름을 행사장 이름처럼) | 장소 노드의 이름은 레코드 제목(행사·코스 이름)이다. 행사장 이름은 원천에 없다 | “TourAPI가 준 주소·좌표에 연결했다” |
| “여행코스의 경로를 담았다” | 경유지·순서가 원천에 없다. 주소 하나와 ‘공간적으로 관련된다’만 있다 | “코스 개체와 대표 주소 하나만 있다” |
| “좌표는 소수 6자리로 반올림했다”(십진 반올림처럼) | 7번째 자리가 5인 값의 일부가 내림돼 있다(차이 0.000001°) | “6자리로 줄였다. 방식은 어휘표 비고에 있다” |
| “문제가 모두 해결됐다” | 미해결 13건 | “검사 불일치 0, 미해결 13건은 목록으로 관리” |
| “독립된 외부 도구로 교차 검증했다” | 외부 해석기는 설치하지 못했다 | “직접 작성한 별도 판독기와 별도 작성자의 대조로 교차했다” |
| “저장소에 반영됐다” | 커밋하지 않았다 | “작업본에 반영, 커밋 전” |

### 질의응답 근거

| 질문 | 지금 답 | 근거 |
|---|---|---|
| 남은 문제는? | 재감사 PARTIAL 0. 미해결 13건: 공식 원천이 없는 것 6, 팀 결정 6, 원인 미확정 1 | `06_remaining_unknowns.md` |
| 행사가 왜 장소로 들어 있나? | 원천 레코드가 주소·좌표를 준다. 그 주소·좌표는 장소 노드에, 행사는 별도 개체에 두고 `schema:location`으로 이었다 | `02_event_trip_type_separation.md` |
| 축제 기간은 왜 없나? | 수집한 TourAPI 목록 항목(필드 25종)에 기간 필드가 없다. 만들지 않았다 | `evidence/remaining_issues_recheck.csv` |
| 생성기와 검증기가 같이 틀렸을 수 있지 않나? | 그 가능성을 따로 점검했다. 결함 10종 주입 10/10 검출, rdflib 없는 판독기 일치, 코드를 보지 않은 별도 작성자의 원천 대조 140,485건 | `03_independent_audit_reinforcement.md` |
| 재현할 수 있나? | 23단계 약 37분. 두 번 빌드해도 바이트가 같다 | 2절 |
| 작업 중 사고는 없었나? | 2차 작업 때 시험이 추적 파일 39개를 덮어썼고 `node_modules`를 지웠다. 조사 결과 잃은 변경의 증거는 없으나 증명할 수 없는 구간이 있다 | `01_file_preservation_incident_audit.md` |

## 2. 다시 돌리기

```bash
# 저장소 루트에서. 그래프 재생성 → 검증 → 재감사 → 뷰어 → 전수 대조 → 교차 검사 → 결정성 (23단계, 약 37분)
py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/run_all_checks.py
# 그래프는 그대로 두고 검증만
py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/scripts/run_all_checks.py --skip-generate
```

결과는 `checks/run_all_checks.md`. 이전 인계서의 22단계 스크립트는 2차 기준이라 더는 쓰지 않는다.

서비스 화면 브라우저 시험은 따로 돌린다. **이 시험은 추적 중인 캡처 38장과 로그 1개를 덮어쓴다.** 아래 순서를 지킨다.

```bash
git status --porcelain > ../status_before.txt          # 1. 시험 전 상태 저장
cd web && npm run e2e && cd ..                           # 2. 시험
git checkout -- docs/ui_design/review/ui_v0 logs/ui_v0/ui_data_check.csv   # 3. 되돌림
git status --porcelain | diff - ../status_before.txt    # 4. 시험 전과 같은지 확인
```

3번은 그 폴더에 커밋하지 않은 자기 변경이 없을 때만 실행한다. 있으면 먼저 다른 곳에 복사한다.

임시 작업 트리(`git worktree`)에 `node_modules`를 연결(junction)하지 않는다. 작업 트리를 지울 때 원본이 지워진다.

필요한 것: Python 3.12, rdflib 7.6.0, openpyxl, pyshacl 0.40.2, Playwright(Edge), Node.

## 3. 파일 위치

| 찾는 것 | 위치 |
|---|---|
| 그래프 | `data/rdf/gdt.ttl` · `data/entities.json` |
| 생성기 · 검증기 | `scripts/jsonld/mapping_graph.py` · `scripts/jsonld/validate_mapping.py` |
| 어휘표 | `docs/data_design/GDT_매핑어휘표.xlsx` |
| SHACL 형상 | `data/rdf/shapes/gdt_shapes.ttl` |
| 발표용 뷰어 | `reports/gdt-visualization-redesign-2026-12-04/viewer/index.html` |
| 이슈 대장(27건) | 이 폴더 `evidence/issue_register.csv` |
| 바뀐 20트리플 | `evidence/rdf_delta.csv` |
| 어휘표 변경 96칸 | `evidence/mapping_workbook_changes_round3.csv` |
| 남은 문제 | `06_remaining_unknowns.md` |
| 화면 캡처 | `screenshots/before/` · `screenshots/after/` |
| 시작 시점 백업 | 저장소 밖 `../JDT-backups/20261205-010415/` |
| 이전 기록(보존) | `reports/gdt-continuous-integrity-fix-2026-12-04/` · `reports/gdt-rdf-remediation-2026-12-04/` |

## 4. 팀이 정해야 할 것

이전 인계서 4절에서 2번(5곳을 장소로 둘지)이 빠졌다.

1. **이 변경을 커밋할지.** 1차·2차·3차 수정 모두 작업 폴더에만 있다. 이 PC가 고장 나면 저장소 밖 백업(3차 시작 시점까지)만 남는다. 커밋 전에는 발표 PC가 이 작업 폴더여야 한다.
2. 12-04 22시 이후 이 PC에서 `docs/ui_design/review/ui_v0/`의 캡처나 `web/node_modules` 안의 파일을 직접 고친 사람이 있는지 확인(있다면 그 변경은 사라졌다).
3. 분리한 5곳을 장소 검색에 계속 노출할지, TourAPI 행사·코스 상세를 수집할지(RM-03, RM-10).
4. 행정구역 없는 1곳에 원천 법정동 코드를 쓰도록 정제 명세를 바꿀지(RM-02).
5. 동일성 후보 47쌍을 사람이 검토할지(RM-05).
6. 개념 이름 70개, 거리 계산 입력 통일, 파생 값 규칙의 어휘표 기재, 좌표 반올림 방식, `prov:Entity` 명시 선언(RM-08, RM-11, RM-13).
