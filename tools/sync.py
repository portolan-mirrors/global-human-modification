"""Pick up a new version of either Zenodo record, and only what it changed.

The change signal is two API requests: the newest version of each concept
record (tools/zenodo.py ``probe``), compared with ``state/upstream.json``.

* Same record ids and the same files: nothing to do (exit 0, changed=false).
* Same files under a record whose metadata changed (``updated``), or a new
  version whose files all keep their md5: the state is rewritten and the tree
  rebuilt; no COG is read.
* A file that is new or whose md5 changed is **due**: tools/fetch_cogs.py reads
  its header and one overview level by range, tools/make_overview.py renders
  its overview, and the newest epoch of a collection gets a new thumbnail.
* A file the new version dropped: its state is removed, so its item goes.
* A file name tools/layers.py cannot place stops the run (exit 1) for a
  person to decide.

Then the tree is rebuilt. The workflow gates, publishes and commits.

    python tools/sync.py --dry-run     # what is due, and why
    python tools/sync.py               # fetch what is due, rebuild
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layers  # noqa: E402
import zenodo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
UPSTREAM = STATE / "upstream.json"
SUMMARY = ROOT / "work" / "sync" / "summary.json"


def files_of(up: dict) -> dict[str, tuple[str, dict]]:
    return {f["key"]: (s, f) for s, rec in up.items() for f in rec["files"]}


def plan(probe: dict, state: dict) -> dict:
    new, old = files_of(probe), files_of(state)
    tifs = [k for k in new if k.endswith(".tif")]
    for k in tifs:
        layers.parse(k)  # raises SystemExit on a name the catalog cannot place
    due = sorted(k for k in tifs if k not in old or old[k][1]["md5"] != new[k][1]["md5"])
    dropped = sorted(k for k in old if k not in new and k.endswith(".tif"))
    records = {s: (state.get(s, {}).get("record"), probe[s]["record"]) for s in probe}
    metadata = [s for s in probe if probe[s] != state.get(s)]
    return {
        "due": due,
        "dropped": dropped,
        "records": {s: {"from": a, "to": b} for s, (a, b) in records.items() if a != b},
        "changed_series": metadata,
        "changed": bool(metadata),
    }


def set_output(**values) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a") as out:
        for k, v in values.items():
            out.write(f"{k}={v}\n")


def write_summary(summary: dict) -> None:
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, indent=1) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print what is due and stop")
    args = ap.parse_args()

    probe = zenodo.probe()
    state = json.loads(UPSTREAM.read_text())
    summary = plan(probe, state)
    print(f"records changed: {summary['records'] or 'none'}; series with any change: "
          f"{summary['changed_series'] or 'none'}")
    print(f"due: {summary['due'] or 'nothing'}; dropped: {summary['dropped'] or 'nothing'}")
    write_summary(summary)
    set_output(changed=str(summary["changed"]).lower(), due=str(len(summary["due"])))
    if args.dry_run or not summary["changed"]:
        return 0

    UPSTREAM.write_text(json.dumps(probe, indent=1) + "\n")
    for key in summary["dropped"]:
        (STATE / "cogs" / f"{Path(key).stem}.json").unlink(missing_ok=True)
        item = layers.parse(key)["item"]
        (STATE / "overviews" / f"{item}.json").unlink(missing_ok=True)

    import build_catalog
    import fetch_cogs
    import make_overview
    import make_thumbnail
    sys.argv = ["fetch_cogs.py"]
    fetch_cogs.main()                       # due files fetched; others retargeted
    sys.argv = ["make_overview.py"]
    make_overview.main()                    # renders only what changed
    newest = make_thumbnail.newest_overviews()
    due_items = {layers.parse(k)["item"] for k in summary["due"]}
    for coll, path in sorted(newest.items()):
        if any(layers.parse(k)["collection"] == coll for k in summary["due"]) \
                and path.exists() and path.stem in due_items:
            make_thumbnail.render(path, ROOT / "catalog" / coll / "thumbnail.png")
    # Link the overviews this run rendered; the others are already in the bucket.
    build_catalog.build(ROOT / "work" / "overviews", partial=True)
    summary["rebuilt"] = sorted(due_items)
    write_summary(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
