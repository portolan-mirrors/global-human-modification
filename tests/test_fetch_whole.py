#!/usr/bin/env python3
"""fetch_cogs.py's path for an upstream file that is not a COG, offline.

A small striped float32 GeoTIFF stands in for Zenodo's file, served by a
stub of zenodo.get_range from local bytes. The first fetch copies it whole,
checks the md5, samples it and writes a COG copy that passes GDAL's check
with the same band checksum; a second fetch reuses the verified local copy
without a request; a wrong md5 stops the fetch.
"""
import hashlib
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fetch_cogs  # noqa: E402

gdal.UseExceptions()
failures = []


def check(name, ok):
    print(("ok  " if ok else "FAIL ") + name)
    if not ok:
        failures.append(name)


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    src = tmp / "upstream.tif"
    w, h = 1200, 64          # wider than 512 px and striped: GDAL's check fails
    ds = gdal.GetDriverByName("GTiff").Create(str(src), w, h, 1, gdal.GDT_Float32,
                                              ["COMPRESS=DEFLATE", "BLOCKYSIZE=1"])
    ds.SetGeoTransform([-180, 0.3, 0, 85, 0, -0.3])
    arr = np.random.default_rng(1).random((h, w), dtype=np.float32)
    arr[:4] = np.nan
    ds.GetRasterBand(1).WriteArray(arr)
    ds = None
    body = src.read_bytes()
    f = {"key": "HMv20240801_2015c_PO.tif", "size": len(body),
         "md5": hashlib.md5(body).hexdigest()}

    calls = []

    def get_range(url, start, end):
        calls.append((start, end))
        return body[start:end + 1]

    fetch_cogs.SPARSE, fetch_cogs.SAMPLES, fetch_cogs.HOSTED = \
        tmp / "sparse", tmp / "sample", tmp / "hosted"
    fetch_cogs.ROOT = tmp
    real = fetch_cogs.zenodo.get_range
    fetch_cogs.zenodo.get_range = get_range
    try:
        st = fetch_cogs.fetch("1", f)
        check("upstream fails the COG check", not st["cog"]["valid"])
        check("sampled whole, 1/8", st["sample"]["level"] is None
              and st["sample"]["shape"] == [-(-h // 8), -(-w // 8)])
        hosted = st.get("hosted")
        check("a COG copy is described", bool(hosted))
        copy = tmp / "hosted" / f["key"]
        _, errors, _ = fetch_cogs.cogcheck.validate(str(copy), full_check=True)
        check("the copy passes GDAL's COG check", not errors)
        a_ds, b_ds = gdal.Open(str(copy)), gdal.Open(str(src))   # keep both alive
        check("the copy has the source's values",
              a_ds.GetRasterBand(1).Checksum() == b_ds.GetRasterBand(1).Checksum()
              == hosted["band_checksum"])
        a_ds = b_ds = None
        n = len(calls)
        fetch_cogs.fetch("1", f)
        check("a verified local copy is reused without a request", len(calls) == n)
        bad = dict(f, md5="0" * 32)
        (tmp / "sparse" / f["key"]).unlink()
        try:
            fetch_cogs.fetch("1", bad)
            check("a wrong md5 stops the fetch", False)
        except SystemExit:
            check("a wrong md5 stops the fetch", True)
    finally:
        fetch_cogs.zenodo.get_range = real

if failures:
    sys.exit(1)
print("whole-file fetch holds")
