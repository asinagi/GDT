# 03 원본 스키마 스냅샷 (Raw Schema Snapshot)

작성일: 2026-10-12  
기준: 실제 수집된 데이터 응답 기준 (추측 없음)

---

## 1. TourAPI — `tourapi_all.json`

**형식:** JSON (`{"items": [...]}`)  
**authoritative raw:** `data/raw/tourapi/tourapi_all.json`  
**행수:** 49,613건 | **컬럼수:** 25

| 컬럼명 | 대표값 예시 | 설명 |
|---|---|---|
| contentid | "2568281" | 콘텐츠 고유 ID (TourAPI 전체 공통 키) |
| contenttypeid | "14" | 콘텐츠 유형 코드 |
| title | "갈비스토리" | 장소명 |
| addr1 | "전북특별자치도 군산시 ..." | 주소(도로명/지번) |
| addr2 | "" | 주소 상세 |
| areacode | "37" | 광역시도 코드 (37=전북) |
| sigungucode | "2" | 시군구 코드 (2=군산) |
| cat1 | "A05" | 대분류 코드 |
| cat2 | "A0502" | 중분류 코드 |
| cat3 | "A05020700" | 소분류 코드 |
| lclsSystm1 | "음식" | 새 분류체계 1단계 |
| lclsSystm2 | "한식" | 새 분류체계 2단계 |
| lclsSystm3 | "" | 새 분류체계 3단계 |
| mapx | "126.7148" | 경도 (WGS84) |
| mapy | "35.9680" | 위도 (WGS84) |
| mlevel | "6" | 지도 레벨 |
| tel | "063-000-0000" | 전화번호 |
| zipcode | "54000" | 우편번호 |
| firstimage | "http://..." | 대표 이미지 URL |
| firstimage2 | "http://..." | 대표 이미지 썸네일 URL |
| cpyrhtDivCd | "Type1" | 저작권 구분 코드 |
| createdtime | "20200101000000" | 최초 등록일시 (YYYYMMDDHHMMSS) |
| modifiedtime | "20231215143000" | 최종 수정일시 |
| lDongRegnCd | "4560000000" | 법정동 지역 코드 |
| lDongSignguCd | "4560100000" | 법정동 시군구 코드 |

---

## 2. 무장애 관광정보 목록 — `accessibility_list.json`

**형식:** JSON (`{"items": [...]}`)  
**authoritative raw:** `data/raw/accessibility/accessibility_list.json`  
**행수:** 9,629건 | **컬럼수:** 25

TourAPI와 동일한 25개 컬럼 구조 (동일 areaBasedList2 endpoint 사용).

| 컬럼명 | 비고 |
|---|---|
| contentid | KorService2 contentid와 공유 가능 — 추후 매핑 확인 필요 |
| contenttypeid | — |
| title | — |
| addr1, addr2 | — |
| areacode, sigungucode | 지역 코드 |
| cat1, cat2, cat3 | 분류 코드 |
| lclsSystm1~3 | 새 분류체계 |
| mapx, mapy | 좌표 (WGS84) |
| mlevel | — |
| tel | — |
| zipcode | — |
| firstimage, firstimage2 | — |
| cpyrhtDivCd | — |
| createdtime, modifiedtime | — |
| lDongRegnCd, lDongSignguCd | 법정동 코드 |

### 무장애 상세 — `details/{contentid}.json`

**형식:** JSON (개별 파일, contentid 기준)  
**보유 건수:** 1,003건 / 전체 9,629건  
**컬럼수:** 29

| 컬럼명 | 설명 |
|---|---|
| contentid | 목록과 연결 키 |
| parking | 주차장 접근성 |
| publictransport | 대중교통 접근성 |
| route | 접근로 |
| ticketoffice | 매표소 |
| promotion | 홍보물 |
| wheelchair | 휠체어 |
| exit | 출입구 |
| elevator | 엘리베이터 |
| restroom | 화장실 |
| auditorium | 관람석 |
| room | 객실 |
| handicapetc | 장애인 기타 |
| braileblock | 점자블록 |
| helpdog | 안내견 |
| guidehuman | 안내인력 |
| audioguide | 오디오가이드 |
| bigprint | 큰 활자 |
| brailepromotion | 점자홍보물 |
| guidesystem | 유도안내시스템 |
| blindhandicapetc | 시각장애 기타 |
| signguide | 수어안내 |
| videoguide | 영상안내 |
| hearingroom | 청각장애용 객실 |
| hearinghandicapetc | 청각장애 기타 |
| stroller | 유모차 |
| lactationroom | 수유실 |
| babysparechair | 보조의자 |
| infantsfamilyetc | 영유아가족 기타 |

