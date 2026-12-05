"""Independent, source-based checks for the workbook RDF projection."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD, SKOS, OWL

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.contract import contract_data as CD
from scripts.jsonld import jdt_jsonld as J


def validate_graph(g, d, cfg, classes):
    # Festival/course concepts (workbook grade NOT_PLACE). Read through the importable module, not __main__,
    # so the list is the same whether the generator or this validator is the entry point.
    import scripts.jsonld.mapping_graph as MG
    MG.workbook_rules(cfg)
    SEPARATED = dict(MG.SEPARATED)
    if not SEPARATED:
        raise ValueError("Workbook lists no NOT_PLACE class: the event/trip separation rule cannot be checked")
    kg, sc = Namespace(cfg["vocabulary"]), Namespace(cfg["schema"])
    dc = Namespace("http://purl.org/dc/terms/")
    errors = []
    counts = Counter()

    def need(ok, message):
        if not ok:
            errors.append(message)

    for src, info in __import__('scripts.contract.jdt_contract', fromlist=['SOURCES']).SOURCES.items():
        rows = CD.read_rows(ROOT / "data/clean" / info["clean"])
        for r in rows:
            sid = r["content_id"]
            sr = URIRef(cfg["base"] + "source/" + src + "/" + sid)
            need((sr, RDF.type, kg.SourceRecord) in g, f"missing SourceRecord {src}:{sid}")
            need((sr, kg.sourceId, Literal(sid)) in g, f"sourceId changed {src}:{sid}")
            if src not in ("tourapi", "foodservice", "parking"):
                continue
            p = URIRef(cfg["base"] + "place/" + src + "/" + sid)
            counts[src] += 1
            need((p, RDF.type, kg.Place) in g, f"missing Place {src}:{sid}")
            need((p, kg.hasSourceRecord, sr) in g, f"source link missing {src}:{sid}")
            need((p, sc.name, Literal(r["name"], lang="ko")) in g, f"name mismatch {src}:{sid}")
            addresses = list(g.objects(p, sc.address))
            need(len(addresses) == bool(r["addr"]), f"address cardinality {src}:{sid}")
            for a in addresses:
                # schema:address is a schema:PostalAddress node holding the undivided source string.
                need(isinstance(a, URIRef) and (a, RDF.type, sc.PostalAddress) in g and
                     (a, sc.name, Literal(r["addr"], lang="ko")) in g, f"address mismatch {src}:{sid}")
            need(not any(g.objects(p, sc.postalCode)), f"postal code stated on the place itself {src}:{sid}")
            code = r["k5_skos_concept_id"].split(":", 1)[1]
            expected_class = sc.Place if code in SEPARATED else sc[classes[code].split(":", 1)[1]]
            need(not SEPARATED or code not in SEPARATED or (p, RDF.type, sc[classes[code].split(":", 1)[1]]) not in g,
                 f"non-place class asserted on a place node {src}:{sid}")
            need((p, RDF.type, expected_class) in g, f"schema class missing {src}:{sid}")
            concept = URIRef(cfg["vocabulary"] + r["k5_skos_concept_id"].split(":", 1)[1])
            need((p, kg.category, concept) in g and (concept, RDF.type, SKOS.Concept) in g, f"category mismatch {src}:{sid}")
            for col, pred in (("lat", sc.latitude), ("lng", sc.longitude)):
                vals = list(g.objects(p, pred))
                need(len(vals) == bool(r[col]), f"coordinate cardinality {src}:{sid}:{col}")
                if r[col]:
                    need(len(vals) == 1 and str(vals[0]) == r[col] and vals[0].datatype == XSD.decimal,
                         f"coordinate datatype/value {src}:{sid}:{col}")
            if src == "foodservice":
                dates = list(g.objects(sr, kg.licenseDate))
                date = r.get("k4_license_date_iso", "")
                need(len(dates) == bool(date), f"licenseDate cardinality {sid}")
                if date:
                    need((sr, kg.licenseDate, Literal(date, datatype=XSD.date)) in g, f"licenseDate mismatch {sid}")
                ids = list(g.objects(sr, sc.identifier))
                need(len(ids) == bool(r.get("license_no")), f"license identifier cardinality {sid}")
                for ident in ids:
                    need((ident, RDF.type, sc.PropertyValue) in g and
                         (ident, sc.propertyID, Literal("LCNS_NO")) in g and
                         (ident, sc.value, Literal(r["license_no"])) in g, f"license identifier mismatch {sid}")
            if src == "parking":
                if r.get("fee_type") in ("무료", "유료"):
                    need((p, sc.isAccessibleForFree, Literal(r["fee_type"] == "무료")) in g, f"parking fee mismatch {sid}")
                if r.get("capacity", "").isdigit():
                    props = list(g.objects(p, sc.additionalProperty))
                    need(any((x, sc.value, Literal(r["capacity"], datatype=XSD.nonNegativeInteger)) in g for x in props),
                         f"parking capacity mismatch {sid}")
    expected = {cfg["base"] + "place/" + p["anchor_source_record_key"].replace(":", "/", 1) for p in d["places"]}
    actual = {str(p) for p in g.subjects(RDF.type, kg.Place) if "/place/barrierfree/" not in str(p)}
    need(actual == expected, f"core place set mismatch {len(actual)} / {len(expected)}")
    need(not any(g.triples((None, OWL.sameAs, None))), "unreviewed identity was asserted")
    for s in g.subjects(sc.postalCode, None):
        need((s, RDF.type, sc.PostalAddress) in g, f"postal code outside a PostalAddress node {s}")
    for p in g.subjects(RDF.type, kg.Place):
        if any(g.objects(p, sc.latitude)):
            need(any(g.objects(p, kg.crsStatus)), f"coordinates without a CRS status {p}")
        need(not any(g.objects(p, sc.dateModified)), f"dataset reference date stated as a place edit date {p}")
    for event in g.subjects(RDF.type, sc.Event):
        if str(event).startswith(cfg["base"] + "event/"):
            for pred in (sc.startDate, sc.endDate, sc.description, sc.disambiguatingDescription, sc.duration, sc.organizer):
                need(not any(g.objects(event, pred)), f"festival fact without an official source {event} {pred}")
    # 2026-12-05: a festival or travel-course record is two entities, the place and the event/trip.
    DCT = Namespace("http://purl.org/dc/terms/")
    PROV = Namespace("http://www.w3.org/ns/prov#")
    need(not [p for p in g.subjects(RDF.type, kg.Place) if (p, RDF.type, sc.Event) in g or (p, RDF.type, sc.TouristTrip) in g],
         "a place node is also typed as an event or a trip")
    for cls, pred, code in ((sc.Event, sc.location, "event"), (sc.TouristTrip, DCT.spatial, "travel_course")):
        entities = set(g.subjects(RDF.type, cls))
        linked = set()
        for e in entities:
            targets = list(g.objects(e, pred))
            need(len(targets) == 1, f"{e} must refer to exactly one place")
            for t in targets:
                need((t, RDF.type, kg.Place) in g and (t, RDF.type, sc.Place) in g, f"{e} refers to something that is not a place: {t}")
                need(set(g.objects(e, PROV.wasDerivedFrom)) == set(g.objects(t, kg.anchorSourceRecord)),
                     f"{e} and its place {t} do not come from the same source record")
                linked.add(t)
        need(linked == set(g.subjects(kg.category, kg[code])), f"{code} records and {cls} entities are not one-to-one")
        need(len(linked) == len(entities), f"two {cls} entities share one place")
    for trip in g.subjects(RDF.type, sc.TouristTrip):
        for pred in (sc.itinerary, sc.arrivalTime, sc.departureTime, sc.subTrip, sc.partOfTrip, sc.tripOrigin, sc.description):
            need(not any(g.objects(trip, pred)), f"trip fact without an official source {trip} {pred}")
    if (kg.Place, RDFS.subClassOf, sc.Place) in g:
        need(not [p for p in g.subjects(RDF.type, kg.Place) if not any(str(t).startswith(str(sc)) for t in g.objects(p, RDF.type))],
             "a place has no schema.org type")
    for event in g.subjects(RDF.type, sc.Event):
        for location in g.objects(event, sc.location):
            if isinstance(location, URIRef):
                need((location, RDF.type, sc.Place) in g or (location, RDF.type, sc.PostalAddress) in g,
                     "Event location must be a physical location or text, not another Event")
    from scripts.jsonld.mapping_graph import ENUM_TERMS, workbook_rules
    declared = {cfg["vocabulary"] + row[0].split(":", 1)[1] for row in workbook_rules(cfg)[1]}
    unexpected = sorted({str(p) for p in g.predicates() if str(p).startswith(cfg["vocabulary"]) and str(p) not in declared})
    need(not unexpected, f"project predicates not defined by workbook: {unexpected}")
    for term in ENUM_TERMS:
        for s, o in g.subject_objects(kg[term]):
            need(isinstance(o, URIRef) and (o, RDF.type, SKOS.Concept) in g, f"enum is not a SKOS IRI {term} {s}")
    for s, p, o in g:
        need(not any(isinstance(t, URIRef) and str(t).startswith("urn:jdt:") for t in (s, p, o)), "legacy namespace leaked")
        if isinstance(o, Literal):
            need(not getattr(o, "ill_typed", False), f"ill-typed literal {p}")
    # Workbook row 31: a pet amenity feature exists exactly for the PET_ACCOMPANY judgements that are MET.
    prov = Namespace("http://www.w3.org/ns/prov#")
    concept = cfg["base"] + "concept/"
    met = {c for c in g.subjects(kg.conditionType, URIRef(concept + "conditionType/PET_ACCOMPANY"))
           if (c, kg.conditionStatus, URIRef(concept + "conditionStatus/MET")) in g}
    pet_features = {f for f in g.subjects(RDF.type, sc.LocationFeatureSpecification)
                    if str(f).endswith("/feature/pet-accompany")}
    need({o for f in pet_features for o in g.objects(f, prov.wasDerivedFrom)} == met and len(pet_features) == len(met),
         "pet amenity features do not match the MET PET_ACCOMPANY judgements one to one")
    for f in pet_features:
        place = URIRef(str(f).rsplit("/feature/", 1)[0])
        cond = next(g.objects(f, prov.wasDerivedFrom), None)
        need((place, sc.amenityFeature, f) in g and (place, kg.hasCondition, cond) in g,
             f"pet amenity feature is not attached to the judged place {f}")
        need((f, sc.value, Literal(True)) in g, f"pet amenity feature value must be true {f}")
    for c in g.subjects(RDF.type, SKOS.Concept):
        need(next(g.subject_predicates(c), None) is not None or str(c).startswith(cfg["vocabulary"]),
             f"enum concept that nothing refers to {c}")
    # The same raw exclusion policy is independently counted; no snapshot count is hardcoded.
    raw = CD.read_rows(ROOT / "data/raw/foodservice/foodservice_gunsan_raw.csv")
    kept = {r["BSN_LCNS_LEDG_NO"] for r in raw if r["BSN_LCNS_LEDG_NO"].strip() and not r["CLSBIZ_DT"].strip()
            and r["INDUTY_NM"].strip() in {"일반음식점", "휴게음식점", "제과점영업"} and "군산시" in r["LOCP_ADDR"]}
    actual_food = {str(s).rsplit("/", 1)[1] for s in g.subjects(RDF.type, kg.Place) if "/place/foodservice/" in str(s)}
    need(kept == actual_food, "Foodservice closure/industry/PK/address-scope filter mismatch")
    return {"errors": errors, "core_places": dict(counts), "foodservice_input_rows": len(raw),
            "foodservice_selected_rows": len(kept), "foodservice_excluded_rows": len(raw) - len(kept),
            "pet_amenity_features": len(pet_features),
            "name_address_coordinate_id_category_license_checks": "PASS" if not errors else "FAIL"}


def main():
    from scripts.jsonld.mapping_graph import config, workbook_rules, digest
    cfg = config()
    m = json.loads((ROOT / "data/jsonld/manifest.json").read_text(encoding="utf-8"))
    for p in m["inputs"] + m["outputs"]:
        if digest(ROOT / p["path"]) != p["sha256"]:
            raise ValueError("Graph input/output hash mismatch: " + p["path"])
    with J.no_network():
        g = Graph().parse(ROOT / "data/entities.json", format="json-ld")
    result = validate_graph(g, CD.load(), cfg, workbook_rules(cfg)[0])
    if len(g) != m["triples"]:
        result["errors"].append("triple count differs from manifest")
    out = ROOT / "logs/rdf_migration/validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"triples": len(g), **result}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"triples": len(g), **result}, ensure_ascii=False))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
