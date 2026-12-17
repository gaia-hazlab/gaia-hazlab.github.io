---
title: Data AI readiness
short_title: Data AI readiness
description: An 11-criterion rubric for whether a geoscience dataset is ready for analysis and ready for training a model for a stated use, applied to 30 datasets and 184 records labeled AI-ready.
---

:::{note}
[Technical report](https://gaia-hazlab.github.io/geoscience-ai-readiness/report/ai_readiness_solid_earth.html) ·
[Rubric page: every coded element, with reweighting](https://gaia-hazlab.github.io/geoscience-ai-readiness/rubric/) ·
[Code and data](https://github.com/gaia-hazlab/geoscience-ai-readiness), archived on Zenodo ([10.5281/zenodo.24990506](https://doi.org/10.5281/zenodo.24990506))
:::

```{figure} ../img/ai-readiness/analysis-ready-is-not-ai-ready.png
:name: fig-ai-ready-teaser
:alt: Archives are analysis ready (A1 to A4); curated datasets are ready for training for one stated use (B1 to B7); trained models are tested on how they generalize and then run over the whole archive.
:width: 100%
Of 92 scored criteria in 9 curated datasets, 6 are fully documented. Of 184 records labeled AI-ready, 8% state a test split another team could check.
```

## The rubric

| | Criterion (short name in the figures) | The documentation states |
|---|---|---|
| **A1** | **Source**: provenance and permission | source, version, identifier, license (including any limit on training), redistribution |
| **A2** | **Units**: comparability | units, time base, coordinates, instrument response, transformations |
| **A3** | **Gaps**: quality and gaps | quality flags, gaps, fill values, exclusions |
| **A4** | **Format**: structure and access | data dictionary, axes, manifest, a loader |
| **B1** | **Diversity**: diversity and independence | independent events, sites, regions, time span |
| **B2** | **Balance**: distribution | input and target distributions, rare conditions, known shifts |
| **B3** | **Noise** | what counts as signal and as noise for the use |
| **B4** | **Augment**: augmentation | each transformation and why it preserves the target |
| **B5** | **Labels** | how targets were made, checked and how uncertain they are |
| **B6** | **Scale**: dimensionality and scale | sample shape, resolution, independent samples |
| **B7** | **Partition**: domain partition | the split, its grouping unit, and the domain the test set holds out |

A (**ready for analysis**) holds for any use. B (**ready for training**) is judged for one stated use.
The 11 criteria split into 71 elements. Each is coded 1 when another team could check it from the
public documentation. A criterion's score is the share of its applicable elements coded 1.
A and B are the mean scores of their criteria; AI readiness = (A + B) / 2. Weights are adjustable on the rubric page.

## What it shows

```{figure} ../img/ai-readiness/training-readiness-by-task.png
:name: fig-ai-ready-disks
:alt: Disk matrix of nine curated datasets by criteria A1 to B7; few disks are full, and Earthquakes and Rivers have empty B7 disks.
:width: 100%
Nine curated observational datasets, each for the use its authors state. Each disk is one criterion's score; a dash means it does not apply. Earthquakes and Rivers state no partition (B7).
```

```{figure} ../img/ai-readiness/ai-ready-records.png
:name: fig-ai-ready-records
:alt: Bar chart of 184 records labeled AI-ready; most mention provenance and structure, few state noise, distribution or partition specifically.
:width: 100%
Of 184 Earth and environmental records labeled AI-ready, 8% state a partition another team could check.
```

```{figure} ../img/ai-readiness/volume-vs-ai-readiness.png
:name: fig-ai-ready-volume
:alt: Scatter of archive volume against AI readiness for observational datasets and simulation sets.
:width: 100%
AI readiness against the size of the archive each dataset draws from: 52% to 68% for nine observational datasets, 45% to 81% for six simulation sets; simulation archives at 61%, the mean of 20 curated benchmarks.
```

The 30 datasets (9 observational, 21 simulated) were coded by AI agents on 11 December 2026, each code of 1
with a verbatim quote and source; the 184 records were coded by a model on 7 December 2026. No person has
checked the codes yet.

## Use it on your dataset

Fill in the blank rubric,
[`analysis/instrument/rubric_elements.csv`](https://github.com/gaia-hazlab/geoscience-ai-readiness/blob/main/analysis/instrument/rubric_elements.csv).
HazEvalHub benchmark tracks that publish a test set should fill it in and link it from the track page.

Figures: © 2026 Marine A. Denolle and co-authors, licensed
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); unmodified from
[geoscience-ai-readiness, commit 8b8dee3](https://github.com/gaia-hazlab/geoscience-ai-readiness/tree/8b8dee3/paper/jgrmlc_commentary/figures/out)
(71-element rubric, 17 December 2026; earlier release archived as [10.5281/zenodo.25295562](https://doi.org/10.5281/zenodo.25295562))
(`teaser.png`, `figure1_slide.png`, `audit_slide.png`, `figure2_slide.png`), the figures of Denolle et al.,
*JGR: Machine Learning and Computation* (in preparation).
