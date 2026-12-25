# Human modification by energy production and mining (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/energy-mining/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much the energy production and mining threat class alone (IUCN class 3) modifies each 300 m of the world's land, from 0.0 (no modification) to 1.0 (fully modified), in the third version of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). The value of a threat is "the product of the spatial extent (or "footprint") and the intensity of the land use" (Methods, Eq. 1).

This collection holds 8 items, one per nominal year: the change series 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each item links the authors' 300 m cloud-optimized GeoTIFF where it is, on Zenodo, and carries a web overview hosted with this catalog.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet') HAVING count(*) <> 8
-->

## What the class maps

Tables 1 and 2 of the paper list the threats in this class and the inputs for each (abridged):

| Threat (IUCN number) | Data sources the paper lists |
|---|---|
| Oil & gas production (3.1) | Nighttime flares from DMSP/OLS and VIIRS, OSM oil/gas well points, Oil and Gas Infrastructure Mapping database |
| Mining & quarrying (3.2) | Global mining areas v2, OSM quarry polygons |
| Renewable energy (3.3) | OSM windmills points, World Resources Institute renewable power plants v1.3, TransitionZero Solar Mapper |

## Values by epoch

"Mean (paper)" is Table 5 of the paper (global means at 300 m; a dash where the paper says the data were not available). The other columns were measured by `tools/fetch_cogs.py` over each COG's internal overview at 1/8 resolution (about 2.4 km), as plain pixel means that are not weighted by area, so they differ from the paper's. "Modified land" is the share of mapped pixels above 0.

| Epoch | Series | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---:|---|---:|---:|---:|---:|
| 1990 | 1990-2020 change series | 0.0000 | 0.000001 | 0.0 % | 0.527 |
| 1995 | 1990-2020 change series | 0.0000 | 0.000001 | 0.0 % | 0.527 |
| 2000 | 1990-2020 change series | 0.0000 | 0.000001 | 0.0 % | 0.527 |
| 2005 | 1990-2020 change series | 0.0000 | 0.000001 | 0.0 % | 0.564 |
| 2010 | 1990-2020 change series | 0.0000 | 0.000002 | 0.00 % | 0.544 |
| 2015 | 1990-2020 change series | 0.000010 | 0.000012 | 0.01 % | 0.562 |
| 2020 | 1990-2020 change series | 0.000020 | 0.000016 | 0.01 % | 0.587 |
| 2022 | 2022 map | 0.0015 | 0.0015 | 0.3 % | 0.958 |

## Quickstart

The item index lists every epoch and its COG (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet')
ORDER BY epoch;
```

Read the 2022 values for the Athabasca oil sands, Alberta, Canada at 300 m with GDAL's Python bindings (prints the window's shape and mean):

```python
from osgeo import gdal
import numpy as np

gdal.UseExceptions()
# Zenodo's content URLs end in /content: tell GDAL not to probe for sidecars.
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", "/content")

url = "https://zenodo.org/api/records/14502573/files/HMv20240801_2022s_EX_300.tif/content"
# A 0.5 x 0.5 degree window (the Athabasca oil sands, Alberta, Canada), at 300 m, read by range.
ds = gdal.Translate("", "/vsicurl/" + url, format="MEM", projWin=[-111.8, 57.3, -111.3, 56.8])
h = ds.GetRasterBand(1).ReadAsArray()
print(h.shape, round(float(np.nanmean(h)), 3))
```

## Limitations

- The 2022 map is not part of the change series. The Zenodo record calls it "static" data and says not to "calculate change with 1990-2020 datasets"; it uses newer inputs. Compare 2022 only with 2022.
- Antarctica is not mapped (NaN), and the 90 m version of the 2022 map exists only as [Earth Engine assets](https://developers.google.com/earth-engine/datasets/catalog/TNC_HM_v3_90m_s), which this mirror does not include.
- Zenodo serves the COGs at well under 1 MB/s to one reader and rate-limits requests; a whole-world read at 300 m is slow. The overview in this catalog is for looking, not for analysis.
- In the change series the global mean is below 0.0001 until 2015 (Table 5: 0.0000 in 1990, 0.000020 in 2020) against 0.0015 in 2022: most of this class's inputs exist only for the current year (the paper's Table 1 marks no time series for them).
- The colour ramp stops at 0.85, not 1, so that small values show; values above it take the top colour.

## Licence and citation

CC BY 4.0. Cite: Theobald, D.M., Oakleaf, J.R., Moncrieff, G., Voigt, M., Kiesecker, J. and Kennedy, C.M. (2025). Global extent and change in human modification of terrestrial ecosystems from 1990 to 2022. Scientific Data 12, 489. https://doi.org/10.1038/s41597-025-04892-2. Details, and why the licence is CC BY 4.0, in the [catalog README](../README.md).

See the [agent guide](AGENTS.md) for the layout, CRS, NaN handling and recipes.
