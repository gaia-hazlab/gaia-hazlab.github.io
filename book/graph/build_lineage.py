#!/usr/bin/env python3
"""
Regenerate the data block of datahub-lineage.html from lineage-data.yml.

Usage:
    python book/graph/build_lineage.py            # validate and regenerate
    python book/graph/build_lineage.py --check    # validate only, write nothing
    python book/graph/build_lineage.py --summary  # also print a Markdown summary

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
KINDS = {"raw", "product", "gaia"}
EVIDENCE = {"code", "description", "docs", "uncertain"}
DATA_RE = re.compile(r"/\*__DATA_START__\*/.*?/\*__DATA_END__\*/", re.S)
DATE_RE = re.compile(r"last updated \d{4}-\d{2}-\d{2}")


def load():
    import yaml  # pyyaml

    with open(YAML, encoding="utf-8") as f:
        return yaml.safe_load(f)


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
        if len(e) != 4:
            errors.append(f"edge {e}: want [from, to, processing, evidence]")
            continue
        s, t, _, ev = e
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
    errors += [f"{i}: not on any edge" for i in nodes if i not in used]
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
    data = load()
    errors = validate(data)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if errors:
        return 1
    if "--check" not in argv:
        html = HTML.read_text(encoding="utf-8")
        block = "/*__DATA_START__*/" + json.dumps(
            {k: data.get(k, []) for k in ("orgs", "nodes", "edges", "gaps")}, ensure_ascii=False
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
