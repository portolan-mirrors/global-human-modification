# Agent guide: Human modification by agriculture (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `agriculture-<year>`, `ghm:threat` = `AG`; files `HMv20240801_<year>c_AG.tif` and `HMv20240801_2022s_AG_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/agriculture/items.parquet`.

## Reading the values

- Inside the class: Annual/per. non-timber croplands (2.1), Wood & pulp plantations (2.2), Livestock farming & ranching (2.3).
- The paper's global mean goes from 0.0566 in 1990 to 0.0607 in 2020 (+7 %); 0.0671 on the 2022 map.
- The overview maximum ranges from 0.732 to 0.767 across epochs.
- 41.8 % of mapped pixels are above 0 in 2020, against 46.3 % in 1990; on the 2022 map, 47.7 %.

## Recipes

Mean agricultural modification of the window, 1990 and 2020 (cropland in Mato Grosso, Brazil):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [-55.9, -12.4, -55.4, -12.9]   # cropland in Mato Grosso, Brazil: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/16907328/files/HMv20240801_1990c_AG.tif/content")
b = read("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_AG.tif/content")
print(round(float(np.nanmean(a)), 4), round(float(np.nanmean(b)), 4))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/agriculture/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.5, YlGn (pale yellow for a trace to dark green), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; they run 10 % to 11 % below the paper's Table 5 means.

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`biological-resource-use`](../biological-resource-use/collection.json), [`natural-systems-modification`](../natural-systems-modification/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `AG` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
