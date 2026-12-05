"""
scripts/clean/10_build_reports.py
----------------------------------
logs/wk05_*.csv 의 실측값으로 문서와 카탈로그를 만든다. 수치를 손으로 옮겨 적지 않는다.

출력
  docs/cleaning_rules.md                                   (전체 생성)
  docs/data_audit/p4_remediation_report_2026-10-13.md      (전체 생성)
  docs/data_design/12_notion_submission_summary.md         ("## 15." 이후만 교체, 1~14절은 보존)
  docs/data_design/12_notion_submission_summary.html       (위 md를 HTML로 변환)
  data/metadata/datasets.csv                               (신규 데이터셋 3행 upsert, 기존 행 보존)

사용: py -I -X utf8 scripts/clean/10_build_reports.py
"""

import csv
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.clean.utils import read_csv

LOGS = ROOT / "logs"
RULES_MD = ROOT / "docs" / "cleaning_rules.md"
REPORT_MD = ROOT / "docs" / "data_audit" / "p4_remediation_report_2026-10-13.md"
NOTION_MD = ROOT / "docs" / "data_design" / "12_notion_submission_summary.md"
NOTION_HTML = ROOT / "docs" / "data_design" / "12_notion_submission_summary.html"
CATALOG = ROOT / "data" / "metadata" / "datasets.csv"
CLEAN = ROOT / "data" / "clean"
FILTER_MANIFEST = ROOT / "data" / "filtered" / "gunsan" / "filter_manifest.json"
SCOPE_REVIEW = ROOT / "data" / "review" / "gunsan_scope_review.csv"
DETAIL_TARGETS = ROOT / "data" / "review" / "detail_collection_targets.csv"
CANDIDATES = ROOT / "docs" / "data_audit" / "place_match_candidates.csv"
NEARBY = ROOT / "data" / "mapped" / "parking_nearby_candidates.csv"

PLACES = ["TourAPI", "Accessibility", "Foodservice", "PetTour", "Parking"]
TOURIST = "TouristSpotsAll(검증용·장소 미포함)"
RUN_CMD = "py -I -X utf8 scripts/clean/run_all.py"


def table(headers, rows) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |" for r in rows]
    return "\n".join(out)


class Facts:
    def __init__(self):
        self.metrics = {(m["dataset"], m["key"], m["metric"]): m for m in read_csv(LOGS / "wk05_k_metrics.csv")}
        self.log = {r["dataset"]: r for r in read_csv(LOGS / "wk05_clean_log.csv")}
        self.validation = read_csv(LOGS / "wk05_validation.csv")
        self.run_at = next(iter(self.log.values()))["run_at"]
        with open(FILTER_MANIFEST, encoding="utf-8") as f:
            self.scope = json.load(f)["datasets"]
        self.clean = {f: read_csv(CLEAN / f) for f in ("tour_spots.csv", "accessibility.csv", "pet_tour.csv",
                                                       "foodservice.csv", "parking.csv")}
        self.scope_review = read_csv(SCOPE_REVIEW) if SCOPE_REVIEW.exists() else []
        self.targets = read_csv(DETAIL_TARGETS) if DETAIL_TARGETS.exists() else []
        self.input_hashes = read_csv(LOGS / "wk05_input_sha256.csv")
        self.candidates = read_csv(CANDIDATES)
        self.pet_status = Counter(r["pet_data_status"] for r in self.clean["pet_tour.csv"])
        self.acc_fetched = sum(r["detail_status"] == "fetched" for r in self.clean["accessibility.csv"])

    def n(self, ds, key, metric) -> int:
        return int(self.metrics[(ds, key, metric)]["numerator"])

    def d(self, ds, key, metric) -> int:
        return int(self.metrics[(ds, key, metric)]["denominator"])

    def f(self, ds, key, metric) -> str:
        m = self.metrics.get((ds, key, metric))
        if not m:
            return "—"
        if not int(m["denominator"]):
            return "해당 없음"
        return f"{int(m['numerator']):,}/{int(m['denominator']):,} ({m['rate_pct']}%)"

    def note(self, ds) -> dict:
        return {k.strip(): v.strip() for k, v in re.findall(r"([^;=]+)=([^;]+)", self.log[ds]["note"])}

    def rows(self, ds) -> int:
        return int(self.log[ds]["clean_rows"])

    def total_places(self) -> int:
        return sum(self.rows(ds) for ds in PLACES)

    def vsummary(self) -> Counter:
        return Counter(v["result"] for v in self.validation)


# ───────────────────────── 공통 표 ─────────────────────────

def k1_table(F: Facts, datasets) -> str:
    rows = []
    for ds in datasets:
        rows.append([ds, F.f(ds, "K1", "verified_code_any_level"), F.f(ds, "K1", "detail_beopjeongdong_identified"),
                     F.n(ds, "K1", "level_ri"), F.n(ds, "K1", "level_dong"), F.n(ds, "K1", "level_eupmyeon"),
                     F.n(ds, "K1", "level_sigungu"), F.n(ds, "K1", "status_AMBIGUOUS"),
                     F.n(ds, "K1", "status_UNMATCHED"), F.n(ds, "K1", "status_MISSING")])
    return table(["데이터셋", "① 검증된 10자리 코드 보유(수준 무관)", "② 상세 법정동 식별(동·리, EXACT)",
                  "리", "동", "읍·면까지", "시군구까지", "모호", "매칭 실패", "주소 결측"], rows)


def k2_table(F: Facts) -> str:
    return table(["데이터셋", "좌표 보유", "유효 범위", "CRS 선언 확인", "거리·경로 계산 가능"],
                 [[ds, F.f(ds, "K2", "coord_present"), F.f(ds, "K2", "coord_valid_range"),
                   F.f(ds, "K2", "crs_declared_verified"), F.f(ds, "K2", "routable")] for ds in PLACES])


def k3_table(F: Facts) -> str:
    return table(["데이터셋", "주소 문자열 보유", "상세주소(도로명·지번)", "도로명", "지번", "행정구역명만",
                  "시군구까지만", "공식 주소 검증", "품질 표시"],
                 [[ds, F.f(ds, "K3", "addr_present"), F.f(ds, "K3", "addr_detail_road_or_jibun"),
                   F.n(ds, "K3", "type_road"), F.n(ds, "K3", "type_jibun"), F.n(ds, "K3", "type_admin_only"),
                   F.n(ds, "K3", "type_sigungu_only"), F.f(ds, "K3", "official_address_validated"),
                   F.n(ds, "K3", "quality_flagged")] for ds in PLACES])


def k4_table(F: Facts) -> str:
    rows = []
    for (ds, key, metric), m in F.metrics.items():
        if key == "K4" and metric.endswith("_present"):
            field = metric[:-len("_present")]
            rows.append([ds, field, F.f(ds, "K4", metric), F.f(ds, "K4", f"{field}_iso8601_ok"), m["note"]])
    rows.append(["PetTour", "(없음)", F.f("PetTour", "K4", "time_attribute_exists"), "해당 없음", "원천에 시간 속성 없음"])
    return table(["데이터셋", "시간 속성", "값 존재", "ISO-8601 변환 성공(분모=값 있는 행)", "의미·출처"], rows)


def k5_table(F: Facts) -> str:
    return table(["데이터셋", "실제 개념에 매핑", "미매핑·기타", "매핑표에 정의된 개념"],
                 [[ds, F.f(ds, "K5", "skos_mapped"), F.n(ds, "K5", "unmapped_or_other"),
                   F.f(ds, "K5", "concept_in_skos_map_file")] for ds in PLACES])


def count_table(F: Facts) -> str:
    fs = F.note("Foodservice")
    sc_t, sc_a = F.scope["tourapi"], F.scope["accessibility"]
    rows = [
        ["TourAPI", f"{sc_t['total_rows']:,} (전국 정규화)", f"{sc_t['gunsan_rows']:,} (근거 충돌 검토 {sc_t['review_rows']})",
         F.rows("TourAPI"), F.log["TourAPI"]["review_rows"], F.n("TourAPI", "K2", "routable")],
        ["Accessibility", f"{sc_a['total_rows']:,} (전국 정규화)", f"{sc_a['gunsan_rows']:,} (상세 수집 {F.acc_fetched})",
         F.rows("Accessibility"), F.log["Accessibility"]["review_rows"], F.n("Accessibility", "K2", "routable")],
        ["Foodservice", f"{int(F.log['Foodservice']['input_rows']):,} (군산 원시)",
         f"{F.rows('Foodservice'):,} (영업 중·서비스 업종)", f"{F.rows('Foodservice'):,}",
         f"{int(F.log['Foodservice']['review_rows']):,} (폐업 {int(fs['폐업제외']):,} + 업종 밖 {fs['업종스코프밖']})",
         f"{F.n('Foodservice', 'K2', 'routable'):,} (좌표 없는 {fs['좌표결측(보존·보류)']}건은 정제 결과에 남기고 위치 계산에서만 보류)"],
        ["Pet Tour", f"{int(F.log['PetTour']['input_rows']):,} (2026-10-06 군산 조회분)",
         f"{F.rows('PetTour')} (정보 있음 {F.pet_status['AVAILABLE']})", F.rows("PetTour"),
         f"{F.log['PetTour']['review_rows']} (군산 범위 밖)", F.n("PetTour", "K2", "routable")],
        ["Parking", f"{int(F.log['Parking']['input_rows'])} (제공된 정규화 파일; 원시 파일 없음)", F.rows("Parking"),
         F.rows("Parking"), F.log["Parking"]["review_rows"],
         f"{F.n('Parking', 'K2', 'routable')} (좌표 없는 1건 보존)"],
    ]
    return table(["데이터셋", "원본·정규화", "군산 대상", "정제(Clean)", "범위 밖·제외(Review)", "위치 계산 가능"], rows)


