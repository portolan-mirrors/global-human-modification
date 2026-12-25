"""Generate the whole catalog tree from the states.

Inputs, all small and tracked in git:

* ``state/upstream.json``: the two Zenodo records (tools/zenodo.py);
* ``state/cogs/<file>.json``: per upstream COG, its layout check, grid and
  statistics (tools/fetch_cogs.py);
* ``state/overviews/<item>.json``: per item, its web overview's digests and
  footprint (tools/make_overview.py);
* each collection's ``thumbnail.png`` (tools/make_thumbnail.py) and
  ``catalog/_assets/icon.png`` (tools/icon.py).

Outputs under ``catalog/``: the root catalog, one collection per threat
class, one item per epoch, each collection's ``items.parquet``
(stac-geoparquet) and two styles, and every README.md and AGENTS.md. With
``--data DIR`` (tools/make_overview.py's output directory) each item's overview
COG is hard-linked into its item directory so tools/publish.py uploads it;
git ignores it. Running it twice gives identical bytes.

    python tools/build_catalog.py --data work/overviews
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import content  # noqa: E402
import layers  # noqa: E402
import palettes  # noqa: E402

CATALOG = ROOT / "catalog"
STATE = ROOT / "state"
SLUG = "global-human-modification"
PUBLIC = f"https://data.source.coop/portolan-mirrors/{SLUG}"
HOSTING = f"https://source.coop/portolan-mirrors/{SLUG}"
REPO = f"https://github.com/portolan-mirrors/{SLUG}"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
CONTACT = "nissim@radiant.earth"
PAPER = "https://doi.org/10.1038/s41597-025-04892-2"
PAPER_PMC = "https://pmc.ncbi.nlm.nih.gov/articles/PMC11985953/"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
GEE_90M = "https://developers.google.com/earth-engine/datasets/catalog/TNC_HM_v3_90m_s"
COMMUNITY_V3 = "https://gee-community-catalog.org/projects/ghm-v3/"
EE_APP = "https://hm-30x30.projects.earthengine.app/view/hm-v3"
FORECAST = "https://zenodo.org/records/23010502"
PORTOLAN_SCHEMA = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
EXT = {
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "proj": "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "raster": "https://stac-extensions.github.io/raster/v2.0.0/schema.json",
    "render": "https://stac-extensions.github.io/render/v2.0.0/schema.json",
    "sci": "https://stac-extensions.github.io/scientific/v1.0.0/schema.json",
    "item_assets": "https://stac-extensions.github.io/item-assets/v1.0.0/schema.json",
    "contacts": "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
}
COG = "image/tiff; application=geotiff; profile=cloud-optimized"
GEOTIFF = "image/tiff; application=geotiff"
STYLE = "application/vnd.mapbox.style+json"
PARQUET = "application/vnd.apache.parquet"
BASEMAP = {
    "type": "raster", "tileSize": 256,
    "attribution": "Esri, HERE, Garmin, (c) OpenStreetMap contributors",
    "tiles": ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/"
              "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
}
OVERVIEW_MAXZOOM = 6   # the overview COGs are on the zoom 6 grid
SERIES_TITLE = {"change": "1990-2020 change series", "static": "2022 map"}
CITATION = ("Theobald, D.M., Oakleaf, J.R., Moncrieff, G., Voigt, M., Kiesecker, J. and "
            "Kennedy, C.M. (2025). Global extent and change in human modification of "
            "terrestrial ecosystems from 1990 to 2022. Scientific Data 12, 489. "
            "https://doi.org/10.1038/s41597-025-04892-2")
ATTRIBUTION = ("Theobald, Oakleaf, Moncrieff, Voigt, Kiesecker and Kennedy (2025), Global "
               "Human Modification v3, CC BY 4.0")


# ---------------------------------------------------------------- helpers

def md5_multihash(md5_hex: str) -> str:
    return "d50110" + md5_hex


def sha256_multihash(sha_hex: str) -> str:
    return "1220" + sha_hex


def file_meta(path: Path) -> dict:
    data = path.read_bytes()
    return {"file:size": len(data),
            "file:checksum": sha256_multihash(hashlib.sha256(data).hexdigest())}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")


def dump(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def browser(rel_json: str) -> str:
    return BROWSER + f"{PUBLIC}/{rel_json}".removeprefix("https://")


def nav_links(rel_json: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(rel_json), "type": "text/html",
         "title": "Open in the data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{REPO}/issues", "type": "text/html",
         "title": "Report a problem"},
        {"rel": "about", "href": HOSTING, "type": "text/html",
         "title": "Hosting repository on Source Cooperative"},
    ]


def nav_line(rel_json: str) -> str:
    return (f"[Open in data browser]({browser(rel_json)}) · [Source repository]({REPO}) · "
            f"[Report a problem]({REPO}/issues) · [Hosting repository]({HOSTING})")


def doc_links(readme: str, agents: str) -> list[dict]:
    return [
        {"rel": "describedby", "href": "./README.md", "type": "text/markdown", "title": readme},
        {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown", "title": agents},
    ]


def record_page(rec: dict) -> str:
    return f"https://zenodo.org/records/{rec['record']}"


def license_links(up: dict) -> list[dict]:
    return [
        {"rel": "license", "href": CC_BY, "type": "text/html",
         "title": "Creative Commons Attribution 4.0 International (CC BY 4.0)"},
        *[{"rel": "license", "href": record_page(rec), "type": "text/html",
           "title": f"Zenodo record {rec['record']} ({SERIES_TITLE[s]}): licence cc-by-4.0"}
          for s, rec in up.items()],
    ]


def via_links(up: dict, series: list[str] | None = None) -> list[dict]:
    return [{"rel": "via", "href": record_page(rec), "type": "text/html",
             "title": f"Zenodo record {rec['record']}: {rec['title']}"}
            for s, rec in up.items() if series is None or s in series]


def iso_day(ts: str) -> str:
    return ts[:10]


def utc(ts: str) -> str:
    """Zenodo's '2025-08-19T23:21:04.803707+00:00' as RFC 3339 UTC seconds."""
    return ts[:19] + "Z"


def claim_sql(sql: str) -> str:
    """A claim check for the line above: a query whose rows would disprove it.
    tests/test_doc_queries.py runs it. Only SQL goes inside the comment."""
    return f"<!--\n{sql}\n-->"


def pct(x: float) -> str:
    return f"{x:.1f} %" if x >= 0.1 or x == 0 else f"{x:.2f} %"


def num(x: float | None) -> str:
    if x is None:
        return "-"
    return f"{x:.4f}" if x >= 0.0001 or x == 0 else f"{x:.6f}"


# ---------------------------------------------------------------- model

class Epoch:
    """One upstream COG: one item."""

    def __init__(self, cog: dict, overview: dict | None, up: dict):
        self.cog = cog
        self.meta = layers.parse(cog["key"])
        self.ov = overview
        self.rec = up[self.meta["series"]]
        self.year = self.meta["year"]
        self.series = self.meta["series"]
        self.coll = self.meta["collection"]
        self.id = self.meta["item"]
        self.dir = f"{self.coll}/{self.id}"
        self.start = f"{self.year}-01-01T00:00:00Z"
        self.end = f"{self.year}-12-31T23:59:59Z"
        self.url = f"https://zenodo.org/api/records/{cog['record']}/files/{cog['key']}/content"
        self.title = (f"{self.meta['title']}, {self.year}"
                      + (" (2022 map)" if self.series == "static" else " (change series)"))

    @property
    def hosted(self) -> dict | None:
        """The COG copy this mirror hosts when Zenodo's file is not a COG
        (fetch_cogs.py copies such a file whole, checks it and converts it)."""
        return self.cog.get("hosted")

    @property
    def data_href(self) -> str:
        """Where the 300 m values are read: the hosted copy, or Zenodo."""
        return f"{PUBLIC}/{self.dir}/data.tif" if self.hosted else self.url

    @property
    def bbox(self) -> list[float]:
        if self.ov:
            return self.ov["footprint"]
        a, _, c, _, e, f = self.cog["grid"]["transform"]
        rows, cols = self.cog["grid"]["shape"]
        return [max(-180.0, c), max(-90.0, f + e * rows), min(180.0, c + a * cols), min(90.0, f)]


