"""Render each collection's framed 3:2 PNG thumbnail from its newest overview.

The frame is the land between about 59 S and 84 N, all longitudes, at
1024 x 683 px in Web Mercator, over the Esri World Light Gray canvas, from the
newest item's RGBA overview (bilinear). Where the overview's alpha is 0 the
basemap shows. The render fails, keeping the previous thumbnail, when the
overview colours less of the frame than MIN_COVER.

    python tools/make_thumbnail.py                 # every collection
    python tools/make_thumbnail.py --collection overall
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layers  # noqa: E402

gdal.UseExceptions()
ROOT = Path(__file__).resolve().parent.parent
OVERVIEWS = ROOT / "work" / "overviews"
W, H = 1024, 683
HALF = 20037508.342789244
CENTRE_Y = 5.19e6          # metres: midway between 60 S and 84 N in Web Mercator
# The blank probe: the share of the frame the overview must colour. The
# overall index colours all mapped land; a threat class colours only the land
# it reaches (0 is transparent), a few per mille for the sparsest.
MIN_COVER = {"overall": 0.2}
MIN_COVER_THREAT = 0.001
BASEMAP = """<GDAL_WMS><Service name="TMS"><ServerUrl>https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/${z}/${y}/${x}</ServerUrl></Service>
<DataWindow><UpperLeftX>-20037508.34</UpperLeftX><UpperLeftY>20037508.34</UpperLeftY><LowerRightX>20037508.34</LowerRightX><LowerRightY>-20037508.34</LowerRightY><TileLevel>15</TileLevel><TileCountX>1</TileCountX><TileCountY>1</TileCountY><YOrigin>top</YOrigin></DataWindow>
<Projection>EPSG:3857</Projection><BlockSizeX>256</BlockSizeX><BlockSizeY>256</BlockSizeY><BandsCount>3</BandsCount><Cache><Path>{cache}</Path></Cache></GDAL_WMS>"""
BASEMAP = BASEMAP.replace("{cache}", str(ROOT / "work" / "gdalwmscache"))


def frame() -> list[float]:
    half_h = HALF * H / W
    return [-HALF, CENTRE_Y - half_h, HALF, CENTRE_Y + half_h]


def warp(src: str, b: list[float], alg: str) -> np.ndarray:
    ds = gdal.Warp("", src, options=gdal.WarpOptions(
        format="MEM", dstSRS="EPSG:3857", outputBounds=b, width=W, height=H,
        resampleAlg=alg))
    return ds.ReadAsArray()


def render(overview: Path, out: Path) -> float:
    b = frame()
    with tempfile.TemporaryDirectory() as tmp:
        wms = Path(tmp) / "basemap.xml"
        wms.write_text(BASEMAP)
        base = warp(str(wms), b, "bilinear").transpose(1, 2, 0).astype(np.float32)
    rgba = warp(str(overview), b, "bilinear").transpose(1, 2, 0).astype(np.float32)
    alpha = rgba[..., 3:4] / 255
    img = base[..., :3] * (1 - alpha) + rgba[..., :3] * alpha
    cover = float((alpha[..., 0] > 0).mean())
    collection = out.parent.name
    if cover < MIN_COVER.get(collection, MIN_COVER_THREAT):
        raise SystemExit(f"{overview}: only {cover:.0%} of the frame is coloured; keeping the "
                         "previous thumbnail")
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out, optimize=True)
    print(f"{out.relative_to(ROOT)}: {cover:.0%} coloured")
    return cover


def newest_overviews() -> dict[str, Path]:
    best: dict[str, tuple[int, Path]] = {}
    for p in sorted((ROOT / "state" / "overviews").glob("*.json")):
        st = json.loads(p.read_text())
        meta = layers.parse(st["source"])
        if meta["collection"] not in best or meta["year"] > best[meta["collection"]][0]:
            best[meta["collection"]] = (meta["year"], OVERVIEWS / st["name"])
    return {c: v[1] for c, v in best.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--collection", action="append", default=[])
    args = ap.parse_args()
    for coll, path in sorted(newest_overviews().items()):
        if args.collection and coll not in args.collection:
            continue
        render(path, ROOT / "catalog" / coll / "thumbnail.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
