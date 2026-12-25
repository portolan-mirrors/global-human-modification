# Global Human Modification v3

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/catalog.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

A Portolan mirror of the third version of the global human modification datasets by David M. Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025, *Scientific Data* 12, 489](https://doi.org/10.1038/s41597-025-04892-2)). For each 300 m pixel of land except Antarctica the index gives the degree of human modification of terrestrial ecosystems, from 0.0 to 1.0, built from 16 threats of the IUCN threat classification grouped into eight classes. The authors publish a change series for 1990-2020 in five-year steps and a separate 2022 map, overall and per class. The authors expect it to support reporting on the CBD's Global Biodiversity Framework: the headline indicator for Goal A is the extent of natural ecosystems, and "HM provides a fit-for-purpose, operational estimation of 'natural' defined as the complement of human modified".

The paper validates the 2022 map against the Global Land Use Emergent Dataset: "the root-mean squared error (RMSE) for the HM v3 dataset was 0.180 and 0.178 (300 and 90 m)".

## Collections

| Collection | Threat class | Items | Docs |
|---|---|---:|---|
| [Human modification, all threats combined (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/overall/collection.json) | `AA` | 8 | [README](overall/README.md) · [AGENTS](overall/AGENTS.md) |
| [Human modification by agriculture (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/agriculture/collection.json) | `AG` (IUCN 2) | 8 | [README](agriculture/README.md) · [AGENTS](agriculture/AGENTS.md) |
| [Human modification by residential, commercial and recreation areas (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/built-up/collection.json) | `BU` (IUCN 1) | 8 | [README](built-up/README.md) · [AGENTS](built-up/AGENTS.md) |
| [Human modification by energy production and mining (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/energy-mining/collection.json) | `EX` (IUCN 3) | 8 | [README](energy-mining/README.md) · [AGENTS](energy-mining/AGENTS.md) |
| [Human modification by biological resource use (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/collection.json) | `FR` (IUCN 5) | 8 | [README](biological-resource-use/README.md) · [AGENTS](biological-resource-use/AGENTS.md) |
| [Human modification by human accessibility (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/collection.json) | `HI` (IUCN 6) | 8 | [README](human-accessibility/README.md) · [AGENTS](human-accessibility/AGENTS.md) |
| [Human modification by natural systems modification (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/collection.json) | `NS` (IUCN 7) | 8 | [README](natural-systems-modification/README.md) · [AGENTS](natural-systems-modification/AGENTS.md) |
| [Human modification by pollution (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/pollution/collection.json) | `PO` (IUCN 9) | 8 | [README](pollution/README.md) · [AGENTS](pollution/AGENTS.md) |
| [Human modification by transportation and service corridors (300 m, 1990-2022)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/transportation/collection.json) | `TI` (IUCN 4) | 8 | [README](transportation/README.md) · [AGENTS](transportation/AGENTS.md) |

## What is mirrored, and where the bytes are

- Zenodo record [16907328](https://zenodo.org/records/16907328) (Global human modification datasets of terrestrial ecosystems from 1990 to 2020, DOI [10.5281/zenodo.16907328](https://doi.org/10.5281/zenodo.16907328)): 63 GeoTIFFs, 198.9 GB.
- Zenodo record [14502573](https://zenodo.org/records/14502573) (Global human modification datasets of terrestrial ecosystems for 2022, DOI [10.5281/zenodo.14502573](https://doi.org/10.5281/zenodo.14502573)): 9 GeoTIFFs, 29.6 GB.
- 71 of them are COGs, linked in place: Zenodo answers cross-origin range requests (`Access-Control-Allow-Origin: *`, HTTP 206), so browsers and GDAL read them directly. It serves them slowly (measured at about 0.65 MB/s for one download) and rate-limits requests, which is why this mirror does not copy 228 GB.
- `HMv20240801_2015c_PO.tif` is not a COG (one-row strips, no overviews), so this catalog hosts a COG copy with the same values (2.3 GB) as the [`pollution-2015`](pollution/pollution-2015/pollution-2015.json) item's data.
- Hosted here on Source Cooperative: the STAC JSON, one item index per collection, an RGBA web overview per item (about 2.4 km), styles, thumbnails and these docs, and the COG copy above.
- Not included: the [2025-2040 forecasts](https://zenodo.org/records/23010502) (CC BY-NC 4.0, a non-commercial licence) and the 90 m 2022 map, which is only on [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/TNC_HM_v3_90m_s).

## Licence

**CC BY 4.0.** Credit the authors and cite the paper. Why CC BY 4.0:

- both Zenodo records carry the licence `cc-by-4.0` (their API's `license` field);
- the paper's Data Records section: "The human modification datasets are licensed under CC BY 4.0" ([PMC copy](https://pmc.ncbi.nlm.nih.gov/articles/PMC11985953/));
- Google's [Earth Engine catalog page](https://developers.google.com/earth-engine/datasets/catalog/TNC_HM_v3_90m_s) for the 2022 90 m assets lists "CC-BY-4.0", and the [GEE Community Catalog v3 page](https://gee-community-catalog.org/projects/ghm-v3/) says "CC BY 4.0".

CC BY-SA 4.0 has also been reported for this data. The only page found to say so was a GEE community catalog page for gHM v1.5, an earlier version of the dataset (it showed in a web search in December 2026, but its address, `samapriya.github.io/awesome-gee-community-datasets/projects/ghm/`, no longer resolves). Every source for v3, the authors' own included, says CC BY 4.0, so this mirror uses it.

Cite: Theobald, D.M., Oakleaf, J.R., Moncrieff, G., Voigt, M., Kiesecker, J. and Kennedy, C.M. (2025). Global extent and change in human modification of terrestrial ecosystems from 1990 to 2022. Scientific Data 12, 489. https://doi.org/10.1038/s41597-025-04892-2.

## Maintenance

Built from [github.com/portolan-mirrors/global-human-modification](https://github.com/portolan-mirrors/global-human-modification). A weekly job checks both Zenodo records for a new version and republishes what changed; see the repository README. Contact: nissim@radiant.earth.

Start with the [agent guide](AGENTS.md).