class Layer:
    """One threat class: one collection."""

    def __init__(self, cid: str, epochs: list[Epoch]):
        self.id = cid
        self.epochs = sorted(epochs, key=lambda e: e.year)
        self.code = self.epochs[0].meta["code"]
        self.title = self.epochs[0].meta["title"]
        self.gloss = self.epochs[0].meta["gloss"]
        self.vmax = (self.epochs[-1].ov or {}).get("vmax") or 1.0
        self.facts = content.THREATS[cid]

    @property
    def newest(self) -> Epoch:
        return self.epochs[-1]

    @property
    def oldest(self) -> Epoch:
        return self.epochs[0]

    @property
    def change(self) -> list[Epoch]:
        return [e for e in self.epochs if e.series == "change"]

    @property
    def bbox(self) -> list[float]:
        bb = [e.bbox for e in self.epochs]
        return [min(b[0] for b in bb), min(b[1] for b in bb),
                max(b[2] for b in bb), max(b[3] for b in bb)]


def load(up: dict) -> list[Layer]:
    ov = {p.stem: json.loads(p.read_text()) for p in sorted((STATE / "overviews").glob("*.json"))}
    epochs = []
    for p in sorted((STATE / "cogs").glob("*.json")):
        cog = json.loads(p.read_text())
        if not cog["cog"]["valid"] and not cog.get("hosted"):
            # Every data asset is a COG: Zenodo's, or the copy fetch_cogs.py
            # makes of a file that fails the check. Neither is here.
            raise SystemExit(f"{cog['key']} fails GDAL's COG check and has no hosted COG "
                             f"copy: {cog['cog']['errors']}; run tools/fetch_cogs.py")
        series = layers.parse(cog["key"])["series"]
        files = {f["key"]: f for f in up[series]["files"]}
        f = files.get(cog["key"])
        if not f or f["md5"] != cog["md5"] or up[series]["record"] != cog["record"]:
            raise SystemExit(f"state/cogs/{p.name} does not match state/upstream.json: run "
                             "tools/fetch_cogs.py")
        item = layers.parse(cog["key"])["item"]
        o = ov.get(item)
        if o and o["source_md5"] != cog["md5"]:
            raise SystemExit(f"state/overviews/{item}.json is stale: run tools/make_overview.py")
        epochs.append(Epoch(cog, o, up))
    expected = {f["key"] for rec in up.values() for f in rec["files"] if f["key"].endswith(".tif")}
    have = {e.cog["key"] for e in epochs}
    if expected != have:
        raise SystemExit(f"COGs without a state: {sorted(expected - have)}; run tools/fetch_cogs.py")
    by: dict[str, list[Epoch]] = {}
    for e in epochs:
        by.setdefault(e.coll, []).append(e)
    order = [v[0] for v in layers.LAYERS.values()]
    return [Layer(c, by[c]) for c in order if c in by]


# ---------------------------------------------------------------- items

def render_for(layer: Layer) -> dict:
    zero = palettes.zero_transparent(layer.id)
    return {
        "title": (f"{short_title(layer)}, 0 to {layer.vmax:g} ({palettes.label(layer.id)}"
                  + ("; 0 transparent)" if zero else ")")),
        "assets": ["data"],
        "colormap_name": palettes.ramp_name(layer.id),
        "rescale": palettes.rescale(layer.id, layer.vmax),
        **({"nodata": 0} if zero else {}),
        "resampling": "bilinear",
    }


def renders_for(layer: Layer) -> dict:
    """The browser's render first (it draws the first render that lists the
    asset), then one for rio-tiler clients, which clip a descending rescale to
    one value and mask NaN only with a NaN nodata (tools/palettes.py)."""
    out = {"default": render_for(layer)}
    name = palettes.ramp_name(layer.id) + ("_r" if palettes.reversed_(layer.id) else "")
    zero = ("0 the lightest colour" if palettes.reversed_(layer.id) or name == "ylgn"
            else "0 the darkest colour")
    out["rio-tiler"] = dict(
        render_for(layer),
        title=f"{short_title(layer)}, 0 to {layer.vmax:g} ({name}, NaN transparent, {zero}; "
              "for rio-tiler and titiler)",
        nodata="nan",   # rio-tiler masks NaN only when told
        colormap_name=name,
        rescale=[[0, layer.vmax]])
    return out


def stats_block(e: Epoch) -> dict:
    s = e.cog["stats"]
    return {"minimum": s["minimum"], "maximum": s["maximum"], "mean": s["mean"],
            "stddev": s["stddev"], "valid_percent": s["valid_percent"]}


def rgba_bands(collection: str) -> list[dict]:
    alpha = ("255 where the source value is above 0, 0 where it is 0 or NaN"
             if palettes.zero_transparent(collection) else
             "255 where the source value is a number, 0 where it is NaN")
    return [{"name": "red", "data_type": "uint8"}, {"name": "green", "data_type": "uint8"},
            {"name": "blue", "data_type": "uint8"},
            {"name": "alpha", "data_type": "uint8",
             "description": alpha}]


def overview_asset(e: Epoch, layer: Layer, href: str, roles: list[str]) -> dict:
    ov = e.ov
    a, b, c, d, ee, f = ov["transform"]
    rows, cols = ov["shape"]
    return {
        "href": href,
        "type": COG,
        "roles": roles,
        "title": f"{e.meta['title']}, {e.year}, web overview (about 2.4 km)",
        "description": (
            f"8-bit RGBA picture of the {e.year} layer in Web Mercator on the zoom 6 grid, "
            f"coloured 0 to {layer.vmax:g} in {palettes.describe(layer.id)}"
            + ", as the item's render draws the data"
            + (" (alpha 0 where the source is NaN or 0)" if palettes.zero_transparent(layer.id)
               else " (alpha 0 where the source is NaN)")
            + ". Rendered by "
            "tools/make_overview.py from the "
            + ("8 x 8 average of a whole copy of the upstream file. " if e.hosted else
               "upstream COG's internal overview at 1/8 resolution. ")
            + "Its pixels are colours, not "
            "index values: use the data asset for analysis."),
        "file:size": ov["size"],
        "file:checksum": sha256_multihash(ov["sha256"]),
        "start_datetime": e.start,
        "end_datetime": e.end,
        "proj:code": "EPSG:3857",
        "proj:shape": [rows, cols],
        "proj:transform": [a, b, c, d, ee, f],
        "proj:bbox": [round(c, 3), round(f + ee * rows, 3), round(c + a * cols, 3), round(f, 3)],
        "data_type": "uint8",
        "bands": rgba_bands(layer.id),
    }


