"""P2 12-04 재설계 뷰어의 수치·문구를 이번 감사 결과와 대조한다. 뷰어 파일은 읽기만 하고 고치지 않는다.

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
        "NEEDS_WORDING" if crs_unv == nrel and "포함" in gl["spatial"]["note"] else "CONSISTENT",
        "‘좌표계 미검증 포함’ → ‘전부 좌표계 미검증(crs_unverified)’. ‘포함’은 일부만 미검증인 것처럼 읽힌다", "P2", "evidence/spatial_relation_profile.csv")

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
    add("VC-D1d", "viewer/data/sceneD.js d1.rows[].distanceM 표시", "후보 거리(m)", "저장 거리는 원천 좌표(반올림 전) 기준 — 그래프 좌표로는 최대 0.12 m 다름",
        "NEEDS_WORDING", "거리 표기 옆에 ‘원천 좌표 기준’ 주석. 그래프 좌표로 다시 재면 0.1 m 단위에서 25건이 다르다", "P2", "evidence/match_candidates_47_review.csv")

    # D-2 — 어휘표 행
    m79 = {int(r["xlsx_row"]): r for r in read_csv(EVID / "mapping_79_rows.csv")}
    gen_diff, ver_diff = [], []
    for r in D["d2"]["rows"]:
        xr = r.get("xlsxRow")
        if not xr or xr not in m79:
            continue
        a = m79[xr]
        mygen = "yes" if a["GENERATED"] in ("GENERATED", "PARTIAL") else "cond" if a["GENERATED"] == "AS_CONDITION" else "no"
        if (r["gen"] == "yes") != (mygen == "yes") or mygen == "cond":
            gen_diff.append((xr, r["gen"], a["GENERATED"]))
        if r["gen"] == "yes" and r["ver"] in ("none", "") and a["SOURCE_VERIFIED"] in ("VERIFIED_FULL", "VERIFIED_PARTIAL"):
            ver_diff.append((xr, r["ver"], a["SOURCE_VERIFIED"]))
    h = D["d2"]["headline"]
    add("VC-D2a", "viewer/data/sceneD.js d2.headline.claim", f"기재≠실제 {h['claim']}행", "19행(O열 기준, 같은 행 목록) · 비고 문장 포함 시 22행",
        "CONSISTENT_WITH_NOTE", "‘O열(그래프 반영) 기준 19행’이라고 기준을 적고, 비고의 ‘그래프:’ 문장까지 보면 3행(25·35·65) 더 있다고 덧붙인다", "P2",
        "evidence/mapping_discrepancies.csv")
    add("VC-D2b", "viewer/data/sceneD.js d2.axes[gen] · rows", "생성됨 45 · 트리플 없음 34", "; ".join(f"{x}행 화면 {g_} → 실제 {a_}" for x, g_, a_ in gen_diff),
        "NEEDS_WORDING" if gen_diff else "CONSISTENT",
        "25행(무장애 상세 28항목)·65행(주차 운영시간)은 설계 어휘 트리플은 없지만 원천 값이 kogdt:ConditionAssertion 판정(756·176건)으로 들어 있다. ‘트리플 없음’ 대신 ‘설계 어휘 없음(조건 판정으로만)’",
        "P2", "evidence/mapping_79_rows.csv")
    add("VC-D2c", "viewer/data/sceneD.js d2.headline.unverifiedGen · axes[ver]", f"생성됐지만 원천 대조 없음 {h['unverifiedGen']}행 · 대조 {h['checked']}행",
        f"이번 감사에서 {len(ver_diff)}행 대조 완료(전부 일치): " + ",".join(str(x) for x, _, _ in ver_diff),
        "OUTDATED" if ver_diff else "CONSISTENT",
        "화면 수치는 12-04 검증기 범위 기준이라 그 시점에는 맞다. 갱신 시 ‘원천 대조 47/47행(45 설계 어휘 + 2 조건 판정), 불일치 0’과 이 감사 증거 경로를 적는다",
        "P2", "evidence/mapping_coverage.csv")

    # P1
    part = {r["stage"]: r for r in read_csv(EVID / "foodservice_partition.csv")}
    ns = {x["key"]: x["n"] for x in P1["flow"]["parts"]}
    okp = (P1["flow"]["source"]["n"], ns["included"], ns["SCOPE_closed"], ns["SCOPE_induty_not_in_service_set"]) == (
        int(part["군산 원천"]["count"]), int(part["정제본(clean)"]["count"]), int(part["폐업(SCOPE_closed)"]["count"]), int(part["업종 밖(SCOPE_induty)"]["count"]))
    add("VC-P1", "viewer/data/p1.js flow", f"{P1['flow']['source']['n']} → {ns['included']} + {ns['SCOPE_closed']} + {ns['SCOPE_induty_not_in_service_set']}",
        "키 집합으로 같은 분할 재현", "CONSISTENT" if okp else "INCORRECT", "", "—", "evidence/foodservice_partition.csv")
    diff2 = read_csv(EVID / "foodservice_row_difference.csv")
    add("VC-P1n", "viewer/data/p1.js flow.note · 02 문서 128행 · 04 문서 87행", P1["flow"]["note"],
        "해결: 차이 2건 = " + ", ".join(r["BSN_LCNS_LEDG_NO"] for r in diff2 if r["in_set_difference"] == "True") + " (주소 성남시 수정구·완주군, 기관명 군산시, 둘 다 폐업 → 그래프 영향 없음)",
        "OUTDATED", "‘2행 차이(서로 다른 추출본)’ → ‘원천 추출은 주소 또는 기관명(INSTT_NM)에 군산시, 필터 기록은 주소만 — 그 차이 2건은 모두 폐업이라 포함 5,975에 영향 없음’",
        "P2", "evidence/foodservice_row_difference.csv")

    # 문서 문구
    docs = ["README.md", "02_insight_questions_and_metrics.md", "04_visual_qa_and_accuracy.md", "05_team_visualization_handoff.md"]
    hits = []
    for d in docs:
        for i, line in enumerate((VW / d).read_text(encoding="utf-8").splitlines(), start=1):
            if re.search(r"67/67|62/62", line):
                hits.append((d, i, line.strip()))
    for d, i, line in hits:
        scoped = any(w in line for w in ("수치 독립 재계산", "브라우저 과업", "시나리오", "독립 재계산 검증(생성기를 쓰지 않음)"))
        add(f"VC-DOC-{d.split('_')[0]}-{i}", f"reports/gdt-visualization-redesign-2026-12-04/{d}:{i}", line[:160],
            "67/67은 화면 파생 수치 재계산, 62/62는 브라우저 과업 — 원천·매핑·RDF 정합성 감사가 아님",
            "CONSISTENT_WITH_NOTE" if scoped else "NEEDS_WORDING",
            "‘(화면 데이터 재계산 검증 — 원천 정합성 감사는 reports/gdt-jsonld-integrity-audit-2026-12-04)’를 덧붙인다", "P2", "checks/verification_results.md")
    t05 = (VW / "05_team_visualization_handoff.md").read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(t05, start=1):
        if "생성된 사실은 원천 행까지" in line:
            add(f"VC-DOC-05-{i}", f"reports/gdt-visualization-redesign-2026-12-04/05_team_visualization_handoff.md:{i}", line.strip()[:200],
                "12-04 화면 기준 생성 45행 중 31행만 대조(14행 미대조) — ‘생성된 사실은 … 검증’은 전부 검증된 것처럼 들린다",
                "NEEDS_WORDING", "‘화면이 대조한 31행은 원천 행까지 5단계로 되짚는다. 나머지 14행은 정합성 감사(12-04)에서 대조했다’로 범위를 밝힌다", "P2",
                "evidence/mapping_coverage.csv")
    write_csv(EVID / "viewer_corrections.csv", rows, ["corr_id", "location", "viewer_claim", "audit_value", "verdict", "recommended_text_or_action", "severity", "evidence"])
    vc = Counter(r["verdict"] for r in rows)
    ck.add("VW-01", "뷰어 수치·문구 대조", "PARTIAL" if any(r["verdict"] in ("NEEDS_WORDING", "OUTDATED") for r in rows) else "PASS", len(rows),
           ", ".join(f"{k} {v}" for k, v in vc.most_common()), evidence="evidence/viewer_corrections.csv", note="뷰어는 고치지 않았다 — 고칠 문구만 기록")
    ck.add("VW-02", "뷰어 핵심 수치(170/88/46/26·186·0·47·8,499·18,404 분할·후보 47 상세)가 독립 결과와 같음",
           "PASS" if not any(r["verdict"] == "INCORRECT" for r in rows) else "FAIL", "수치 항목", f"INCORRECT {vc.get('INCORRECT', 0)}", 0, "evidence/viewer_corrections.csv")
    ck.save()


if __name__ == "__main__":
    main()