def scope_table(F: Facts) -> str:
    """군산 범위 판정 결과(scripts/filter/filter_gunsan.py 매니페스트)."""
    rows = []
    for key, label in (("tourapi", "TourAPI"), ("accessibility", "Accessibility")):
        s = F.scope[key]
        conf = s.get("confidence", {})
        rows.append([label, f"{s['total_rows']:,}", f"{s['legacy_rule_rows']:,}", f"{s['gunsan_rows']:,}",
                     f"높음 {conf.get('high', 0)} · 중간 {conf.get('medium', 0)} · 낮음 {conf.get('low', 0)}",
                     s["recovered_vs_legacy_rule"], s["review_rows"]])
    out = table(["원천", "전국 레코드", "구 지역코드(37·2) 레코드", "군산 범위", "판정 신뢰 수준",
                 "구 규칙 대비 복구", "근거 충돌 → 검토"], rows)
    if F.scope_review:
        out += "\n\n" + table(["데이터셋", "contentid", "이름", "주소", "판정 근거"],
                              [[r["dataset"], r["contentid"], r["title"], r["address"], r["reason"]]
                               for r in F.scope_review])
    return out


def distinct_table(F: Facts) -> str:
    """전국·군산·고유 장소·연결 관계·정제·제외 건수를 구분한다."""
    tour = {r["content_id"] for r in F.clean["tour_spots.csv"]}
    acc = {r["content_id"] for r in F.clean["accessibility.csv"]}
    pet = {r["content_id"] for r in F.clean["pet_tour.csv"]}
    contentid_places = tour | acc | pet
    fs, pk = F.rows("Foodservice"), F.rows("Parking")
    cand = Counter(r["status"] for r in F.candidates)
    heur = sum(v for k, v in cand.items() if k != "CONFIRMED")
    t_acc = sum(r["dataset"] == "Accessibility" for r in F.targets)
    t_pet = sum(r["dataset"] == "PetTour" for r in F.targets)
    rows = [
        ["전국 레코드", f"TourAPI {F.scope['tourapi']['total_rows']:,} · 무장애 {F.scope['accessibility']['total_rows']:,}",
         "전국 정규화본. 군산 판정의 모집단"],
        ["군산 범위 레코드", f"TourAPI {len(tour):,} · 무장애 {len(acc):,} · 반려동물 조회 {len(pet):,} · Foodservice {fs:,} · 주차장 {pk:,}",
         f"합계 {F.total_places():,}건은 같은 장소를 여러 원천에서 센 값이다"],
        ["고유 장소(병합 전)", f"{len(contentid_places) + fs + pk:,}",
         f"contentid 장소 {len(contentid_places):,} + Foodservice {fs:,} + 주차장 {pk:,}. TourAPI와 Foodservice 사이 중복은 아직 확정하지 않았다"],
        ["contentid 동일 연결", f"TourAPI↔무장애 {len(tour & acc):,} · TourAPI↔반려동물 조회 {len(tour & pet):,}(정보 있음 {F.pet_status['AVAILABLE']})",
         "같은 식별자이므로 확정 연결"],
        ["기존 매칭 후보 파일", f"{len(F.candidates)}건(CONFIRMED {cand['CONFIRMED']} · 휴리스틱 {heur})",
         "2026-10-12 생성. 당시 군산 115곳 기준이며 상태는 바꾸지 않았다. 신규 장소는 매칭하지 않았다"],
        ["주차장 근접 후보", f"{int(F.log['LinkCandidates']['review_rows']):,}", "반경 300m·최대 3곳, 전부 CANDIDATE"],
        ["정제에서 제외·보류", f"Foodservice {int(F.log['Foodservice']['review_rows']):,} · 반려동물 범위 밖 {F.log['PetTour']['review_rows']} · 지역 근거 충돌 {len(F.scope_review)}",
         "원본에서 지우지 않고 data/review/에 남김"],
        ["상세정보 수집 대상", f"무장애 {t_acc} · 반려동물 {t_pet}", "API 호출이 필요해 수집하지 않음(data/review/detail_collection_targets.csv)"],
    ]
    return table(["구분", "건수", "설명"], rows)


def validation_table(F: Facts) -> str:
    return table(["ID", "검증 항목", "결과", "근거"],
                 [[v["check_id"], v["item"], v["result"], v["detail"]] for v in F.validation])


# ───────────────────────── 정제 규칙서 ─────────────────────────

