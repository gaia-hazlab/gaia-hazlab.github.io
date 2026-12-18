# DataHub lineage audit: findings, schema, field and hazard columns, uncertainty attribution

Working notes behind the Claude Code prompts in `claude-code-prompts.md`. Suggested location:
`book/graph/lineage-audit.md`. It is not in the MyST ToC; register it only if it becomes a page.

**Pins (2026-12-16).** Site `gaia-hazlab.github.io@6d10758`. `lineage-data.yml` audited against
`gaia-cli@1830ac3` (branch `neon-soil`); `gaia-cli` main is at `3b2fb42`. Soil twin
`gwl-space-time-smooth@29ab772`, `hydrostate@e7e6f45`, `mechanicalstate@8e1b0b4`.

**Labels.** ✓ means checked on 2026-12-16 against the source listed in §9 or against the code.
⚠ meant it came from memory or a secondary source. The P0 verification pass (§10, 2026-12-16)
replaced every ⚠ with ✓ (confirmed against a primary source), ✗ (wrong; the correction follows
in bold) or ? (no primary source found). Every number that reaches the page needs a `ref` with `expect` phrases, so that
`build_lineage.py --verify` keeps checking it.

---

## 0. Summary

1. **Uncertainty layers may be lost when gaia-cli stages the data (to be verified on staged stores).** SOLUS100 publishes a 95 %
   prediction interval and a relative prediction interval (RPI) for every property and depth ✓.
   `gaia-cli soil` stages only the `_p` layers, and only at 0 cm ✓ (code). The Copernicus DEM
   height-error mask (HEM) ✓ and the Annual NLCD confidence layer ✓ are not staged either. The
   SMAP L4 ensemble error fields exist, but only in SPL4SMAU, not in the SPL4SMGP file gaia-cli
   reads ✓ (§10). These losses are the cheapest fix in the whole audit.
2. **In the PNW, Stage IV and PRISM are not independent.** The western RFCs build QPE with
   Mountain Mapper, which scales PRISM climatology to HADS/MADIS gauges ✓. PRISM daily uses radar
   only east of the Rockies ✓. The graph's `nexrad → stage4` edge therefore overstates radar in
   our region and leaves out a `PRISM → Stage IV` edge.
3. **The twin's uncertainty budget assumes independence that the lineage contradicts.** SOLUS100
   uses PRISM climate covariates and NED/3DEP terrain covariates (already drawn in the graph).
   The twin forces with PRISM and takes HAND, TWI, slope and the Vs30 slope proxy from 3DEP. So
   the static and dynamic errors share roots, and the budget is missing a covariance term.
4. **The field column needs inputs that are not in the graph yet:** NWIS wells, measured Vs
   profiles and the Soil Velocity Model (SVM), WA DNR geology, and a soil-depth source. The
   twin also reads PRISM, SMAP, Stage IV and SNOTEL with its own fetchers, not through gaia-cli
   stores. Edges into the field column must record which code reads each input. A fifth column
   (§6b) links the fields and static layers to landslides, floods, liquefaction and wildfire.
5. **Attribution has to perturb at the roots and edges, not at the products.** Product errors
   are correlated through shared roots, which breaks the independence that Sobol indices assume.
   §7 gives a staged plan: qualitative ranks now, then grouped ensembles in the existing EnKF,
   then Shapley effects for groups that stay dependent.

---

## 1. Findings

| # | Finding | Evidence | Consequence | Fix |
|---|---|---|---|---|
| F1 | NISAR GCOV radiometric terrain correction (RTC) uses the Copernicus 30 m and 90 m DEM ✓ | ASF GCOV docs | The `uncertain` edge `copernicus-glo30 → nisar-gcov-l2` and its gap entry can be closed | Set evidence to `docs` with the ASF ref; delete the gap Applied in 99187fd. |
| F2 | Western RFC QPE is Mountain Mapper: PRISM climatology × gauge ratio, on a 1 km MRMS grid ✓. CNRFC historically produced no hourly Stage IV ✓. Nelson et al. recommend treating western RFCs separately ✓ | NOAA VLab, Nelson et al. 2016, AQPI paper | `stage4` and `prism` share gauges and PRISM climatology; NEXRAD's share of Stage IV in the PNW is small | Add a `prism-normals` product node feeding `stage4-qpe`. Give `nexrad → stage4-qpe` the qualifier `region: east-of-Rockies primary; weak in NWRFC/CNRFC`. NWRFC practice ✓: Mountain Mapper, gauge-only, 6-hourly; hourly Stage IV over NWRFC/CNRFC is synthetic, split from the 6 h QPE with hourly MRMS weights (§10) Applied in 99187fd (evidence docs: P0 confirmed NWRFC). |
| F3 | PRISM AN81 radar-aided analyses apply east of the Rockies only ✓ | UCAR Climate Data Guide | No `nexrad → prism-daily` edge is needed for the PNW, but a national graph would need one | Add an optional `region` field on edges `region` field applied in 99187fd. |
| F4 | PRISM releases eight versions of each day's grid, from 24 h to 6 months after the day ✓ | Daly et al. 2021 | The same day's forcing changes over time, so lineage without a version or retrieval date cannot be reproduced | Record the PRISM version or retrieval date in the gaia-cli provenance Gap added in 99187fd. |
| F5 | Copernicus GLO-30 is a DSM: it includes canopy and buildings ✓, uses the EGM2008 datum ✓, and fills voids from other DEMs (FLM layer) ✓ | GEE catalog / Copernicus doc | RTC for OPERA and NISAR uses canopy-top terrain in tall PNW forest. `dem/cop30` must not feed HAND, slope or the Vs30 proxy; the twin correctly uses 3DEP | Add a node note; add to the sensor card; stage HEM Node note applied in 99187fd. |
| F6 | SOLUS PI/RPI exist ✓; gaia-cli stages 0 cm `_p` only ✓ | NRCS SOLUS page; `gaia_cli/datasets/soil.py` | `soil/solus100` cannot feed the 1 m root-zone envelope, and its uncertainty is thrown away. The twin fetches SOLUS separately (`fetch_solus_domain.py`) | Stage all 7 depths with `_l`, `_h` and `_rpi` (gaia-cli prompt P6) Flagged `layer-drop` in 99187fd; staging is P6. |
| F7 | The twin reads PRISM daily (P and Tmean; gaia-cli loads only `ppt`), SMAP (earthaccess), Stage IV, SNOTEL and NWIS with its own fetchers that mirror gaia-cli conventions ✓ | twin `src/data/*` | Drawing `gaia-cli group → state` would claim a read path that does not exist. The versions may also diverge. Resolutions disagree: gaia-cli `prism` is 800 m, while the twin's sensors page says 4 km ✓ (both) | Add a `reader` field on state edges and a gap entry. 800 m vs 4 km resolved ✓: gaia-cli stages 800 m. The twin reads ppt/tmean at 800 m from prism-stac when that catalog covers the window (2025-12-01 onward), otherwise at 4 km from the PRISM service; tmax/tmin are always 4 km. The twin's sensors page should say so Gap added in 99187fd; `reader` fields come with P4. |
| F8 | State inputs missing from the graph: NWIS wells (parameter 72019) ✓, SVM (649 measured Vs profiles) ✓, WA DNR 1:100k geology ✓, Wald–Allen slope proxy ✓; USGS gauges are validation only ✓ | twin sensors page, `fetch_vs30.py` | The state column would be incomplete | Add the nodes (§6) Nodes added in 21a61d9; edges in P4. |
| F9 | Seismic in gaia-cli is raw counts with a flat-response approximation ✓. dv/v is synthetic and closed-loop only; no real dv/v is assimilated ✓ | `seismic.py`, twin sensors page | `seismic → Vs` is `planned`, not `twin` | Use evidence `planned`. Point to NoisePy for the waveform → CCF → dv/v chain Pending P4. |
| F10 | SMAP L4 error estimates are biased low by 0.01–0.02 m³/m³ against in situ ✓. Bias-adjusted RMSE in v4 was 0.039 (surface) and 0.026 (root zone) ✓ | Reichle et al. 2019 | Do not use the L4 spread as R or as truth without inflating it | Put this on the card and use inflated R in the EnKF On the SMAP L4 method card, 99187fd. |
| F11 | NISAR SME2: 200 m EASE-Grid 2.0, 400 m for 5+5 MHz ✓; goal 0.06 m³/m³ where VWC < 5 kg/m² ✓; dense vegetation is flagged ✓; the Nov 2026 validated release did not include SME2 ✓ | ASF SME2 docs | PNW conifer will be flagged, as SMAP is | Card; `status: provisional` On the NISAR SME2 method card, 99187fd. |
| F12 | NEON soil water content: the reported uncertainty assumed soil-specific calibrations while the sensors used default ones (fixed Dec 2023 for provisional data) ✓; values above about 0.4 should be treated with caution ✓; the algorithm was updated in Nov 2026 ✓ | NEON blog | Results depend on the release | Pin the NEON release (`--release`) On the NEON sensor card, 21a61d9. |
| F13 | HRRR precipitation in gaia-cli is a rate averaged over the hour ending at `time` ✓ (module docstring), so it is model precipitation, not observed. RRFS v1 is operational in 2026 and HRRR continues for now ✓ | `hrrr.py`, NWS SCN 26-48, NOAA briefing | Do not treat `hrrr` as an independent precipitation observation; there is a sunset risk | Card note. The field is the +1 h step of the run started an hour earlier, i.e. f01 ✓ (§10) On the HRRR method card, 99187fd. |
| F14 | COOP is named in the notes of both `weather-stations` and `rain-gauges` ✓ (yml). HADS feeds both Stage IV and Mountain Mapper ✓ | `lineage-data.yml` | Shared-root detection undercounts: two nodes hold the same network | Split station nodes by network, or declare `overlaps` `overlaps: [rain-gauges]` on weather-stations, honoured by `shared_roots()`, 99187fd. |
| F15 | The single `nexrad → stage4-qpe` and `nexrad → hrrr-analysis` edges hid the intermediate products. NCEP's Stage IV notes name Stage I as hourly radar DPAs on a 4 km grid per radar ✓; MPE at most RFCs applies hourly mean-field gauge–radar corrections to them ✓ (mid-2000s NWS sources, current input ?). MRMS builds a 3D radar mosaic for NWP data assimilation ✓; operational HRRR uses radar indirectly, by cloud analysis plus latent heating ✓; MRMS as HRRR's source is stated only in a paper the checker cannot fetch ? | `pcpanl-stages`, `nws-qpe-overview`, `nws-pps-mpe`, `tin14-49-mrms`, `gmd-park-2026` | Radar's drop-out in the PNW sits on the DPA → RFC QPE step, not on Stage IV; HRRR's radar input is a mosaic, not raw volumes | New product nodes `radar-dpa`, `rfc-qpe`, `mrms`; edges `nexrad → radar-dpa → rfc-qpe → stage4-qpe`, `rain-gauges`/`prism-normals → rfc-qpe`, `nexrad → mrms → hrrr-analysis` (uncertain); two gap entries |
| F16 | Raised by Scott Henderson (UW). PRISM normals use a DEM as the predictor grid; the 1971–2000 normals used the USGS 3″ NED averaged to 800 m (Gaussian-filtered for precipitation) ✓. PRISM daily and monthly time series use CAI with the normals as predictor grids ✓ | Daly et al. 2008 (IJOC); PRISM datasets document | PRISM inherits the 3DEP/lidar root. Air temperature, precipitation and terrain in the twin are not independent of each other, which supports the covariance term in §7 | Edges `3dep-10m → prism-normals` and `prism-normals → prism-daily` added; gap: DEM version for the 1991–2020 normals |

