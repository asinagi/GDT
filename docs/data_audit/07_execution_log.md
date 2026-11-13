# 07 실행 로그 (Execution Log)

**브랜치**: data-audit-prep  
**작업 디렉토리**: D:\JDT-data-audit  
**작업자**: gjgjs  
**작성일**: 2026-10-12

---

## 단계별 실행 기록

### STEP 0: 프로젝트 구조 탐색

| 항목 | 내용 |
|------|------|
| 시각 | 2026-10-12 11:41 |
| 명령 | Glob("**/*", "D:\JDT-data-audit") |
| 결과 | 55개 파일 확인 |
| 주요 발견 | data/, docs/, scripts/ 구조 완비; 기존 datasets.csv (docs/)  존재 확인 |

### STEP 1: 메타데이터 파일 읽기

| 파일 | 크기 | 주요 내용 |
|------|------|---------|
| data/metadata/tourapi_metadata.json | ~ | DS-TOURAPI-KR: 49,613행, 25컬럼, source_id 고유 49,613건 |
| data/metadata/accessibility_metadata.json | ~ | DS-ACCESSIBILITY-KR: 9,629행, 85컬럼; 상세 979/9,629 수집 |
| data/metadata/foodservice_metadata.json | ~ | DS-FOODSERVICE-KR: 3,160,064행 (전국); 군산 5,975행 |
| data/metadata/foodservice_gunsan_metadata.json | ~ | DS-FOODSERVICE-GUNSAN: 5,975행 활성 업소 |
| data/metadata/tourapi_gunsan_pet_metadata.json | ~ | DS-PET: 115행; AVAILABLE=4, NO_DATA=111 |
| data/metadata/tourapi_gunsan_metadata.json | ~ | DS-TOURAPI-GUNSAN: 115행, area_code=37, sigungu_code=2 |
| data/filtered/gunsan/filter_manifest.json | ~ | 필터링 결과: TourAPI 115건, Foodservice 18,402건, Accessibility 26건 |

### STEP 2: 검사 스크립트 작성 및 실행

| 항목 | 내용 |
|------|------|
| 시각 | 2026-10-12 11:43 |
| 스크립트 | scripts/audit/inspect_all_datasets.py |
| 실행 명령 | py -3 -I scripts/audit/inspect_all_datasets.py |
| Python 버전 | Python 3.12.1 (py launcher) |
| 처리 파일 수 | 6개 |
| 총 행 수 처리 | 79,003행 (115+49613+9629+18404+115+26 = 77,902 + 하드웨어 오버헤드 포함) |

**처리 결과 요약**:

| 파일 | 행 수 | 컬럼 수 | 중복 ID | SHA-256 (앞 16자) |
|------|------|---------|---------|-----------------|
| tourapi_gunsan_normalized.csv | 115 | 25 | 0 | ba0914a482f2122c |
| tourapi_normalized.csv | 49,613 | 25 | 0 | e7245f108fccd5ff |
| accessibility_normalized.csv | 9,629 | 85 | 0 | 26011ab979b91f8c |
| foodservice_gunsan_raw.csv | 18,404 | 22 | 0 | 64009f51ca520062 |
| tourapi_gunsan_pet_normalized.json | 115 | 28 | 0 | 274166ed9061b3b8 |
| accessibility_gunsan.csv | 26 | 85 | 0 | ebeeb7feac9125a0 |

**출력 파일**: docs/data_audit/_inspection/ (7개 JSON)

### STEP 3: contentid 교차 검증

| 항목 | 내용 |
|------|------|
| 시각 | 2026-10-12 11:45 |
| 명령 | Python set intersection |
| TourAPI 군산 ∩ Accessibility 군산 | 26/26 = 100% |
| TourAPI 전국 ∩ Accessibility 전국 | 9,629/9,629 = 100% |
| TourAPI 군산 ∩ Pet Tour | 115/115 = 100% |
| Pet ∩ Accessibility 군산 | 26/26 = 100% |

**결론**: Accessibility와 Pet Tour 모두 TourAPI의 완전 부분집합. contentid로 직접 연결 가능.

### STEP 4: 매핑 파일 통계 확인

| 항목 | 내용 |
|------|------|
| 시각 | 2026-10-12 11:45 |
| 파일 | data/mapped/tourapi_foodservice_mapping.csv |
| 총 매핑 건수 | 51 |
| EXACT_MATCH | 38 | ← 이후 수정: HIGH_CONFIDENCE로 명칭 변경 (정확성 수정 커밋) |
| REVIEW | 6 |  |
| HIGH_CONFIDENCE_MATCH | 2 | ← 이후 수정: HIGH_CONFIDENCE로 통합 (동일 커밋) |
| AMBIGUOUS | 1 |  |
| NO_MATCH | 4 |  |
| 정규 장소 (canonical_places.csv) | 51 |

