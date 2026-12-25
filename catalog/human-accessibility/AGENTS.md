# Agent guide: Human modification by human accessibility (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `human-accessibility-<year>`, `ghm:threat` = `HI`; files `HMv20240801_<year>c_HI.tif` and `HMv20240801_2022s_HI_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/items.parquet`.

## Reading the values

- Inside the class: Human accessibility (6.1).
- The paper's global mean goes from 0.0142 in 1990 to 0.0150 in 2020 (+6 %); 0.0151 on the 2022 map.
- No pixel of the overview exceeds 0.09 in any epoch: the class tops out there.
- 67.6 % of mapped pixels are above 0 in 2020, against 66.9 % in 1990; on the 2022 map, 67.7 %.

## Recipes

Median and 90th percentile of human accessibility in the window, 2022 (the countryside west of Nairobi, Kenya):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [36.3, -0.9, 36.8, -1.4]   # the countryside west of Nairobi, Kenya: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/14502573/files/HMv20240801_2022s_HI_300.tif/content")
print([round(float(q), 4) for q in np.nanpercentile(a, [50, 90])])
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.1, reversed viridis (yellow for a trace, through green and blue, to dark purple), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; they run 8 % to 10 % below the paper's Table 5 means.
- The records name this class HI and the paper HA ("HA and HI are interchangeable"). Its values are small everywhere: the overview maximum is 0.090.

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`transportation`](../transportation/collection.json), [`built-up`](../built-up/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `HI` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
