# Claude Code prompts: lineage audit, sensor cards, state column, attribution

Run these in order. Each one is self-contained: paste it into Claude Code from the named repo
root. P0–P5 are in `gaia-hazlab.github.io`, P6 in `gaia-cli`, P7 in `gwl-space-time-smooth`.
Every prompt works on a branch and ends with a PR. Nothing goes to `main`.

Before P0, put `lineage-audit.md` in `gaia-hazlab.github.io/book/graph/`. The prompts read it
and call it "the audit".

---

## P0: Verification pass on the audit (no graph edits)

```text
Repo: gaia-hazlab.github.io. Branch: lineage-audit (create from main).
Read AGENTS.md, book/graph/lineage-data.yml, book/graph/build_lineage.py and book/graph/lineage-audit.md ("the audit").

Goal: make every fact in the audit checkable before anything goes into the YAML.
1. For every item marked ⚠ in the audit (§1, §3, §4, §7), find a primary source: producer docs, ATBD, CMR record, product user guide, or the code at a pinned commit. Record the URL plus 1–3 short `expect` phrases that appear verbatim on the page, in the same format as `refs:` in lineage-data.yml.
2. Change each item to ✓ (confirmed), ✗ (wrong, with the correction) or ? (no primary source found; say what you tried). Never upgrade to ✓ from memory or from a secondary blog.
3. Priority items: NWRFC's Stage IV method (Mountain Mapper or not, hourly vs 6-hourly); the SPL3SMP_E v006 baseline algorithm; whether SPL4SMGP or SPL4SMAU ships the ensemble error fields; OPERA RTC-S1 code repository and posting; NISAR GCOV look-count / mask layers; HRRR precipitation forecast hour in the dynamical.org analysis dataset; the gaia-cli PRISM grid (800 m) vs the twin's 4 km; SNOTEL/SCAN probe depths; which Sentinel-1 and Sentinel-2 units are flying now.
4. Add a §10 "Verification log" to the audit: item → status → ref id → URL → expect phrases.
Constraints: edit only lineage-audit.md. Do not touch lineage-data.yml, the HTML or the builder. Run `pixi run spellcheck`.
Done when: no ⚠ remains (every item is ✓, ✗ or ?), and the verification log lists every ref you added. Open a draft PR titled "lineage audit: verification pass".
```

---

## P1: Schema extension and validator

```text
Repo: gaia-hazlab.github.io, branch lineage-audit. Read the audit §2 and §5.

Extend book/graph/lineage-data.yml and book/graph/build_lineage.py, keeping backward compatibility (the current YAML must still validate unchanged).
1. Add optional node blocks: `sensor` (raw nodes: geometry, measures, support, posting, sampling, depth, accuracy, native_sigma, uncertainty[], refs[]), `method` (product nodes: class, algorithm, code{url, open}, docs[], native_sigma, posting), and `state` (new kind `state`: quantity, grid, native_sigma, code). Allowed values: geometry ∈ {point, profile, swath, image, radar-volume, point-cloud, path, polygon}; method.class and edge uclass come from the audit §5 table, including the `layer-drop` flag.
2. Accept edges either as the current list form or as a mapping {from, to, p, ev, ref, uclass, region, adds, drops, reader}. Normalise both to one internal form before validation and before the JSON is written into the HTML.
3. Add evidence values `twin` (code in gwl-space-time-smooth at a pinned commit) and `planned` (documented, synthetic or closed-loop only). Rules: edges into `state` nodes must be `twin` or `planned`; every state node needs at least one `twin` input or `status: planned`; a `twin` edge needs a ref to a file at a pinned commit; every ref id used in sensor/method blocks must exist.
4. Raw nodes must carry a `sensor` block (fields may be "unknown", not missing). Make this a warning now, behind `--strict` as an error, so P2 can fill the cards in.
5. Update the header comment of lineage-data.yml to document the new fields. Update --summary to report the share of cards that are complete and the edges by uclass.
6. Add tests (pytest, no network) under book/graph/tests/ covering: the old YAML validates; a minimal YAML with each new block validates; each new rule fails on a crafted bad input.
Constraints: smallest change; no reformatting of existing YAML entries; do not edit the HTML yet beyond what the builder rewrites inside the DATA markers.
Done when: `python book/graph/build_lineage.py --check` passes on the current data, the tests pass, and `--strict` lists exactly the raw nodes without cards. Push to the PR.
```