def item_for(e: Epoch, layer: Layer) -> dict:
    g = e.cog["grid"]
    w, s, east, n = e.bbox
    series_note = (
        "Part of the 1990-2020 change series: the record calls it \"consistent for the change "
        "datasets for 1990-2020\"." if e.series == "change" else
        "The 2022 map: the record calls it \"static\" data, not to be used to \"calculate "
        "change with 1990-2020 datasets\".")
    h = e.hosted
    if h:
        source = (f"A cloud-optimized copy, hosted with this catalog, of `{e.cog['key']}` in "
                  f"Zenodo record {e.cog['record']}: that file is not a COG (GDAL's check: "
                  f"\"{e.cog['cog']['errors'][0]}\"; it is stored in one-row strips with no "
                  "overviews), so tools/fetch_cogs.py copied it whole, checked Zenodo's md5, "
                  "and rewrote it with GDAL (DEFLATE, 256 px tiles, "
                  f"{len(h['overviews'])} overviews); the band checksum matches the source, "
                  "so the values are the authors'. ")
        layout = "Statistics are over an 8 x 8 average of the whole file."
    else:
        source = f"`{e.cog['key']}` in Zenodo record {e.cog['record']}, linked in place: "
        layout = (f"DEFLATE, {g['block'][0]} px tiles, {len(g['overviews'])} internal "
                  "overviews; GDAL's COG check passes. Statistics are over the internal "
                  "overview at 1/8 resolution. Zenodo throttles heavy readers: see the agent "
                  "guide before scripting reads.")
    assets = {
        "data": {
            "href": "./data.tif" if h else e.url,
            "type": COG,
            # "visual" too: portolan-browser draws an item's best-scored COG,
            # and the item page must draw the 300 m values (with the render
            # below), not the 2.4 km overview.
            "roles": ["data", "visual"],
            "title": (f"{e.meta['title']}, {e.year}, 300 m "
                      f"({'COG copy on Source Cooperative' if h else 'COG on Zenodo'})"),
            "description": (
                source + "One float32 band, the degree of human modification from 0.0 "
                "(none) to 1.0 (full), NaN outside mapped land (no nodata tag; NaN marks it). "
                f"{g['shape'][1]:,} x {g['shape'][0]:,} pixels of {g['transform'][0]:.10f} "
                f"degrees (300 m at the equator), EPSG:4326. {layout}"),
            "file:size": h["size"] if h else e.cog["size"],
            "file:checksum": (sha256_multihash(h["sha256"]) if h
                              else md5_multihash(e.cog["md5"])),
            # No "nodata": the files declare none, NaN marks it, and rustac
            # (which writes items.parquet) rejects the raster extension's "nan".
            "data_type": g["data_type"],
            "raster:spatial_resolution": 300,
            "raster:sampling": "area",
            "bands": [{"name": f"hm_{e.meta['code'].lower()}",
                       "description": f"Human modification, {e.meta['gloss']} (0.0 to 1.0)",
                       "data_type": g["data_type"],
                       "statistics": stats_block(e)}],
        },
    }
    if e.ov:
        assets["overview"] = overview_asset(e, layer, "./overview.tif", ["overview"])
    props = {
        "title": e.title,
        "description": (f"Human modification of terrestrial ecosystems by {e.meta['gloss']}, "
                        f"nominal year {e.year}, 300 m. {series_note}"),
        "datetime": None,
        "start_datetime": e.start,
        "end_datetime": e.end,
        "proj:code": f"EPSG:{g['epsg']}",
        "proj:shape": g["shape"],
        "proj:transform": g["transform"],
        "gsd": 300,
        "ghm:epoch": e.year,
        "ghm:series": e.series,
        "ghm:threat": e.meta["code"],
        "ghm:zenodo_record": e.cog["record"],
        "renders": renders_for(layer),
        "sci:doi": e.rec["doi"],
        "sci:citation": CITATION,
        "updated": utc(e.rec["updated"]),
    }
    return {
        "type": "Feature",
        "stac_version": "1.1.0",
        "stac_extensions": [PORTOLAN_SCHEMA, EXT["proj"], EXT["file"], EXT["raster"],
                            EXT["render"], EXT["sci"]],
        "id": e.id,
        "collection": layer.id,
        "bbox": [w, s, east, n],
        "geometry": {"type": "Polygon", "coordinates": [[
            [w, s], [east, s], [east, n], [w, n], [w, s]]]},
        "properties": props,
        "links": [
            {"rel": "root", "href": "../../catalog.json", "type": "application/json",
             "title": "Global Human Modification v3"},
            {"rel": "parent", "href": "../collection.json", "type": "application/json",
             "title": collection_title(layer)},
            {"rel": "collection", "href": "../collection.json", "type": "application/json",
             "title": collection_title(layer)},
            {"rel": "license", "href": CC_BY, "type": "text/html",
             "title": "Creative Commons Attribution 4.0 International (CC BY 4.0)"},
            {"rel": "via", "href": record_page(e.rec), "type": "text/html",
             "title": f"Zenodo record {e.rec['record']}: {e.rec['title']}"},
            *([{"rel": "via", "href": e.url, "type": GEOTIFF,
                "title": f"Zenodo's own file, {e.cog['key']} (striped GeoTIFF, not a COG; "
                         "the data asset is a COG copy of it)"}] if e.hosted else []),
            {"rel": "cite-as", "href": f"https://doi.org/{e.rec['doi']}", "type": "text/html",
             "title": f"Dataset DOI {e.rec['doi']}"},
            {"rel": "alternate", "href": browser(f"{e.dir}/{e.id}.json"), "type": "text/html",
             "title": "Open in the data browser"},
        ],
        "assets": assets,
    }


# ---------------------------------------------------------------- collection

def collection_title(layer: Layer) -> str:
    if layer.id == "overall":
        return "Human modification, all threats combined (300 m, 1990-2022)"
    return f"Human modification by {layer.title.lower()} (300 m, 1990-2022)"


def short_title(layer: Layer) -> str:
    return "All threats combined" if layer.id == "overall" else layer.title


def style_for(layer: Layer, e: Epoch) -> dict:
    ov_url = f"cog://{PUBLIC}/{e.dir}/overview.tif"
    data_url = f"cog://{e.data_href}{palettes.cog_hash(layer.id, layer.vmax)}"
    attribution = ATTRIBUTION
    return {
        "version": 8,
        "name": f"{short_title(layer)}, {e.year}",
        "metadata": {"portolan:description": (
            f"{short_title(layer)} in {e.year} over Esri World Light Gray, 0 to "
            f"{layer.vmax:g} in {palettes.describe(layer.id)}; values above {layer.vmax:g} "
            f"take the top colour. Zooms 0 to {OVERVIEW_MAXZOOM} draw the 2.4 km overview COG "
            f"on Source Cooperative; from zoom {OVERVIEW_MAXZOOM + 1} the 300 m COG on Zenodo, "
            "coloured in the client by maplibre-cog-protocol with its closest scheme ("
            f"`{palettes.cog_hash(layer.id, layer.vmax)}`). NaN (sea, unmapped land) is "
            "transparent"
            + ("; 0 is transparent in the overview, but maplibre-cog-protocol cannot make a "
               "value transparent, so from zoom "
               f"{OVERVIEW_MAXZOOM + 1} land this threat does not reach takes the ramp's "
               "lowest colour" if palettes.zero_transparent(layer.id) else "")
            + ". Needs maplibre-cog-protocol for cog:// sources.")},
        "sources": {
            "basemap": BASEMAP,
            "overview": {"type": "raster", "tileSize": 256, "url": ov_url,
                         "maxzoom": OVERVIEW_MAXZOOM, "attribution": attribution},
            "full": {"type": "raster", "tileSize": 256, "url": data_url,
                     "attribution": attribution},
        },
        "layers": [
            {"id": "basemap", "type": "raster", "source": "basemap"},
            {"id": "overview", "type": "raster", "source": "overview",
             "maxzoom": OVERVIEW_MAXZOOM + 1,
             "paint": {"raster-resampling": "linear", "raster-opacity": 0.9}},
            {"id": "full", "type": "raster", "source": "full", "minzoom": OVERVIEW_MAXZOOM + 1,
             "paint": {"raster-resampling": "nearest", "raster-opacity": 0.9}},
        ],
    }


