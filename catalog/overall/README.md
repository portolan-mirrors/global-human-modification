# Human modification, all threats combined (300 m, 1990-2022)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/overall/collection.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

How much all threats combined modifies each 300 m of the world's land, from 0.0 (no modification) to 1.0 (fully modified), in the third version of the human modification index by David Theobald and colleagues at The Nature Conservancy ([Theobald et al. 2025](https://doi.org/10.1038/s41597-025-04892-2)). The value of a threat is "the product of the spatial extent (or "footprint") and the intensity of the land use" (Methods, Eq. 1).

This collection holds 8 items, one per nominal year: the change series 1990-2020 every five years (Zenodo record [16907328](https://zenodo.org/records/16907328)) and the 2022 map (record [14502573](https://zenodo.org/records/14502573)). Each item links the authors' 300 m cloud-optimized GeoTIFF where it is, on Zenodo, and carries a web overview hosted with this catalog.
<!--
SELECT count(*) FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet') HAVING count(*) <> 8
-->

## Values by epoch

"Mean (paper)" is Table 5 of the paper (global means at 300 m; a dash where the paper says the data were not available). The other columns were measured by `tools/fetch_cogs.py` over each COG's internal overview at 1/8 resolution (about 2.4 km), as plain pixel means that are not weighted by area, so they differ from the paper's. "Modified land" is the share of mapped pixels above 0.

| Epoch | Series | Mean (paper, 300 m) | Mean (overview) | Modified land | Maximum (overview) |
|---:|---|---:|---:|---:|---:|
| 1990 | 1990-2020 change series | 0.0881 | 0.0811 | 98.3 % | 1.000 |
| 1995 | 1990-2020 change series | 0.0899 | 0.0828 | 98.3 % | 1.000 |
| 2000 | 1990-2020 change series | 0.0917 | 0.0844 | 98.9 % | 1.000 |
| 2005 | 1990-2020 change series | 0.0937 | 0.0860 | 98.9 % | 1.000 |
| 2010 | 1990-2020 change series | 0.0975 | 0.0894 | 98.9 % | 1.000 |
| 2015 | 1990-2020 change series | 0.1004 | 0.0919 | 98.9 % | 1.000 |
| 2020 | 1990-2020 change series | 0.1030 | 0.0943 | 98.9 % | 1.000 |
| 2022 | 2022 map | 0.1120 | 0.1024 | 99.6 % | 1.000 |

The paper groups the index into classes: "very low (H < 0.01), low (H = 0.01-0.1), ... moderate (H = 0.1-0.4), ... high, and ... very high modification (H > 0.7)". Share of mapped pixels in each class, from the same overview level. Pixels are counted, not weighted by area: a pixel in EPSG:4326 covers less ground toward the poles, so the far north, mostly very low, counts for more than its area. Compare the trend, not the level, with the paper's shares:

| Epoch | very low | low | moderate | high | very high |
|---:|---:|---:|---:|---:|---:|
| 1990 | 53.3 % | 25.2 % | 15.1 % | 5.8 % | 0.6 % |
| 1995 | 53.3 % | 24.8 % | 15.2 % | 5.9 % | 0.7 % |
| 2000 | 53.1 % | 24.7 % | 15.4 % | 6.0 % | 0.8 % |
| 2005 | 52.7 % | 24.8 % | 15.5 % | 6.2 % | 0.9 % |
| 2010 | 52.4 % | 24.4 % | 15.7 % | 6.5 % | 1.0 % |
| 2015 | 53.0 % | 23.2 % | 16.0 % | 6.7 % | 1.1 % |
| 2020 | 52.6 % | 23.0 % | 16.4 % | 6.8 % | 1.2 % |
| 2022 | 51.3 % | 23.5 % | 16.4 % | 7.0 % | 1.8 % |

For 2022 the paper reports 43 %, 27 %, 20 %, 8 % and 2 % "globally".

## Quickstart

The item index lists every epoch and its COG (DuckDB):

```sql
SELECT id, "ghm:epoch" AS epoch, "ghm:series" AS series,
       assets.data.href AS cog
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet')
ORDER BY epoch;
```

Read the 2022 values for the Pearl River Delta, China at 300 m with GDAL's Python bindings (prints the window's shape and mean):

```python
from osgeo import gdal
import numpy as np

gdal.UseExceptions()
# Zenodo's content URLs end in /content: tell GDAL not to probe for sidecars.
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", "/content")

url = "https://zenodo.org/api/records/14502573/files/HMv20240801_2022s_AA_300.tif/content"
# A 0.5 x 0.5 degree window (the Pearl River Delta, China), at 300 m, read by range.
ds = gdal.Translate("", "/vsicurl/" + url, format="MEM", projWin=[113.0, 23.3, 113.5, 22.8])
h = ds.GetRasterBand(1).ReadAsArray()
print(h.shape, round(float(np.nanmean(h)), 3))
```

## Limitations

- The 2022 map is not part of the change series. The Zenodo record calls it "static" data and says not to "calculate change with 1990-2020 datasets"; it uses newer inputs. Compare 2022 only with 2022.
- Antarctica is not mapped (NaN), and the 90 m version of the 2022 map exists only as [Earth Engine assets](https://developers.google.com/earth-engine/datasets/catalog/TNC_HM_v3_90m_s), which this mirror does not include.
- Zenodo serves the COGs at well under 1 MB/s to one reader and rate-limits requests; a whole-world read at 300 m is slow. The overview in this catalog is for looking, not for analysis.

## Licence and citation

CC BY 4.0. Cite: Theobald, D.M., Oakleaf, J.R., Moncrieff, G., Voigt, M., Kiesecker, J. and Kennedy, C.M. (2025). Global extent and change in human modification of terrestrial ecosystems from 1990 to 2022. Scientific Data 12, 489. https://doi.org/10.1038/s41597-025-04892-2. Details, and why the licence is CC BY 4.0, in the [catalog README](../README.md).

See the [agent guide](AGENTS.md) for the layout, CRS, NaN handling and recipes.