---

## P2: Sensor cards for every raw node

```text
Repo: gaia-hazlab.github.io, branch lineage-audit. Read the audit §3 and its verification log (§10).

Fill the `sensor` block for every raw node in book/graph/lineage-data.yml, plus the new raw nodes nwis-wells, vs-profiles and wa-dnr-geology (their edges come in P4; mark them `unstaged: true` for now).
Rules:
- Keep the sensor-native support (what one sample integrates) separate from the product posting. For example, SMAP: ~40 km footprint vs 9 km posting; NEXRAD: gate × beam width, which grows with range.
- `uncertainty` lists the 3–6 dominant sources, most important first, written for our region (PNW). Examples: SMAP VWC flag over conifer forest; NEXRAD beam blockage in the Cascades; SNOTEL high-elevation siting.
- `native_sigma` names the actual layer or field shipped with the data (e.g. Copernicus HEM, NEON expanded uncertainty), or "none (flags only)".
- Every number needs a ref in `refs:` with expect phrases. Reuse the refs from the P0 log. If a value cannot be sourced, write "unknown" and add a `gaps:` entry. Do not guess.
- One line per value; ≤ 80 characters per field, because it is shown in a hover card.
Then run `python book/graph/build_lineage.py --verify --summary` and fix every "phrase missing" or "broken" result that comes from your refs.
Done when: `--strict` passes for raw nodes, `--verify` shows no new broken refs, and the summary reports 100 % of raw cards complete. Push.
```

---

## P3: Method cards, edge classes and audit corrections

```text
Repo: gaia-hazlab.github.io, branch lineage-audit. Read the audit §1 (F1–F13), §4 and §5.

1. Add a `method` block to every product node: class, algorithm (one line), code (open-source repo URL if one exists, else {url: null, open: false} plus the ATBD or method paper in docs), native_sigma (a named layer or "none"), posting.
   Deep-dive targets with public code: NISAR GCOV (isce3), OPERA RTC-S1 (opera-adt/RTC), SMAP L4 (GEOSldas), HRRR (WRF-ARW + GSI). For closed producers (PRISM, Stage IV/MRMS, ERA5/IFS, SOLUS, NLCD, Catalyst RTC), cite the ATBD, user guide or method paper. Do not claim code is public unless you have opened the repo.
2. Give every edge a `uclass`, and `adds`/`drops` where they matter. In particular, mark the gaia-cli edges that drop shipped uncertainty as `layer-drop` (soil/solus100: _l/_h/_rpi and depths below 0 cm; dem/cop30: HEM; nlcd: confidence; smap-l4: error fields if the P0 log confirms they exist).
3. Apply the audit corrections, each with its ref:
   F1: copernicus-glo30 → nisar-gcov-l2 becomes `docs`; remove the NISAR DEM gap.
   F2: add product node `prism-normals` (PRISM monthly climatology). Add edges weather-stations and snotel-scan → prism-normals, and prism-normals → stage4-qpe ("Mountain Mapper climatology, western RFCs"). Set `region` on nexrad → stage4-qpe. Use evidence `uncertain` if P0 did not confirm NWRFC practice.
   F3: add `region` support only; no new edge.
   F4: add a gap: PRISM version or retrieval date is not recorded per staged day.
   F5: note on copernicus-glo30 that it is a DSM (canopy and buildings), EGM2008.
   F7: add a gap: the twin reads PRISM, SMAP, Stage IV, SNOTEL and NWIS with its own fetchers, not gaia-cli stores; versions are not pinned between them; PRISM resolution disagrees (800 m vs 4 km), unless P0 resolved it.
   F10–F13: put these on the relevant cards as `uncertainty` items or notes.
   F14: COOP is listed under both weather-stations and rain-gauges, so shared roots are undercounted. Split station nodes by network (ASOS, COOP, RAWS, HADS, mesonets) and re-point the edges to the networks each producer actually uses. If that is too much for now, add `overlaps: [rain-gauges]` on weather-stations and make the shared-root computation honour it.
4. Update the audit §1 "Fix" column to point to the commit that applied each fix.
Done when: every product node has a method block, every edge has a uclass, --check / --strict / --verify are clean for your refs, and the gaps table reflects F4 and F7. Push.
```

