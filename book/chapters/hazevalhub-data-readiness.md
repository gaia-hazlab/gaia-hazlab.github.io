---
title: Data readiness
short_title: Data readiness
description: A rubric for whether a geoscience dataset is ready for analysis and ready for training a model for a stated use, applied to 30 curated datasets.
---

:::{note}
**Technical report:** [Measuring the AI readiness of the geosciences](https://gaia-hazlab.github.io/geoscience-ai-readiness/report/ai_readiness_solid_earth.html).
**Rubric, every coded element and a reweighting tool:** [rubric page](https://gaia-hazlab.github.io/geoscience-ai-readiness/rubric/).
**Code, data and agent records:** [gaia-hazlab/geoscience-ai-readiness](https://github.com/gaia-hazlab/geoscience-ai-readiness), archived on Zenodo ([10.5281/zenodo.24990506](https://doi.org/10.5281/zenodo.24990506), all versions).
:::

## Why a benchmark needs a readiness check

A leaderboard score is only as meaningful as the dataset behind it. HazEvalHub's
[nine rules](hazevalhub#the-nine-rules) ask how a benchmark is run; this page asks what its data
documentation lets another team check. The two questions differ: an archive can be open,
documented and readable in the cloud (ready for analysis) and still not say how many independent
events it holds, how its labels were made or which domain its test set leaves (ready for training).

## The rubric

Eleven criteria in two groups:

| Group | Criteria |
|---|---|
| Ready for analysis | A1 provenance and permission, A2 homogenization and physical comparability, A3 quality and gaps, A4 structure and metadata |
| Ready for training, for one stated use | B1 diversity and independence, B2 distribution, B3 noise, B4 augmentation, B5 labels or learning structure, B6 dimensionality, B7 partitioning |

Each criterion is split into the elements its wording names, 72 in all. An element is coded 1 when
the public documentation states it specifically enough that another team could check it (a
value, a count, a file, a rule, a named standard, or a method with its parameters), 0 when it is
absent or mentioned only in general terms, N/A when it does not apply to the stated use, and U when
the source could not be reached. A criterion's share is the elements coded 1 over those coded 1 or
0; A and B are the means of the shares; AI readiness is (A + B) / 2. The report gives the full
method, and the rubric page lets you change the weights.

## What it shows for 30 datasets

Coded on 11 December 2026 from public documentation, each dataset for the use its own authors
state:

| Set | AI readiness |
|---|---|
| Nine curated observational datasets (seismology, fiber sensing, weather, air quality, floods, rivers, sea level, ecology) | 53% to 69% |
| Twenty curated simulation and weather benchmarks | 46% to 75%, mean 61% |

For the nine observational datasets, three elements are missing for seven of the nine: protection
of the test set from tuning and preprocessing leakage (B7.3), redistribution rights including
those of upstream sources (A1.6), and the tracing of derived records to processing code, version
and parameters (A1.7). Two of the nine state no partition at all.

The coding was done by AI agents (three independent coders per element, a skeptic, a quote
checker and calibration judges); every code of 1 carries a verbatim quote and its source. No
person has checked the codes element by element yet.

## Use it on your own dataset

The blank rubric is
[`analysis/instrument/`](https://github.com/gaia-hazlab/geoscience-ai-readiness/tree/main/analysis/instrument)
in the repository, with the element list in `rubric_elements.csv`. A HazEvalHub track that
publishes a test set should fill it in for that test set and link it from the track page.
