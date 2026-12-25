# Human modification by agriculture (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/agriculture/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the agriculture threat class alone (IUCN class 2) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "Note that activities associated with timber harvest (e.g., clear cut) are included in the biological resource use threat (see below)."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/agriculture/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Annual/per. non-timber croplands (2.1) | ESA CCI land cover 300 (crop), Global Cropland Database, Global Cropland Intensity, Global Cropland Extent Product |
| Wood & pulp plantations (2.2) | Tree plantations, Global land cover |
| Livestock farming & ranching (2.3) | ESA CCI land cover 300 (pasture), Gridded Livestock of the World v4 |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0566 | 0.0511 | 46.3 % | 0.732 |
| 1995 | 0.0569 | 0.0513 | 46.3 % | 0.751 |
| 2000 | 0.0575 | 0.0518 | 46.4 % | 0.751 |
| 2005 | 0.0581 | 0.0521 | 46.6 % | 0.749 |
| 2010 | 0.0588 | 0.0527 | 46.7 % | 0.749 |
| 2015 | 0.0597 | 0.0533 | 41.4 % | 0.749 |
| 2020 | 0.0607 | 0.0541 | 41.8 % | 0.746 |
| 2022 map | 0.0671 | 0.0602 | 47.7 % | 0.767 |

- The paper's global mean goes from 0.0566 in 1990 to 0.0607 in 2020 (+7 %); 0.0671 on the 2022 map.
- The overview maximum ranges from 0.732 to 0.767 across epochs.
- 41.8 % of mapped pixels are above 0 in 2020, against 46.3 % in 1990; on the 2022 map, 47.7 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/agriculture/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around cropland in Mato Grosso, Brazil: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- The colour ramp stops at 0.5, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
