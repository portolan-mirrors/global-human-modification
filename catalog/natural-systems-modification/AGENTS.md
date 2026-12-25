# Agent guide: Human modification by natural systems modification (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `natural-systems-modification-<year>`, `ghm:threat` = `NS`; files `HMv20240801_<year>c_NS.tif` and `HMv20240801_2022s_NS_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/items.parquet`.

## Reading the values

- Inside the class: Dams & water management/use (7.2).
- The paper's global mean goes from 0.0020 in 1990 to 0.0021 in 2020 (+5 %); 0.0023 on the 2022 map.
- No pixel of the overview exceeds 0.78 in any epoch: the class tops out there.
- 0.3 % of mapped pixels are above 0 in 2020, against 0.3 % in 1990; on the 2022 map, 0.4 %.

## Recipes

Pixels of the window modified by dams and reservoirs, 1990 and 2020 (the Three Gorges reservoir, China):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [110.2, 31.2, 110.7, 30.7]   # the Three Gorges reservoir, China: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/16907328/files/HMv20240801_1990c_NS.tif/content")
b = read("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_NS.tif/content")
print(int((a > 0).sum()), int((b > 0).sum()))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.8, reversed viridis (yellow for a trace, through green and blue, to dark purple), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; they run 7 % to 11 % above the paper's Table 5 means.

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`agriculture`](../agriculture/collection.json), [`energy-mining`](../energy-mining/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `NS` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
