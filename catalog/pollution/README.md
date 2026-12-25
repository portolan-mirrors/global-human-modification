# Human modification by pollution (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/pollution/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the pollution threat class alone (IUCN class 9) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "Data on garbage/solid waste was used only in the ~2022 dataset, while air pollution was used in both the time-series and ~2022 datasets."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place, except 2015 (a hosted COG copy, see Limitations); each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Garbage & solid waste (9.4) | OSM landfill polygons |
| Air pollution (9.5) | ESA Sentinel-5P nitrogen dioxide |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area; for 2015, over an 8 x 8 average of the whole file.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0038 | 0.0036 | 98.3 % | 0.090 |
| 1995 | 0.0038 | 0.0036 | 98.3 % | 0.090 |
| 2000 | 0.0039 | 0.0036 | 98.9 % | 0.090 |
| 2005 | 0.0041 | 0.0038 | 98.9 % | 0.090 |
| 2010 | 0.0042 | 0.0039 | 98.9 % | 0.090 |
| 2015 | 0.0044 | 0.0040 | 98.9 % | 0.090 |
| 2020 | 0.0044 | 0.0040 | 98.9 % | 0.090 |
| 2022 map | 0.0044 | 0.0041 | 99.6 % | 0.841 |

- The paper's global mean goes from 0.0038 in 1990 to 0.0044 in 2020 (+16 %); 0.0044 on the 2022 map.
- The overview maximum ranges from 0.09 to 0.841 across epochs.
- 98.9 % of mapped pixels are above 0 in 2020, against 98.3 % in 1990; on the 2022 map, 99.6 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around Delhi, India: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- Zenodo's 2015 file (`HMv20240801_2015c_PO.tif`) is not a cloud-optimized GeoTIFF (one-row strips, no overviews), so this catalog hosts a COG copy with the same values, and the 2015 item's `data` asset is that copy, on Source Cooperative, not Zenodo. Its grid also differs from the other files: 53,805 rows from 85.00 to -60.00 degrees latitude, not 90 to -90.
- The colour ramp stops at 0.05, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
