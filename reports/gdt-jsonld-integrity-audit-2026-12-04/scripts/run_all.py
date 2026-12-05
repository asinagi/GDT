"""감사 전체를 순서대로 다시 돌리고, 검사 결과표(checks/verification_results.md)와 이슈 대장(evidence/issue_register.csv)을 만든다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/run_all.py
읽기 전용 원칙: 저장소의 원천·정제·계약·RDF·어휘표·뷰어는 읽기만 한다. 쓰는 곳은 이 감사 폴더(evidence/, checks/, _cache/)뿐이다.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _common import AUD, CHECKS, EVID, ROOT, env_info, load_check, sha256, write_csv  # noqa: E402

ORDER = ["audit_inventory", "audit_rdf_integrity", "audit_source_values", "audit_mapping", "audit_foodservice_rows", "audit_linkage",
         "audit_viewer_claims"]
TITLE = {"audit_inventory": "§1 입력 스냅숏 목록·해시", "audit_rdf_integrity": "§5 P1-A RDF 해석·IRI·자료형·참조 무결성",
         "audit_source_values": "§3 P0-B 원천 → 정제 → RDF 값 대조", "audit_mapping": "§2 P0-A 매핑어휘표 79행 ↔ 실제 RDF",
         "audit_foodservice_rows": "§4 P0-C 식품접객업 18,404 ↔ 18,402", "audit_linkage": "§6 P1-B 연결 유형·동일성 후보 47쌍",
         "audit_viewer_claims": "§7 P2 12-04 뷰어 수치·문구"}
CMD = "py -3.12 -X utf8 reports/gdt-jsonld-integrity-audit-2026-12-04/scripts/{}.py"

# ───────── 이슈 대장(감사 결론). 각 항목은 근거 검사 ID·증거 파일을 가리킨다 ─────────
I = []


def issue(iid, pri, area, title, finding, count, denom, checks, evidence, typ, fix, rec, action):
    I.append({"issue_id": iid, "priority": pri, "area": area, "title": title, "finding": finding, "count": count, "denominator": denom,
              "check_ids": checks, "evidence": evidence, "type": typ, "fix_location": fix, "recommendation": rec, "action_class": action})


GEN = "scripts/jsonld/mapping_graph.py"
WB = "docs/data_design/GDT_매핑어휘표.xlsx"
issue("ISS-01", "P0", "P0-B 원천 대조(어휘표 밖)", "축제 이벤트의 기간·설명·장소가 공식 원천 없이 TourAPI 출처로 진술됨",
      "event/time_travel·event/jjamppong의 schema:startDate·endDate·description·location 8값, event/beer_blues·cherry_night의 schema:location 2값, "
      "4개 이벤트의 이모지(schema:disambiguatingDescription) 4값. 입력 data/festivals/gunsan_festivals.csv의 note가 ‘기간·설명: popup.html 시안(커밋 30edcfe)’·‘기간 미확인’이고, "
      "prov:wasDerivedFrom이 가리키는 TourAPI 원천 항목에는 기간·설명·행사장 필드가 없다. 생성기 manifest 정책 문구는 ‘실제 입력된 시작/종료 날짜’라고 적었다.",
      14, "축제 값 20(4행×5열, 빈 값 6)", "OUT-FEST-FACT, OUT-FEST-PROV", "evidence/source_value_checks.csv (check_id=OUT-FEST-FACT)",
      "데이터 공백 + 생성기 로직 오류(출처 오표기)", f"data/festivals/gunsan_festivals.csv; {GEN}:306-323(축제 블록)",
      "공식 원천(TourAPI 행사 상세 eventstartdate·eventenddate·eventplace 또는 군산시 공고)을 붙이기 전까지 날짜·설명·장소를 그래프에서 빼거나, 출처를 화면 시안 산출물로 바꾸고 미검증 상태를 함께 진술한다. 이모지는 화면용이므로 그래프에서 뺀다.",
      "수정 필요(원천 확보 전 진술 중단)")
issue("ISS-02", "P1", "P0-A 매핑어휘표", "어휘표 O열(그래프 반영) ‘미반영’인데 실제로 생성된 19행",
      "엑셀 6·7·13·14·26·36·42·47·64·66·71·72·77·78·79·81·82·83·85행. 19행 모두 설계 어휘대로 생성됐고 원천 값과 일치(불일치 0). 어휘표 파일이 생성기보다 먼저 저장됨(같은 커밋 11d81ff).",
      19, "O열이 반영됨·미반영인 46행(번호 79행 중)", "MAP-05, MAP-06, MAP-11", "evidence/mapping_discrepancies.csv",
      "날짜·버전 차이(어휘표 기재 미갱신)", f"{WB} › 매핑어휘표 O열 해당 19행", "O열을 ‘반영됨’으로 고치고 비고에 생성 경로·건수를 적는다. 생성기는 그대로 둔다.", "수정 필요(문서)")
issue("ISS-03", "P1", "P0-A / P1-A", "schema:postalCode를 장소에 직접 진술(설계는 PostalAddress 노드)",
      "TourAPI 장소 329곳. 어휘표 4행 비고는 ‘주소를 PostalAddress 노드로 만들 때 붙는다’인데 생성기는 장소에 직접 붙인다. schema:postalCode 정의역(PostalAddress 등)에 Place가 없다.",
      329, "TourAPI 장소 330", "RDF-23, T-ZIP, MAP(6행)", "evidence/rdf_integrity_findings.csv; evidence/mapping_discrepancies.csv",
      "생성기 로직(설계 경로와 다름)", f"{GEN}:162; {WB} 6행", "PostalAddress 노드를 만들지, 장소 직접 진술을 유지하고 어휘표 비고를 고칠지 팀이 정한 뒤 한쪽을 고친다.", "결정 후 수정")
issue("ISS-04", "P1", "P0-B 원천 대조(어휘표 밖)", "무장애 음식점(보조 원천) 21곳의 분류가 K5 규칙과 다름",
      "faclTyCd ‘휴게음식점·제과점’(20)·‘휴게음식점·제과점 등’(1)인 21곳이 kogdt:food(일반음식점 개념)로 일괄 분류됨. 식품접객업 K5 규칙은 휴게음식점 → cafe_or_snack, 제과점영업 → bakery.",
      21, "보조 원천 장소 129", "OUT-BF-CAT", "evidence/source_value_checks.csv (check_id=OUT-BF-CAT)", "생성기 로직 오류",
      f"{GEN}:294-296", "원천 코드가 휴게음식점과 제과점을 한데 묶어 카페/제과 중 하나를 자동으로 고를 수 없다. 상위 개념(예: 음식점 아래 ‘휴게·제과’) 또는 원천 세부 코드 확보 후 분류한다.",
      "결정 후 수정")
issue("ISS-05", "P1", "P1-A RDF", "무장애 음식점 129곳 좌표에 좌표계 상태(crsStatus) 없음",
      "다른 원천은 좌표마다 declared_wgs84·assumed_wgs84_unverified를 붙이는데 보조 원천 129곳만 없다. 좌표 문자열도 반올림 규칙 없이 실수 변환 값 그대로.",
      129, "좌표 있는 장소 6,601", "RDF-22, OUT-BF-CRS, OUT-BF-LAT/LNG", "evidence/rdf_integrity_findings.csv", "생성기 로직 오류",
      f"{GEN}:300-301", "kogdt:crsStatus assumed_wgs84_unverified를 붙이고(원천 좌표계 선언 없음), 소수 자릿수 규칙을 다른 원천과 맞춘다.", "수정 필요")
issue("ISS-06", "P2", "P0-A 매핑어휘표", "보조 원천(무장애 음식점) 데이터셋이 어휘표·카탈로그에 없음",
      "dataset/BARRIERFREE-GUNSAN 노드는 publisher 없이 이름만 있고 data/metadata/datasets.csv에 없다. 어휘표에 이 원천의 행이 없다. 선별 규칙(243 → 129)은 recommender.py 도우미로 정해지며 이 감사에서 그대로 재현됨.",
      129, "보조 원천 243행", "OUT-BF-SEL, MAP-03", "evidence/source_value_checks.csv (OUT-BF-SEL)", "어휘표 기재 누락",
      f"{WB}; data/metadata/datasets.csv; {GEN}:281-305", "어휘표에 데이터셋 제목 행과 faclInfId·faclNm·lcMnad·faclLat·faclLng·faclTyCd 행, 선별 규칙을 적고 카탈로그에 등록한다.", "수정 필요(문서)")
issue("ISS-07", "P2", "P0-A / P1-A", "주차장 데이터셋 기준일을 장소의 schema:dateModified로 진술",
      "176곳 모두 2026-04-17(데이터기준일자). 어휘표 66행 비고도 ‘데이터셋 수준 값’. schema:dateModified 정의역(CreativeWork·DataFeedItem) 밖.",
      176, "주차장 176", "K-DATE, RDF-23, MAP(72행)", "evidence/rdf_integrity_findings.csv", "미확정(의미)", f"{GEN}:180; {WB} 72행",
      "dataset/PARKING-GUNSAN-20260417 노드에 dcterms:modified로 옮기는 안을 검토한다.", "결정 후 수정")
issue("ISS-08", "P2", "P0-A 매핑어휘표", "어휘표 비고의 ‘그래프:’ 문장과 실제가 다른 3행",
      "25행(무장애 상세 28항목)·65행(주차 운영시간): 비고 ‘그래프: 현재 그래프에 있음’이나 설계 어휘(amenityFeature·openingHoursSpecification)는 없고 조건 판정(756·176)으로만 반영(무장애 판정 전체 2,016 중 1,260은 24행 상세 미수집). 35행(acmpyTypeCd): 설계 비고 ‘MET만 amenityFeature로 파생’인데 MET 4곳에도 없음.",
      3, "번호 79행", "MAP-08", "evidence/mapping_discrepancies.csv", "어휘표 기재 오류(25·65) · 생성기 로직(35, 일부 미구현)", f"{WB} 25·35·65행 R열",
      "25·65행 비고를 ‘설계 어휘는 없음, 조건 판정으로만 반영’으로 고친다. 35행은 파생할지 팀이 정한다.", "수정 필요(문서) / 결정 후 수정(35행)")
issue("ISS-09", "P2", "P0-A 매핑어휘표", "생성기 manifest의 held_rules가 실제 생성 상태와 다른 7행",
      "엑셀 25·35·46·49·61·65행은 ‘보류’로 적혔지만 생성됨, 86행(retrieved_at)은 보류 아님인데 생성 안 됨(정밀도 메모로 의도적). held_rules는 검토상황 열을 옮긴 목록으로 보인다.",
      7, "번호 79행", "MAP-10", "evidence/mapping_generator_manifest_compare.csv", "생성기 로직(자기 기술 오류)", f"{GEN}(manifest held_rules 작성부)",
      "held_rules를 실제 생성 여부로 만들거나 이름을 ‘review_flagged_rows’로 바꾼다.", "수정 필요")
issue("ISS-10", "P2", "P1-A RDF", "장소 5곳이 schema:Event·TouristTrip이면서 장소 속성을 가짐 + 축제 이벤트 노드와 연결 없음",
      "place/tourapi/* 5곳(행사 4·코스 1)이 kogdt:Place이면서 schema:Event/TouristTrip — 주소·좌표·전화가 schema 정의역 밖. 축제 event/* 4노드는 같은 TourAPI 레코드에서 나왔지만 장소 노드와 잇는 술어가 없다(생성기 309행의 장소 IRI 변수 미사용).",
      9, "장소 6,610 · 이벤트 8", "RDF-09, RDF-10, RDF-23", "evidence/rdf_integrity_findings.csv", "생성기 로직", f"{GEN}:306-323; 어휘표 ‘클래스 매핑’ NOT_PLACE",
      "이벤트 노드와 장소 노드를 schema:location 또는 kogdt:about으로 잇거나 하나로 합칠지 정한다. kogdt:Place ⊑ schema:Place 선언(보류 중)과 함께 정리.", "결정 후 수정")
issue("ISS-11", "P2", "P1-A RDF", "kogdt:Place가 prov:Entity로 선언되지 않아 prov:wasDerivedFrom 6,614트리플이 PROV 정의역 밖",
      "온톨로지에 kogdt:Place ⊑ prov:Entity(또는 schema:Place)가 없다(보류). 추론기를 돌리면 장소가 prov:Entity로 분류된다 — 모순은 아니나 의도 확인 필요.",
      6614, "prov:wasDerivedFrom 44,951", "RDF-23", "evidence/rdf_domain_range.csv", "미확정(온톨로지 선언)", f"{GEN}:330-350(어휘 선언부)",
      "kogdt:Place rdfs:subClassOf prov:Entity를 선언하거나, 장소 대신 원천 레코드에만 wasDerivedFrom을 둔다.", "결정 후 수정")
issue("ISS-12", "P2", "P1-A RDF", "skos:notation에 구 접두어 ‘JDT:’ 문자열 17개", "K5 개념 17개의 notation이 ‘JDT:food’ 형태(접두어는 kogdt로 바뀜). 생성기는 계약 k5_skos_concept_id 값을 그대로 notation에 넣는다(IRI는 접두어를 뗀 concept/food) — 생성기 오류가 아니라 계약 ID 표기가 구 접두어를 유지한 것.",
      17, "skos:notation 86", "RDF-14", "evidence/rdf_integrity_findings.csv", "날짜·버전 차이(계약 ID 표기)", f"{GEN}:230(계약 값 그대로); data/contract(k5_skos_concept_id)", "계약 ID를 바꿀지 팀이 정한다. 유지하면 ‘notation은 계약 코드 문자열이며 IRI 접두어가 아님’을 어휘표에 적는다.", "결정 후 수정")
issue("ISS-13", "P2", "P1-A RDF", "SHACL 형상 검증 불가", "저장소에 SHACL 형상 파일이 없고 pyshacl도 없다. 이 감사는 어휘표 정의역·치역 규칙으로 대신 검사했다.",
      "", "", "RDF-26", "checks/audit_rdf_integrity.json", "미확정(검증 수단 없음)", "(새 파일) 형상 정의", "어휘표 79행·계약 규칙을 SHACL 형상으로 옮겨 CI에서 돌린다.", "수정 필요(도구)")
issue("ISS-14", "P2", "P1-B 연결", "동일성 후보 거리(distanceM)가 그래프 좌표가 아니라 원천 좌표로 계산됨",
      "47쌍 모두 원천 좌표(반올림 전) 하버사인을 0.1 m로 반올림한 값과 같다. 그래프 좌표(소수 6자리)로 재면 25쌍이 0.1 m 단위에서 다르고 최대 0.12 m. 판단에는 영향 없음.",
      25, 47, "LNK-06, LNK-06b", "evidence/match_candidates_47_review.csv", "생성기 로직(계산 근거 미기재)", "data/contract/match_candidates.csv 생성부",
      "후보 노드에 거리 산출 좌표(원천)와 방법을 진술한다. 공간 관계(8,499)는 그래프 좌표 기준이라 두 계산 근거가 다르다는 것도 적는다.", "수정 필요(기술)")
issue("ISS-15", "P2", "P1-B 연결", "ambiguous=true 1건의 근거(2순위 후보)가 계약에 없음",
      "a59e81269264c1ff(새만금횟집): legacy_method ‘2nd_score=100’. 같은 이름 식품접객업이 500 m 안에 2곳. 47쌍 목록만으로는 판단을 재현할 수 없다.",
      1, 47, "LNK-10", "evidence/match_candidates_47_review.csv", "미확정", "data/contract/match_candidates.csv", "2순위 후보 레코드 ID를 후보 기록에 남긴다.", "수정 필요(기록)")
issue("ISS-16", "P2", "P0-C 식품접객업", "식품접객업 원천 추출 조건과 필터 기록 조건이 다름(18,404 vs 18,402)",
      "원천 추출(커밋 950a547)은 주소 또는 기관명(INSTT_NM)에 ‘군산시’, 필터 기록은 주소만. 차이 2건(2008001002180781 주소 경기도 성남시 수정구, 2020001000468284 주소 전북특별자치도 완주군; 둘 다 기관명 군산시)은 모두 폐업으로 정제에서 빠져 그래프 영향 없음. 단 정제 규칙(scripts/clean/03_clean_foodservice.py)은 군산 원천 18,404를 입력으로 쓰고 주소 범위 규칙이 없어, 두 행이 빠진 것은 폐업이었기 때문이다(FS-14, 잠재 위험).",
      2, "18,404", "FS-03, FS-05, FS-06, FS-10, FS-11, FS-14", "evidence/foodservice_row_difference.csv", "날짜·버전 차이(추출 조건 기록 불일치)",
      "data/filtered/gunsan/filter_manifest.json; 수집 문서; scripts/clean/03_clean_foodservice.py", "두 조건을 문서에 함께 적는다. 정제 규칙에 주소 범위(소재지 주소에 군산시) 규칙을 둘지 팀이 정한다. 이번 데이터는 고치지 않는다(영향 0).", "수정 필요(문서) / 결정 후 수정(정제 규칙)")
issue("ISS-17", "P2", "P0-B 원천 대조", "무장애 관측 raw_value가 원문 줄바꿈을 공백으로 바꿈",
      "4건(1985787 exit, 2866984·3355966·988466 restroom). N1·N2 규칙상 허용 변환이지만 항목 구분 정보가 관측값에서 사라진다.", 4, 756, "A-OBS",
      "evidence/source_value_checks.csv (A-OBS)", "기록(허용 변환)", "data/contract/condition_observations.csv 생성부", "원문 보존이 목적이면 줄바꿈을 유지한다.", "기록만")
issue("ISS-18", "P2", "P0-B 원천 대조", "주차장 ‘원천’은 제공된 정규화 파일 — 포털 원본 대조 불가",
      "저장소에 공영주차장 포털 원본이 없고 data/normalized/parking_gunsan_normalized.csv(루트 사본과 같은 바이트)가 최초 입력이다. 원본 → 제공 파일 단계는 NOT_VERIFIED.",
      176, 176, "K-*, INV-02", "evidence/file_manifest.csv", "데이터 공백", "(수집 단계)", "포털 원본 파일과 내려받은 날짜를 보관한다.", "기록만")
issue("ISS-19", "P2", "P0-B 원천 대조", "TourAPI 법정동 판정은 부분 검증", "329곳 모두 판정 법정동의 동·리 이름이 주소에 있다(타당성 확인). 주소 → 법정동 판정 알고리즘 자체는 이 감사가 재구현하지 않았다.",
      329, 330, "T-ADMIN", "evidence/source_check_coverage.csv", "미확정(검증 범위)", "scripts/clean/k1_beopjeong.py(읽기만)", "판정 규칙을 명세로 적고 독립 구현으로 대조한다.", "기록만")
issue("ISS-20", "P2", "P0-A 매핑어휘표", "표본 데이터셋(TouristSpots500) 카탈로그 노드가 그래프에 있음",
      "어휘표 88행(79번)은 ‘그래프 범위 밖’인데 dataset/TOURAPI-ALL-SAMPLE-20261012 노드(카탈로그 행에서 생성)가 있다. 그 데이터셋의 장소·레코드는 0.", 1, 8,
      "MAP-03(88행)", "evidence/mapping_79_rows.csv", "어휘표 기재 모호", f"{WB} 88행; {GEN}:263", "비고에 ‘카탈로그 노드만 있음’을 적거나 카탈로그 생성에서 뺀다.", "수정 필요(문서)")
issue("ISS-21", "P2", "P2 뷰어", "12-04 뷰어 문구 7건 갱신 필요(수치는 모두 일치)",
      "근접 주차 ‘좌표계 미검증 포함’(전부 미검증), D-2 ‘트리플 없음’ 2행(조건 판정으로 반영), ‘원천 대조 없음 14행’(이번 감사로 대조 완료), P1 ‘2행 차이 미해결’(해결), 후보 거리 기준, README 67/67 범위, 05 문서 ‘생성된 사실은 … 검증’.",
      7, "대조 17항목", "VW-01, VW-02", "evidence/viewer_corrections.csv", "날짜·버전 차이·문구 범위", "reports/gdt-visualization-redesign-2026-12-04/(뷰어·문서)",
      "viewer_corrections.csv의 권고 문구로 다음 갱신 때 고친다. 이번 감사에서는 고치지 않았다.", "수정 필요(문서)")
issue("ISS-22", "P2", "P1-A RDF", "시간대 없는 xsd:dateTime 804", "dcterms:created·modified(TourAPI·무장애). 원천에 시간대가 없어 붙이지 않음.", 804, "", "RDF-13",
      "evidence/rdf_integrity_findings.csv", "기록(원천 한계)", "", "시간대를 추정해 붙이지 않는다. 비교 시 주의만 문서화.", "기록만")
# 수정 금지(미확정) — 고치면 사실을 지어내게 되는 항목
for nid, title, why, ev in (
        ("NF-01", "동일성 후보 47쌍 병합·owl:sameAs 생성", "식별자·주소·법정동 근거 없음, 좌표계 미확인, 검토 0건(세 이유 47/47)", "evidence/match_candidates_47_review.csv"),
        ("NF-02", "무장애 상세 서술을 MET(충족)으로 승격", "원문 해석 규칙 없음(어휘표 22행 이슈사항)", "evidence/source_check_coverage.csv (A-OBS)"),
        ("NF-03", "식품접객업 PET_OUTIN_YN Y/N을 동반 가능으로 진술", "Y·N 공식 의미 미확인(계약 8장, 어휘표 44행)", "evidence/source_check_coverage.csv (F-PET)"),
        ("NF-04", "주차장 운영시간 00:00~23:59를 실제 운영시간으로 진술", "176곳 전부 같은 값 — 자리값 여부 미확인(어휘표 59행)", "evidence/source_check_coverage.csv (K-HOURS)"),
        ("NF-05", "식품접객업·주차장·무장애 음식점 좌표를 WGS84 확인으로 승격", "원천 좌표계 선언 없음", "evidence/rdf_integrity_findings.csv (RDF-22)"),
        ("NF-06", "근접 주차장 관계 CANDIDATE를 확정으로 승격", "좌표계 미확인·이용 가능 여부 미확인", "evidence/spatial_relation_profile.csv"),
        ("NF-07", "축제 공식 일정을 추정해 채우기", "공식 원천 없음 — 빈 값으로 둔다(ISS-01은 진술 중단이지 값 보정이 아님)", "evidence/source_value_checks.csv (OUT-FEST-FACT)"),
        ("NF-08", "‘휴게음식점·제과점’을 카페/제과 중 하나로 임의 배정", "원천 코드가 둘을 묶음(ISS-04)", "evidence/source_value_checks.csv (OUT-BF-CAT)")):
    issue(nid, "—", "수정 금지(미확정)", title, why, "", "", "", ev, "미확정", "", "근거가 생기기 전에는 바꾸지 않는다.", "수정 금지(미확정)")


def main():
    t0 = time.time()
    runs = []
    for name in ORDER + ["test_audit_rules"]:
        t = time.time()
        p = subprocess.run([sys.executable, "-X", "utf8", str(HERE / f"{name}.py")], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        runs.append({"script": name, "returncode": p.returncode, "seconds": round(time.time() - t, 1),
                     "tail": (p.stdout + p.stderr).strip().splitlines()[-3:]})
        print(f"{name}: rc={p.returncode} {runs[-1]['seconds']}s", flush=True)
        if p.returncode != 0 and name != "test_audit_rules":
            print(p.stdout[-3000:], p.stderr[-3000:])
            raise SystemExit(f"{name} 실패")
    write_csv(EVID / "issue_register.csv", I, list(I[0].keys()))
    # 결과표
    lines = ["# 검사 결과표 (자동 생성)", "",
             f"- 생성: {time.strftime('%Y-%m-%d %H:%M:%S')} · 전체 {round(time.time() - t0)}초 · 실행: `py -3.12 -X utf8 reports/{AUD.name}/scripts/run_all.py`",
             f"- 환경: {json.dumps(env_info(), ensure_ascii=False)}",
             "- 상태: PASS(분모 전부 기대대로) · FAIL(불일치 있음) · PARTIAL(일부만 확인 또는 의도 확인 필요) · NOT_VERIFIED(검증 수단·자료 없음) · INFO(측정값 기록)",
             "- **검증할 수 없었던 것은 성공으로 세지 않는다.** NOT_VERIFIED는 이유와 필요한 증거를 함께 적었다.", ""]
    tot = Counter()
    for name in ORDER:
        c = load_check(name)
        st = Counter(x["status"] for x in c["checks"])
        tot.update(st)
        lines += [f"## {TITLE[name]} — `scripts/{name}.py`", "", f"재현: `{CMD.format(name)}` · {c['seconds']}초 · " + ", ".join(f"{k} {v}" for k, v in st.most_common()), "",
                  "| ID | 검사 | 상태 | 분모 | 측정 | 기대 | 증거 |", "|---|---|---|---|---|---|---|"]
        for x in c["checks"]:
            esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")[:260]  # noqa: E731
            lines.append(f"| {x['id']} | {esc(x['title'])} | **{x['status']}** | {esc(x['denominator'])} | {esc(x['measured'])} | {esc(x['expected'])} | {esc(x['evidence'])} |")
        lines.append("")
    tr = runs[-1]
    lines += ["## 자동 테스트 — `scripts/test_audit_rules.py`", "", f"재현: `{CMD.format('test_audit_rules')}` · 종료 코드 {tr['returncode']} · " + " ".join(tr["tail"]), "",
              "규칙 단위 테스트 9개(정규화·날짜·HTML·좌표 반올림·하버사인·어휘 파싱·기재 판정·CURIE·경로 차단) + 결론 회귀 테스트 5개.", "",
              "## 합계", "", ", ".join(f"{k} {v}" for k, v in tot.most_common()), "",
              "## 감사 스크립트 해시", "", "| 파일 | SHA-256 |", "|---|---|"]
    for f in sorted(HERE.glob("*.py")):
        lines.append(f"| scripts/{f.name} | `{sha256(f)}` |")
    lines += ["", "입력 파일 해시·크기·행 수는 `evidence/file_manifest.csv`."]
    (CHECKS / "verification_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (CHECKS / "run_all.json").write_text(json.dumps({"runs": runs, "totals": tot, "seconds": round(time.time() - t0, 1)}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("합계:", dict(tot), "· 이슈", len(I))


if __name__ == "__main__":
    main()