---

## 2. Schema extension (backward compatible)

Today `lineage-data.yml` holds nodes `{id, kind, label, note, archive, orgs, ref}` and edges
`[from, to, processing, evidence, ref]`. The proposal adds optional blocks, so the current
validation keeps passing.

```yaml
# raw node: sensor card (feeds the hover card)
- id: smap-radiometer
  kind: raw
  sensor:
    geometry: swath        # point | profile | swath | image | radar-volume | point-cloud | path | polygon
    measures: "L-band (1.41 GHz) brightness temperature, H and V"
    support: "~40 km 3 dB footprint"                     # what one sample physically integrates
    posting: "36 km (L1C); 9 km enhanced (Backus–Gilbert)" # grid the data are delivered on
    sampling: "6 AM / 6 PM passes; global in 2–3 days"   # sample rate, or revisit for imagers
    depth: "~0–5 cm"                                     # subsurface-sensitive sensors only
    accuracy: "0.04 m3/m3 ubRMSE requirement, VWC < 5 kg/m2"
    native_sigma: "none per pixel; retrieval_qual_flag"  # layer name if the product ships one
    uncertainty: [vegetation optical depth, RFI, roughness, ancillary Ts and texture, water fraction, frozen ground]
    refs: [smap-l3-atbd]

# upstream product: method card
- id: solus100
  kind: product
  method:
    class: ml-prediction   # see the §5 taxonomy
    algorithm: "random-forest digital soil mapping, hybrid KSSL + SSURGO training"
    code: {url: null, open: false}
    docs: [solus-paper]
    native_sigma: "95% PI (_l, _h) and RPI per property-depth"
    posting: "100 m; depths 0, 5, 15, 30, 60, 100, 150 cm"

# edges: also accept a mapping form (lists keep working)
- {from: nexrad, to: stage4-qpe, p: "radar QPE, RFC analysis", ev: description, ref: gaia-stage4,
   uclass: retrieval, region: "primary east of the Rockies; weak in NWRFC/CNRFC",
   adds: "Z–R and beam-blockage error", drops: null}

# field node (new kind; static nodes take the same block)
- id: soil-water
  kind: field
  label: Soil water content
  field:
    quantity: "volumetric water content, 0–1 m"
    grid: "90 m EPSG:5070; daily (hourly Richards columns for storms)"
    native_sigma: "EnKF ensemble spread (16–32 members)"
    code: "gwl-space-time-smooth@29ab772:src/models/soil_state_enkf.py"

# hazard node (new kind) and an edge into it
- id: liquefaction
  kind: hazard
  label: Liquefaction
  hazard: {trigger: "ground shaking", scope: "co-seismic"}
- {from: groundwater-depth, to: liquefaction, p: "saturation of loose sediment", ev: prior, attr: H}
```

New evidence values: `twin` (code in the soil twin at a pinned commit) and `planned` (documented,
but synthetic or closed-loop only), and `prior` (expert judgement, only on edges into hazards,
which also need `attr: H | M | L`). Validation rules: edges into `field` must be `twin` or
`planned`; every `field` node has at least one `twin` input or is marked `status: planned`;
edges into `hazard` come from field, static, raw or hazard nodes;
`sensor` is required on raw nodes, with fields allowed to be `"unknown"` but not missing;
`method.class` must come from the §5 taxonomy.

---

## 3. Sensor cards: seed values for raw nodes

Native means what one sample physically integrates (support) and how often it is sampled. The
product posting is listed separately where the two differ.

