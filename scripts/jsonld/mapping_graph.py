"""Versioned workbook -> RDF graph -> canonical JSON-LD/Turtle.

The old contract node builder is reused only as an input adapter. Runtime facts
come from data/entities.json; urn:jdt is never emitted by this writer.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, RDFS, XSD, SKOS, OWL
import openpyxl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.contract import contract_data as CD, jdt_contract as C
from scripts.jsonld import build_jsonld as legacy, jdt_jsonld as J
from scripts.xml import jdt_xml as X

CONFIG_PATH = ROOT / "data/jsonld/namespace_config.json"
MANIFEST = ROOT / "data/jsonld/manifest.json"
ENUM_TERMS = {
    "placeStatus", "crsStatus", "lifecycle", "adminLevel", "conditionType", "conditionStatus",
    "reasonCode", "qualifier", "conflict", "resolutionRule", "relationKind", "matchBasis",
    "confidenceGrade", "identityDecision", "decisionSource", "reviewState", "relationType", "relationStatus",
}
SCHEMA = Namespace("https://schema.org/")
PROV = Namespace("http://www.w3.org/ns/prov#")
DC = Namespace("http://purl.org/dc/terms/")


def read_rows(path):
    return CD.read_rows(Path(path))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def config():
    c = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if not c["base"].startswith("https://") or not c["base"].endswith("/"):
        raise ValueError("BASE must be an absolute HTTPS IRI ending with /")
    return c


SEPARATED = {}  # concept code -> schema class of the separate (non-place) entity; filled by workbook_rules()


def workbook_rules(cfg):
    path = ROOT / cfg["mapping_workbook"]
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    classes = {str(r[0]).split(":", 1)[1]: r[4]
               for r in wb["클래스 매핑"].iter_rows(min_row=3, max_row=14, values_only=True)}
    # Concepts whose schema.org class is not a kind of place (grade NOT_PLACE: schema:Event, schema:TouristTrip).
    # Such a record is emitted as two entities: the located place and the event/trip itself.
    SEPARATED.clear()
    SEPARATED.update({str(r[0]).split(":", 1)[1]: r[4]
                      for r in wb["클래스 매핑"].iter_rows(min_row=3, max_row=14, values_only=True) if r[7] == "NOT_PLACE"})
    for concept, cls in SEPARATED.items():
        if cls not in ("schema:Event", "schema:TouristTrip"):
            raise ValueError(f"No separation rule for NOT_PLACE class {cls} ({concept})")
    definitions = []
    enums = set()
    for row in wb["신규정의(kogdt)"].iter_rows(min_row=2, values_only=True):
        if not isinstance(row[0], str) or not row[0].startswith("kogdt:"):
            continue
        definitions.append(row)
        if row[9] == "VALUE_TO_SKOS":
            enums.add(row[0].split(":", 1)[1])
    if enums != ENUM_TERMS:
        raise ValueError(f"Workbook SKOS conversion rules changed: {enums ^ ENUM_TERMS}")
    mapping = []
    for n, row in enumerate(wb["매핑어휘표"].iter_rows(min_row=2, values_only=True), 2):
        mapping.append({"row": n, "source": row[1], "column": row[2], "vocabulary": row[9],
                        "range": row[12], "rule": row[13], "review": row[16], "graph_reflection": row[14]})
    # Do not silently use a different revision/schema when the workbook is edited.
    required = {("Foodservice", "PRMS_DT"): "kogdt:licenseDate",
                ("Foodservice", "LCNS_NO"): "schema:identifier",
                ("Foodservice", "BSSH_NM"): "schema:name"}
    for key, term in required.items():
        found = next((r for r in mapping if (r["source"], r["column"]) == key), None)
        if not found or term not in (found["vocabulary"] or ""):
            raise ValueError(f"Workbook mapping changed: {key}")
    return classes, definitions, mapping


def context(cfg):
    # Use the input adapter's term names while changing the actual RDF IRI.
    ctx = copy.deepcopy(J.load_context()["@context"])
    ctx.pop("@protected", None)
    ctx.pop("jdt", None)
    ctx.update({"@base": cfg["base"], "kogdt": cfg["vocabulary"], "schema": cfg["schema"],
                "koad": cfg["koad"], "rdf": str(RDF), "rdfs": str(RDFS)})
    for key, value in list(ctx.items()):
        if isinstance(value, str) and value.startswith("jdt:"):
            ctx[key] = "kogdt:" + value[4:]
        elif isinstance(value, dict) and value.get("@id", "").startswith("jdt:"):
            value["@id"] = "kogdt:" + value["@id"][4:]
    for key in ENUM_TERMS:
        ctx[key] = {"@id": "kogdt:" + key, "@type": "@id"}
    for key in ("sourceSystem", "datasetId", "cleanFile", "producer", "sourceFile", "routable", "reviewer", "reviewedAt"):
        ctx.pop(key, None)
    ctx["licenseDate"] = {"@id": "kogdt:licenseDate", "@type": "xsd:date"}
    # 2026-12-04 remediation: schema:address points to a schema:PostalAddress node, never a bare string.
    ctx["address"] = {"@id": "schema:address", "@type": "@id"}
    return ctx


def value(text, dtype=None, lang=None):
    out = {"@value": text}
    if dtype:
        out["@type"] = dtype
    if lang:
        out["@language"] = lang
    return out


def node_types(node):
    t = node.get("@type", [])
    return [t] if isinstance(t, str) else t


def prepare_nodes(d, cfg, classes):
    nodes = legacy.build_nodes(d)
    base, vocab = cfg["base"], cfg["vocabulary"]
    extra = {}
    clean = {src: {r["content_id"]: r for r in read_rows(ROOT / "data/clean" / info["clean"])}
             for src, info in C.SOURCES.items()}
    tour = {r["source_id"]: r for r in read_rows(ROOT / "data/filtered/gunsan/tourapi_gunsan.csv")}
    concepts = {r["skos_concept_id"].split(":", 1)[1]: r for r in read_rows(ROOT / CD.K5_SKOS_MAP)}

    def enum(term, text):
        iri = base + "concept/" + term + "/" + quote(str(text), safe="")
        extra.setdefault(iri, {"@id": iri, "@type": "skos:Concept", "skos:notation": str(text)})
        return iri

    def transform(n):
        for k, v in list(n.items()):
            if k in ENUM_TERMS:
                n[k] = enum(k, v)
            elif k == "@id" and v == legacy.ACTIVITY_ID:
                n[k] = base + "activity/spatial-nearby-parking"
            elif k == "wasGeneratedBy" and v == legacy.ACTIVITY_ID:
                n[k] = base + "activity/spatial-nearby-parking"
            elif isinstance(v, str) and v.startswith("concept/"):
                n[k] = vocab + v.split("/", 1)[1]
            elif isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        transform(item)
    dataset_ref_dates = {}
    record_dataset = {x["@id"]: x.get("datasetId") for x in nodes if "SourceRecord" in node_types(x)}

    def n_dataset(place):
        return record_dataset[place["anchorSourceRecord"]]

    # Workbook row 31 (PetTour acmpyTypeCd): only a MET judgement is also exposed as an amenity feature.
    # The scope stated by the source (whole area / part of the area) stays in the feature name.
    pet_scope = {"ALL_AREAS": "전구역", "PARTIAL_AREAS": "일부구역"}
    pet_met = {}
    for place in nodes:
        for n in place.get("hasCondition", []) if "Place" in node_types(place) else []:
            if n.get("conditionType") == "PET_ACCOMPANY" and n.get("conditionStatus") == "MET":
                if n.get("qualifier") not in pet_scope:
                    raise ValueError("PET_ACCOMPANY MET without a known area scope: " + n["@id"])
                pet_met[place["@id"]] = (n["@id"], pet_scope[n["qualifier"]])
    for n in nodes:
        if "AdminArea" in node_types(n):
            continue  # Replaced below from the legal-dong table; do not leave its enum concepts behind.
        transform(n)
        if "Place" in node_types(n):
            n.pop("routable", None)  # Workbook DROP_DERIVED: compute from coordinates at runtime.
            src, sid = n["@id"].split("/")[1:]
            row = clean[src][sid]
            concept = n["category"].rsplit("/", 1)[1]
            # A festival or a travel course is not a place. Its record still gives an address and coordinates,
            # so the place node stays (same IRI, typed schema:Place) and add_supplementary() adds the event/trip entity.
            n["@type"] = ["Place", "schema:Place" if concept in SEPARATED else classes[concept]]
            addr_text = n.pop("address", None)
            if addr_text:
                # The source address is one undivided string. It is kept whole as the address node's name;
                # street/locality parts are not invented. Postal code (TourAPI only) belongs to this node.
                ai_ = base + n["@id"] + "/address"
                n["schema:address"] = {"@id": ai_}
                extra[ai_] = {"@id": ai_, "@type": "schema:PostalAddress", "schema:name": value(addr_text, lang="ko")}
            if src == "tourapi":
                raw = tour[sid]
                if row.get("tel"):
                    n["schema:telephone"] = row["tel"]
                if raw.get("zipcode") and addr_text:
                    extra[ai_]["schema:postalCode"] = str(raw["zipcode"])
                elif raw.get("zipcode"):
                    raise ValueError("TourAPI postal code without an address: " + sid)
            if src == "parking":
                cap = row.get("capacity", "")
                if cap.isdigit():
                    pv = base + n["@id"] + "/property/capacity"
                    n["schema:additionalProperty"] = {"@id": pv}
                    extra[pv] = {"@id": pv, "@type": "schema:PropertyValue",
                                 "schema:name": value("주차구획수", lang="ko"),
                                 "schema:value": value(cap, "xsd:nonNegativeInteger")}
                if row.get("fee_type") in ("무료", "유료"):
                    n["schema:isAccessibleForFree"] = row["fee_type"] == "무료"
                if row.get("disabled_parking") in ("Y", "N"):
                    fi = base + n["@id"] + "/feature/disabled-parking"
                    n["schema:amenityFeature"] = {"@id": fi}
                    extra[fi] = {"@id": fi, "@type": "schema:LocationFeatureSpecification",
                                 "schema:name": value("장애인전용주차구역", lang="ko"),
                                 "schema:value": row["disabled_parking"] == "Y"}
                # 데이터기준일자 is the reference date of the provided dataset file, not a per-place edit date.
                if row.get("k4_data_ref_date_iso"):
                    dataset_ref_dates.setdefault(n_dataset(n), set()).add(row["k4_data_ref_date_iso"])
            if n["@id"] in pet_met:
                if "schema:amenityFeature" in n:
                    raise ValueError("Place already has an amenity feature: " + n["@id"])
                cond_id, scope = pet_met.pop(n["@id"])
                fi = base + n["@id"] + "/feature/pet-accompany"
                n["schema:amenityFeature"] = {"@id": fi}
                extra[fi] = {"@id": fi, "@type": "schema:LocationFeatureSpecification",
                             "schema:name": value(f"반려동물 동반 가능({scope})", lang="ko"),
                             "schema:value": True,
                             "prov:wasDerivedFrom": {"@id": base + cond_id}}
        elif "SourceRecord" in node_types(n):
            src, sid = n["@id"].split("/")[1:]
            row = clean[src][sid]
            dsid = n.pop("datasetId")
            n.pop("sourceSystem")
            artifact = n.pop("cleanFile")
            ai = base + "artifact/" + quote(artifact, safe="/")
            n["prov:wasDerivedFrom"] = {"@id": ai}
            extra[ai] = {"@id": ai, "@type": "prov:Entity", "dcterms:identifier": artifact}
            n["dcterms:isPartOf"] = {"@id": base + "dataset/" + dsid}
            if src in ("tourapi", "accessibility"):
                for col, pred in (("k4_created_iso", "dcterms:created"), ("k4_modified_iso", "dcterms:modified")):
                    if row.get(col):
                        n[pred] = value(row[col], "xsd:dateTime")
            if src == "foodservice":
                if row.get("k4_license_date_iso"):
                    n["licenseDate"] = row["k4_license_date_iso"]
                if row.get("license_no"):
                    pi = base + n["@id"] + "/identifier/LCNS_NO"
                    n["schema:identifier"] = {"@id": pi}
                    extra[pi] = {"@id": pi, "@type": "schema:PropertyValue",
                                 "schema:propertyID": "LCNS_NO", "schema:value": row["license_no"]}
            if src == "pettour":
                desc = [row.get(k, "") for k in ("acmpy_psbl_cpam", "acmpy_need_mtr", "etc_acmpy_info")]
                if any(desc):
                    n["schema:description"] = value("\n".join(x for x in desc if x), lang="ko")
        elif "Activity" in node_types(n):
            producer, source_file = n.pop("producer"), n.pop("sourceFile")
            n["dcterms:identifier"] = producer
            n["prov:used"] = {"@id": base + "artifact/" + quote(source_file, safe="/")}
            extra[base + "artifact/" + quote(source_file, safe="/")] = {
                "@id": base + "artifact/" + quote(source_file, safe="/"), "@type": "prov:Entity",
                "dcterms:identifier": source_file}
        elif "MatchCandidate" in node_types(n):
            # Reviewer/time stay in the review history until a PROV activity is defined.
            n.pop("reviewer", None)
            n.pop("reviewedAt", None)
    if pet_met:
        raise ValueError(f"PET_ACCOMPANY MET judgement without a place node: {sorted(pet_met)}")
    for n in nodes:
        if "Concept" in node_types(n):
            name = n["@id"].rsplit("/", 1)[1]
            n["@id"] = vocab + name
            parent = concepts.get(name, {}).get("parent_concept", "")
            if parent:
                n["skos:broader"] = {"@id": vocab + parent.split(":", 1)[1]}
    # Fill parent concepts that do not have a place of their own.
    for row in concepts.values():
        name = row["skos_concept_id"].split(":", 1)[1]
        ni = vocab + name
        if not any(n.get("@id") == ni for n in nodes):
            extra[ni] = {"@id": ni, "@type": "skos:Concept", "skos:notation": row["skos_concept_id"],
                         "skos:prefLabel": value(row["skos_label_ko"], lang="ko")}
        parent = row.get("parent_concept", "")
        if parent:
            pi = vocab + parent.split(":", 1)[1]
            if ni in extra and pi != ni:
                extra[ni]["skos:broader"] = {"@id": pi}  # a concept without a place still keeps its parent
            if pi != ni:
                extra.setdefault(pi, {"@id": pi, "@type": "skos:Concept", "skos:notation": parent})
    # All Gunsan legal areas and their real parents, not only areas referenced by a place.
    legal = {r["beopjeong_code"]: r for r in read_rows(ROOT / "data/normalized/beopjeongdong_normalized.csv")}
    wanted = {r["area_code"] for r in d["places"] if r["area_code"]}
    wanted |= {code for code in legal if code.startswith("52130")}
    for code in list(wanted):
        parent = legal.get(code, {}).get("parent_code", "")
        while parent and parent in legal and parent not in wanted:
            wanted.add(parent)
            parent = legal[parent].get("parent_code", "")
    nodes = [n for n in nodes if "AdminArea" not in node_types(n)]
    for code in sorted(wanted):
        row = legal[code]
        level = row["level"]
        typ = "koad:SpecialSelfGoverningProvince" if level == "sido" else "koad:City" if level == "sigungu" else "kogdt:LegalDong"
        n = {"@id": base + "admin/" + code, "@type": ["AdminArea", typ], "identifier": code,
             "adminLevel": enum("adminLevel", level), "schema:name": value(row["full_name"], lang="ko")}
        if row.get("created_date"):
            n["dcterms:created"] = value(row["created_date"], "xsd:date")
        if row.get("parent_code") in legal:
            n["schema:containedInPlace"] = {"@id": base + "admin/" + row["parent_code"]}
            if level == "sigungu":
                n["koad:isCityOf"] = n["schema:containedInPlace"]
        nodes.append(n)
    for row in read_rows(ROOT / "data/metadata/datasets.csv"):
        dsid = row["dataset_id"]
        provider = base + "organization/" + hashlib.sha256(row["provider"].encode()).hexdigest()[:16]
        n = {"@id": base + "dataset/" + dsid, "@type": "schema:Dataset", "dcterms:identifier": dsid,
             "schema:name": value(row["title"], lang="ko"), "schema:publisher": {"@id": provider}}
        url = row.get("portal_url", "")
        if re.fullmatch(r"https?://[^\s]+", url):
            n["schema:url"] = value(url, "xsd:anyURI")
        # retrieved_at is date precision only. Do not invent midnight as a retrieval timestamp.
        ref = dataset_ref_dates.pop(dsid, set())
        if len(ref) == 1:
            n["dcterms:modified"] = value(next(iter(ref)), "xsd:date")
        elif ref:
            raise ValueError(f"Dataset {dsid} rows disagree on the reference date: {sorted(ref)}")
        nodes.append(n)
        extra[provider] = {"@id": provider, "@type": "schema:Organization", "schema:name": value(row["provider"], lang="ko")}
    if dataset_ref_dates:
        raise ValueError(f"Reference date for a dataset missing from the catalog: {sorted(dataset_ref_dates)}")
    nodes.extend(extra.values())
    return nodes


def add_supplementary(g, cfg):
    """Carry forward the two data sources introduced by remote main, with provenance."""
    base = cfg["base"]
    kg = Namespace(cfg["vocabulary"])
    # Import filtering helpers only. load_places() now reads the completed graph.
    from scripts.course import recommender as R
    dataset = URIRef(base + "dataset/BARRIERFREE-GUNSAN")
    g.add((dataset, RDF.type, SCHEMA.Dataset))
    # Identifier = the dataset key already used in the IRI (same convention as catalog datasets). Found missing by SHACL 2026-12-04.
    g.add((dataset, DC.identifier, Literal("BARRIERFREE-GUNSAN")))
    g.add((dataset, SCHEMA.name, Literal("원격 main 제공 무장애 음식점 자료", lang="ko")))
    # Source facility-type codes. The source merges 휴게음식점 and 제과점 into one code, so it is kept as one
    # concept under kogdt:food instead of guessing cafe vs bakery (remediation 2026-12-04, ISS-04).
    vocab = cfg["vocabulary"]
    rest_or_bakery = URIRef(vocab + "rest_or_bakery")
    bf_category = {"일반음식점": URIRef(vocab + "food"), "휴게음식점·제과점": rest_or_bakery, "휴게음식점·제과점 등": rest_or_bakery}
    crs_unverified = URIRef(base + "concept/crsStatus/assumed_wgs84_unverified")
    if (crs_unverified, RDF.type, SKOS.Concept) not in g:
        raise ValueError("crsStatus concept assumed_wgs84_unverified is not defined")
    n = 0
    for r in read_rows(ROOT / "data/disabled_restaurant_gunsan.csv"):
        status, name = r.get("salStaNm", ""), r.get("faclNm", "")
        lat, lng = R.to_float(r.get("faclLat")), R.to_float(r.get("faclLng"))
        if "폐업" in status or R.to_bool(status) is False or not name or R._JUNK_NAME.search(name) or not R.valid_coord(lat, lng):
            continue
        sid = r.get("faclInfId", "").strip()
        if not sid:
            raise ValueError("Supplementary facility has no natural ID")
        p, sr = URIRef(base + "place/barrierfree/" + sid), URIRef(base + "source/barrierfree/" + sid)
        g.add((p, RDF.type, kg.Place));g.add((p, RDF.type, SCHEMA.FoodEstablishment))
        g.add((p, DC.identifier, Literal("P-barrierfree-" + sid)))
        ftype = r.get("faclTyCd", "").strip()
        if ftype not in bf_category:
            raise ValueError("Unmapped supplementary facility type: " + ftype)
        g.add((p, kg.category, bf_category[ftype]))
        if bf_category[ftype] == rest_or_bakery:
            g.add((rest_or_bakery, RDF.type, SKOS.Concept))
            g.add((rest_or_bakery, SKOS.notation, Literal("휴게음식점·제과점")))
            g.add((rest_or_bakery, SKOS.prefLabel, Literal("휴게음식점·제과점", lang="ko")))
            g.add((rest_or_bakery, SKOS.broader, URIRef(vocab + "food")))
            if ftype != "휴게음식점·제과점":
                g.add((rest_or_bakery, SKOS.hiddenLabel, Literal(ftype, lang="ko")))
        g.add((p, SCHEMA.name, Literal(name, lang="ko")))
        if r.get("lcMnad"):
            a = URIRef(str(p) + "/address")
            g.add((p, SCHEMA.address, a));g.add((a, RDF.type, SCHEMA.PostalAddress))
            g.add((a, SCHEMA.name, Literal(r["lcMnad"], lang="ko")))
        g.add((p, SCHEMA.latitude, Literal(str(lat), datatype=XSD.decimal)))
        g.add((p, SCHEMA.longitude, Literal(str(lng), datatype=XSD.decimal)))
        # The source declares no coordinate reference system: same status as the other undeclared sources.
        g.add((p, kg.crsStatus, crs_unverified))
        g.add((p, kg.anchorSourceRecord, sr));g.add((p, kg.hasSourceRecord, sr));g.add((p, PROV.wasDerivedFrom, sr))
        g.add((sr, RDF.type, kg.SourceRecord));g.add((sr, kg.sourceId, Literal(sid)))
        g.add((sr, DC.identifier, Literal("barrierfree:" + sid)))  # "{source}:{source_id}", same form as contract source records
        g.add((sr, DC.isPartOf, dataset))
        n += 1
    count = 0
    events = {}
    for r in read_rows(ROOT / "data/festivals/gunsan_festivals.csv"):
        s = URIRef(base + "event/" + quote(r["id"], safe=""))
        source_record = URIRef(base + "source/tourapi/" + r["content_id"])
        if (source_record, RDF.type, kg.SourceRecord) not in g:
            raise ValueError("Festival row points to a TourAPI record that is not in the graph: " + r["content_id"])
        g.add((s, RDF.type, SCHEMA.Event));g.add((s, DC.identifier, Literal(r["id"])))
        g.add((s, SCHEMA.name, Literal(r["name"], lang="ko")))
        g.add((s, PROV.wasDerivedFrom, source_record))
        # start/end/desc/venue/emoji in this CSV come from a UI mock-up (see its note column), and the TourAPI
        # record has no such fields. They are NOT asserted until an official source is attached (ISS-01).
        # The location below is not the CSV venue column: it is the place node built from the address and
        # coordinates of the same TourAPI record (addr1, mapx, mapy).
        place = URIRef(base + "place/tourapi/" + r["content_id"])
        if (place, kg.anchorSourceRecord, source_record) not in g or (place, kg.category, kg.event) not in g:
            raise ValueError("Festival row does not match a TourAPI event record: " + r["content_id"])
        g.add((s, SCHEMA.location, place))
        events[place] = s
        count += 1
    trips = 0
    for concept, cls in sorted(SEPARATED.items()):
        for place in sorted(g.subjects(kg.category, kg[concept])):
            if (place, RDF.type, SCHEMA.Place) not in g:
                raise ValueError(f"Separated record without a schema:Place node: {place}")
            if cls == "schema:Event":
                if place not in events:
                    raise ValueError(f"TourAPI event record without an event entity: {place}")
                continue
            # schema:TouristTrip. The record gives one address and one coordinate pair and no stop list, so the
            # trip only refers to that place as its spatial reference (dcterms:spatial). No itinerary is asserted.
            source_record = g.value(place, kg.anchorSourceRecord)
            sid = str(g.value(source_record, kg.sourceId))
            t = URIRef(base + "trip/tourapi/" + quote(sid, safe=""))
            g.add((t, RDF.type, SCHEMA.TouristTrip));g.add((t, DC.identifier, Literal(sid)))
            for name in g.objects(place, SCHEMA.name):
                g.add((t, SCHEMA.name, name))
            g.add((t, PROV.wasDerivedFrom, source_record))
            g.add((t, DC.spatial, place))
            trips += 1
    if len(events) != count:
        raise ValueError("Two festival rows point to the same TourAPI record")
    return {"barrierfree_places": n, "festival_events": count, "tourist_trips": trips}


def ontology(definitions, cfg):
    g = Graph()
    for row in definitions:
        s = URIRef(cfg["vocabulary"] + row[0].split(":", 1)[1])
        g.add((s, RDF.type, RDFS.Class if row[2] == "클래스" else RDF.Property))
        if row[3] == "Object Property":
            g.add((s, RDF.type, OWL.ObjectProperty))
        elif row[3] == "Datatype Property":
            g.add((s, RDF.type, OWL.DatatypeProperty))
    kg = Namespace(cfg["vocabulary"])
    for term in ("SourceRecord", "ConditionAssertion", "MatchCandidate", "SpatialRelation"):
        g.add((kg[term], RDFS.subClassOf, PROV.Entity))
    g.add((kg.AdminArea, RDFS.subClassOf, SCHEMA.AdministrativeArea))
    g.add((kg.LegalDong, RDFS.subClassOf, kg.AdminArea))
    g.add((kg.sourceId, RDFS.subPropertyOf, DC.identifier))
    g.add((kg.sourceNaturalId, RDFS.subPropertyOf, DC.identifier))
    g.add((kg.category, RDFS.subPropertyOf, DC.type))
    g.add((kg.inAdminArea, RDFS.subPropertyOf, SCHEMA.containedInPlace))
    # Every super-property the workbook declares (decision code SUBPROPERTY) is emitted, not a fixed subset.
    for row in definitions:
        # kogdt:Place ⊑ schema:Place was deferred while festival/course records were typed as places only.
        # The workbook row carries the decision; it is emitted when the row says SUBCLASS.
        if row[9] == "SUBCLASS" and row[12] == "rdfs:subClassOf" and row[0] == "kogdt:Place":
            g.add((kg.Place, RDFS.subClassOf, URIRef(row[11])))
        if row[9] == "SUBPROPERTY" and row[12] == "rdfs:subPropertyOf":
            if not (isinstance(row[11], str) and row[11].startswith("http")):
                raise ValueError("Workbook super-property without an IRI: " + row[0])
            g.add((URIRef(cfg["vocabulary"] + row[0].split(":", 1)[1]), RDFS.subPropertyOf, URIRef(row[11])))
    return g


def ordered(value_):
    if isinstance(value_, dict):
        return {k: ordered(v) for k, v in sorted(value_.items())}
    if isinstance(value_, list):
        vals = [ordered(v) for v in value_]
        return sorted(vals, key=lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True))
    return value_


def serialize(g, ctx):
    doc = json.loads(g.serialize(format="json-ld", context=ctx, auto_compact=True))
    doc = ordered(doc)
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def build(out_root=ROOT):
    cfg = config()
    classes, defs, mappings = workbook_rules(cfg)
    d = CD.load()
    ctx = context(cfg)
    nodes = prepare_nodes(d, cfg, classes)
    print("Mapping workbook loaded; building RDF graph...", flush=True)
    with J.no_network():
        g = Graph().parse(data=json.dumps({"@context": ctx, "@graph": nodes}, ensure_ascii=False), format="json-ld", base=cfg["base"])
    supplementary = add_supplementary(g, cfg)
    ont = ontology(defs, cfg)
    g += ont
    print(f"RDF graph ready: {len(g):,} triples; serializing and validating...", flush=True)
    body = serialize(g, ctx)
    # Validate before replacing any existing output.
    from scripts.jsonld.validate_mapping import validate_graph
    validation = validate_graph(g, d, cfg, classes)
    if validation["errors"]:
        raise ValueError(validation["errors"][:10])
    with J.no_network():
        back = Graph().parse(data=body.decode("utf-8"), format="json-ld")
    has_blank_nodes = any(isinstance(t, BNode) for triple in g for t in triple)
    same_graph = isomorphic(g, back) if has_blank_nodes else len(g) == len(back) and all(t in back for t in g)
    if not same_graph:
        raise ValueError("JSON-LD round trip changed the RDF graph")
    selection = X.read_tables(X.parse(X.SAMPLE_XML))["selection"]
    chosen = {cfg["base"] + "place/" + pid[2:].replace("-", "/", 1) for pid, _ in selection}
    # Include outgoing reference closure, including record provenance and enum concepts.
    pending, seen = list(map(URIRef, chosen)), set()
    kg = Namespace(cfg["vocabulary"])
    chosen_records = {o for p in pending for o in g.objects(p, kg.hasSourceRecord)}
    for s in g.subjects(RDF.type, kg.SpatialRelation):
        if str(g.value(s, kg.relationSubject)) in chosen and str(g.value(s, kg.relationObject)) in chosen:
            pending.append(s)
    for s in g.subjects(RDF.type, kg.MatchCandidate):
        if g.value(s, kg.candidateLeft) in chosen_records and g.value(s, kg.candidateRight) in chosen_records:
            pending.append(s)
    sample = Graph()
    while pending:
        s = pending.pop()
        if s in seen:
            continue
        seen.add(s)
        for triple in g.triples((s, None, None)):
            sample.add(triple)
            if isinstance(triple[2], URIRef) and triple[2] not in seen and any(g.triples((triple[2], None, None))):
                pending.append(triple[2])
    outputs = {"data/entities.json": body, "data/entities-draft.json": serialize(sample, ctx),
               "data/rdf/gdt.ttl": g.serialize(format="turtle").encode("utf-8"),
               "data/rdf/kogdt_ontology.ttl": ont.serialize(format="turtle").encode("utf-8"),
               "data/jsonld/jdt_context.jsonld": (json.dumps({"@context": ctx}, ensure_ascii=False, indent=2) + "\n").encode()}
    input_paths = {cfg["mapping_workbook"], "data/jsonld/namespace_config.json", C.CONTRACT_MANIFEST,
                   "data/metadata/datasets.csv", CD.K5_SKOS_MAP, "data/normalized/beopjeongdong_normalized.csv",
                   "data/filtered/gunsan/tourapi_gunsan.csv", "data/disabled_restaurant_gunsan.csv", "data/festivals/gunsan_festivals.csv"}
    input_paths |= {r["clean_file"] for r in d["source_records"]}
    input_paths |= {p.relative_to(ROOT).as_posix() for p in (ROOT / "scripts/jsonld").glob("*.py")}
    input_paths |= {"scripts/contract/jdt_contract.py", "scripts/contract/contract_data.py", "scripts/course/graph_places.py",
                    "scripts/course/recommender.py"}
    m = {"schema": "gdt-mapping-rdf-v1", "contract_version": C.CONTRACT_VERSION,
         "generated_by": "scripts/jsonld/mapping_graph.py", "base": cfg["base"], "vocabulary": cfg["vocabulary"],
         "inputs": [{"path": C.CONTRACT_MANIFEST, "sha256": digest(ROOT / C.CONTRACT_MANIFEST)}] +
                   [{"path": p, "sha256": digest(ROOT / p)} for p in sorted(input_paths - {C.CONTRACT_MANIFEST})],
         "outputs": [{"path": p, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b),
                      **({"selection": [{"place_id": pid, "reason": why} for pid, why in selection]} if p.endswith("entities-draft.json") else {})}
                     for p, b in outputs.items()],
         "triples": len(g), "classes": dict(sorted(Counter(str(o) for o in g.objects(None, RDF.type)).items())),  # sorted: byte-identical manifest on every run
         "supplementary": supplementary, "validation": validation,
         "mapping_rows": mappings,
         # Review status only. Whether a row is actually generated is measured by the independent
         # verifier, not claimed here (the former name "held_rules" read as an implementation status).
         "review_flagged_rows": [r for r in mappings if r["review"] in ("값확인필요", "이슈사항", "제외")],
         "workbook_graph_reflection": [{"row": r["row"], "source": r["source"], "column": r["column"],
                                        "graph_reflection": r["graph_reflection"]} for r in mappings if r["column"]],
         "precision_notes": ["retrieved_at는 날짜만 있어 prov:generatedAtTime 날짜시각을 추정하지 않음",
                             "Foodservice·Parking CRS는 원천 미선언 상태를 유지",
                             "무장애·반려동물 미확인 값을 MET/true로 승격하지 않음",
                             "보조 원천(무장애 음식점) 좌표도 원천 CRS 미선언 상태(assumed_wgs84_unverified)로 진술",
                             "동일성 후보 distanceM은 원천 좌표(반올림 전) 하버사인을 0.1 m로 반올림한 값, "
                             "공간 관계 distanceM은 정제 좌표(소수 6자리) 기준 — 두 값의 입력 좌표가 다름(최대 약 0.12 m)",
                             "축제 기간·설명·행사장·이모지는 공식 원천이 없어 진술하지 않음",
                             "반려동물 동반 특징(amenityFeature)은 PET_ACCOMPANY 판정이 MET인 장소에만 파생하고 원천의 전구역·일부구역 범위를 이름에 유지"],
         "supplementary_mapping_policy": cfg["supplementary_sources"]}
    for path, b in outputs.items():
        atomic(out_root / path, b)
    atomic(out_root / "data/jsonld/manifest.json", (json.dumps(m, ensure_ascii=False, indent=2) + "\n").encode())
    print(f"RDF {len(g):,} triples -> {out_root / 'data/entities.json'}", flush=True)
    print(f"Core places {len(d['places']):,}; supplementary {supplementary}; round trip PASS", flush=True)
    return m


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build canonical RDF/JSON-LD using the mapping workbook")
    ap.add_argument("--out-root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    build(args.out_root.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
