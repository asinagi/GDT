# 군산 무장애 음식점 데이터 검토 노트 (2026-11-13)

팀원 커밋 `580c55e`(main)와 `2915390`(브랜치 `haechan무장애-데이터(군산만)`)으로 들어온 파일 3개를 통합 전에 확인한 결과다. 파일은 올린 그대로 두었다. 이 데이터는 아직 데이터 계약(`data/contract/`)과 웹 UI(`data/export/ui/v0/`)에 들어가지 않는다.

## 파일과 중복 여부

| 파일 | 크기 | 내용 |
|---|---|---|
| `data/무장애데이터` | 97,829 B | JSON 배열 243건(확장자 없음, main에 먼저 올라옴) |
| `data/disabled_restaurant.json` | 97,828 B | 위 파일과 같은 243건. 바이트 차이는 끝 줄바꿈 1바이트뿐이다 |
| `data/disabled_restaurant_gunsan.csv` | 38,885 B | 같은 243건을 같은 순서로 펼친 표(UTF-8 BOM, 열 11개) |

- 두 JSON은 파싱 결과가 같다. CSV도 243행 모두 JSON과 값이 같다.
- 세 파일은 같은 데이터의 다른 형식이다. 팀원과 합의한 뒤 하나를 기준 파일로 정하고 나머지는 지우는 편이 좋다(확장자가 있는 `disabled_restaurant.json` 또는 CSV를 권장).

## 내용

- 열: `estbDate, faclInfId, faclLat, faclLng, faclNm, faclTyCd, lcMnad, salStaDivCd, salStaNm, wfcltDivCd, wfcltId`
- 열 이름으로 보아 한국사회보장정보원 장애인 편의시설 정보 API 응답으로 보인다. 출처·호출 조건·이용 허락 범위는 파일에 기록되어 있지 않다(팀원 확인 필요).
- 243건 모두 주소에 `군산시`가 있고, `wfcltId` 앞 5자리가 `45130`(군산시)이다. 모두 영업 중(`salStaNm=영업`), 시설 구분 `wfcltDivCd=17`이다.
- 업종: 일반음식점 203, 휴게음식점·제과점 39, 휴게음식점·제과점 등 1. 개설일 1999-10-23 ~ 2023-03-27.

## 품질 문제

| 항목 | 건수 | 처리 제안 |
|---|---|---|
| 좌표가 0, 0 | 56 | 좌표 없음으로 본다 |
| 좌표가 군산 범위 밖(위도 37.82·경도 127.51 등) | 3 | 좌표 없음으로 본다(억지 보정 금지) |
| `wfcltId`가 두 행에 같이 쓰임 | 7쌍 | `faclInfId`(243건 모두 고유)를 행 키로 쓴다 |
| 이름·주소가 모두 같은 행(`바다횟집`, 문화안길 11) | 1쌍 | 중복 후보로 표시 |
| 이름이 업종명·건물명(`일반음식점`, `소매점`, `○○빌딩`, `2종근,생` 등) | 48 | 장소 이름으로 쓰기 전에 검토 |

- 기존 식품접객업 정제본(`data/clean/foodservice.csv`, 5,975행)과 이름이 같은 곳은 67곳(이름이 하나뿐인 곳 60곳)이다. 식품접객업 주소가 시군구까지만 있어 주소로는 맞출 수 없다. 계약에 넣으려면 연결 규칙을 따로 정해야 한다.

## 확인 방법

```powershell
py -I -X utf8 -c "import json,csv; a=json.load(open('data/무장애데이터',encoding='utf-8')); b=json.load(open('data/disabled_restaurant.json',encoding='utf-8')); r=list(csv.DictReader(open('data/disabled_restaurant_gunsan.csv',encoding='utf-8-sig'))); print(len(a), a==b, len(r))"
```

기대 출력: `243 True 243`