| node | geometry | native support / posting | sampling | measures | dominant uncertainty | product σ |
|---|---|---|---|---|---|---|
| weather-stations | point | gauge orifice, 2 m sensors | ASOS 1–5 min; METAR hourly; COOP once daily; RAWS hourly ✓ | P, T, RH, wind | undercatch (wind, snow), COOP time-of-observation, siting, mixed network QC | QC flags |
| snotel-scan | point profile | probes at 2, 8, 20 in minimum, 4 and 40 in additional (≈5/10/20/50/100 cm) ✓ (SNOTEL standard; no primary SCAN source ?) | hourly ✓ | SWE, P, T, θ, Ts | dielectric calibration, pillow bridging, undercatch, high-elevation siting (all corridor θ stations are high ✓), point-to-90 m representativeness (largest R term in the twin ✓) | QC flags |
| rain-gauges | point | orifice | 15 min–hourly (HADS); daily (COOP) | P | undercatch, tip losses at high rates, freezing | none |
| nexrad | radar-volume | 250 m gates ✓ × **0.925° beam (≈1.6 km at 100 km)** ✗; super-resolution 0.5° azimuthal sampling on the low split cuts only ✓ | volume scan **≈4.3–11 min** (VCP 12 to VCP 34) ✗ | Z, dual-pol | beam blockage (Cascades, Olympics), overshoot, bright band, Z–R | none |
| radiosondes | profile | balloon path | 00/12 UTC | T, RH, wind | sonde-type biases, humidity (solar) | none |
| aircraft-obs | path | flight track | continuous | T, wind | aircraft-type biases | none |
| satellite-radiances | swath | **~12–75 km nadir footprints** (IASI 12, CrIS 14, ATMS 16–75, AMSU-A 48 km) ✗ | ~2/day per sensor | radiances | radiative-transfer model, cloud screening, bias correction, land emissivity | none |
| marine-obs | point | – | hourly–daily | SST, SLP | not land-relevant | – |
| ascat | swath | **25–34 km resolution on a 12.5 km grid; nominal 50 km on 25 km** ✗ | ~daily ✓ (one ASCAT: 82 % daily global coverage) | C-band σ⁰ → surface θ (~1–2 cm) | vegetation, roughness, change-detection baseline, frozen soil | noise estimate of surface soil moisture ✓ |
| neon-soil-sensors | point profile | capacitance probes (Sentek TriSCAN), up to 8 depths, ~6–200 cm ✓ | 1 min → 30 min means | θ, Ts | soil-specific vs default calibration ✓, values above ~0.4 suspect ✓ | expanded uncertainty per interval ✓ |
| neon-soil-samples | point | cores, megapit horizons | one-time / periodic | lab properties | lab method, sparsity | lab precision |
| ncss-pedons | point profile | horizons | one-time | lab properties | location precision, site-selection bias | – |
| soil-survey | polygon | SSURGO 1:12k–1:63k ✓; STATSGO2 1:250k (1:1M in Alaska) ✓ | static | map-unit components | multi-component units, low/RV/high ranges, inclusions | component % |
| landsat | image | 30 m (15 pan, 100 m TIR) | 16 d per satellite; 8 d with L8 + L9 ✓ | reflectance | clouds (PNW winter), atmospheric correction | QA bits |
| sentinel-2-msi | image | 10/20/60 m | 10 d per satellite, 5 d with two ✓; **the pair is S2B + S2C; S2A has been on an extension campaign since 2025** ✗ | reflectance | clouds, aerosol, BRDF | SCL, AOT |
| sentinel-1-sar | image | IW ~5×20 m single-look; GRD 10 m | 12 d per satellite, 6 d with two ✓; **S1C + S1D fly now; S1A ended in June 2026, S1B in 2022** ✗ | C-band σ⁰ | speckle, calibration, layover and shadow, wet snow | – |
| nisar-sar | image | GCOV 10 or 20 m ✓ | 12 d repeat, ascending + descending ✓ | L-band covariance | RFI, ionosphere, terrain | number of looks ✓; **no layover/shadow layer, only a valid-samples subswath mask and a shadowMaskingApplied flag** ✗ |
| smap-radiometer | swath | ~40 km footprint; 9 km enhanced posting | 6 AM / 6 PM; 2–3 d | TB → θ (~5 cm) | VWC > 5 kg/m² flagged (PNW conifer ✓), RFI | flags only |
| tandem-x | image | X-band InSAR 2010-12 to 2015-01 ✓ → 30 m DSM ✓ | static | surface height | canopy (DSM ✓), void fill ✓, edits ✓ | HEM per pixel ✓ |
| lidar-ifsar | point-cloud | QL2 ≥2 pls/m², ≤0.71 m spacing, 10 cm RMSEz ✓ | many acquisition dates ✓ | bare earth | ground classification under canopy, date mixing | **source collection dates per tile (.gpkg, WESM), not RMSEz; RMSE only in each project's metadata** ✗ |
| baer-field | point | plots | post-fire | ordinal burn severity | observer variability | – |
| seismometers | point (path for CCF) | station; CCF samples the volume between pairs | **HH ≥80 to <250 sps (commonly 100), BH ≥10 to <80 sps (often 40)** ✗ (FDSN gives ranges, not typical values) | ground motion | response metadata, clocks, orientation, station changes. For dv/v: noise-source seasonality, thermal and barometric loading, depth-kernel ambiguity | none |
| infrasound-sensors | point / array | – | **commonly 20–100 sps (BDF, HDF); some deployments 200–500 sps** ✗ | pressure | wind noise, response | none |
| gnss-antennas | point | antenna | 1 Hz–15 s; daily positions | position (also GNSS-IR θ) | multipath, troposphere, antenna changes | formal σ per solution |
| **nwis-wells** (new) | point | screened interval | continuous recorder or field visit ✓ | depth to water (72019) ✓ | screen ≠ water table (confined or perched) ✓, datum, pumping, sparsity | none |
| **vs-profiles** (new) | point profile | 649 measured profiles ✓ | one-time | Vs(z) | method-dependent error, inversion non-uniqueness, depth coverage | none per profile in the USGS Vs30 compilation ✓; Ahdi et al. 2017 database ? (paywalled) |
| **wa-dnr-geology** (new) | polygon | 1:100k ✓ | static | lithology | contact position, unit lumping, provisional 4-class crosswalk ✓ | – |

---

## 4. Upstream products: method, code, native uncertainty

