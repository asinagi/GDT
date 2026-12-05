"""감사 스크립트의 규칙 구현 단위 테스트 + 감사 결론 회귀 테스트(표준 라이브러리 unittest).

실행: py -3.12 -X utf8 reports/gdt-continuous-integrity-fix-2026-12-04/reaudit/scripts/test_audit_rules.py
회귀 테스트는 checks/*.json(감사 스크립트 실행 결과)을 읽는다 — run_all.py 뒤에 돈다.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import _common as C  # noqa: E402
import audit_mapping as M  # noqa: E402
import audit_source_values as S  # noqa: E402


class RuleTests(unittest.TestCase):
    def test_nfc_ws(self):
        self.assertEqual(C.nfc_ws("  a  b\t\nc "), "a b c")
        self.assertEqual(C.nfc_ws("가"), "가")  # 풀어쓴 한글 → NFC
        self.assertEqual(C.nfc_ws(None), "")

    def test_dt14_d8(self):
        self.assertEqual(S.dt14("20260813160615"), "2026-08-13T16:06:15")
        self.assertEqual(S.dt14("2026081316061"), "")
        self.assertEqual(S.d8("19950830"), "1995-08-30")
        self.assertEqual(S.d8("1995-08-30"), "")

    def test_strip_html(self):
        self.assertEqual(S.strip_html("a<br>b <b>c</b>"), "a\nb c")
        self.assertEqual(S.strip_html("  x \r\n\n y "), "x\ny")

    def test_round6_and_coord(self):
        a, b = S.round6("126.7199045")
        self.assertIn(126.719905, (round(a, 6), round(b, 6)))
        # 위경도 뒤바뀜 → 교환 뒤 비교
        s1 = S.coord_s1("126.7", "35.9", "35.9", "126.7")
        self.assertEqual(s1[:2], ("MATCH", "MATCH"))
        self.assertIn("뒤바뀜", s1[2])
        # 국내 범위 밖 → 정제 좌표 비움
        self.assertEqual(S.coord_s1("0", "0", "", "")[:2], ("MATCH", "MATCH"))
        self.assertEqual(S.coord_s1("", "", "35.9", "126.7")[:2], ("MISMATCH", "MISMATCH"))

    def test_haversine(self):
        self.assertAlmostEqual(C.haversine_m(35.0, 126.0, 35.0, 126.0), 0.0)
        # 위도 1도 ≈ 111.195 km (R=6,371,008.8 m)
        self.assertAlmostEqual(C.haversine_m(35.0, 126.0, 36.0, 126.0) / 1000, 111.195, places=2)

    def test_parse_terms(self):
        t, s = M.parse_terms("kogdt:sourceId\n⊑ dcterms:identifier")
        self.assertEqual(t, ["kogdt:sourceId"])
        self.assertEqual(s, [("kogdt:sourceId", "dcterms:identifier")])
        t, s = M.parse_terms("kogdt:AdminArea\n⊑ schema:AdministrativeArea\nkoad:City\nkogdt:LegalDong\n⊑ kogdt:AdminArea")
        self.assertEqual(t, ["kogdt:AdminArea", "koad:City", "kogdt:LegalDong"])
        self.assertEqual(len(s), 2)

    def test_claim_of(self):
        self.assertEqual(M.claim_of("반영됨", "")[0], "Y")
        self.assertEqual(M.claim_of("미반영", "")[0], "N")
        self.assertEqual(M.claim_of("비고 참조", "그래프: 아직 없음\n…")[0], "N")
        self.assertEqual(M.claim_of("비고 참조", "x\n그래프: 현재 그래프에 있음")[0], "Y")
        self.assertEqual(M.claim_of("비고 참조", "다른 말")[0], "UNSTATED")
        self.assertEqual(M.claim_of("—", "")[0], "N")

    def test_curie_expand(self):
        self.assertEqual(C.curie(C.SC + "name"), "schema:name")
        self.assertEqual(C.expand("kogdt:category"), C.VOC + "category")
        self.assertEqual(C.curie(C.BASE + "place/tourapi/1"), "<place/tourapi/1>")

    def test_guard(self):
        with self.assertRaises(ValueError):
            C.guard("C:" + "\\" + "Users" + "\\x")
        self.assertEqual(C.guard("data/raw/x.csv"), "data/raw/x.csv")


def chk(name):
    p = C.CHECKS / f"{name}.json"
    if not p.exists():
        raise unittest.SkipTest(f"{p.name} 없음 — run_all.py를 먼저 실행")
    return {c["id"]: c for c in json.loads(p.read_text(encoding="utf-8"))["checks"]}


class ConclusionRegression(unittest.TestCase):
    """감사 결론이 바뀌면 이 테스트가 먼저 깨진다(데이터가 바뀐 것인지 확인할 신호)."""

    def test_mapping(self):
        c = chk("audit_mapping")
        # 수정 후 불변식: 어휘표 기재와 실제 생성이 어긋난 행 0, manifest 자기 기술 일치, 생성된 행은 모두 원천 대조
        self.assertEqual(c["MAP-05"]["measured"], "0")
        self.assertEqual(c["MAP-04"]["status"], "PASS")
        self.assertEqual(c["MAP-06"]["status"], "PASS")
        self.assertEqual(c["MAP-10"]["status"], "PASS")
        self.assertEqual(c["MAP-11"]["measured"], "0")
        self.assertEqual(c["MAP-12"]["measured"], "0")

    def test_foodservice(self):
        c = chk("audit_foodservice_rows")
        self.assertIn("2008001002180781", c["FS-06"]["measured"])
        self.assertIn("2020001000468284", c["FS-06"]["measured"])
        self.assertEqual(c["FS-07"]["status"], "PASS")
        self.assertEqual(c["FS-10"]["status"], "PASS")
        self.assertEqual(c["FS-14"]["status"], "PASS")

    def test_linkage(self):
        c = chk("audit_linkage")
        for k in ("LNK-01", "LNK-02", "LNK-05", "LNK-08", "LNK-14"):
            self.assertEqual(c[k]["status"], "PASS", k)

    def test_rdf(self):
        c = chk("audit_rdf_integrity")
        for k in ("RDF-03", "RDF-05", "RDF-12", "RDF-15", "RDF-18", "RDF-22", "RDF-26", "RDF-27"):
            self.assertEqual(c[k]["status"], "PASS", k)

    def test_source_values(self):
        c = chk("audit_source_values")
        # 수정 전 감사에서 FAIL이던 두 검사(축제 근거 없는 사실 14값 · 무장애 음식점 분류 21곳)가 수정 후 PASS여야 한다
        for k in ("OUT-FEST-FACT", "OUT-BF-CAT", "OUT-BF-CRS", "T-ZIP", "K-DATE"):
            self.assertEqual(c[k]["status"], "PASS", k)
        bad = [k for k, v in c.items() if v["status"] == "FAIL"]
        self.assertEqual(bad, [], "원천 대조에서 FAIL이 생김")


if __name__ == "__main__":
    unittest.main(verbosity=2)
