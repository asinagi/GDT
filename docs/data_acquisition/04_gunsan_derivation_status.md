# 04 군산본 파생 상태 (Gunsan Derivation Status)

작성일: 2026-10-12  
프로젝트: D:\JDT — 군산시 당일여행 추천

---

## 원칙

> 전국 원본(data/raw/)은 수정하지 않는다.  
> 군산본은 전국 원본에서 파생된 별도 서비스 계층 필터 결과다.

---

## 1. TourAPI 군산 파생

### 파생 경로
```
data/raw/tourapi/tourapi_all.json
  (전국 49,613건, areacode 18종)
    │
    ├─ 필터: areacode == "37" AND sigungucode == "2"
    │
    └─→ data/filtered/gunsan/tourapi_gunsan.csv
          (군산 115건)
```

### 검증
| 항목 | 이전 군산 수집 | 전국 원본 필터 결과 | 일치 여부 |
|---|---:|---:|---|
| 행수 | 115건 | 115건 | ✅ |

- 이전 군산 전용 수집(`tourapi_gunsan_all.json`, 2026-10-06) 결과와 동일
- 전국 원본이 군산 원본의 완전한 상위 집합임을 확인

---

## 2. 무장애 관광정보 군산 파생

### 파생 경로
```
data/raw/accessibility/accessibility_list.json
  (전국 9,629건)
    │
    ├─ 필터: areacode == "37" AND sigungucode == "2"
    │
    └─→ data/filtered/gunsan/accessibility_gunsan.csv
          (군산 26건, 상세 포함)
```

### 상세 데이터 수집 상태
- 군산 26건: detailWithTour2 전부 수집 완료 (2026-10-12)
- 전국 8,603건: 미수집 (not_collected 상태로 정규화 CSV에 포함)

---

## 3. 식품접객업 군산 파생

### 파생 경로
```
data/raw/foodservice/foodservice_raw.csv
  (전국 3,160,064건)
    │
    ├─ 필터: LOCP_ADDR에 "군산시" 포함
    │
    └─→ data/filtered/gunsan/foodservice_gunsan.csv
          (군산 18,402건)
```

### 검증
- 전국 원본의 `LOCP_ADDR` 컬럼에서 "군산시" 포함 필터 적용
- 이전 군산 전용 파일 `foodservice_gunsan_raw.csv` (4.03MB) 는 영업 중 음식점만 포함한 더 좁은 범위
- 현재 `foodservice_gunsan.csv` (18,402건)는 폐업 포함 전체 군산 식품접객업소

---

## 4. 반려동물 군산 파생

### 현재 상태
```
data/raw/tourapi/tourapi_gunsan_all.json
  (군산 TourAPI 115건 contentid)
    │
    ├─ detailPetTour2 호출 (115건)
    │
    └─→ data/raw/tourapi/pet/pet_tour_gunsan_raw.json
          (115건 요청, 4건 AVAILABLE, 111건 NO_DATA)
```

군산 서비스에 사용 가능한 반려동물 동반 정보: **4건**

### 전국 파생 (미완료)
```
data/raw/tourapi/tourapi_all.json
  (전국 49,613건 contentid)
    │
    ├─ detailPetTour2 호출 (진행 중 — 약 51일 소요)
    │
    └─→ data/raw/tourapi/pet/nationwide/{contentid}.json
          (예상 AVAILABLE: ~1,700건)
            │
            ├─ 필터: contentid가 군산(areacode=37, sigungucode=2)에 속하는 것
            └─→ 군산 반려동물 파생본 (예상 ~10건)
```

---

## 파생 관계 요약

| 원천 | 전국 원본 | 군산 파생 | 파생 방법 |
|---|---|---:|---|
| TourAPI | 49,613건 | 115건 | areacode=37 AND sigungucode=2 |
| 무장애 (목록) | 9,629건 | 26건 | areacode=37 AND sigungucode=2 |
| 식품접객업 | 3,160,064건 | 18,402건 | LOCP_ADDR에 "군산시" 포함 |
| 반려동물 | 전국 수집 중 | 4건 (현재) | TourAPI 군산 contentid → detailPetTour2 |