| node | class | method | code | product σ | notes |
|---|---|---|---|---|---|
| copernicus-glo30 | edit | edited WorldDEM DSM ✓ | closed (Airbus/DLR) | **HEM** ✓ | DSM; EGM2008 datum |
| 3dep-10m | mosaic | lidar/IfSAR bare-earth mosaic | closed | none | source dates vary ✓ |
| prism-daily | interpolation | climate-aided regression (Daly 2008, 2021) ✓ | closed | none ✓ | 8 versions per day ✓; radar only east of the Rockies ✓ |
| prism-normals (new) | interpolation | PRISM monthly climatology | closed | none | feeds Mountain Mapper ✓ |
| hrrr-analysis | assimilation | WRF-ARW 3 km + GSI hybrid ensemble-variational DA ✓; radar reflectivity by EnKF in the HRRRDAS and by latent heating in the deterministic run ✓ | WRF public domain ✓, GSI LGPL-3.0 ✓ | none in analysis files | precipitation is a model hour-average ✓ |
| stage4-qpe | mosaic | NCEP mosaic of RFC QPE (`rfc-qpe`: MPE on radar DPAs, or Mountain Mapper in the West ✓) | closed | none | treat western RFCs separately ✓ |
| era5-reanalysis | assimilation | IFS 4D-Var ✓ | closed (OpenIFS licensed) | 10-member EDA spread at reduced resolution, random error only ✓ | ASCAT in the land analysis ✓ |
| cpc-unified | interpolation | gauge optimal interpolation ✓ | closed | none | forces SMAP L4 ✓ |
| smap-spl3smp-e | retrieval | L1C Backus–Gilbert TB → τ-ω inversion; SCA-V was baseline through R17 ✓; **DCA is the baseline from version 5 (2021), including v006** ✓ | ATBD only | flags | 0.04 requirement |
| smap-spl4smgp | assimilation | Catchment LSM + EnKF on SMAP TB ✓ | GEOSldas (Apache-2.0) ✓ | ensemble error std (`*_analysis_ensstd`) in **SPL4SMAU only**, not SPL4SMGP ✓; biased low ✓ | 0–5 cm and 0–100 cm ✓ |
| nisar-gcov-l2 | retrieval / RTC | area-based RTC + adaptive multilook, Copernicus DEM ✓ | ISCE3 (Apache-2.0) ✓ | numberOfLooks, valid-samples mask, rtcGammaToSigmaFactor ✓; **no layover/shadow layer** ✗ | 10/20 m UTM ✓ |
| nisar-sme2-l3 | retrieval | multi-model time series on GCOV ✓ | closed: JPL-internal SoilMoisture repo; ATBD D-107679 only ✓ | flags | 200 m; provisional ✓ |
| opera-rtc-s1 | retrieval / RTC | burst RTC with GLO-30 | `opera-adt/RTC` (ISCE3) ✓ | layover/shadow in the granule `_mask` ✓; number of looks only in RTC-S1-STATIC ✓ | 30 m ✓ |
| sentinel-1-rtc-pc | retrieval / RTC | terrain flattening with PlanetDEM ✓ | Catalyst ✓; closed-source ? (no primary statement) | none | 10 m |
| sentinel-2-l2a | retrieval | Sen2Cor ✓ | ESA download | SCL, AOT, WVP | – |
| solus100 | ml-prediction | random forest DSM, hybrid training ✓ | public: DSMprops R package (figshare; GitHub naumi421/DSMprops, GPL-3.0) ✓ | **95 % PI + RPI** ✓ | 7 depths ✓ |
| statsgo-kffact | aggregation | area-weighted K, rasterized ✓ | – | none | **30 m raster of 1:250,000 polygons, EPSG:5069** ✗ |
| nlcd-annual | ml-classification | deep learning, NLCD + LCMAP heritage ✓ | closed | **confidence 1–100** ✓ (truncation artifacts ✓) | Collection 1.2, 1985–2025 ✓ |
| baer-sbs | classification | dNBR → BARC → field check ✓ | – | none | ordinal |
| synoptic-feed | aggregation | pooled networks ✓ | – | QC flags | member networks not recorded ✓ (existing gap) |
| **pnw-svm** (new) | ml / regression | province Vs(z) from 649 profiles ✓ (Grant, Wirth & Stone 2025) | USGS release ✓ | **no σ in the release grids; σ per geologic domain, depth-dependent, in the paper (Eq. 5, Table 2) only** ✗ | preferred Vs30 anchor ✓ |

Software pointers for code we would run ourselves: ObsPy and **NoisePy** (preprocess, whiten,
cross-correlate, stack, then dv/v by stretching, MWCS or wavelet), Py-ART for Level II radar,
ISCE3 and OPERA RTC, GEOSldas. Where the producer's code is closed, the card points to the
ATBD or method paper, and the edge is marked `code.open: false`.

---

## 5. Taxonomy of transformation classes (edge `uclass`)

| class | typical error signature | examples |
|---|---|---|
| conversion | gain/phase bias, band-limited | counts → physical with a flat response (`seismic`, `infrasound`) |
| qc-filter | sampling bias (gaps are not random) | NEON `finalQF`, NRCS suspect removal |
| aggregation | timing and window alignment | Stage IV accumulation sums, NEON 30-min means |
| resample / clip / mosaic | ~lossless; seams; mixed acquisition times within a "pass" | most gaia-cli edges |
| interpolation | smoothing, dependence on station density, spatially correlated error | PRISM, CPC, Mountain Mapper, kriged GWL residuals |
| retrieval | forward-model and ancillary error, often vegetation-dependent | SMAP, NISAR SME2, RTC |
| assimilation | model, background and observation error specification; spread often underdispersive | HRRR, ERA5, SMAP L4, twin EnKF |
| ml-prediction / ml-classification | training representativeness, covariate shift, extrapolation | SOLUS, NLCD, SVM |
| classification | threshold and rule choices; ordinal classes | BAER dNBR → BARC soil burn severity |
| **layer drop** (new flag) | the product ships uncertainty and the edge discards it | `soil/solus100`, `dem/cop30`, `nlcd` today. `smap-l4` reads SPL4SMGP, which has no error fields (they are in SPL4SMAU), so it is a product choice, not a layer drop (§10) |

The gaia-cli edges are mostly lossless. The exceptions are layer drops, aggregation and QC
removal, mosaics that mix acquisition times, seismic time-snapping (≤ half a sample, recorded as
`time_offset` ✓), and the flat-response approximation.

---

## 6. Fourth column: space-time fields

Decision (Marine, 2026-12-17): the fourth column holds the fields the twin resolves in space and
time at high resolution, not abstract "hydro-mechanical states". Node kind `field`; column header
"space-time fields". Time-invariant layers that the hazards read sit in the same column as kind
`static`, drawn in grey. Field → field couplings are edges inside the column, drawn on its right.

The target grid is the twin's 90 m EPSG:5070 cell. The twin runs daily, with hourly Richards
columns for storms ✓; "hourly" below is the target, and each card must show the gap between the
target and what the forcing delivers (PRISM is daily at 800 m or 4 km, §1 F7).

| field node | quantity, target grid | inputs (evidence, reader) | native σ | in the twin today |
|---|---|---|---|---|
| `air-temperature` | 2 m air temperature; 90 m, hourly | `prism-daily` Tmean (twin, own fetcher, also drives Hargreaves PET ✓) | none (PRISM ships none) | forcing only, not written out as a field: `status: planned` |
| `precipitation` | rain or snow; 90 m, hourly | `prism` (twin ✓); `stage4` (twin, storm runs ✓); `air-temperature` → phase (planned); `nrcs` SWE (planned) | ±30 % ensemble perturbation ✓ | forcing |
| `soil-water` | θ(z) over 0–1 m; 90 m, daily (hourly for storms) ✓ | `nrcs` SNOTEL θ (twin, assimilated, σ 0.03 ✓); `smap` (planned: tested, then left out because of the conifer flag ✓); `soil/solus100` → Saxton–Rawls θwp/θfc/θsat/Ksat (twin, own SOLUS fetch ✓); `precipitation` and `air-temperature` (field → field, twin); `terrain` (twin) | EnKF spread | yes |
| `soil-temperature` | Ts(z); 90 m, hourly | `nrcs` Ts (planned); `air-temperature` (planned); `soil-water` (planned: thermal properties) | – | no: `status: planned` |
| `groundwater-depth` | depth to water table; 90 m, daily (EnKF), monthly (kriging baseline) | `nwis-wells` (twin; one reading in the corridor in 2025 ✓); `terrain` HAND (twin); `soil/solus100` (twin, specific-yield prior); `soil-water` → recharge (field → field, twin) | EnKF spread; kriging variance | yes |
| `seismic-velocity` | Vs(z), Vs30 and dv/v; 90 m, daily | `pnw-svm` (twin, preferred anchor ✓); `terrain` → Wald–Allen proxy (twin, fallback ✓); `lithology` (twin, 4 substrates ✓); `soil-water` and `groundwater-depth` → effective stress → G → Vs (field → field, twin ✓); `seismic` → dv/v (planned ✓) | parameters nominal, uncalibrated ✓ | yes, uncalibrated |

