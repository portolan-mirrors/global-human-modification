# Agent guide: Human modification, all threats combined (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `overall-<year>`, `ghm:threat` = `AA`; files `HMv20240801_<year>c_AA.tif` and `HMv20240801_2022s_AA_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet`.

## Reading the values

- The paper's global mean goes from 0.0881 in 1990 to 0.1030 in 2020 (+17 %); 0.1120 on the 2022 map.
- Every epoch reaches 1.0, full modification, somewhere.
- 98.9 % of mapped pixels are above 0 in 2020, against 98.3 % in 1990; on the 2022 map, 99.6 %.

## Recipes

Share of the window in each of the paper's five classes, 2022 (the Pearl River Delta, China):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [113.0, 23.3, 113.5, 22.8]   # the Pearl River Delta, China: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/14502573/files/HMv20240801_2022s_AA_300.tif/content")
v = a[np.isfinite(a)]
counts, _ = np.histogram(v, bins=[0, 0.01, 0.1, 0.4, 0.7, 1.0001])
print([round(100 * c / v.size, 1) for c in counts])
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 1, viridis (dark purple for unmodified land, through blue and green, to yellow).
- Statistics are unweighted pixel means of the 1/8 overview; they run 8 % to 9 % below the paper's Table 5 means.
- Not the sum of the classes: threats are combined to avoid "double-counting similar datasets".
- The authors' summary tables: collection assets `summary-stats-change` and `summary-stats-static` (zips on Zenodo).

## Related collections

The eight threat classes, listed in the [catalog README](../README.md), are its components.

## Provenance

Zenodo's listing (size, md5) of each `AA` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