---

## P4: The hydro-mechanical state column

```text
Repo: gaia-hazlab.github.io, branch lineage-audit. Read the audit §6. Source of truth for the twin: gaia-hazlab/gwl-space-time-smooth at commit 29ab772 (docs/twin/sensors.qmd, docs/twin/physics.qmd, src/models/soil_state_enkf.py, water_budget.py, soil_hydraulics.py, near_surface_mechanics.py, dvv_coupling.py, src/data/fetch_vs30.py). Read those files before writing anything.

1. Add state nodes sm-rootzone, water-table and vs-near-surface, each with a `state` block (quantity, grid, native_sigma, code at the pinned commit). Add surface-water only if the user has answered audit §8 Q1 with yes; otherwise leave it out and keep the question in §8.
2. Add the new upstream nodes: nwis-wells (raw, archive USGS NWIS), vs-profiles (raw) → pnw-svm (product; Grant, Wirth & Stone 2025, USGS Cascadia velocity model release), and wa-dnr-geology (raw, WA Geological Survey). Give each a sensor or method card per P2/P3 rules.
3. Add the edges listed in audit §6, each with evidence `twin` or `planned`, a ref to the exact twin file at 29ab772, the transformation in `p` (e.g. "Saxton–Rawls PTF → θwp, θfc, θsat, Ksat", "serial EnSRF, σ=0.03, 15 km localization", "Wald–Allen slope → Vs30 (fallback)"), and `reader` (`gaia-cli:<group>` or `twin:<fetcher path>`). Where the twin reads its own copy of an upstream product, draw the edge from the upstream product node, not the gaia-cli group, and say so in `reader`. Model state → state couplings (sm-rootzone, water-table → vs-near-surface) as edges with uclass `assimilation` or `retrieval` as appropriate.
4. Add `planned` edges: seismic → vs-near-surface ("ambient-noise CCF → dv/v (NoisePy) → petrophysical operator; synthetic only"), smap → sm-rootzone ("tested; excluded: VWC flag over conifer"), and gnss-antennas → sm-rootzone ("GNSS-IR; repo gnssir-earthscope-cloud") only if that repo's README confirms GNSS-IR soil moisture.
5. Keep validation strict: no state edge without a pinned-commit ref.
Done when: --check / --strict pass, every state node traces to at least one raw source, and `--summary` lists the raw sources that reach each state. Push.
```

---

## P5: Page UI: hover cards, fourth column, independence checker

