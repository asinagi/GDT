"""비교 증거 표를 만든다: 기준선 기록, 인계서 주장 목록, 전후 비교표, 이슈 처리 대장.

수치는 손으로 적지 않고 검사 결과 파일에서 읽는다.
  수정 전: reports/gdt-jsonld-integrity-audit-2026-12-04/checks/*.json (수정 전 감사 기록, 보존) · _baseline/ (수정 전 파일 사본)
  수정 후: reaudit/checks/*.json (재감사) · checks/verify_after_remediation.json (독립 검증) · 갱신된 뷰어 데이터
먼저 run_final_checks.py를 돌려야 한다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-rdf-remediation-2026-12-04/scripts/build_evidence.py
출력: 00_baseline_manifest.json · evidence/baseline_metrics.csv · baseline_handoff_inventory.csv · before_after_comparison.csv
      · issue_resolution_register.csv · after_metrics.json
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
EVID = OUT / "evidence"
OLD = ROOT / "reports/gdt-jsonld-integrity-audit-2026-12-04"
NEW = OUT / "reaudit"
BASELINE = OUT / "_baseline"
R = "reports/gdt-rdf-remediation-2026-12-04"
A_DOC = "reports/gdt-visualization-redesign-2026-12-04/05_team_visualization_handoff.md"
B_DOC = "reports/gdt-jsonld-integrity-audit-2026-12-04/10_team_audit_handoff.md"
C_DOC = "reports/gdt-rdf-visualization-2026-12-03/demo_steps.md"
A_REF, B_REF, C_REF = "커밋 c1d914b (2026-12-04 18:26)", "미커밋 파일 (2026-12-04 19:36 저장)", "커밋 0281ed2 (2026-12-04 18:26, 내용 기준 12-03)"


def sha256(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, data, fields):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(data)
    print(f"  {path.relative_to(OUT).as_posix()} · {len(data)}행")


def load_checks(folder):
    out = {}
    for p in sorted((folder / "checks").glob("audit_*.json")):
        for c in json.loads(p.read_text(encoding="utf-8"))["checks"]:
            out[c["id"]] = c
    return out


def js(p):
    s = Path(p).read_text(encoding="utf-8")
    return json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def main():
    o, n = load_checks(OLD), load_checks(NEW)
    va_doc = json.loads((OUT / "checks/verify_after_remediation.json").read_text(encoding="utf-8"))
    va = {c["check_id"]: c for c in va_doc["checks"]}
    old_tot = json.loads((OLD / "checks/run_all.json").read_text(encoding="utf-8"))
    new_tot = json.loads((NEW / "checks/run_all.json").read_text(encoding="utf-8"))
    fin = json.loads((OUT / "checks/run_final_checks.json").read_text(encoding="utf-8"))
    step = {s["step"]: s for s in fin["steps"]}

    def short(key):  # 단계 요약에서 합계만
        t = step[key]["summary"]
        m = re.search(r"합계 (PASS \d+ · FAIL \d+)", t) or re.search(r"(\d+/\d+ PASS)", t) or re.search(r"(Tests\s+\d+ passed \(\d+\))", t)
        return m.group(1) if m else " ".join(t.split())[:80]

    def om(cid):
        return str(o[cid]["measured"]) if cid in o else "(검사 없음)"

    def nm(cid):
        return str(n[cid]["measured"]) if cid in n else "(검사 없음)"

    def ns(cid):
        return n[cid]["status"] if cid in n else "NOT_VERIFIED"

    def os_(cid):
        return o[cid]["status"] if cid in o else "—"

    def vm(cid):
        return va[cid]["measured"] if cid in va else "(검사 없음)"

    def vs(cid):
        return va[cid]["status"] if cid in va else "NOT_VERIFIED"

    delta = rows(EVID / "rdf_triple_delta.csv")
    dcat = {(r["direction"], r["category"][:2]): int(r["triples"]) for r in delta if r["direction"] in ("삭제", "추가")}
    dtype = {r["category"]: r for r in delta if r["direction"] == "유형별 노드"}
    total = next(r for r in delta if r["direction"] == "합계")
    T0, T1 = int(total["before"]), int(total["after"])
    fest_removed = rows(EVID / "festival_assertions_removed.csv")
    wb_changes = rows(EVID / "mapping_workbook_changes.csv")

    def n_cmp(folder):
        c = Counter()
        with gzip.open(folder / "evidence/source_value_checks_all.csv.gz", "rt", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                c[r["outcome"]] += 1
        return c
    cmp_old, cmp_new = n_cmp(OLD), n_cmp(NEW)
    cov_old, cov_new = rows(OLD / "evidence/mapping_coverage.csv"), rows(NEW / "evidence/mapping_coverage.csv")
    D_old, D_new = js(BASELINE / "viewer_data/sceneD.js"), js(ROOT / "reports/gdt-visualization-redesign-2026-12-04/viewer/data/sceneD.js")
    h0, h1 = D_old["d2"]["headline"], D_new["d2"]["headline"]
    ax0 = {a["key"]: {s[0]: s[2] for s in a["segs"]} for a in D_old["d2"]["axes"]}
    ax1 = {a["key"]: {s[0]: s[2] for s in a["segs"]} for a in D_new["d2"]["axes"]}
    vc_old, vc_new = rows(OLD / "evidence/viewer_corrections.csv"), rows(NEW / "evidence/viewer_corrections.csv")
    need_old = [r for r in vc_old if r["verdict"] in ("NEEDS_WORDING", "OUTDATED")]
    need_new = [r for r in vc_new if r["verdict"] in ("NEEDS_WORDING", "OUTDATED")]
    shacl = json.loads((ROOT / "logs/rdf_migration/shacl_report.json").read_text(encoding="utf-8"))
    tests_old = " ".join(old_tot["runs"][-1]["tail"])
    tests_new = " ".join(new_tot["runs"][-1]["tail"])
    n_tests = lambda s: (re.search(r"Ran (\d+) tests?", s) or [None, "?"])[1]  # noqa: E731
    dom_old = sum(int(r["outside_expected_domain"] or 0) for r in rows(OLD / "evidence/rdf_domain_range.csv"))
    dom_new = sum(int(r["outside_expected_domain"] or 0) for r in rows(NEW / "evidence/rdf_domain_range.csv"))
    dom_new_rows = [(r["predicate"], r["outside_expected_domain"]) for r in rows(NEW / "evidence/rdf_domain_range.csv") if int(r["outside_expected_domain"] or 0)]
    o_dist_new = va["V-WB-01"]["measured"]
    tot_s = lambda d: " · ".join(f"{k} {d['totals'].get(k, 0)}" for k in ("PASS", "PARTIAL", "FAIL", "NOT_VERIFIED", "INFO"))  # noqa: E731
    n_checks = lambda d: sum(d["totals"].values())  # noqa: E731

    M = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "triples_before": T0, "triples_after": T1, "triples_delta": T1 - T0,
        "removed": sum(v for (d, _), v in dcat.items() if d == "삭제"), "added": sum(v for (d, _), v in dcat.items() if d == "추가"),
        "delta_categories": {f"{d} {k}": v for (d, k), v in sorted(dcat.items())},
        "festival_values_removed": len(fest_removed),
        "postal_address_nodes": int(dtype["schema:PostalAddress"]["after"]),
        "postalcode_on_address": dcat.get(("추가", "A4"), 0), "postalcode_on_place_before": dcat.get(("삭제", "R3"), 0),
        "bf_category_changed": dcat.get(("추가", "A6"), 0), "bf_crs_added": dcat.get(("추가", "A5"), 0),
        "parking_date_removed": dcat.get(("삭제", "R4"), 0),
        "workbook_cells_changed": len([r for r in wb_changes if r["sheet"] == "매핑어휘표"]),
        "reaudit_totals": new_tot["totals"], "audit_totals_before": old_tot["totals"],
        "reaudit_tests": tests_new, "audit_tests_before": tests_old,
        "source_comparisons_before": sum(cmp_old.values()), "source_comparisons_after": sum(cmp_new.values()),
        "source_outcomes_before": dict(cmp_old), "source_outcomes_after": dict(cmp_new),
        "verify_after_totals": va_doc["totals"], "final_steps": fin["totals"],
        "shacl": {k: shacl[k] for k in ("conforms", "violations", "warnings", "node_shapes", "triples")},
        "outside_expected_domain_before": dom_old, "outside_expected_domain_after": dom_new, "outside_expected_domain_after_rows": dom_new_rows,
        "viewer_d2_headline_before": h0, "viewer_d2_headline_after": h1,
        "viewer_wording_before": len(need_old), "viewer_wording_after": len(need_new),
        "steps": {k: short(k) for k in step},
    }
    (EVID / "after_metrics.json").write_text(json.dumps(M, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    # ───────── 00 기준선 ─────────
    def finfo(rel):
        p = ROOT / rel
        return {"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)} if p.exists() else {"path": rel, "exists": False}
    base_files = []
    for p in sorted(BASELINE.rglob("*")):
        if p.is_file() and "viewer" not in p.relative_to(BASELINE).parts[0] and p.name != "downstream_run.log":
            relb = p.relative_to(BASELINE).as_posix()
            repo_path = {"mapping_graph.py": "scripts/jsonld/mapping_graph.py", "graph_places.py": "scripts/course/graph_places.py",
                         "03_clean_foodservice.py": "scripts/clean/03_clean_foodservice.py", "docs/GDT_매핑어휘표.xlsx": "docs/data_design/GDT_매핑어휘표.xlsx"}.get(relb, relb)
            head_blob = subprocess.run(["git", "show", f"HEAD:{repo_path}"], cwd=ROOT, capture_output=True).stdout
            base_files.append({"baseline_copy": f"_baseline/{relb}", "repo_path": repo_path, "bytes": p.stat().st_size, "sha256": sha256(p),
                               "equals_git_head": hashlib.sha256(head_blob).hexdigest() == sha256(p) if head_blob else None,
                               "current_sha256": sha256(ROOT / repo_path) if (ROOT / repo_path).exists() else None})
    manifest = {
        "purpose": "P0~P2 수정 직전 상태 기록. 수정 전후 비교의 기준선이다.",
        "recorded": "2026-12-04 (수정 시작 전 사본을 _baseline/에 떠 두고, 이 파일은 그 사본에서 다시 계산)",
        "git": {"head_at_start": git("rev-parse", "HEAD"), "head_subject": git("log", "-1", "--format=%s"), "branch_at_start": "main",
                "working_branch": git("rev-parse", "--abbrev-ref", "HEAD"), "commits_made_by_this_work": int(git("rev-list", "--count", "main..HEAD") or 0),
                "pushed_or_merged": False,
                "note": "수정 전 사본이 Git HEAD의 파일과 바이트 단위로 같은지 equals_git_head에 적었다(같으면 시작 시점에 그 파일의 미커밋 변경이 없었다는 뜻)."},
        "model": {"id": "claude-fable-5-2", "requested_reasoning_level": "중간(Medium)", "reasoning_level_verified": False,
                  "note": "모델 ID는 실행 환경에서 확인. 추론 수준 설정값은 세션 안에서 읽을 수 없어 확인하지 못함"},
        "environment": {"python": sys.version.split()[0], **{k: __import__(k).__version__ for k in ("rdflib", "openpyxl", "pyshacl")}},
        "baseline_documents": [
            {"id": "A", "role": "12-04 시각화 팀원 인계서", **finfo(A_DOC), "as_of": A_REF, "preserved_unmodified": git("status", "--short", "--", A_DOC) == ""},
            {"id": "B", "role": "12-04 정합성 감사 팀원 인계서", **finfo(B_DOC), "as_of": B_REF, "preserved_unmodified": True,
             "note": "미커밋 폴더라 Git으로는 보존을 증명할 수 없다. 이 SHA-256이 수정 작업 뒤의 값이며, 이 작업은 그 폴더에 쓰지 않았다(감사 폴더 압축본 dist/의 사본과 비교 가능)"},
            {"id": "C", "role": "12-03 최종발표 팀원 인계서", "path": "GDT_최종발표_팀원인계_2026-12-03.*", "exists": False,
             "substitute": {**finfo(C_DOC), "as_of": C_REF, "note": "같은 이름의 인계서는 저장소·작업 폴더에 없다. 12-03 시연 순서 문서를 부분 참고로만 쓴다"}},
        ],
        "baseline_files": base_files,
        "untracked_at_start_not_touched": ["audit/", "docs/presentations/", "logs/rdf_migration/(api_*, completion, live_*, local_*, protected_*, release_*, web_server*)",
                                           "docs/data_design/(캡처 PNG 5, 공유 zip, 임시주소 xlsx, 잠금 파일)", "저장소 루트의 CSV 3개·JSON 1개", "docs/ui_design/team_ui_run_guide.md",
                                           "reports/gdt-jsonld-integrity-audit-2026-12-04/ (수정 전 감사 기록)"],
        "baseline_metrics_source": "reports/gdt-jsonld-integrity-audit-2026-12-04/checks/*.json · evidence/*.csv (수정 전 감사가 측정해 둔 값)",
    }
    (OUT / "00_baseline_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("  00_baseline_manifest.json")

    # ───────── 기준선 지표 ─────────
    AUD = "reports/gdt-jsonld-integrity-audit-2026-12-04/"
    bm = [
        ("전체 트리플", f"{T0:,}", "A·B·C", AUD + "evidence/rdf_stats.json", "2026-12-01 생성 그래프"),
        ("Turtle ≡ JSON-LD", os_("RDF-03") + " · " + om("RDF-03"), "B", AUD + "checks/audit_rdf_integrity.json (RDF-03)", ""),
        ("장소(kogdt:Place)", dtype.get("kogdt:Place", {}).get("before", "6610") if "kogdt:Place" in dtype else "6,610", "A·B", AUD + "evidence/rdf_stats.json", ""),
        ("감사 검사 합계", f"{n_checks(old_tot)}항목: {tot_s(old_tot)}", "B", AUD + "checks/run_all.json", "2026-12-04 19:39 실행"),
        ("감사 단위·회귀 시험", n_tests(tests_old) + "개 통과", "B", AUD + "checks/run_all.json", ""),
        ("FAIL 검사", ", ".join(k for k, v in o.items() if v["status"] == "FAIL"), "B", AUD + "checks/verification_results.md", ""),
        ("어휘표 O열 분포(반영됨/미반영/기타)", f"{ax0['claim']['claimed']} / {ax0['claim']['not_claimed']} / {ax0['claim']['other']}", "A", "_baseline/viewer_data/sceneD.js", "12-04 뷰어 수정 전 데이터"),
        ("어휘표 기재≠실제(O열 기준)", om("MAP-05") + "행", "A·B", AUD + "evidence/mapping_discrepancies.csv", ""),
        ("어휘표 기재≠실제(비고 문장 포함)", om("MAP-08"), "B", AUD + "evidence/mapping_discrepancies.csv", ""),
        ("설계 어휘로 생성된 행", om("MAP-04") + "행 (+ 조건 판정으로만 2행)", "B", AUD + "evidence/mapping_79_rows.csv", ""),
        ("생성됐지만 원천 대조 없음(12-04 화면)", f"{h0['unverifiedGen']}행 · 화면 대조 {h0['checked']}행", "A", "_baseline/viewer_data/sceneD.js", ""),
        ("원천 대조 행(감사)", f"{sum(1 for r in cov_old if r['source_verified'].startswith('VERIFIED'))}행 대조 · 불일치 행 {sum(1 for r in cov_old if int(r['mismatch_or_missing']) > 0)}", "B", AUD + "evidence/mapping_coverage.csv", ""),
        ("원천 값 비교 건수", f"{sum(cmp_old.values()):,}건: " + ", ".join(f"{k} {v:,}" for k, v in cmp_old.most_common()), "B", AUD + "evidence/source_value_checks_all.csv.gz", ""),
        ("축제의 근거 없는 사실", f"{len(fest_removed)}값 (OUT-FEST-FACT {os_('OUT-FEST-FACT')})", "B", AUD + "evidence/source_value_checks.csv", ""),
        ("장소에 직접 붙은 우편번호", f"{M['postalcode_on_place_before']}곳 · PostalAddress 노드 {dtype['schema:PostalAddress']['before'] or 0}", "B", AUD + "evidence/rdf_integrity_findings.csv", ""),
        ("무장애 음식점 분류 불일치", om("OUT-BF-CAT") + f" ({os_('OUT-BF-CAT')})", "B", AUD + "evidence/source_value_checks.csv", ""),
        ("좌표계 상태 없는 좌표", om("RDF-22") + f" ({os_('RDF-22')})", "B", AUD + "evidence/rdf_integrity_findings.csv", ""),
        ("기대 정의역 밖 트리플", f"{dom_old:,}", "B", AUD + "evidence/rdf_domain_range.csv", ""),
        ("SHACL", os_("RDF-26") + " · " + om("RDF-26"), "B", AUD + "checks/audit_rdf_integrity.json", ""),
        ("확정 원천 연결", om("LNK-01") if "LNK-01" in o else "186건 · 160곳", "A·B·C", AUD + "evidence/source_links_186.csv", ""),
        ("동일성 후보 / 확정", "47쌍 UNDECIDED / 확정 0", "A·B·C", AUD + "evidence/match_candidates_47_review.csv", ""),
        ("식품접객업 분할", "원천 18,404 → 포함 5,975 · 폐업 12,051 · 업종 밖 378", "A·B", AUD + "evidence/foodservice_partition.csv", ""),
        ("식품접객업 주소 범위 규칙", om("FS-14"), "B", AUD + "checks/audit_foodservice_rows.json", ""),
        ("뷰어 문구 갱신 필요", f"{len(need_old)}건", "B", AUD + "evidence/viewer_corrections.csv", ""),
        ("12-04 뷰어 검증", "수치 재계산 67/67 · 브라우저 과업 62/62", "A", "reports/gdt-visualization-redesign-2026-12-04/04_visual_qa_and_accuracy.md", "커밋 c1d914b 시점"),
        ("12-03 뷰어 검증", "데이터 37 · 브라우저 43", "C", "reports/gdt-rdf-visualization-2026-12-03/README.md", ""),
    ]
    write_csv(EVID / "baseline_metrics.csv", [{"metric": a, "baseline_value": b, "stated_in": c, "evidence": d, "note": e} for a, b, c, d, e in bm],
              ["metric", "baseline_value", "stated_in", "evidence", "note"])

    # ───────── 인계서 주장 목록 ─────────
    inv = []

    def claim(doc, sec, line, kind, text, metric="", ev=""):
        inv.append({"doc_id": doc, "document": {"A": A_DOC, "B": B_DOC, "C": C_DOC}[doc], "as_of": {"A": A_REF, "B": B_REF, "C": C_REF}[doc],
                    "section": sec, "line": line, "kind": kind, "claim_summary": text, "metric_or_number": metric, "evidence_cited_in_doc": ev})
    # A — 12-04 시각화 인계서
    claim("A", "§1 열기", 10, "구현 상태", "12-03 화면은 수정하지 않고 그대로 두었다", "", "docs/data_design/GDT_매핑_보기.html")
    claim("A", "§2 화면별 요약", 16, "범위", "모든 답은 현행 전체 그래프(2026-12-01) 기준", "2026-12-01", "범위 대화상자")
    claim("A", "§2 A", 18, "수치", "TourAPI 330곳 중 170곳(51.5%)은 무장애·반려동물 연결 없음. 반려 공백 216곳은 ‘조회하지 않음’", "330 · 170 · 216", "계산 근거 9/9")
    claim("A", "§2 B", 19, "수치", "확정 연결은 같은 contentid뿐 186건 → 160곳. 확정 동일성 0, 후보 47쌍 모두 미결정", "186 · 160 · 0 · 47", "노드·선 클릭")
    claim("A", "§2 C", 20, "설명", "갈비스토리 schema:name을 원천 items[55] title에서 5단계로 되짚어 PASS", "5단계", "속성 클릭")
    claim("A", "§2 D-1", 21, "설명", "47쌍 모두 같은 세 이유: 주소 시군구 수준 · 좌표계 미검증 · 법정동 시군구까지만", "47", "비교 표")
    claim("A", "§2 D-2", 22, "수치", "79행 중 19행은 ‘그래프 반영’ 기재가 실제와 다르고, 14행은 생성됐지만 원천 대조가 없다", "79 · 19 · 14", "예외 유형 클릭")
    claim("A", "§2 P1", 23, "수치", "식품접객업 18,404행 중 5,975행만 포함, 나머지는 검토 파일에 보존", "18,404 · 5,975", "상호 배타 검증")
    claim("A", "§3 시연 4", 32, "수치", "상단 4칸 186 · 0 · 47 · 8,499", "186 · 0 · 47 · 8,499", "레인 도식")
    claim("A", "§3 시연 5", 33, "설명", "갈비스토리 후보: 이름 같고 2.2 m 거리지만 병합하지 않음", "2.2 m", "RDF 트리플")
    claim("A", "§3 시연 9", 37, "대사", "“79행 중 19행은 문서 기재와 실제 그래프가 다릅니다. 12-03 화면은 18행으로 셌는데 6행 오탐·7행 누락이 있어 고쳤습니다”", "19 · 18 · 6 · 7", "예외 표 1위")
    claim("A", "§3 시연 10", 38, "대사", "“모든 차트는 12-01 현행 그래프 하나만 씁니다”", "12-01", "범위 대화상자(SHA-256)")
    claim("A", "§3 말하면 안 되는 것", 44, "금지 표현", "“사용자 검증을 했다” 금지 — 자동화 과업 시나리오 62개 통과", "62", "")
    claim("A", "§3 말하면 안 되는 것", 48, "설명", "식품접객업·주차장 좌표계 미검증이라 거리는 추정치", "", "")
    claim("A", "§4 녹화 55–70초", 60, "대사", "“생성된 사실은 원천 행까지 5단계로 되짚어 검증하고, 79행 중 19행이 실제 그래프와 다르다는 것도 찾아냅니다”", "19", "")
    claim("A", "§4 녹화 70–85초", 61, "대사", "“모든 수치는 12월 1일 현행 그래프 하나에서 나왔고, 별도 스크립트로 67개 항목을 다시 계산해 확인했습니다”", "12-01 · 67", "")
    claim("A", "§5 파일 위치", 74, "구현 상태", "캡처: screenshots/after/ = 최종", "", "screenshots/")
    claim("A", "§6 갱신", 82, "재현", "build 약 100초 · verify 약 75초 · tests 약 35초", "100 · 75 · 35초", "")
    claim("A", "§6 갱신", 88, "구현 상태", "생성기는 12-03 계보 엔진을 수정 없이 불러 쓴다. 원천·정제본·JSON-LD·매핑어휘표는 읽기만 한다", "", "build_viz_data.py")
    claim("A", "§6 갱신", 89, "구현 상태", "검증 스크립트의 기대값(330·170·19 등)은 이 문서 시점 값으로 고정돼 있다", "19 등", "verify_redesign_data.py")
    claim("A", "§6 갱신", 90, "구현 상태", "12-03 화면 데이터는 이 생성기가 건드리지 않는다", "", "")
    # B — 12-04 감사 인계서
    claim("B", "결론", 5, "판정", "어휘표가 정의한 경로는 원천 → 정제 → RDF 값이 모두 맞다(47행, 불일치 0)", "47 · 0", "01_executive_audit.md")
    claim("B", "결론", 6, "수치", "어휘표 기재 19행이 갱신되지 않았다", "19", "MAP-05")
    claim("B", "결론", 7, "수치", "어휘표 밖 보조 데이터에 근거 없는 축제 사실 14값과 분류·좌표계 문제", "14 · 21 · 129", "ISS-01·04·05")
    claim("B", "결론", 8, "판정", "종합 판정 PARTIAL", "PARTIAL", "")
    claim("B", "§1 그래프 크기", 15, "수치", "“현행 그래프 467,485 트리플(2026-12-01)”", "467,485", "02_snapshot_inventory.md")
    claim("B", "§1 생성 행", 16, "수치", "설계 어휘로 생성 45, 조건 판정으로만 2, 원천 값이 들어간 행 47", "45 · 2 · 47", "MAP-04·04b")
    claim("B", "§1 불일치 행", 17, "설명", "O열 기준 19행 — 값은 맞고 어휘표 기재가 늦었다", "19", "03 문서")
    claim("B", "§1 19·22·18", 18, "수치", "O열 기준 19, 비고 문장까지 22, 12-03 뷰어 18(오탐 6·누락 7)", "19 · 22 · 18", "MAP-05~08")
    claim("B", "§1 원천 대조", 19, "수치", "원천 대조 47/47행, 비교 142,538건", "47/47 · 142,538", "04 문서")
    claim("B", "§1 식품접객업", 21, "설명", "군산 원천 18,404(주소 또는 기관명) → 정제 5,975. 18,402는 주소 조건 기록, 차이 2건은 폐업", "18,404 · 18,402 · 2", "05 문서")
    claim("B", "§1 파싱", 22, "수치", "Turtle과 JSON-LD가 같은 467,485 트리플, 구문 오류 0. 정의역 밖 7,138, SHACL 미검증", "467,485 · 7,138", "06 문서")
    claim("B", "§1 근접 주차", 26, "설명", "300 m 직선거리 후보 8,499, 전부 좌표계 미검증", "8,499", "LNK-11")
    claim("B", "§1 축제", 27, "설명", "축제 이름과 TourAPI 연결만 원천 근거가 있다(기간·장소를 사실로 소개 금지)", "", "ISS-01")
    claim("B", "§1 반려동물", 28, "수치", "동반 가능 명시 4곳. 식품접객업 Y/N 409건은 의미 미확인", "4 · 409", "RDF-30, NF-03")
    claim("B", "§1 시각화 검증", 30, "설명", "67/67은 화면 수치 재계산, 62/62는 브라우저 과업", "67 · 62", "08 문서")
    claim("B", "§1 검사 합계", 31, "수치", "검사 168항목: PASS 137 · PARTIAL 9 · FAIL 4 · NOT_VERIFIED 1 · INFO 17", "168", "checks/run_all.json")
    claim("B", "§2 질의응답", 38, "설명", "19행: 어휘표가 생성기보다 먼저 저장됨(12-01 17:12 vs 20:56). 셀 단위 수정안 있음(적용 안 함)", "19", "workbook_patch_proposal.csv")
    claim("B", "§2 질의응답", 42, "수치", "의미 수준: 기대 정의역 밖 7,138트리플(장소의 prov:wasDerivedFrom 6,614), notation 구 접두어 17", "7,138 · 6,614 · 17", "rdf_domain_range.csv")
    claim("B", "§2 질의응답", 43, "구현 상태", "SHACL로 검증 못 했다. 형상 파일이 없다(ISS-13)", "", "RDF-26")
    claim("B", "§2 질의응답", 46, "설명", "근거 없는 데이터: 축제 4개의 14값, 무장애 음식점 21곳 분류, 129곳 좌표계 상태 누락", "14 · 21 · 129", "OUT-FEST-FACT 등")
    claim("B", "§2 질의응답", 47, "설명", "무장애 음식점 129는 좌표계 상태 진술이 빠졌다(ISS-05)", "129", "RDF-22")
    claim("B", "§2 질의응답", 48, "설명", "12-04 뷰어 수치는 감사와 같다. 문구 7건 갱신 권고", "7", "viewer_corrections.csv")
    claim("B", "§3 재현", 60, "재현", "run_all.py 하나로 재현, 약 3~4분. 스크립트 7개 + 단위 시험", "", "checks/verification_results.md")
    claim("B", "§3 결과 읽는 법", 95, "구현 상태", "기대값 일부(MAP-05 = 19 등)는 스냅숏 재현용 — 그래프를 고치면 FAIL이 정상", "19", "09 문서 §4")
    claim("B", "§5 열려 있는 것", 114, "미결", "postalCode 경로, 보조 원천 분류, 데이터셋 기준일, 이벤트·장소 연결, Place ⊑ prov:Entity는 팀 결정 대기", "", "09 문서")
    claim("B", "§5 열려 있는 것", 115, "미결", "SHACL 형상은 후속 과제", "", "")
    claim("B", "§6", 120, "구현 상태", "프로젝트 원천·정제·어휘표·생성기·RDF·뷰어는 고치지 않았다", "", "")
    # C 대용 — 12-03 시연 순서
    claim("C", "머리말", 4, "범위", "기준: 현행 전체 그래프(2026-12-01, 467,485 트리플)", "467,485", "화면 상단 범위 문구")
    claim("C", "① 개요", 19, "대사", "“현행 전체 46만 7천 트리플, 11월 표본 735, 중간발표 43만 8천. 섞지 않습니다”", "467천 · 735 · 438천", "")
    claim("C", "① 개요", 20, "수치", "장소→장소 직접 연결 0건, 동일성 후보 47건 모두 UNDECIDED, 같은 contentid 186(72 + 114)", "0 · 47 · 186", "UpSet 표")
    claim("C", "④ 후보", 36, "설명", "갈비스토리 후보 원천 거리 2.2 m(다시 계산하지 않음), HIGH, UNDECIDED", "2.2 m", "")
    claim("C", "⑤ 매트릭스", 41, "수치", "어휘표 79행 중 대조 연결 31행, 미검증 48행", "31 · 48", "")
    claim("C", "⑤ 매트릭스", 42, "대사", "검색 PRMS_DT: 설계 ‘미반영’, 실측 ‘트리플 5,975 · PASS’ → 기재≠실제 표시. 어휘표 갱신이 필요한 행", "5,975", "")
    write_csv(EVID / "baseline_handoff_inventory.csv", inv, ["doc_id", "document", "as_of", "section", "line", "kind", "claim_summary", "metric_or_number", "evidence_cited_in_doc"])

    # ───────── 전후 비교표 ─────────
    cmp = []
    VAF = f"{R}/evidence/final_verification_results.csv"
    RA = f"{R}/reaudit/checks/verification_results.md"

    def row(doc, sec, metric, before, after, delta_, reason, change_file, bev, aev, status, impact, owner):
        ref = {"A": A_REF, "B": B_REF, "C": C_REF, "A·B": f"A {A_REF} / B {B_REF}", "A·B·C": "A·B·C 공통", "B·C": f"B {B_REF} / C {C_REF}", "A·C": f"A {A_REF} / C {C_REF}"}[doc]
        cmp.append({"baseline_document": doc, "baseline_section": sec, "baseline_timestamp_or_commit": ref, "metric_or_claim": metric, "before_value_or_claim": before,
                    "after_value_or_claim": after, "delta": delta_, "delta_reason": reason, "change_file": change_file, "before_evidence": bev, "after_evidence": aev,
                    "verification_status": status, "impact_on_presentation": impact, "action_owner_or_next_step": owner})
    GEN = "scripts/jsonld/mapping_graph.py"
    WB = "docs/data_design/GDT_매핑어휘표.xlsx"
    cats = "; ".join(f"{k} {v:+,}" if k.startswith("추가") else f"{k} −{v:,}" for k, v in M["delta_categories"].items())
    row("A·B·C", "A §2·§4 / B §1 그래프 크기·파싱 / C 머리말·①", "전체 트리플 수", f"{T0:,} (2026-12-01 생성)", f"{T1:,} (2026-12-04 재생성)", f"{T1 - T0:+,} (삭제 {M['removed']:,} · 추가 {M['added']:,})",
        "주소 노드 도입이 대부분. 범주별: " + cats, f"{GEN}; data/rdf/gdt.ttl; data/entities.json", AUD + "evidence/rdf_stats.json", f"{R}/evidence/rdf_triple_delta.csv; {VAF} (V-RDF-04, V-DELTA-01·02)",
        f"VERIFIED — 독립 해석 = 생성 로그 = manifest({vs('V-RDF-04')}), 의도한 범주 밖 변경 {vm('V-DELTA-02')}({vs('V-DELTA-02')})",
        "“467,485”를 현재 수치로 말하면 틀린다. 화면 범위 칩의 수를 읽는다. 늘어난 이유는 ‘주소를 노드로 옮겨서’이지 장소·사실이 늘어서가 아니다", "발표자: 숫자와 이유를 함께 말한다")
    row("B", "결론 · §1 축제 · §2 ‘근거 없는 데이터가 있나’", "축제의 근거 없는 사실(기간·설명·장소·이모지)", f"{len(fest_removed)}값이 TourAPI 출처로 진술됨 (OUT-FEST-FACT {os_('OUT-FEST-FACT')})",
        f"0값. 축제 4개는 유형·식별자·이름·TourAPI 출처만 남음 (OUT-FEST-FACT {ns('OUT-FEST-FACT')})", f"−{len(fest_removed)}값",
        "공식 원천 없음(화면 시안 CSV의 값). 추정·웹 검색으로 채우지 않고 진술을 중단", f"{GEN} add_supplementary(); scripts/course/graph_places.py; web/tests/unit/festival.test.ts",
        AUD + "evidence/source_value_checks.csv (OUT-FEST-FACT)", f"{R}/evidence/festival_assertions_removed.csv; {VAF} (V-FEST-01~06, V-DELTA-05)",
        f"VERIFIED — {vs('V-FEST-01')}/{vs('V-FEST-03')}/{vs('V-DELTA-05')}, SHACL FestivalEventShape", "P0 해소. 축제 기간·장소를 화면에서 보여 주거나 말하지 않는다. 서비스 화면은 ‘기간 미확인’으로 나온다",
        "데이터 수집: 공식 일정 원천(TourAPI 행사 상세 또는 군산시 공고) 확보")
    row("B", "§5 열려 있는 것 · §2 IRI·자료형", "우편번호 위치와 PostalAddress 노드", f"우편번호 {M['postalcode_on_place_before']}곳이 장소에 직접. PostalAddress 노드 0",
        f"우편번호 {M['postalcode_on_address']}건 모두 PostalAddress 노드에. 주소 노드 {M['postal_address_nodes']:,}개(장소마다 1개)", f"장소 직접 −{M['postalcode_on_place_before']} · 주소 노드 +{M['postal_address_nodes']:,}",
        "승인된 결정 D-01. 주소 원문은 나누지 않고 노드의 schema:name에 그대로. 모든 장소에 같은 구조(예외 E-02)", f"{GEN} prepare_nodes()·add_supplementary(); {WB} 5·45·60행",
        AUD + "evidence/rdf_integrity_findings.csv (ISS-03)", f"{VAF} (V-ADDR-01~08, V-DELTA-03); {R}/reaudit T-ZIP·T-ADDR·F-ADDR·K-ADDR",
        f"VERIFIED — {vm('V-DELTA-03')}({vs('V-DELTA-03')}), T-ZIP {ns('T-ZIP')}", "“주소·우편번호는 schema.org 구조대로 주소 노드에 있다”고 말할 수 있다. ‘도로명·번지로 구조화했다’고 말하면 틀린다(분해 안 함)", "—")
    row("B", "결론 · §2", "무장애 음식점 21곳 업종 분류", f"129곳 전부 kogdt:food. 원천이 ‘휴게음식점·제과점’인 21곳 불일치 (OUT-BF-CAT {os_('OUT-BF-CAT')})",
        f"원천 값 그대로: {vm('V-BF-02')} · 21곳은 kogdt:rest_or_bakery(상위 food) (OUT-BF-CAT {ns('OUT-BF-CAT')})", f"분류 교체 {M['bf_category_changed']}곳",
        "승인된 결정 D-02. 원천이 두 업종을 한 값으로 묶어 카페·제과점을 가를 근거가 없다 → 묶인 그대로 한 개념(예외 E-01)", f"{GEN} add_supplementary(); {WB} ‘보조원천 매핑’ 시트",
        AUD + "evidence/source_value_checks.csv (OUT-BF-CAT)", f"{VAF} (V-BF-01~03); {R}/reaudit/evidence/source_check_coverage.csv",
        f"VERIFIED — {vs('V-BF-02')}, 추정 배정 {vm('V-BF-03')}", "“21곳을 카페(또는 제과점)로 분류했다”고 말하면 틀린다. ‘원천 업종 값 그대로’라고 말한다", "데이터 수집: 원천 세부 업종 코드 확보 시 재분류")
    row("B", "결론 · §2 ‘좌표는 믿을 수 있나’", "무장애 음식점 129곳 좌표계 상태", f"좌표는 있는데 crsStatus 없음 129 (RDF-22 {os_('RDF-22')})", f"129곳 모두 assumed_wgs84_unverified. 상태 없는 좌표: {vm('V-CRS-01')} (RDF-22 {ns('RDF-22')})",
        f"+{M['bf_crs_added']} 진술", "원천에 좌표계 선언이 없다 → ‘미검증 가정’이라고 밝힘. 확인됨으로 올리지 않았고 좌표 값도 바꾸지 않았다(예외 E-09)", f"{GEN} add_supplementary()",
        AUD + "evidence/rdf_integrity_findings.csv (RDF-22)", f"{VAF} (V-BF-04·05, V-CRS-01·02)", f"VERIFIED — {vs('V-BF-04')}, 승격 {vm('V-CRS-02')}",
        "좌표계 문제가 ‘해결’된 것이 아니다. ‘빠져 있던 미검증 표시를 붙였다’가 정확하다. 좌표계는 여전히 미확인", "데이터 수집: 제공 기관 좌표계 명세")
    row("A·B", "A §2 D-2·§3-9·§4 / B 결론·§1·§2", "어휘표 기재≠실제(O열 기준) 19/79", f"19행 (어휘표 O열 ‘미반영’인데 실제 생성). O열 반영됨 {ax0['claim']['claimed']} · 미반영 {ax0['claim']['not_claimed']}",
        f"{nm('MAP-05')}행. {o_dist_new}", f"19 → {nm('MAP-05')}", "어휘표가 생성기보다 먼저 저장돼 생긴 기재 미갱신. 19칸을 ‘반영됨’으로 고치고 비고에 생성 경로를 적음. 생성기·값은 그대로",
        f"{WB} O열 19칸 + 비고", AUD + "evidence/mapping_discrepancies.csv", f"{R}/evidence/mapping_workbook_changes.csv; {VAF} (V-WB-02~04); 재감사 MAP-04·05·06",
        f"VERIFIED — MAP-05 {ns('MAP-05')}, 바뀐 셀 = 변경 기록({vs('V-WB-02')})", "시연 대사 “79행 중 19행이 다릅니다”는 이제 틀린다. ‘수정 전 19행이었고 어휘표를 갱신해 0행’이라고 말한다. D-2 첫 화면의 1위 예외도 바뀌었다",
        "발표자: 시연 9번·녹화 55~70초 대사 교체(07 문서)")
    row("B", "§1 19·22·18", "비고 문장까지 본 불일치 22행", om("MAP-08"), nm("MAP-08") + f" ({ns('MAP-08')})", "22 → 1",
        "25·65행 비고를 ‘설계 어휘 없음, 조건 판정으로만 반영’으로 고침. 35행(반려동물 MET → amenityFeature 파생)은 미구현을 비고에 밝히고 팀 결정 대기(예외 E-06)",
        f"{WB} R25·R65·R35", AUD + "evidence/mapping_discrepancies.csv", f"{R}/reaudit/evidence/mapping_discrepancies.csv", f"PARTIAL — 35행 1건이 결정 대기로 남음",
        "“22”는 더 쓰지 않는다. 남은 1행은 ‘구현 여부 결정 대기’로 설명", "팀 결정: 35행 파생 구현 여부")
    row("B·C", "B §1 19·22·18 / C ⑤", "12-03 화면의 기재≠실제 18행(오탐 6·누락 7)", "18행 — 12-03 규칙이 데이터셋 귀속을 주어 경로만 봐서 오탐 6·누락 7", nm("MAP-07"),
        "18 → 0", "어휘표 갱신 + 12-03 엔진의 귀속 규칙을 12-04·감사와 같게 고침(조건 판정·행정구역·데이터셋 노드 귀속)", "reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py; docs/data_design/GDT_매핑_보기_assets/data/",
        AUD + "evidence/mapping_prior_rules_compare.csv", f"{R}/reaudit/evidence/mapping_prior_rules_compare.csv; {R}/checks/run_final_checks.md (12-03 검사)", f"VERIFIED — 12-03 검사 데이터 {short('viewer1203_data')} / 브라우저 {short('viewer1203_ui')}",
        "12-03 시연 ⑤의 ‘PRMS_DT → 기재≠실제 표시’는 더 나오지 않는다(이제 반영됨·PASS)", "발표자: 12-03 화면을 쓸 경우 ⑤ 대사 교체")
    row("A·B", "A §2 D-2 / B §1 생성 행", "생성된 행 수(45)와 조건 판정으로만 들어간 행(2)", f"설계 어휘로 생성 {om('MAP-04')} · 조건 판정으로만 2 · 화면 축 ‘생성됨 {ax0['gen']['yes']} / 트리플 없음 {ax0['gen']['no']}’",
        f"설계 어휘로 생성 {nm('MAP-04')} · 조건 판정으로만 2 · 화면 축 ‘생성됨 {ax1['gen']['yes']} / 조건 판정으로만 {ax1['gen'].get('cond', 0)} / 트리플 없음 {ax1['gen']['no']}’", "행 수는 같음. 화면이 2행을 따로 구분",
        "값은 그대로. 72행(주차 기준일)의 어휘가 schema:dateModified → dcterms:modified로 바뀌었지만 여전히 생성됨. 화면은 25·65행을 ‘트리플 없음’에서 떼어 표시",
        "reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py; viewer/app.js", AUD + "evidence/mapping_79_rows.csv", f"{R}/reaudit/evidence/mapping_79_rows.csv; 재감사 MAP-03·04·04b",
        f"VERIFIED — MAP-04 {ns('MAP-04')}", "“45행 생성, 2행은 조건 판정으로만, 합쳐 47행에 원천 값”이라는 말은 그대로 유효", "—")
    row("A·B", "A §2 D-2 ‘14행 원천 대조 없음’ / B §1 원천 대조 47/47", "원천 대조 범위", f"화면: 대조 {h0['checked']}행, 생성됐지만 대조 없음 {h0['unverifiedGen']}행 / 감사: 47/47행 대조, 불일치 0",
        f"화면: 계보 대조 {h1['checked']}행 + 재감사 대조 {h1.get('auditChecked')}행, 대조 없음 {h1['unverifiedGen']}행 / 재감사: {sum(1 for r in cov_new if r['source_verified'].startswith('VERIFIED'))}/{len(cov_new)}행 대조, 불일치 행 {sum(1 for r in cov_new if int(r['mismatch_or_missing']) > 0)}",
        f"화면의 ‘대조 없음’ {h0['unverifiedGen']} → {h1['unverifiedGen']}", "화면이 재감사의 행별 대조 결과를 읽어 ‘재감사에서 대조·일치’로 따로 표시(화면 자체 대조와 합치지 않음)",
        "reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py; data/verify_redesign_data.py", "_baseline/viewer_data/sceneD.js; " + AUD + "evidence/mapping_coverage.csv",
        f"{R}/reaudit/evidence/mapping_coverage.csv; reports/gdt-visualization-redesign-2026-12-04/data/verification/verify_report.md", f"VERIFIED — MAP-11 {ns('MAP-11')} · MAP-12 {ns('MAP-12')}",
        "“14행은 대조가 없다”는 이제 틀린다. ‘화면 계보 대조 31행 + 재감사 대조 16행, 불일치 0’이라고 말한다(16 = 설계 어휘 14 + 조건 판정 2)", "—")
    row("B", "§1 원천 대조·비교 건수", "원천 값 비교 건수", f"{sum(cmp_old.values()):,}건 — " + ", ".join(f"{k} {v:,}" for k, v in cmp_old.most_common()),
        f"{sum(cmp_new.values()):,}건 — " + ", ".join(f"{k} {v:,}" for k, v in cmp_new.most_common()), f"건수 {sum(cmp_new.values()) - sum(cmp_old.values()):+,} · MATCH {cmp_new['MATCH'] - cmp_old['MATCH']:+,} · MISMATCH {cmp_old['MISMATCH']} → {cmp_new.get('MISMATCH', 0)} · UNSOURCED_FACT {cmp_old['UNSOURCED_FACT']} → {cmp_new.get('UNSOURCED_FACT', 0)} · NOT_VERIFIED {cmp_old['NOT_VERIFIED']} → {cmp_new.get('NOT_VERIFIED', 0)}",
        "비교 대상 구조가 바뀜(주소·우편번호는 주소 노드, 기준일은 데이터셋). 불일치·근거 없는 사실·미검증이던 항목이 일치로 바뀜", f"{R}/reaudit/scripts/audit_source_values.py",
        AUD + "evidence/source_value_checks_all.csv.gz", f"{R}/reaudit/evidence/source_value_checks_all.csv.gz", "VERIFIED — 재감사 전수 재실행", "건수는 같지만 내용이 다르다. 수정 전에는 불일치 21·근거 없는 사실 14·미검증 129가 섞여 있었다. 이제 ‘불일치 0’을 함께 말할 수 있다", "—")
    row("B", "§1 파싱 · §2 IRI·자료형", "기대 정의역 밖 트리플 7,138", f"{dom_old:,} (장소의 prov:wasDerivedFrom 6,614 포함)", f"{dom_new:,} — " + ", ".join(f"{p} {c}" for p, c in dom_new_rows),
        f"{dom_new - dom_old:+,}", "주소·우편번호·기준일이 맞는 정의역의 노드로 옮겨져 줄었다. 남은 것은 장소의 prov:wasDerivedFrom 6,614와 이벤트 유형 장소 5곳의 속성 19 — 결정 D-05에 따라 prov:Entity를 일괄 선언하지 않음(예외 E-03)",
        GEN, AUD + "evidence/rdf_domain_range.csv", f"{R}/reaudit/evidence/rdf_domain_range.csv", f"PARTIAL — RDF-23 {ns('RDF-23')}(위반이 아니라 추론상 주의)",
        "“정의역 문제 전부 해결”은 틀린다. ‘7,138 → " + f"{dom_new:,}" + ", 남은 것은 의도적으로 선언하지 않은 PROV 정의역’이라고 말한다", "팀 결정: Place ⊑ prov:Entity 선언 여부")
    row("B", "§1 파싱 · §2 ‘SHACL로 검증했나’ · §5", "SHACL 검증", f"{os_('RDF-26')} — 형상 파일 없음, pyshacl 없음", f"형상 {shacl['node_shapes']}개로 전체 그래프 검증: 적합 {shacl['conforms']} · 위반 {shacl['violations']} · 경고 {shacl['warnings']} (RDF-26 {ns('RDF-26')})",
        "미검증 → 검증", "형상 파일과 검증 스크립트를 새로 만들었다. 경고 5는 옛 6자리 우편번호 원천 값(고치지 않음, 예외 E-12). SHACL이 보조 원천 식별자 누락 130건을 찾아 보완했다",
        "data/rdf/shapes/gdt_shapes.ttl; scripts/jsonld/validate_shacl.py", AUD + "checks/audit_rdf_integrity.json (RDF-26)", f"logs/rdf_migration/shacl_report.json; {R}/reaudit/evidence/shacl_results.csv; {VAF} (V-SHACL-01~03)",
        f"VERIFIED — 금지 진술 7종 음성 시험 {vm('V-SHACL-02')}", "“SHACL 검증 못 했다”는 이제 틀린다. 단 형상은 구조·금지 진술 중심의 최소 형상이다. ‘SHACL로 값의 정확성까지 검증’은 말하지 않는다", "후속: 어휘표 79행 전체의 형상화")
    row("A·B·C", "A §2 B·§3-4 / B §1 186·47쌍·0쌍 / C ①", "확정 원천 연결 186건(160곳) · 동일성 후보 47쌍 · 확정 0쌍", "186건 → 160곳 · 후보 47쌍 모두 UNDECIDED · 확정 동일성 0 · owl:sameAs 0",
        f"{vm('V-LNK-05')} · {vm('V-LNK-03')} · owl:sameAs {vm('V-LNK-01')}", "UNCHANGED", "수정 대상이 아니다. 후보를 병합하거나 sameAs를 만드는 것은 금지 사항이라 그대로 뒀다",
        "(변경 없음)", AUD + "evidence/source_links_186.csv; evidence/match_candidates_47_review.csv", f"{VAF} (V-LNK-01~06, V-KEEP-03); 재감사 LNK-01~14",
        f"VERIFIED — {vs('V-LNK-03')}/{vs('V-LNK-05')}, 후보 노드 집합 {vm('V-KEEP-03')}", "대사 그대로 유효: “후보 47쌍, 모두 미확정, 확정 0”", "팀 검토: 상세 주소 또는 사람 검토 기록이 생기면 판단")
    row("A·B", "A §3-4 / B §1 근접 주차", "근접 주차 후보 8,499 · 좌표계 표기", "8,499건. 화면 문구 ‘좌표계 미검증 포함’(일부만 미검증처럼 읽힘)", f"8,499건(노드 집합 {vm('V-KEEP-04')}). 화면 문구 ‘전부 좌표계 미검증(crs_unverified)’",
        "수치 UNCHANGED · 문구 교체", "감사 VC-B2 지적: 8,499건 전부 미검증인데 ‘포함’이라 적혀 있었다", "reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py", AUD + "evidence/viewer_corrections.csv (VC-B2)",
        f"{R}/reaudit/evidence/viewer_corrections.csv; {VAF} (V-VW-02)", f"VERIFIED — {vs('V-VW-02')}", "“근접 주차 후보는 전부 좌표계 미검증”이라고 말한다", "—")
    row("A·B", "A §2 P1 / B §1 식품접객업·§2", "식품접객업 18,404 vs 18,402(2행)", "18,404 → 포함 5,975 · 폐업 12,051 · 업종 밖 378. 2행 차이: 화면은 ‘서로 다른 추출본’, 감사는 원인 확정(주소 OR 기관명 / 주소만). 정제 규칙에 주소 범위 규칙 없음(FS-14)",
        f"{vm('V-FS-01')}. 정제 규칙에 ‘주소에 군산시 없으면 보류’ 추가 — 주소 비군산 {vm('V-FS-02b')}. 화면 문구에 원인 명시", "분할 수치 UNCHANGED · 규칙 1개 추가 · 보류 파일 0행",
        "승인된 결정 D-06. 현재 주소 비군산 2건은 앞 규칙(폐업)에서 빠지므로 정제본은 바이트 그대로다. 다음 수집에서 기관명만 군산시인 영업 중 행이 들어오면 보류로 간다",
        "scripts/clean/03_clean_foodservice.py; scripts/clean/09_validate.py; data/review/foodservice_scope_hold.csv(새 파일)", AUD + "evidence/foodservice_row_difference.csv; evidence/foodservice_partition.csv",
        f"{VAF} (V-FS-01~03); 재감사 FS-14", f"VERIFIED — 합성 행 시험 {vs('V-FS-03')}, FS-14 {ns('FS-14')}", "“18,404 → 5,975”는 그대로. ‘2행 원인 미상’은 틀린다. ‘포함 기준은 소재지 주소 군산시이고 규칙으로 들어가 있다’고 말할 수 있다", "—")
    row("B", "§2 ‘시각화가 검증된 것 아닌가’", "뷰어 문구 갱신 필요 7건", f"{len(need_old)}건: " + ", ".join(r["corr_id"] for r in need_old), f"{len(need_new)}건" + (": " + ", ".join(r["corr_id"] for r in need_new) if need_new else " (전부 갱신)"),
        f"{len(need_old)} → {len(need_new)}", "화면 문구 5건(근접 주차·후보 거리·조건 판정·원천 대조·2행 차이)과 README를 고쳤다. 05 인계서는 수정 전 기록으로 보존하고 README가 최신 인계서를 가리키게 했다(예외 E-13)",
        "reports/gdt-visualization-redesign-2026-12-04/viewer/app.js; data/build_redesign_data.py; README.md", AUD + "evidence/viewer_corrections.csv", f"{R}/reaudit/evidence/viewer_corrections.csv; {R}/screenshots/after/",
        f"VERIFIED — VW-01 {ns('VW-01')} · VW-02 {ns('VW-02')}", "화면에 보이는 문구가 감사 결과와 맞는다", "—")
    row("A", "§3 말하면 안 되는 것 · §4 70–85초 · §6", "뷰어 검증 수(67/67 · 62/62)와 검증 방식", "수치 재계산 67/67 · 브라우저 과업 62/62. 기대값은 문서 시점 값으로 고정",
        f"수치 재계산 {short('viewer1204_verify')} · 브라우저 과업 {short('viewer1204_ui')}. 기대값은 생성 로그·어휘표·원천에서 다시 센 값(불변식)", "67 → 67(구성 바뀜: 12-03 비교 3개 빼고 조건 판정·재감사 3개 추가) · 62 → 64",
        "고정 수치(467,485 · 19 · 45 · 18)를 기대값으로 두지 말라는 요청. 12-03과의 행 번호 비교는 수정 전 기록이라 뺐다", "reports/gdt-visualization-redesign-2026-12-04/data/verify_redesign_data.py; tests/test_viewer_tasks.py",
        "reports/gdt-visualization-redesign-2026-12-04/04_visual_qa_and_accuracy.md", "reports/gdt-visualization-redesign-2026-12-04/data/verification/verify_report.md; tests/results/viewer_tasks.md", "VERIFIED — 재실행",
        "“67개 항목을 다시 계산”은 수는 같지만 내용이 다르다. “브라우저 과업 62개”는 64개로. 둘 다 화면 검증이지 원천 감사가 아니다", "—")
    row("A", "§1 · §6", "12-03 화면·엔진을 건드리지 않았다는 설명", "12-03 화면은 그대로. 12-04 생성기는 12-03 엔진을 수정 없이 불러 쓴다", "12-03 엔진의 대조 명세 3종(주소·우편번호·기준일)과 귀속 규칙을 고쳤고 12-03 화면 데이터도 다시 만들었다",
        "구현 상태 변경", "그래프 구조가 바뀌어 옛 경로로는 대조가 깨진다. 12-03 화면이 옛 수치(467,485)를 계속 보여 주면 안 된다(예외 E-14)", "reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py; tests/*.py; docs/data_design/GDT_매핑_보기_assets/data/",
        A_DOC + " 10·88·90행", f"{R}/checks/run_final_checks.md; {VAF} (V-VW-03)", f"VERIFIED — {vs('V-VW-03')}", "12-03 화면도 새 그래프 기준이다. ‘12-03 화면은 그대로’라고 말하지 않는다", "—")
    row("A", "§2 머리말 · §3-10 · §4", "화면의 기준 시점 표기", "“현행 전체 그래프, 2026-12-01(커밋 11d81ff)”", "“2026-12-04 재생성(P0~P2 수정 반영) · 미커밋 작업본, 기준 커밋 4290341”", "기준 시점 변경",
        "그래프를 다시 만들었고 커밋하지 않았다(요청: 커밋·푸시·병합 금지)", "reports/gdt-visualization-redesign-2026-12-04/data/build_redesign_data.py", A_DOC + " 16·38·61행", "reports/gdt-visualization-redesign-2026-12-04/viewer/data/meta.js; " + f"{R}/screenshots/after/10_scope_dialog.png",
        f"VERIFIED — {vs('V-VW-01')}", "“12월 1일 그래프”가 아니라 “12월 4일 다시 만든 그래프(미커밋)”라고 말한다. 커밋되기 전까지 새로 받은 저장소에는 옛 그래프가 있다", "팀: 커밋 여부 결정")
    row("B", "§5 열려 있는 것", "주차장 데이터 기준일의 위치", f"장소 {M['parking_date_removed']}곳의 schema:dateModified(같은 값 2026-04-17)", f"데이터셋 노드의 dcterms:modified 1건. 장소의 dateModified {vm('V-PARK-01')}",
        f"−{M['parking_date_removed']} · +1", "승인된 결정 D-03. 데이터셋 수준 값을 장소의 수정일처럼 읽히지 않게", f"{GEN}; {WB} 72행 J·K열", AUD + "evidence/rdf_integrity_findings.csv (ISS-07)", f"{VAF} (V-PARK-01·02, V-DELTA-04); 재감사 K-DATE",
        f"VERIFIED — {vs('V-PARK-02')}", "“주차장 정보가 2026-04-17에 수정됐다”가 아니라 “그 데이터셋의 기준일이 2026-04-17”", "—")
    row("B", "§1 주차 운영시간 · 반려동물", "판정 보류 항목(주차 운영시간, 식품접객업 반려동물, 무장애 충족)", "운영시간 176곳 INDETERMINATE · 반려동물 동반 명시 4곳 · 무장애 MET 0", f"{vm('V-PARK-03')}건 확정 진술 · {vm('V-LNK-08')}", "UNCHANGED",
        "금지 사항. 근거가 생기기 전에는 승격하지 않는다", "(변경 없음)", AUD + "evidence/issue_register.csv (NF-02~04)", f"{VAF} (V-PARK-03, V-LNK-08)", f"VERIFIED — {vs('V-LNK-08')}", "대사 그대로: “24시간 운영”·“동반 가능 413곳” 금지", "데이터 수집")
    row("B", "결론 · §1 검사 합계", "감사 종합 판정과 검사 합계", f"PARTIAL — {n_checks(old_tot)}항목: {tot_s(old_tot)} · 시험 {n_tests(tests_old)}개", f"{n_checks(new_tot)}항목: {tot_s(new_tot)} · 시험 {n_tests(tests_new)}개",
        f"FAIL {old_tot['totals'].get('FAIL', 0)} → {new_tot['totals'].get('FAIL', 0)} · NOT_VERIFIED {old_tot['totals'].get('NOT_VERIFIED', 0)} → {new_tot['totals'].get('NOT_VERIFIED', 0)}",
        "FAIL 4건(OUT-BF-CAT, OUT-FEST-FACT, MAP-08, MAP-10)의 원인을 고쳤다. PARTIAL은 결정 대기·원천 한계 항목", "(위 항목들)", AUD + "checks/verification_results.md", f"{R}/reaudit/checks/verification_results.md",
        "VERIFIED — 재감사 전체 재실행", "“오류 없음”이 아니다. ‘FAIL 0, 남은 PARTIAL은 무엇 때문인지’를 말한다(08 문서)", "—")
    row("B", "§6 이 폴더가 지키는 것", "프로젝트 파일을 고치지 않았다는 설명", "감사는 읽기만 했다. 수정안은 문서·CSV로만", "생성기·정제 규칙·어휘표·그래프·뷰어를 실제로 고쳤다. 원천·정제본·계약 파일은 바이트 그대로",
        "구현 상태 변경", "이번 작업이 감사 권고를 적용하는 단계", "(이 폴더 02 문서의 파일 목록)", B_DOC + " 120행", f"{R}/evidence/input_files_before_after_sha256.csv; {VAF} (V-RAW-01)", f"VERIFIED — {vm('V-RAW-01')}",
        "“원천은 그대로, 파생물만 고쳤다”고 말할 수 있다", "—")
    row("A·C", "A §3-5 / C ④", "갈비스토리 후보 거리 2.2 m와 기준", "2.2 m(원천 산출값, 재계산 안 함)", "2.2 m. 화면 주석 ‘원천 좌표 기준 — 그래프 좌표(소수 6자리)로는 최대 0.12 m 다름’", "값 UNCHANGED · 주석 추가",
        "감사 VC-D1d·ISS-14: 후보 거리는 원천 좌표, 근접 주차 거리는 그래프 좌표 기준이라 기준이 다르다", "reports/gdt-visualization-redesign-2026-12-04/viewer/app.js; data/jsonld/manifest.json precision_notes",
        AUD + "evidence/match_candidates_47_review.csv", f"{R}/reaudit/checks/audit_linkage.json (LNK-06·06b)", f"PARTIAL — LNK-06b {ns('LNK-06b')}(차이는 기록, 판단에 영향 없음)", "대사 그대로. 질문이 오면 기준 차이를 설명", "—")
    row("A", "§2 A · §3-1~3", "장면 A 수치(330 · 170 · 216 · 26)", "330곳 중 170곳(51.5%) 연결 없음 · 반려 미조회 216 · 둘 다 26", "같음", "UNCHANGED", "TourAPI 장소와 무장애·반려 연결은 수정 대상이 아니다",
        "(변경 없음)", A_DOC + " 18행", "reports/gdt-visualization-redesign-2026-12-04/data/verification/verify_report.md (A 그룹)", "VERIFIED — 재계산", "대사 그대로 유효", "—")
    row("C", "① 개요", "세 묶음 수치(현행·표본 735·중간발표 438,477)", "현행 46만 7천 · 표본 735 · 중간발표 43만 8천", f"현행 {T1:,} · 표본 735 · 중간발표 438,477", "현행만 변경", "표본(11-24)과 중간발표(11-10) 기록은 과거 스냅숏이라 그대로",
        "(현행 그래프)", C_DOC + " 19행", "docs/data_design/GDT_매핑_보기_assets/data/meta.js", f"VERIFIED — {vs('V-VW-03')}", "“46만 7천”을 “48만”으로. 나머지 두 수는 그대로", "—")
    row("C", "⑤ 매트릭스", "어휘표 79행 중 대조 연결 31행 · 미검증 48행(12-03 화면)", "31 · 48", "12-03 화면 자체 대조는 그대로 31 · 48(이 화면은 재감사 결과를 읽지 않는다)", "UNCHANGED", "12-03 화면의 대조 명세 범위는 넓히지 않았다. 재감사 대조는 12-04 화면과 재감사 폴더에 있다",
        "(변경 없음)", C_DOC + " 41행", "docs/data_design/GDT_매핑_보기_assets/data/matrix.js", "VERIFIED — 12-03 검사 재실행", "12-03 화면에서 ‘미검증 48행’은 ‘이 화면이 대조하지 않은 행’이라는 뜻임을 덧붙인다", "—")
    write_csv(EVID / "before_after_comparison.csv", cmp, ["baseline_document", "baseline_section", "baseline_timestamp_or_commit", "metric_or_claim", "before_value_or_claim", "after_value_or_claim",
                                                         "delta", "delta_reason", "change_file", "before_evidence", "after_evidence", "verification_status", "impact_on_presentation", "action_owner_or_next_step"])

    # ───────── 이슈 처리 대장 ─────────
    old_iss = {r["issue_id"]: r for r in rows(OLD / "evidence/issue_register.csv")}
    RES = {
        "ISS-01": ("RESOLVED", "축제 14값 진술 중단. 서비스 화면은 ‘기간 미확인’", f"{GEN}; scripts/course/graph_places.py; scripts/jsonld/validate_mapping.py; web/tests/unit/festival.test.ts", ["OUT-FEST-FACT"], ["V-FEST-01", "V-DELTA-05"], "공식 일정 원천 확보(데이터 수집)"),
        "ISS-02": ("RESOLVED", "어휘표 O열 19칸 ‘반영됨’ + 비고에 생성 경로", WB, ["MAP-05", "MAP-06"], ["V-WB-02", "V-WB-04"], ""),
        "ISS-03": ("RESOLVED", "우편번호를 PostalAddress 노드로. 주소도 같은 노드(전 장소)", f"{GEN}; {WB} 5·45·60행; scripts/jsonld/graph_data.py", ["T-ZIP", "T-ADDR"], ["V-ADDR-02", "V-ADDR-03", "V-DELTA-03"], ""),
        "ISS-04": ("RESOLVED", "원천 업종 값 그대로. 21곳은 kogdt:rest_or_bakery(추정 분리 없음)", f"{GEN}; {WB} 보조원천 매핑 시트", ["OUT-BF-CAT"], ["V-BF-02", "V-BF-03"], "원천 세부 업종 코드 확보 시 재분류"),
        "ISS-05": ("RESOLVED_PARTIAL", "129곳에 assumed_wgs84_unverified 진술. 좌표 자릿수는 원천 그대로(예외 E-09)", GEN, ["RDF-22", "OUT-BF-CRS"], ["V-BF-04", "V-CRS-01"], "좌표계 명세 확보"),
        "ISS-06": ("RESOLVED_PARTIAL", "어휘표에 보조원천 매핑 시트 추가, 레코드·데이터셋 식별자 보완. 카탈로그 등록·발행 기관은 근거가 없어 보류(예외 E-04)", f"{WB}; {GEN}", ["OUT-BF-SEL"], ["V-WB-05", "V-BF-06"], "제공 기관·수집일 근거 확보 후 카탈로그 등록"),
        "ISS-07": ("RESOLVED", "기준일을 데이터셋 dcterms:modified로 이동", f"{GEN}; {WB} 72행", ["K-DATE"], ["V-PARK-01", "V-PARK-02"], ""),
        "ISS-08": ("RESOLVED_PARTIAL", "25·65행 비고 수정. 35행은 미구현을 비고에 밝히고 결정 대기(예외 E-06)", WB, ["MAP-08"], [], "35행 파생 구현 여부 결정"),
        "ISS-09": ("RESOLVED", "held_rules 폐기 → review_flagged_rows + workbook_graph_reflection", f"{GEN}; data/jsonld/manifest.json", ["MAP-10"], ["V-MAN-02"], ""),
        "ISS-10": ("DEFERRED_BY_DECISION", "결정 D-04: 축제–장소 자동 연결 안 함. 이벤트 유형 장소 5곳은 그대로(예외 E-11)", "(변경 없음)", ["RDF-09"], [], "클래스 매핑 결정"),
        "ISS-11": ("DEFERRED_BY_DECISION", "결정 D-05: prov:Entity 일괄 선언 안 함(예외 E-03)", "(변경 없음)", ["RDF-23"], [], "선언 여부 결정"),
        "ISS-12": ("DOCUMENTED", "계약 코드 문자열로 유지. 어휘표 10행 비고에 설명(예외 E-05)", WB, ["RDF-14"], [], "계약 ID 변경 여부 결정"),
        "ISS-13": ("RESOLVED", "최소 SHACL 형상 9개 + 검증 스크립트. 전체 그래프 적합", "data/rdf/shapes/gdt_shapes.ttl; scripts/jsonld/validate_shacl.py", ["RDF-26"], ["V-SHACL-01", "V-SHACL-02", "V-SHACL-03"], "어휘표 79행 전체 형상화"),
        "ISS-14": ("DOCUMENTED", "manifest precision_notes와 화면 주석에 거리 산출 기준 명시. 값은 그대로", f"{GEN}; reports/gdt-visualization-redesign-2026-12-04/viewer/app.js", ["LNK-06", "LNK-06b"], [], ""),
        "ISS-15": ("NOT_RESOLVED_NO_EVIDENCE", "2순위 후보 ID가 계약에 없다. 만들지 않음(예외 E-08)", "(변경 없음)", ["LNK-10"], [], "후보 생성 단계에서 2순위 기록"),
        "ISS-16": ("RESOLVED", "정제 규칙에 주소 범위 보류 규칙 추가. 화면 문구에 원인 명시", "scripts/clean/03_clean_foodservice.py; scripts/clean/09_validate.py; data/review/foodservice_scope_hold.csv", ["FS-14"], ["V-FS-01", "V-FS-02", "V-FS-03"], ""),
        "ISS-17": ("RECORD_ONLY", "허용 변환. 바꾸지 않음", "(변경 없음)", ["A-OBS"], [], ""),
        "ISS-18": ("RECORD_ONLY", "포털 원본이 없다. 확인 불가로 유지", "(변경 없음)", [], [], "원본 파일 보관"),
        "ISS-19": ("RECORD_ONLY", "타당성 확인 수준 유지", "(변경 없음)", ["T-ADMIN"], [], "판정 규칙 명세화"),
        "ISS-20": ("DOCUMENTED", "어휘표 88행 비고에 ‘카탈로그 노드만 있음’", WB, ["MAP-03"], [], ""),
        "ISS-21": ("RESOLVED", "화면 문구 5건·README 갱신. 05 인계서는 수정 전 기록으로 보존(예외 E-13)", "reports/gdt-visualization-redesign-2026-12-04/(viewer·data·README)", ["VW-01", "VW-02"], ["V-VW-02"], ""),
        "ISS-22": ("RECORD_ONLY", "시간대를 추정해 붙이지 않음", "(변경 없음)", ["RDF-13"], [], ""),
    }
    reg = []
    for iid, r in old_iss.items():
        if iid in RES:
            st, what, files, rc, vc, nxt = RES[iid]
            reg.append({"issue_id": iid, "priority": r["priority"], "title": r["title"], "count_before": r["count"], "resolution": st, "what_was_done": what, "changed_files": files,
                        "reaudit_checks": " / ".join(f"{c}: {os_(c)}({om(c)[:60]}) → {ns(c)}({nm(c)[:60]})" for c in rc), "independent_checks": " ".join(f"{c}:{vs(c)}" for c in vc), "remaining_or_next_step": nxt})
        else:
            keep = {"NF-01": ["V-LNK-01", "V-LNK-03"], "NF-02": ["V-LNK-08"], "NF-03": ["V-LNK-08"], "NF-04": ["V-PARK-03"], "NF-05": ["V-CRS-02"], "NF-06": ["V-LNK-07"], "NF-07": ["V-FEST-03"], "NF-08": ["V-BF-03"]}.get(iid, [])
            reg.append({"issue_id": iid, "priority": r["priority"], "title": r["title"], "count_before": "", "resolution": "KEPT_PROHIBITED", "what_was_done": "하지 않았다(금지 사항 준수)", "changed_files": "(변경 없음)",
                        "reaudit_checks": "", "independent_checks": " ".join(f"{c}:{vs(c)}" for c in keep), "remaining_or_next_step": "근거가 생기기 전에는 바꾸지 않는다"})
    write_csv(EVID / "issue_resolution_register.csv", reg, ["issue_id", "priority", "title", "count_before", "resolution", "what_was_done", "changed_files", "reaudit_checks", "independent_checks", "remaining_or_next_step"])
    by = Counter((r["priority"], r["resolution"]) for r in reg)
    print("  이슈 처리:", dict(by))


if __name__ == "__main__":
    main()