| static node | quantity | input (evidence) |
|---|---|---|
| `terrain` | slope, HAND, TWI from 3DEP 10 m | `dem/usgs10m` (twin) |
| `soil-depth` | depth to bedrock or restrictive layer | `soil-survey` (planned; which product the twin would read is open, §8) |
| `lithology` | 4 substrate classes | `wa-dnr-geology` (twin, provisional crosswalk ✓) |

Surface water (stage, discharge) is not a field (Marine's list of 2026-12-17 has groundwater
only). USGS gauges stay validation-only ✓. The optional `gnss-antennas → soil-water` edge via
GNSS-IR is `planned`; the private repo `gnssir-earthscope-cloud` exists.

**P4 corrections against the twin at `29ab772` (2026-12-18).** Reading the code changed four
entries in the table above; the YAML follows the code.

| entry above | code at 29ab772 | source |
|---|---|---|
| `air-temperature` → `precipitation` phase is planned | twin: degree-day rain/snow split in `forecast.snow_step`; "PRISM temperature still splits rain from snow" | `twin-forecast`, `twin-sensors` |
| `soil/solus100` gives the specific-yield prior | specific yield is a calibrated constant (0.30) in `water_budget.py`; no SOLUS edge drawn, gap entry added | `twin-water-budget` |
| `soil-depth` source is open (§8) | SOLUS `resdept` and `anylithicdpt`, read by `fetch_solus_domain.py`, set the per-cell root depth | `twin-solus`, `twin-water-budget` |
| `pnw-svm` is the preferred anchor (twin) | the code prefers the SVM, but the run uses the Wald–Allen proxy until the SVM is staged: `pnw-svm` edge is `planned` | `twin-vs30`, `twin-sensors` |

The GNSS-IR edge is drawn as `planned`: the `gnssir-earthscope-cloud` README reports daily soil
moisture, but the repository is private, so `--verify` cannot read it (gap entry).

## 6b. Fifth column: hazards

The last column says which field or layer drives which hazard. Node kind `hazard`, with a
`hazard: {trigger, scope}` block. Edges into a hazard carry evidence `prior` (expert judgement,
no ref required) or `planned`, and `attr: H | M | L` for strength. The page draws them as an
influence matrix aligned with the field rows, edge width by strength, labelled "expert prior,
not computed". P7's computed shares replace `attr` when they exist.

| hazard | trigger (not a node) | scope |
|---|---|---|
| `landslides` | rainfall, snowmelt, ground shaking | shallow landslides and debris flows |
| `floods` | rainfall, rain-on-snow | riverine and pluvial |
| `liquefaction` | ground shaking | co-seismic |
| `wildfire` | ignition, fire weather | ignition and spread |

Expert prior (Marine to confirm or change):

| source | landslides | floods | liquefaction | wildfire | why |
|---|---|---|---|---|---|
| air-temperature | M | H | | H | snowmelt and rain-on-snow; fuel drying |
| precipitation | H | H | | M | trigger; antecedent dryness for fire |
| soil-water | H | H | | M | pore pressure; antecedent storage |
| soil-temperature | L | L | | | freeze–thaw; frozen-ground runoff |
| terrain | H | H | M | M | slope; HAND; lateral spread; fire spread on slopes |
| groundwater-depth | H | M | H | | pore pressure; saturation of loose sediment |
| seismic-velocity | M | | H | | site amplification; Vs-based triggering |
| soil-depth | H | M | | | failure depth; storage |
| lithology | H | L | H | | weak units; young unconsolidated sediment |
| wildfire (hazard → hazard) | M | | | | post-fire debris flows |

Earthquake ground shaking is the trigger for liquefaction and co-seismic landslides, but it is
not a field in the graph. It is named in `hazard.trigger` until a shaking node exists (§8).

---

## 7. Uncertainty attribution along the DAG

**Target.** For each field *s*, partition Var(xₛ) at a cell and time among independent error
groups: raw-sensor error, per-edge transformation error (by §5 class), model parameters, initial
conditions, and representativeness.

**Why perturb at roots and edges.** Product errors are correlated through shared roots. In the
PNW, for example, PRISM and Stage IV share gauges and climatology, and SMAP L3 and L4 share SMAP
TB. Sobol first-order indices assume independent inputs. If we perturb the primitives instead
(root sensor error plus per-edge transformation error), the inputs are independent by
construction and the product correlations emerge. Where the upstream chain cannot be rerun
(PRISM, HRRR, SMAP L4), use a latent-factor surrogate:

  e_P = Σ_r L_{P,r} z_r + η_P, with L_{P,r} = 0 if r ∉ roots(P)

The graph supplies the sparsity pattern of L. The loadings come from collocation against
references that share no roots with P.

**Estimators, cheapest first.**

1. **Qualitative ranks (H/M/L) per edge** from this audit, shown on the page now, labelled as
   expert prior.
2. **Grouped ensembles in the existing EnKF** (`soil_state_enkf.py`). Run open-loop ensembles
   with one group perturbed at a time (forcing; parameters; initial water table; observation
   error) to get V_g, and S_g = V_g / V. If |1 − ΣS_g| > 0.2, flag interactions. The cost is
   N_groups × 16–32 members.
3. **Information content per sensor.** Degrees of freedom for signal, tr(HK), partitioned by
   observation type in the serial EnSRF. This answers which sensors constrain the state, which
   is a different question from which errors dominate it.
4. **Shapley effects** (Owen 2014; Song, Nelson & Staum 2016) for groups that stay dependent.
   With ≤ 6 groups that is 64 subsets, and the ensembles can be reused.
5. **Change-of-support term.** For each sensor, the dispersion variance
   σ²_rep(v→V) = γ̄(V,V) − γ̄(v,v), using the variogram of the state field and the card's
   `support` against the 90 m cell. It goes into R and into the downscaling budget. It turns the
   card's `support` field into a number.

**Correction to the twin's budget.**
σ² = σ²_static + σ²_dynamic + σ²_downscale + 2·Cov(static, dynamic).
Cov ≠ 0 because PRISM and 3DEP feed both the static term (SOLUS covariates) and the dynamic term
(forcing, HAND). If SOLUS cannot be rerun, report the bound |Cov| ≤ σ_s·σ_d as a range rather
than dropping the term.

**Independence checker** (page feature and twin utility). For products A and B,
shared = roots(A) ∩ roots(B). Triple collocation and held-out scoring are valid only for
triplets with no shared roots. Examples: SMAP L3 vs L4 ✗ (SMAP TB); PRISM vs Stage IV in the
PNW ✗ (gauges and PRISM climatology); SNOTEL θ vs SMAP L3 vs ERA5 is plausible, but check
whether SNOTEL weather reaches ERA5 through ISD/SYNOP: ? No primary source says it does. ECMWF
(2015) says SNOTEL snow depth is not on the GTS, and MADIS is NOAA's SNOTEL pathway, not the GTS (§10).

**Expert-prior hypotheses for estimator 2 to test.**

| field | likely dominant groups | why | test |
|---|---|---|---|
| soil-water | soil hydraulic parameters (SOLUS → Saxton–Rawls); precipitation forcing; observation representativeness | parameters nominal and never updated ✓; ±30 % precipitation perturbation ✓; SNOTEL 1 m match is crude ✓ | grouped open loop |
| groundwater-depth | initial condition and specific yield | almost no wells in the corridor in 2025 ✓ | grouped open loop + DFS for wells |
| seismic-velocity | static Vs30 anchor (absolute level); rock-physics parameters (change) | parameters nominal and uncalibrated ✓ | grouped open loop on parameters vs θ/water-table forcing |

---

## 8. Open questions (decisions for Marine)