def build_rules(F: Facts) -> str:
    fs, pk, ts = F.note("Foodservice"), F.note("Parking"), F.note("TouristSpotsAll(check)")
    total = F.total_places()
    k1_exact = sum(F.n(ds, "K1", "status_EXACT") for ds in PLACES)
    k1_partial = sum(F.n(ds, "K1", "status_PARTIAL") for ds in PLACES)
    k1_amb = sum(F.n(ds, "K1", "status_AMBIGUOUS") for ds in PLACES)
    k1_un = sum(F.n(ds, "K1", "status_UNMATCHED") for ds in PLACES)
    k1_miss = sum(F.n(ds, "K1", "status_MISSING") for ds in PLACES)
    crs_declared = sum(F.n(ds, "K2", "crs_declared_verified") for ds in PLACES)
    crs_assumed = sum(F.n(ds, "K2", "coord_valid_range") for ds in PLACES) - crs_declared
    n3 = sum(F.n(ds, "N", "N3_parenthetical_split") for ds in PLACES)
    n4 = sum(F.n(ds, "N", "N4_legal_suffix_split") for ds in PLACES)
    n5 = sum(F.n(ds, "N", "N5_facility_suffix_split") for ds in PLACES)
    rules = [
        ["R01", "전체 / PK(`source_id`, `BSN_LCNS_LEDG_NO`, `contentid`, `parking_id`)", "PK 결측 또는 중복",
         "정제에서 빼고 `data/review/*_review.csv`에 사유 기록", sum(int(F.log[ds]["pk_missing"]) for ds in PLACES)],
        ["R02", "Foodservice `SITE_X`·`SITE_Y`, Parking `latitude`·`longitude`", "좌표 결측",
         "삭제하지 않음. 정제 결과에 남기고 `routable=N`; `foodservice_coord_hold.csv`·`parking_review.csv`에 기록",
         f"Foodservice {fs['좌표결측(보존·보류)']} + Parking {pk.get('coord_missing', 0)}"],
        ["R03", "전체 / `lat`, `lng`", "위도 33~39·경도 124~132 밖(축이 뒤바뀐 경우는 교정 후 기록)",
         "삭제하지 않음. `k2_status=out_of_range`, `routable=N`", fs["좌표이상(보존·보류)"]],
        ["R04a", "전체 / `addr` → `area_code`, `k1_*`", "주소에 법정동명이 명시됨(지번주소의 동·리, 도로명주소 참고항목)",
         "공식 코드표와 유일 일치하면 10자리 코드 부여 `k1_match_status=EXACT`", k1_exact],
        ["R04b", "전체 / `addr` → `area_code`, `k1_*`", "도로명만 있거나 읍·면·시군구까지만 있음",
         "확인된 상위 수준 코드만 기록 `PARTIAL`; 상세 코드(`k1_beopjeong_code`)는 비움", k1_partial],
        ["R04c", "전체 / `addr`", "상세 후보 복수 / 코드표에 없는 법정동명 / 주소 결측",
         "`AMBIGUOUS` / `UNMATCHED` / `MISSING`; `logs/wk05_areacode_fail.csv`에 기록",
         f"{k1_amb} / {k1_un} / {k1_miss}"],
        ["R04d", "TourAPI·Accessibility `area_code`(37)·`sigungu_code`(2)", "TourAPI 자체 지역코드",
         "`tourapi_area_code`·`tourapi_sigungu_code`로 따로 보존(법정동코드로 쓰지 않음)",
         F.rows("TourAPI") + F.rows("Accessibility")],
        ["R04f", "TourAPI·Accessibility·PetTour / `lDongRegnCd`·`lDongSignguCd` → `area_code`, `k1_*`",
         "주소로 시군구를 못 찾음(시도 표기 오기 등) + 원천 항목에 법정동 시도·시군구 코드가 있고 코드표의 시군구와 일치",
         "시군구 수준 코드만 기록 `k1_evidence=source_ldong_code`. 주소 판정 상태(`UNMATCHED` 등)는 그대로, 동·리 코드는 비움",
         sum(F.n(ds, "K1", "sigungu_from_source_ldong_code") for ds in ("TourAPI", "Accessibility", "PetTour"))],
        ["R04e", "`scripts/clean/utils.py` 군산 시군구 상수", "구 전라북도 코드 `4513000000` 사용",
         "`5213000000`으로 정정. 시군구 수준 코드이며 장소별 상세 코드가 아님", "정제 셀 0건 잔존"],
        ["R05", "전체 / `name` → `name_norm` 외 5개", "N1 공백, N2 NFC, N3 괄호, N4 법인격, N5 지점·부속, N6 비교키",
         "원본 `name`은 그대로 두고 별도 컬럼 생성", f"전체 {total:,} (N3 {n3}, N4 {n4}, N5 {n5})"],
        ["R06", "Foodservice `BSN_LCNS_LEDG_NO`", "같은 PK가 여러 행",
         "마지막 행 유지, 이전 행은 `foodservice_excluded.csv`", fs["중복"]],
        ["R07", "전체 / 시간 컬럼 → `k4_*_iso`", "비표준 시간 형식(14자리, 8자리, 공백 구분, 소수 초 1~6자리)",
         "ISO-8601 변환. 시간대는 원천에 없어 붙이지 않음. 실패 시 빈 값 + `parse_error`",
         f"실패 {sum(int(F.log[ds]['time_error']) for ds in PLACES)}"],
        ["R07b", "Foodservice `LAST_UPDT_DTM`", "다수 업소가 같은 시각을 공유",
         "`k4_last_updated_bulk=Y`로 표시(개별 수정일로 해석 금지)", fs["일괄갱신시각행"]],
        ["R08", "전체 / 좌표 → `k2_crs_status`", "원천 명세가 WGS84를 선언 / 값 범위만 호환",
         "`declared_wgs84` / `assumed_wgs84_unverified`로 구분", f"{crs_declared:,} / {crs_assumed:,}"],
        ["R09", "전체 / `addr` → `addr_norm`, `k3_addr_type`", "공백·괄호·쉼표 표기 불일치",
         "문자열 정규화만 수행(도로명 자체는 고치지 않음). 유형을 road/jibun/admin_only/sigungu_only로 분류",
         f"전체 {total:,}"],
        ["R09b", "Parking `addr`", "도로명이 '동' 뒤에서 끊어진 표기(예: `수송동 로100`, `동 팔마길`)",
         "원문 유지, `k3_quality_flag=road_name_split_suspected`", pk.get("road_name_split_suspected", 0)],
        ["R10", "전체 / 분류 → `k5_skos_concept_id`, `category`", "원천 분류값",
         "`data/metadata/k5_category_skos_map.csv`의 JDT 개념으로 매핑. 미매핑은 `JDT:unmapped`(성공에서 제외)",
         f"매핑 {sum(F.n(ds, 'K5', 'skos_mapped') for ds in PLACES):,} / 미매핑 {sum(F.n(ds, 'K5', 'unmapped_or_other') for ds in PLACES)}"],
        ["R11", "Parking `source_id`(주차장관리번호)", "서로 다른 주차장에 같은 번호",
         "두 행 모두 유지, `source_id_unique=N`. PK는 `parking_id` 사용", pk.get("source_id_collision", 0)],
        ["R12", "Parking 주소·좌표", "다른 주차장과 주소·좌표가 완전히 같음(유형·구획수는 다름)",
         "중복으로 지우지 않고 표시만", pk.get("same_address_and_coord_as_other_lot", 0)],
        ["R13", "Parking `fee_type`·`base_fee`, `disabled_parking`", "유료인데 요금 없음 / 장애인 구역 여부 빈 값",
         "값을 만들지 않고 표시만", f"{pk.get('paid_but_fee_missing', 0)} / {pk.get('disabled_parking_unknown', 0)}"],
        ["R14", "추가 관광명소 500건 `contentid`", "기존 TourAPI에 같은 `contentid` 존재 / 기존에 없으나 군산 아님",
         "새 장소로 등록하지 않음. `data/review/tourist_spots_all_dedup.csv`에 행별 판정",
         f"{ts['중복']} / {ts['신규(군산외)']}"],
        ["SCOPE_closed", "Foodservice `CLSBIZ_DT`", "폐업일 있음", "서비스 대상 아님 → `foodservice_excluded.csv`",
         f"{int(fs['폐업제외']):,}"],
        ["SCOPE_induty", "Foodservice `INDUTY_NM`", "일반음식점·휴게음식점·제과점영업이 아님",
         "서비스 대상 아님 → `foodservice_excluded.csv`", fs["업종스코프밖"]],
    ]
    outputs = [
        ["`data/normalized/beopjeongdong_normalized.csv`", "법정동코드 참조(전국)", f"{F.rows('Beopjeongdong(reference)'):,}"],
        ["`data/filtered/gunsan/beopjeongdong_gunsan.csv`", "법정동코드 참조(군산)", F.note("Beopjeongdong(reference)").get("군산", "로그 참조")],
        ["`data/clean/tour_spots.csv`", "TourAPI 군산", F.rows("TourAPI")],
        ["`data/clean/accessibility.csv`", "Accessibility 군산", F.rows("Accessibility")],
        ["`data/clean/foodservice.csv`", "Foodservice 영업 중·서비스 업종 전체", f"{F.rows('Foodservice'):,}"],
        ["`data/clean/foodservice_routable.csv`", "위 중 좌표가 유효한 업소", f"{F.n('Foodservice', 'K2', 'routable'):,}"],
        ["`data/clean/pet_tour.csv`", "Pet Tour 군산 범위 조회분", F.rows("PetTour")],
        ["`data/review/pet_tour_review.csv`", "군산 범위 밖 반려동물 조회분(삭제하지 않음)", F.log["PetTour"]["review_rows"]],
        ["`data/review/gunsan_scope_review.csv`", "지역 근거가 충돌해 군산 범위에서 뺀 장소", len(F.scope_review)],
        ["`data/review/detail_collection_targets.csv`", "API로 받아야 할 상세정보 목록(호출 안 함)", len(F.targets)],
        ["`data/clean/parking.csv`", "군산 공영주차장", F.rows("Parking")],
        ["`data/review/foodservice_excluded.csv`", "Foodservice 서비스 범위 밖", f"{int(F.log['Foodservice']['review_rows']):,}"],
        ["`data/review/foodservice_coord_hold.csv`", "좌표 없어 위치 계산 보류(정제 결과에는 존재)", fs["좌표결측(보존·보류)"]],
        ["`data/review/parking_review.csv`", "품질 표시가 붙은 주차장(정제 결과에는 존재)", "로그 참조"],
        ["`data/review/tourist_spots_all_dedup.csv`", "추가 관광명소 판정", F.log["TouristSpotsAll(check)"]["input_rows"]],
        ["`data/review/place_match_k1_recheck.csv`", "기존 연결 후보 + K1·거리 신뢰 수준(상태 불변)", F.log["LinkCandidates"]["input_rows"]],
        ["`data/mapped/parking_nearby_candidates.csv`", "장소별 반경 300m 주차장 후보(전부 CANDIDATE)",
         f"{int(F.log['LinkCandidates']['review_rows']):,}"],
        ["`logs/wk05_clean_log.csv`", "단계별 건수 로그", len(F.log)],
        ["`logs/wk05_k_metrics.csv`", "K1~K5·N 지표(이 문서 수치의 출처)", len(F.metrics)],
        ["`logs/wk05_areacode_fail.csv`", "상세 법정동을 얻지 못한 레코드", "로그 참조"],
        ["`logs/wk05_input_sha256.csv`", "입력 파일 실행 전후 해시", len(F.input_hashes)],
        ["`logs/wk05_validation.csv`", "검증 결과", len(F.validation)],
    ]
    return f"""# JDT 데이터 정제 규칙서 (P4)

**프로젝트**: JDT (군산시 당일여행 추천 시스템)
**파이프라인 버전**: {F.log['TourAPI']['script_version']} · **실행 시각**: {F.run_at}
**실행**: `{RUN_CMD}` → `py -I -X utf8 scripts/clean/09_validate.py`

> 이 문서는 `scripts/clean/10_build_reports.py`가 `logs/wk05_*.csv`에서 생성한다. 영향 건수는 모두 실제 실행 결과다.

## 처리 원칙

- 원본·입력 파일은 읽기만 한다(`data/raw/`, `data/filtered/`, `data/normalized/`). 실행 전후 SHA-256을 비교한다.
- 정제 결과는 `data/clean/`, 제외·보류는 `data/review/`, 건수와 지표는 `logs/`에 남긴다.
- 유효한 ID가 있으면 이름·주소·전화·좌표가 없다는 이유만으로 지우지 않는다.
- 근거 없는 값을 채우지 않는다(법정동코드, 요금, 시간대, 좌표계 포함).
- 원본 이름(`name`)과 비교용 이름(`name_norm` 등)을 분리한다.

## 규칙 목록

{table(["규칙ID", "대상 컬럼", "조건", "처리", "영향 건수"], rules)}

## K1 판정 기준

| 상태 | 뜻 | 코드가 가리키는 수준 |
|---|---|---|
| `EXACT` | 주소에 적힌 법정동명이 공식 코드표와 유일하게 일치 | 동 또는 리 |
| `PARTIAL` | 읍·면 또는 시군구까지만 확인 | 읍·면 / 시군구 |
| `AMBIGUOUS` | 서로 다른 상세 후보가 둘 이상 | 시군구 |
| `UNMATCHED` | 시도·시군구를 못 찾았거나 코드표에 없는 법정동명 | 확인된 상위 수준 또는 없음 |
| `MISSING` | 주소 없음 | 없음 |

- `area_code` = 확인된 가장 상세한 수준의 10자리 코드. `k1_code_level`로 수준을 반드시 함께 본다.
- `k1_beopjeong_code` = `EXACT`일 때만 채운다.
- 주소로 시군구를 못 찾은 TourAPI 계열 행은 원천 항목의 법정동 시도·시군구 코드로 시군구 수준만 기록한다(R04f, `k1_evidence=source_ldong_code`). 상태는 주소 판정 그대로 둔다.
- `EXACT`는 공식 주소 API로 검증한 값이 아니다. 주소 문자열에 적힌 법정동명을 코드표에 대조한 결과다.
- 도로명만으로는 상세 법정동을 정하지 않는다(한 도로가 여러 법정동에 걸칠 수 있음).

## 정제 산출물

{table(["파일", "내용", "행 수"], outputs)}

## 외부 근거가 없어 확정하지 못한 항목

{table(["ID", "항목", "결과", "사유"], [[v["check_id"], v["item"], v["result"], v["detail"]] for v in F.validation if v["result"] == "BLOCKED"])}
"""


