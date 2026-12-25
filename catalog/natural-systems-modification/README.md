# Human modification by natural systems modification (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the natural systems modification threat class alone (IUCN class 7) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "We buffered the reservoir polygons by 1 km and then masked them using the ESA watermask v4 ... We excluded Lake Victoria (Africa) as a reservoir based on expert regional feedback."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Dams & water management/use (7.2) | Reservoir polygons from GRanD v1.3, GeoDAR v1.1, ESA water mask v4 |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0020 | 0.0022 | 0.3 % | 0.780 |
| 1995 | 0.0021 | 0.0023 | 0.3 % | 0.780 |
| 2000 | 0.0021 | 0.0023 | 0.3 % | 0.780 |
| 2005 | 0.0021 | 0.0023 | 0.3 % | 0.780 |
| 2010 | 0.0021 | 0.0023 | 0.3 % | 0.780 |
| 2015 | 0.0021 | 0.0023 | 0.3 % | 0.780 |
| 2020 | 0.0021 | 0.0023 | 0.3 % | 0.780 |
| 2022 map | 0.0023 | 0.0025 | 0.4 % | 0.780 |

- The paper's global mean goes from 0.0020 in 1990 to 0.0021 in 2020 (+5 %); 0.0023 on the 2022 map.
- No pixel of the overview exceeds 0.78 in any epoch: the class tops out there.
- 0.3 % of mapped pixels are above 0 in 2020, against 0.3 % in 1990; on the 2022 map, 0.4 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around the Three Gorges reservoir, China: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- The colour ramp stops at 0.8, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