```text
Repo: gaia-hazlab.github.io, branch lineage-audit. File: book/graph/datahub-lineage.html (hand-written JS; data are injected between /*__DATA_START__*/ and /*__DATA_END__*/ by build_lineage.py; do not hand-edit the data block).

1. Layout: four column groups, labelled "raw observations | upstream products | gaia-cli groups | hydro-mechanical state". Force kind=state into the last column, the same way gaia nodes are forced today. Draw state → state edges as arcs on the right side of that column. Use a distinct state colour that passes WCAG AA contrast against the current background.
2. Hover card (desktop: hover; touch: first tap shows the card, second tap selects): a compact card next to the node with label, kind, and then, for raw nodes, geometry · support · posting · sampling · depth · accuracy · top 3 uncertainty sources · native σ. Product nodes show class · algorithm · code (open/closed badge) · native σ. State nodes show quantity · grid · native σ · code. Hide empty fields. Use no external libraries. Keep it keyboard-accessible: the card also appears on focus.
3. Side panel on click: add "Sensor", "Method & software" and "Uncertainty" sections with the full card and ref links (reuse the existing cite()/verify badges). For edges, show uclass, adds, drops, region and reader in the existing "Made from / Used by" list items. Show a "layer dropped" badge where uclass=layer-drop.
4. Independence checker: shift-click (or a "compare" button in the panel) on a second node shows the shared raw roots of the two nodes, the overlap |A∩B|/|A∪B| and the list of shared roots, and highlights only the shared roots.
5. New table under "Shared raw sources", called "Uncertainty dropped at ingestion": every layer-drop edge, what was dropped, and the fix (link to the gaia-cli issue/PR if one exists).
6. Attribution overlay (qualitative for now): if an edge has `attr: H|M|L` (add it to the audit §7 expert-prior edges for the three state nodes), selecting a state node sets edge width by H/M/L, with a legend that says "expert prior, not computed". Leave a hook so P7's JSON can replace it with computed shares.
7. Regenerate with `python book/graph/build_lineage.py`. Check the page at 1440 px and 390 px width with screenshots. Fix any overlap, any card that runs off-screen, and any unreadable text. Run `pixi run build-all`, then `pixi run linkcheck` and `pixi run spellcheck`.
Done when: screenshots show all four columns, a hover card for one node of each kind, the compare view for prism vs stage4 (expected shared roots after P3: weather-stations and snotel-scan via prism-normals; more if P3 split the station networks), and the new table. Attach the screenshots to the PR and mark it ready for review.
```

---

## P6: gaia-cli: stage the uncertainty that producers already ship (separate repo)

```text
Repo: gaia-hazlab/gaia-cli. Branch: provenance-uncertainty from main. Read AGENTS.md / CONTRIBUTING if present, src/gaia_cli/datasets/{soil,dem,nlcd,smap_l4,opera_rtc,nisar_gcov,nisar_sme2}.py and their dev/*.md notes.

Producers ship per-pixel uncertainty that gaia-cli currently drops. Stage it next to the value, opt-in only where size matters.
1. soil (SOLUS100): stage all 7 depths (0, 5, 15, 30, 60, 100, 150 cm) and, for each, the _l, _h and _rpi layers alongside _p. Apply the same scalar as _p. Add a `--depths` option (default: all) and a `--uncertainty/--no-uncertainty` flag (default on).
2. dem (cop30): stage HEM (and optionally EDM/FLM masks) from the same tiles. dem/usgs10m: record the source acquisition dates if the VRT exposes them; otherwise record a provenance note.
3. nlcd: stage the Annual NLCD Land Cover Confidence layer. Document the known truncation artifact from the USGS page.
4. smap_l4: stage the ensemble error fields if the product carries them (check SPL4SMGP vs SPL4SMAU first; if they live only in SMAU, add an option to read it). Note in provenance that L4 error estimates are biased low against in situ (Reichle et al. 2019).
5. opera_rtc / nisar_gcov / nisar_sme2: stage the layover/shadow masks, look counts and retrieval quality flags that exist in the products.
6. Update each module's PROVENANCE "processing" string to name the uncertainty layers kept, and add a `gaia:uncertainty` field (layer name → meaning) to the STAC/Zarr metadata.
7. Tests: unit tests with small fixtures or mocks, no network, verifying that the layers are present, named and scaled.
Done when: tests pass, one example config stages SOLUS with PI/RPI for a small AOI (run it if credentials allow; otherwise document the command), and the PR description lists each layer added and its source doc. Then tell me which lineage edges in gaia-hazlab.github.io can lose their `layer-drop` flag.
```

