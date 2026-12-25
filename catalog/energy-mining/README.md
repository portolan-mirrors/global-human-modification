# Human modification by energy production and mining (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/energy-mining/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the energy production and mining threat class alone (IUCN class 3) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "The primary component threats in the energy production & mining threat class are oil & gas extraction (3.1), mining & quarrying; (3.2), and renewable-energy (power plant production; 3.3)."

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Oil & gas production (3.1) | Nighttime flares from DMSP/OLS and VIIRS, OSM oil/gas well points, Oil and Gas Infrastructure Mapping database |
| Mining & quarrying (3.2) | Global mining areas v2, OSM quarry polygons |
| Renewable energy (3.3) | OSM windmills points, World Resources Institute renewable power plants v1.3, TransitionZero Solar Mapper |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0000 | 0.000001 | 0.0 % | 0.527 |
| 1995 | 0.0000 | 0.000001 | 0.0 % | 0.527 |
| 2000 | 0.0000 | 0.000001 | 0.0 % | 0.527 |
| 2005 | 0.0000 | 0.000001 | 0.0 % | 0.564 |
| 2010 | 0.0000 | 0.000002 | 0.00 % | 0.544 |
| 2015 | 0.000010 | 0.000012 | 0.01 % | 0.562 |
| 2020 | 0.000020 | 0.000016 | 0.01 % | 0.587 |
| 2022 map | 0.0015 | 0.0015 | 0.3 % | 0.958 |

- The paper's global mean goes from 0.000010 in 2015 to 0.000020 in 2020 (+100 %); 0.0015 on the 2022 map.
- The overview maximum ranges from 0.527 to 0.958 across epochs.
- 0.01 % of mapped pixels are above 0 in 2020, against 0.0 % in 1990; on the 2022 map, 0.3 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around the Athabasca oil sands, Alberta, Canada: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- In every epoch of the change series the global mean stays below 0.0001 (Table 5: 0.0000 in 1990, 0.000020 in 2020) against 0.0015 in 2022: most of this class's inputs exist only for the current year (the paper's Table 1 marks no time series for them).
- The colour ramp stops at 0.85, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