def collection_for(layer: Layer, up: dict) -> dict:
    newest, oldest = layer.newest, layer.oldest
    cdir = CATALOG / layer.id
    if layer.id == "overall":
        lead = ("The overall human modification index of Theobald et al. (2025): the "
                "cumulative degree to which 16 threats from the IUCN threat classification "
                "modify terrestrial ecosystems")
    else:
        lead = (f"The {layer.title.lower()} threat class (IUCN class {layer.facts['iucn']}) of "
                "Theobald et al. (2025)'s human modification index")
    desc = (
        f"{lead}, at 300 m for every land pixel except Antarctica, from 0.0 (unmodified) to "
        f"1.0 (fully modified). One item per epoch: {len(layer.change)} epochs of the "
        f"1990-2020 change series and the 2022 map, which the authors say not to compare with "
        f"the series. The GeoTIFFs stay on [Zenodo]({record_page(up['change'])})"
        + "".join(f" (except {e.year}: Zenodo's file is not a COG, so this mirror hosts a COG "
                  "copy)" for e in layer.epochs if e.hosted)
        + "; this mirror adds the item JSON, an item index, web overviews and documentation. "
        "Read the "
        "[agent guide](AGENTS.md) before scripting reads: Zenodo throttles heavy readers.")
    assets = {
        "items": {"href": "./items.parquet", "type": PARQUET, "roles": ["collection-mirror"],
                  "title": "Item index (stac-geoparquet)",
                  "description": "Every item of this collection, one row per epoch."},
    }
    if newest.ov:
        ov = overview_asset(newest, layer, f"./{newest.id}/overview.tif", ["overview", "visual"])
        ov["title"] = f"{short_title(layer)}, {newest.year} (newest epoch), web overview"
        assets["overview"] = ov
    styles = [(f"style-{newest.year}", newest, ["style", "default"]),
              (f"style-{oldest.year}", oldest, ["style"])]
    for key, e, roles in styles:
        p = cdir / "styles" / f"{e.year}.json"
        assets[key] = {
            "href": f"./styles/{e.year}.json", "type": STYLE, "roles": roles,
            "title": f"{short_title(layer)}, {e.year}"
                     + (" (2022 map)" if e.series == "static" else " (change series start)"),
            "description": style_for(layer, e)["metadata"]["portolan:description"],
            **(file_meta(p) if p.exists() else {}),
        }
    thumb = cdir / "thumbnail.png"
    if thumb.exists():
        assets["thumbnail"] = {
            "href": "./thumbnail.png", "type": "image/png", "roles": ["thumbnail"],
            "title": "Thumbnail",
            "description": (f"The {newest.year} web overview of the land between 60 S and 84 N "
                            "over Esri World Light Gray, rendered by tools/make_thumbnail.py."),
            **file_meta(thumb),
        }
    if layer.id == "overall":
        for s, rec in up.items():
            z = next((f for f in rec["files"] if f["key"].endswith(".zip")), None)
            if z:
                assets[f"summary-stats-{s}"] = {
                    "href": f"https://zenodo.org/api/records/{rec['record']}/files/{z['key']}/content",
                    "type": "application/zip", "roles": ["metadata"],
                    "title": f"Authors' summary statistics, {SERIES_TITLE[s]} ({z['key']}, on Zenodo)",
                    "description": ("The summary tables the authors publish in the same Zenodo "
                                    "record, linked in place."),
                    "file:size": z["size"], "file:checksum": md5_multihash(z["md5"]),
                }
    rel = f"{layer.id}/collection.json"
    return {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": [PORTOLAN_SCHEMA, EXT["item_assets"], EXT["file"], EXT["proj"],
                            EXT["raster"], EXT["render"], EXT["sci"], EXT["contacts"]],
        "id": layer.id,
        "title": collection_title(layer),
        "description": desc,
        "keywords": ["human modification", "human pressure", "human footprint", "gHM",
                     "IUCN threats", "biodiversity", "30x30", "land use", "300 m", "global",
                     "time series"] + ([] if layer.id == "overall" else [layer.title.lower()]),
        "license": "CC-BY-4.0",
        "providers": [
            {"name": "David M. Theobald (Conservation Planning Technologies) and The Nature "
                     "Conservancy",
             "roles": ["producer", "licensor"],
             "url": PAPER,
             "description": ("Theobald, Oakleaf, Moncrieff, Voigt, Kiesecker and Kennedy made "
                             "the datasets in Google Earth Engine and publish them on Zenodo "
                             "under CC BY 4.0.")},
            {"name": "Portolan Mirrors", "roles": ["host"], "url": HOSTING, "email": CONTACT,
             "description": ("Maintains this mirror's STAC items, item index, overviews and "
                             "documentation" + (
                                 ", and a COG copy of the one upstream file that is not a COG. "
                                 "The other GeoTIFFs stay on Zenodo."
                                 if any(e.hosted for e in layer.epochs) else
                                 ". The GeoTIFFs stay on Zenodo."))},
        ],
        "contacts": [{"name": "Portolan Mirrors", "organization": "Portolan Mirrors",
                      "roles": ["maintainer"], "emails": [{"value": CONTACT}]}],
        "extent": {"spatial": {"bbox": [layer.bbox]},
                   "temporal": {"interval": [[oldest.start, newest.end]]}},
        "updated": max(utc(e.rec["updated"]) for e in layer.epochs),
        "sci:citation": CITATION,
        "sci:doi": PAPER.removeprefix("https://doi.org/"),
        "summaries": {
            "ghm:epoch": [e.year for e in layer.epochs],
            "ghm:series": sorted({e.series for e in layer.epochs}),
            "ghm:threat": [layer.code],
            "gsd": [300],
            "proj:code": ["EPSG:4326"],
        },
        "renders": renders_for(layer),
        "item_assets": {
            "data": {"type": COG, "roles": ["data", "visual"],
                     "title": ("Human modification, 300 m (COG)" if any(e.hosted for e in layer.epochs)
                               else "Human modification, 300 m (COG on Zenodo)"),
                     "data_type": "float32", "raster:spatial_resolution": 300},
            "overview": {"type": COG, "roles": ["overview"],
                         "title": "Web overview (about 2.4 km, RGBA)"},
        },
        "links": [
            {"rel": "root", "href": "../catalog.json", "type": "application/json",
             "title": "Global Human Modification v3"},
            {"rel": "parent", "href": "../catalog.json", "type": "application/json",
             "title": "Global Human Modification v3"},
            *doc_links("Collection README", "Collection agent guide"),
            *license_links(up),
            *via_links(up),
            {"rel": "cite-as", "href": PAPER, "type": "text/html",
             "title": "Theobald et al. (2025), Scientific Data 12, 489"},
            {"rel": "related", "href": GEE_90M, "type": "text/html",
             "title": "Earth Engine catalog: TNC Global Human Modification v3 (2022, 90 m, not "
                      "in this mirror)"},
            {"rel": "related", "href": EE_APP, "type": "text/html",
             "title": "The authors' Earth Engine viewer for Human Modification v3"},
            *[{"rel": "item", "href": f"./{e.id}/{e.id}.json", "type": "application/geo+json",
               "title": e.title} for e in layer.epochs],
            *nav_links(rel),
        ],
        "assets": assets,
    }


# ---------------------------------------------------------------- root

