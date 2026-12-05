"""감사 전체를 순서대로 다시 돌리고, 검사 결과표(checks/verification_results.md)와 이슈 대장(evidence/issue_register.csv)을 만든다.

실행(저장소 루트): py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/run_all.py
2026-12-04 P0~P2 수정 뒤의 재감사를 2차 점검에서 이어받은 판이다(검사 기준 변경은 ../../04_changes_and_revalidation.md). 수정 전 감사(reports/gdt-jsonld-integrity-audit-2026-12-04)의 스크립트를 복사해 새 그래프 구조와 불변식 기준으로 고쳤다.
이슈 대장은 여기서 만들지 않는다 — 이슈별 처리 결과는 ../evidence/issue_resolution_register.csv 에 있다.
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

ORDER = ["audit_inventory", "audit_rdf_integrity", "audit_source_values", "audit_admin_rederive", "audit_mapping", "audit_foodservice_rows",
         "audit_linkage", "audit_viewer_claims"]
TITLE = {"audit_inventory": "§1 입력 스냅숏 목록·해시", "audit_rdf_integrity": "§5 P1-A RDF 해석·IRI·자료형·참조 무결성",
         "audit_source_values": "§3 P0-B 원천 → 정제 → RDF 값 대조", "audit_admin_rederive": "§3b 행정구역 판정 독립 재도출(2차 점검 추가)", "audit_mapping": "§2 P0-A 매핑어휘표 79행 ↔ 실제 RDF",
         "audit_foodservice_rows": "§4 P0-C 식품접객업 18,404 ↔ 18,402", "audit_linkage": "§6 P1-B 연결 유형·동일성 후보 47쌍",
         "audit_viewer_claims": "§7 P2 12-04 뷰어 수치·문구"}
CMD = "py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/{}.py"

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
    # 결과표
    lines = ["# 검사 결과표 (자동 생성)", "",
             f"- 생성: {time.strftime('%Y-%m-%d %H:%M:%S')} · 전체 {round(time.time() - t0)}초 · 실행: `py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/run_all.py`",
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
    print("합계:", dict(tot))


if __name__ == "__main__":
    main()
