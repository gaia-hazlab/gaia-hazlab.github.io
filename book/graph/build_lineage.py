#!/usr/bin/env python3
"""
Regenerate the data block of datahub-lineage.html from lineage-data.yml.

Usage:
    python book/graph/build_lineage.py            # validate and regenerate
    python book/graph/build_lineage.py --check    # validate only, write nothing
    python book/graph/build_lineage.py --summary  # also print a Markdown summary
    python book/graph/build_lineage.py --verify   # fetch every reference first
    python book/graph/build_lineage.py --strict   # also fail on warnings (cards missing)

--verify fetches each reference url and checks that its `expect` phrases are on
the page, writing the result to lineage-verify.json, which the page shows.

Only the region between /*__DATA_START__*/ and /*__DATA_END__*/ and the
"last updated" date are rewritten.
"""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
YAML = HERE / "lineage-data.yml"
HTML = HERE / "datahub-lineage.html"
VERIFY = HERE / "lineage-verify.json"
GAIA_CLI = (
    "https://github.com/gaia-hazlab/gaia-cli/blob/"
    "1830ac3c67a570159fcbb957c4236200af4ebecd/src/gaia_cli/datasets/"
)
KINDS = {"raw", "product", "gaia", "field", "static", "hazard"}
EVIDENCE = {"code", "description", "docs", "uncertain", "twin", "planned", "prior"}
# Strength of a field -> hazard edge (lineage-audit.md §6b): expert prior until computed.
ATTR = {"H", "M", "L"}
STATUS = {"planned", "provisional"}
# Card vocabularies (lineage-audit.md §2 and §5).
GEOMETRY = {"point", "profile", "swath", "image", "radar-volume", "point-cloud", "path", "polygon"}
UCLASS = {
    "conversion", "qc-filter", "aggregation", "resample", "clip", "mosaic", "interpolation",
    "retrieval", "assimilation", "ml-prediction", "ml-classification", "classification",
    "layer-drop",
}
SENSOR_FIELDS = (
    "geometry", "measures", "support", "posting", "sampling", "depth", "accuracy",
    "native_sigma", "uncertainty", "refs",
)
METHOD_FIELDS = ("class", "algorithm", "code", "docs", "native_sigma", "posting")
FIELD_FIELDS = ("quantity", "grid", "native_sigma", "code")
HAZARD_FIELDS = ("trigger", "scope")
# Mapping-form edge keys; `p` and `ev` are short for processing and evidence.
EDGE_KEYS = {"from", "to", "p", "ev", "ref", "uclass", "region", "adds", "drops", "reader", "attr"}
PINNED = re.compile(r"github\.com/[^/]+/[^/]+/blob/[0-9a-f]{40}/")
READER = re.compile(r"^(gaia-cli:[\w/-]+|twin:\S+)$")
DATA_RE = re.compile(r"/\*__DATA_START__\*/.*?/\*__DATA_END__\*/", re.S)
DATE_RE = re.compile(r"last updated \d{4}-\d{2}-\d{2}")


def load():
    import yaml  # pyyaml

    with open(YAML, encoding="utf-8") as f:
        return yaml.safe_load(f)


# What each gaia-cli module must name for its code edge to count as verified:
# the upstream service, collection or product it reads.
CODE_SOURCE = {
    "synoptic": "api.synopticdata.com", "nrcs": "wcc.sc.egov.usda.gov",
    "neon_soil": "data.neonscience.org", "neon_soil_properties": "DP1.00096",
    "prism": "PRISM", "hrrr": "dynamical", "stage4": "Stage IV", "era5": "ERA5",
    "nlcd": "NLCD", "dem": "Copernicus", "soil": "SOLUS100", "burn_severity": "BAER",
    "sentinel1_rtc": "sentinel-1-rtc", "sentinel2": "sentinel-2-l2a",
    "opera_rtc": "OPERA_L2_RTC-S1", "nisar_gcov": "GCOV", "nisar_sme2": "SME2",
    "smap": "SPL3SMP_E", "smap_l4": "SPL4SMGP", "seismic": "FDSN", "infrasound": "FDSN",
}


