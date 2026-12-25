# Agent guide: Human modification by pollution (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `pollution-<year>`, `ghm:threat` = `PO`; files `HMv20240801_<year>c_PO.tif` and `HMv20240801_2022s_PO_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet`.

## Reading the values

- Inside the class: Garbage & solid waste (9.4), Air pollution (9.5).
- The paper's global mean goes from 0.0038 in 1990 to 0.0044 in 2020 (+16 %); 0.0044 on the 2022 map.
- The overview maximum ranges from 0.09 to 0.841 across epochs.
- 98.9 % of mapped pixels are above 0 in 2020, against 98.3 % in 1990; on the 2022 map, 99.6 %.

## Recipes

Mean pollution value of the window, 2015 (the hosted COG copy) and 2020 (Delhi, India):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [76.9, 28.9, 77.4, 28.4]   # Delhi, India: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://data.source.coop/portolan-mirrors/global-human-modification/pollution/pollution-2015/data.tif")
b = read("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_PO.tif/content")
print(round(float(np.nanmean(a)), 4), round(float(np.nanmean(b)), 4))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.05, reversed magma (pale yellow for a trace, through orange, pink and purple, to black), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview (2015: of an 8 x 8 average of the whole file); they run 6 % to 9 % below the paper's Table 5 means.
- Zenodo's 2015 file (`HMv20240801_2015c_PO.tif`) is not a cloud-optimized GeoTIFF (one-row strips, no overviews), so this catalog hosts a COG copy with the same values, and the 2015 item's `data` asset is that copy, on Source Cooperative, not Zenodo. Its grid also differs from the other files: 53,805 rows from 85.00 to -60.00 degrees latitude, not 90 to -90.

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`built-up`](../built-up/collection.json), [`energy-mining`](../energy-mining/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `PO` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`); the 2015 file, which has no overviews, was copied whole and averaged over 8 x 8 pixels.