---

## P7: Twin: uncertainty attribution prototype (separate repo)

```text
Repo: gaia-hazlab/gwl-space-time-smooth. Branch: attribution-lineage. Read CLAUDE.md, docs/twin/{sensors,physics}.qmd, src/models/{soil_state_enkf,downscale,attribution}.py, and the audit §7 (fetch it from gaia-hazlab.github.io book/graph/lineage-audit.md on the lineage-audit branch or main).

Build the attribution that the lineage page will display, cheapest estimators first. Use the existing 2025 corridor configuration and the cal2025_nosmap run as the base case.
1. Lineage dependency export: a small script that reads gaia-hazlab.github.io/book/graph/lineage-data.yml (path or URL argument) and writes roots(node) and a shared-root matrix for all gaia, product and state nodes to JSON. Add a helper `independent(a, b, c)` used by any validation or triple-collocation code; make existing scoring scripts warn when they compare products that share roots.
2. Grouped open-loop variance decomposition in soil_state_enkf: groups = {precipitation forcing, temperature/PET forcing, soil hydraulic parameters, drainage/specific yield, initial water table}. Run one ensemble per group with only that group perturbed (same seeds, same members), plus all groups together. Report per state (sm-rootzone, water-table) and per cell class (HAND bins, elevation bins): V_g, S_g = V_g/V_all, and the interaction residual 1 − ΣS_g; flag |residual| > 0.2. Write runs/attribution/variance_groups.json and a figure.
3. Information content: in the serial EnSRF, accumulate the degrees of freedom for signal per observation type (SNOTEL θ, wells, SMAP when enabled), DFS = Σ tr(HK) by type, and write them to the same JSON.
4. Budget correction: in downscale.py, add the covariance term 2·Cov(static, dynamic) to the static/dynamic/downscaling budget. Estimate it by perturbing PRISM consistently in both terms where that is possible. Where SOLUS cannot be rerun, report the bound ±σ_s·σ_d and label it as a bound. Do not silently drop it.
5. Representativeness: compute σ²_rep(v→V) = γ̄(V,V) − γ̄(v,v) for SNOTEL (point → 90 m) and SMAP (40 km footprint → 90 m), using an empirical variogram of the open-loop θ field. Compare with the fixed R values in the filter (0.03, 0.04/0.08 m³/m³) and report the ratio. Do not change R in this PR; propose the change.
6. Shapley effects only if step 2 shows |residual| > 0.2 for some state: compute group Shapley effects with ensemble reuse (≤ 6 groups) and compare with S_g.
7. Export runs/attribution/edge_shares.json keyed by lineage edge (from, to) → share and CI for the three state nodes. Use the lineage edge ids, so that the page's P5 hook can read it.
Constraints: follow the repo's review-loop conventions (CLAUDE.md); no new heavy dependencies; tests for the decomposition identities (shares sum correctly on a linear toy model with known variances; the independence helper on a toy DAG).
Done when: the JSONs and figure exist for the 2025 corridor, the toy-model tests pass, and the PR summarises which groups dominate each state, set against the audit §7 expert-prior table (confirmed, refuted, or inconclusive with CI).
```

---

## P8 (optional): Independent check before merging P5

```text
Repo: gaia-hazlab.github.io, branch lineage-audit. Use a fresh subagent that has not seen this work. Give it only lineage-data.yml and the rendered page.
Task for the subagent: sample 20 facts at random from sensor and method cards and edges (stratify: 8 raw, 8 product, 4 state edges). Check each against its ref URL and the expect phrases, and against the pinned twin commit for state edges. Report each as correct, wrong (with the correction) or unsupported.
Then fix everything reported wrong or unsupported, rerun --verify, and add the report to review-logs/<date>/lineage-audit-check.md.
```