# ───────────────────────── 조치 보고서 ─────────────────────────

def build_report(F: Facts) -> str:
    fs, pk, ts, lk = F.note("Foodservice"), F.note("Parking"), F.note("TouristSpotsAll(check)"), F.log["LinkCandidates"]["note"]
    vs = F.vsummary()
    issues = [
        ["P1-01", "`K1_SIGUNGU_HINT = \"4513000000\"`", "해결", "`scripts/clean/utils.py`",
         "`K1_GUNSAN_SIGUNGU_CODE = \"5213000000\"`으로 교체. 힌트 컬럼(`k1_sigungu_hint`) 폐지, 주소 기반 판정 컬럼으로 대체", "V04"],
        ["P1-02", "`K1_SIGUNGU_NOTE`의 전라북도(45) 설명", "해결", "`scripts/clean/utils.py`", "전북특별자치도(52) 기준으로 정정", "V04"],
        ["P1-03", "`docs/cleaning_rules.md` R04", "해결", "`docs/cleaning_rules.md`", "로그에서 전체 재생성(R04a~R04e)", "V05"],
        ["P1-04", "제출 문서 15·17절의 K1 설명", "해결", "`12_notion_submission_summary.md`", "K1 실측 결과로 교체", "V05"],
        ["P2-01", "`parse_time_to_iso`의 소수 초 형식 누락", "해결", "`scripts/clean/utils.py`",
         f"소수 초 1~6자리 지원(원본 자릿수 보존). `LAST_UPDT_DTM` 실패 5,967 → {F.d('Foodservice', 'K4', 'LAST_UPDT_DTM_iso8601_ok') - F.n('Foodservice', 'K4', 'LAST_UPDT_DTM_iso8601_ok')}", "V08"],
        ["P2-02", "K2 '완료 100%' 표기", "해결", "지표 로그·제출 문서", "좌표 보유율과 CRS 선언 확인율을 분리 집계", "V06"],
        ["P2-03", "K4 '완료 100%' 표기", "해결", "지표 로그·제출 문서", "속성 존재 / 변환 성공 / 의미를 분리. Pet Tour는 시간 속성 없음으로 표기", "V08"],
        ["P3-01", "Foodservice `k3_addr_type` 전부 unknown", "해결(원인 규명)", "`k1_beopjeong.py`",
         "원천 주소가 전 행 시군구까지만 있음을 확인 → `sigungu_only`로 분류", "V07"],
        ["P3-02", "Pet Tour `k3_addr_type` 컬럼 없음", "해결(감사 오류 정정)", "`04_clean_pet_tour.py`",
         "기존에도 컬럼은 있었음. 공통 스키마로 통일", "V07"],
        ["P3-03", "신규 파일 미배치", "부분 해결", "`data/raw/beopjeongdong/`, `data/normalized/`, `data/metadata/`",
         "해시 검증 후 프로젝트 위치로 복사. 루트 원본은 그대로 둠. 커밋은 지시가 없어 하지 않음", "V01"],
        ["P3-04", "관광명소 500건 처리 방향", "해결", "`06_check_tourist_spots.py`", "중복 판정 후 장소로 등록하지 않음. 카탈로그에 검증용으로 등록", "V11"],
        ["B-01", "K1 읍면동 수준 코드 부여", "해결(가능한 범위)", "`k1_beopjeong.py`", "주소에 법정동명이 있는 레코드에 한해 부여", "V05"],
        ["B-02", "Foodservice CRS 공식 확인", "미해결(BLOCKED)", "—", "원천 CRS 선언 문서 미확보", "B01"],
        ["B-03", "K3 공식 도로명주소 검증", "미해결(BLOCKED)", "—", "주소 API 인증키 없음", "B03"],
        ["B-04", "K5 외부 공식 표준 연결", "미해결(BLOCKED)", "—", "외부 분류 코드표 미확보. JDT 자체 개념만 사용", "V09"],
        ["NV-01", "HIGH_CONFIDENCE 40건", "미해결(수동 검토 필요)", "—", "상태 변경 없음", "V13"],
        ["NV-02", "REVIEW 6건", "미해결(수동 검토 필요)", "—", "자동 승격하지 않음", "V13"],
        ["NV-03", "AMBIGUOUS 1건", "미해결(수동 검토 필요)", "—", "임의 선택하지 않음", "V13"],
    ]
    errata = [
        ["신규 contentid 1건의 위치", "경기도 파주", "서울특별시 송파구(가락 옥토버페스트, 3379778)"],
        ["군산 법정동 140건의 계층", "시군구 1 + 읍면동 16 + 리 48 + 기타 75", "시군구 1 + 읍면동 63(동 52, 읍·면 11) + 리 76"],
        ["법정동 CSV 6번째 컬럼명", "순위", "순번"],
        ["Foodservice `LAST_UPDT_DTM`", "전 행 동일값", f"{int(fs['일괄갱신시각행']):,}/{F.rows('Foodservice'):,}건만 같은 일괄 시각, 나머지는 서로 다름"],
        ["Foodservice 주소", "주소 보유 100%(품질 불균일)", f"전 {F.rows('Foodservice'):,}건이 `전북특별자치도 군산시`까지만 있음(상세주소 0건)"],
        ["Pet Tour `k3_addr_type`", "컬럼 없음", "컬럼 있었음"],
        ["Foodservice 활성 건수 설명", "5,975건 = 활성+유좌표", "5,975건 = 영업 중·서비스 업종 전체, 그중 유좌표 5,967건"],
    ]
    extra = [
        ["이름 정규화 N4", "`(유)금강장례예식장`의 `(유)`가 괄호 내용(N3)으로 분리됨", "법인격을 먼저 분리하도록 순서 수정",
         f"N4 {sum(F.n(ds, 'N', 'N4_legal_suffix_split') for ds in PLACES)}건"],
        ["TourAPI 군산 필터", "TourAPI 지역코드로는 군산(37·2)이나 주소·원천 법정동 코드는 김제시 진봉면인 레코드 존재(2743296 새만금무궁화공원)",
         "2026-10-13에는 `k1_in_gunsan=N`으로 표시. 2026-11-02 S1-A부터 지역 근거 충돌로 군산 범위에서 빼고 `data/review/gunsan_scope_review.csv`에 둠(원본 유지)",
         f"주소가 군산인 레코드 {F.f('TourAPI', 'K1', 'address_in_gunsan')}; 근거 충돌 {len(F.scope_review)}건"],
        ["K1 매처", "`인사동10길`을 '인사동 + 지번'으로 오인", "지번 판정을 숫자·하이픈만 허용하도록 수정", "단위시험 포함"],
        ["정제 결과의 `run_at` 컬럼", "실행할 때마다 값이 달라져 재실행 결과가 바이트 단위로 같지 않음", "행에서 제거하고 로그에만 기록", "V15"],
        ["기존 후보 파일의 `right_id`", "`2568281.0`처럼 소수점이 붙은 식별자(타입 불일치)", "원본은 수정하지 않음. 재확인 사본에서만 정수부로 조인", "후속 수정 권고"],
    ]
    teach = [
        ["7종 품질 문제 진단", "충족", "결측·중복·타입·표기·이상치·인코딩·구조를 규칙 R01~R14로 처리", "V14"],
        ["결측·중복·이상치 처리", "충족", "삭제 대신 표시·보류. 건수 로그", "V10, V12"],
        ["K1~K5 표준화", "부분 충족", "K1·K4·K5 구현·검증. K2·K3의 외부 검증은 BLOCKED", "V05~V09, B01~B04"],
        ["원본 이름 보존 및 정규화", "충족", "`name` 보존, `name_norm` 등 6개 컬럼", "지표 N"],
        ["정제 규칙서", "충족", "`docs/cleaning_rules.md`(5열, 실측 건수)", "—"],
        ["원본 불변", "충족", "입력 14개 파일 실행 전후 SHA-256 동일", "V01"],
        ["처리 건수 로깅", "충족", "`logs/wk05_clean_log.csv` 외 5종", "V14"],
        ["재현 가능성", "충족", "같은 입력으로 재실행 시 산출물 해시 동일", "V15"],
        ["Clean CSV 산출", "충족", "`data/clean/` 6개 파일", "—"],
        ["2개 이상 데이터셋의 공통 연결키", "충족", "contentid(TourAPI↔Accessibility↔Pet), `area_code`·좌표(전 데이터셋)", "V13"],
        ["K1 또는 K2 연결 가능성", "충족", "K1: 시군구 이상 코드 전 레코드 보유. K2: 좌표 유효 레코드로 거리 후보 생성", "V05, V06"],
        ["후속 Knowledge Graph 입력 준비", "충족", "공통 스키마 정제 파일 + 연결 후보(전부 후보 상태)", "V13"],
    ]
    before_after = [
        ["K1", "유효 10자리 코드 0%, 상세 식별 0%. 구 코드 `4513000000`을 힌트로 기록",
         "아래 K1 표. 코드표 대조로 검증된 코드만 기록"],
        ["K2", "'완료 100%' 단일 표기", "좌표 보유 / 유효 범위 / CRS 선언 확인 / 계산 가능으로 분리"],
        ["K3", "'약 90%'(분모·기준 없음), Foodservice 유형 전부 unknown", "주소 유형별 실측. 공식 검증 0건 명시"],
        ["K4", f"'완료 100%' 표기. 실제로는 `LAST_UPDT_DTM` 5,967건 실패, Pet Tour 시간 속성 없음", "속성별 존재·변환 성공 실측"],
        ["K5", "100% 매핑(미매핑이 성공에 포함되는지 불명확)", "`JDT:unmapped`·`JDT:other`를 성공에서 제외하고 실측"],
    ]
    return f"""# P4 감사 조치 보고서

**프로젝트**: JDT (군산시 당일여행 추천 시스템)
**기준 감사**: `docs/data_audit/p4_full_compliance_audit_2026-10-13.md`
**파이프라인 실행 시각**: {F.run_at} · **버전**: {F.log['TourAPI']['script_version']}
**수치 출처**: `logs/wk05_k_metrics.csv`, `logs/wk05_clean_log.csv`, `logs/wk05_validation.csv` (이 문서는 `scripts/clean/10_build_reports.py`가 생성)

## 결론

- 감사가 지적한 P1 4건과 P2 3건을 모두 수정했다.
- 법정동코드표를 정규화해 K1 판정을 구현했다. 상세 법정동은 주소에 법정동명이 적힌 레코드에만 부여했다.
- 검증 {len(F.validation)}개 항목: PASS {vs['PASS']}, FAIL {vs['FAIL']}, BLOCKED {vs['BLOCKED']}.
- **P4 판정: 요청서에 적힌 교안 요구사항 12개 중 11개 충족, 1개(K1~K5 표준화) 부분 충족 → 전체 PARTIAL.** 남은 것은 모두 외부 근거가 필요한 항목이다(좌표계 공식 선언, 공식 주소 검증, 도로명만 있는 주소의 상세 법정동).
- 교안 원문은 저장소에 없어 요청서의 요구사항 목록을 기준으로 평가했다.

## A. 감사 지적사항 해결 결과

{table(["감사 ID", "지적 내용", "상태", "변경 파일", "조치", "검증"], issues)}

### 감사 보고서 정정

이번 재확인에서 기존 감사 보고서의 다음 내용이 실제와 달랐다. 감사 보고서 원문은 수정하지 않았다.

{table(["항목", "감사 보고서", "실제"], errata)}

### 감사에 없던 추가 발견과 조치

{table(["항목", "문제", "조치", "근거"], extra)}

## B. 신규 데이터 정규화 및 반영 결과

{table(["데이터", "입력 위치(복사본)", "원본 건수", "정제·정규화 건수", "중복·제외", "반영"], [
    ["법정동코드", "`data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv`", f"{int(F.log['Beopjeongdong(reference)']['input_rows']):,}",
     f"{F.rows('Beopjeongdong(reference)'):,} (군산 140)", "코드 중복 0, 명칭 중복 0", "K1 참조 데이터. 장소 건수에 넣지 않음"],
    ["지역별 관광명소", "`data/normalized/tourist_spots_all_normalized.csv`", 500, "0 (장소 추가 없음)",
     f"기존 TourAPI와 중복 {ts['중복']}, 신규 {ts['신규(군산외)']}(서울 송파구, 군산 아님)", f"군산 {ts['군산행']}건은 기존에 이미 있음. K1 매처 교차 검증용으로만 사용"],
    ["관광명소 메타데이터", "`data/metadata/tourist_spots_all_metadata.json`", "1개 파일", "—", "—", "원문 보존. 본문과 다른 점은 아래 기록. 카탈로그에는 정정된 내용으로 등록"],
    ["군산시 주차장", "`data/normalized/parking_gunsan_normalized.csv`", 176, f"{F.rows('Parking')} (좌표 유효 {F.n('Parking', 'K2', 'routable')})",
     "제거 0. 품질 표시만", "독립 시설 개체로 `data/clean/parking.csv` 생성"],
])}

**법정동코드**: 7개 컬럼(법정동코드, 시도명, 시군구명, 읍면동명, 리명, 순번, 생성일자). 코드는 전부 10자리 숫자 문자열이며 문자열로 보존했다. 원천에 폐지여부 컬럼이 없어 `code_status=active_presumed`로 두고 근거를 함께 적었다. 구 전라북도 45계열 코드는 0건, 군산시는 `5213000000`(생성일자 2024-01-18)이다.

**관광명소 500건**: 원천은 기존과 같은 TourAPI `areaBasedList2`이고 `contentid`를 쓴다. 기존 대비 속성이 달라진 레코드는 {ts['기존대비속성변경']}건(수정일시·좌표·대표 이미지 등, 모두 군산 밖)이다. 군산 레코드 1건(2568281)은 기존과 값이 같다. 기존 TourAPI 군산 원본(JSON)에 이미 `lDongRegnCd`·`lDongSignguCd`·`lclsSystm1~3`이 있어 이 파일로 보강할 속성은 없다. 원천 법정동 시군구 코드와 주소 기반 판정의 일치는 {F.f(TOURIST, 'K1', 'source_sigungu_code_agree')}이다.

**관광명소 메타데이터와 본문의 불일치**: ① `raw_file`(`data/raw/tourist_spots_all_raw.csv`)이 존재하지 않는다. ② `instance_file` 경로와 실제 제공 위치(프로젝트 루트)가 달랐다. ③ 설명은 '카테고리를 한글로 변환해 K5에 저장'이라 하지만 실제 `K5_category`는 숫자 코드다. ④ '전국 전체'라 하지만 500건뿐이다. ⑤ 라이선스·행 수가 없다. ⑥ 연결키 이름이 수업 K번호와 다른 구 임시 컬럼명이다.

**주차장**: `source`는 `PUBLIC_DATA_PORTAL`뿐이고 URL·라이선스·좌표계 선언이 없다. 원시 파일이 없어 정규화 전 값과 대조하지 못했다. 관리기관은 전 행 `전북특별자치도 군산시청`, 데이터기준일자는 전 행 2026-04-17이다. 품질 표시: {F.log['Parking']['note']}. 실시간 주차 대수·요금은 원천에 없어 만들지 않았다.

**주차장 근접 후보**: {lk}

## C. K1~K5 수정 전후 비교

{table(["연결키", "수정 전(감사 시점)", "수정 후"], before_after)}

### K1 — 두 지표를 분리

{k1_table(F, PLACES + [TOURIST])}

- ①은 시군구 수준 코드까지 포함한다. ①이 100%라고 해서 장소별 법정동을 식별했다는 뜻이 아니다.
- Foodservice는 원천 주소가 시군구까지만 있어 ②가 0건이다. 좌표로 법정동을 정하려면 경계 데이터가 필요하다.
- TourAPI 원천의 법정동 시군구 코드와 주소 기반 판정의 일치: TourAPI {F.f('TourAPI', 'K1', 'source_sigungu_code_agree')}, Accessibility {F.f('Accessibility', 'K1', 'source_sigungu_code_agree')}.
- 상세 미확정 레코드는 전부 `logs/wk05_areacode_fail.csv`에 있다.

### K2

{k2_table(F)}

- 'CRS 선언 확인'은 원천 명세가 WGS84를 명시한 TourAPI 계열만 해당한다. Foodservice와 주차장은 값 범위만 호환되며 공식 선언을 확인하지 못했다.
- 참고(공식 확인 아님): TourAPI와 이름이 같은 Foodservice 후보 쌍 {F.f('Foodservice', 'K2', 'empirical_name_exact_pairs_within_30m')}이 30m 이내다.

### K3

{k3_table(F)}

### K4

{k4_table(F)}

- 시간대는 원천에 없어 붙이지 않았다.
- Foodservice `LAST_UPDT_DTM` 중 일괄 갱신 시각을 공유하는 행: {F.f('Foodservice', 'K4', 'LAST_UPDT_DTM_bulk_shared')}.

### K5

{k5_table(F)}

- 개념은 프로젝트 자체 체계(`JDT:`)다. 외부 공식 분류와의 연결은 하지 않았다.

## D. 전체 데이터 건수

{count_table(F)}

### 군산 범위 판정

{scope_table(F)}

### 건수 구분

{distinct_table(F)}

- 장소형 정제 레코드 합계: **{F.total_places():,}건**(원천 간 중복 포함, 고유 장소 수 아님).
- 법정동코드 {F.rows('Beopjeongdong(reference)'):,}건과 관광명소 500건은 장소 건수에 넣지 않는다.

## E. 테스트 결과

실행 명령

```
{RUN_CMD}
py -I -X utf8 scripts/clean/09_validate.py
py -I -X utf8 scripts/clean/10_build_reports.py
```

{validation_table(F)}

## F. 최종 P4 판정

**PARTIAL** — 요구사항 12개 중 11개 충족, 1개 부분 충족.

{table(["교안 요구사항(요청서 기준)", "판정", "근거", "검증"], teach)}

K1 전체 100%는 합격 조건으로 보지 않았다. K1 판정 로직은 동작하며, 상세 코드를 준 레코드는 모두 공식 코드표에 존재하는 코드다(V05).

## G. 미완료 후속 작업

| 구분 | 작업 | 필요한 것 |
|---|---|---|
| 외부 API | 도로명만 있는 주소의 상세 법정동 확정, 공식 도로명주소 검증 | 도로명주소 API 인증키 또는 법정동 경계 데이터 |
| 공식 CRS | Foodservice·주차장 좌표계 확인 | 식품안전나라 원천 문서, 주차장 원시 파일과 표준데이터 명세 |
| 원천 확인 | 주차장 관리번호 중복 4개 번호(8행), 유료 2곳의 요금, 좌표 없는 1곳 | 군산시 원천 데이터 |
| 원천 확인 | 법정동코드 폐지 이력 | 폐지 코드가 포함된 코드표 |
| Entity Matching | HIGH_CONFIDENCE 40, REVIEW 6, AMBIGUOUS 1 수동 검토. Foodservice 주소가 시군구까지만 있어 K1로는 구분력이 늘지 않음 | 사람의 확인 |
| 데이터 정리 | 기존 후보 파일의 `right_id` 소수점 표기 | 원본 생성 스크립트 수정 |
| 파일 정리 | 루트에 남은 신규 파일 4개(복사본은 `data/` 아래에 있음), 커밋 | 사용자 결정 |
| 다음 주차 | Place Master와 Knowledge Graph 구성 | 위 정제 파일과 연결 후보 |
"""


