# Human modification by transportation and service corridors (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/transportation/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the transportation and service corridors threat class alone (IUCN class 4) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "We mapped two threats associated with the transportation & service corridors class (4), including roads & railways threat (4.1) and utility infrastructure & service lines (4.2)."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/transportation/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Roads & railways (4.1) | OSM highway, primary, secondary/tertiary, residential, and two-track features; OSM railway features |
| Utility infrastructure & service lines (4.2) | OSM power line features, nighttime lights from DMSP/OLS, nighttime lights VIIRS v2.1 |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0178 | 0.0171 | 16.0 % | 1.000 |
| 1995 | 0.0191 | 0.0184 | 16.0 % | 1.000 |
| 2000 | 0.0200 | 0.0192 | 16.0 % | 1.000 |
| 2005 | 0.0204 | 0.0196 | 16.0 % | 1.000 |
| 2010 | 0.0230 | 0.0221 | 16.0 % | 1.000 |
| 2015 | 0.0239 | 0.0229 | 16.0 % | 1.000 |
| 2020 | 0.0241 | 0.0231 | 16.0 % | 1.000 |
| 2022 map | 0.0231 | 0.0217 | 15.3 % | 1.000 |

- The paper's global mean goes from 0.0178 in 1990 to 0.0241 in 2020 (+35 %); 0.0231 on the 2022 map.
- Every epoch reaches 1.0, full modification, somewhere.
- 16.0 % of mapped pixels are above 0 in 2020, against 16.0 % in 1990; on the 2022 map, 15.3 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/transportation/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around the Ruhr, Germany: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- The colour ramp stops at 0.65, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
