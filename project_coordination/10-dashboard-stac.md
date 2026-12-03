# Dashboard driven by STAC: decision record

> **Status: decided, 2026-12-02.** The dashboard is its own repository,
> [gaia-hazlab/gaia-dashboard](https://github.com/gaia-hazlab/gaia-dashboard), live at
> <https://gaia-hazlab.github.io/gaia-dashboard/>. This page keeps the proposal and what the review
> changed. The mockup that #65 first carried (37,951 lines in 82 files) moved there as about 1,500
> hand-written lines. The website's own `website/dashboard.html` is unchanged.

## The problem

`website/dashboard.html` lists its layers in a JavaScript array inside the page: 17 layers, a
Washington-only extent. Showing another project means editing that HTML. Each project publishes its
own 3D viewer, and nothing pointed from one to the next.

## What was decided

| Question | Decision | Why |
|---|---|---|
| Where the dashboard lives | its own repository, not the website | review of #65: too large to review inside the website, which is a landing page |
| How content is written | one TOML file per project, turned into a static STAC 1.1 catalog in CI, never committed | a layer is 6 to 10 readable lines; pull requests stay small |
| What the page renders | 2D only: footprints, stations, events, outlines, exposure layers | 3D stays in each project's viewer, reached through `rel: alternate` links |
| Staged data | link out to gaia-cli stores in [zarr-viewer](https://source-cooperative.github.io/zarr-viewer/), read from the gaia-cli STAC catalog on Kopah | stores staged by gaia-cli already open in external viewers; nothing is copied (gaia-dashboard#1) |
| Dependencies | Leaflet only, Python standard library for the builder | maintainable without AI or a build toolchain |

## How projects connect

| Project | 3D viewer | Data behind it |
|---|---|---|
| Washington DataHub | none | GeoJSON in `gaia-hazlab/catalog`, pinned to a commit |
| Cascadia offshore catalog | `denolle-lab.github.io/cascadia_obs_ensemble/` | inlined in the page (snapshot in the dashboard) |
| Cascadia Offshore Sensor Atlas | `coszo.org/atlas/` | `atlas/sensors.json` |
| Mount Rainier | source-simulation and digital-model pages | release asset, data bundle |
| Peters Dome avalanche (Denali) | 3D Atlas prototype (gaia-peters-dome#6) | Zarr store staged with gaia-cli, opens in zarr-viewer |

Exposure and impact layers (population, FEMA National Risk Index, power plants, transmission lines,
bridges, rail) are a shared 2D context, read live from public services, Washington only for now.

## Marker convention for every GAIA atlas

| Sensor | Marker | Size | Edge |
|---|---|---|---|
| Seismometer | ▲ upright triangle (`triangle-up`) | 12 px | black, 1 px |
| Infrasound | ▼ inverted triangle (`triangle-down`) | 12 px | black, 1 px |
| Other point sensors (met, hydro, snow) | ● circle | 8 px | black, 1 px |

Upright triangles for seismometers are the common convention. Infrasound has none (the IMS network
appears as inverted triangles in seismo-acoustic papers; the Alaska Earthquake Center uses circles; an
AVO map uses diamonds), so the inverted triangle pairs ground and air sensors. Applied in the dashboard
and the Peters Dome atlas; the Cascadia, COSZO and Rainier atlases would adopt it in their own
repositories.

## Steps

| # | Step | Where | State |
|---|---|---|---|
| 1 | Proposal, mockup, review | #65 | done; mockup removed from this repository |
| 2 | Dashboard repository, tests, Pages deploy | gaia-hazlab/gaia-dashboard | done |
| 3 | Links to gaia-cli stores and zarr-viewer | gaia-dashboard#1 | in review |
| 4 | Peters Dome atlas reads the gaia-cli store instead of its own copy | gaia-peters-dome#6 | planned |
| 5 | Website navigation points to the new dashboard | this repository | open |
| 6 | Each project publishes its own collection or stages with gaia-cli; snapshots go away | project repositories | open |
| 7 | Exposure layers beyond Washington (Oregon, Alaska), paging past the 2,000-record limit | gaia-dashboard | open |

## Open questions

1. Should the dashboard's root catalog become a child of the gaia-cli catalog, or the reverse?
2. Styling and menu hints are `gaia:` fields with no schema. Publish a small extension, or not?
3. Live third-party endpoints (ArcGIS feature queries, NASA GIBS WMS) as assets, or snapshots in
   object storage?
4. For the 172,340 Cascadia events (catalog v4, not copied while the paper is out): GeoParquet,
   FlatGeobuf or PMTiles, or a gaia-cli store?

Not checked: the catalog has not been run through `stac-validator`.
