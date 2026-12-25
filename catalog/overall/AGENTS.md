# Agent guide: Human modification, all threats combined (300 m, 1990-2022)

Shared facts (CRS, NaN, Zenodo limits, the change-series rule) are in the [catalog agent guide](../AGENTS.md). This page covers this collection.

## Layout

- One item per epoch, id `overall-<year>`; `ghm:epoch` is the year, `ghm:series` is `change` (1990-2020) or `static` (2022), `ghm:threat` is the records' code `AA`.
- Asset `data`: the authors' file `HMv20240801_<year>c_AA.tif` (change series) or `HMv20240801_2022s_AA_300.tif` (2022 map) on Zenodo. Asset `overview`: an RGBA picture, not values.
- The item index `https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet` has one row per item; `assets.data.href` is the COG.

## Recipes

Change in the Pearl River Delta, China between 1990 and 2020 (same series, so comparable): two small range reads, printed as the window means.

```python
from osgeo import gdal
import numpy as np

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", "/content")

def window(url, box):
    ds = gdal.Translate("", "/vsicurl/" + url, format="MEM", projWin=box)
    return ds.GetRasterBand(1).ReadAsArray()

box = [113.0, 23.3, 113.5, 22.8]   # the Pearl River Delta, China
old = window("https://zenodo.org/api/records/16907328/files/HMv20240801_1990c_AA.tif/content", box)
new = window("https://zenodo.org/api/records/16907328/files/HMv20240801_2020c_AA.tif/content", box)
print(round(float(np.nanmean(old)), 4), round(float(np.nanmean(new)), 4))
```

Each epoch's statistics (over the 1/8 overview level), from the index; DuckDB lists are 1-based:

```sql
SELECT id, "ghm:epoch" AS epoch,
       assets.data.bands[1].statistics.mean AS mean,
       assets.data.bands[1].statistics.maximum AS maximum
FROM read_parquet('https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet')
ORDER BY epoch;
```

## Quirks

- The display ramp (renders, overviews, styles) runs 0 to 1 in viridis (dark purple for unmodified land, through blue and green, to yellow).
- `bands[0].statistics` come from the 1/8 overview level, not the 300 m pixels, and are plain pixel means in EPSG:4326, where a pixel near the poles covers less ground than one at the equator; the paper's Table 5 means differ by -9 % to -8 % for this collection's epochs.
- This is the cumulative index, not the sum of the eight classes: the paper combines threats so that it "minimizes confounding effects caused by double-counting similar datasets".
- The authors' summary tables are the collection assets `summary-stats-change` and `summary-stats-static` (zips on Zenodo).

## Related collections

- The eight threat classes are sibling collections of this catalog; see the [catalog README](../README.md).

## Provenance

Item JSON from Zenodo's API record listings (md5 and size per file) and from each COG's header and one overview level, read by range with `tools/fetch_cogs.py`; overviews by `tools/make_overview.py`.
