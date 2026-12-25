#!/usr/bin/env python3
"""The generated tree is complete and agrees with the states.

* Every collection that has items has an ``items.parquet`` (stac-geoparquet,
  with ``stac_version``, ``assets``, ``bbox`` and ``geometry``) registered as
  a ``collection-mirror`` asset, one row per item, every href absolute. A
  single-file collection (a collection-level data asset and no items, per
  PORTO-CORE-017 and rashid PTL-COL-001) is exempt.
* Per collection, the ids of the COG states, the item files, the
  collection's item links and the parquet rows are the same set, with no
  duplicates.
* Each item's data asset is the Zenodo file of its state (the content URL of
  its record and key, Zenodo's md5 as file:checksum, its size) or, where that
  file fails GDAL's COG check, the hosted COG copy with its sha256, and a via
  link to Zenodo's file. Either way it is a COG, rendered and visual.
* Rebuilding the tree from the states changes no tracked file (the generator,
  not a hand edit, wrote it).

Run after tools/build_catalog.py.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STATE = ROOT / "state"
REQUIRED = {"id", "stac_version", "assets", "bbox", "geometry", "collection"}

failures = []
root = json.loads((CATALOG / "catalog.json").read_text())
children = [link["href"] for link in root["links"] if link["rel"] == "child"]
if not children:
    failures.append("the root catalog has no child collection")
sys.path.insert(0, str(ROOT / "tools"))
import layers  # noqa: E402

all_states: dict[str, dict[str, dict]] = {}
for p in sorted((STATE / "cogs").glob("*.json")):
    st = json.loads(p.read_text())
    meta = layers.parse(st["key"])
    all_states.setdefault(meta["collection"], {})[meta["item"]] = st
for href in children:
    cpath = (CATALOG / href).resolve()
    cdir = cpath.parent
    coll = json.loads(cpath.read_text())
    cid = coll["id"]
    states = all_states.get(cid, {})
    item_files = sorted(p for p in cdir.rglob("*.json")
                        if p.stem == p.parent.name and p.parent != cdir)
    has_data_asset = any("data" in a.get("roles", []) for a in coll.get("assets", {}).values())
    if not item_files and has_data_asset:
        print(f"ok  {cid}: single-file collection, no items.parquet needed")
        continue
    parquet = cdir / "items.parquet"
    if not parquet.exists():
        failures.append(f"{cid}: items.parquet is missing")
        continue
    if coll["assets"].get("items", {}).get("roles") != ["collection-mirror"]:
        failures.append(f"{cid}: no collection-mirror asset for items.parquet")
    table = pq.read_table(parquet)
    missing = REQUIRED - set(table.column_names)
    if missing:
        failures.append(f"{cid}: items.parquet lacks {sorted(missing)}")
    linked = []
    for sub in [cpath, *cdir.rglob("catalog.json")]:
        for link in json.loads(sub.read_text())["links"]:
            if link["rel"] == "item":
                linked.append((sub.parent / link["href"]).resolve().stem)
    rows = table.column("id").to_pylist()
    sets = {"states": list(states), "item files": [p.stem for p in item_files],
            "item links": linked, "parquet rows": rows}
    for name, ids in sets.items():
        if len(ids) != len(set(ids)):
            failures.append(f"{cid}: duplicate ids among the {name}")
        if set(ids) != set(states):
            failures.append(f"{cid}: the {name} differ from the states: "
                            f"missing {sorted(set(states) - set(ids))}, "
                            f"unexpected {sorted(set(ids) - set(states))}")
    for path in item_files:
        item = json.loads(path.read_text())
        state = states.get(item["id"])
        if state is None:
            continue
        data = item["assets"]["data"]
        url = f"https://zenodo.org/api/records/{state['record']}/files/{state['key']}/content"
        hosted = state.get("hosted")
        if hosted:
            # Zenodo's file is not a COG: the data asset is the checked copy.
            if data.get("href") != "./data.tif" \
                    or data.get("file:checksum") != "1220" + hosted["sha256"] \
                    or data.get("file:size") != hosted["size"]:
                failures.append(f"{item['id']}: data is not the hosted COG copy of the state")
            if not any(lk["rel"] == "via" and lk["href"] == url for lk in item["links"]):
                failures.append(f"{item['id']}: no via link to Zenodo's own file")
        else:
            if not state["cog"]["valid"]:
                failures.append(f"{item['id']}: Zenodo's file fails the COG check, no copy")
            if data.get("href") != url:
                failures.append(f"{item['id']}: data href is not {url}")
            if data.get("file:checksum") != "d50110" + state["md5"]:
                failures.append(f"{item['id']}: data checksum is not Zenodo's md5")
            if data.get("file:size") != state["size"]:
                failures.append(f"{item['id']}: data size is not Zenodo's")
        if "profile=cloud-optimized" not in data.get("type", "") \
                or "renders" not in item["properties"] or "visual" not in data["roles"]:
            failures.append(f"{item['id']}: the data asset is not typed, rendered and drawn "
                            "as a COG")
    for col in ("assets", "links"):
        for value in table.column(col).to_pylist():
            hrefs = [a["href"] for a in (value.values() if col == "assets" else value) if a]
            if any("://" not in h for h in hrefs):
                failures.append(f"{cid}: items.parquet holds a relative {col} href")
                break
    print(f"ok  {cid}: {len(rows)} items")

# The tree is the generator's output: a rebuild from state/ changes no byte of
# any JSON or Markdown file under catalog/.
def snapshot() -> dict:
    return {p: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(CATALOG.rglob("*")) if p.suffix in (".json", ".md")}


before = snapshot()
proc = subprocess.run([sys.executable, str(ROOT / "tools" / "build_catalog.py")], cwd=ROOT,
                      capture_output=True, text=True)
if proc.returncode != 0:
    failures.append(f"build_catalog.py failed: {proc.stderr.strip()[-300:]}")
after = snapshot()
changed = sorted(str(p.relative_to(ROOT)) for p in set(before) | set(after)
                 if before.get(p) != after.get(p))
if changed:
    failures.append("rebuilding from state/ changed: " + ", ".join(changed[:10]))

if failures:
    print("\n".join(f"FAIL {f}" for f in failures))
    sys.exit(1)
print("generated tree complete")