def root_catalog(layers_: list[Layer], up: dict) -> dict:
    icon = CATALOG / "_assets" / "icon.png"
    return {
        "type": "Catalog",
        "stac_version": "1.1.0",
        "stac_extensions": [PORTOLAN_SCHEMA],
        "id": SLUG,
        "title": "Global Human Modification v3",
        "description": (
            "A Portolan mirror of Theobald et al.'s Global Human Modification v3: how much "
            "industrial human activity modifies every 300 m of land, from 0 to 1, as a "
            "1990-2020 change series every five years and a 2022 map, overall and for each of "
            f"eight threat classes ({len(layers_)} collections). The COGs are linked in place on "
            f"[Zenodo]({record_page(up['change'])}), CC BY 4.0"
            + (", except where Zenodo's file is not a COG and this catalog hosts a COG copy"
               if any(e.hosted for l in layers_ for e in l.epochs) else "")
            + ". Read the "
            "[agent guide](AGENTS.md) before you script reads."),
        "updated": max(utc(r["updated"]) for r in up.values()),
        "ghm:zenodo_records": {s: r["record"] for s, r in up.items()},
        # Zenodo's last-modified time of each record, so tools/compare_published.py
        # can tell a published metadata-only edit (same record id) from an older one.
        "ghm:zenodo_updated": {s: r["updated"] for s, r in up.items()},
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json",
             "title": "Global Human Modification v3"},
            {"rel": "self", "href": f"{PUBLIC}/catalog.json", "type": "application/json"},
            *doc_links("Catalog README", "Catalog agent guide"),
            *license_links(up),
            *via_links(up),
            {"rel": "cite-as", "href": PAPER, "type": "text/html",
             "title": "Theobald et al. (2025), Scientific Data 12, 489"},
            *[{"rel": "child", "href": f"./{l.id}/collection.json", "type": "application/json",
               "title": collection_title(l)} for l in layers_],
            *nav_links("catalog.json"),
            *([{"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
                "title": "Catalog icon (the viridis ramp of the overall index; not a publisher logo)"}]
              if icon.exists() else []),
        ],
    }


# ---------------------------------------------------------------- docs

def items_url(layer: Layer) -> str:
    return f"{PUBLIC}/{layer.id}/items.parquet"


def epoch_table(layer: Layer) -> str:
    t5 = content.table5(layer.id)
    rows = ["| Epoch | Mean (paper, 300 m) | Mean (overview) | Modified land | "
            "Maximum (overview) |",
            "|---|---:|---:|---:|---:|"]
    for e in layer.epochs:
        s = e.cog["stats"]
        label = f"{e.year} map" if e.series == "static" else str(e.year)
        rows.append(f"| {label} | {num(t5.get(e.year))} | "
                    f"{num(s['mean'])} | {pct(s['positive_percent'])} | {s['maximum']:.3f} |")
    return "\n".join(rows)


def class_table(layer: Layer) -> str:
    names = ["very low (below 0.01)", "low (0.01 to 0.1)", "moderate (0.1 to 0.4)",
             "high (0.4 to 0.7)", "very high (above 0.7)"]
    head = "| Epoch | " + " | ".join(n.split(" (")[0] for n in names) + " |"
    rows = [head, "|---:|" + "---:|" * len(names)]
    for e in layer.epochs:
        c = e.cog["stats"]["classes"]
        total = sum(c)
        rows.append(f"| {e.year} | " + " | ".join(pct(100 * v / total) for v in c) + " |")
    return "\n".join(rows)


def threat_table(layer: Layer) -> str:
    rows = ["| Threat (IUCN number) | Data sources the paper lists |", "|---|---|"]
    rows += [f"| {t} | {src} |" for t, src in layer.facts["threats"]]
    return "\n".join(rows)


def quickstart_sql(layer: Layer) -> str:
    return (f"SELECT id, \"ghm:epoch\" AS epoch, \"ghm:series\" AS series,\n"
            f"       assets.data.href AS cog\n"
            f"FROM read_parquet('{items_url(layer)}')\n"
            f"ORDER BY epoch;")


def class_findings(layer: Layer) -> list[str]:
    """What the measured statistics and the paper's Table 5 say about this
    class, as bullets. Every number is computed here from the states."""
    t5 = content.table5(layer.id)
    ch = [e for e in layer.change]
    first = next((e for e in ch if t5.get(e.year) is not None), None)
    last = ch[-1]
    out = []
    if first and t5.get(last.year) is not None and first is not last:
        a, b = t5[first.year], t5[last.year]
        change = f" ({100 * (b - a) / a:+.0f} %)" if a else ""
        out.append(f"- The paper's global mean goes from {num(a)} in {first.year} to {num(b)} "
                   f"in {last.year}{change}; "
                   f"{num(t5[2022]) if t5.get(2022) else 'no value'} on the 2022 map.")
    maxima = sorted({round(e.cog["stats"]["maximum"], 3) for e in layer.epochs if
                     e.cog["stats"]["maximum"] > 0})
    if len(maxima) == 1:
        out.append(f"- No pixel of the overview exceeds {maxima[0]:g} in any epoch: the class "
                   f"tops out there." if maxima[0] < 1 else
                   "- Every epoch reaches 1.0, full modification, somewhere.")
    else:
        out.append(f"- The overview maximum ranges from {maxima[0]:g} to {maxima[-1]:g} across "
                   "epochs.")
    pf, pl = ch[0].cog["stats"]["positive_percent"], last.cog["stats"]["positive_percent"]
    out.append(f"- {pct(pl)} of mapped pixels are above 0 in {last.year}, against {pct(pf)} "
               f"in {ch[0].year}; on the 2022 map, "
               f"{pct(layer.newest.cog['stats']['positive_percent'])}.")
    return out


def collection_readme(layer: Layer, up: dict) -> str:
    n = len(layer.epochs)
    rel = f"{layer.id}/collection.json"
    what = ("all threats combined" if layer.id == "overall" else
            f"the {layer.title.lower()} threat class alone (IUCN class {layer.facts['iucn']})")
    hosted = [e for e in layer.epochs if e.hosted]
    parts = [
        f"# {collection_title(layer)}",
        "",
        nav_line(rel),
        "",
        f"How much {what} modifies each 300 m of the world's land, from 0.0 (none) to 1.0 "
        "(full), in version 3 of the human modification index by David Theobald and "
        f"colleagues at The Nature Conservancy ([Theobald et al. 2025]({PAPER})). "
        + ("On appropriate use, the paper: " if layer.id == "overall" else "From the Methods: ")
        + f"\"{content.QUOTES[layer.id]}\"",
        "",
        f"{n} items, one per nominal year: {layer.change[0].year}-{layer.change[-1].year} "
        f"every five years (Zenodo record [{up['change']['record']}]({record_page(up['change'])})) "
        f"and the 2022 map (record [{up['static']['record']}]({record_page(up['static'])})). "
        + ("Each data asset is the authors' COG on Zenodo, linked in place" if not hosted else
           f"Each data asset is the authors' COG on Zenodo, linked in place, except "
           f"{', '.join(str(e.year) for e in hosted)} (a hosted COG copy, see Limitations)")
        + "; each item also has a 2.4 km web overview.",
        claim_sql(f"SELECT count(*) FROM read_parquet('{items_url(layer)}') HAVING count(*) <> {n}"),
        "",
    ]
    if layer.facts["threats"]:
        parts += ["## What the class maps", "",
                  "Threats and inputs, from the paper's Tables 1 and 2 (abridged):", "",
                  threat_table(layer), ""]
    else:
        parts += ["## What the index combines", "",
                  "All 16 threats of the eight classes, each H = footprint x intensity "
                  "(Methods, Eq. 1), combined so that it \"minimizes confounding effects "
                  "caused by double-counting similar datasets\"; the classes are this "
                  "catalog's other collections.", ""]
    parts += [
        "## Values by epoch",
        "",
        "Paper: Table 5, global means at 300 m (a dash: \"data were not available\"). The "
        "rest: measured over each file's 1/8 overview (2.4 km), unweighted by area"
        + "".join(f"; for {e.year}, over an 8 x 8 average of the whole file"
                  for e in layer.epochs if e.hosted) + ".",
        "",
        epoch_table(layer),
        "",
        *class_findings(layer),
        "",
    ]
    if layer.id == "overall":
        parts += [
            "Share of mapped pixels in the paper's classes (\"very low (H < 0.01), low (H = "
            "0.01-0.1), ... moderate (H = 0.1-0.4), ... high, and ... very high modification "
            "(H > 0.7)\"). Counted per pixel, not per km2, so the far north, mostly very low, "
            "weighs more than its area; compare trends with the paper, not levels:",
            "",
            class_table(layer),
            "",
            "For 2022 the paper reports 43 %, 27 %, 20 %, 8 % and 2 % \"globally\".",
            "",
        ]
    parts += [
        "## Quickstart",
        "",
        "Epochs and their COGs, from the item index (DuckDB):",
        "",
        "```sql",
        quickstart_sql(layer),
        "```",
        "",
        f"Python that reads the 300 m values around {content.PLACES[layer.id][0]}: the "
        "[agent guide](AGENTS.md).",
        "",
        "## Limitations",
        "",
        "- Change means within 1990-2020; the 2022 map uses newer inputs (\"do not calculate "
        "change with 1990-2020 datasets\"). Antarctica, the 90 m map and Zenodo's slow "
        "serving: [catalog README](../README.md).",
    ]
    parts += layer_limits(layer)
    parts += [
        "",
        f"License: CC-BY-4.0 (why: [catalog README](../README.md#licence)). Cite {PAPER}. "
        "[Agent guide](AGENTS.md).",
    ]
    return "\n".join(parts)