def normalise(data):
    """Turn every edge, list or mapping, into one mapping {from, to, p, ev, ref, ...}.

    A list edge is [from, to, processing, evidence] or [..., ref], optionally ending
    in a mapping of extra keys ({uclass: clip}). Malformed edges are kept as
    {"bad": edge} for validate() to report.
    """
    edges = []
    for e in data.get("edges", []):
        extra = e[-1] if isinstance(e, list) and e and isinstance(e[-1], dict) else None
        core = e[:-1] if extra is not None else e
        if isinstance(e, list) and len(core) in (4, 5):
            edges.append({**dict(zip(("from", "to", "p", "ev", "ref"), core)), **(extra or {})})
        elif isinstance(e, dict):
            edges.append(dict(e))
        else:
            edges.append({"bad": e})
    return {**data, "edges": edges}


def with_code_refs(data):
    """Give each gaia-cli code edge a ref to its module at the pinned commit."""
    refs = {r["id"]: r for r in data.get("refs", [])}
    edges = []
    for e in data["edges"]:
        if e.get("ev") == "code" and not e.get("ref") and "bad" not in e:
            module = e["to"].split("/")[0].replace("-", "_")
            rid = f"gaia-{module}"
            if module in CODE_SOURCE:
                refs.setdefault(rid, {"id": rid, "url": f"{GAIA_CLI}{module}.py", "expect": [CODE_SOURCE[module]]})
                e = {**e, "ref": rid}
        edges.append(e)
    return {**data, "edges": edges, "refs": list(refs.values())}


def page_edges(edges):
    """Edges as the page reads them: [from, to, processing, evidence, ref, extras]."""
    out = []
    for e in edges:
        extras = {k: v for k, v in e.items() if k not in ("from", "to", "p", "ev", "ref")}
        out.append([e["from"], e["to"], e.get("p"), e.get("ev"), e.get("ref"), *([extras] if extras else [])])
    return out


