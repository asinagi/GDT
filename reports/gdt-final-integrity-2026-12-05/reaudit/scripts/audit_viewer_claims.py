"""P2 12-04 재설계 뷰어(2026-12-04 갱신본)의 수치·문구를 재감사 결과와 대조한다. 뷰어 파일은 읽기만 한다.

출력: evidence/viewer_corrections.csv, checks/audit_viewer_claims.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import BASE, EVID, ROOT, VOC, Checks, load_graph, read_csv, write_csv  # noqa: E402

VW = ROOT / "reports/gdt-visualization-redesign-2026-12-04"


def load_js(p):
    s = p.read_text(encoding="utf-8")
    return json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))


def main():
    ck = Checks("audit_viewer_claims")
    A = load_js(VW / "viewer/data/sceneA.js")
    B = load_js(VW / "viewer/data/sceneB.js")
    D = load_js(VW / "viewer/data/sceneD.js")
    P1 = load_js(VW / "viewer/data/p1.js")
    g = load_graph(False)
    rows = []

    def add(cid, loc, claim, audit, verdict, rec, sev, ev):
        rows.append({"corr_id": cid, "location": loc, "viewer_claim": claim, "audit_value": audit, "verdict": verdict,
                     "recommended_text_or_action": rec, "severity": sev, "evidence": ev})

    # A — 연결 조합·무장애·반려
    links = read_csv(EVID / "source_links_186.csv")
    per = {}
    for r in links:
        per.setdefault(r["place_iri"], set()).add(r["source"])
    tplaces = [s for s in g.subjects_of_type(VOC + "Place") if s.startswith(BASE + "place/tourapi/")]
    combo = Counter()
    for s in tplaces:
        x = per.get("<" + s[len(BASE):] + ">", set())
        combo["both" if x == {"accessibility", "pettour"} else "pet" if x == {"pettour"} else "acc" if x == {"accessibility"} else "none"] += 1
    v = {k: n for k, _, n, _ in A["rows"][0]["segs"]}
    same = all(v[k] == combo[k] for k in ("none", "pet", "acc", "both"))
    add("VC-A1", "viewer/data/sceneA.js rows[combo]", f"없음 {v['none']} · 반려만 {v['pet']} · 무장애만 {v['acc']} · 둘 다 {v['both']}",
        f"{combo['none']} · {combo['pet']} · {combo['acc']} · {combo['both']}", "CONSISTENT" if same else "INCORRECT", "", "—", "evidence/source_links_186.csv")
    allv = read_csv(EVID / "source_check_coverage.csv")
    cov = {r["check_id"]: r for r in allv}
    acc = {k: n for k, _, n, _ in A["rows"][1]["segs"]}
    pet = {k: n for k, _, n, _ in A["rows"][2]["segs"]}
    import gzip
    import csv as _csv
    det = Counter()
    with gzip.open(EVID / "source_value_checks_all.csv.gz", "rt", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            if r["check_id"] == "A-DETAIL":
                det[r["raw_value"]] += 1
    ok = acc["not_collected"] == det["없음"] and acc["text"] == det["있음"] and pet["allowed"] == int(cov["P-TYPE"]["match"]) and pet["no_data"] == int(cov["P-STATUS"]["match"])
    add("VC-A2", "viewer/data/sceneA.js rows[acc·pet]", f"상세 미수집 {acc['not_collected']} · 서술 있음 {acc['text']} · 동반 가능 명시 {pet['allowed']} · 동반 정보 없음 {pet['no_data']}",
        f"{det['없음']} · {det['있음']} · {cov['P-TYPE']['match']} · {cov['P-STATUS']['match']}", "CONSISTENT" if ok else "INCORRECT", "", "—",
        "evidence/source_check_coverage.csv")

    # B — 전역 수치
    gl = {x["key"]: x for x in B["global"]}
    cands = read_csv(EVID / "match_candidates_47_review.csv")
    nrel = len(g.subjects_of_type(VOC + "SpatialRelation"))
    crs_unv = sum(1 for s in g.subjects_of_type(VOC + "SpatialRelation") if g.iris(s, VOC + "crsStatus") == [BASE + "concept/crsStatus/crs_unverified"])
    add("VC-B1", "viewer/data/sceneB.js global", f"확정 연결 {gl['shared']['value']} · 확정 동일성 {gl['identity']['value']} · 후보 {gl['cand']['value']} · 근접 주차 {gl['spatial']['value']}",
        f"{len(links)} · 0 · {len(cands)} · {nrel}", "CONSISTENT" if (gl["shared"]["value"], gl["identity"]["value"], gl["cand"]["value"], gl["spatial"]["value"]) == (len(links), 0, len(cands), nrel) else "INCORRECT",
        "", "—", "evidence/entity_link_types.csv")
    add("VC-B2", "viewer/data/sceneB.js global[spatial].note", gl["spatial"]["note"], f"8,499건 중 crs_unverified {crs_unv}건(전부)",
        "NEEDS_WORDING" if crs_unv == nrel and "전부 좌표계 미검증" not in gl["spatial"]["note"] else "CONSISTENT",
        "전부 미검증이면 ‘전부 좌표계 미검증(crs_unverified)’이라고 적혀 있어야 한다", "P2", "evidence/spatial_relation_profile.csv")

    # D-1 — 후보별 값
    mine = {r["candidate_id"]: r for r in cands}
    diffs = []
    for r in D["d1"]["rows"]:
        m = mine.get(r["identifier"])
        if not m:
            diffs.append((r["identifier"], "후보 없음"))
            continue
        for k_v, k_m in (("grade", "confidence_grade"), ("decision", "identity_decision"), ("review", "review_state"), ("decisionSource", "decision_source")):
            if str(r[k_v]) != str(m[k_m]):
                diffs.append((r["identifier"], f"{k_v} {r[k_v]}≠{m[k_m]}"))
        if abs(float(r["distanceM"]) - float(m["distance_stored_m"])) > 1e-9:
            diffs.append((r["identifier"], "distance"))
        if str(r["ambiguous"]).lower() != str(m["ambiguous_stored"]).lower():
            diffs.append((r["identifier"], "ambiguous"))
    add("VC-D1", "viewer/data/sceneD.js d1.rows (47)", "후보별 등급·결정·검토·거리·ambiguous", f"차이 {len(diffs)}건",
        "CONSISTENT" if not diffs else "INCORRECT", "; ".join(f"{a}:{b}" for a, b in diffs[:10]), "—" if not diffs else "P1", "evidence/match_candidates_47_review.csv")
    s1 = D["d1"]["summary"]
    three = sum(r["all_three_reasons"] == "True" for r in cands)
    add("VC-D1s", "viewer/data/sceneD.js d1.summary", f"좌표계 미검증 {s1['crsUnverified']} · 주소 비교 불가 {s1['addrNA']} · 법정동 비교 불가 {s1['adminNA']}",
        f"세 이유 모두 해당 {three}/47", "CONSISTENT" if three == 47 == s1["crsUnverified"] == s1["addrNA"] == s1["adminNA"] else "INCORRECT", "", "—",
        "evidence/match_candidates_47_review.csv")
    app = (VW / "viewer/app.js").read_text(encoding="utf-8")
    dist_note = "원천 좌표 기준 산출값" in app and "원천 좌표 기준 거리" in app
    add("VC-D1d", "viewer/app.js 후보 거리 표기", "후보 거리(m) 옆 주석: " + ("‘원천 좌표 기준’ 있음" if dist_note else "없음"),
        "저장 거리는 원천 좌표(반올림 전) 기준 — 그래프 좌표로는 최대 0.12 m 다름",
        "CONSISTENT" if dist_note else "NEEDS_WORDING", "거리 표기 옆에 ‘원천 좌표 기준’ 주석이 있어야 한다", "P2", "evidence/match_candidates_47_review.csv")

    # D-2 — 어휘표 행
    m79 = {int(r["xlsx_row"]): r for r in read_csv(EVID / "mapping_79_rows.csv")}
    gen_diff, ver_diff = [], []
    for r in D["d2"]["rows"]:
        xr = r.get("xlsxRow")
        if not xr or xr not in m79:
            continue
        a = m79[xr]
        mygen = "yes" if a["GENERATED"] in ("GENERATED", "PARTIAL") else "cond" if a["GENERATED"] == "AS_CONDITION" else "no"
        if r["gen"] != mygen:
            gen_diff.append((xr, r["gen"], a["GENERATED"]))
        if r["gen"] in ("yes", "cond") and r["ver"] in ("none", "") and a["SOURCE_VERIFIED"] in ("VERIFIED_FULL", "VERIFIED_PARTIAL"):
            ver_diff.append((xr, r["ver"], a["SOURCE_VERIFIED"]))
    h = D["d2"]["headline"]
    strict_n = sum(1 for r in m79.values() if r["strict_binary_mismatch"] == "True")
    add("VC-D2a", "viewer/data/sceneD.js d2.headline.claim", f"기재≠실제 {h['claim']}행", f"{strict_n}행(O열 기준, 재감사 MAP-05)",
        "CONSISTENT" if h["claim"] == strict_n else "INCORRECT", "", "—" if h["claim"] == strict_n else "P1", "evidence/mapping_79_rows.csv")
    gseg = {k: n for k, _, n, _ in next(a for a in D["d2"]["axes"] if a["key"] == "gen")["segs"]}
    add("VC-D2b", "viewer/data/sceneD.js d2.axes[gen] · rows", f"생성됨 {gseg.get('yes')} · 조건 판정으로만 {gseg.get('cond')} · 트리플 없음 {gseg.get('no')}",
        "; ".join(f"{x}행 화면 {g_} → 재감사 {a_}" for x, g_, a_ in gen_diff) or "행별 생성 상태가 재감사와 같음(조건 판정으로만 들어간 행 구분 포함)",
        "NEEDS_WORDING" if gen_diff else "CONSISTENT", "설계 어휘 트리플이 없고 조건 판정으로만 들어간 행은 ‘트리플 없음’과 구분돼야 한다",
        "P2", "evidence/mapping_79_rows.csv")
    add("VC-D2c", "viewer/data/sceneD.js d2.headline.unverifiedGen · axes[ver]",
        f"생성됐지만 원천 대조 없음 {h['unverifiedGen']}행 · 화면 계보 대조 {h['checked']}행 · 재감사 대조 {h.get('auditChecked')}행",
        f"재감사가 대조했는데 화면이 ‘대조 없음’으로 둔 행 {len(ver_diff)}: " + ",".join(str(x) for x, _, _ in ver_diff),
        "OUTDATED" if ver_diff else "CONSISTENT", "재감사가 대조한 행은 화면에 ‘재감사에서 대조·일치’로 구분 표시돼야 한다",
        "P2", "evidence/mapping_coverage.csv")

    # P1
    part = {r["stage"]: r for r in read_csv(EVID / "foodservice_partition.csv")}
    ns = {x["key"]: x["n"] for x in P1["flow"]["parts"]}
    okp = (P1["flow"]["source"]["n"], ns["included"], ns["SCOPE_closed"], ns["SCOPE_induty_not_in_service_set"]) == (
        int(part["군산 원천"]["count"]), int(part["정제본(clean)"]["count"]), int(part["폐업(SCOPE_closed)"]["count"]), int(part["업종 밖(SCOPE_induty)"]["count"]))
    add("VC-P1", "viewer/data/p1.js flow", f"{P1['flow']['source']['n']} → {ns['included']} + {ns['SCOPE_closed']} + {ns['SCOPE_induty_not_in_service_set']}",
        "키 집합으로 같은 분할 재현", "CONSISTENT" if okp else "INCORRECT", "", "—", "evidence/foodservice_partition.csv")
    diff2 = read_csv(EVID / "foodservice_row_difference.csv")
    note_ok = "서로 다른 추출본" not in P1["flow"]["note"] and "INSTT_NM" in P1["flow"]["note"] and "폐업" in P1["flow"]["note"]
    add("VC-P1n", "viewer/data/p1.js flow.note", P1["flow"]["note"],
        "차이 2건 = " + ", ".join(r["BSN_LCNS_LEDG_NO"] for r in diff2 if r["in_set_difference"] == "True") + " (주소 성남시 수정구·완주군, 기관명 군산시, 둘 다 폐업 → 그래프 영향 없음)",
        "CONSISTENT" if note_ok else "OUTDATED", "2행 차이의 원인(추출 조건: 주소 또는 기관명 / 필터 기록: 주소만)과 영향 0을 적어야 한다",
        "P2", "evidence/foodservice_row_difference.csv")

    # 문서 문구
    # 02·04·05 문서는 2026-12-04 18:26 시점 기록(커밋 c1d914b)으로 보존한다 — 고치지 않고, README가 현재 상태와 대체 문서를 안내하는지만 본다.
    docs = ["README.md"]
    hits = []
    for d in docs:
        for i, line in enumerate((VW / d).read_text(encoding="utf-8").splitlines(), start=1):
            if re.search(r"67/67|62/62", line):
                hits.append((d, i, line.strip()))
    for d, i, line in hits:
        scoped = any(w in line for w in ("수치 독립 재계산", "브라우저 과업", "시나리오", "독립 재계산 검증(생성기를 쓰지 않음)", "화면 데이터", "원천 정합성 감사가 아님"))
        add(f"VC-DOC-{d.split('_')[0]}-{i}", f"reports/gdt-visualization-redesign-2026-12-04/{d}:{i}", line[:160],
            "67/67은 화면 파생 수치 재계산, 62/62는 브라우저 과업 — 원천·매핑·RDF 정합성 감사가 아님",
            "CONSISTENT_WITH_NOTE" if scoped else "NEEDS_WORDING",
            "‘(화면 데이터 재계산 검증 — 원천 정합성 재감사는 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit)’를 덧붙인다", "P2", "checks/verification_results.md")
    readme = (VW / "README.md").read_text(encoding="utf-8")
    sup = "07_FINAL_TEAM_HANDOFF.md" in readme and "05_team_visualization_handoff.md" in readme and "수정 전" in readme
    add("VC-DOC-05", "reports/gdt-visualization-redesign-2026-12-04/README.md", "05 인계서(수정 전 기록)가 최신 인계서로 대체됐다는 안내: " + ("있음" if sup else "없음"),
        "05 인계서의 ‘19행·14행·2행 차이 미해결·생성된 사실은 … 검증’은 수정 전 수치·표현 — 문서는 기록으로 보존하고 README가 대체 문서를 가리켜야 한다",
        "CONSISTENT" if sup else "NEEDS_WORDING", "README에 ‘05 인계서는 수정 전 기록, 최신은 reports/gdt-rdf-remediation-2026-12-04/07_FINAL_TEAM_HANDOFF.md’를 적는다", "P2",
        "06_DETAILED_HANDOFF_BEFORE_AFTER.md")
    write_csv(EVID / "viewer_corrections.csv", rows, ["corr_id", "location", "viewer_claim", "audit_value", "verdict", "recommended_text_or_action", "severity", "evidence"])
    vc = Counter(r["verdict"] for r in rows)
    ck.add("VW-01", "뷰어 수치·문구 대조", "PARTIAL" if any(r["verdict"] in ("NEEDS_WORDING", "OUTDATED") for r in rows) else "PASS", len(rows),
           ", ".join(f"{k} {v}" for k, v in vc.most_common()), evidence="evidence/viewer_corrections.csv", note="2026-12-04 갱신된 뷰어를 재감사 결과와 대조")
    ck.add("VW-02", "뷰어 핵심 수치(170/88/46/26·186·0·47·8,499·18,404 분할·후보 47 상세)가 독립 결과와 같음",
           "PASS" if not any(r["verdict"] == "INCORRECT" for r in rows) else "FAIL", "수치 항목", f"INCORRECT {vc.get('INCORRECT', 0)}", 0, "evidence/viewer_corrections.csv")
    ck.save()


if __name__ == "__main__":
    main()