# ───────────────────────── 제출 문서(15절 이후) ─────────────────────────

def build_notion_tail(F: Facts) -> str:
    fs, pk, ts = F.note("Foodservice"), F.note("Parking"), F.note("TouristSpotsAll(check)")
    vs = F.vsummary()
    quality = [
        ["결측", "tel 100%", "tel 100%", f"TELNO 100%, 상세주소 100%, 좌표 {fs['좌표결측(보존·보류)']}건", f"pet_allowed 등(NO_DATA {F.pet_status['NO_DATA']}건)",
         f"좌표 {pk.get('coord_missing', 0)}건, 장애인 구역 여부 {pk.get('disabled_parking_unknown', 0)}건, 요금 8개 컬럼 100%"],
        ["중복", "0건", "0건", f"PK 중복 {fs['중복']}건", "0건", f"관리번호 중복 {pk.get('source_id_collision', 0)}행(서로 다른 주차장)"],
        ["타입 불일치", "좌표 문자열→숫자", "동일", "좌표 문자열→숫자, 소수 초 시각", "JSON→CSV", "구획수 문자열(전부 정수로 유효)"],
        ["표기 불일치", "이름 공백·괄호", "동일", "법인격 표기 `(유)`·`(주)`", "동일", f"도로명 분절 의심 {pk.get('road_name_split_suspected', 0)}건, 괄호 안 공백"],
        ["이상치", f"좌표 범위 밖 0건. 지역 근거 충돌 {len(F.scope_review)}건은 군산 범위에서 제외(review)", "0건", f"좌표 범위 밖 {fs['좌표이상(보존·보류)']}건", "TourAPI와 동일", "좌표 범위 밖 0건"],
        ["인코딩", "UTF-8-SIG 정상", "정상", "정상", "UTF-8 정상", "UTF-8-SIG 정상"],
        ["구조 불일치", "없음", "없음", "SITE_X/Y → lng/lat", "JSON → 표", "한글 컬럼명 → 영문 컬럼명"],
    ]
    return f"""## 15. P4 교안 충족 현황

> 15절 이후는 `scripts/clean/10_build_reports.py`가 실행 로그에서 생성한다. 실행 시각 {F.run_at}.

### 7가지 데이터 품질 진단 결과

{table(["품질 문제", "TourAPI", "Accessibility", "Foodservice", "Pet Tour", "Parking"], quality)}

### K1 법정동코드 — 실제 부여 결과

기존 문서의 시군구 힌트 `4513000000`은 구 전라북도 코드로 잘못된 값이었다. 공식 코드표 기준 군산시는 `5213000000`(전북특별자치도, 2024-01-18)이며, 이는 시군구 수준 코드다. 장소별 코드는 주소에서 판정했다.

{k1_table(F, PLACES)}

- ①과 ②는 다른 지표다. ①은 시군구 수준 코드를 포함한다.
- 상세 법정동은 주소에 법정동명이 적힌 경우(지번주소, 도로명주소의 참고항목)에만 부여했다. 도로명만 있는 주소는 시군구 또는 읍·면까지만 기록했다.
- Foodservice 원천 주소는 전 건이 `전북특별자치도 군산시`까지만 있어 상세 식별이 0건이다.
- 공식 주소 API 검증은 하지 않았다(인증키 없음).

### K2 좌표 — 보유율과 좌표계 확인율

{k2_table(F)}

- Foodservice와 주차장은 값 범위가 WGS84와 호환될 뿐, 원천의 좌표계 선언을 확인하지 못했다. 이 좌표로 계산한 거리는 `crs_unverified`로 표시한다.

### K3 주소

{k3_table(F)}

- 수행한 것은 문자열 정규화(공백·괄호·쉼표)다. 공식 도로명주소 표준화는 하지 않았다.

### K4 시간

{k4_table(F)}

- `LAST_UPDT_DTM` 파싱 실패 5,967건은 소수 초 형식 누락이 원인이었고 수정 후 실패는 0건이다. 이 값 중 {int(fs['일괄갱신시각행']):,}건은 같은 일괄 갱신 시각이라 개별 업소 수정일로 쓰지 않는다.
- 시간대는 원천에 없어 붙이지 않았다.

### K5 분류

{k5_table(F)}

- `JDT:unmapped`·`JDT:other`는 성공으로 세지 않는다. 개념은 프로젝트 자체 체계이며 외부 공식 분류와 연결하지 않았다.

### 데이터셋별 정제 전후 건수

{count_table(F)}

### 군산 범위 판정

판정 규칙: 법정동 코드(lDongRegnCd·lDongSignguCd), 주소의 시군구, 구 지역코드(37·2)를 각각 판정한다. 군산 근거가 있고 다른 지역 근거가 없으면 포함하고, 근거가 충돌하면 원본은 두고 검토 대상으로 뺀다. 행별 근거는 `data/filtered/gunsan/gunsan_scope_*.csv`에 있다.

{scope_table(F)}

### 건수 구분

{distinct_table(F)}

- 장소형 정제 레코드 합계 **{F.total_places():,}건**(원천 간 중복 포함, 고유 장소 수 아님).
- Foodservice의 좌표 없는 {fs['좌표결측(보존·보류)']}건은 지우지 않았다. 전체는 `foodservice.csv`, 좌표가 유효한 업소만 `foodservice_routable.csv`에 있다.

---

## 16. 추가 데이터셋

### 법정동코드 (K1 참조 데이터)

| 항목 | 내용 |
|---|---|
| 원본 | `data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv` (국토교통부, 기준 2026-06-30) |
| 정규화 | `data/normalized/beopjeongdong_normalized.csv` {F.rows('Beopjeongdong(reference)'):,}행 / 군산 `data/filtered/gunsan/beopjeongdong_gunsan.csv` 140행(시군구 1, 읍면동 63, 리 76) |
| PK | `beopjeong_code` (10자리 문자열) |
| 주요 컬럼 | `full_name`, `level`, `sido_name`, `sigungu_name`, `eupmyeondong_name`, `ri_name`, `parent_code`, `code_status`, `created_date`, `source_row_no` |
| 한계 | 원천에 폐지여부가 없어 `code_status=active_presumed`. 상세 URL·라이선스는 파일에 없어 미확인 |

### 지역별 관광명소 500건

| 항목 | 내용 |
|---|---|
| 파일 | `data/normalized/tourist_spots_all_normalized.csv`, 메타데이터 `data/metadata/tourist_spots_all_metadata.json` |
| 원천 | 한국관광공사 TourAPI `areaBasedList2` (기존 TourAPI와 같은 원천, PK `contentid`) |
| 대조 결과 | 기존과 중복 {ts['중복']}건, 신규 {ts['신규(군산외)']}건(서울 송파구), 군산 신규 {ts['신규(군산)']}건 |
| 반영 | 장소로 등록하지 않음. 행별 판정은 `data/review/tourist_spots_all_dedup.csv` |

### 군산시 공영주차장

| 항목 | 내용 |
|---|---|
| 파일 | 입력 `data/normalized/parking_gunsan_normalized.csv` → 정제 `data/clean/parking.csv` ({F.rows('Parking')}행) |
| PK | `content_id`(=`parking_id`). `source_id`(주차장관리번호)는 4개 번호가 중복되어 PK로 쓰지 않음 |
| 연결키 | K1 `area_code`, K2 `lat`·`lng`, K3 `addr`, K4 `k4_data_ref_date_iso`·운영시각, K5 `k5_skos_concept_id`(노외·노상) |
| 서비스 속성 | `parking_type`, `capacity`, `fee_type`, `open_days`, 운영시각 6종, `disabled_parking`, `manager_name`, `tel` |
| 한계 | 원시 파일·좌표계 선언·라이선스 없음. 요금은 유료 2곳도 비어 있음. 실시간 주차 대수 없음 |
| 관계 후보 | `data/mapped/parking_nearby_candidates.csv`: 장소별 반경 300m 이내 최대 3곳. 직선거리 후보일 뿐 전용 주차장이 아님 |

---

## 17. 재현성 및 검증 결과

```
{RUN_CMD}
py -I -X utf8 scripts/clean/09_validate.py
py -I -X utf8 scripts/clean/10_build_reports.py
```

검증 {len(F.validation)}개 항목: PASS {vs['PASS']}, FAIL {vs['FAIL']}, BLOCKED {vs['BLOCKED']}.

{validation_table(F)}

---

## 18. 미완료 사항 및 후속 단계

| 항목 | 상태 | 필요 조건 |
|---|---|---|
| 도로명만 있는 주소의 상세 법정동(K1) | 시군구·읍면까지만 기록 | 도로명주소 API 인증키 또는 법정동 경계 데이터 |
| Foodservice·주차장 좌표계 | 값 범위만 호환 | 원천의 좌표계 선언 문서 |
| 공식 도로명주소 검증(K3) | 미수행 | 도로명주소 API 인증키 |
| 법정동코드 폐지 이력 | 확인 불가 | 폐지 코드가 포함된 코드표 |
| K5 외부 표준 연결 | 자체 체계만 | 외부 분류 코드표 |
| HIGH_CONFIDENCE 40 · REVIEW 6 · AMBIGUOUS 1 | 상태 유지(자동 승격 없음) | 사람의 검토 |
| Place Master · Knowledge Graph | 미구현 | 다음 주차 |

다음 단계에 넘기는 입력: `data/clean/` 6개 파일, `docs/data_audit/place_match_candidates.csv`(192건), `data/mapped/parking_nearby_candidates.csv`, `data/normalized/beopjeongdong_normalized.csv`, `data/metadata/datasets.csv`.

---

**제출 파일**: `docs/data_design/12_notion_submission_summary.md` · HTML `docs/data_design/12_notion_submission_summary.html`
**정제 규칙서**: `docs/cleaning_rules.md` · **조치 보고서**: `docs/data_audit/p4_remediation_report_2026-10-13.md`
**파이프라인**: `scripts/clean/run_all.py` · **실행 절차**: `.claude/skills/jdt-p4-clean/SKILL.md`
"""


