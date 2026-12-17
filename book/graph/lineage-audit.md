# DataHub lineage audit: findings, schema, state column, uncertainty attribution

Working notes behind the Claude Code prompts in `claude-code-prompts.md`. Suggested location:
`book/graph/lineage-audit.md`. It is not in the MyST ToC; register it only if it becomes a page.

**Pins (2026-12-16).** Site `gaia-hazlab.github.io@6d10758`. `lineage-data.yml` audited against
`gaia-cli@1830ac3` (branch `neon-soil`); `gaia-cli` main is at `3b2fb42`. Soil twin
`gwl-space-time-smooth@29ab772`, `hydrostate@e7e6f45`, `mechanicalstate@8e1b0b4`.

**Labels.** ✓ means checked on 2026-12-16 against the source listed in §9 or against the code.
⚠ means it comes from memory or a secondary source and needs checking before it goes into the
YAML. Every number that reaches the page needs a `ref` with `expect` phrases, so that
`build_lineage.py --verify` keeps checking it.

---

## 0. Summary

1. **Uncertainty layers are lost when gaia-cli stages the data.** SOLUS100 publishes a 95 %
   prediction interval and a relative prediction interval (RPI) for every property and depth ✓.
   `gaia-cli soil` stages only the `_p` layers, and only at 0 cm ✓ (code). The Copernicus DEM
   height-error mask (HEM) ✓, the Annual NLCD confidence layer ✓ and SMAP L4 error estimates
   are not staged either. These losses are the cheapest fix in the whole audit.
2. **In the PNW, Stage IV and PRISM are not independent.** The western RFCs build QPE with
   Mountain Mapper, which scales PRISM climatology to HADS/MADIS gauges ✓. PRISM daily uses radar
   only east of the Rockies ✓. The graph's `nexrad → stage4` edge therefore overstates radar in
   our region and leaves out a `PRISM → Stage IV` edge.
3. **The twin's uncertainty budget assumes independence that the lineage contradicts.** SOLUS100
   uses PRISM climate covariates and NED/3DEP terrain covariates (already drawn in the graph).
   The twin forces with PRISM and takes HAND, TWI, slope and the Vs30 slope proxy from 3DEP. So
   the static and dynamic errors share roots, and the budget is missing a covariance term.
4. **The state column needs inputs that are not in the graph yet:** NWIS wells, measured Vs
   profiles and the Soil Velocity Model (SVM), WA DNR geology, and optionally USGS gauges. The
   twin also reads PRISM, SMAP, Stage IV and SNOTEL with its own fetchers, not through gaia-cli
   stores. Edges into the state column must record which code reads each input.
5. **Attribution has to perturb at the roots and edges, not at the products.** Product errors
   are correlated through shared roots, which breaks the independence that Sobol indices assume.
   §7 gives a staged plan: qualitative ranks now, then grouped ensembles in the existing EnKF,
   then Shapley effects for groups that stay dependent.

---

## 1. Findings

