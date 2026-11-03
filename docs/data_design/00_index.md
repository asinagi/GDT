# JDT 데이터 설계 문서 목록

**프로젝트**: JDT — 군산시 당일여행 추천 시스템  
**작성일**: 2026-10-13  
**브랜치**: main  
**목적**: 4종 원천 데이터의 컬럼 명세, 통합 설계 원칙, Entity Resolution 결과 정리

---

## 원천별 컬럼 명세

| 파일 | 내용 |
|------|------|
| [01_tourapi_column_spec.md](01_tourapi_column_spec.md) | TourAPI 25컬럼 명세 (전국 49,613건 / 군산 115건) |
| [02_accessibility_column_spec.md](02_accessibility_column_spec.md) | Accessibility 85컬럼 명세 (전국 9,629건 / 군산 26건) |
| [03_foodservice_column_spec.md](03_foodservice_column_spec.md) | Foodservice 22컬럼 명세 (군산 18,404건 원시 / 5,975건 활성) |
| [04_pet_column_spec.md](04_pet_column_spec.md) | Pet Tour 28컬럼 명세 (군산 115건) |

## 통합 설계

| 파일 | 내용 |
|------|------|
| [05_integrated_4source_column_spec.md](05_integrated_4source_column_spec.md) | 데이터셋 카탈로그 11컬럼 + 통합 장소 레코드 설계 |
| [06_integration_purpose_and_principles.md](06_integration_purpose_and_principles.md) | 통합 목적과 기본 원칙 |
| [07_identifier_and_pk_rules.md](07_identifier_and_pk_rules.md) | 식별자와 PK 통합 규칙 |
| [08_linking_key_integration_rules.md](08_linking_key_integration_rules.md) | K1~K5 연결키별 통합 방법 |
| [09_integrated_table_design.md](09_integrated_table_design.md) | 통합 테이블 설계 (논리 ERD) |
| [10_integration_processing_flow.md](10_integration_processing_flow.md) | 통합 처리 흐름 |
| [11_data_quality_and_limitations.md](11_data_quality_and_limitations.md) | 데이터 품질이 결과에 미치는 영향 |

## 제출용

| 파일 | 내용 |
|------|------|
| [12_notion_submission_summary.md](12_notion_submission_summary.md) | **Notion 복붙용 최종 요약** (교수님 제출용) |
| [13_data_contract_v1.md](13_data_contract_v1.md) | 데이터 계약 v1.0.1: 연결키·식별자·매칭 상태·조건 상태·지식그래프 관계, 계약 산출물 `data/contract/` (2026-11-02, 개정 2026-11-03) |

## CSV 컬럼 명세

| 파일 | 내용 |
|------|------|
| [columns/tourapi_columns.csv](columns/tourapi_columns.csv) | TourAPI 컬럼 상세 CSV |
| [columns/accessibility_columns.csv](columns/accessibility_columns.csv) | Accessibility 컬럼 상세 CSV |
| [columns/foodservice_columns.csv](columns/foodservice_columns.csv) | Foodservice 컬럼 상세 CSV |
| [columns/pet_columns.csv](columns/pet_columns.csv) | Pet Tour 컬럼 상세 CSV |
| [columns/integrated_columns.csv](columns/integrated_columns.csv) | 통합 장소 레코드 컬럼 설계 CSV |

---

## 핵심 수치 요약

| 데이터셋 | 전국 원본 | 군산 | 컬럼 수 | 고유 식별자 |
|---------|---------|------|---------|-----------|
| TourAPI | 49,613행 | 115행 | 25 | `source_id` (=contentid) |
| Accessibility | 9,629행 | 26행 | 85 | `source_id` (=contentid) |
| Foodservice | 3,160,064행 | 18,404행 원시 / 5,975행 활성 | 22 (raw) | `BSN_LCNS_LEDG_NO` |
| Pet Tour | 군산만 수집 | 115행 | 28 | `contentid` |

## Entity Resolution 결과 (최신)

| 상태 | 건수 | 방법 |
|------|------|------|
| CONFIRMED | **141** | contentid 직접 일치 |
| HIGH_CONFIDENCE | **40** | 이름+좌표 heuristic |
| REVIEW | **6** | 수동 검토 필요 |
| NO_MATCH | **4** | 연결 대상 없음 |
| AMBIGUOUS | **1** | 복수 후보 |
| **합계** | **192** | |

---

근거 원본: `data/metadata/datasets.csv`  
근거 audit: `docs/data_audit/`  
근거 코드: `scripts/audit/`
