# Agent guide: Human modification by energy production and mining (300 m, 1990-2022)

Shared facts (CRS, NaN, Zenodo limits, the change-series rule) are in the [catalog agent guide](../AGENTS.md). This page covers this collection.

## Layout

- One item per epoch, id `energy-mining-<year>`; `ghm:epoch` is the year, `ghm:series` is `change` (1990-2020) or `static` (2022), `ghm:threat` is the records' code `EX`.
- Asset `data`: the authors' file `HMv20240801_<year>c_EX.tif` (change series) or `HMv20240801_2022s_EX_300.tif` (2022 map) on Zenodo. Asset `overview`: an RGBA picture, not values.
- The item index `https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet` has one row per item; `assets.data.href` is the COG.

## Recipes

Change in the Athabasca oil sands, Alberta, Canada between 1990 and 2020 (same series, so comparable): two small range reads, printed as the window means.

```python
from osgeo import gdal
import numpy as np

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", "/content")

def window(url, box):
    ds = gdal.Translate("", "/vsicurl/" + url, format="MEM", projWin=box)
    return ds.GetRasterBand(1).ReadAsArray()

box = [-111.8, 57.3, -111.3, 56.8]   # the Athabasca oil sands, Alberta, Canada
old = window("https://zenodo.org/api/records/16907328/files/HMv20240801_1990c_EX.tif/content", box)
new = window("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_EX.tif/content", box)
print(round(float(np.nanmean(old)), 4), round(float(np.nanmean(new)), 4))
```

Each epoch's statistics (over the 1/8 overview level), from the index; DuckDB lists are 1-based:

```sql
SELECT id, "ghm:epoch" AS epoch,
       assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet')
ORDER BY epoch;
```

## Quirks

- The display ramp (renders, overviews, styles) runs 0 to 0.85 in reversed magma (pale yellow for a trace, through orange, pink and purple, to black). `tools/make_overview.py` sets it from the 98th percentile of the modified pixels across epochs, rounded up to 0.05.
- `bands[0].statistics` come from the 1/8 overview level, not the 300 m pixels, and are plain pixel means in EPSG:4326, where a pixel near the poles covers less ground than one at the equator; the paper's Table 5 means differ by -3 % to -3 % for this collection's epochs.
- In the change series the global mean is below 0.0001 until 2015 (Table 5: 0.0000 in 1990, 0.000020 in 2020) against 0.0015 in 2022: most of this class's inputs exist only for the current year (the paper's Table 1 marks no time series for them).
- The colour ramp stops at 0.85, not 1, so that small values show; values above it take the top colour.

## Related collections

- [`overall`](../overall/collection.json) combines this class with the other seven.

## Provenance

Item JSON from Zenodo's API record listings (md5 and size per file) and from each COG's header and one overview level, read by range with `tools/fetch_cogs.py`; overviews by `tools/make_overview.py`.
