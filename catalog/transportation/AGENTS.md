# Agent guide: Human modification by transportation and service corridors (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `transportation-<year>`, `ghm:threat` = `TI`; files `HMv20240801_<year>c_TI.tif` and `HMv20240801_2022s_TI_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/transportation/items.parquet`.

## Reading the values

- Inside the class: Roads & railways (4.1), Utility infrastructure & service lines (4.2).
- The paper's global mean goes from 0.0178 in 1990 to 0.0241 in 2020 (+35 %); 0.0231 on the 2022 map.
- Every epoch reaches 1.0, full modification, somewhere.
- 16.0 % of mapped pixels are above 0 in 2020, against 16.0 % in 1990; on the 2022 map, 15.3 %.

## Recipes

How much of the window's transportation modification sits on pixels above 0.4, 2022 (the Ruhr, Germany):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [6.8, 51.7, 7.3, 51.2]   # the Ruhr, Germany: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/14502573/files/HMv20240801_2022s_TI_300.tif/content")
v = np.nan_to_num(a)
print(round(100 * float(v[v > 0.4].sum() / v.sum()), 1))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/transportation/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.65, reversed viridis (yellow for a trace, through green and blue, to dark purple), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; they run 4 % to 6 % below the paper's Table 5 means.

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`built-up`](../built-up/collection.json), [`human-accessibility`](../human-accessibility/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `TI` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
