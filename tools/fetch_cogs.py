"""Validate each upstream COG and fetch one coarse overview level, by range.

The COGs stay on Zenodo (about 228 GB, served at well under 1 MB/s to one
reader). This tool reads only what the catalog needs from each file, in two
ranged GETs through tools/zenodo.py's throttle:

1. the header (every IFD and tile index; a COG keeps them all before the first
   tile), into a sparse local file of the file's full size;
2. the contiguous byte run of one internal overview level, about 2.4 km per
   pixel (1/64 of the pixels), written at its own offsets into the same file.

GDAL then opens the sparse file locally. The tool checks the COG layout (GDAL's
validate_cloud_optimized_geotiff), records the grid, and computes statistics
over that overview level. ``tools/make_overview.py`` renders from the same
sparse file. Nothing here reads the full-resolution tiles.

    python3 tools/fetch_cogs.py                 # every COG without a current state
    python3 tools/fetch_cogs.py --only HMv20240801_2022s_NS_300.tif
    python3 tools/fetch_cogs.py --restat         # recompute statistics locally

A file whose md5 is unchanged but which now sits in a newer record version is
retargeted (its record id updated) without any request: its bytes are the
same.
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
from osgeo_utils.samples import validate_cloud_optimized_geotiff as cogcheck

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layers  # noqa: E402
import zenodo  # noqa: E402

gdal.UseExceptions()
ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "cogs"
SPARSE = ROOT / "work" / "sparse"
HEADER = 2_200_000     # first guess at the header length (about 2.19 MB here); grown when short
TARGET_WIDTH = 16698      # the overview level read: 1/8 of full width, ~2.4 km
FACTOR = 8                # ... and the decimation of a file that has no such level
SAMPLES = ROOT / "work" / "sample"
HOSTED = ROOT / "work" / "hosted"   # COG copies of upstream files that are not COGs
# A file with no usable internal overview (not a COG) is copied whole, in
# CHUNK-sized range requests, to sample it: only up to FULL_LIMIT bytes.
FULL_LIMIT = 4 << 30
CHUNK = 64 << 20
# The paper's human modification classes: "very low (H < 0.01), low (H =
# 0.01-0.1), ... moderate (H = 0.1-0.4), ... high, and ... very high
# modification (H > 0.7)" (Theobald et al. 2025, Technical Validation).
CLASS_EDGES = [0.0, 0.01, 0.1, 0.4, 0.7, 1.0]


def block_ranges(band) -> list[tuple[int, int]]:
    bx, by = band.GetBlockSize()
    nx, ny = -(-band.XSize // bx), -(-band.YSize // by)
    out = []
    for y in range(ny):
        for x in range(nx):
            off = int(band.GetMetadataItem(f"BLOCK_OFFSET_{x}_{y}", "TIFF") or 0)
            size = int(band.GetMetadataItem(f"BLOCK_SIZE_{x}_{y}", "TIFF") or 0)
            out.append((off, size))
    return out


def write_at(path: Path, offset: int, data: bytes) -> None:
    with open(path, "r+b") as fh:
        fh.seek(offset)
        fh.write(data)


def pick_level(band) -> int | None:
    """The internal overview TARGET_WIDTH wide, or None when there is none."""
    for i in range(band.GetOverviewCount()):
        if band.GetOverview(i).XSize == TARGET_WIDTH:
            return i
    return None


def local_copy_ok(path: Path, f: dict) -> bool:
    """A whole (not sparse) local copy with Zenodo's size and md5."""
    if not path.exists() or path.stat().st_size != f["size"] \
            or path.stat().st_blocks * 512 < f["size"]:
        return False
    md5 = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(8 << 20), b""):
            md5.update(chunk)
    return md5.hexdigest() == f["md5"]