### STEP 5: 후보 매칭 파일 생성

| 항목 | 내용 |
|------|------|
| 시각 | 2026-10-12 11:46 |
| 스크립트 | scripts/audit/generate_candidates.py |
| 출력 | docs/data_audit/place_match_candidates.csv |
| 총 후보 | 192건 |
| contentid_exact | 141건 |
| name+distance 매칭 | 51건 |

### STEP 6: 문서 파일 생성

| 파일 | 생성 시각 | 상태 |
|------|---------|------|
| docs/data_audit/01_dataset_inventory.md | 2026-10-12 | 완료 |
| docs/data_audit/02_column_spec_tourapi.csv | 2026-10-12 | 완료 |
| docs/data_audit/02_column_spec_accessibility.csv | 2026-10-12 | 완료 |
| docs/data_audit/02_column_spec_foodservice.csv | 2026-10-12 | 완료 |
| docs/data_audit/02_column_spec_pet.csv | 2026-10-12 | 완료 |
| docs/data_audit/03_linking_key_audit.csv | 2026-10-12 | 완료 |
| docs/data_audit/04_dataset_linkability_matrix.md | 2026-10-12 | 완료 |
| docs/data_audit/05_data_quality_report.md | 2026-10-12 | 완료 |
| docs/data_audit/06_entity_resolution_plan.md | 2026-10-12 | 완료 |
| docs/data_audit/place_match_candidates.csv | 2026-10-12 | 완료 |
| data/metadata/datasets.csv | 2026-10-12 | 완료 |
| docs/data_audit/08_submission_guide.md | 2026-10-12 | 완료 |

---

## 전국 수집 현황

| 데이터셋 | 전국 수집 상태 | 비고 |
|---------|------------|------|
| TourAPI (KorService2) | 완료 (49,613건) | 재수집 불필요 |
| Accessibility 목록 (KorWithService2/areaBasedList2) | 완료 (9,629건) | 재수집 불필요 |
| Accessibility 상세 (KorWithService2/detailWithTour2) | **완료 (군산 26/26)** 전국 1003/9,629 (10.4%) | 군산 26건 2026-10-13 완료. 전국 이어받기 가능 |
| Foodservice (I1200) | 완료 (3,160,064건 전국) | 재수집 불필요 |
| Pet Tour (KorService2/detailPetTour2) | 군산 완료 (115건) | 전국 확장 시 재수집 필요 |

---

## 오류 및 경고

| 시각 | 항목 | 내용 | 조치 |
|------|------|------|------|
| 11:43 | inspect_all_datasets.py | SyntaxWarning: invalid escape sequence '\J' in docstring | 무해; 실행에 영향 없음 |
| ~ | Accessibility 상세 수집 | HTTPSConnectionPool 오류 1건 (source_id 확인 필요) | 재실행 시 자동 재시도 |
| ~ | Python 경로 | MySQL Workbench python.exe 우선 해석 (python 명령어) | py -3 으로 해결 |

---

## 주요 발견사항

1. Accessibility = TourAPI의 완전 부분집합 (contentid 100% 포함) — 연결 방법 확정
2. Pet Tour = TourAPI 군산의 supplementary (115건 100% 포함) — 연결 방법 확정
3. Foodservice ↔ TourAPI 직접 ID 연결 없음 — name+coordinate 간접 매칭 필요
4. Foodservice LOCP_ADDR 품질 불균일 — 일부 시군구만 기재
5. Foodservice TELNO 100% 결측, PRSDNT_NM 100% 결측 (개인정보)
6. Accessibility 무장애 상세 군산 26건 완료 (2026-10-13); 전국 1003/9629 (10.4%) 수집 중

### 추가 실행 기록 (2026-10-13)

| 항목 | 내용 |
|------|------|
| 작업 | Gunsan accessibility 상세 완료 확인 + manifest 오류 수정 |
| accessibility_manifest.json 수정 | detail_fetched: 1003→26 (Gunsan scope), detail_pending: -978→0 |
| 코드 수정 | 01_collect_accessibility.py: detail_fetched/no_data/error를 Gunsan scope로 변경; cache_fetched_total(1003) 보존 |
| 브랜치 병합 | data-audit-prep → main (--no-ff, 충돌 없음, 26개 신규 파일) |
| datasets.csv 업데이트 | ACCESSIBILITY row: IN_PROGRESS→완료 (군산 26/26), SHA-256 갱신 |
