"""Render each item's web overview from the overview level fetch_cogs.py read.

Input: the sparse local copy of an upstream COG (``work/sparse/<key>``), which
holds its header and one internal overview level (about 2.4 km per pixel).
Output: ``work/overviews/<item>.tif``, an 8-bit RGBA COG in Web Mercator on the
zoom 6 grid (16384 x 16384 pixels, about 2.4 km at the equator), coloured with
the collection's ramp from tools/palettes.py, alpha 0 where the source is NaN
(sea, and land outside the mapped area) and, for a threat class, where it is
0, each band's statistics embedded; and
``state/overviews/<item>.json`` with its digests and grid.

    python3 tools/make_overview.py                # every item missing or stale
    python3 tools/make_overview.py --item overall-2022
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
from osgeo import gdal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_cogs  # noqa: E402
import layers  # noqa: E402
import palettes  # noqa: E402

gdal.UseExceptions()
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "work" / "overviews"
STATE = ROOT / "state"
HALF = 20037508.342789244
SIZE = 16384
NORTH_LIMIT = 85.0511287798  # Web Mercator's edge


def file_digests(path: Path) -> dict:
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            sha.update(chunk)
            md5.update(chunk)
    return {"size": path.stat().st_size, "sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def footprint(sample: gdal.Dataset) -> list[float]:
    """[w, s, e, n] of the valid pixels of the sampled level, rounded outward."""
    arr = sample.GetRasterBand(1).ReadAsArray()
    ok = np.isfinite(arr)
    rows, cols = np.where(ok.any(axis=1))[0], np.where(ok.any(axis=0))[0]
    gt = sample.GetGeoTransform()
    w = gt[0] + cols[0] * gt[1]
    e = gt[0] + (cols[-1] + 1) * gt[1]
    n = gt[3] + rows[0] * gt[5]
    s = gt[3] + (rows[-1] + 1) * gt[5]
    return [max(-180.0, np.floor(w * 100) / 100), max(-90.0, np.floor(s * 100) / 100),
            min(180.0, np.ceil(e * 100) / 100), min(90.0, np.ceil(n * 100) / 100)]


def colourise(values: np.ndarray, collection: str, vmax: float) -> np.ndarray:
    table = palettes.lut(collection)
    valid = np.isfinite(values)
    # As the browser does: rescale 0..vmax to 0..255, clamp, look up.
    scaled = np.clip(np.nan_to_num(values, nan=0.0) / vmax, 0, 1) * 255
    idx = np.round(scaled).astype(np.uint8)
    rgba = np.zeros((4, *values.shape), np.uint8)
    for i in range(3):
        rgba[i] = table[:, i][idx]
    if palettes.zero_transparent(collection):
        valid &= np.nan_to_num(values, nan=0.0) > 0
    rgba[:3, ~valid] = 0
    rgba[3] = np.where(valid, 255, 0)
    return rgba


def build(cog_state: dict, vmax: float) -> dict:
    meta = layers.parse(cog_state["key"])
    # The 1/8 level: a COG's internal overview, or the average fetch_cogs.py
    # wrote for a file with none. Web Mercator cannot hold the poles: clip it
    # to its latitude range before warping, or PROJ rejects every polar row.
    lvl = fetch_cogs.open_sample(cog_state)
    clipped = gdal.Translate("", lvl, options=gdal.TranslateOptions(
        format="VRT", projWin=[-180.01, NORTH_LIMIT, 180.01, -NORTH_LIMIT]))
    warped = gdal.Warp("", clipped, options=gdal.WarpOptions(
        format="MEM", dstSRS="EPSG:3857", outputBounds=(-HALF, -HALF, HALF, HALF),
        width=SIZE, height=SIZE, resampleAlg="bilinear",
        srcNodata="nan", dstNodata="nan", outputType=gdal.GDT_Float32,
        warpOptions=["INIT_DEST=NO_DATA"], multithread=True))
    values = warped.GetRasterBand(1).ReadAsArray()
    rgba = colourise(values, meta["collection"], vmax)
    mem = gdal.GetDriverByName("MEM").Create("", SIZE, SIZE, 4, gdal.GDT_Byte)
    mem.SetGeoTransform(warped.GetGeoTransform())
    mem.SetProjection(warped.GetProjection())
    valid = rgba[3] == 255
    for i, interp in enumerate([gdal.GCI_RedBand, gdal.GCI_GreenBand, gdal.GCI_BlueBand,
                                gdal.GCI_AlphaBand], start=1):
        band = mem.GetRasterBand(i)
        band.SetColorInterpretation(interp)
        band.WriteArray(rgba[i - 1])
        vals = rgba[i - 1][valid] if i < 4 else rgba[3]
        if vals.size == 0:
            # Nothing visible (every source pixel is NaN or 0, as in years a
            # threat class has no data): statistics of the zeros written.
            vals = np.zeros(1, np.uint8)
        band.SetMetadata({"STATISTICS_MINIMUM": str(int(vals.min())),
                          "STATISTICS_MAXIMUM": str(int(vals.max())),
                          "STATISTICS_MEAN": f"{vals.mean():.4f}",
                          "STATISTICS_STDDEV": f"{vals.std():.4f}",
                          "STATISTICS_VALID_PERCENT": "100"})
    mem.SetMetadata({"SOURCE": cog_state["key"], "DISPLAY_MAX": str(vmax)})
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{meta['item']}.tif"
    tmp = out.with_suffix(".tmp.tif")
    gdal.Translate(str(tmp), mem, options=gdal.TranslateOptions(
        format="COG", creationOptions=["COMPRESS=DEFLATE", "LEVEL=9", "BLOCKSIZE=512",
                                       "OVERVIEW_RESAMPLING=AVERAGE", "BIGTIFF=NO"]))
    os.replace(tmp, out)
    check = gdal.Open(str(out))
    if check.RasterCount != 4 or check.GetRasterBand(4).GetColorInterpretation() \
            != gdal.GCI_AlphaBand or "STATISTICS_MEAN" not in check.GetRasterBand(1).GetMetadata():
        raise SystemExit(f"{out}: the written COG lost its alpha band or statistics")
    gt = check.GetGeoTransform()
    return {
        "item": meta["item"], "source": cog_state["key"], "source_md5": cog_state["md5"],
        "name": out.name, **file_digests(out), "vmax": vmax,
        **palettes.signature(meta["collection"]),
        "shape": [SIZE, SIZE],
        "transform": [gt[1], gt[2], gt[0], gt[4], gt[5], gt[3]],
        "footprint": footprint(lvl),
        "visible_percent": round(100 * float(valid.mean()), 3),
    }


DISPLAY = STATE / "display.json"


def display_max(collection: str, cog_states: list[dict]) -> float:
    """The collection's ramp maximum (see tools/palettes.py).

    Fixed in the palette for ``overall``. For a threat class: the largest
    98th percentile of the modified (above 0) pixels over its epochs, rounded
    up to 0.05, between 0.05 and 1. Measured once and kept in
    ``state/display.json``, so that a new epoch does not recolour (and
    re-render) every other epoch; delete the entry to measure again."""
    fixed = palettes.PALETTES[collection].get("vmax")
    if fixed:
        return fixed
    kept = json.loads(DISPLAY.read_text()) if DISPLAY.exists() else {}
    if collection in kept:
        return kept[collection]
    p = max(s["stats"]["positive_p98"] for s in cog_states)
    value = float(min(1.0, max(0.05, np.ceil(p * 20) / 20)))
    kept[collection] = value
    DISPLAY.write_text(json.dumps(dict(sorted(kept.items())), indent=1) + "\n")
    return value


def load_cogs() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((STATE / "cogs").glob("*.json"))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--item", action="append", default=[])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    cogs = load_cogs()
    by_coll: dict[str, list[dict]] = {}
    for c in cogs:
        by_coll.setdefault(layers.parse(c["key"])["collection"], []).append(c)
    (STATE / "overviews").mkdir(parents=True, exist_ok=True)
    for coll, states in sorted(by_coll.items()):
        if args.item and not any(layers.parse(c["key"])["item"] in args.item for c in states):
            continue   # measure a collection's ramp only when one of its items is asked for
        vmax = display_max(coll, states)
        for c in states:
            item = layers.parse(c["key"])["item"]
            if args.item and item not in args.item:
                continue
            sp = STATE / "overviews" / f"{item}.json"
            have = json.loads(sp.read_text()) if sp.exists() else None
            # Current when its source and ramp are unchanged, whether or not the
            # file is here: a sync runner holds only what it rebuilds, and
            # tools/publish.py refuses a declared file that is in neither place.
            sig = palettes.signature(coll)
            if have and not args.force and have["source_md5"] == c["md5"] \
                    and have["vmax"] == vmax and all(have.get(k) == v for k, v in sig.items()):
                continue
            st = build(c, vmax)
            sp.write_text(json.dumps(st, indent=1) + "\n")
            print(f"{item}: {st['size'] / 1e6:.1f} MB, vmax {vmax}, footprint {st['footprint']}",
                  flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
