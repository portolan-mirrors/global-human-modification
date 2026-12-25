# Human modification, all threats combined (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/overall/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much all threats combined modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). On appropriate use, the paper: "To make comparisons to other area-based statistics, such as the number of square kilometers of built-up lands derived from a land cover map, we recommend converting the raw H values to a measure of area, which requires specifying a value to threshold H values to classes ... Because estimates of area are sensitive to the threshold values, we recommend using sensitivity analyses"

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet') HAVING count(*) <> 8
-->

## What the index combines

All 16 threats of the eight classes, each H = footprint x intensity (Methods, Eq. 1), combined so that it "minimizes confounding effects caused by double-counting similar datasets"; the classes are this catalog's other collections.

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0881 | 0.0811 | 98.3 % | 1.000 |
| 1995 | 0.0899 | 0.0828 | 98.3 % | 1.000 |
| 2000 | 0.0917 | 0.0844 | 98.9 % | 1.000 |
| 2005 | 0.0937 | 0.0860 | 98.9 % | 1.000 |
| 2010 | 0.0975 | 0.0894 | 98.9 % | 1.000 |
| 2015 | 0.1004 | 0.0919 | 98.9 % | 1.000 |
| 2020 | 0.1030 | 0.0943 | 98.9 % | 1.000 |
| 2022 map | 0.1120 | 0.1024 | 99.6 % | 1.000 |

- The paper's global mean goes from 0.0881 in 1990 to 0.1030 in 2020 (+17 %); 0.1120 on the 2022 map.
- Every epoch reaches 1.0, full modification, somewhere.
- 98.9 % of mapped pixels are above 0 in 2020, against 98.3 % in 1990; on the 2022 map, 99.6 %.

Share of mapped pixels in the paper's classes ("very low (H < 0.01), low (H = 0.01-0.1), ... moderate (H = 0.1-0.4), ... high, and ... very high modification (H > 0.7)"). Counted per pixel, not per km2, so the far north, mostly very low, weighs more than its area; compare trends with the paper, not levels:

| Epoch | very low | low | moderate | high | very high |
|---:|---:|---:|---:|---:|---:|
| 1990 | 53.3 % | 25.2 % | 15.1 % | 5.8 % | 0.6 % |
| 1995 | 53.3 % | 24.8 % | 15.2 % | 5.9 % | 0.7 % |
| 2000 | 53.1 % | 24.7 % | 15.4 % | 6.0 % | 0.8 % |
| 2005 | 52.7 % | 24.8 % | 15.5 % | 6.2 % | 0.9 % |
| 2010 | 52.4 % | 24.4 % | 15.7 % | 6.5 % | 1.0 % |
| 2015 | 53.0 % | 23.2 % | 16.0 % | 6.7 % | 1.1 % |
| 2020 | 52.6 % | 23.0 % | 16.4 % | 6.8 % | 1.2 % |
| 2022 | 51.3 % | 23.5 % | 16.4 % | 7.0 % | 1.8 % |

For 2022 the paper reports 43 %, 27 %, 20 %, 8 % and 2 % "globally".

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around the Pearl River Delta, China: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
