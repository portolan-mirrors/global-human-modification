"""Colour ramps: one per collection, shared by the item renders, the overview
COGs, the thumbnails and the styles, so every picture of a layer agrees.

portolan-browser draws a float COG through the render extension, and knows
only a few named ramps (``viridis``, ``magma``, ``ylgn``, ``rdylgn``,
``ftw_density`` in src/utils/renders.js). The render extension's v2.0.0
schema allows ``colormap`` only as an object (a value -> colour table), so a
linear stop list for a continuous 0..1 value cannot be given there. Each
collection therefore uses one of the browser's ramps, with ``rescale`` 0..vmax:

* ``viridis`` for the overall index;
* ``magma`` for the built and industrial classes;
* ``ylgn`` for the land-use classes.

The overviews and thumbnails are coloured with exactly the browser's stops
(``STOPS``, copied from renders.js), so a collection page and an item page
show the same colours. A MapLibre style's full-resolution layer is coloured by
maplibre-cog-protocol, which has none of these ramps; ``COG_SCHEMES`` names
its closest scheme (BrewerYlGn9 matches ylgn; CartoBluYl reversed is close to
viridis and CartoSunsetDark reversed to magma, without their darkest ends).

``vmax``: 1.0 for the overall index. For a threat class, measured from its
modified pixels (tools/make_overview.py ``display_max``): most threat values
are small, and a 0..1 ramp would paint them all one colour. Values above vmax
take the top colour.
"""
from __future__ import annotations

STOPS = {
    "viridis": [[0.0, [68, 1, 84]], [0.25, [59, 82, 139]], [0.5, [33, 145, 140]],
                [0.75, [94, 201, 98]], [1.0, [253, 231, 37]]],
    "magma": [[0.0, [0, 0, 4]], [0.25, [81, 18, 124]], [0.5, [183, 55, 121]],
              [0.75, [252, 137, 97]], [1.0, [252, 253, 191]]],
    "ylgn": [[0.0, [255, 255, 229]], [0.5, [120, 198, 121]], [1.0, [0, 104, 55]]],
}
COG_SCHEMES = {"viridis": ("CartoBluYl", True), "magma": ("CartoSunsetDark", True),
               "ylgn": ("BrewerYlGn9", False)}
DESCRIBE = {
    "viridis": "viridis (dark purple for unmodified land, through blue and green, to yellow)",
    "magma": "magma (black for unmodified land, through purple and pink, to pale yellow)",
    "ylgn": "YlGn (pale yellow for unmodified land to dark green)",
}

PALETTES: dict[str, dict] = {
    "overall": {"ramp": "viridis", "vmax": 1.0},
    "agriculture": {"ramp": "ylgn"},
    "built-up": {"ramp": "magma"},
    "energy-mining": {"ramp": "magma"},
    "biological-resource-use": {"ramp": "ylgn"},
    "human-accessibility": {"ramp": "ylgn"},
    "natural-systems-modification": {"ramp": "ylgn"},
    "pollution": {"ramp": "magma"},
    "transportation": {"ramp": "magma"},
}


def ramp_name(collection: str) -> str:
    return PALETTES[collection]["ramp"]


def describe(collection: str) -> str:
    return DESCRIBE[ramp_name(collection)]


def lut(collection: str):
    """A 256-entry RGB table over 0..vmax, built the way portolan-browser
    builds its lookup table from the named ramp's stops."""
    import numpy as np
    st = STOPS[ramp_name(collection)]
    ts = np.linspace(0, 1, 256)
    xs = [s[0] for s in st]
    cols = np.array([s[1] for s in st], float)
    out = np.stack([np.interp(ts, xs, cols[:, i]) for i in range(3)], axis=1)
    return np.round(out).astype(np.uint8)


def cog_hash(collection: str, vmax: float) -> str:
    """maplibre-cog-protocol's colour fragment closest to this ramp."""
    scheme, reverse = COG_SCHEMES[ramp_name(collection)]
    return f"#color:{scheme},0,{vmax:g},c{'-' if reverse else ''}"