def layer_limits(layer: Layer) -> list[str]:
    zero = [e.year for e in layer.epochs if e.cog["stats"]["maximum"] == 0]
    out = []
    if zero:
        out.append(f"- Every pixel is 0 in {', '.join(map(str, zero))} (measured): the paper's "
                   "Table 5 prints a dash for these years, \"data were not available for those "
                   "time periods\". Do not read 0 there as \"no logging\".")
    t5 = content.table5(layer.id)
    if layer.id == "energy-mining":
        out.append("- In every epoch of the change series the global mean stays below 0.0001 "
                   f"(Table 5: {num(t5[1990])} in 1990, {num(t5[2020])} in 2020) against "
                   f"{num(t5[2022])} in 2022: most of this class's inputs exist only for the "
                   "current year (the paper's Table 1 marks no time series for them).")
    if layer.id == "human-accessibility":
        out.append("- The records name this class HI and the paper HA (\"HA and HI are "
                   "interchangeable\"). Its values are small everywhere: the overview maximum "
                   f"is {max(e.cog['stats']['maximum'] for e in layer.epochs):.3f}.")
    for e in layer.epochs:
        if e.hosted:
            g = e.cog["grid"]
            _, _, _, _, ee, f = g["transform"]
            out.append(
                f"- Zenodo's {e.year} file (`{e.cog['key']}`) is not a cloud-optimized "
                "GeoTIFF (one-row strips, no overviews), so this catalog hosts a COG copy "
                f"with the same values, and the {e.year} item's `data` asset is that copy, on "
                "Source Cooperative, not Zenodo. Its grid also differs from the other files: "
                f"{g['shape'][0]:,} rows from {f:.2f} to {f + ee * g['shape'][0]:.2f} degrees "
                "latitude, not 90 to -90.")
    if layer.vmax < 1:
        out.append(f"- The colour ramp stops at {layer.vmax:g}, not 1, so that small values "
                   "show; values above it take the top colour.")
    return out


def mean_gap(layer: Layer) -> str:
    """How the overview means compare with the paper's, as prose."""
    t5 = content.table5(layer.id)
    used = [e for e in layer.epochs if t5.get(e.year) and t5[e.year] >= 0.0001]
    if not used:
        return " (the paper's Table 5 is below 0.0001 or blank for every epoch here)"
    gaps = [(e.cog["stats"]["mean"] - t5[e.year]) / t5[e.year] for e in used]
    left = len(used) < len(layer.epochs)
    where = (f"for {', '.join(str(e.year) for e in used)}" if left else "")
    lo, hi = sorted(abs(g) for g in (min(gaps), max(gaps)))
    span = (f"{100 * lo:.0f} %" if round(100 * lo) == round(100 * hi)
            else f"{100 * lo:.0f} % to {100 * hi:.0f} %")
    if max(gaps) < 0:
        text = f"{span} below the paper's Table 5 mean{'s' if len(used) > 1 else ''}"
    elif min(gaps) > 0:
        text = f"{span} above the paper's Table 5 mean{'s' if len(used) > 1 else ''}"
    else:
        text = (f"from {100 * min(gaps):+.0f} % to {100 * max(gaps):+.0f} % against the paper's "
                "Table 5 means")
    tail = ("; the paper's other means are below 0.0001 or blank, too small to compare"
            if left else "")
    return f"; {where + ', ' if where else 'they run '}{text}{tail}"


RELATED = {
    "agriculture": ["biological-resource-use", "natural-systems-modification"],
    "biological-resource-use": ["agriculture", "energy-mining"],
    "built-up": ["transportation", "pollution"],
    "energy-mining": ["pollution", "transportation"],
    "human-accessibility": ["transportation", "built-up"],
    "natural-systems-modification": ["agriculture", "energy-mining"],
    "pollution": ["built-up", "energy-mining"],
    "transportation": ["built-up", "human-accessibility"],
}


def recipe_code(layer: Layer) -> tuple[str, str]:
    r = content.RECIPES[layer.id]
    place, box = content.PLACES[layer.id]
    by_year = {e.year: e for e in layer.epochs}
    lines = ["import numpy as np", "import rasterio", "from rasterio.windows import from_bounds", "",
             "# GDAL must not probe Zenodo for sidecar files; both data URL forms are allowed",
             'ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",',
             '           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")',
             f"BOX = {box}   # {place}: west, north, east, south", "",
             "def read(url):",
             "    with rasterio.Env(**ENV), rasterio.open(url) as src:",
             "        w = from_bounds(BOX[0], BOX[3], BOX[2], BOX[1], src.transform)",
             "        return src.read(1, window=w.round_offsets().round_lengths())", ""]
    for name, year in zip("ab", r["epochs"]):
        lines.append(f'{name} = read("{by_year[year].data_href}")')
    lines += r["code"]
    return r["ask"] + f" ({place}):", "\n".join(lines)


def collection_agents(layer: Layer) -> str:
    ask, code = recipe_code(layer)
    related = ([f"[`{c}`](../{c}/collection.json)" for c in RELATED[layer.id]]
               if layer.id != "overall" else [])
    lines = [
        f"# Agent guide: {collection_title(layer)}",
        "",
        "CRS, NaN, Zenodo limits and the change-series rule: [catalog agent guide](../AGENTS.md).",
        "",
        "## Layout",
        "",
        f"Items `{layer.id}-<year>`, `ghm:threat` = `{layer.code}`; files "
        f"`HMv20240801_<year>c_{layer.code}.tif` and `HMv20240801_2022s_{layer.code}_300.tif`. "
        f"Index: `{items_url(layer)}`.",
        "",
        "## Reading the values",
        "",
        *([f"- Inside the class: {', '.join(t for t, _ in layer.facts['threats'])}."]
          if layer.facts["threats"] else []),
        *class_findings(layer),
        "",
        "## Recipes",
        "",
        ask,
        "",
        "```python",
        code,
        "```",
        "",
        "Per-epoch statistics from the index (DuckDB lists are 1-based):",
        "",
        "```sql",
        f"SELECT id, assets.data.bands[1].statistics.mean AS mean,\n"
        f"       assets.data.bands[1].statistics.maximum AS maximum\n"
        f"FROM read_parquet('{items_url(layer)}') ORDER BY id;",
        "```",
        "",
        "## Quirks",
        "",
        f"- Ramp: 0 to {layer.vmax:g}, {palettes.describe(layer.id)}"
        + ("." if layer.id == "overall" else
           ", 0 transparent; the maximum is the 98th percentile of modified pixels over all "
           "epochs, rounded up to 0.05."),
        "- Statistics are unweighted pixel means of the 1/8 overview"
        + "".join(f" ({e.year}: of an 8 x 8 average of the whole file)" for e in layer.epochs
                  if e.hosted) + mean_gap(layer) + ".",
    ]
    if layer.id == "overall":
        lines.append("- Not the sum of the classes: threats are combined to avoid "
                     "\"double-counting similar datasets\".")
        lines.append("- The authors' summary tables: collection assets "
                     "`summary-stats-change` and `summary-stats-static` (zips on Zenodo).")
    lines += [b for b in layer_limits(layer) if not b.startswith("- The colour ramp stops")]
    lines += [
        "",
        "## Related collections",
        "",
        ("The eight threat classes, listed in the [catalog README](../README.md), are its "
         "components." if layer.id == "overall" else
         f"[`overall`](../overall/collection.json) combines this class with the others; "
         f"other threat classes: {', '.join(related)}."),
        "",
        "## Provenance",
        "",
        f"Zenodo's listing (size, md5) of each `{layer.code}` file and a range read of its "
        f"header and 1/8 overview (`tools/fetch_cogs.py`)"
        + "".join(f"; the {e.year} file, which has no overviews, was copied whole and averaged "
                  "over 8 x 8 pixels" for e in layer.epochs if e.hosted) + ".",
    ]
    return "\n".join(lines)