| # | Finding | Evidence | Consequence | Fix |
|---|---|---|---|---|
| F1 | NISAR GCOV radiometric terrain correction (RTC) uses the Copernicus 30 m and 90 m DEM ✓ | ASF GCOV docs | The `uncertain` edge `copernicus-glo30 → nisar-gcov-l2` and its gap entry can be closed | Set evidence to `docs` with the ASF ref; delete the gap |
| F2 | Western RFC QPE is Mountain Mapper: PRISM climatology × gauge ratio, on a 1 km MRMS grid ✓. CNRFC historically produced no hourly Stage IV ✓. Nelson et al. recommend treating western RFCs separately ✓ | NOAA VLab, Nelson et al. 2016, AQPI paper | `stage4` and `prism` share gauges and PRISM climatology; NEXRAD's share of Stage IV in the PNW is small | Add a `prism-normals` product node feeding `stage4-qpe`. Give `nexrad → stage4-qpe` the qualifier `region: east-of-Rockies primary; weak in NWRFC/CNRFC`. Confirm NWRFC practice ⚠ |
| F3 | PRISM AN81 radar-aided analyses apply east of the Rockies only ✓ | UCAR Climate Data Guide | No `nexrad → prism-daily` edge is needed for the PNW, but a national graph would need one | Add an optional `region` field on edges |
| F4 | PRISM releases eight versions of each day's grid, from 24 h to 6 months after the day ✓ | Daly et al. 2021 | The same day's forcing changes over time, so lineage without a version or retrieval date cannot be reproduced | Record the PRISM version or retrieval date in the gaia-cli provenance |
| F5 | Copernicus GLO-30 is a DSM: it includes canopy and buildings ✓, uses the EGM2008 datum ✓, and fills voids from other DEMs (FLM layer) ✓ | GEE catalog / Copernicus doc | RTC for OPERA and NISAR uses canopy-top terrain in tall PNW forest. `dem/cop30` must not feed HAND, slope or the Vs30 proxy; the twin correctly uses 3DEP | Add a node note; add to the sensor card; stage HEM |
| F6 | SOLUS PI/RPI exist ✓; gaia-cli stages 0 cm `_p` only ✓ | NRCS SOLUS page; `gaia_cli/datasets/soil.py` | `soil/solus100` cannot feed the 1 m root-zone envelope, and its uncertainty is thrown away. The twin fetches SOLUS separately (`fetch_solus_domain.py`) | Stage all 7 depths with `_l`, `_h` and `_rpi` (gaia-cli prompt P6) |
| F7 | The twin reads PRISM daily (P and Tmean; gaia-cli loads only `ppt`), SMAP (earthaccess), Stage IV, SNOTEL and NWIS with its own fetchers that mirror gaia-cli conventions ✓ | twin `src/data/*` | Drawing `gaia-cli group → state` would claim a read path that does not exist. The versions may also diverge. Resolutions disagree: gaia-cli `prism` is 800 m, while the twin's sensors page says 4 km ✓ (both) | Add a `reader` field on state edges and a gap entry. Resolve 800 m vs 4 km |
| F8 | State inputs missing from the graph: NWIS wells (parameter 72019) ✓, SVM (649 measured Vs profiles) ✓, WA DNR 1:100k geology ✓, Wald–Allen slope proxy ✓; USGS gauges are validation only ✓ | twin sensors page, `fetch_vs30.py` | The state column would be incomplete | Add the nodes (§6) |
| F9 | Seismic in gaia-cli is raw counts with a flat-response approximation ✓. dv/v is synthetic and closed-loop only; no real dv/v is assimilated ✓ | `seismic.py`, twin sensors page | `seismic → Vs` is `planned`, not `twin` | Use evidence `planned`. Point to NoisePy for the waveform → CCF → dv/v chain |
| F10 | SMAP L4 error estimates are biased low by 0.01–0.02 m³/m³ against in situ ✓. Bias-adjusted RMSE in v4 was 0.039 (surface) and 0.026 (root zone) ✓ | Reichle et al. 2019 | Do not use the L4 spread as R or as truth without inflating it | Put this on the card and use inflated R in the EnKF |
| F11 | NISAR SME2: 200 m EASE-Grid 2.0, 400 m for 5+5 MHz ✓; goal 0.06 m³/m³ where VWC < 5 kg/m² ✓; dense vegetation is flagged ✓; the Nov 2026 validated release did not include SME2 ✓ | ASF SME2 docs | PNW conifer will be flagged, as SMAP is | Card; `status: provisional` |
| F12 | NEON soil water content: the reported uncertainty assumed soil-specific calibrations while the sensors used default ones (fixed Dec 2023 for provisional data) ✓; values above about 0.4 should be treated with caution ✓; the algorithm was updated in Nov 2026 ✓ | NEON blog | Results depend on the release | Pin the NEON release (`--release`) |
| F13 | HRRR precipitation in gaia-cli is a rate averaged over the hour ending at `time` ✓ (module docstring), so it is model precipitation, not observed. RRFS v1 is operational in 2026 and HRRR continues for now ✓ | `hrrr.py`, NWS SCN 26-48, NOAA briefing | Do not treat `hrrr` as an independent precipitation observation; there is a sunset risk | Card note. Check whether the field comes from f01 ⚠ |
| F14 | COOP is named in the notes of both `weather-stations` and `rain-gauges` ✓ (yml). HADS feeds both Stage IV and Mountain Mapper ✓ | `lineage-data.yml` | Shared-root detection undercounts: two nodes hold the same network | Split station nodes by network, or declare `overlaps` |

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

