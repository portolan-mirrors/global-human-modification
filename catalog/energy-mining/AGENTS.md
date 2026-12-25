# Agent guide: Human modification by energy production and mining (300 m, 1990-2022)

CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).

## Layout

Items `energy-mining-<year>`, `ghm:threat` = `EX`; files `HMv20240801_<year>c_EX.tif` and `HMv20240801_2022s_EX_300.tif`. Index: `https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet`.

## Reading the values

- Inside the class: Oil & gas production (3.1), Mining & quarrying (3.2), Renewable energy (3.3).
- The paper's global mean goes from 0.0000 in 1990 to 0.000020 in 2020; 0.0015 on the 2022 map.
- The overview maximum ranges from 0.527 to 0.958 across epochs.
- 0.01 % of mapped pixels are above 0 in 2020, against 0.0 % in 1990; on the 2022 map, 0.3 %.

## Recipes

The 2022 map's strongest energy and mining value in the window, and the share of its mapped pixels above 0.1 (the change series barely records this class) (the Athabasca oil sands, Alberta, Canada):

```python
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
BOX = [-111.8, 57.3, -111.3, 56.8]   # the Athabasca oil sands, Alberta, Canada: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

a = read("https://zenodo.org/api/records/14502573/files/HMv20240801_2022s_EX_300.tif/content")
v = a[np.isfinite(a)]
print(round(float(v.max()), 3), round(100 * float((v > 0.1).mean()), 1))
```

Per-epoch statistics from the index (DuckDB lists are 1-based):

```sql
SELECT id, assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet') ORDER BY id;
```

## Quirks

- Ramp: 0 to 0.85, reversed magma (pale yellow for a trace, through orange, pink and purple, to black), 0 transparent; the maximum is the 98th percentile of modified pixels over all epochs, rounded up to 0.05.
- Statistics are unweighted pixel means of the 1/8 overview; for 2022, 3 % below the paper's Table 5 mean; the paper's other means are below 0.0001 or blank, too small to compare.
- In every epoch of the change series the global mean stays below 0.0001 (Table 5: 0.0000 in 1990, 0.000020 in 2020) against 0.0015 in 2022: most of this class's inputs exist only for the current year (the paper's Table 1 marks no time series for them).

## Related collections

[`overall`](../overall/collection.json) combines this class with the others; other threat classes: [`pollution`](../pollution/collection.json), [`transportation`](../transportation/collection.json).

## Provenance

Zenodo's listing (size, md5) of each `EX` file and a range read of its header and 1/8 overview (`tools/fetch_cogs.py`).
