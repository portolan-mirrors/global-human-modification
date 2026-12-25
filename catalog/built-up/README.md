# Human modification by residential, commercial and recreation areas (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/built-up/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the residential, commercial and recreation areas threat class alone (IUCN class 1) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "The GHSL data provide information on structures only (buildings, etc.) while the WC and GISA maps also include non-building built-up areas, such as roads and parking lots."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/built-up/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Housing & urban areas (1.1) | Global Human Settlement Layer vR2023A (GHSL), Global Impervious Surface Area, ESA WorldCover |
| Commercial & industrial areas (1.2) | OSM commercial and industrial sites, World Resources Institute non-renewable power v1.3, OSM power plant polygons |
| Tourism & recreation areas (1.3) | OSM golf courses and winter resorts polygons |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0043 | 0.0041 | 3.8 % | 0.874 |
| 1995 | 0.0050 | 0.0048 | 3.9 % | 0.873 |
| 2000 | 0.0057 | 0.0055 | 4.0 % | 0.873 |
| 2005 | 0.0065 | 0.0062 | 4.3 % | 0.905 |
| 2010 | 0.0074 | 0.0070 | 4.5 % | 0.905 |
| 2015 | 0.0085 | 0.0080 | 4.8 % | 0.905 |
| 2020 | 0.0097 | 0.0090 | 5.1 % | 0.905 |
| 2022 map | 0.0157 | 0.0146 | 5.9 % | 0.988 |

- The paper's global mean goes from 0.0043 in 1990 to 0.0097 in 2020 (+126 %); 0.0157 on the 2022 map.
- The overview maximum ranges from 0.873 to 0.988 across epochs.
- 5.1 % of mapped pixels are above 0 in 2020, against 3.8 % in 1990; on the 2022 map, 5.9 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/built-up/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around Lagos, Nigeria: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
