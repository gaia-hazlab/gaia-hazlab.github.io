# Data Lineage

Which raw observations each [`gaia-cli`](https://github.com/gaia-hazlab/gaia-cli) product is built from, which space-time fields the soil twin resolves from them, and which hazards those fields affect. The graph reads left to right: raw observations and static layers (terrain, soil depth, lithology), intermediate products, gaia-cli groups, space-time fields (air temperature, precipitation, soil water, soil temperature, groundwater depth, seismic velocities), and hazards (landslides, floods, liquefaction, wildfire).

Products that share a raw source are not independent checks on each other: SNOTEL feeds both `nrcs` and `prism`, NEXRAD both `stage4` and `hrrr`. Shift-click two nodes in the graph to see the raw sources they share.

:::{iframe} https://gaia-hazlab.github.io/book/graph/datahub-lineage.html
:width: 100%
Nodes are data, arrows are processing. Hover a node to light its lineage; click it for its sensor, method and uncertainty card. Hazard strengths are an expert prior, not computed.
:::

[Open the graph full page](https://gaia-hazlab.github.io/book/graph/datahub-lineage.html) to see every column.

The graph and the missing-link list live in `book/graph/lineage-data.yml`. Edit that file and run `python book/graph/build_lineage.py`. The audit behind the sensor cards, method cards and hazard prior is in `book/graph/lineage-audit.md`.
