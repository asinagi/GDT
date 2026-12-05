"""P0-A 매핑어휘표 79행 ↔ 실제 RDF.

세 상태를 따로 잰다.
  DESIGN          어휘표가 적은 것: 설계 어휘(매핑 어휘 열), '그래프 반영' 열(O), 비고의 '그래프:' 문장, 검토상황
  GENERATED       실제 그래프: 그 행의 데이터셋에 속한 노드(장소·원천 레코드·조건·행정구역·데이터셋)에서 설계 어휘 경로를 따라가
                  그 행의 정제(또는 원천) 값이 실제로 나오는지. '그래프 어딘가에 술어가 있음'은 판정에 쓰지 않고 따로 naive 열로만 보인다.
  SOURCE_VERIFIED audit_source_values.py 결과(evidence/mapping_coverage.csv)

출력: evidence/mapping_79_rows.csv, evidence/mapping_discrepancies.csv, evidence/mapping_prior_rules_compare.csv,
      evidence/mapping_generator_manifest_compare.csv, checks/audit_mapping.json
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (BASE, EVID, PII_COLUMNS, PROV, RDF_TYPE, RDFS, ROOT, VOC, WORKBOOK, Checks, curie, expand, load_check,  # noqa: E402
                     fmt_obj, load_graph, read_csv, rel, short, write_csv)

CLEAN = {"t": ROOT / "data/clean/tour_spots.csv", "a": ROOT / "data/clean/accessibility.csv", "p": ROOT / "data/clean/pet_tour.csv",
         "f": ROOT / "data/clean/foodservice.csv", "k": ROOT / "data/clean/parking.csv"}
DSN = {"t": "tourapi", "a": "accessibility", "p": "pettour", "f": "foodservice", "k": "parking"}
F_TOUR_RAW = ROOT / "data/filtered/gunsan/tourapi_gunsan_source_items.json"
F_FOOD_RAW = ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv"
F_BEOP = ROOT / "data/normalized/beopjeongdong_normalized.csv"
F_CAT = ROOT / "data/metadata/datasets.csv"
F_MANIFEST = ROOT / "data/jsonld/manifest.json"
F_1204 = ROOT / "reports/gdt-visualization-redesign-2026-12-04/data/derived/sceneD2_mapping_rows.csv"
F_1203 = ROOT / "docs/data_design/GDT_매핑_보기_assets/data/matrix.js"
F_GEN = "scripts/jsonld/mapping_graph.py"

# 같은 레코드에서 이미 다른 행으로 매핑된 정제 열(값 역조회 때 '그 값이 이 열에서 왔다'고 볼 수 없는 경우를 가른다)
MAPPED = {"t": ["content_id", "name", "addr", "zipcode", "tel", "lat", "lng", "k4_created_iso", "k4_modified_iso"],
          "a": ["content_id", "name", "k4_created_iso", "k4_modified_iso"], "p": ["content_id", "name"],
          "f": ["content_id", "license_no", "name", "addr", "lat", "lng", "k4_license_date_iso"],
          "k": ["content_id", "source_id", "name", "addr", "lat", "lng", "capacity", "k4_data_ref_date_iso"]}


def V(col):
    return ("col", col)


def VI(col):
    """종단 IRI의 마지막 마디나 그 노드의 skos:notation이 값과 같으면 일치."""
    return ("iri_local", col)


def VF(fn):
    return ("fn", fn)


def VR(col):
    return ("raw", col)


def pr(term, scope, path, value=None):
    return {"term": term, "scope": scope, "path": path, "value": value}


TRUE_FALSE = {"무료": "true", "유료": "false", "Y": "true", "N": "false"}

# 행 번호(어휘표 '번호') → 측정 명세. 경로의 'a:X'는 그 지점 노드의 rdf:type X 확인.
SPEC = {
    1: dict(probes=[pr("kogdt:sourceId", "S.t", ("kogdt:sourceId",), V("content_id"))]),
    2: dict(probes=[pr("schema:name", "P.t", ("schema:name",), V("name")), pr("schema:name", "S.t", ("schema:name",), V("name"))]),
    # 2026-12-04 수정 후 설계: 장소 → schema:address → schema:PostalAddress 노드(schema:name = 전체 주소, schema:postalCode = 우편번호)
    3: dict(probes=[pr("schema:address", "P.t", ("schema:address", "schema:name"), V("addr"))],
            design=[("주소 노드가 schema:PostalAddress", "P.t", ("schema:address", "a:schema:PostalAddress"))]),
    4: dict(probes=[pr("schema:postalCode", "P.t", ("schema:address", "a:schema:PostalAddress", "schema:postalCode"), V("zipcode"))],
            design=[("장소에 직접 붙은 schema:postalCode(0이어야 함)", "P.t", ("schema:postalCode",))]),
    5: dict(probes=[pr("schema:telephone", "P.t", ("schema:telephone",), V("tel"))]),
    6: dict(probes=[pr("schema:latitude", "P.t", ("schema:latitude",), V("lat")), pr("schema:longitude", "P.t", ("schema:longitude",), V("lng"))]),
    7: dict(probes=[pr("kogdt:inAdminArea", "P.t", ("kogdt:inAdminArea",), VI("area_code"))]),
    8: dict(probes=[pr("kogdt:category", "P.t", ("kogdt:category",), VI("k5_skos_concept_id")), pr("rdf:type", "P.t", ("rdf:type",))]),
    9: dict(probes=[pr("skos:notation", "P.t", ("kogdt:category", "skos:notation"), V("cat3")),
                    pr("skos:ConceptScheme", "P.t", ("kogdt:category", "skos:inScheme", "a:skos:ConceptScheme"))]),
    10: dict(probes=[pr("skos:notation", "P.t", ("kogdt:category", "skos:notation"), V("lclsSystm3")),
                     pr("skos:broader", "P.t", ("kogdt:category", "skos:broader"), VI("lclsSystm2")),
                     pr("skos:ConceptScheme", "P.t", ("kogdt:category", "skos:inScheme", "a:skos:ConceptScheme"))]),
    11: dict(probes=[pr("dcterms:created", "S.t", ("dcterms:created",), V("k4_created_iso"))]),
    12: dict(probes=[pr("dcterms:modified", "S.t", ("dcterms:modified",), V("k4_modified_iso"))]),
    13: dict(probes=[pr("schema:image", "P.t", ("schema:image",), VI("first_image")),
                     pr("schema:ImageObject", "P.t", ("schema:image", "a:schema:ImageObject"))]),
    14: dict(probes=[pr("schema:license", "P.t", ("schema:license",), VR("cpyrhtDivCd")), pr("schema:license", "S.t", ("schema:license",), VR("cpyrhtDivCd"))]),
    15: dict(probes=[pr("kogdt:crsStatus", "P.t", ("kogdt:crsStatus",), VI("k2_crs_status"))]),
    16: dict(lookup=("t", ["tourapi_area_code", "tourapi_sigungu_code"])),
    17: dict(lookup=("t", ["name_norm", "name_comparison_key"])),
    18: dict(lookup=("t", ["tourapi_ldong_regn_cd"])),
    19: dict(lookup=("t", ["tourapi_ldong_signgu_cd"])),
    20: dict(probes=[pr("kogdt:hasSourceRecord", "PT.a", ("kogdt:hasSourceRecord",), VF(lambda r: f"{BASE}source/accessibility/{r['content_id']}"))]),
    21: dict(probes=[pr("schema:name", "S.a", ("schema:name",), V("name"))]),
    # 2차 점검: 같은 장소에 반려동물 판정에서 파생된 특징(…/feature/pet-accompany, 31번 행)이 달릴 수 있다. 무장애 상세의 것이 아니므로 뺀다.
    22: dict(probes=[pr("schema:amenityFeature", "PT.a", ("schema:amenityFeature", "!iri:/feature/pet-accompany")),
                     pr("schema:LocationFeatureSpecification", "PT.a", ("schema:amenityFeature", "!iri:/feature/pet-accompany", "a:schema:LocationFeatureSpecification"))],
             cond="C.acc.detail"),
    23: dict(probes=[pr("dcterms:created", "S.a", ("dcterms:created",), V("k4_created_iso")), pr("dcterms:modified", "S.a", ("dcterms:modified",), V("k4_modified_iso"))]),
    24: dict(probes=[pr("kogdt:reasonCode", "C.acc.nc", ("kogdt:reasonCode",), VF(lambda r: f"{BASE}concept/reasonCode/ACC_DETAIL_NOT_COLLECTED"))]),
    25: dict(lookup=("a", ["addr"])),
    26: dict(lookup=("a", ["tel"])),
    27: dict(lookup=("a", ["lat"])),
    28: dict(lookup=("a", ["lng"])),
    29: dict(lookup=("a", ["tourapi_area_code"])),
    30: dict(probes=[pr("kogdt:hasSourceRecord", "PT.p", ("kogdt:hasSourceRecord",), VF(lambda r: f"{BASE}source/pettour/{r['content_id']}"))]),
    31: dict(probes=[pr("kogdt:conditionStatus", "C.pet.type", ("kogdt:conditionStatus",)), pr("kogdt:qualifier", "C.pet.type", ("kogdt:qualifier",)),
                     pr("schema:amenityFeature", "PT.p.met", ("schema:amenityFeature", "iri:/feature/pet-accompany"))]),
    32: dict(probes=[pr("schema:description", "S.p", ("schema:description",),
                        VF(lambda r: "\n".join(v for v in (r["acmpy_psbl_cpam"], r["acmpy_need_mtr"], r["etc_acmpy_info"]) if v)))]),
    33: dict(probes=[pr("kogdt:reasonCode", "C.pet.status", ("kogdt:reasonCode",))]),
    34: dict(lookup=("p", ["acmpy_psbl_cpam"])),
    35: dict(lookup=("p", ["etc_acmpy_info"])),
    36: dict(probes=[pr("kogdt:sourceId", "S.f", ("kogdt:sourceId",), V("content_id"))]),
    37: dict(probes=[pr("schema:identifier", "S.f", ("schema:identifier",)), pr("schema:PropertyValue", "S.f", ("schema:identifier", "a:schema:PropertyValue")),
                     pr("schema:propertyID", "S.f", ("schema:identifier", "schema:propertyID"), VF(lambda r: "LCNS_NO")),
                     pr("schema:value", "S.f", ("schema:identifier", "schema:value"), V("license_no"))]),
    38: dict(probes=[pr("schema:name", "P.f", ("schema:name",), V("name")), pr("schema:name", "S.f", ("schema:name",), V("name"))]),
    39: dict(probes=[pr("kogdt:category", "P.f", ("kogdt:category",), VI("k5_skos_concept_id")), pr("rdf:type", "P.f", ("rdf:type",)),
                     pr("schema:FoodEstablishment", "P.f", ("a:schema:FoodEstablishment",)), pr("schema:Bakery", "P.f", ("a:schema:Bakery",))]),
    40: dict(probes=[pr("schema:address", "P.f", ("schema:address", "schema:name"), V("addr"))]),
    41: dict(probes=[pr("schema:latitude", "P.f", ("schema:latitude",), V("lat")), pr("schema:longitude", "P.f", ("schema:longitude",), V("lng"))]),
    42: dict(probes=[pr("kogdt:licenseDate", "S.f", ("kogdt:licenseDate",), V("k4_license_date_iso"))]),
    43: dict(probes=[pr("schema:hasCertification", "P.f", ("schema:hasCertification",)),
                     pr("schema:Certification", "P.f", ("schema:hasCertification", "a:schema:Certification"))], lookup=("f", ["hygiene_grade"])),
    44: dict(probes=[pr("kogdt:conditionStatus", "C.fpet", ("kogdt:conditionStatus",))]),
    45: dict(probes=[pr("dcterms:created", "S.f", ("dcterms:created",), V("k4_created_iso"))]),
    46: dict(probes=[pr("dcterms:modified", "S.f", ("dcterms:modified",), V("k4_last_updated_iso"))]),
    47: dict(probes=[pr("schema:telephone", "P.f", ("schema:telephone",), VR("TELNO"))], pii=True),
    48: dict(lookup=("f", ["raw:PRSDNT_NM"]), pii=True),
    49: dict(lookup=("f", ["raw:CLSBIZ_DT"])),
    50: dict(lookup=("f", ["raw:INSTT_NM"])),
    51: dict(probes=[pr("kogdt:sourceId", "S.k", ("kogdt:sourceId",), V("content_id"))]),
    52: dict(probes=[pr("kogdt:sourceNaturalId", "S.k", ("kogdt:sourceNaturalId",), V("source_id"))]),
    53: dict(probes=[pr("schema:name", "P.k", ("schema:name",), V("name"))]),
    54: dict(probes=[pr("schema:address", "P.k", ("schema:address", "schema:name"), V("addr"))]),
    55: dict(probes=[pr("schema:latitude", "P.k", ("schema:latitude",), V("lat")), pr("schema:longitude", "P.k", ("schema:longitude",), V("lng"))]),
    56: dict(probes=[pr("kogdt:category", "P.k", ("kogdt:category",), VI("k5_skos_concept_id")), pr("rdf:type", "P.k", ("rdf:type",)),
                     pr("schema:ParkingFacility", "P.k", ("a:schema:ParkingFacility",))]),
    57: dict(lookup=("k", ["parking_division"])),
    58: dict(probes=[pr("schema:additionalProperty", "P.k", ("schema:additionalProperty",)),
                     pr("schema:PropertyValue", "P.k", ("schema:additionalProperty", "a:schema:PropertyValue")),
                     pr("schema:value", "P.k", ("schema:additionalProperty", "schema:value"), V("capacity"))]),
    59: dict(probes=[pr("schema:openingHoursSpecification", "P.k", ("schema:openingHoursSpecification",)),
                     pr("schema:OpeningHoursSpecification", "P.k", ("schema:openingHoursSpecification", "a:schema:OpeningHoursSpecification"))],
             cond="C.hours"),
    60: dict(probes=[pr("schema:isAccessibleForFree", "P.k", ("schema:isAccessibleForFree",), VF(lambda r: TRUE_FALSE.get(r["fee_type"], "")))]),
    61: dict(lookup=("k", ["base_fee", "base_time_min", "add_unit_fee", "day_ticket_fee", "monthly_fee"])),
    62: dict(lookup=("k", ["payment_method"])),
    63: dict(probes=[pr("schema:telephone", "P.k", ("schema:telephone",), V("tel"))]),
    64: dict(lookup=("k", ["manager_name"])),
    65: dict(probes=[pr("schema:amenityFeature", "P.k", ("schema:amenityFeature",)),
                     pr("schema:LocationFeatureSpecification", "P.k", ("schema:amenityFeature", "a:schema:LocationFeatureSpecification")),
                     pr("schema:value", "P.k", ("schema:amenityFeature", "schema:value"), VF(lambda r: TRUE_FALSE.get(r["disabled_parking"], "")))]),
    # 수정 후: 기준일은 장소가 아니라 원천 레코드가 속한 데이터셋의 dcterms:modified. 장소의 schema:dateModified는 0이어야 한다.
    66: dict(probes=[pr("dcterms:modified", "S.k", ("dcterms:isPartOf", "dcterms:modified"), V("k4_data_ref_date_iso"))],
             design=[("장소에 남은 schema:dateModified(0이어야 함)", "P.k", ("schema:dateModified",))]),
    67: dict(lookup=("k", ["grade"])),
    68: dict(lookup=("k", ["open_days"])),
    69: dict(probes=[pr("kogdt:AdminArea", "ADM", ("a:kogdt:AdminArea",)), pr("koad:SpecialSelfGoverningProvince", "ADM", ("a:koad:SpecialSelfGoverningProvince",)),
                     pr("koad:City", "ADM", ("a:koad:City",)), pr("kogdt:LegalDong", "ADM", ("a:kogdt:LegalDong",)),
                     pr("dcterms:identifier", "ADM", ("dcterms:identifier",), V("beopjeong_code"))]),
    70: dict(probes=[pr("schema:name", "ADM", ("schema:name",), V("full_name"))]),
    71: dict(probes=[pr("schema:containedInPlace", "ADM", ("schema:containedInPlace",), VF(lambda r: f"{BASE}admin/{r['parent_code']}" if r["parent_code"] else "")),
                     pr("koad:isCityOf", "ADM", ("koad:isCityOf",))]),
    72: dict(probes=[pr("dcterms:created", "ADM", ("dcterms:created",), V("created_date"))]),
    73: dict(probes=[pr("dcterms:isPartOf", "SR", ("dcterms:isPartOf",), VF(lambda r: f"{BASE}dataset/{r['dataset_id']}")),
                     pr("schema:Dataset", "DS", ("a:schema:Dataset",))]),
    74: dict(probes=[pr("schema:name", "DS", ("schema:name",), V("title"))]),
    75: dict(probes=[pr("schema:publisher", "DS", ("schema:publisher",)), pr("schema:Organization", "DS", ("schema:publisher", "a:schema:Organization"))]),
    76: dict(probes=[pr("schema:license", "DS", ("schema:license",), V("license"))]),
    77: dict(probes=[pr("schema:url", "DS", ("schema:url",), V("portal_url"))]),
    78: dict(probes=[pr("prov:generatedAtTime", "DS", ("prov:generatedAtTime",), V("retrieved_at"))]),
    79: dict(probes=[pr("(표본 데이터셋 원천 레코드)", "DS.sample", ("^dcterms:isPartOf",))]),
}

# 불일치가 났을 때 고칠 곳(생성기 줄은 읽기 전용 확인 결과: scripts/jsonld/mapping_graph.py)
GEN_LINE = {4: "162", 5: "160", 11: "192", 12: "192", 23: "192", 32: "206", 37: "199-200", 42: "197", 58: "167", 60: "172", 65: "175",
            66: "180", 70: "251", 71: "256-258", 72: "254", 73: "190, 263", 74: "263-264", 75: "264", 77: "267"}


def parse_terms(cell):
    """매핑 어휘 열을 (설계 용어 목록, [(하위 용어, 상위 용어)]) 로 나눈다. '⊑ X'는 바로 앞 용어의 상위 선언."""
    terms, supers, prev = [], [], None
    for line in str(cell or "").splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^⊑\s*([a-z]+:[A-Za-z]+)", line)
        if m:
            if prev:
                supers.append((prev, m.group(1)))
            continue
        m = re.match(r"^([a-z]+:[A-Za-z]+)", line)
        if m:
            terms.append(m.group(1))
            prev = m.group(1)
    return terms, supers


def claim_of(col14, note):
    note = note or ""
    nm = re.search(r"그래프:\s*([^\n]+)", note)
    note_claim = nm.group(1).strip() if nm else ""
    if col14 == "반영됨":
        eff = "Y"
    elif col14 == "미반영":
        eff = "N"
    elif col14 == "비고 참조" and "조건 판정" in note_claim and "으로만 반영" in note_claim:
        eff = "COND"  # 설계 어휘는 없고 조건 판정으로만 반영된다고 비고가 밝힘 → 실제가 AS_CONDITION이면 기재와 일치
    elif col14 == "비고 참조":
        eff = "Y" if "있음" in note_claim and "없음" not in note_claim else ("N" if "없음" in note_claim else "UNSTATED")
    elif col14 in ("—", "-"):
        eff = "N"
    else:
        eff = "NA"
    return eff, note_claim


def main():
    ck = Checks("audit_mapping")
    g = load_graph()
    import openpyxl
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True, read_only=True)
    ws = wb["매핑어휘표"]
    rows = []
    for i, r in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True), start=2):
        r = list(r) + [None] * (20 - len(r))
        if not any(r[:3]):
            continue
        rows.append((i, r))
    numbered = [(i, r) for i, r in rows if isinstance(r[0], (int, float))]
    titles = [(i, r) for i, r in rows if not isinstance(r[0], (int, float))]

    clean = {k: {x["content_id"]: x for x in read_csv(p)} for k, p in CLEAN.items()}
    traw = {x["contentid"]: x for x in json.loads(F_TOUR_RAW.read_text(encoding="utf-8"))["items"]}
    fraw = {}
    with open(F_FOOD_RAW, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            fraw[row["BSN_LCNS_LEDG_NO"]] = row
    for k, d in clean.items():
        for cid, row in d.items():
            row["_raw"] = traw.get(cid, {}) if k == "t" else fraw.get(cid, {}) if k == "f" else {}
    beop = {x["beopjeong_code"]: x for x in read_csv(F_BEOP)}
    with open(F_CAT, encoding="utf-8-sig", newline="") as f:
        cat = {x["dataset_id"]: x for x in csv.DictReader(f)}
    srec = read_csv(ROOT / "data/contract/source_records.csv")

    P = lambda ds, i: f"{BASE}place/{ds}/{i}"  # noqa: E731
    R = lambda ds, i: f"{BASE}source/{ds}/{i}"  # noqa: E731
    conds_by_src = defaultdict(list)
    for s in g.subjects_of_type(VOC + "ConditionAssertion"):
        for d in g.iris(s, PROV + "wasDerivedFrom"):
            conds_by_src[d].append(s)

    def cond_scope(k, pred):
        out = []
        for cid, row in clean[k].items():
            for s in conds_by_src.get(R(DSN[k], cid), []):
                if pred(s):
                    out.append((row, s))
        return out

    def reason(s):
        x = g.iris(s, VOC + "reasonCode")
        return x[0].rsplit("/", 1)[1] if x else ""

    def status(s):
        x = g.iris(s, VOC + "conditionStatus")
        return x[0].rsplit("/", 1)[1] if x else ""

    met_pet = {s.split("/condition/")[0].rsplit("/", 1)[1] for s in cond_scope("p", lambda s: "/condition/PET_ACCOMPANY" in s) for s in [s[1]]
               if status(s) == "MET"}
    SCOPES = {
        **{f"P.{k}": [(row, P(DSN[k], cid)) for cid, row in clean[k].items()] for k in ("t", "f", "k")},
        **{f"S.{k}": [(row, R(DSN[k], cid)) for cid, row in clean[k].items()] for k in ("t", "a", "p", "f", "k")},
        "PT.a": [(row, P("tourapi", cid)) for cid, row in clean["a"].items()],
        "PT.p": [(row, P("tourapi", cid)) for cid, row in clean["p"].items()],
        "PT.p.met": [(row, P("tourapi", cid)) for cid, row in clean["p"].items() if cid in met_pet],
        "C.acc.detail": cond_scope("a", lambda s: "/condition/ACCESSIBILITY." in s and reason(s) != "ACC_DETAIL_NOT_COLLECTED"),
        "C.acc.nc": [(row, s) for row, s in cond_scope("a", lambda s: "/condition/ACCESSIBILITY." in s) if row["detail_status"] == "not_collected"],
        "C.pet.type": cond_scope("p", lambda s: "/condition/PET_ACCOMPANY" in s and reason(s) != "PET_NO_DATA"),
        "C.pet.status": cond_scope("p", lambda s: "/condition/PET_ACCOMPANY" in s),
        "C.fpet": cond_scope("f", lambda s: "/condition/PET_ACCOMPANY" in s),
        "C.hours": cond_scope("k", lambda s: "/condition/OPERATING_HOURS" in s),
        "ADM": [(beop.get(s.rsplit("/", 1)[1], {}), s) for s in g.spo if s.startswith(BASE + "admin/")],
        "DS": [(cat.get(s.rsplit("/", 1)[1], {}), s) for s in g.spo if s.startswith(BASE + "dataset/")],
        "DS.sample": [(cat.get("TOURAPI-ALL-SAMPLE-20261012", {}), f"{BASE}dataset/TOURAPI-ALL-SAMPLE-20261012")],
        "SR": [(x, R(x["source"], x["source_id"])) for x in srec],
    }

    def follow(subj, path):
        nodes = [subj]
        for step in path:
            if step.startswith("a:"):
                t = expand(step[2:])
                nodes = [n for n in nodes if t in g.types.get(n, set())]
                continue
            if step.startswith(("iri:", "!iri:")):  # IRI 끝말로 노드를 가른다(같은 술어에 종류가 다른 노드가 달릴 때)
                keep, suf = not step.startswith("!"), step.split(":", 1)[1]
                nodes = [n for n in nodes if isinstance(n, str) and n.endswith(suf) == keep]
                continue
            if step.startswith("^"):
                p = expand(step[1:])
                nodes = [s for n in nodes for s, pp in g.rev.get(n, []) if pp == p]
                continue
            p = expand(step)
            nxt = []
            for n in nodes:
                nxt += [o for o in g.objs(n, p)]
            nodes = [o[1] if o[0] == "I" else o for o in nxt]
        return nodes

    def expected(row, vspec):
        kind, x = vspec
        if kind == "col":
            return row.get(x, "") or ""
        if kind == "iri_local":
            v = row.get(x, "") or ""
            return v.split(":", 1)[-1] if v else ""
        if kind == "raw":
            return str((row.get("_raw") or {}).get(x, "") or "").strip()
        return x(row) or ""

    def matches(term, exp, vspec):
        if isinstance(term, tuple):  # 리터럴
            return term[1] == exp
        if vspec[0] == "iri_local":
            return term.rsplit("/", 1)[-1] == exp or any(o[1] == exp for o in g.lits(term, expand("skos:notation")))
        return term == exp

    def run_probe(p_):
        sc = SCOPES[p_["scope"]]
        n_path = n_exp = n_match = 0
        ex = None
        for row, subj in sc:
            terms = follow(subj, p_["path"])
            if p_["path"][-1].startswith("a:"):
                terms = [t for t in terms]
            if terms:
                n_path += 1
                if ex is None:
                    ex = (subj, terms[0])
            if p_["value"]:
                e = expected(row, p_["value"])
                if e:
                    n_exp += 1
                    if any(matches(t, e, p_["value"]) for t in terms):
                        n_match += 1
        present = n_path > 0 and (not p_["value"] or n_match > 0)
        return {"term": p_["term"], "scope": p_["scope"], "path": "/".join(p_["path"]), "n_scope": len(sc), "n_path": n_path,
                "n_value_expected": n_exp if p_["value"] else "", "n_value_match": n_match if p_["value"] else "", "present": present,
                "example": ex}

    # 레코드 노드 값 역조회
    sub = defaultdict(list)
    for s in g.spo:
        if s.startswith(BASE + "place/") or s.startswith(BASE + "source/"):
            parts = s[len(BASE):].split("/")
            if len(parts) > 3 and parts[3] != "condition":
                sub["/".join(parts[:3])].append(s)

    def record_literals(k, cid):
        own = [R(DSN[k], cid)] + ([P(DSN[k], cid)] if k in ("t", "f", "k") else [])
        nodes = []
        for n in own:
            nodes += [n] + sub.get(n[len(BASE):], [])
        out = []
        for n in nodes:
            for p, os in g.spo.get(n, {}).items():
                out += [(o[1], p, n) for o in os if o[0] == "L"]
        return out

    def lookup(k, cols, pii=False):
        res = Counter()
        ex = {}
        same_tour = Counter()
        n_val = 0
        for cid, row in clean[k].items():
            lits = record_literals(k, cid)
            mapped_vals = {row.get(c, "") for c in MAPPED[k]} - {""}
            for c in cols:
                v = str((row.get("_raw") or {}).get(c[4:], "") if c.startswith("raw:") else row.get(c, "") or "").strip()
                if not v:
                    continue
                n_val += 1
                exact = [(p, n) for lex, p, n in lits if lex == v]
                part = [(p, n) for lex, p, n in lits if len(v) >= 4 and v != lex and v in lex] if not exact else []
                if k in ("a", "p") and v == (clean["t"].get(cid, {}).get({"addr": "addr", "lat": "lat", "lng": "lng", "tel": "tel"}.get(c, ""), None)):
                    same_tour[c] += 1
                if v in mapped_vals and (exact or part):
                    res["SAME_AS_MAPPED_COLUMN"] += 1
                elif exact:
                    res["EXACT:" + curie(exact[0][0])] += 1
                    ex.setdefault("exact", (cid, c, v, exact[0]))
                elif part:
                    res["PART_OF:" + curie(part[0][0])] += 1
                    ex.setdefault("part", (cid, c, v, part[0]))
                else:
                    res["ABSENT"] += 1
        return n_val, res, ex, same_tour

    ver = {int(r["mapping_row"]): r for r in read_csv(EVID / "mapping_coverage.csv")}
    srcchk = {r["check_id"]: r for r in read_csv(EVID / "source_check_coverage.csv")}
    manifest = json.loads(F_MANIFEST.read_text(encoding="utf-8"))
    # 수정 후 manifest: held_rules(검토상황 목록을 '보류'로 잘못 부르던 것) 대신
    #   review_flagged_rows(검토 표시 행 — 구현 상태 아님)와 workbook_graph_reflection(어휘표 O열 사본)을 둔다.
    assert "held_rules" not in manifest, "manifest에 held_rules가 남아 있음"
    refl = {h["row"]: (h.get("graph_reflection") or "") for h in manifest["workbook_graph_reflection"]}
    held = {row for row, v in refl.items() if v == "미반영"}
    r1204 = {int(r["xlsxRow"]): r for r in read_csv(F_1204) if r["xlsxRow"]}
    s1203 = F_1203.read_text(encoding="utf-8")
    m1203 = json.loads(s1203[s1203.index("=") + 1:].rstrip().rstrip(";"))
    r1203 = {r["xlsxRow"]: r for r in m1203["rows"] if r.get("xlsxRow")}

    out, disc, probe_rows = [], [], []
    for xr, r in numbered:
        no = int(r[0])
        ds, raw_col, clean_col = r[1] or "", r[2] or "", r[5] or ""
        terms, supers = parse_terms(r[9])
        col14, note = (r[14] or "").strip(), r[17] or ""
        eff, note_claim = claim_of(col14, note)
        spec = SPEC.get(no, {})
        probes = [run_probe(p_) for p_ in spec.get("probes", [])]
        for p_ in probes:
            ex = p_["example"]
            probe_rows.append({"xlsx_row": xr, "no": no, **{k: v for k, v in p_.items() if k != "example"},
                               "example_subject": curie(ex[0]) if ex else "", "example_object": (fmt_obj(ex[1]) if isinstance(ex[1], tuple) else curie(ex[1])) if ex else ""})
        design_probes = [run_probe(pr(lbl, sc, path)) for lbl, sc, path in spec.get("design", [])]
        measured_terms = {p_["term"] for p_ in probes}
        unmeasured = [t for t in terms if t not in measured_terms]
        # 상위 선언 확인
        sup_res = []
        for a, b in supers:
            ok = any((expand(b) in g.iris(expand(a), RDFS + p)) for p in ("subPropertyOf", "subClassOf"))
            sup_res.append(f"{a} ⊑ {b}: {'선언됨' if ok else '선언 없음'}")
        # 실제 상태
        by_term = defaultdict(list)
        for p_ in probes:
            by_term[p_["term"]].append(p_["present"])
        present_terms = [t for t, v in by_term.items() if any(v)]
        cond_n = len(SCOPES[spec["cond"]]) if spec.get("cond") else 0
        if not probes:
            actual = "NO_TERM"
        elif len(present_terms) == len(by_term):
            actual = "GENERATED"
        elif present_terms:
            actual = "PARTIAL"
        elif cond_n:
            actual = "AS_CONDITION"
        else:
            actual = "NOT_GENERATED"
        lk = ""
        lk_state = ""
        if spec.get("lookup"):
            k, cols = spec["lookup"]
            n_val, res, exl, same_tour = lookup(k, cols, spec.get("pii"))
            hits = {k_: v for k_, v in res.items() if k_.startswith(("EXACT", "PART_OF"))}
            lk = f"값 {n_val}개: " + ", ".join(f"{k_} {v}" for k_, v in res.most_common()) if n_val else "값 있는 레코드 0"
            if same_tour:
                lk += " · 같은 id TourAPI 정제 값과 같음 " + ", ".join(f"{c} {v}" for c, v in same_tour.items())
            if spec.get("pii"):
                lk = re.sub(r"(EXACT|PART_OF):", r"\1:", lk)
            lk_state = ("VALUE_ELSEWHERE" if hits else "VALUE_ABSENT") if n_val else "NO_VALUES"
            if actual == "NO_TERM":
                actual = "VALUE_ELSEWHERE" if hits else "NOT_GENERATED"
        naive = []
        for t in terms:
            if t in ("rdf:type",):
                continue
            iri = expand(t)
            n = len(g.pidx.get(iri, [])) if t.split(":", 1)[1][:1].islower() else len(g.subjects_of_type(iri))
            naive.append(f"{t} {n}")
        naive_any = any(int(x.rsplit(" ", 1)[1]) > 0 for x in naive)
        gen_bin = actual in ("GENERATED", "PARTIAL", "AS_CONDITION")
        v = ver.get(no)
        sv = v["source_verified"] if v else ("NOT_APPLICABLE" if not gen_bin else "NOT_VERIFIED")
        # 불일치 판정
        kind = ""
        if eff == "N" and actual == "GENERATED":
            kind = "D1 미반영 기재 → 실제 생성"
        elif eff == "COND" and actual != "AS_CONDITION":
            kind = "D4 조건 판정 기재 → 실제 다름"
        elif eff == "N" and actual in ("PARTIAL", "AS_CONDITION"):
            kind = "D5 미반영 기재 → 일부·조건으로 생성"
        elif eff == "Y" and actual == "NOT_GENERATED":
            kind = "D4 반영 기재 → 실제 없음"
        elif eff == "Y" and actual == "PARTIAL":
            kind = "D2 반영 기재 → 설계 어휘 일부만 생성"
        elif eff == "Y" and actual == "AS_CONDITION":
            kind = "D3 반영 기재 → 설계 어휘 없음, 조건 판정으로만"
        strict = (col14 == "반영됨" and not gen_bin) or (col14 == "미반영" and gen_bin)
        f1204 = "claim" in (r1204.get(xr, {}).get("flags", "") or "")
        rd1203 = any((m.get("ds") or 0) > 0 for m in (r1203.get(xr, {}).get("measured", {}).get("rdf") or []))
        w1203 = r1203.get(xr, {}).get("wbGraph", "")
        f1203 = (w1203 == "미반영" and rd1203) or (w1203 == "반영됨" and not rd1203)
        ex_p = next((p_ for p_ in probes if p_["present"] and p_["example"]), None)
        rec = {"xlsx_row": xr, "no": no, "dataset": ds, "raw_column": short(raw_col, 60), "clean_column": clean_col,
               "designed_terms": " ; ".join(terms), "super_declarations": " ; ".join(sup_res), "review": r[16] or "", "audit_status": r[15] or "",
               "DESIGN_claim_col14": col14, "DESIGN_claim_note": note_claim, "DESIGN_claim_effective": eff,
               "generator_manifest": "held" if xr in held else "not_held",
               "GENERATED": actual,
               "scoped_measure": " | ".join(f"{p_['term']}@{p_['scope']} 경로 {p_['n_path']}/{p_['n_scope']}"
                                            + (f", 값 {p_['n_value_match']}/{p_['n_value_expected']}" if p_["n_value_expected"] != "" else "")
                                            for p_ in probes),
               "design_path_measure": " | ".join(f"{p_['term']} 경로 {p_['n_path']}/{p_['n_scope']}" for p_ in design_probes),
               "condition_nodes": cond_n or "", "value_lookup": lk, "unmeasured_terms": " ; ".join(unmeasured),
               "naive_global_count": " ; ".join(naive), "naive_present": naive_any,
               "SOURCE_VERIFIED": sv, "source_checks": v["checks"] if v else "",
               "discrepancy": kind, "strict_binary_mismatch": strict, "flag_1204": f1204, "flag_1203": f1203,
               "example_subject": curie(ex_p["example"][0]) if ex_p else "",
               "example_object": ((fmt_obj(ex_p["example"][1]) if isinstance(ex_p["example"][1], tuple) else curie(ex_p["example"][1])) if ex_p else "")}
        out.append(rec)

    # 불일치 상세
    TYPE = {
        "D1": "날짜·버전 차이 — 어휘표 '그래프 반영' 열이 생성기보다 이전 상태(값은 설계 어휘대로 생성됨)",
        "D2": "생성기 로직 — 설계 어휘 일부 경로 미구현",
        "D3": "어휘표 기재 오류 — 같은 행 비고가 '경로 없음'과 '그래프에 있음'을 함께 적음(설계 어휘는 없고 조건 판정만 있음)",
        "D4": "어휘표 기재 오류 또는 생성기 누락",
        "D5": "어휘표 기재 오류",
    }
    gen_mtime = (ROOT / F_GEN).stat().st_mtime
    wb_mtime = WORKBOOK.stat().st_mtime
    for rec in out:
        if not rec["discrepancy"]:
            continue
        code = rec["discrepancy"][:2]
        no = rec["no"]
        typ, sev = TYPE[code], "P1" if code in ("D1", "D4") else "P2"
        fix = f"{rel(WORKBOOK)} › 매핑어휘표 시트 {rec['xlsx_row']}행 O열(그래프 반영)"
        rec_fix = "‘미반영’을 ‘반영됨’으로 고치고 비고에 생성 경로·건수를 적는다(생성기는 그대로)."
        if no == 4:
            typ += " + 생성기 경로가 설계와 다름(비고: PostalAddress 노드 → 실제: 장소에 직접 schema:postalCode)"
            fix += f"; {F_GEN}:{GEN_LINE[4]}"
            rec_fix = "어휘표 O열 갱신과 함께 결정 필요: (가) 설계대로 schema:address → schema:PostalAddress 노드에 postalCode, (나) 장소 직접 진술을 유지하고 비고·정의역 메모를 고침. schema:postalCode 정의역에 Place는 없다(RDF-24 참고)."
        elif no == 66:
            typ += " + 의미 미확정(데이터셋 수준 기준일을 장소의 수정일로 진술)"
            rec_fix = "O열 갱신. 데이터셋 기준일은 dataset/PARKING-GUNSAN-20260417 노드의 dcterms:modified 또는 prov:generatedAtTime으로 옮기는 안을 검토(값 2026-04-17, 176곳 전부 같음)."
            sev = "P1"
        elif code == "D3":
            fix = f"{rel(WORKBOOK)} › 매핑어휘표 시트 {rec['xlsx_row']}행 R열(비고) ‘그래프: 현재 그래프에 있음’"
            rec_fix = "비고를 ‘설계 어휘(" + rec["designed_terms"] + ")는 그래프에 없음, 원천 값은 kogdt:ConditionAssertion 판정(" + str(rec["condition_nodes"]) + "건)으로만 반영’으로 고친다. 해석 규칙이 생기기 전에는 생성기를 고치지 않는다."
        elif code == "D2":
            fix = f"{rel(WORKBOOK)} › {rec['xlsx_row']}행 비고 또는 {F_GEN}(반려동물 MET → schema:amenityFeature 파생 없음)"
            rec_fix = "설계 비고는 ‘MET 판정만 amenityFeature로 파생’인데 MET 4곳에도 amenityFeature가 없다. 파생할지(생성기) 비고를 고칠지 팀 결정 필요 — 결정 전에는 바꾸지 않는다."
        if no in GEN_LINE and code == "D1":
            rec["generator_line"] = f"{F_GEN}:{GEN_LINE[no]}"
        disc.append({"disc_id": f"MAP-{rec['xlsx_row']:03d}", "sheet": "매핑어휘표", "xlsx_row": rec["xlsx_row"], "no": no, "dataset": rec["dataset"],
                     "raw_column": rec["raw_column"], "expected_terms": rec["designed_terms"], "design_claim": f"O열 '{rec['DESIGN_claim_col14']}'"
                     + (f" · 비고 '그래프: {rec['DESIGN_claim_note']}'" if rec["DESIGN_claim_note"] else ""),
                     "actual": rec["GENERATED"] + " · " + rec["scoped_measure"] + (f" · 조건 판정 {rec['condition_nodes']}" if rec["condition_nodes"] else ""),
                     "example_subject_iri": rec["example_subject"], "example_triple_or_absence": (f"{rec['example_subject']} {rec['designed_terms'].split(' ; ')[0]} {rec['example_object']}"
                                                                                                  if rec["example_subject"] else "설계 어휘 트리플 없음(측정 경로 0)"),
                     "source_key": rec["example_subject"].split("/")[-1].rstrip(">") if rec["example_subject"] else "",
                     "source_verified": rec["SOURCE_VERIFIED"], "discrepancy_kind": rec["discrepancy"], "type": typ, "severity": sev,
                     "fix_location": fix + (f"; 생성 위치 {rec.get('generator_line')}" if rec.get("generator_line") else ""),
                     "recommendation": rec_fix, "in_1204_list": rec["flag_1204"], "in_1203_list": rec["flag_1203"],
                     "time_evidence": f"어휘표 파일 수정 시각이 생성기 파일보다 {round((gen_mtime - wb_mtime) / 3600, 1)}시간 앞섬(로컬 파일 시각 · 둘 다 커밋 11d81ff)" if code == "D1" else ""})
    # 어휘표 수정 제안(적용하지 않음): 셀 단위 현재값 → 제안값
    patch = []
    for rec in out:
        code = rec["discrepancy"][:2]
        if code == "D1":
            patch.append({"sheet": "매핑어휘표", "cell": f"O{rec['xlsx_row']}", "no": rec["no"], "current": rec["DESIGN_claim_col14"], "proposed": "반영됨",
                          "note_to_add_in_R": f"그래프: 현재 그래프에 있음 — {rec['scoped_measure']} (2026-12-04 감사)", "basis": rec["discrepancy"]})
        elif code == "D3":
            patch.append({"sheet": "매핑어휘표", "cell": f"R{rec['xlsx_row']}", "no": rec["no"], "current": f"그래프: {rec['DESIGN_claim_note']}",
                          "proposed": f"그래프: 설계 어휘({rec['designed_terms']}) 없음 — 원천 값은 kogdt:ConditionAssertion {rec['condition_nodes']}건으로만 반영",
                          "note_to_add_in_R": "", "basis": rec["discrepancy"]})
        elif code == "D2":
            patch.append({"sheet": "매핑어휘표", "cell": f"R{rec['xlsx_row']}", "no": rec["no"], "current": rec["DESIGN_claim_col14"],
                          "proposed": "(팀 결정 필요) MET → schema:amenityFeature 파생을 구현하거나, 비고의 파생 문장을 ‘미구현’으로 고친다",
                          "note_to_add_in_R": rec["scoped_measure"], "basis": rec["discrepancy"]})
        elif rec["no"] == 79:
            patch.append({"sheet": "매핑어휘표", "cell": f"R{rec['xlsx_row']}", "no": 79, "current": "그래프 범위 밖",
                          "proposed": "장소·레코드는 그래프 범위 밖. 카탈로그 노드 dataset/TOURAPI-ALL-SAMPLE-20261012만 있음",
                          "note_to_add_in_R": "", "basis": "ISS-20"})
    write_csv(EVID / "workbook_patch_proposal.csv", patch, ["sheet", "cell", "no", "current", "proposed", "note_to_add_in_R", "basis"])
    fields = list(out[0].keys())
    write_csv(EVID / "mapping_79_rows.csv", out, fields)
    DISC_F = ["disc_id", "sheet", "xlsx_row", "no", "dataset", "raw_column", "expected_terms", "design_claim", "actual", "example_subject_iri",
              "example_triple_or_absence", "source_key", "source_verified", "discrepancy_kind", "type", "severity", "fix_location", "recommendation",
              "in_1204_list", "in_1203_list", "time_evidence"]
    write_csv(EVID / "mapping_discrepancies.csv", disc, DISC_F)
    write_csv(EVID / "mapping_probe_detail.csv", probe_rows, list(probe_rows[0].keys()))

    # 이전 규칙과 비교
    strict = {r["xlsx_row"] for r in out if r["strict_binary_mismatch"]}
    s1204 = {r["xlsx_row"] for r in out if r["flag_1204"]}
    s1203 = {r["xlsx_row"] for r in out if r["flag_1203"]}
    cmp_rows = []
    for r in out:
        if r["xlsx_row"] in strict | s1204 | s1203 or r["discrepancy"]:
            cmp_rows.append({"xlsx_row": r["xlsx_row"], "no": r["no"], "dataset": r["dataset"], "raw_column": r["raw_column"],
                             "this_audit_strict(O열만)": r["xlsx_row"] in strict, "this_audit_extended": r["discrepancy"],
                             "12-04_list": r["xlsx_row"] in s1204, "12-03_list": r["xlsx_row"] in s1203,
                             "12-03_vs_this": ("오탐(12-03만)" if r["xlsx_row"] in s1203 - strict else "누락(12-03에 없음)" if r["xlsx_row"] in strict - s1203 else "같음"),
                             "why_1203_differs": ("12-03은 해당 데이터셋 IRI 경로(place|source/{ds})에 있는 트리플만 셌다 — 이 행의 트리플은 TourAPI 장소·조건 노드에 붙는다"
                                                   if r["xlsx_row"] in s1203 - strict and r["dataset"] in ("Accessibility", "PetTour") else
                                                   "12-03은 행정구역(admin/)·데이터셋(dataset/) 노드를 어느 데이터셋에도 귀속하지 않아 0으로 셌다"
                                                   if r["xlsx_row"] in (strict - s1203) | (s1203 - strict) else "")})
    write_csv(EVID / "mapping_prior_rules_compare.csv", cmp_rows, ["xlsx_row", "no", "dataset", "raw_column", "this_audit_strict(O열만)", "this_audit_extended",
                                                                    "12-04_list", "12-03_list", "12-03_vs_this", "why_1203_differs"])
    gm = []
    for r in out:
        gen_bin = r["GENERATED"] in ("GENERATED", "PARTIAL", "AS_CONDITION")
        mv = refl.get(r["xlsx_row"], "")
        if mv != r["DESIGN_claim_col14"] or (mv == "미반영" and gen_bin) or (mv == "반영됨" and not gen_bin):
            gm.append({"xlsx_row": r["xlsx_row"], "no": r["no"], "dataset": r["dataset"], "raw_column": r["raw_column"], "review": r["review"],
                       "manifest_held": mv, "actual": r["GENERATED"],
                       "note": "manifest의 반영 표기가 어휘표 O열과 다름" if mv != r["DESIGN_claim_col14"] else "manifest 반영 표기와 실제 생성 상태가 다름"})
    write_csv(EVID / "mapping_generator_manifest_compare.csv", gm,
              ["xlsx_row", "no", "dataset", "raw_column", "review", "manifest_held", "actual", "note"])

    st = Counter(r["GENERATED"] for r in out)
    gen45 = [r for r in out if r["GENERATED"] in ("GENERATED", "PARTIAL", "AS_CONDITION")]
    ck.add("MAP-01", "어휘표 번호 행 수", "PASS" if len(numbered) == 79 else "FAIL", "매핑어휘표 시트", len(numbered), 79, "evidence/mapping_79_rows.csv",
           f"제목(데이터셋) 행 {len(titles)}개 별도")
    ck.add("MAP-02", "설계 어휘가 측정 명세에서 빠짐 없이 측정됨", "PASS" if not any(r["unmeasured_terms"] for r in out) else "FAIL", "설계 어휘",
           "; ".join(f"{r['xlsx_row']}:{r['unmeasured_terms']}" for r in out if r["unmeasured_terms"]) or "누락 0", "누락 0", "evidence/mapping_79_rows.csv")
    ck.add("MAP-03", "실제 생성 상태 분포(데이터셋 귀속·값 일치 기준)", "INFO", 79, ", ".join(f"{k} {v}" for k, v in st.most_common()),
           evidence="evidence/mapping_79_rows.csv")
    gen_design = [r for r in out if r["GENERATED"] in ("GENERATED", "PARTIAL")]
    as_cond = [r for r in out if r["GENERATED"] == "AS_CONDITION"]
    # 기대값을 옛 수치(45)로 고정하지 않는다. 불변식: O열이 '반영됨'인 행은 모두 생성돼 있고, 생성된 행은 모두 '반영됨' 또는 '비고 참조'로 적혀 있다.
    o_yes = [r for r in out if r["DESIGN_claim_col14"] == "반영됨"]
    inv_ok = all(r["GENERATED"] in ("GENERATED", "PARTIAL") for r in o_yes) and all(r["DESIGN_claim_col14"] in ("반영됨", "비고 참조") for r in gen_design)
    ck.add("MAP-04", "설계 어휘로 생성된 행(GENERATED·PARTIAL) = 어휘표가 반영으로 적은 행", "PASS" if inv_ok else "FAIL", 79,
           f"생성 {len(gen_design)} · O열 반영됨 {len(o_yes)} · O열 분포 " + ", ".join(f"{k} {v}" for k, v in Counter(r['DESIGN_claim_col14'] for r in out).most_common()),
           "불변식(고정 수치 아님)", "evidence/mapping_79_rows.csv", "수정 전 감사 값: 생성 45 · 반영됨 25")
    ck.add("MAP-04b", "설계 어휘 없이 조건 판정으로만 들어간 행(기존 보고는 '생성 안 됨'으로 셈)", "INFO", 79,
           f"{len(as_cond)}행: " + ", ".join(f"{r['xlsx_row']}({r['raw_column'][:14]}, 판정 {r['condition_nodes']})" for r in as_cond),
           evidence="evidence/mapping_79_rows.csv", note="원천 값이 그래프에 들어간 행은 45가 아니라 47이다. 45는 '설계 어휘로' 생성된 행 수로만 맞다")
    n_binary = sum(1 for r in out if r["DESIGN_claim_col14"] in ("반영됨", "미반영"))
    ck.add("MAP-05", "O열(반영됨/미반영)만으로 본 기재≠실제", "PASS" if not strict else "FAIL", f"O열이 반영됨·미반영인 {n_binary}행", len(strict),
           0, "evidence/mapping_prior_rules_compare.csv", "행: " + (",".join(map(str, sorted(strict))) or "없음") + " · 수정 전 감사 값 19")
    ck.add("MAP-06", "12-04 뷰어 화면 데이터(D-2)의 불일치 목록과 같은 행인가", "PASS" if strict == s1204 else "FAIL", len(strict | s1204),
           f"차이 {sorted(strict ^ s1204)} · 뷰어 목록 {len(s1204)}행", "차이 없음", "evidence/mapping_prior_rules_compare.csv",
           "뷰어 데이터를 새 그래프·새 어휘표로 다시 만든 뒤 비교한다")
    fp, miss = sorted(s1203 - strict), sorted(strict - s1203)
    ck.add("MAP-07", "12-03 화면 데이터(matrix.js)의 불일치 표시 행", "INFO", "12-03 화면 데이터 matrix.js", f"{len(s1203)}행 · 이 감사에만 없는 행 {fp} · 12-03에 없는 행 {miss}",
           "", "evidence/mapping_prior_rules_compare.csv", "12-03 화면은 데이터셋 IRI 경로만 세는 다른 규칙이라 값이 다를 수 있다(수정 전 18행). 기대값 없음 — 기록만")
    ext = [r for r in out if r["discrepancy"]]
    only_d2_35 = bool(ext) and all(r["discrepancy"][:2] == "D2" and r["xlsx_row"] == 35 for r in ext)
    ck.add("MAP-08", "비고의 '그래프:' 문장과 부분 생성까지 넣은 불일치(확장)", "PASS" if not ext else "FAIL", 79,
           f"{len(ext)}행 = " + ", ".join(f"{k} {v}" for k, v in Counter(r["discrepancy"][:2] for r in ext).most_common()),
           evidence="evidence/mapping_discrepancies.csv", note="행: " + ",".join(str(r["xlsx_row"]) for r in ext))
    ck.add("MAP-09", "naive 판정(술어가 그래프 어딘가에 있음)이 틀리는 행", "INFO", 79,
           ", ".join(f"{r['xlsx_row']}({r['designed_terms'].split(' ; ')[0]})" for r in out if r["naive_present"] and r["GENERATED"] in ("NOT_GENERATED", "VALUE_ELSEWHERE")),
           evidence="evidence/mapping_79_rows.csv", note="이 행들은 다른 데이터셋·다른 의미의 노드에 같은 술어가 있어 단순 존재 검사로는 '구현'으로 오판된다")
    ck.add("MAP-10", "생성기 manifest의 자기 기술(workbook_graph_reflection)과 어휘표 O열·실제 생성 상태의 차이", "FAIL" if gm else "PASS", 79,
           f"{len(gm)}행 " + ",".join(str(r["xlsx_row"]) for r in gm), "0", "evidence/mapping_generator_manifest_compare.csv",
           f"held_rules 키 없음 확인. review_flagged_rows {len(manifest.get('review_flagged_rows', []))}행은 검토 표시일 뿐 구현 상태가 아님")
    nv = [r for r in gen45 if r["SOURCE_VERIFIED"] not in ("VERIFIED_FULL", "VERIFIED_PARTIAL")]
    ck.add("MAP-11", "생성된 행 중 원천 대조 안 된 행", "PASS" if not nv else "FAIL", len(gen45), len(nv), 0,
           "evidence/mapping_coverage.csv")
    bad = [r for r in gen45 if r["SOURCE_VERIFIED"] == "FAILED"]
    ck.add("MAP-12", "생성된 행 중 원천 대조 불일치 행", "PASS" if not bad else "FAIL", len(gen45), len(bad), 0, "evidence/source_check_coverage.csv")
    sups = [s for r in out for s in r["super_declarations"].split(" ; ") if s]
    ck.add("MAP-13", "어휘표 ⊑ 상위 선언이 그래프 어휘에 있음", "PASS" if all("선언됨" in s for s in sups) else "PARTIAL", len(sups),
           sum("선언됨" in s for s in sups), len(sups), "evidence/mapping_79_rows.csv", "; ".join(s for s in sups if "선언 없음" in s))
    ck.save()


if __name__ == "__main__":
    main()
