"""What each upstream file name means, from the Zenodo record descriptions.

Names look like ``HMv20240801_<year><series>_<code>[_300].tif``. In the
records' words: "c" signifies data consistent for the change datasets for
1990-2020; "s" signifies "static" data (do not calculate change with the
1990-2020 datasets); the code is "an intermediate aggregation of threats ...
for each IUCN taxonomy class". Values are floating-point numbers from 0.0 (no
modification) to 1.0 (fully modified).
"""
from __future__ import annotations

import re

NAME_RE = re.compile(r"^HMv(?P<version>\d{8})_(?P<year>\d{4})(?P<series>[cs])_(?P<code>[A-Z]{2})"
                     r"(?:_(?P<res>\d+))?\.tif$")

# Collection id, title and the record's own gloss (as a noun) for each code, in the order
# the records list them (AA first). "HI=human accessibility (HA and HI are
# interchangeable)" is the records' wording.
LAYERS = {
    "AA": ("overall", "Overall human modification (all threats combined)",
           "all threats combined"),
    "AG": ("agriculture", "Agriculture", "agriculture"),   # the records: "agricultural"
    "BU": ("built-up", "Residential, commercial and recreation areas",
           "residential, commercial and recreation areas"),
    "EX": ("energy-mining", "Energy production and mining", "energy production and mining"),
    "FR": ("biological-resource-use", "Biological resource use", "biological resource use"),
    "HI": ("human-accessibility", "Human accessibility", "human accessibility"),
    "NS": ("natural-systems-modification", "Natural systems modification",
           "natural systems modification"),
    "PO": ("pollution", "Pollution", "pollution"),
    "TI": ("transportation", "Transportation and service corridors",
           "transportation and service corridors"),
}
SERIES = {"c": "change", "s": "static"}


def parse(key: str) -> dict:
    m = NAME_RE.match(key)
    if not m or m["code"] not in LAYERS:
        raise SystemExit(f"unexpected upstream file name {key!r}")
    coll, title, gloss = LAYERS[m["code"]]
    return {"key": key, "version": m["version"], "year": int(m["year"]),
            "series": SERIES[m["series"]], "code": m["code"], "collection": coll,
            "title": title, "gloss": gloss, "res": int(m["res"]) if m["res"] else 300,
            "item": f"{coll}-{m['year']}"}