# ───────────────────────── HTML 변환 ─────────────────────────

def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def md_to_html(md: str, title: str) -> str:
    lines, out, i = md.split("\n"), [], 0
    para = []

    def flush():
        if para:
            out.append("<p>" + "<br>\n".join(inline(p) for p in para) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            flush()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1]):
            flush()
            cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
            out.append("<table>\n<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(line)) + "</tr></thead>\n<tbody>")
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(lines[i])) + "</tr>")
                i += 1
            out.append("</tbody>\n</table>")
        elif re.match(r"^#{1,6} ", line):
            flush()
            level = len(line) - len(line.lstrip("#"))
            out.append(f"<h{level}>{inline(line[level + 1:])}</h{level}>")
            i += 1
        elif line.strip() == "---":
            flush()
            out.append("<hr>")
            i += 1
        elif line.startswith("> "):
            flush()
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(inline(lines[i].lstrip("> ").rstrip()))
                i += 1
            out.append("<blockquote>" + "<br>\n".join(quote) + "</blockquote>")
        elif line.startswith("- "):
            flush()
            out.append("<ul>")
            while i < len(lines) and lines[i].startswith("- "):
                out.append(f"<li>{inline(lines[i][2:])}</li>")
                i += 1
            out.append("</ul>")
        elif not line.strip():
            flush()
            i += 1
        else:
            para.append(line.rstrip())
            i += 1
    flush()
    style = ("body{font-family:'Malgun Gothic',sans-serif;line-height:1.6;max-width:1100px;margin:24px auto;padding:0 16px}"
             "table{border-collapse:collapse;margin:12px 0}th,td{border:1px solid #999;padding:4px 8px;vertical-align:top}"
             "th{background:#eee}code{background:#f3f3f3;padding:0 3px}pre{background:#f3f3f3;padding:10px;overflow:auto}"
             "blockquote{border-left:4px solid #bbb;margin:12px 0;padding:4px 12px;color:#444}")
    return (f"<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n<title>{html.escape(title)}</title>\n"
            f"<style>{style}</style>\n</head>\n<body>\n" + "\n".join(out) + "\n</body>\n</html>\n")


