# Agent guide: Human modification by pollution (300 m, 1990-2022)

Shared facts (CRS, NaN, Zenodo limits, the change-series rule) are in the [catalog agent guide](../AGENTS.md). This page covers this collection.

## Layout

- One item per epoch, id `pollution-<year>`; `ghm:epoch` is the year, `ghm:series` is `change` (1990-2020) or `static` (2022), `ghm:threat` is the records' code `PO`.
- Asset `data`: the authors' file `HMv20240801_<year>c_PO.tif` (change series) or `HMv20240801_2022s_PO_300.tif` (2022 map) on Zenodo. Asset `overview`: an RGBA picture, not values.
- The item index `https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet` has one row per item; `assets.data.href` is the COG.

## Recipes

Change in Delhi, India between 1990 and 2020 (same series, so comparable): two small range reads, printed as the window means.

```python
from osgeo import gdal
import numpy as np

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", "/content")

def window(url, box):
    ds = gdal.Translate("", "/vsicurl/" + url, format="MEM", projWin=box)
    return ds.GetRasterBand(1).ReadAsArray()

box = [76.9, 28.9, 77.4, 28.4]   # Delhi, India
old = window("https://zenodo.org/api/records/16907328/files/HMv20240801_1990c_PO.tif/content", box)
new = window("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_PO.tif/content", box)
print(round(float(np.nanmean(old)), 4), round(float(np.nanmean(new)), 4))
```

Each epoch's statistics (over the 1/8 overview level), from the index; DuckDB lists are 1-based:

```sql
SELECT id, "ghm:epoch" AS epoch,
       assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet')
ORDER BY epoch;
```

## Quirks

- The display ramp (renders, overviews, styles) runs 0 to 0.05 in reversed magma (pale yellow for a trace, through orange, pink and purple, to black). `tools/make_overview.py` sets it from the 98th percentile of the modified pixels across epochs, rounded up to 0.05.
- `bands[0].statistics` come from the 1/8 overview level, not the 300 m pixels, and are plain pixel means in EPSG:4326, where a pixel near the poles covers less ground than one at the equator; the paper's Table 5 means differ by -9 % to -6 % for this collection's epochs.
- Zenodo's 2015 file (`HMv20240801_2015c_PO.tif`) is not a cloud-optimized GeoTIFF (one-row strips, no overviews), so this catalog hosts a COG copy with the same values, and the 2015 item's `data` asset is that copy, on Source Cooperative, not Zenodo. Its grid also differs from the other files: 53,805 rows from 85.00 to -60.00 degrees latitude, not 90 to -90.
- The colour ramp stops at 0.05, not 1, so that small values show; values above it take the top colour.

## Related collections

- [`overall`](../overall/collection.json) combines this class with the other seven.

## Provenance

Item JSON from Zenodo's API record listings (md5 and size per file) and from each COG's header and one overview level, read by range with `tools/fetch_cogs.py`; overviews by `tools/make_overview.py`.
