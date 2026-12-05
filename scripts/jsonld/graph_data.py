"""Read-only runtime view of the validated canonical JSON-LD.

Uses the embedded, local context, so loading facts never fetches remote context
documents. CSVs are build inputs, not recommendation runtime inputs.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "data/entities.json"
MANIFEST = ROOT / "data/jsonld/manifest.json"
SC = "https://schema.org/"
DC = "http://purl.org/dc/terms/"
SK = "http://www.w3.org/2004/02/skos/core#"
PV = "http://www.w3.org/ns/prov#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"


class GraphData:
    def __init__(self, doc):
        self.context = doc["@context"]
        if not isinstance(self.context, dict):
            raise ValueError("Canonical JSON-LD must have an embedded local context")
        self.base = self.context["@base"]
        self.kg = self.context["kogdt"]
        self.nodes = {}
        self.original = {}
        for n in doc.get("@graph", []):
            self._node(n)

    def expand(self, text):
        if text.startswith(("https://", "http://", "urn:", "_:")):
            return text
        if text in self.context:
            d = self.context[text]
            ref = d.get("@id") if isinstance(d, dict) else d
            if ref and ref != text:
                return self.expand(ref)
        if ":" in text:
            prefix, local = text.split(":", 1)
            if prefix in self.context and isinstance(self.context[prefix], str):
                return self.context[prefix] + local
        return urljoin(self.base, text)

    def _node(self, n):
        sid = self.expand(n["@id"])
        self.original[sid] = n
        out = self.nodes.setdefault(sid, {})
        for key, v in n.items():
            if key == "@id":
                continue
            if key == "@type":
                pred, iri = RDF_TYPE, True
            else:
                pred = self.expand(key)
                td = self.context.get(key, {})
                iri = isinstance(td, dict) and td.get("@type") == "@id"
            values = v if isinstance(v, list) else [v]
            for val in values:
                if isinstance(val, dict) and "@id" in val:
                    ref = self.expand(val["@id"])
                    if len(val) > 1:
                        self._node(val)
                    encoded = {"@id": ref}
                elif isinstance(val, dict) and "@value" in val:
                    encoded = val
                elif iri:
                    encoded = {"@id": self.expand(val)}
                else:
                    encoded = {"@value": val}
                if "@value" in encoded:
                    definition = self.context.get(key, {})
                    datatype = encoded.get("@type") or (definition.get("@type") if isinstance(definition, dict) else None)
                    if datatype and datatype != "@id":
                        datatype = self.expand(datatype)
                        if datatype == "http://www.w3.org/2001/XMLSchema#boolean":
                            lexical = encoded["@value"]
                            if lexical not in (True, False, "true", "false", "1", "0"):
                                raise ValueError("Invalid canonical boolean")
                            encoded = {**encoded, "@value": lexical is True or lexical in ("true", "1")}
                        elif datatype in {"http://www.w3.org/2001/XMLSchema#integer", "http://www.w3.org/2001/XMLSchema#nonNegativeInteger"}:
                            encoded = {**encoded, "@value": int(encoded["@value"])}
                if encoded not in out.setdefault(pred, []):
                    out[pred].append(encoded)

    def vals(self, sid, pred):
        return self.nodes.get(self.expand(str(sid)), {}).get(self.expand(str(pred)), [])

    def refs(self, sid, pred):
        return [v["@id"] for v in self.vals(sid, pred) if "@id" in v]

    def ref(self, sid, pred, default=""):
        return next(iter(self.refs(sid, pred)), default)

    def literals(self, sid, pred):
        return [v["@value"] for v in self.vals(sid, pred) if "@value" in v]

    def literal(self, sid, pred, default=""):
        return next(iter(self.literals(sid, pred)), default)

    def address(self, sid, default=""):
        """Full address text of a place: schema:address -> schema:PostalAddress node -> schema:name."""
        node = self.ref(sid, SC + "address")
        return str(self.literal(node, SC + "name", default)) if node else default

    def token(self, sid, term, default=""):
        ref = self.ref(sid, self.kg + term)
        return str(self.literal(ref, SK + "notation", default)) if ref else default

    def subjects(self, typ):
        typ = self.expand(typ)
        return sorted(s for s in self.nodes if typ in self.refs(s, RDF_TYPE))

    def place_id(self, sid):
        return str(self.literal(sid, DC + "identifier"))

    def record_key(self, sid):
        prefix = self.base + "source/"
        if not sid.startswith(prefix):
            raise ValueError("Not a source record IRI: " + sid)
        return sid[len(prefix):].replace("/", ":", 1)

    def clean_overlay(self, sr, row):
        """Replace displayed mapped values with graph facts; leave raw evidence as evidence."""
        r = dict(row)
        r["name"] = str(self.literal(sr, SC + "name", r.get("name", "")))
        date = self.literal(sr, self.kg + "licenseDate")
        if date:
            r["k4_license_date_iso"] = str(date)
        for pred, col in ((DC + "created", "k4_created_iso"), (DC + "modified", "k4_modified_iso")):
            if self.literal(sr, pred):
                r[col] = str(self.literal(sr, pred))
        for ident in self.refs(sr, SC + "identifier"):
            if self.literal(ident, SC + "propertyID") == "LCNS_NO":
                r["license_no"] = str(self.literal(ident, SC + "value"))
        return r


@lru_cache(maxsize=1)
def _read(signature):
    body = PATH.read_bytes()
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if m.get("schema") != "gdt-mapping-rdf-v1":
        raise ValueError("Run scripts/jsonld/build_jsonld.py to build the workbook graph")
    expected = next(o["sha256"] for o in m["outputs"] if o["path"] == "data/entities.json")
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError("Canonical JSON-LD does not match its manifest")
    return GraphData(json.loads(body))


def load():
    return _read((PATH.stat().st_mtime_ns, PATH.stat().st_size, MANIFEST.stat().st_mtime_ns))


def contract_view(baseline):
    """Keep UI DTOs and audit history, obtaining all displayed core facts from RDF.