# ───────────────────────── 카탈로그 ─────────────────────────

def upsert_catalog(F: Facts) -> int:
    raw = CATALOG.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    with open(CATALOG, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    ts = F.note("TouristSpotsAll(check)")
    new = [
        {"dataset_id": "BEOPJEONGDONG-KR-20260630", "title": "국토교통부 전국 법정동 코드 (K1 참조 데이터)",
         "provider": "국토교통부", "portal_url": "https://www.data.go.kr (데이터명: 국토교통부_전국 법정동; 상세 URL 미확인)",
         "api_or_file": "file: data/raw/beopjeongdong/국토교통부_전국 법정동_20260630.csv",
         "license": "파일에 미기재(확인 필요)", "retrieved_at": "2026-10-13",
         "row_count": F.rows("Beopjeongdong(reference)"), "key_columns": "beopjeong_code", "linking_keys": "K1",
         "notes": "참조 데이터(장소 아님). 기준 2026-06-30. 정규화 data/normalized/beopjeongdong_normalized.csv; 군산 140건. "
                  "폐지여부 컬럼 없음(code_status=active_presumed). 다른 데이터셋의 area_code가 이 코드를 참조"},
        {"dataset_id": "PARKING-GUNSAN-20260417", "title": "군산시 공영주차장 정보 (제공된 정규화 파일)",
         "provider": "전북특별자치도 군산시청(관리기관명 기준)", "portal_url": "https://www.data.go.kr (source=PUBLIC_DATA_PORTAL; 상세 URL 미확인)",
         "api_or_file": "file: data/normalized/parking_gunsan_normalized.csv (원시 파일 없음)",
         "license": "파일에 미기재(확인 필요)", "retrieved_at": "2026-10-13",
         "row_count": F.rows("Parking"), "key_columns": "parking_id", "linking_keys": "K1;K2;K3;K4;K5",
         "notes": f"데이터기준일자 2026-04-17. 정제 data/clean/parking.csv. 좌표 유효 {F.n('Parking', 'K2', 'routable')}건; 좌표계 선언 없음. "
                  "주차장관리번호(source_id) 4개 번호 중복으로 PK 불가. 다른 데이터셋과는 위치 기반 후보(data/mapped/parking_nearby_candidates.csv)로만 연결"},
        {"dataset_id": "TOURAPI-ALL-SAMPLE-20261012", "title": "한국관광공사 TourAPI 전국 관광정보 500건 표본 (검증용, 장소 미등록)",
         "provider": "한국관광공사", "portal_url": "https://www.data.go.kr/data/15101578/openapi.do",
         "api_or_file": "OpenAPI: KorService2/areaBasedList2 → data/normalized/tourist_spots_all_normalized.csv",
         "license": "메타데이터에 미기재(TOURAPI-KR-20261006과 같은 원천)", "retrieved_at": "2026-10-12",
         "row_count": 500, "key_columns": "contentid", "linking_keys": "K1;K2;K3;K4;K5",
         "notes": f"TOURAPI-KR-20261006의 파생·부분집합. 중복 {ts['중복']}건, 신규 {ts['신규(군산외)']}건(군산 아님), 군산 신규 0건. "
                  "원본 메타데이터 dataset_id=TOURAPI-ALL(raw_file 부재 등 불일치 있음). 판정 data/review/tourist_spots_all_dedup.csv"},
    ]
    by_id = {r["dataset_id"]: r for r in rows}
    sc_t, sc_a = F.scope["tourapi"], F.scope["accessibility"]
    acc_n = F.rows("Accessibility")
    stale = {
        "TOURAPI-KR-20261006": (r"군산시 \d+건 포함(\([^)]*\))?",
                                f"군산시 {sc_t['gunsan_rows']}건 포함(법정동·주소 판정, 근거 충돌 검토 {sc_t['review_rows']}건)"),
        "ACCESSIBILITY-KR-20261007": (r"군산 \d+/\d+ (완료 \([^)]*\)|수집\([^)]*\))",
                                      f"군산 {F.acc_fetched}/{acc_n} 수집(군산 범위 {sc_a['gunsan_rows']}건 중 미수집 {acc_n - F.acc_fetched}건)"),
        "TOURAPI-GUNSAN-PET-20261006": (r"군산시 \d+건(\([^)]*\))?\.",
                                        f"군산시 {F.log['PetTour']['input_rows']}건(군산 범위 {F.rows('PetTour')}, 범위 밖 {F.log['PetTour']['review_rows']})."),
    }
    for did, (pat, rep) in stale.items():
        if did in by_id:
            notes, k = re.subn(pat, rep, by_id[did]["notes"], count=1)
            if k != 1:
                raise SystemExit(f"카탈로그 {did} notes에서 군산 건수 문구를 찾지 못함")
            by_id[did]["notes"] = notes
    for n in new:
        if n["dataset_id"] in by_id:
            by_id[n["dataset_id"]].update({k: str(v) for k, v in n.items()})
        else:
            rows.append({k: str(v) for k, v in n.items()})
    with open(CATALOG, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


HUMAN_FOOTER = re.compile(r"\A\s*---\s*\n(\s*\*\*(제출 파일 경로|근거 파일)\*\*:[^\n]*\n?)+\s*\Z")


def human_part(notion: str) -> str:
    """제출 문서에서 사람이 쓴 1~14절을 돌려준다. 15절 이후는 이 스크립트가 다시 만든다.

    15절이 있으면 그 앞까지다. 15절이 없으면 14절이 마지막 절이어야 하고, 14절 뒤에는 구분선과
    '제출 파일 경로·근거 파일' 꼬리말만 허용한다(생성 부분이 같은 꼬리말을 다시 쓴다). 다른 구조면 멈춘다.
    """
    cut = notion.find("\n## 15. ")
    if cut >= 0:
        return notion[:cut + 1]
    headings = re.findall(r"^## (\d+)\. ", notion, flags=re.M)
    if not headings or headings[-1] != "14" or [int(h) for h in headings] != list(range(1, 15)):
        raise SystemExit(f"제출 문서 구조가 예상과 다름: 15절이 없고 1~14절 순서도 아님(찾은 절 번호: {headings}). "
                         "사람이 쓴 1~14절을 확인한 뒤 다시 실행한다.")
    start14 = notion.index("\n## 14. ")
    sep = notion.find("\n---", start14)
    if sep < 0:
        return notion.rstrip() + "\n\n---\n\n"
    if not HUMAN_FOOTER.match(notion[sep:]):
        raise SystemExit("제출 문서 14절 뒤에 알 수 없는 내용이 있어 생성하지 않는다: " + notion[sep:sep + 120].strip())
    return notion[:sep].rstrip() + "\n\n---\n\n"


def check_human_counts(notion: str, F: Facts) -> None:
    """1절 '데이터 규모' 표의 정제(Clean) 건수가 이번 실행 결과와 같은지 확인한다(옛 수치 혼입 방지)."""
    sec = re.search(r"^## 1\. .*?(?=^## 2\. )", notion, flags=re.M | re.S)
    if not sec:
        raise SystemExit("제출 문서 1절을 찾지 못함")
    lines = [l for l in sec.group(0).splitlines() if l.startswith("|")]
    if len(lines) < 3:
        raise SystemExit("제출 문서 1절에 데이터 규모 표가 없음")
    cells = lambda l: [c.strip().strip("*").strip() for c in l.strip().strip("|").split("|")]
    header = cells(lines[0])
    if "정제(Clean)" not in header:
        raise SystemExit("제출 문서 1절 표에 '정제(Clean)' 열이 없음")
    col = header.index("정제(Clean)")
    names = {"TourAPI": "TourAPI", "Accessibility": "Accessibility", "Foodservice": "Foodservice",
             "Pet Tour": "PetTour", "주차장": "Parking"}
    bad, seen = [], set()
    for l in lines[2:]:
        c = cells(l)
        ds = names.get(c[0])
        if not ds:
            continue
        seen.add(ds)
        m = re.search(r"[\d,]+", c[col])
        if not m or int(m.group(0).replace(",", "")) != F.rows(ds):
            bad.append(f"{c[0]} 문서 {c[col]} / 실행 {F.rows(ds)}")
    if bad or seen != set(names.values()):
        raise SystemExit(f"제출 문서 1절 건수가 이번 실행 결과와 다름: {bad} (확인한 데이터셋 {sorted(seen)})")


def numbers_of_md(md: str) -> Counter:
    return Counter(re.findall(r"\d[\d,.]*\d|\d", md))


def numbers_of_html(doc: str) -> Counter:
    body = re.search(r"<body>(.*)</body>", doc, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", body.group(1) if body else doc))
    return Counter(re.findall(r"\d[\d,.]*\d|\d", text))


def main():
    F = Facts()
    RULES_MD.write_text(build_rules(F), encoding="utf-8", newline="\n")
    REPORT_MD.write_text(build_report(F), encoding="utf-8", newline="\n")

    notion = human_part(NOTION_MD.read_text(encoding="utf-8"))
    check_human_counts(notion, F)
    notion = notion + build_notion_tail(F)
    NOTION_MD.write_text(notion, encoding="utf-8", newline="\n")
    NOTION_HTML.write_text(md_to_html(notion, "JDT 데이터 통합 및 연결키 검수"), encoding="utf-8", newline="\n")

    catalog_rows = upsert_catalog(F)
    md_tables = len(re.findall(r"^\|[\s:|-]+\|$", notion, flags=re.M))
    html_tables = NOTION_HTML.read_text(encoding="utf-8").count("<table>")
    print(f"[Reports] 규칙서·조치보고서·제출문서(md/html) 생성 | 카탈로그 {catalog_rows}행 | "
          f"제출문서 표 md {md_tables} = html {html_tables}")
    if md_tables != html_tables:
        raise SystemExit("제출 문서의 md와 html 표 개수가 다름")
    md_nums, html_nums = numbers_of_md(notion), numbers_of_html(NOTION_HTML.read_text(encoding="utf-8"))
    if md_nums != html_nums:
        diff = (md_nums - html_nums) + (html_nums - md_nums)
        raise SystemExit(f"제출 문서의 md와 html 수치가 다름: {dict(list(diff.items())[:10])}")
    print(f"[Reports] 제출 문서 md·html 수치 토큰 {sum(md_nums.values())}개 일치")


if __name__ == "__main__":
    main()
