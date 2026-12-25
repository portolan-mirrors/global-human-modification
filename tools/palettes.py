"""Colour ramps: one per collection, shared by the item renders, the overview
COGs, the thumbnails and the styles, so every picture of a layer agrees.

portolan-browser draws a float COG through the render extension, and knows
only a few named ramps (``viridis``, ``magma``, ``ylgn``, ``rdylgn``,
``ftw_density`` in src/utils/renders.js). The render extension's v2.0.0
schema allows ``colormap`` only as an object (a value -> colour table), so a
linear stop list for a continuous 0..1 value cannot be given there. Each
collection therefore uses one of the browser's ramps, with ``rescale``.
A ramp is reversed by a descending rescale (``[[vmax, 0]]``): portolan-
browser maps v to (v - min) / (max - min) without clipping first, which runs
from 1 at 0 to 0 at vmax. rio-tiler (titiler) clips to [min, max] before
rescaling, which a descending range collapses to one value; and it masks
NaN only when the render's nodata is NaN, while the threat classes' default
render gives 0 (to make unmodified land transparent in the browser) and the
overall index's gives none. So every collection also carries a second
render, ``rio-tiler``: ascending range,
nodata "nan", and the colormap name rio-tiler knows (``viridis``, ``ylgn``,
or ``magma_r`` and ``viridis_r`` for a reversed ramp). The default render is the browser's.

* the overall index: ``viridis``, dark purple (unmodified) to yellow (fully
  modified); it covers all mapped land, so 0 keeps its colour;
* the threat classes draw 0 transparent (the threat does not reach the
  pixel, so the basemap shows; the render says so with ``nodata: 0``) and
  run from a light colour for a trace of modification to a dark one for
  full: ``ylgn`` for agriculture and biological resource use, ``magma``
  reversed (pale yellow, through pink and purple, to black) for built-up,
  energy and mining, and pollution, ``viridis`` reversed (yellow, through
  green and blue, to dark purple) for human accessibility, natural systems
  modification and transportation.

The overviews and thumbnails are coloured with exactly the browser's stops
(``STOPS``, copied from renders.js), so a collection page and an item page
show the same colours. A MapLibre style's full-resolution layer is coloured by
maplibre-cog-protocol, which has none of these ramps; ``cog_hash`` names its
closest scheme (BrewerYlGn9 for ylgn; CartoSunsetDark for reversed magma;
CartoBluYl for viridis, reversed for the overall index; neither Carto scheme
has the darkest end of its viridis or magma).

``vmax``: 1.0 for the overall index. For a threat class, measured from its
modified pixels (tools/make_overview.py ``display_max``): most threat values
are small, and a 0..1 ramp would paint them all one colour. Values above vmax
take the end colour.
"""
from __future__ import annotations

STOPS = {
    "viridis": [[0.0, [68, 1, 84]], [0.25, [59, 82, 139]], [0.5, [33, 145, 140]],
                [0.75, [94, 201, 98]], [1.0, [253, 231, 37]]],
    "magma": [[0.0, [0, 0, 4]], [0.25, [81, 18, 124]], [0.5, [183, 55, 121]],
              [0.75, [252, 137, 97]], [1.0, [252, 253, 191]]],
    "ylgn": [[0.0, [255, 255, 229]], [0.5, [120, 198, 121]], [1.0, [0, 104, 55]]],
}
# (ramp, reversed) -> (maplibre-cog-protocol scheme, its reverse flag)
COG_SCHEMES = {("viridis", False): ("CartoBluYl", True),
               ("viridis", True): ("CartoBluYl", False),
               ("magma", True): ("CartoSunsetDark", False),
               ("ylgn", False): ("BrewerYlGn9", False)}
DESCRIBE = {
    ("viridis", False): "viridis (dark purple for unmodified land, through blue and green, "
                        "to yellow)",
    ("viridis", True): "reversed viridis (yellow for a trace, through green and blue, to "
                       "dark purple)",
    ("magma", True): "reversed magma (pale yellow for a trace, through orange, pink and "
                     "purple, to black)",
    ("ylgn", False): "YlGn (pale yellow for a trace to dark green)",
}

PALETTES: dict[str, dict] = {
    "overall": {"ramp": "viridis", "vmax": 1.0},
    "agriculture": {"ramp": "ylgn"},
    "biological-resource-use": {"ramp": "ylgn"},
    "built-up": {"ramp": "magma", "reverse": True},
    "energy-mining": {"ramp": "magma", "reverse": True},
    "pollution": {"ramp": "magma", "reverse": True},
    "human-accessibility": {"ramp": "viridis", "reverse": True},
    "natural-systems-modification": {"ramp": "viridis", "reverse": True},
    "transportation": {"ramp": "viridis", "reverse": True},
}


def ramp_name(collection: str) -> str:
    return PALETTES[collection]["ramp"]


def reversed_(collection: str) -> bool:
    return PALETTES[collection].get("reverse", False)


def zero_transparent(collection: str) -> bool:
    return collection != "overall"


def signature(collection: str) -> dict:
    """What an overview's colours depend on, besides vmax: a change re-renders."""
    return {"ramp": ramp_name(collection), "reverse": reversed_(collection),
            "zero_transparent": zero_transparent(collection)}


def label(collection: str) -> str:
    """Short ramp name for titles: ``magma`` or ``magma, reversed``."""
    return ramp_name(collection) + (", reversed" if reversed_(collection) else "")


def describe(collection: str) -> str:
    return DESCRIBE[(ramp_name(collection), reversed_(collection))]


def rescale(collection: str, vmax: float) -> list[list[float]]:
    return [[vmax, 0]] if reversed_(collection) else [[0, vmax]]


def lut(collection: str):
    """A 256-entry RGB table over 0..vmax, built the way portolan-browser
    builds its lookup table from the named ramp's stops (reversed when the
    rescale descends)."""
    import numpy as np
    st = STOPS[ramp_name(collection)]
    ts = np.linspace(0, 1, 256)
    xs = [s[0] for s in st]
    cols = np.array([s[1] for s in st], float)
    out = np.stack([np.interp(ts, xs, cols[:, i]) for i in range(3)], axis=1)
    out = np.round(out).astype(np.uint8)
    return out[::-1].copy() if reversed_(collection) else out


def cog_hash(collection: str, vmax: float) -> str:
    """maplibre-cog-protocol's colour fragment closest to this ramp."""
    scheme, reverse = COG_SCHEMES[(ramp_name(collection), reversed_(collection))]
    return f"#color:{scheme},0,{vmax:g},c{'-' if reverse else ''}"
