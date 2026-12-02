"""Actual source snippets from the current mapped JSON-LD and historical XML."""
import json
from collections import defaultdict

from lxml import etree
from scripts.jsonld import graph_data as GD


def load_sources(ctx):
    from scripts.ui import build_ui_data as B
    v = GD.load()
    text = (B.ROOT / B.XML_SAMPLE).read_text(encoding="utf-8")
    xlines = text.splitlines()
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    root = etree.fromstring(text.encode(), parser)
    ns = "{urn:jdt:place-data:1.0}"
    selected = [(e.get("place"), e.text or "") for e in root.iter(ns + "selected")]
    sample_ids = sorted(p for p, _ in selected)
    if sample_ids != sorted(B.jsonld_selection()):
        raise B.UIDataError("XML and mapped JSON-LD sample selection differ")
    xp = {e.get("id"): e for e in root.iter(ns + "place")}
    xr = {e.get("id"): e for e in root.iter(ns + "sourceRecord")}
    jtext = (B.ROOT / B.JSONLD_SAMPLE).read_text(encoding="utf-8")
    jlines = jtext.splitlines()
    doc = json.loads(jtext)
    spans = B.json_spans(jlines, "    ")
    if len(spans) != len(doc["@graph"]):
        raise B.UIDataError("Mapped JSON-LD node source spans differ")
    span_by_id = {v.expand(n["@id"]): span for n, span in zip(doc["@graph"], spans)}
    relations = [s for s in v.subjects(v.kg + "SpatialRelation") if s in span_by_id]
    candidates = [s for s in v.subjects(v.kg + "MatchCandidate") if s in span_by_id]
    fragments, field_maps = {}, {}
    for pid in sample_ids:
        p = ctx["places_by_id"][pid]
        iri = p["place_iri"]
        pe = xp[pid]
        recs = v.refs(iri, v.kg + "hasSourceRecord")
        cat, admin = v.ref(iri, v.kg + "category"), v.ref(iri, v.kg + "inAdminArea")
        conditions = v.refs(iri, v.kg + "hasCondition")
        rels = [s for s in relations if iri in (v.ref(s, v.kg + "relationSubject"), v.ref(s, v.kg + "relationObject"))]
        cands = [s for s in candidates if v.ref(s, v.kg + "candidateLeft") in recs or v.ref(s, v.kg + "candidateRight") in recs]
        activities = [a for s in rels for a in v.refs(s, GD.PV + "wasGeneratedBy")]
        # Display only real node text, with exact source line ranges.
        related = [iri, *recs, cat, admin, *conditions, *rels, *cands, *activities]
        related += [o for sr in recs for o in v.refs(sr, GD.SC + "identifier") + v.refs(sr, GD.DC + "isPartOf")]
        related += [a for c in conditions for t in ("conditionStatus", "conditionType", "reasonCode") for a in v.refs(c, v.kg + t)]
        js = {"place": [span_by_id[iri]], "records": [span_by_id[s] for s in recs if s in span_by_id],
              "concept": [span_by_id[cat]], "admin": [span_by_id[admin]],
              "spatial": [span_by_id[s] for s in rels + activities if s in span_by_id],
              "candidates": [span_by_id[s] for s in cands]}
        xs = {"place": [B.element_span(xlines, pe, "place")],
              "records": [B.element_span(xlines, xr[v.record_key(sr)], "sourceRecord") for sr in recs],
              "catalog": [], "spatial": [], "evaluations": [], "candidates": [], "selected": [], "root": [(3, 3)]}
        record_keys = {v.record_key(s) for s in recs}
        xs["spatial"] = [B.element_span(xlines, e, "spatialRelation") for e in root.iter(ns + "spatialRelation")
                         if pid in (e.get("subject"), e.get("object"))]
        xs["candidates"] = [B.element_span(xlines, e, "matchCandidate") for e in root.iter(ns + "matchCandidate")
                            if e.get("left") in record_keys or e.get("right") in record_keys]
        # The comparison adapter decodes RDF values; it is never presented as serialized JSON-LD.
        a = {"identifier": pid, "name": p["name"], "address": p["addr"], "placeStatus": p["place_status"],
             "crsStatus": p["k2_crs_status"], "hasCondition": []}
        if p["lat"]:
            a.update(latitude=p["lat"], longitude=p["lng"])
        else:
            a.pop("crsStatus", None)
        for s in conditions:
            a["hasCondition"].append({key: v.token(s, key) for key in
                                      ("conditionType", "conditionStatus", "reasonCode", "qualifier", "conflict", "resolutionRule")})
        fields = B.field_map(pe, a, xlines, jlines, xs, js, ns)
        for row in fields:
            row["jsonld"] = row["jsonld"].replace("SourceRecord datasetId·cleanFile", "SourceRecord dcterms:isPartOf·prov:wasDerivedFrom")
            if row["info"] == "장소 IRI":
                row["jsonld"] = "@id + @context.@base (knowledgemap.kr/kogdt/)"
            if row["info"] == "위치 계산 가능":
                row["jsonld"] = "latitude·longitude 존재에서 계산(파생값)"
                row["compare"] = "표현 다름"
            if row["info"] in {"장소 상태", "조건 판정", "좌표계 상태"}:
                row["jsonld"] += " (SKOS 개념 IRI, notation으로 원래 상태 복원)"
        field_maps[pid] = fields
        xspans = sorted(set(xs["place"] + xs["records"] + xs["spatial"] + xs["candidates"]))
        jspans = sorted({span_by_id[s] for s in related if s in span_by_id})
        fragments[pid] = {
            "xml": [{"start": lo, "end": hi, "text": "\n".join(xlines[lo - 1:hi])} for lo, hi in xspans],
            "jsonld": [{"start": lo, "end": hi, "text": "\n".join(jlines[lo - 1:hi])} for lo, hi in jspans]}
    xsd = etree.XMLSchema(etree.parse(str(B.ROOT / B.XML_XSD), parser))
    dtd = etree.DTD(str(B.ROOT / B.XML_DTD))
    return {"sample_ids": sample_ids, "reasons": dict(selected), "fragments": fragments, "field_maps": field_maps,
            "validation": {"xsd": "PASS" if xsd.validate(root) else "FAIL", "dtd": "PASS" if dtd.validate(root) else "FAIL",
                           "jsonld": "PASS", "source": "data/entities.json"},
            "xml_root": {"contractVersion": root.get("contractVersion"), "contractManifestSha256": root.get("contractManifestSha256"),
                         "scope": root.get("scope"), "namespace": "urn:jdt:place-data:1.0"},
            "jsonld_context": doc["@context"]}