def full_sample(url: str, path: Path, f: dict) -> np.ndarray:
    """Copy a file with no usable overview whole (it is not a COG), check its
    md5, and write its 1/FACTOR average to SAMPLES; return that sample."""
    if f["size"] > FULL_LIMIT:
        raise SystemExit(f"{f['key']}: no {TARGET_WIDTH} px overview, and at "
                         f"{f['size'] / 1e9:.1f} GB too big to copy whole to sample it")
    print(f"{f['key']}: no internal overview {TARGET_WIDTH} px wide; copying all "
          f"{f['size'] / 1e9:.2f} GB in {-(-f['size'] // CHUNK)} requests", flush=True)
    if local_copy_ok(path, f):
        print(f"{f['key']}: the whole local copy already matches Zenodo's md5", flush=True)
    else:
        md5 = hashlib.md5()
        for off in range(0, f["size"], CHUNK):
            data = zenodo.get_range(url, off, min(f["size"], off + CHUNK) - 1)
            write_at(path, off, data)
            md5.update(data)
        if md5.hexdigest() != f["md5"]:
            raise SystemExit(f"{f['key']}: md5 {md5.hexdigest()} is not Zenodo's {f['md5']}")
    src = gdal.Open(str(path))
    SAMPLES.mkdir(parents=True, exist_ok=True)
    out = SAMPLES / f["key"]
    gdal.Translate(str(out), src, options=gdal.TranslateOptions(
        width=-(-src.RasterXSize // FACTOR), height=-(-src.RasterYSize // FACTOR),
        resampleAlg="average", creationOptions=["COMPRESS=DEFLATE", "TILED=YES"]))
    sample = gdal.Open(str(out))   # keep the dataset alive while its band is read
    return sample.GetRasterBand(1).ReadAsArray()


def file_digests(path: Path) -> dict:
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(8 << 20), b""):
            sha.update(chunk)
            md5.update(chunk)
    return {"size": path.stat().st_size, "sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def make_cog_copy(path: Path, f: dict) -> dict:
    """Write a COG of a whole, verified upstream file that is not one (same
    grid, same float32 values: DEFLATE is lossless), check it with GDAL's COG
    validator and against the source's band checksum, and describe it."""
    HOSTED.mkdir(parents=True, exist_ok=True)
    out = HOSTED / f["key"]
    tmp = out.with_suffix(".tmp.tif")
    print(f"{f['key']}: writing a COG copy", flush=True)
    src = gdal.Open(str(path))
    gdal.Translate(str(tmp), src, options=gdal.TranslateOptions(
        format="COG", creationOptions=[
            "COMPRESS=DEFLATE", "PREDICTOR=YES", "BLOCKSIZE=256", "BIGTIFF=YES",
            "OVERVIEW_RESAMPLING=AVERAGE", "NUM_THREADS=ALL_CPUS"]))
    warnings, errors, _ = cogcheck.validate(str(tmp), full_check=True)
    if errors:
        raise SystemExit(f"{tmp}: the COG copy fails GDAL's check: {errors}")
    copy = gdal.Open(str(tmp))
    want, got = src.GetRasterBand(1).Checksum(), copy.GetRasterBand(1).Checksum()
    if want != got or copy.GetGeoTransform() != src.GetGeoTransform():
        raise SystemExit(f"{tmp}: the copy's pixels or grid differ from the source")
    ovs = [[copy.GetRasterBand(1).GetOverview(i).YSize, copy.GetRasterBand(1).GetOverview(i).XSize]
           for i in range(copy.GetRasterBand(1).GetOverviewCount())]
    copy = src = None
    os.replace(tmp, out)
    return {"name": out.name, **file_digests(out), "source_md5": f["md5"],
            "band_checksum": got, "block": [256, 256], "overviews": ovs,
            "warnings": warnings}


def open_sample(state: dict) -> gdal.Dataset:
    """The sampled 1/8 level as a dataset with its own geotransform: the
    internal overview of a COG, or the average written for a file with none."""
    level = state["sample"]["level"]
    if level is None:
        return gdal.Open(str(ROOT / state["sample"]["file"]))
    return gdal.OpenEx(str(SPARSE / state["key"]), open_options=[f"OVERVIEW_LEVEL={level}"])


def stats(arr: np.ndarray) -> dict:
    valid = arr[np.isfinite(arr)]
    if valid.size == 0:
        raise SystemExit("the overview level holds no valid pixel")
    hist, _ = np.histogram(valid, bins=CLASS_EDGES)
    pct = np.percentile(valid, [50, 90, 98, 99, 99.9])
    pos = valid[valid > 0]
    return {
        "pixels": int(arr.size),
        "valid": int(valid.size),
        "valid_percent": round(100 * valid.size / arr.size, 3),
        "minimum": round(float(valid.min()), 6),
        "maximum": round(float(valid.max()), 6),
        "mean": round(float(valid.mean()), 6),
        "stddev": round(float(valid.std()), 6),
        "percentiles": {k: round(float(v), 6) for k, v in
                        zip(["p50", "p90", "p98", "p99", "p99_9"], pct)},
        "positive_percent": round(100 * pos.size / valid.size, 3),
        "positive_p98": round(float(np.percentile(pos, 98)), 6) if pos.size else 0.0,
        "classes": [int(h) for h in hist],
        "below_zero": int((valid < 0).sum()),
        "above_one": int((valid > 1).sum()),
    }


def fetch(record: str, f: dict) -> dict:
    url = zenodo.content_url(record, f["key"])
    SPARSE.mkdir(parents=True, exist_ok=True)
    path = SPARSE / f["key"]
    whole = local_copy_ok(path, f)    # an earlier run's verified whole copy
    if not whole:
        with open(path, "wb") as fh:
            fh.truncate(f["size"])
    head_len = min(HEADER, f["size"])
    while True:
        if not whole:
            write_at(path, 0, zenodo.get_range(url, 0, head_len - 1))
        ds = gdal.Open(str(path))
        band = ds.GetRasterBand(1)
        if band.GetOverviewCount() == 0:
            break                     # no overview to sample: copied whole below
        smallest = band.GetOverview(band.GetOverviewCount() - 1)
        first_tile = min(o for o, s in block_ranges(smallest) if o)
        if first_tile <= head_len:
            break
        ds = None
        head_len = min(f["size"], first_tile + 1024)
    warnings, errors, details = cogcheck.validate(str(path), full_check=False)
    level = pick_level(band)
    if level is None:
        ds = band = None
        lo, hi = 0, f["size"]
        arr = full_sample(url, path, f)
        # Validate again on the whole file: the header guess may not hold
        # every strip offset of a file laid out this way.
        warnings, errors, details = cogcheck.validate(str(path), full_check=False)
        hosted = None if not errors else make_cog_copy(path, f)
        sample = {"level": None, "file": f"work/sample/{f['key']}", "factor": FACTOR,
                  "method": "a whole copy (md5 checked), averaged over 8 x 8 pixels",
                  "shape": list(arr.shape), "range": [lo, hi], "bytes": hi - lo}
        ds = gdal.Open(str(path))
        band = ds.GetRasterBand(1)
    else:
        ov = band.GetOverview(level)
        ranges = block_ranges(ov)
        if any(o == 0 for o, _ in ranges):
            raise SystemExit(f"{f['key']}: overview {level} has sparse (absent) tiles")
        lo = min(o for o, _ in ranges)
        hi = max(o + s for o, s in ranges)
        ds = band = ov = None
        write_at(path, lo, zenodo.get_range(url, lo, hi - 1))
        ds = gdal.Open(str(path))
        band = ds.GetRasterBand(1)
        arr = band.GetOverview(level).ReadAsArray()
        sample = {"level": level, "shape": list(arr.shape), "range": [lo, hi],
                  "bytes": hi - lo}
        hosted = None
    md = ds.GetMetadata("IMAGE_STRUCTURE")
    gt = ds.GetGeoTransform()
    srs = ds.GetSpatialRef()
    state = {
        "key": f["key"],
        "record": record,
        "size": f["size"],
        "md5": f["md5"],
        "cog": {"valid": not errors, "errors": errors, "warnings": warnings,
                "layout": md.get("LAYOUT"), "compression": md.get("COMPRESSION"),
                "predictor": md.get("PREDICTOR"), "header_bytes": head_len,
                "data_offsets": details.get("data_offsets")},
        "grid": {
            "shape": [ds.RasterYSize, ds.RasterXSize],
            "transform": [gt[1], gt[2], gt[0], gt[4], gt[5], gt[3]],
            "epsg": int(srs.GetAuthorityCode(None)) if srs and srs.GetAuthorityCode(None) else None,
            "data_type": gdal.GetDataTypeName(band.DataType).lower(),
            "nodata": band.GetNoDataValue(),
            "block": list(band.GetBlockSize()),
            "overviews": [[band.GetOverview(i).YSize, band.GetOverview(i).XSize]
                          for i in range(band.GetOverviewCount())],
        },
        "sample": sample,
        # A COG copy this mirror hosts, when the upstream file is not a COG.
        **({"hosted": hosted} if hosted else {}),
        "stats": stats(arr),
    }
    return state


def restat(state: dict) -> dict:
    """Recompute the statistics from the local sparse copy (no request)."""
    ds = open_sample(state)   # keep the dataset alive while its band is read
    arr = ds.GetRasterBand(1).ReadAsArray()
    return dict(state, stats=stats(arr))


def save(path: Path, state: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1) + "\n")
    os.replace(tmp, path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", action="append", default=[], help="a file key (repeatable)")
    ap.add_argument("--skip", action="append", default=[], help="a file key to leave for later")
    ap.add_argument("--upstream", type=Path, default=ROOT / "state" / "upstream.json")
    ap.add_argument("--restat", action="store_true",
                    help="recompute every state's statistics from work/sparse, then stop")
    args = ap.parse_args()
    if args.restat:
        for sp in sorted(STATE.glob("*.json")):
            save(sp, restat(json.loads(sp.read_text())))
        print("statistics recomputed")
        return 0
    up = json.loads(args.upstream.read_text())
    STATE.mkdir(parents=True, exist_ok=True)
    todo = []
    for series, rec in up.items():
        for f in rec["files"]:
            if not f["key"].endswith(".tif"):
                continue
            if args.only and f["key"] not in args.only or f["key"] in args.skip:
                continue
            sp = STATE / (Path(f["key"]).stem + ".json")
            have = json.loads(sp.read_text()) if sp.exists() else None
            if have and have["md5"] == f["md5"] and not args.only:
                if have["record"] != rec["record"]:
                    save(sp, dict(have, record=rec["record"]))
                    print(f"{f['key']}: same bytes, now in record {rec['record']}")
                continue
            layers.parse(f["key"])  # fail early on a name the catalog cannot place
            todo.append((rec["record"], f, sp))
    print(f"{len(todo)} COG(s) to fetch", flush=True)
    for i, (record, f, sp) in enumerate(todo, 1):
        st = fetch(record, f)
        save(sp, st)
        print(f"[{i}/{len(todo)}] {f['key']}: {'COG ok' if st['cog']['valid'] else 'not a COG' + (', COG copy made' if st.get('hosted') else '')}, "
              f"{st['sample']['bytes'] / 1e6:.1f} MB read, max {st['stats']['maximum']}",
              flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