# state node (new kind)
- id: sm-rootzone
  kind: state
  label: Root-zone soil moisture
  state:
    quantity: "volumetric water content, 0–1 m"
    grid: "90 m EPSG:5070; daily (hourly Richards columns for storms)"
    native_sigma: "EnKF ensemble spread (16–32 members)"
    code: "gwl-space-time-smooth@29ab772:src/models/soil_state_enkf.py"
```

New evidence values: `twin` (code in the soil twin at a pinned commit) and `planned` (documented,
but synthetic or closed-loop only). Validation rules: edges into `state` must be `twin` or
`planned`; every `state` node has at least one `twin` input or is marked `status: planned`;
`sensor` is required on raw nodes, with fields allowed to be `"unknown"` but not missing;
`method.class` must come from the §5 taxonomy.

---

## 3. Sensor cards: seed values for raw nodes

Native means what one sample physically integrates (support) and how often it is sampled. The
product posting is listed separately where the two differ.

| node | geometry | native support / posting | sampling | measures | dominant uncertainty | product σ |
|---|---|---|---|---|---|---|
| weather-stations | point | gauge orifice, 2 m sensors | ASOS 1–5 min; METAR hourly; COOP once daily; RAWS hourly ⚠ | P, T, RH, wind | undercatch (wind, snow), COOP time-of-observation, siting, mixed network QC | QC flags |
| snotel-scan | point profile | probes at several depths ⚠ (5/10/20/50/100 cm typical) | hourly ✓ | SWE, P, T, θ, Ts | dielectric calibration, pillow bridging, undercatch, high-elevation siting (all corridor θ stations are high ✓), point-to-90 m representativeness (largest R term in the twin ✓) | QC flags |
| rain-gauges | point | orifice | 15 min–hourly (HADS); daily (COOP) | P | undercatch, tip losses at high rates, freezing | none |
| nexrad | radar-volume | 250 m gates × ~1° beam (≈1.7 km at 100 km) ⚠ | volume scan ~4–10 min (VCP) ⚠ | Z, dual-pol | beam blockage (Cascades, Olympics), overshoot, bright band, Z–R | none |
| radiosondes | profile | balloon path | 00/12 UTC | T, RH, wind | sonde-type biases, humidity (solar) | none |
| aircraft-obs | path | flight track | continuous | T, wind | aircraft-type biases | none |
| satellite-radiances | swath | ~12–50 km footprints ⚠ | ~2/day per sensor | radiances | radiative-transfer model, cloud screening, bias correction, land emissivity | none |
| marine-obs | point | – | hourly–daily | SST, SLP | not land-relevant | – |
| ascat | swath | 25 km (12.5 km posting) ⚠ | ~daily, mid-latitudes ⚠ | C-band σ⁰ → surface θ (~1–2 cm) | vegetation, roughness, change-detection baseline, frozen soil | noise estimate in the TU Wien product ⚠ |
| neon-soil-sensors | point profile | capacitance probes at several depths ⚠ | 1 min → 30 min means | θ, Ts | soil-specific vs default calibration ✓, values above ~0.4 suspect ✓ | expanded uncertainty per interval ✓ |
| neon-soil-samples | point | cores, megapit horizons | one-time / periodic | lab properties | lab method, sparsity | lab precision |
| ncss-pedons | point profile | horizons | one-time | lab properties | location precision, site-selection bias | – |
| soil-survey | polygon | SSURGO 1:12k–1:63k; STATSGO 1:250k ⚠ | static | map-unit components | multi-component units, low/RV/high ranges, inclusions | component % |
| landsat | image | 30 m (15 pan, 100 m TIR) | 16 d per satellite; 8 d with L8 + L9 ⚠ | reflectance | clouds (PNW winter), atmospheric correction | QA bits |
| sentinel-2-msi | image | 10/20/60 m | ~5 d with two satellites ⚠ | reflectance | clouds, aerosol, BRDF | SCL, AOT |
| sentinel-1-sar | image | IW ~5×20 m single-look; GRD 10 m | 12 d per satellite; check which units are flying ⚠ | C-band σ⁰ | speckle, calibration, layover and shadow, wet snow | – |
| nisar-sar | image | GCOV 10 or 20 m ✓ | 12 d repeat, ascending + descending ⚠ | L-band covariance | RFI, ionosphere, terrain | look count ⚠ |
| smap-radiometer | swath | ~40 km footprint; 9 km enhanced posting | 6 AM / 6 PM; 2–3 d | TB → θ (~5 cm) | VWC > 5 kg/m² flagged (PNW conifer ✓), RFI | flags only |
| tandem-x | image | X-band InSAR 2010-12 to 2015-01 ✓ → 30 m DSM ✓ | static | surface height | canopy (DSM ✓), void fill ✓, edits ✓ | HEM per pixel ✓ |
| lidar-ifsar | point-cloud | QL2 ≥2 pts/m² ⚠ | many acquisition dates ✓ | bare earth | ground classification under canopy, date mixing | source RMSEz in metadata ⚠ |
| baer-field | point | plots | post-fire | ordinal burn severity | observer variability | – |
| seismometers | point (path for CCF) | station; CCF samples the volume between pairs | HH 100 sps, BH 40 sps ⚠ | ground motion | response metadata, clocks, orientation, station changes. For dv/v: noise-source seasonality, thermal and barometric loading, depth-kernel ambiguity | none |
| infrasound-sensors | point / array | – | 20–100 sps ⚠ | pressure | wind noise, response | none |
| gnss-antennas | point | antenna | 1 Hz–15 s; daily positions | position (also GNSS-IR θ) | multipath, troposphere, antenna changes | formal σ per solution |
| **nwis-wells** (new) | point | screened interval | continuous recorder or field visit ✓ | depth to water (72019) ✓ | screen ≠ water table (confined or perched) ✓, datum, pumping, sparsity | none |
| **vs-profiles** (new) | point profile | 649 measured profiles ✓ | one-time | Vs(z) | method-dependent error, inversion non-uniqueness, depth coverage | ⚠ |
| **wa-dnr-geology** (new) | polygon | 1:100k ✓ | static | lithology | contact position, unit lumping, provisional 4-class crosswalk ✓ | – |

---

## 4. Upstream products: method, code, native uncertainty

| node | class | method | code | product σ | notes |
|---|---|---|---|---|---|
| copernicus-glo30 | edit | edited WorldDEM DSM ✓ | closed (Airbus/DLR) | **HEM** ✓ | DSM; EGM2008 datum |
| 3dep-10m | mosaic | lidar/IfSAR bare-earth mosaic | closed | none | source dates vary ✓ |
| prism-daily | interpolation | climate-aided regression (Daly 2008, 2021) ✓ | closed | none ⚠ | 8 versions per day ✓; radar only east of the Rockies ✓ |
| prism-normals (new) | interpolation | PRISM monthly climatology | closed | none | feeds Mountain Mapper ✓ |
| hrrr-analysis | assimilation | WRF-ARW 3 km + GSI hybrid EnVar + radar ⚠ | WRF, GSI open ⚠ | none in analysis files | precipitation is a model hour-average ✓ |
| stage4-qpe | interpolation / multisensor | RFC QPE mosaic; West = Mountain Mapper ✓ | closed | none | treat western RFCs separately ✓ |
| era5-reanalysis | assimilation | IFS 4D-Var ✓ | closed (OpenIFS licensed) | EDA spread ⚠ | ASCAT in the land analysis ✓ |
| cpc-unified | interpolation | gauge optimal interpolation ⚠ | closed | none | forces SMAP L4 ✓ |
| smap-spl3smp-e | retrieval | L1C Backus–Gilbert TB → τ-ω inversion; SCA-V was baseline through R17 ✓, **check v006** ⚠ | ATBD only | flags | 0.04 requirement |
| smap-spl4smgp | assimilation | Catchment LSM + EnKF on SMAP TB ✓ | GEOSldas (open) ⚠ | ensemble error estimates, biased low ✓ | 0–5 cm and 0–100 cm ✓ |
| nisar-gcov-l2 | retrieval / RTC | area-based RTC + adaptive multilook, Copernicus DEM ✓ | ISCE3 (open) ⚠ | look count / masks ⚠ | 10/20 m UTM ✓ |
| nisar-sme2-l3 | retrieval | multi-model time series on GCOV ✓ | ⚠ | flags | 200 m; provisional ✓ |
| opera-rtc-s1 | retrieval / RTC | burst RTC with GLO-30 | `opera-adt/RTC` (ISCE3) ⚠ | layover/shadow mask ⚠ | 30 m ⚠ |
| sentinel-1-rtc-pc | retrieval / RTC | terrain flattening with PlanetDEM ✓ | closed (Catalyst) ⚠ | none | 10 m |
| sentinel-2-l2a | retrieval | Sen2Cor ✓ | ESA download | SCL, AOT, WVP | – |
| solus100 | ml-prediction | random forest DSM, hybrid training ✓ | ⚠ | **95 % PI + RPI** ✓ | 7 depths ✓ |
| statsgo-kffact | aggregation | area-weighted K, rasterized ✓ | – | none | ~1 km ⚠ |
| nlcd-annual | ml-classification | deep learning, NLCD + LCMAP heritage ✓ | closed | **confidence 1–100** ✓ (truncation artifacts ✓) | Collection 1.2, 1985–2025 ✓ |
| baer-sbs | classification | dNBR → BARC → field check ✓ | – | none | ordinal |
| synoptic-feed | aggregation | pooled networks ✓ | – | QC flags | member networks not recorded ✓ (existing gap) |
| **pnw-svm** (new) | ml / regression | province Vs(z) from 649 profiles ✓ (Grant, Wirth & Stone 2025) | USGS release ✓ | ⚠ | preferred Vs30 anchor ✓ |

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
| **layer drop** (new flag) | the product ships uncertainty and the edge discards it | `soil/solus100`, `dem/cop30`, `nlcd`, `smap-l4` today |

The gaia-cli edges are mostly lossless. The exceptions are layer drops, aggregation and QC
removal, mosaics that mix acquisition times, seismic time-snapping (≤ half a sample, recorded as
`time_offset` ✓), and the flat-response approximation.

---

## 6. Fourth column: hydro-mechanical state

The column stops at the state; there are no hazard metrics. Node kind is `state`. The column
header is "hydro-mechanical state".

| state node | quantity, grid | inputs (evidence, reader) | native σ |
|---|---|---|---|
| `sm-rootzone` | θ over 0–1 m; 90 m, daily (hourly for storms) | `prism` (twin, own fetcher, P/T → Hargreaves PET ✓); `stage4` (twin, storm runs ✓); `nrcs` SNOTEL θ (twin, assimilated, σ 0.03 ✓); `smap` (planned: tested, then left out because of the conifer flag ✓); `soil/solus100` → Saxton–Rawls θwp/θfc/θsat/Ksat (twin, own SOLUS fetch ✓); `dem/usgs10m` → HAND/TWI/slope (twin) | EnKF spread |
| `water-table` | depth to water / water-table elevation; 90 m, daily (EnKF), monthly (baseline) | `nwis-wells` (twin; in the corridor, 1 reading in 2025 ✓); `prism` (twin); `dem/usgs10m` → HAND (twin); `soil/solus100` (twin, specific yield prior) | EnKF spread; kriging variance (baseline) |
| `vs-near-surface` | Vs(z), Vs30 and its state-driven change; 90 m | `pnw-svm` (twin, preferred anchor ✓); `dem/usgs10m` → Wald–Allen proxy (twin, fallback ✓); `wa-dnr-geology` (twin, 4 substrates ✓); `soil/solus100` (twin); `sm-rootzone` and `water-table` → effective stress → G → Vs (twin ✓, state → state); `seismic` → dv/v (planned ✓) | parameters nominal, uncalibrated ✓ |
| `surface-water` (optional) | stage / discharge | USGS gauges (validation ✓); seismic river proxy (planned, `seis-hydro-2-sed` ✓) | – |

The optional `gnss-antennas → sm-rootzone` edge via GNSS-IR is `planned`; the private repo
`gnssir-earthscope-cloud` exists. The state → state edges (θ, water table → Vs) should be drawn
as arcs inside the column.

---

## 7. Uncertainty attribution along the DAG

**Target.** For each state *s*, partition Var(xₛ) at a cell and time among independent error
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
whether SNOTEL weather reaches ERA5 through ISD/SYNOP ⚠.

**Expert-prior hypotheses for estimator 2 to test.**

| state | likely dominant groups | why | test |
|---|---|---|---|
| sm-rootzone | soil hydraulic parameters (SOLUS → Saxton–Rawls); precipitation forcing; observation representativeness | parameters nominal and never updated ✓; ±30 % precipitation perturbation ✓; SNOTEL 1 m match is crude ✓ | grouped open loop |
| water-table | initial condition and specific yield | almost no wells in the corridor in 2025 ✓ | grouped open loop + DFS for wells |
| vs-near-surface | static Vs30 anchor (absolute level); rock-physics parameters (change) | parameters nominal and uncalibrated ✓ | grouped open loop on parameters vs θ/water-table forcing |

---

## 8. Open questions (decisions for Marine)

1. Does "water levels" include surface water (gauges plus the seismic river proxy) as a state
   node, or only groundwater?
2. Should the state column show the twin's current states (`gwl-space-time-smooth`) or the
   target coupled states (`hydrostate` / `mechanicalstate`)? The plan assumes the twin, with
   `hydrostate`/`mechanicalstate` listed as alternative `code` targets.
3. Should region-conditional edges (F2, F3) be drawn for the PNW only, or national with a
   `region` field?

## 9. Sources checked 2026-12-16

- NOAA VLab, Mountain Mapper QPE: https://vlab.noaa.gov/web/wdtd/-/qpe-mountain-mapper
- Nelson et al. 2016, Stage IV assessment: https://repository.library.noaa.gov/view/noaa/15745
- AQPI / CNRFC hourly Stage IV note: https://repository.library.noaa.gov/view/noaa/45331
- UCAR Climate Data Guide, PRISM: https://climatedataguide.ucar.edu/climate-data/prism-high-resolution-spatial-climate-data-united-states-maxmin-temp-dewpoint
- Daly et al. 2021, daily precipitation challenges: https://prism.oregonstate.edu/documents/pubs/Daly2021_Challenges_Mapping_Precip_combined.pdf
- ASF NISAR GCOV: https://nisar-docs.asf.alaska.edu/gcov/ · SME2: https://nisar-docs.asf.alaska.edu/sme2/
- NRCS SOLUS: https://www.nrcs.usda.gov/resources/data-and-reports/soil-landscapes-of-the-united-states-solus
- Copernicus GLO-30 (GEE catalog): https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30_2024_1
- Annual NLCD confidence: https://www.usgs.gov/centers/eros/science/annual-nlcd-land-cover-confidence
- SMAP L4 v4 assessment (Reichle et al. 2019): https://users.monash.edu.au/~jpwalker/papers/james19.pdf
- SMAP L2/L3 passive ATBD rev F: https://smap.jpl.nasa.gov/system/internal_resources/details/original/484_L2_SM_P_ATBD_rev_F_final_Aug2020.pdf
- NEON SWC uncertainty notice: https://www.neonscience.org/impact/observatory-blog/incorrect-measurement-uncertainty-reported-many-soil-water-content
- NWS SCN 26-48 (RRFS): https://www.weather.gov/media/notification/pdf_2026/scn26-048_RRFS_and_REFS_Implementation.aab.pdf
- Code: `gaia-cli@3b2fb42` `src/gaia_cli/datasets/{soil,hrrr,seismic,prism}.py`; twin `@29ab772` `docs/twin/sensors.qmd`, `docs/twin/physics.qmd`, `src/data/fetch_vs30.py`, `src/models/{downscale,attribution}.py`