def root_readme(layers_: list[Layer], up: dict) -> str:
    hosted = [e for l in layers_ for e in l.epochs if e.hosted]
    n_linked = sum(len(l.epochs) for l in layers_) - len(hosted)
    rows = ["| Collection | Threat class | Items | Docs |", "|---|---|---:|---|"]
    for l in layers_:
        iucn = l.facts["iucn"]
        cls = f"`{l.code}`" + ("" if iucn is None else f" (IUCN {iucn})")
        rows.append(f"| [{collection_title(l)}]({browser(f'{l.id}/collection.json')}) | {cls} | "
                    f"{len(l.epochs)} | [README]({l.id}/README.md) · [AGENTS]({l.id}/AGENTS.md) |")
    ch, st = up["change"], up["static"]
    return "\n".join([
        "# Global Human Modification v3",
        "",
        nav_line("catalog.json"),
        "",
        "A Portolan mirror of the third version of the global human modification datasets "
        f"by David M. Theobald and colleagues at The Nature Conservancy ([Theobald et al. "
        f"2025, *Scientific Data* 12, 489]({PAPER})). For each 300 m pixel of land except "
        "Antarctica the index gives the degree of human modification of terrestrial "
        "ecosystems, from 0.0 to 1.0, built from 16 threats of the IUCN threat "
        "classification grouped into eight classes. The authors publish a change series for "
        "1990-2020 in five-year steps and a separate 2022 map, overall and per class. "
        "The authors expect it to support reporting on the CBD's Global Biodiversity Framework: the "
        "headline indicator for Goal A is the extent of natural ecosystems, and \"HM "
        "provides a fit-for-purpose, operational estimation of 'natural' defined as the "
        "complement of human modified\".",
        "",
        "The paper validates the 2022 map against the Global Land Use Emergent Dataset: "
        "\"the root-mean squared error (RMSE) for the HM v3 dataset was 0.180 and 0.178 (300 "
        "and 90 m)\".",
        "",
        "## Collections",
        "",
        "\n".join(rows),
        "",
        "## What is mirrored, and where the bytes are",
        "",
        f"- Zenodo record [{ch['record']}]({record_page(ch)}) ({ch['title']}, DOI "
        f"[{ch['doi']}](https://doi.org/{ch['doi']})): "
        f"{sum(1 for f in ch['files'] if f['key'].endswith('.tif'))} GeoTIFFs, "
        f"{sum(f['size'] for f in ch['files']) / 1e9:.1f} GB.",
        f"- Zenodo record [{st['record']}]({record_page(st)}) ({st['title']}, DOI "
        f"[{st['doi']}](https://doi.org/{st['doi']})): "
        f"{sum(1 for f in st['files'] if f['key'].endswith('.tif'))} GeoTIFFs, "
        f"{sum(f['size'] for f in st['files']) / 1e9:.1f} GB.",
        f"- {n_linked} of them are COGs, linked in place: Zenodo answers cross-origin range "
        "requests (`Access-Control-Allow-Origin: *`, HTTP 206), so browsers and GDAL read "
        "them directly. It serves them slowly (measured at about 0.65 MB/s for one download) "
        "and rate-limits requests, which is why this mirror does not copy 228 GB.",
        *[f"- `{e.cog['key']}` is not a COG (one-row strips, no overviews), so this catalog "
          f"hosts a COG copy with the same values ({e.hosted['size'] / 1e9:.1f} GB) as the "
          f"[`{e.id}`]({e.dir}/{e.id}.json) item's data." for e in hosted],
        "- Hosted here on Source Cooperative: the STAC JSON, one item index per collection, "
        "an RGBA web overview per item (about 2.4 km), styles, thumbnails and these docs"
        + (", and the COG copy above." if hosted else "."),
        f"- Not included: the [2025-2040 forecasts]({FORECAST}) (CC BY-NC 4.0, a non-commercial "
        f"licence) and the 90 m 2022 map, which is only on [Earth Engine]({GEE_90M}).",
        "",
        "## Licence",
        "",
        "**CC BY 4.0.** Credit the authors and cite the paper. Why CC BY 4.0:",
        "",
        "- both Zenodo records carry the licence `cc-by-4.0` (their API's `license` field);",
        f"- the paper's Data Records section: \"The human modification datasets are licensed "
        f"under CC BY 4.0\" ([PMC copy]({PAPER_PMC}));",
        f"- Google's [Earth Engine catalog page]({GEE_90M}) for the 2022 90 m assets lists "
        f"\"CC-BY-4.0\", and the [GEE Community Catalog v3 page]({COMMUNITY_V3}) says \"CC BY "
        "4.0\".",
        "",
        "CC BY-SA 4.0 has also been reported for this data. The only page found to say so "
        "was a GEE community catalog page for gHM v1.5, an earlier version of the dataset "
        "(it showed in a web search in December 2026, but its address, "
        "`samapriya.github.io/awesome-gee-community-datasets/projects/ghm/`, no longer "
        "resolves). Every source for v3, the authors' own included, says CC BY 4.0, so this "
        "mirror uses it.",
        "",
        f"Cite: {CITATION}.",
        "",
        "## Maintenance",
        "",
        f"Built from [{REPO.removeprefix('https://')}]({REPO}). A weekly job checks both "
        "Zenodo records for a new version and republishes what changed; see the repository "
        f"README. Contact: {CONTACT}.",
        "",
        "Start with the [agent guide](AGENTS.md).",
    ])


