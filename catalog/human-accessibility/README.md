# Human modification by human accessibility (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the human accessibility threat class alone (IUCN class 6) modifies each 300 m of the world's land, from 0.0 (none) to 1.0 (full), in version 3 of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). From the Methods: "Human activities (termed "intrusions" in the threat taxonomy) themselves are an important threat to biological diversity that include various human activities and uses that do not result in land cover transformation"

8 items, one per nominal year: 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each data asset is the authors' COG on Zenodo, linked in place; each item also has a 2.4 km web overview.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Threats and inputs, from the paper's Tables 1 and 2 (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Human accessibility (6.1) | Population densities from GHSL, OSM recreational trails/paths |

## Values by epoch

Paper: Table 5, global means at 300 m (a dash: "data were not available"). The rest: measured over each file's 1/8 overview (2.4 km), unweighted by area.

| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---|---:|---:|---:|---:|
| 1990 | 0.0142 | 0.0130 | 66.9 % | 0.090 |
| 1995 | 0.0144 | 0.0132 | 67.0 % | 0.090 |
| 2000 | 0.0145 | 0.0132 | 67.2 % | 0.090 |
| 2005 | 0.0147 | 0.0134 | 67.3 % | 0.090 |
| 2010 | 0.0148 | 0.0135 | 67.4 % | 0.090 |
| 2015 | 0.0149 | 0.0135 | 67.5 % | 0.090 |
| 2020 | 0.0150 | 0.0136 | 67.6 % | 0.090 |
| 2022 map | 0.0151 | 0.0137 | 67.7 % | 0.090 |

- The paper's global mean goes from 0.0142 in 1990 to 0.0150 in 2020 (+6 %); 0.0151 on the 2022 map.
- No pixel of the overview exceeds 0.09 in any epoch: the class tops out there.
- 67.6 % of mapped pixels are above 0 in 2020, against 66.9 % in 1990; on the 2022 map, 67.7 %.

## Quickstart

Epochs and their COGs, from the item index (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/items.parquet')
ORDER BY epoch;
```

Python that reads the 300 m values around the countryside west of Nairobi, Kenya: the [agent guide](AGENTS.md).

## Limitations

- Change means within 1990-2020; the 2022 map uses newer inputs ("do not calculate change with 1990-2020 datasets"). Antarctica, the 90 m map and Zenodo's slow serving: [catalog README](../README.md).
- The records name this class HI and the paper HA ("HA and HI are interchangeable"). Its values are small everywhere: the overview maximum is 0.090.
- The colour ramp stops at 0.1, not 1, so that small values show; values above it take the top colour.

License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite https://doi.org/10.1038/s41597-025-04892-2. [Agent guide](AGENTS.md).
