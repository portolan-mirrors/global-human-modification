# Agent guide: Global Human Modification v3

## Shape of the catalog

- 9 collections, one per threat code of the Zenodo file names: `overall` (AA), `agriculture` (AG), `built-up` (BU), `energy-mining` (EX), `biological-resource-use` (FR), `human-accessibility` (HI), `natural-systems-modification` (NS), `pollution` (PO), `transportation` (TI).
- One item per epoch in each; `ghm:series` separates the change series (`change`, file names `..._<year>c_<code>.tif`) from the 2022 map (`static`, `..._2022s_<code>_300.tif`).
- Every collection has `items.parquet` (stac-geoparquet). Query it instead of walking JSON.

## The data

- One float32 band per COG: 0.0 is no modification, 1.0 full modification. Sea and unmapped land (Antarctica) are NaN, and the files declare no nodata value: use `np.nanmean`, or `WHERE NOT isnan(v)` style filters, never a sentinel.
- EPSG:4326, pixel 0.0026949458523585646 degrees (300 m at the equator), grid origin -180.000823, 90.000412, so the grid overhangs the antimeridian by a fraction of a pixel. Pixel area shrinks with latitude: weight by `cos(lat)` for area shares. Exception: `pollution-2015` starts at latitude 85.00 and has 53,805 rows (to -60.00), so align it by coordinates, not by row.
- The 2022 map uses newer inputs than the change series. The record: "do not calculate change with 1990-2020 datasets". Change means 1990 to 2020.

## Reading from Zenodo

- `assets.data.href` is `https://zenodo.org/api/records/<record>/files/<name>/content`, which answers range requests with CORS; for `pollution-2015` it is `https://data.source.coop/portolan-mirrors/global-human-modification/pollution/pollution-2015/data.tif`, a COG copy hosted here because Zenodo's file is not a COG. Set `GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR` and `CPL_VSIL_CURL_ALLOWED_EXTENSIONS=/content,.tif` (both URL forms) or GDAL probes for sidecar files.
- Zenodo returns `X-RateLimit-Limit` and `Retry-After` headers and throttles heavy readers. Read windows, use one connection, and back off on HTTP 429.
- For a picture at continental scale use the item's `overview` asset (Source Cooperative, Web Mercator, about 2.4 km).

## Recipes

Every epoch of every collection, from the nine item indexes (DuckDB; plain HTTPS cannot be globbed, so the URLs are listed):

```sql
SELECT collection, count(*) AS epochs, min("ghm:epoch") AS first,
       max("ghm:epoch") AS last
FROM read_parquet([
  'https://data.source.coop/portolan-mirrors/global-human-modification/overall/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/agriculture/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/built-up/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/energy-mining/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/biological-resource-use/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/human-accessibility/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/natural-systems-modification/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/pollution/items.parquet',
  'https://data.source.coop/portolan-mirrors/global-human-modification/transportation/items.parquet'
])
GROUP BY collection ORDER BY collection;
```

Join two threat classes for one place (built-up and agriculture, 2020) by reading the same window of both COGs; the grids are identical, so pixels align.

```python
import duckdb
import numpy as np
import rasterio
from rasterio.windows import from_bounds

ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
base = "https://data.source.coop/portolan-mirrors/global-human-modification"
hrefs = dict(duckdb.sql(f"""
    SELECT collection, assets.data.href
    FROM read_parquet(['{base}/built-up/items.parquet', '{base}/agriculture/items.parquet'])
    WHERE "ghm:epoch" = 2020""").fetchall())
box = [4.6, 52.5, 5.1, 52.0]   # Amsterdam to Utrecht: west, north, east, south

def read(url):
    with rasterio.Env(**ENV), rasterio.open(url) as src:
        w = from_bounds(box[0], box[3], box[2], box[1], src.transform)
        return src.read(1, window=w.round_offsets().round_lengths())

grids = {c: read(u) for c, u in hrefs.items()}
bu, ag = grids["built-up"], grids["agriculture"]
print(bu.shape == ag.shape, round(float(np.nanmean(bu)), 3), round(float(np.nanmean(ag)), 3))
```

## Provenance

Mirrored from Zenodo records 16907328 and 14502573 (newest versions at the last sync; `ghm:zenodo_records` on the root). Facts in the collection docs quote the [paper](https://doi.org/10.1038/s41597-025-04892-2) or were measured by the repository's tools.