def root_agents(layers_: list[Layer], up: dict) -> str:
    return "\n".join([
        "# Agent guide: Global Human Modification v3",
        "",
        "## Shape of the catalog",
        "",
        f"- {len(layers_)} collections, one per threat code of the Zenodo file names: "
        + ", ".join(f"`{l.id}` ({l.code})" for l in layers_) + ".",
        "- One item per epoch in each; `ghm:series` separates the change series (`change`, "
        "file names `..._<year>c_<code>.tif`) from the 2022 map (`static`, "
        "`..._2022s_<code>_300.tif`).",
        "- Every collection has `items.parquet` (stac-geoparquet). Query it instead of "
        "walking JSON.",
        "",
        "## The data",
        "",
        "- One float32 band per COG: 0.0 is no modification, 1.0 full modification. Sea and "
        "unmapped land (Antarctica) are NaN, and the files declare no nodata value: use "
        "`np.nanmean`, or `WHERE NOT isnan(v)` style filters, never a sentinel.",
        "- EPSG:4326, pixel 0.0026949458523585646 degrees (300 m at the equator), grid origin "
        "-180.000823, 90.000412, so the grid overhangs the antimeridian by a fraction of a "
        "pixel. Pixel area shrinks with latitude: weight by `cos(lat)` for area shares."
        + "".join(f" Exception: `{e.id}` starts at latitude {e.cog['grid']['transform'][5]:.2f} "
                  f"and has {e.cog['grid']['shape'][0]:,} rows (to "
                  f"{e.cog['grid']['transform'][5] + e.cog['grid']['transform'][4] * e.cog['grid']['shape'][0]:.2f}), "
                  "so align it by coordinates, not by row." for l in layers_ for e in l.epochs
                  if e.cog["grid"]["shape"][0] != layers_[0].epochs[0].cog["grid"]["shape"][0]),
        "- The 2022 map uses newer inputs than the change series. The record: \"do not "
        "calculate change with 1990-2020 datasets\". Change means 1990 to 2020.",
        "",
        "## Reading from Zenodo",
        "",
        "- `assets.data.href` is `https://zenodo.org/api/records/<record>/files/<name>/content`, "
        "which answers range requests with CORS"
        + "".join(f"; for `{e.id}` it is `{e.data_href}`, a COG copy hosted here because "
                  "Zenodo's file is not a COG" for l in layers_ for e in l.epochs if e.hosted)
        + ". Set `GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR` and "
        "`CPL_VSIL_CURL_ALLOWED_EXTENSIONS=/content,.tif` (both URL forms) or GDAL probes for "
        "sidecar files.",
        "- Zenodo returns `X-RateLimit-Limit` and `Retry-After` headers and throttles heavy "
        "readers. Read windows, use one connection, and back off on HTTP 429.",
        "- For a picture at continental scale use the item's `overview` asset (Source "
        "Cooperative, Web Mercator, about 2.4 km).",
        "",
        "## Recipes",
        "",
        "Every epoch of every collection, from the nine item indexes (DuckDB; plain "
        "HTTPS cannot be globbed, so the URLs are listed):",
        "",
        "```sql",
        "SELECT collection, count(*) AS epochs, min(\"ghm:epoch\") AS first,\n"
        "       max(\"ghm:epoch\") AS last\n"
        "FROM read_parquet([\n"
        + ",\n".join(f"  '{items_url(l)}'" for l in layers_) + "\n])\n"
        "GROUP BY collection ORDER BY collection;",
        "```",
        "",
        "Join two threat classes for one place (built-up and agriculture, 2020) by reading "
        "the same window of both COGs; the grids are identical, so pixels align.",
        "",
        "```python",
        '''import duckdb
import numpy as np
import rasterio
from rasterio.windows import from_bounds

ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS="/content,.tif")
base = "''' + PUBLIC + '''"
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
print(bu.shape == ag.shape, round(float(np.nanmean(bu)), 3), round(float(np.nanmean(ag)), 3))''',
        "```",
        "",
        "## Provenance",
        "",
        f"Mirrored from Zenodo records {up['change']['record']} and {up['static']['record']} "
        "(newest versions at the last sync; `ghm:zenodo_records` on the root). Facts in the "
        f"collection docs quote the [paper]({PAPER}) or were measured by the repository's "
        "tools.",
    ])


# ---------------------------------------------------------------- build

def write_items_parquet(items: list[tuple[dict, str]], out: Path) -> None:
    import rustac
    absolute = []
    for item, rel_dir in items:
        item = json.loads(json.dumps(item))
        base = f"{PUBLIC}/{rel_dir}/"
        for obj in [*item["assets"].values(), *item["links"]]:
            obj["href"] = urljoin(base, obj["href"])
        absolute.append(item)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "items.parquet"
        rustac.write_sync(str(path), absolute)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out)


def link_data(layers_: list[Layer], data: Path, partial: bool = False) -> None:
    """Hard-link each item's overview from ``data``, and each hosted COG copy
    from work/hosted, into the tree. ``partial`` (the sync, on a runner
    holding only what it rebuilt) links what is there and leaves the rest to
    publish.py's check against the bucket."""
    for l in layers_:
        for e in l.epochs:
            pairs = []
            if e.ov:
                pairs.append((data / e.ov["name"], CATALOG / e.dir / "overview.tif",
                              "tools/make_overview.py"))
            if e.hosted:
                pairs.append((ROOT / "work" / "hosted" / e.hosted["name"],
                              CATALOG / e.dir / "data.tif", "tools/fetch_cogs.py"))
            for src, dst, tool in pairs:
                if not src.exists():
                    if partial:
                        continue
                    raise SystemExit(f"{src} is missing: run {tool}")
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    if os.path.samefile(src, dst):
                        continue
                    dst.unlink()
                os.link(src, dst)


def prune(layers_: list[Layer]) -> None:
    """Remove the generated item directories and styles that no state backs
    (an epoch a new Zenodo version dropped), and the directory of a known
    collection with no state left. Only paths this generator writes: an item
    directory is ``<collection>/<id>/`` holding ``<id>.json``; a collection
    directory is one of tools/layers.py's ids. ``_assets`` and anything
    unknown stay."""
    built = {l.id for l in layers_}
    for cid in sorted({v[0] for v in layers.LAYERS.values()} - built):
        if (CATALOG / cid).is_dir():
            print(f"removing catalog/{cid}: no state backs the collection")
            shutil.rmtree(CATALOG / cid)
    for l in layers_:
        cdir = CATALOG / l.id
        if not cdir.is_dir():
            continue
        keep = {e.id for e in l.epochs}
        for d in sorted(cdir.iterdir()):
            if d.is_dir() and (d / f"{d.name}.json").exists() and d.name not in keep:
                print(f"removing {d.relative_to(ROOT)}: no state backs it")
                shutil.rmtree(d)
        styles = {f"{e.year}.json" for e in (l.newest, l.oldest)}
        for f in sorted((cdir / "styles").glob("*.json")):
            if f.name not in styles:
                print(f"removing {f.relative_to(ROOT)}: not a current style")
                f.unlink()


def build(data: Path | None, partial: bool = False) -> list[Layer]:
    up = json.loads((STATE / "upstream.json").read_text())
    layers_ = load(up)
    prune(layers_)
    if data:
        link_data(layers_, data, partial)
    for l in layers_:
        cdir = CATALOG / l.id
        for e in (l.newest, l.oldest):
            dump(cdir / "styles" / f"{e.year}.json", style_for(l, e))
        items = []
        for e in l.epochs:
            item = item_for(e, l)
            dump(CATALOG / e.dir / f"{e.id}.json", item)
            items.append((item, e.dir))
        write_items_parquet(items, cdir / "items.parquet")
        coll = collection_for(l, up)
        coll["assets"]["items"].update(file_meta(cdir / "items.parquet"))
        dump(cdir / "collection.json", coll)
        write_text(cdir / "README.md", collection_readme(l, up))
        write_text(cdir / "AGENTS.md", collection_agents(l))
    dump(CATALOG / "catalog.json", root_catalog(layers_, up))
    write_text(CATALOG / "README.md", root_readme(layers_, up))
    write_text(CATALOG / "AGENTS.md", root_agents(layers_, up))
    return layers_


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", type=Path, default=None,
                    help="tools/make_overview.py's output directory; its overviews are "
                         "hard-linked into the tree for publishing")
    args = ap.parse_args()
    ls = build(args.data)
    print(f"built {len(ls)} collections, {sum(len(l.epochs) for l in ls)} items")
    return 0


if __name__ == "__main__":
    sys.exit(main())
