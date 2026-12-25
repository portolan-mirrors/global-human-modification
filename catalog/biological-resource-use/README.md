# Human modification by biological resource use (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the biological resource use threat class alone (IUCN class 5) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "We simplified the calculation to ignore forest regrowth, because data were available only since 2001 and because of the broad variation of growth rates."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Logging & wood harvesting (5.3) | Global forest loss v1.11, Global land cover, MODIS burned area |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | - | 0.0000 | 0.0 % | 0.000 |
| 1995 | - | 0.0000 | 0.0 % | 0.000 |
| 2000 | - | 0.0000 | 0.0 % | 0.000 |
| 2005 | 0.0004 | 0.0003 | 0.3 % | 0.300 |
| 2010 | 0.0009 | 0.0008 | 0.6 % | 0.300 |
| 2015 | 0.0015 | 0.0014 | 1.0 % | 0.300 |
| 2020 | 0.0023 | 0.0022 | 1.5 % | 0.300 |
| 2022 map | 0.0023 | 0.0022 | 1.5 % | 0.300 |

- The paper's global mean goes from 0.0004 in 2005 to 0.0023 in 2020 (+475 %); 0.0023 on the 2022 map.
- No pixel of the overview exceeds 0.3 in any epoch: the class tops out there.
- 1.5 % of mapped pixels are above 0 in 2020, against 0.0 % in 1990; on the 2022 map, 1.5 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around logged forest in Sarawak, Malaysia: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- Every pixel is 0 in 1990, 1995, 2000 (measured): the paper's Table 5 prints a dash for these years, "data were not available for those time periods". Do not read 0 there as "no logging".
- The colour ramp stops at 0.3, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