1. Answered 2026-12-17: groundwater only; surface water is not a field (§6). Floods therefore
   read precipitation, soil water, groundwater and terrain, with no discharge field.
2. Should the field column cite the twin's current code (`gwl-space-time-smooth`) or the
   target coupled models (`hydrostate` / `mechanicalstate`)? The plan assumes the twin, with
   `hydrostate`/`mechanicalstate` listed as alternative `code` targets.
3. Should region-conditional edges (F2, F3) be drawn for the PNW only, or national with a
   `region` field?
4. Is the §6b expert prior right? Each H/M/L is a judgement until P7 computes shares.
5. Should earthquake ground shaking become a node (a field such as PGA or PGV from ShakeMap or
   a scenario), so liquefaction and co-seismic landslides have a drawn trigger?
6. Which soil-depth source: SSURGO depth to bedrock or restrictive layer, SOLUS, or a regolith
   model? None is read by the twin today.

**Static layers on the left (Marine, 2026-12-18).** Terrain, soil depth and lithology are drawn with
the raw data on the left of the page, not in the field column. Soil depth stays static unless the
ESM adds an A-horizon depth that land management can change; that would make it a field and a
lever for mitigation.

## 9. Sources checked 2026-12-16

- NOAA VLab, Mountain Mapper QPE: https://vlab.noaa.gov/web/wdtd/-/qpe-mountain-mapper
- Nelson et al. 2016, Stage IV assessment: https://repository.library.noaa.gov/view/noaa/15745
- AQPI / CNRFC hourly Stage IV note: https://repository.library.noaa.gov/view/noaa/45331
- UCAR Climate Data Guide, PRISM: https://climatedataguide.ucar.edu/climate-data/prism-high-resolution-spatial-climate-data-united-states-maxmin-temp-dewpoint
- Daly et al. 2021, daily precipitation challenges: https://prism.oregonstate.edu/documents/pubs/Daly2021_Challenges_Mapping_Precip_combined.pdf (returns 404 as of 2026-12-18)
- Daly et al. 2008, PRISM normals and DEM: https://prism.oregonstate.edu/pubs/link/2008_daly-etal_ijoc.pdf
- ASF NISAR GCOV: https://nisar-docs.asf.alaska.edu/gcov/ · SME2: https://nisar-docs.asf.alaska.edu/sme2/
- NRCS SOLUS: https://www.nrcs.usda.gov/resources/data-and-reports/soil-landscapes-of-the-united-states-solus
- Copernicus GLO-30 (GEE catalog): https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30_2024_1
- Annual NLCD confidence: https://www.usgs.gov/centers/eros/science/annual-nlcd-land-cover-confidence
- SMAP L4 v4 assessment (Reichle et al. 2019): https://users.monash.edu.au/~jpwalker/papers/james19.pdf
- SMAP L2/L3 passive ATBD rev F: https://smap.jpl.nasa.gov/system/internal_resources/details/original/484_L2_SM_P_ATBD_rev_F_final_Aug2020.pdf
- NEON SWC uncertainty notice: https://www.neonscience.org/impact/observatory-blog/incorrect-measurement-uncertainty-reported-many-soil-water-content
- NWS SCN 26-48 (RRFS): https://www.weather.gov/media/notification/pdf_2026/scn26-048_RRFS_and_REFS_Implementation.aab.pdf
- Code: `gaia-cli@3b2fb42` `src/gaia_cli/datasets/{soil,hrrr,seismic,prism}.py`; twin `@29ab772` `docs/twin/sensors.qmd`, `docs/twin/physics.qmd`, `src/data/fetch_vs30.py`, `src/models/{downscale,attribution}.py`

---

## 10. Verification log (P0, 2026-12-16)

Every ref below was fetched on 2026-12-16 with `build_lineage.fetch_text` (the `--verify` code path)
and every `expect` phrase was found. Copy them into `refs:` when the facts go into the YAML.
`era5-doc` and `prism-datasets` already exist in `lineage-data.yml`; add the phrases to them.

**Hosts the checker cannot read** (403, firewall or JavaScript): www.nrcs.usda.gov (use
nrcs-prod.azureedge.us), usgs.gov Landsat and Lidar Base Specification pages, rapidrefresh.noaa.gov,
gsl.noaa.gov, repository.library.noaa.gov (Nelson et al. 2016; Dowell et al. 2022),
journals.ametsoc.org, Wiley (Hersbach et al. 2020), eumetsat.int, data.eol.ucar.edu,
psl.noaa.gov dataset pages, nsidc.org/data version pages, seismica.library.mcgill.ca PDFs, catalyst.earth.
The §9 links on repository.library.noaa.gov therefore cannot carry an `expect` check.

| item | status | ref ids |
|---|---|---|
| F2 / §0.2: NWRFC QPE in Stage IV is Mountain Mapper, gauge-only | ✓ | `pcpanl-qa`, `ccpa-hou2014`, `mrms-mountain-mapper` |
| F2: NWRFC supplies 6-hourly only; hourly Stage IV over NWRFC/CNRFC is MRMS-disaggregated | ✓ (refines) | `pcpanl-qa`, `pcpanl-6h-to-1h` |
| F7: gaia-cli PRISM 800 m vs twin 4 km | ✓ (refines: twin mixes 800 m and 4 km) | `gaia-prism-3b2`, `twin-prism-daily`, `twin-sensors`, `prism-stac` |
| F13: HRRR precipitation is the f01 step of the previous hour's run | ✓ | `dynamical-hrrr-analysis` |
| §3 weather-stations: RAWS hourly | ✓ | `nifc-raws` |
| §3 snotel-scan: probe depths | ✓ (SNOTEL); ? (SCAN) | `nrcs-neh622-ch8` |
| §3 nexrad: gates and beam | ✗ beam 0.925°, ≈1.6 km at 100 km | `nexrad-tech`, `rac-principles` |
| §3 nexrad: volume scan time | ✗ ≈4.3–11 min | `nexrad-tech` |
| §3 satellite-radiances: footprints | ✗ ≈12–75 km at nadir | `iasi-esa`, `cris-star`, `atms-star`, `amsua-star` |
| §3 ascat: resolution, posting, coverage, noise estimate | ✗ resolution; ✓ coverage and noise | `hsaf-ascat-atbd` |
| §3 neon-soil-sensors: probe type and depths | ✓ | `neon-swc`, `neon-swc-atbd` |
| §3 soil-survey: map scales | ✓ | `ssurgo-nrcs`, `statsgo2-nrcs` |
| §3 landsat: 16 d / 8 d revisit | ✓ | `landsat9-nasa` |
| §3 sentinel-2-msi: units and revisit | ✗ units (S2B + S2C); ✓ revisit | `s2-mission` |
| §3 sentinel-1-sar: units and repeat | ✗ units (S1C + S1D); ✓ repeat | `s1-mission`, `s1-facts2`, `s1a-goodbye` |
| §3 nisar-sar: 12 d repeat, ascending + descending | ✓ | `nisar-facts` |
| §3 nisar-sar / §4 nisar-gcov-l2: look count and masks | ✓ looks; ✗ no layover/shadow layer | `nisar-gcov-asf`, `nisar-gcov-spec` |
| §3 lidar-ifsar: QL2 density and accuracy | ✓ | `lidar-base-spec` |
| §3 lidar-ifsar: source RMSEz in metadata | ✗ dates yes, RMSEz no | `3dep-13-meta` |
| §3 seismometers: HH / BH sample rates | ✗ ranges, not typical values | `fdsn-band-codes` |
| §3 infrasound-sensors: 20–100 sps | ✗ also 200–500 sps (EarthScope station query, 2026-12-01..16, not a stable ref) | `fdsn-band-codes` |
| §3 vs-profiles: per-profile σ | ✓ none (USGS compilation); ? Ahdi et al. 2017 | – |
| §4 prism-daily: no σ layer | ✓ | `prism-datasets` |
| §4 hrrr-analysis: method | ✓ (EnVar wording → hybrid DA) | `hrrr-emc`, `scn18-58` |
| §4 hrrr-analysis: WRF and GSI open | ✓ | `wrf-license`, `gsi-license` |
| §4 era5-reanalysis: EDA spread | ✓ | `era5-doc` |
| §4 cpc-unified: optimal interpolation | ✓ | `cpc-conus-readme` |
| §4 smap-spl3smp-e: v006 baseline | ✓ DCA from v5 | `smap-l3-ug`, `smap-l3-cmr` |
| §4 smap-spl4smgp: error fields; GEOSldas open | ✓ (SPL4SMAU only); ✓ Apache-2.0 | `smap-l4-psd`, `geosldas` |
| §4 nisar-gcov-l2: ISCE3 open | ✓ | `isce3-license` |
| §4 nisar-sme2-l3: code | ✓ not public | `isce3-sme2-docker` |
| §4 opera-rtc-s1: repo, posting, masks | ✓ | `opera-rtc-repo`, `opera-cmr`, `opera-rtc-spec` |
| §4 sentinel-1-rtc-pc: Catalyst, closed | ✓ Catalyst; ? closed | `s1rtc-pc` |
| §4 solus100: code; PI/RPI; 7 depths | ✓ | `solus-data`, `solus-layers` |
| §4 statsgo-kffact: resolution | ✗ 30 m raster | `statsgo-kffact-sb` |
| §4 pnw-svm: σ; 649 profiles | ✗ σ in paper only; ✓ 649 | `svm-crossref`, `cvm17-sb` |
| §7: SNOTEL weather reaches ERA5 | ? (evidence leans no) | `ecmwf-snow-2015`, `madis-snow` |

