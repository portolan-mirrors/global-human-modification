# Agent guide: Human modification by biological resource use (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `biological-resource-use-<year>`, `ghm:threat` = `FR`; files `HMv20240801_<year>c_FR.tif` and `HMv20240801_2022s_FR_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/items.parquet`.

## Reading the values

- Inside the class: Logging & wood harvesting (5.3).
- The paper's global mean goes from 0.0004 in 2005 to 0.0023 in 2020 (+475 %); 0.0023 on the 2022 map.
- No pixel of the overview exceeds 0.3 in any epoch: the class tops out there.
- 1.5 % of mapped pixels are above 0 in 2020, against 0.0 % in 1990; on the 2022 map, 1.5 %.

## Recipes

Share of the window touched by logging at all (value above 0), 2005 and 2020 (logged forest in Sarawak, Malaysia):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [113.5, 2.8, 114.0, 2.3]   # logged forest in Sarawak, Malaysia: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/16907328/files/HMv20240801_2005c_FR.tif/content")
b = read("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_FR.tif/content")
share = lambda x: round(100 * float((x[np.isfinite(x)] > 0).mean()), 1)
print(share(a), share(b))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.3, YlGn (pale yellow for a trace to dark green), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; for 2005, 2010, 2015, 2020, 2022, 4 % to 16 % below the paper's Table 5 means; the paper's other means are below 0.0001 or blank, too small to compare.
- Every pixel is 0 in 1990, 1995, 2000 (measured): the paper's Table 5 prints a dash for these years, "data were not available for those time periods". Do not read 0 there as "no logging".

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`agriculture`](../agriculture/collection.json), [`energy-mining`](../energy-mining/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `FR` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
