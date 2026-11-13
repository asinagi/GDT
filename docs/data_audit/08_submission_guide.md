# 08 제출 가이드 (Submission Guide)

**작성일**: 2026-10-12  
**대상**: 교수님 제출용 데이터 감사 결과 정리

---

## A. 반드시 제출/발표할 핵심 결과물

| 파일 | 내용 | 핵심 수치 |
|------|------|---------|
| `docs/data_audit/01_dataset_inventory.md` | 4개 데이터셋 목록, 행수, SHA-256 | TourAPI 49,613행; Accessibility 9,629행; Foodservice 3,160,064행(전국); Pet 115행 |
| `docs/data_audit/02_column_spec_*.csv` (4개) | 각 데이터셋 컬럼 명세 (K1-K5 매핑 포함) | TourAPI 25컬럼; Accessibility 85컬럼; Foodservice 22컬럼; Pet 28컬럼 |
| `docs/data_audit/03_linking_key_audit.csv` | K1-K5 연결 키 검증 결과 | 전 데이터셋 K1-K5 커버리지 명세 |
| `docs/data_audit/04_dataset_linkability_matrix.md` | 6쌍 연결 분석 (실제 컬럼명 근거 포함) | TourAPI↔Accessibility: 100% contentid 일치; TourAPI↔Foodservice: 38 HIGH_CONFIDENCE+6 REVIEW |
| `docs/data_audit/05_data_quality_report.md` | 데이터 품질 보고서 | 좌표 범위 검증; 결측률; 주요 이슈 |
| `docs/data_audit/06_entity_resolution_plan.md` | 개체 연결 계획 및 결과 | contentid 100% 일치 검증; 후보 192건 |
| `data/metadata/datasets.csv` | 데이터셋 메타데이터 (11컬럼) | 4개 데이터셋 공식 목록 |

---

## B. 과정 증거로 보여주면 좋은 중간 산출물

| 파일 | 내용 |
|------|------|
| `scripts/audit/inspect_all_datasets.py` | 실제 실행한 검사 스크립트 (SHA-256, 행수, 결측률 산출) |
| `scripts/audit/generate_candidates.py` | 매칭 후보 생성 스크립트 |
| `docs/data_audit/_inspection/*.json` | 스크립트 실행 원시 결과 (7개 JSON 파일) |
| `docs/data_audit/place_match_candidates.csv` | 192건 매칭 후보 (contentid 141건 + name+distance 51건) |
| `data/mapped/tourapi_foodservice_mapping.csv` | TourAPI↔Foodservice 51건 매핑 상세 |
| `data/mapped/canonical_places.csv` | 51건 정규 장소 목록 |
| `docs/data_audit/07_execution_log.md` | 모든 실행 단계 로그 |

---

## C. 내부용 (제출 불필요)

| 파일 | 내용 |
|------|------|
| `data/raw/**` | 원시 수집 데이터 (수정 불가; 재현 가능) |
| `data/normalized/*.csv` | 정규화 데이터 (워킹 파일) |
| `data/filtered/gunsan/*.csv` | 군산 필터 결과 (서비스 계층용) |
| `data/metadata/*.json` | 개별 데이터셋 메타데이터 JSON |
| `scripts/tourapi/`, `scripts/accessibility/` 등 | 수집 스크립트 |

---

## D. 발표 시 강조할 핵심 발견사항

### 1. contentid 연결 관계 (검증 완료)

> Accessibility 9,629건은 TourAPI 49,613건의 완전 부분집합입니다.  
> 군산 26건과 Pet Tour 115건은 TourAPI 군산 115건과 100% 일치합니다.  
> 이는 Python `set intersection`으로 직접 검증했습니다.

### 2. Foodservice는 간접 매칭

> Foodservice는 TourAPI와 식별자 체계가 다릅니다 (BSN_LCNS_LEDG_NO vs contentid).  
> 이름+좌표 기반 heuristic 매칭으로 군산 food 카테고리 51건을 연결했습니다.  
> HIGH_CONFIDENCE 40건(이름 완전일치+거리≤30m 또는 유사도≥0.75+거리≤5m), REVIEW 6건, NO_MATCH 4건.  
> ⚠️ HIGH_CONFIDENCE는 source ID 일치가 아닌 heuristic 결과 — 수동 검증 권장.

### 3. Accessibility 상세 수집 현황

> 군산 26건 무장애 상세 수집 완료 (2026-10-13, 100%).  
> 전국 1,003/9,629건(10.4%) 수집 완료; `01_collect_accessibility.py` 재실행으로 이어받기 가능합니다.  
> 군산 서비스 기준 무장애 여행 필터 즉시 적용 가능 상태입니다.

### 4. Foodservice 데이터 품질 이슈

> 전화번호(TELNO) 100% 결측, 반려동물 허용여부(PET_OUTIN_YN) 97.2% 결측.  
> 주소(LOCP_ADDR) 일부는 "전북특별자치도 군산시"만 기재 — 도로명 없음.

---

## E. 핵심 수치 요약 (발표용)

| 항목 | 수치 |
|------|------|
| 수집 데이터셋 수 | 4개 |
| 감사 대상 원천 레코드 합계 | 77,761건 (전국 TourAPI 49,613 + 전국 Accessibility 9,629 + 군산 Foodservice 18,404 + 군산 Pet 115) ※ 데이터셋별 scope 상이; 동일 장소 중복 포함; 고유 장소 수 아님 |
| 군산 서비스 대상 레코드 | TourAPI 115 + Accessibility 26 + Foodservice 5,975(활성) + Pet 115 = 6,231건 |
| 전국 레코드 (참고) | TourAPI 49,613 + Accessibility 9,629 + Foodservice 3,160,064(전국 전체) ※ Pet Tour는 전국 미수집 상태 |
| contentid 기반 직접 연결 확인 | 141쌍 (Accessibility 26 + Pet 115) |
| name+coordinate 간접 연결 | 51쌍 (TourAPI↔Foodservice) |
| 중복 레코드 | 0건 (전 데이터셋) |
| 좌표 범위 이상 | 0건 (전 데이터셋) |
| 무장애 상세 수집 완료율 | 군산 100% (26/26); 전국 10.4% (1,003/9,629) |
| 반려동물 정보 등록 장소 | 4건 (군산시 기준) |