### Refs (`refs:` format)

```yaml
  - {id: gaia-prism-3b2, url: "https://github.com/gaia-hazlab/gaia-cli/blob/3b2fb4266e1333421f2ef7bfc67b4d54af9298cb/src/gaia_cli/datasets/prism.py", expect: ["PRISM daily 800 m grids"]}
  - {id: twin-prism-daily, url: "https://github.com/gaia-hazlab/gwl-space-time-smooth/blob/29ab772ce8f88b70fdd73d99dfa7d865ced6ed2f/src/data/fetch_prism_daily.py", expect: ["PRISM web service (services.nacse.org), 4 km daily", "only 2025-12-01..12-31"]}
  - {id: twin-sensors, url: "https://github.com/gaia-hazlab/gwl-space-time-smooth/blob/29ab772ce8f88b70fdd73d99dfa7d865ced6ed2f/docs/twin/sensors.qmd", expect: ["PRISM daily precipitation and mean temperature at 4 km"]}
  - {id: dynamical-hrrr-analysis, url: "https://dynamical.org/catalog/noaa-hrrr-analysis/", expect: ["read from the second step of the previous hour's forecast"]}
  - {id: prism-stac, url: "https://github.com/gaia-hazlab/prism-stac/blob/3453bb5f2fd18d50783bbf81ecb4ed028d1b4bd7/README.md", expect: ["Just for 800m, CONUS, 2025/12/01 -> present, ppt and tmean for now"]}
  - {id: ccpa-hou2014, url: "https://www.emc.ncep.noaa.gov/gmb/yluo/pdf_files/CCPA_Manuscript.pdf", expect: ["all RFCs but NWRFC", "use the PRISM/Mountain Mapper approach to produce gauge-based analyses"]}
  - {id: pcpanl-qa, url: "https://www.emc.ncep.noaa.gov/mmb/SREF/pcpanl/QandA", expect: ["Mountain Mapper for the western RFCs", "NWRFC and CNRFC's QPEs are gauge-only", "the four western RFCs generally produce 6-hourlies as their primary analysis"]}
  - {id: pcpanl-6h-to-1h, url: "https://www.nco.ncep.noaa.gov/pmb/codes/nwprod/pcpanl.v4.1.4/sorc/st4_qpe6h_to_1h.fd/st4_qpe6h_to_1h.f90", expect: ["6h QPE from either NWRFC or CNRFC", "synthetic 1h QPE for the RFC for these 6 hours"]}
  - {id: mrms-mountain-mapper, url: "https://vlab.noaa.gov/web/wdtd/-/qpe-mountain-mapper", expect: ["multiplied by the normalized PRISM hourly rainfall field"]}
  - {id: nifc-raws, url: "https://www.nifc.gov/about-us/what-is-nifc/remote-automatic-weather-stations", expect: ["the data is collected hourly and forwarded to a computer system at NIFC"]}
  - {id: nexrad-tech, url: "https://roc.noaa.gov/public-documents/wsr88d/NEXRAD-Technical-Information.pdf", expect: ["Range increment, short pulse: 250 m", "Beamwidth at 2850 MHz: 0.925 deg", "approximately 4.3 minutes with 14 elevations", "approximately 11 minutes with 10 elevations"]}
  - {id: rac-principles, url: "https://www.wdtb.noaa.gov/courses/rac/documentation/rac23-principles.pdf", expect: ["base velocity also has a 0.25 km range resolution", "batch and higher tilts collect standard resolution data"]}
  - {id: hrrr-emc, url: "https://www.emc.ncep.noaa.gov/emc/pages/numerical_forecast_systems/hrrr.php", expect: ["it is run with a horizontal resolution of 3 km", "the HRRR forecast model is the ARW core of the WRF model", "ensemble Kalman filter data assimilation is performed including direct reflectivity assimilation"]}
  - {id: scn18-58, url: "https://www.weather.gov/media/notification/pdfs/scn18-58rap_hrrr.pdf", expect: ["the ensemble-based component in the hybrid data assimilation"]}
  - {id: wrf-license, url: "https://github.com/wrf-model/WRF/blob/master/LICENSE.txt", expect: ["consider WRF to be in the public domain"]}
  - {id: gsi-license, url: "https://github.com/NOAA-EMC/GSI/blob/develop/LICENSE.md", expect: ["GNU Lesser General Public License"]}
  - {id: era5-doc, url: "https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation", expect: ["reduced resolution ten member ensemble", "the spread does not represent systematic uncertainty"]}
  - {id: cpc-conus-readme, url: "https://ftp.cpc.ncep.noaa.gov/precip/CPC_UNI_PRCP/GAUGE_CONUS/DOCU/PRCP_CU_GAUGE_V1.0CONUS_0.25deg.README", expect: ["optimal interpolation (OI) objective analysis technique"]}
  - {id: prism-datasets, url: "https://prism.oregonstate.edu/documents/PRISM_datasets.pdf", expect: ["an uncertainty analysis are available from Daly et al. (2008)"]}
  - {id: ecmwf-snow-2015, url: "https://www.ecmwf.int/sites/default/files/elibrary/2015/17328-snow-data-assimilation-ecmwf.pdf", expect: ["currently not available on the GTS for operational NWP applications"]}
  - {id: madis-snow, url: "https://madis.ncep.noaa.gov/madis_snow.shtml", expect: ["MADIS is now the pathway for providing SNOTEL observations to NOAA"]}
  - {id: amsua-star, url: "https://www.star.nesdis.noaa.gov/mirs/amsua.php", expect: ["nominal spatial resolution at nadir of 48 km"]}
  - {id: atms-star, url: "https://www.star.nesdis.noaa.gov/cris/ATMS_background.php", expect: ["~75 km for channel frequencies between 23-32 GHz"]}
  - {id: cris-star, url: "https://www.star.nesdis.noaa.gov/cris/CrIS_background.php", expect: ["each 14 km diameter at nadir"]}
  - {id: iasi-esa, url: "https://esa.int/Applications/Observing_the_Earth/Meteorological_missions/MetOp/Performance5", expect: ["IFOC size at nadir 12 km"]}
  - {id: nrcs-neh622-ch8, url: "https://directives.nrcs.usda.gov/sites/default/files2/1712930525/22448.pdf", expect: ["depths of 2, 8, and 20 inches", "additional standard depths are 4 and 40 inches"]}
  - {id: neon-swc, url: "https://data.neonscience.org/api/v0/products/DP1.00094.001", expect: ["up to eight depths in all five instrumented soil plots", "presented as 1-minute and 30-minute averages"]}
  - {id: neon-swc-atbd, url: "https://data.neonscience.org/api/v0/documents/NEON.DOC.000007vD", expect: ["is a capacitance-type sensor"]}
  - {id: smap-l3-ug, url: "https://nsidc.org/sites/default/files/documents/user-guide/spl3smp_e-v006-userguide.pdf", expect: ["the new baseline algorithm is the dual channel", "beginning with Version 5, released in 2021"]}
  - {id: smap-l3-cmr, url: "https://cmr.earthdata.nasa.gov/search/collections.umm_json?short_name=SPL3SMP_E&version=006", expect: ["brightness temperature", "otherwise unchanged"]}
  - {id: smap-l4-psd, url: "https://nsidc.org/sites/default/files/documents/technical-reference/smap_l4_sm_psd_v17_for_l4sm_version_8.pdf", expect: ["sm_surface_analysis_ensstd", "sm_rootzone_analysis_ensstd"]}
  - {id: geosldas, url: "https://github.com/GEOS-ESM/GEOSldas/blob/main/LICENSE", expect: ["Apache License"]}
  - {id: hsaf-ascat-atbd, url: "https://www.cen.uni-hamburg.de/en/icdc/data/land/docs-land/h119-ascat-ssm-cdr-v7-atbd-v0-1.pdf", expect: ["nominal product and has a spatial resolution of 50 km", "the grid spacing is only 12.5 km", "noise estimate of surface soil moisture"]}
  - {id: ssurgo-nrcs, url: "https://nrcs-prod.azureedge.us/resources/data-and-reports/soil-survey-geographic-database-ssurgo", expect: ["collected at scales ranging from 1:12,000 to 1:63,360"]}
  - {id: statsgo2-nrcs, url: "https://nrcs-prod.azureedge.us/resources/data-and-reports/description-of-statsgo2-database", expect: ["1:250,000"]}
  - {id: solus-data, url: "https://api.figshare.com/v2/articles/25033856", expect: ["seven standard depths (0, 5, 15, 30, 60, 100, and 150 cm)", "a hybrid R package that includes all code used to create the soil property maps"]}
  - {id: solus-layers, url: "https://storage.googleapis.com/solus100pub/Final_Layer_Table_20231215.csv", expect: ["95% low prediction interval", "relative prediction interval"]}
  - {id: statsgo-kffact-sb, url: "https://www.sciencebase.gov/catalog/item/6750c172d34ed8d3858534d8?format=json", expect: ["at a nominal 30 meter resolution"]}
  - {id: svm-crossref, url: "https://api.crossref.org/works/10.26443/seismica.v4i2.1672", expect: ["we compile 649 shear wave velocity (Vs) profiles"]}
  - {id: cvm17-sb, url: "https://www.sciencebase.gov/catalog/item/65b40c6ad34e36a390458d76?format=json", expect: ["contains a newly added shallow soil model"]}
  - {id: s1-mission, url: "https://sentiwiki.copernicus.eu/web/s1-mission", expect: ["12 day repeat cycle and 175 orbits per cycle", "Sentinel-1D was launched on 4 November 2025"]}
  - {id: s1-facts2, url: "https://www.esa.int/articles/about-us/directorates/earth-observation-programmes/copernicus/sentinel-1/facts-and-figures", expect: ["Sentinel-1A on 3 April 2014 (ended in June 2026)", "Revisit time: six days (at the equator) from two-satellite constellation"]}
  - {id: s1a-goodbye, url: "https://www.esa.int/articles/about-us/directorates/earth-observation-programmes/copernicus/sentinel-1/time-to-say-goodbye-to-sentinel-1a", expect: ["the Sentinel-1D and Sentinel-1C satellites are now working in tandem"]}
  - {id: s2-mission, url: "https://sentiwiki.copernicus.eu/web/s2-mission", expect: ["Sentinel-2C has replaced Sentinel-2A in operation on January 21st, 2025", "Sentinel-2A is performing an extension campaign", "revisit frequency of 5 days at the Equator"]}
  - {id: landsat9-nasa, url: "https://landsat.gsfc.nasa.gov/satellites/landsat-9/", expect: ["Temporal Resolution: 16 days", "observes the same location on Earth every 8 days"]}
  - {id: nisar-facts, url: "https://nisar.jpl.nasa.gov/mission/quick-facts/", expect: ["with 12-day regularity on ascending and descending passes"]}
  - {id: nisar-gcov-asf, url: "https://nisar-docs.asf.alaska.edu/gcov/", expect: ["the number of looks layer provides the number of looks", "posted to either 10-m or 20-m pixel spacing"]}
  - {id: nisar-gcov-spec, url: "https://cumulus.asf.earthdatacloud.nasa.gov/PUBLIC/DATA/NISAR/NISAR_D-102274_RevF_NASA_SDS_Product_Specification_L2_GCOV_w-esigs.pdf", expect: ["valid samples subswath mask", "Flag to indicate if the shadow masking has been applied"]}
  - {id: isce3-license, url: "https://github.com/isce-framework/isce3/blob/develop/LICENSE", expect: ["Licensed under the Apache License, Version 2.0"]}
  - {id: isce3-sme2-docker, url: "https://github.com/isce-framework/isce3/blob/develop/tools/imagesets/oracle8conda/distrib_nisar/Dockerfile", expect: ["github-fn.jpl.nasa.gov/NISAR-ADT/SoilMoisture"]}
  - {id: opera-rtc-repo, url: "https://github.com/opera-adt/RTC/blob/main/README.md", expect: ["conda install -c conda-forge isce3"]}
  - {id: opera-cmr, url: "https://cmr.earthdata.nasa.gov/search/collections.umm_json?short_name=OPERA_L2_RTC-S1_V1", expect: ["map grid with a 30-meter spacing", "these static layers are provided separately from the OPERA RTC-S1 product"]}
  - {id: opera-rtc-spec, url: "https://cumulus.asf.earthdatacloud.nasa.gov/PUBLIC/DATA/OPERA/ProductSpec_RTC-S1.pdf", expect: ["the mask layer contains the valid/invalid, layover, and shadow classification", "number of looks"]}
  - {id: s1rtc-pc, url: "https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc", expect: ["The RTC processing is performed by [Catalyst]"]}
  - {id: lidar-base-spec, url: "https://pubs.usgs.gov/tm/11b4/pdf/tm11-B4.pdf", expect: ["QL2 pulse density remains unchanged at 2 pls/m2", "QL2 accuracy was changed from 9.25-cm RMSEz to 10.0-cm RMSEz"]}
  - {id: 3dep-13-meta, url: "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n47w122/USGS_13_n47w122.xml", expect: ["spatial metadata shapefiles acquired with the DEM"]}
  - {id: fdsn-band-codes, url: "https://docs.fdsn.org/projects/source-identifiers/en/v1.0/channel-codes.html", expect: ["H High Broadband", "F Infrasound"]}
```
