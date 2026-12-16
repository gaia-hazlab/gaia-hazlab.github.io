# Data Lineage

Which raw observations each [`gaia-cli`](https://github.com/gaia-hazlab/gaia-cli) product is built from. Products that share a raw source are not independent checks on each other: SNOTEL feeds both `nrcs` and `prism`, NEXRAD both `stage4` and `hrrr`.

:::{iframe} https://gaia-hazlab.github.io/book/graph/datahub-lineage.html
:width: 100%
Nodes are data, arrows are processing. Solid arrows are gaia-cli processing; dashed and dotted ones rest on upstream documentation.
:::

[Open the graph full page](https://gaia-hazlab.github.io/book/graph/datahub-lineage.html) to see every column.

The graph and the missing-link list live in `book/graph/lineage-data.yml`. Edit that file and run `python book/graph/build_lineage.py`.
