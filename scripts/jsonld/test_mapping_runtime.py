"""Runtime regression checks: graph authority, typed values and unknown states."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.jsonld import graph_data as GD
from scripts.contract import contract_data as CD
from scripts.course import recommender as R


class MappingRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = GD.load()

    def test_jsonld_boolean_lexical_forms(self):
        v = GD.GraphData({"@context": {"@base": "https://unit.invalid/", "kogdt": "https://unit.invalid/def/",
                                      "yes": {"@id": "kogdt:yes", "@type": "http://www.w3.org/2001/XMLSchema#boolean"}},
                          "@graph": [{"@id": "a", "yes": "true"}, {"@id": "b", "yes": "false"}]})
        self.assertIs(v.literal("a", "https://unit.invalid/def/yes"), True)
        self.assertIs(v.literal("b", "https://unit.invalid/def/yes"), False)

    def test_course_runtime_does_not_read_csv(self):
        R.load_places.cache_clear()
        with patch.object(R, "read_csv", side_effect=AssertionError("Runtime CSV read")):
            places, lots = R.load_places()
            festivals = R.export_festivals()
        self.assertTrue(places)
        self.assertTrue(lots)
        self.assertTrue(festivals["festivals"])
        self.assertTrue(any(p.source == "Foodservice" for p in places))

    def test_graph_controls_the_existing_ui_dto(self):
        # A modified in-memory graph must change the DTO even while the CSV has its old value.
        original = next(s for s in self.graph.subjects(self.graph.kg + "Place") if "/place/foodservice/" in s)
        v = copy.copy(self.graph)
        v.nodes = dict(self.graph.nodes)
        v.nodes[original] = dict(self.graph.nodes[original])
        v.nodes[original][GD.SC + "name"] = [{"@value": "RDF 원본 변경 확인"}]
        with patch.object(GD, "load", return_value=v):
            projected = GD.contract_view(CD.load())
        p = next(p for p in projected["places"] if p["place_iri"] == original)
        self.assertEqual(p["name"], "RDF 원본 변경 확인")
        self.assertEqual(p["routable"], "Y")

    def test_unknown_pet_observation_is_not_true(self):
        places, _ = R.load_places()
        for p in places:
            if p.source != "Foodservice":
                continue
            self.assertIsNot(p.pet, True)

    def test_license_propertyvalue_preserves_source_string(self):
        v = self.graph
        sr = v.base + "source/foodservice/2010001002181158"
        ident = v.ref(sr, GD.SC + "identifier")
        self.assertEqual(v.literal(ident, GD.SC + "propertyID"), "LCNS_NO")
        self.assertEqual(v.literal(ident, GD.SC + "value"), "20100484037")
        self.assertEqual(v.literal(sr, v.kg + "licenseDate"), "2010-01-26")


if __name__ == "__main__":
    unittest.main()