---

## 3. 식품접객업 — `foodservice_raw.csv`

**형식:** CSV (CP949 인코딩)  
**authoritative raw:** `data/raw/foodservice/foodservice_raw.csv`  
**행수:** 3,160,064건 | **컬럼수:** 22  
**주의:** 첫 컬럼명 `CNS_NO`가 CP949 BOM으로 인해 `癤풪CNS_NO`로 읽힘 — 원본 특성

| 컬럼명 (실제) | 대표값 예시 | 설명 |
|---|---|---|
| CNS_NO (BOM포함) | "1234567" | 지정번호 |
| BSSH_NM | "OO식당" | 업소명 |
| PRSDNT_NM | "홍길동" | 대표자명 |
| INDUTY_NM | "일반음식점" | 업종명 |
| PRMS_DT | "20200101" | 허가일자 |
| LOCP_ADDR | "전북 군산시 ..." | 소재지 주소 |
| TELNO | "063-xxx-xxxx" | 전화번호 |
| INSTT_NM | "군산시" | 관할기관명 |
| HG_LV | "1" | 위생등급 |
| ASGN_GIGAN_FROM | "20200101" | 지정기간 시작 |
| ASGN_GIGAN_TO | "20221231" | 지정기간 종료 |
| PART_GBN | "업종구분" | 업종 구분 |
| JOIN_YMD | "20200601" | 가입일자 |
| APPT_YMD | "20200601" | 지정일자 |
| CALC_YMD | "20221231" | 산정일자 |
| CLSBIZ_DT | "" | 폐업일자 (비어있으면 영업중) |
| SITE_X | "126.714" | 경도 (WGS84 추정) |
| SITE_Y | "35.968" | 위도 (WGS84 추정) |
| LAST_UPDT_DTM | "20231201000000" | 최종 수정일시 |
| CRET_DTM | "20200101000000" | 생성일시 |
| BSN_LCNS_LEDG_NO | "전북-001-2020" | 사업허가대장번호 |
| PET_OUTIN_YN | "Y" | 반려동물 출입가능 여부 |

---

## 4. 반려동물 동반 — `pet_tour_gunsan_raw.json`

**형식:** JSON  
**authoritative raw:** `data/raw/tourapi/pet/pet_tour_gunsan_raw.json`  
**수집 범위:** 군산 115건 (전국 수집 미완)  
**AVAILABLE 건수:** 4건 | **컬럼수:** 9 (AVAILABLE 항목 기준)

| 컬럼명 | 대표값 예시 | 설명 |
|---|---|---|
| contentid | "2605528" | TourAPI contentid |
| acmpyTypeCd | "전구역 동반가능" | 동반 유형 코드 |
| acmpyPsblCpam | "전 견종 동반 가능" | 동반 가능 반려동물 |
| acmpyNeedMtr | "목줄 착용" | 동반 필요사항 |
| etcAcmpyInfo | "맹견의 경우 입마개 착용..." | 기타 동반 안내 |
| relaAcdntRiskMtr | "" | 관련 사고위험 사항 |
| relaPosesFclty | "" | 관련 보유시설 |
| relaFrnshPrdlst | "" | 관련 구비물품 목록 |
| relaPurcPrdlst | "" | 관련 구매물품 목록 |
| relaRntlPrdlst | "" | 관련 렌탈물품 목록 |

**JSON 래퍼 구조:**
```json
{
  "source": "Korea Tourism Organization TourAPI",
  "endpoint": "detailPetTour2",
  "area": "gunsan",
  "requested_count": 115,
  "available_count": 4,
  "no_data_count": 111,
  "items": [{"contentid": "...", "status": "AVAILABLE|NO_DATA|FAILED", "raw": {...}|null}]
}
```

### 전국 수집 예정 스키마
`scripts/acquisition/collect_pet_nationwide.py` 실행 시:
- `data/raw/tourapi/pet/nationwide/{contentid}.json` — 각 AVAILABLE 항목 원본 (위 9개 컬럼)
- `data/raw/tourapi/pet/nationwide/pet_cache.json` — checkpoint
- `data/raw/tourapi/pet/nationwide/pet_manifest.json` — 수집 현황