def fetch_text(url):
    """(HTTP status, page text) for *url*; PDFs through pdftotext."""
    import subprocess
    import urllib.error
    import urllib.request

    raw = url.replace("https://github.com/", "https://raw.githubusercontent.com/").replace("/blob/", "/", 1) if "github.com/" in url and "/blob/" in url else url
    req = urllib.request.Request(raw, headers={"User-Agent": "Mozilla/5.0 (gaia-hazlab lineage check)"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            body, status, ctype = r.read(), r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # timeouts, DNS, TLS
        return f"error: {type(e).__name__}", ""
    if "pdf" in ctype or raw.lower().endswith(".pdf"):
        out = subprocess.run(["pdftotext", "-", "-"], input=body, capture_output=True)
        return status, out.stdout.decode("utf-8", "replace")
    text = body.decode("utf-8", "replace")
    return status, re.sub(r"<[^>]+>", " ", text)


def verify(data):
    """Check every reference; returns {checked, refs: {id: result}}."""
    results = {}
    for r in data["refs"]:
        status, text = fetch_text(r["url"])
        low = re.sub(r"\s+", " ", text).lower()
        missing = [x for x in r.get("expect", []) if x.lower() not in low]
        if status == 200:
            state = "verified" if not missing else "phrase missing"
        elif status in (401, 403, 429):
            state = "blocked"
        elif isinstance(status, str) or status >= 500:
            state = "unavailable"
        else:
            state = "broken"
        results[r["id"]] = {"state": state, "http": status, "missing": missing if status == 200 else []}
        print(f"{state:15s} {status!s:>5}  {r['id']}" + (f"  missing: {missing}" if status == 200 and missing else ""), file=sys.stderr)
    return {"checked": f"{datetime.date.today():%Y-%m-%d}", "refs": results}


def downstream(edges, start):
    out = {}
    for e in edges:
        out.setdefault(e["from"], []).append(e["to"])
    seen, stack = set(), [start]
    while stack:
        for t in out.get(stack.pop(), []):
            if t not in seen:
                seen.add(t)
                stack.append(t)
    return seen


def upstream(edges, start):
    inc = {}
    for e in edges:
        inc.setdefault(e["to"], []).append(e["from"])
    seen, stack = set(), [start]
    while stack:
        for f in inc.get(stack.pop(), []):
            if f not in seen:
                seen.add(f)
                stack.append(f)
    return seen


def raw_roots(data, node):
    """Raw sources upstream of *node* (itself if raw)."""
    nodes = {n["id"]: n for n in data["nodes"]}
    return {r for r in upstream(data["edges"], node) | {node} if nodes[r]["kind"] == "raw"}


def shared_roots(data, a, b):
    """Raw sources that a and b share. A root shared through `overlaps` counts too:
    weather-stations and rain-gauges both hold COOP, so one on each side is shared."""
    nodes = {n["id"]: n for n in data["nodes"]}
    ov = {}
    for i, n in nodes.items():
        for o in n.get("overlaps", []):
            ov.setdefault(i, set()).add(o)
            ov.setdefault(o, set()).add(i)
    ra, rb = raw_roots(data, a), raw_roots(data, b)
    return {r for r in ra if r in rb or ov.get(r, set()) & rb} | {r for r in rb if ov.get(r, set()) & ra}


def validate(data):
    errors = []
    nodes = {n["id"]: n for n in data["nodes"]}
    if len(nodes) != len(data["nodes"]):
        errors.append("duplicate node ids")
    for n in data["nodes"]:
        if n.get("kind") not in KINDS:
            errors.append(f"{n['id']}: kind must be one of {sorted(KINDS)}")
        if "status" in n and n["status"] not in STATUS:
            errors.append(f"{n['id']}: status must be one of {sorted(STATUS)}")
    targets = set()
    for e in data["edges"]:
        if "bad" in e:
            errors.append(f"edge {e['bad']}: want [from, to, processing, evidence, ref] or a mapping")
            continue
        s, t, ev = e.get("from"), e.get("to"), e.get("ev")
        if set(e) - EDGE_KEYS:
            errors.append(f"edge {s} -> {t}: unknown keys {sorted(set(e) - EDGE_KEYS)}")
        for end in (s, t):
            if end not in nodes:
                errors.append(f"edge {s} -> {t}: unknown node {end}")
        if ev not in EVIDENCE:
            errors.append(f"edge {s} -> {t}: evidence must be one of {sorted(EVIDENCE)}")
        if t in nodes and nodes[t]["kind"] == "gaia" and ev != "code":
            errors.append(f"edge {s} -> {t}: edges into gaia groups are code")
        if t in nodes and nodes[t]["kind"] == "field" and ev not in ("twin", "planned"):
            errors.append(f"edge {s} -> {t}: edges into field nodes are twin or planned")
        into_hazard = t in nodes and nodes[t]["kind"] == "hazard"
        if into_hazard and ev not in ("prior", "planned"):
            errors.append(f"edge {s} -> {t}: edges into hazard nodes are prior or planned")
        if into_hazard and s in nodes and nodes[s]["kind"] not in ("raw", "field", "static", "hazard"):
            errors.append(f"edge {s} -> {t}: hazards take fields, static layers, raw sources or hazards")
        if into_hazard and e.get("attr") not in ATTR:
            errors.append(f"edge {s} -> {t}: a hazard edge needs attr H, M or L")
        if not into_hazard and ev == "prior":
            errors.append(f"edge {s} -> {t}: prior evidence is only for edges into hazards")
        if "attr" in e and not into_hazard:
            errors.append(f"edge {s} -> {t}: attr is only for edges into hazards")
        if "uclass" in e and e["uclass"] not in UCLASS:
            errors.append(f"edge {s} -> {t}: uclass must be one of {sorted(UCLASS)}")
        if "reader" in e and not READER.match(str(e["reader"])):
            errors.append(f"edge {s} -> {t}: reader is gaia-cli:<group> or twin:<path>")
        targets.add(t)
    if errors:
        return errors
    for i, n in nodes.items():
        if n["kind"] != "raw" and i not in targets:
            errors.append(f"{i}: no inputs")
        if i in downstream(data["edges"], i):
            errors.append(f"{i}: on a cycle")
    used = {e["from"] for e in data["edges"]} | targets
    errors += [
        f"{i}: not on any edge" for i, n in nodes.items() if i not in used and not n.get("unstaged")
    ]
    for g in (i for i, n in nodes.items() if n["kind"] in ("gaia", "field", "static", "hazard")):
        if not any(g in downstream(data["edges"], r) for r, n in nodes.items() if n["kind"] == "raw"):
            errors.append(f"{g}: no raw source")
    for i, n in nodes.items():
        if n["kind"] == "field":
            ins = [e for e in data["edges"] if e["to"] == i]
            if not any(e["ev"] == "twin" for e in ins) and n.get("status") != "planned":
                errors.append(f"{i}: a field node needs a twin input or status: planned")
    orgs = {o["key"]: o for o in data.get("orgs", [])}
    for o in orgs.values():
        if o.get("role") not in {"funder", "operator", "host"}:
            errors.append(f"org {o['key']}: role must be funder, operator or host")
        if o.get("role") == "host" and o.get("kind") not in {"cloud", "onprem"}:
            errors.append(f"org {o['key']}: a host's kind is cloud or onprem")
    for i, n in nodes.items():
        for o in n.get("overlaps", []):
            if n["kind"] != "raw" or nodes.get(o, {}).get("kind") != "raw":
                errors.append(f"{i}: overlaps links raw nodes only ({o})")
    for i, n in nodes.items():
        errors += [f"{i}: unknown org {k}" for k in n.get("orgs", []) if k not in orgs]
        if n["kind"] == "raw" and not n.get("archive"):
            errors.append(f"{i}: raw sources name their archive")
    refs = {r["id"]: r for r in data.get("refs", [])}
    for e in data["edges"]:
        s, t, ref = e["from"], e["to"], e.get("ref")
        if ref and ref not in refs:
            errors.append(f"edge {s} -> {t}: unknown ref {ref}")
        if not ref and e["ev"] not in ("code", "prior"):
            errors.append(f"edge {s} -> {t}: needs a ref")
        if e["ev"] == "twin" and not (ref in refs and PINNED.search(refs[ref]["url"])):
            errors.append(f"edge {s} -> {t}: a twin edge needs a ref to a file at a pinned commit")
    for i, n in nodes.items():
        if n["kind"] == "raw" and n.get("ref") not in refs:
            errors.append(f"{i}: raw sources need a ref for their archive")
    errors += cards(nodes, refs)
    for gap in data.get("gaps", []):
        if set(gap) != {"where", "what", "fix"}:
            errors.append(f"gap {gap}: want where, what, fix")
    return errors


def cards(nodes, refs):
    """Check the sensor, method, field and hazard blocks that are present."""
    errors = []
    for i, n in nodes.items():
        for block, kinds in (("sensor", ("raw",)), ("method", ("product",)),
                             ("field", ("field", "static")), ("hazard", ("hazard",))):
            if block in n and n["kind"] not in kinds:
                errors.append(f"{i}: a {block} block belongs on {' or '.join(kinds)} nodes")
        if n["kind"] in ("field", "static") and not isinstance(n.get("field"), dict):
            errors.append(f"{i}: {n['kind']} nodes need a field block")
        if n["kind"] == "hazard" and not isinstance(n.get("hazard"), dict):
            errors.append(f"{i}: hazard nodes need a hazard block")
        sensor, method, field, hazard = n.get("sensor"), n.get("method"), n.get("field"), n.get("hazard")
        if isinstance(sensor, dict):
            errors += [f"{i}: sensor.{f} missing (write \"unknown\")" for f in SENSOR_FIELDS if f not in sensor]
            if sensor.get("geometry") not in GEOMETRY | {"unknown", None}:
                errors.append(f"{i}: sensor.geometry must be one of {sorted(GEOMETRY)}")
            errors += [f"{i}: unknown ref {r}" for r in sensor.get("refs") or [] if r not in refs]
        if isinstance(method, dict):
            errors += [f"{i}: method.{f} missing (write \"unknown\")" for f in METHOD_FIELDS if f not in method]
            classes = method.get("class")
            for c in classes if isinstance(classes, list) else [classes]:
                if c not in UCLASS | {"unknown", None}:
                    errors.append(f"{i}: method.class {c} must be one of {sorted(UCLASS)}")
            code = method.get("code")
            if "code" in method and not (isinstance(code, dict) and {"url", "open"} <= set(code)):
                errors.append(f"{i}: method.code is {{url, open}}")
            errors += [f"{i}: unknown ref {r}" for r in method.get("docs") or [] if r not in refs]
        if isinstance(field, dict):
            errors += [f"{i}: field.{f} missing" for f in FIELD_FIELDS if f not in field]
        if isinstance(hazard, dict):
            errors += [f"{i}: hazard.{f} missing" for f in HAZARD_FIELDS if f not in hazard]
    return errors


def warnings(data):
    """Incomplete work: errors only under --strict."""
    return [f"{n['id']}: raw node without a sensor card" for n in data["nodes"]
            if n["kind"] == "raw" and "sensor" not in n]


def complete(block, fields):
    return isinstance(block, dict) and all(block.get(f) not in (None, "", [], "unknown") for f in fields)


def summary(data):
    nodes = {n["id"]: n for n in data["nodes"]}
    kinds = [n["kind"] for n in data["nodes"]]
    ev = [e["ev"] for e in data["edges"]]
    rows = []
    for r, n in nodes.items():
        if n["kind"] == "raw":
            reach = sorted(t for t in downstream(data["edges"], r) if nodes[t]["kind"] == "gaia")
            rows.append((len(reach), n["label"], ", ".join(reach)))
    rows.sort(key=lambda x: (-x[0], x[1]))
    out = [
        "| nodes | raw | product | gaia | field | static | hazard | edges | code | description | docs "
        "| uncertain | twin | planned | prior | gaps |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        f"| {len(kinds)} | {kinds.count('raw')} | {kinds.count('product')} | {kinds.count('gaia')} "
        f"| {kinds.count('field')} | {kinds.count('static')} | {kinds.count('hazard')} | {len(ev)} "
        f"| {ev.count('code')} | {ev.count('description')} | {ev.count('docs')} | {ev.count('uncertain')} "
        f"| {ev.count('twin')} | {ev.count('planned')} | {ev.count('prior')} "
        f"| {len(data.get('gaps', []))} |",
        "",
        "| card | nodes | complete | share |",
        "|---|---|---|---|",
        *[
            f"| {block} | {len(ns)} | {done} | {done / len(ns):.0%} |"
            for block, kind, fields in (
                ("sensor", "raw", SENSOR_FIELDS), ("method", "product", METHOD_FIELDS),
                ("field", "field", FIELD_FIELDS), ("hazard", "hazard", HAZARD_FIELDS),
            )
            if (ns := [n for n in nodes.values() if n["kind"] == kind])
            and ((done := sum(complete(n.get(block), fields) for n in ns)) or True)
        ],
        "",
        "| uclass | edges |",
        "|---|---|",
        *[f"| {u} | {c} |" for u, c in sorted(uclasses(data["edges"]).items(), key=lambda x: (-x[1], x[0]))],
        "",
        "| raw source | gaia groups reached |",
        "|---|---|",
        *[f"| {lab} | {k}: {reach} |" for k, lab, reach in rows],
        "",
        "| field, layer or hazard | raw sources that reach it |",
        "|---|---|",
        *[
            f"| {n['label']} | {len(rs)}: {', '.join(sorted(nodes[r]['label'] for r in rs))} |"
            for n in data["nodes"] if n["kind"] in ("field", "static", "hazard")
            for rs in [raw_roots(data, n["id"])]
        ],
    ]
    return "\n".join(out)


def uclasses(edges):
    out = {}
    for e in edges:
        u = e.get("uclass", "(none)")
        out[u] = out.get(u, 0) + 1
    return out


def main(argv):
    data = with_code_refs(normalise(load()))
    errors = validate(data)
    warns = warnings(data) if not errors else []
    if "--strict" in argv:
        errors, warns = errors + warns, []
    for w in warns:
        print(f"warning: {w}", file=sys.stderr)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if errors:
        return 1
    if "--verify" in argv and not errors:
        VERIFY.write_text(json.dumps(verify(data), indent=1) + "\n", encoding="utf-8")
    checks = json.loads(VERIFY.read_text(encoding="utf-8")) if VERIFY.exists() else {}
    if "--check" not in argv:
        html = HTML.read_text(encoding="utf-8")
        block = "/*__DATA_START__*/" + json.dumps(
            {**{k: data.get(k, []) for k in ("orgs", "refs", "nodes", "gaps")},
             "edges": page_edges(data["edges"]), "verify": checks}, ensure_ascii=False
        ) + "/*__DATA_END__*/"
        html, n = DATA_RE.subn(lambda _: block, html)
        if n != 1:
            print("error: data markers not found in the HTML", file=sys.stderr)
            return 1
        html = DATE_RE.sub(f"last updated {datetime.date.today():%Y-%m-%d}", html)
        HTML.write_text(html, encoding="utf-8")
    if "--summary" in argv:
        print(summary(data))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
