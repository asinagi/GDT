# 10 통합 처리 흐름

**작성일**: 2026-10-13

> **S2-B2(2026-11-04) 현황**: 이 문서는 2026-10-13 기준 흐름이다. 공식 장소 마스터는 `data/contract/places.csv`(원천 연결 `place_source_links.csv`, 휴리스틱 후보 `match_candidates.csv`)이며 `scripts/contract/contract_data.py`로 읽는다. 아래의 `data/mapped/canonical_places.csv`와 `tourapi_foodservice_mapping.csv`는 사람 승인 없는 병합 47건이 든 구형 산출물로, 감사·호환용 LEGACY다(`docs/data_design/13_data_contract_v1.md` 10장).

---

## 전체 흐름

```
[1] 전체 Raw 수집
    ├── TourAPI 전국 (KorService2/areaBasedList2)
    │   └── data/raw/tourapi/tourapi_all.json  [완료]
    ├── Accessibility 전국 목록 (KorWithService2/areaBasedList2)
    │   └── data/raw/accessibility/accessibility_list.json  [완료]
    ├── Accessibility 상세 (KorWithService2/detailWithTour2)
    │   └── data/raw/accessibility/detail_cache.json  [군산 완료 / 전국 10.4%]
    ├── Foodservice 전국 (I1200 파일)
    │   └── data/raw/foodservice/  [완료]
    └── Pet Tour 군산 (KorService2/detailPetTour2)
        └── data/raw/tourapi/pet/  [군산 완료]
↓

[2] 원본 보존
    Raw 파일 수정 금지
    scripts/accessibility/01_collect_accessibility.py (checkpoint/resume)
↓

[3] Dataset Inventory 작성
    data/metadata/datasets.csv (11컬럼, 4행)
    scripts/audit/inspect_all_datasets.py
↓

[4] 컬럼 및 결측 검사
    docs/data_audit/_inspection/*.json (7개)
    각 데이터셋별 null_ratio, sha256, row_count 기록
↓

[5] K1~K5 연결키 검사
    docs/data_audit/03_linking_key_audit.csv
    area_code/sigungu_code(K1), latitude/longitude(K2),
    address(K3), created_time(K4), normalized_category(K5)
↓

[6] 군산 subset 생성
    data/filtered/gunsan/tourapi_gunsan.csv    [115건]
    data/filtered/gunsan/accessibility_gunsan.csv  [26건, 26/26 fetched]
    scripts/tourapi/05_filter_gunsan.py 등
↓

[7] 정규화 (문자열/주소/좌표)
    data/normalized/tourapi_normalized.csv
    data/normalized/accessibility_normalized.csv
    data/normalized/foodservice_gunsan_normalized.csv
    data/normalized/tourapi_gunsan_pet_normalized.json
↓

[8] contentid exact match (TourAPI ↔ Accessibility/Pet)
    Python set intersection 검증
    TourAPI ↔ Accessibility: 9,629건 전국 / 26건 군산 100%
    TourAPI ↔ Pet:           115건 군산 100%
    → CONFIRMED 141건
↓

[9] Foodservice candidate matching
    TourAPI food 카테고리 53건 대상
    이름 완전일치+거리≤30m → HIGH_CONFIDENCE 38건
    이름 유사도≥0.75+거리≤5m → HIGH_CONFIDENCE 2건
    이름 유사+거리<60m → REVIEW 6건
    동명이소 등 → AMBIGUOUS 1건
    기준 미충족 → NO_MATCH 4건
    scripts/mapping/01_map_tourapi_foodservice.py
    data/mapped/tourapi_foodservice_mapping.csv
↓

[10] 매칭 후보 통합
     docs/data_audit/place_match_candidates.csv (192건)
     CONFIRMED=141 / HIGH_CONFIDENCE=40 / REVIEW=6 / NO_MATCH=4 / AMBIGUOUS=1
     scripts/audit/generate_candidates.py
↓

[11] Place Master 준비 (설계안 — 미구현)
     place_id 생성
     canonical_places.csv 확장
     현재: data/mapped/canonical_places.csv (51건 Foodservice 매핑용)
↓

[12] 향후 Knowledge Graph (미구현)
     장소 노드, 속성 엣지, 관계 엣지
```

---

## 단계별 산출물 파일

| 단계 | 파일 경로 | 상태 |
|------|---------|------|
| Raw 수집 | `data/raw/**` | 완료 (Acc 전국 10.4%) |
| Dataset Inventory | `data/metadata/datasets.csv` | 완료 |
| 검사 결과 | `docs/data_audit/_inspection/*.json` | 완료 |
| K1~K5 검사 | `docs/data_audit/03_linking_key_audit.csv` | 완료 |
| 군산 필터 | `data/filtered/gunsan/*.csv` | 완료 |
| 정규화 | `data/normalized/*.csv,*.json` | 완료 |
| contentid 매치 | `docs/data_audit/place_match_candidates.csv` | 완료 |
| Foodservice 매핑 | `data/mapped/tourapi_foodservice_mapping.csv` | 완료 (S2-B2부터 LEGACY, 공식 후보는 `data/contract/match_candidates.csv`) |
| Place Master | `data/contract/places.csv` (공식, S2-B1) · 구형 `data/mapped/canonical_places.csv`(LEGACY, 51건) | 공식 6,481곳(병합 전, 미승인 병합 0) |
| Knowledge Graph | — | 미구현 |

---

근거 코드: `scripts/` 하위 전체  
근거 audit: `docs/data_audit/07_execution_log.md`