Old contract rows only supply non-RDF review/evaluation history and the rules
for deriving unobserved defaults. They never override emitted graph facts.
"""
    from scripts.contract import jdt_contract as C
    v = load()
    d = dict(baseline)
    places, records, links = [], [], []
    rec_iris = {v.base + "source/" + r["source_record_key"].replace(":", "/", 1): r for r in baseline["source_records"]}
    for sr, old in rec_iris.items():
        if sr not in v.nodes:
            raise ValueError("Canonical graph lacks required source record " + sr)
        dataset = v.ref(sr, DC + "isPartOf")
        artifact = v.ref(sr, PV + "wasDerivedFrom")
        records.append({**old, "source_id": str(v.literal(sr, v.kg + "sourceId")),
                        "name": str(v.literal(sr, SC + "name")),
                        "dataset_id": str(v.literal(dataset, DC + "identifier")),
                        "source_natural_id": str(v.literal(sr, v.kg + "sourceNaturalId")),
                        "clean_file": str(v.literal(artifact, DC + "identifier")),
                        "clean_row_id": str(v.literal(sr, v.kg + "cleanRowId")),
                        "clean_row_sha1": str(v.literal(sr, v.kg + "cleanRowSha1")),
                        "lifecycle": v.token(sr, "lifecycle")})
    by_id = {}
    for old in baseline["places"]:
        iri = v.base + "place/" + old["anchor_source_record_key"].replace(":", "/", 1)
        if iri not in v.nodes:
            raise ValueError("Canonical graph lacks required place " + iri)
        cat, admin = v.ref(iri, v.kg + "category"), v.ref(iri, v.kg + "inAdminArea")
        level = v.token(admin, "adminLevel")
        # The contract distinguishes dong/eupmyeon; the legal source calls both eupmyeondong.
        if level == "eupmyeondong":
            level = "dong" if str(v.literal(admin, SC + "name")).endswith("동") else "eupmyeon"
        p = {**old, "place_id": v.place_id(iri), "place_iri": iri,
             "place_status": v.token(iri, "placeStatus"), "name": str(v.literal(iri, SC + "name")),
             "addr": v.address(iri), "lat": str(v.literal(iri, SC + "latitude")),
             "lng": str(v.literal(iri, SC + "longitude")),
             "routable": "Y" if v.literal(iri, SC + "latitude") != "" and v.literal(iri, SC + "longitude") != "" else "N",
             "k2_crs_status": v.token(iri, "crsStatus"), "area_code": str(v.literal(admin, DC + "identifier")),
             "k1_code_level": level, "k5_skos_concept_id": str(v.literal(cat, SK + "notation")),
             "k5_skos_label_ko": str(v.literal(cat, SK + "prefLabel"))}
        anchor = v.ref(iri, v.kg + "anchorSourceRecord")
        p["anchor_source_record_key"] = v.record_key(anchor)
        by_id[p["place_id"]] = iri
        for sr in v.refs(iri, v.kg + "hasSourceRecord"):
            key = v.record_key(sr)
            basis = "ANCHOR" if sr == anchor else "SHARED_CONTENT_ID"
            src, sid = p["anchor_source_record_key"].split(":", 1)
            evidence = "기준 원천 레코드" if basis == "ANCHOR" else f"{src} contentid {sid}와 같은 식별자"
            links.append({"place_id": p["place_id"], "source_record_key": key, "link_basis": basis,
                          "decision_source": "ID_RULE", "link_status": "ACTIVE", "evidence": evidence})
        p["source_record_count"] = str(len(v.refs(iri, v.kg + "hasSourceRecord")))
        places.append(p)
    explicit = {}
    for p in places:
        for a in v.refs(by_id[p["place_id"]], v.kg + "hasCondition"):
            row = {"place_id": p["place_id"], "condition": v.token(a, "conditionType"),
                   "status": v.token(a, "conditionStatus"), "reason": v.token(a, "reasonCode"),
                   "qualifier": v.token(a, "qualifier"), "conflict": v.token(a, "conflict"),
                   "resolution_rule": v.token(a, "resolutionRule"),
                   "observation_count": str(v.literal(a, v.kg + "observationCount")),
                   "observation_ids": ";".join(sorted(str(o) for o in v.literals(a, v.kg + "observationId")))}
            explicit[(p["place_id"], row["condition"])] = row
    assertions = []
    for p in places:
        for c in baseline["condition_coverage"]:
            name = c["condition"]
            if not C.is_applicable(name, p["anchor_source"]):
                continue
            a = explicit.get((p["place_id"], name))
            if a is None:
                reason = C.NO_OBSERVATION_REASON[(C.condition_group(name), p["anchor_source"])]
                a = {"place_id": p["place_id"], "condition": name,
                     **{k: str(val) for k, val in C.resolve_condition([], reason).items()}}
            assertions.append(a)
    d.update(places=places, source_records=records, place_source_links=links, condition_assertions=assertions)
    # The exported relationship facts also come from the canonical graph.
    for table, prefix, enum_cols, cols in [
        ("spatial_relations", "relation/", {"relation_kind": "relationKind", "relation_type": "relationType", "relation_status": "relationStatus", "crs_status": "crsStatus"},
         {"distance_m": "distanceM", "rank": "rank", "radius_m": "radiusM", "evidence": "evidence"}),
        ("match_candidates", "candidate/", {"relation_kind": "relationKind", "basis": "matchBasis", "confidence_grade": "confidenceGrade", "identity_decision": "identityDecision", "decision_source": "decisionSource", "review_state": "reviewState"},
         {"distance_m": "distanceM", "name_similarity": "nameSimilarity", "address_similarity": "addressSimilarity"})]:
        out = []
        for old in baseline[table]:
            ident = old["relation_id" if table == "spatial_relations" else "candidate_id"]
            iri = v.base + prefix + ident
            r = {**old, **{k: v.token(iri, t) for k, t in enum_cols.items()},
                 **{k: str(v.literal(iri, v.kg + t)) for k, t in cols.items()}}
            if table == "spatial_relations":
                r["subject_place_id"] = v.place_id(v.ref(iri, v.kg + "relationSubject"))
                r["object_place_id"] = v.place_id(v.ref(iri, v.kg + "relationObject"))
            else:
                r["left_record"] = v.record_key(v.ref(iri, v.kg + "candidateLeft"))
                r["right_record"] = v.record_key(v.ref(iri, v.kg + "candidateRight"))
                r["ambiguous"] = "Y" if v.literal(iri, v.kg + "ambiguous") is True else "N"
            out.append(r)
        d[table] = out
    return d
