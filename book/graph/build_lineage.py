#!/usr/bin/env python3
"""
Regenerate the data block of datahub-lineage.html from lineage-data.yml.

Usage:
    python book/graph/build_lineage.py            # validate and regenerate
    python book/graph/build_lineage.py --check    # validate only, write nothing
    python book/graph/build_lineage.py --summary  # also print a Markdown summary
    python book/graph/build_lineage.py --verify   # fetch every reference first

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
KINDS = {"raw", "product", "gaia"}
EVIDENCE = {"code", "description", "docs", "uncertain"}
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


def with_code_refs(data):
    """Give each gaia-cli code edge a ref to its module at the pinned commit."""
    refs = {r["id"]: r for r in data.get("refs", [])}
    edges = []
    for e in data["edges"]:
        if len(e) == 4 and e[3] == "code":
            module = e[1].split("/")[0].replace("-", "_")
            rid = f"gaia-{module}"
            refs.setdefault(rid, {"id": rid, "url": f"{GAIA_CLI}{module}.py", "expect": [CODE_SOURCE[module]]})
            e = [*e, rid]
        edges.append(e)
    return {**data, "edges": edges, "refs": list(refs.values())}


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
    for s, t, *_ in edges:
        out.setdefault(s, []).append(t)
    seen, stack = set(), [start]
    while stack:
        for t in out.get(stack.pop(), []):
            if t not in seen:
                seen.add(t)
                stack.append(t)
    return seen


def validate(data):
    errors = []
    nodes = {n["id"]: n for n in data["nodes"]}
    if len(nodes) != len(data["nodes"]):
        errors.append("duplicate node ids")
    for n in data["nodes"]:
        if n.get("kind") not in KINDS:
            errors.append(f"{n['id']}: kind must be one of {sorted(KINDS)}")
    targets = set()
    for e in data["edges"]:
        if len(e) not in (4, 5):
            errors.append(f"edge {e}: want [from, to, processing, evidence, ref]")
            continue
        s, t, _, ev = e[:4]
        for end in (s, t):
            if end not in nodes:
                errors.append(f"edge {s} -> {t}: unknown node {end}")
        if ev not in EVIDENCE:
            errors.append(f"edge {s} -> {t}: evidence must be one of {sorted(EVIDENCE)}")
        if t in nodes and nodes[t]["kind"] == "gaia" and ev != "code":
            errors.append(f"edge {s} -> {t}: edges into gaia groups are code")
        targets.add(t)
    if errors:
        return errors
    for i, n in nodes.items():
        if n["kind"] != "raw" and i not in targets:
            errors.append(f"{i}: no inputs")
        if i in downstream(data["edges"], i):
            errors.append(f"{i}: on a cycle")
    used = {e[0] for e in data["edges"]} | targets
    errors += [
        f"{i}: not on any edge" for i, n in nodes.items() if i not in used and not n.get("unstaged")
    ]
    for g in (i for i, n in nodes.items() if n["kind"] == "gaia"):
        if not any(g in downstream(data["edges"], r) for r, n in nodes.items() if n["kind"] == "raw"):
            errors.append(f"{g}: no raw source")
    orgs = {o["key"]: o for o in data.get("orgs", [])}
    for o in orgs.values():
        if o.get("role") not in {"funder", "operator", "host"}:
            errors.append(f"org {o['key']}: role must be funder, operator or host")
        if o.get("role") == "host" and o.get("kind") not in {"cloud", "onprem"}:
            errors.append(f"org {o['key']}: a host's kind is cloud or onprem")
    for i, n in nodes.items():
        errors += [f"{i}: unknown org {k}" for k in n.get("orgs", []) if k not in orgs]
        if n["kind"] == "raw" and not n.get("archive"):
            errors.append(f"{i}: raw sources name their archive")
    refs = {r["id"] for r in data.get("refs", [])}
    for e in data["edges"]:
        if len(e) == 5 and e[4] not in refs:
            errors.append(f"edge {e[0]} -> {e[1]}: unknown ref {e[4]}")
        if len(e) == 4 and e[3] != "code":
            errors.append(f"edge {e[0]} -> {e[1]}: needs a ref")
    for i, n in nodes.items():
        if n["kind"] == "raw" and n.get("ref") not in refs:
            errors.append(f"{i}: raw sources need a ref for their archive")
    for gap in data.get("gaps", []):
        if set(gap) != {"where", "what", "fix"}:
            errors.append(f"gap {gap}: want where, what, fix")
    return errors


def summary(data):
    nodes = {n["id"]: n for n in data["nodes"]}
    kinds = [n["kind"] for n in data["nodes"]]
    ev = [e[3] for e in data["edges"]]
    rows = []
    for r, n in nodes.items():
        if n["kind"] == "raw":
            reach = sorted(t for t in downstream(data["edges"], r) if nodes[t]["kind"] == "gaia")
            rows.append((len(reach), n["label"], ", ".join(reach)))
    rows.sort(key=lambda x: (-x[0], x[1]))
    out = [
        "| nodes | raw | product | gaia | edges | code | description | docs | uncertain | gaps |",
        "|---|---|---|---|---|---|---|---|---|---|",
        f"| {len(kinds)} | {kinds.count('raw')} | {kinds.count('product')} | {kinds.count('gaia')} "
        f"| {len(ev)} | {ev.count('code')} | {ev.count('description')} | {ev.count('docs')} "
        f"| {ev.count('uncertain')} | {len(data.get('gaps', []))} |",
        "",
        "| raw source | gaia groups reached |",
        "|---|---|",
        *[f"| {lab} | {k}: {reach} |" for k, lab, reach in rows],
    ]
    return "\n".join(out)


def main(argv):
    data = with_code_refs(load())
    errors = validate(data)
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
            {**{k: data.get(k, []) for k in ("orgs", "refs", "nodes", "edges", "gaps")}, "verify": checks}, ensure_ascii=False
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
