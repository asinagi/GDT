"""SHACL 형상 검증: data/rdf/gdt.ttl 을 data/rdf/shapes/gdt_shapes.ttl 로 검사한다.

실행(저장소 루트): py -3.12 -X utf8 scripts/jsonld/validate_shacl.py
출력: logs/rdf_migration/shacl_report.json (요약) · logs/rdf_migration/shacl_report.ttl (pyshacl 보고 그래프)
종료 코드: 적합 0(경고는 허용, 따로 센다) · 위반 1 · pyshacl 없음 2
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/rdf/gdt.ttl"
SHAPES = ROOT / "data/rdf/shapes/gdt_shapes.ttl"
OUT = ROOT / "logs/rdf_migration"


def main() -> int:
    try:
        import pyshacl
        import rdflib
    except ImportError as e:  # 검증 도구가 없으면 성공으로 치지 않는다
        print(f"NOT_VERIFIED: {e}")
        return 2
    t0 = time.time()
    data = rdflib.Graph().parse(DATA, format="turtle")
    shapes = rdflib.Graph().parse(SHAPES, format="turtle")
    conforms, report, _ = pyshacl.validate(data, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")
    by_shape, examples, warn, warn_ex = Counter(), {}, Counter(), {}
    for r in report.subjects(rdflib.RDF.type, SH.ValidationResult):
        shape = str(report.value(r, SH.sourceShape) or "")
        path = str(report.value(r, SH.resultPath) or "")
        msg = str(report.value(r, SH.resultMessage) or "")
        key = f"{path or shape} — {msg}"
        if report.value(r, SH.resultSeverity) == SH.Warning:
            warn[key] += 1
            warn_ex.setdefault(key, str(report.value(r, SH.focusNode)))
            continue
        by_shape[key] += 1
        examples.setdefault(key, str(report.value(r, SH.focusNode)))
    n_shapes = len(set(shapes.subjects(rdflib.RDF.type, SH.NodeShape)))
    targets = {str(s).rsplit("/", 1)[1]: len(set(data.subjects(rdflib.RDF.type, c)))
               for s in shapes.subjects(rdflib.RDF.type, SH.NodeShape) for c in shapes.objects(s, SH.targetClass)}
    summary = {"conforms": bool(conforms), "data": "data/rdf/gdt.ttl", "shapes": "data/rdf/shapes/gdt_shapes.ttl", "triples": len(data),
               "node_shapes": n_shapes, "focus_nodes_by_shape": targets, "violations": sum(by_shape.values()),
               "violations_by_constraint": [{"constraint": k, "count": v, "example_focus_node": examples[k]} for k, v in by_shape.most_common()],
               "warnings": sum(warn.values()),
               "warnings_by_constraint": [{"constraint": k, "count": v, "example_focus_node": warn_ex[k]} for k, v in warn.most_common()],
               "engine": f"pyshacl {pyshacl.__version__} · rdflib {rdflib.__version__}", "inference": "none", "seconds": round(time.time() - t0, 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shacl_report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    report.serialize(OUT / "shacl_report.ttl", format="turtle")
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if conforms else 1


if __name__ == "__main__":
    sys.exit(main())
