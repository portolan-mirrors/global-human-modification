# Agent guide: Human modification by residential, commercial and recreation areas (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `built-up-<year>`, `ghm:threat` = `BU`; files `HMv20240801_<year>c_BU.tif` and `HMv20240801_2022s_BU_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/built-up/items.parquet`.

## Reading the values

- Inside the class: Housing & urban areas (1.1), Commercial & industrial areas (1.2), Tourism & recreation areas (1.3).
- The paper's global mean goes from 0.0043 in 1990 to 0.0097 in 2020 (+126 %); 0.0157 on the 2022 map.
- The overview maximum ranges from 0.873 to 0.988 across epochs.
- 5.1 % of mapped pixels are above 0 in 2020, against 3.8 % in 1990; on the 2022 map, 5.9 %.

## Recipes

Pixels of the window at very high built-up modification (above 0.7), 1990 and 2020 (Lagos, Nigeria):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [3.15, 6.75, 3.65, 6.25]   # Lagos, Nigeria: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/16907328/files/HMv20240801_1990c_BU.tif/content")
b = read("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_BU.tif/content")
print(int((a > 0.7).sum()), int((b > 0.7).sum()))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/built-up/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 1, reversed magma (pale yellow for a trace, through orange, pink and purple, to black), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; they run 4 % to 7 % below the paper's Table 5 means.

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`transportation`](../transportation/collection.json), [`pollution`](../pollution/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `BU` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
