#!/usr/bin/env python3
"""The sync's change detection, offline.

* plan(): identical records are no change; a metadata-only edit is a change
  with nothing due; a new version that keeps every md5 is a change with
  nothing due; a new or re-made file is due; a dropped file is listed; a file
  name the catalog cannot place stops the plan.
* fetch_cogs retargets a state whose bytes moved to a new record version,
  without a request.
"""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import sync  # noqa: E402

failures = []


def check(name, got, want):
    if got != want:
        failures.append(f"{name}: got {got!r}, want {want!r}")
    else:
        print(f"ok  {name}")


def rec(record, files, updated="2025-08-19T00:00:00+00:00"):
    return {"record": record, "concept": "1", "doi": f"10.5281/zenodo.{record}",
            "title": "t", "license": "cc-by-4.0", "publication_date": "2025-04-10",
            "updated": updated,
            "files": [{"key": k, "size": 1, "md5": m} for k, m in files]}


AA = "HMv20240801_2020c_AA.tif"
PO = "HMv20240801_2015c_PO.tif"
ST = "HMv20240801_2022s_AA_300.tif"
state = {"change": rec("100", [(AA, "a"), (PO, "b")]), "static": rec("200", [(ST, "c")])}

p = sync.plan(copy.deepcopy(state), state)
check("no change", (p["changed"], p["due"], p["dropped"]), (False, [], []))

probe = copy.deepcopy(state)
probe["static"]["updated"] = "2026-01-01T00:00:00+00:00"
p = sync.plan(probe, state)
check("metadata edit", (p["changed"], p["due"], p["changed_series"]), (True, [], ["static"]))

probe = copy.deepcopy(state)
probe["change"] = rec("300", [(AA, "a"), (PO, "b")])
p = sync.plan(probe, state)
check("new version, same bytes", (p["changed"], p["due"], p["records"]),
      (True, [], {"change": {"from": "100", "to": "300"}}))

probe = copy.deepcopy(state)
probe["change"] = rec("300", [(AA, "a2"), ("HMv20240801_2025c_AA.tif", "n")])
p = sync.plan(probe, state)
check("new and re-made files", (p["due"], p["dropped"]),
      (["HMv20240801_2020c_AA.tif", "HMv20240801_2025c_AA.tif"], [PO]))

probe = copy.deepcopy(state)
probe["change"]["files"].append({"key": "HMv20240801_2020c_ZZ.tif", "size": 1, "md5": "z"})
try:
    sync.plan(probe, state)
    failures.append("an unknown threat code should stop the plan")
except SystemExit:
    print("ok  unknown file name stops the plan")

# Retargeting: same md5 in a new record id rewrites the state, no request.
import fetch_cogs  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    cogs = tmp / "cogs"
    cogs.mkdir()
    (cogs / "HMv20240801_2020c_AA.json").write_text(json.dumps(
        {"key": AA, "record": "100", "md5": "a", "size": 1}))
    up = tmp / "upstream.json"
    up.write_text(json.dumps({"change": rec("300", [(AA, "a")])}))
    fetch_cogs.STATE = cogs
    real_get_range = fetch_cogs.zenodo.get_range
    fetch_cogs.zenodo.get_range = lambda *a, **k: failures.append("retarget made a request")
    sys.argv = ["fetch_cogs.py", "--upstream", str(up)]
    fetch_cogs.main()
    check("retarget", json.loads((cogs / "HMv20240801_2020c_AA.json").read_text())["record"],
          "300")
    fetch_cogs.zenodo.get_range = real_get_range

# Zenodo client: a body that breaks once is re-read; Retry-After is never cut.
import http.client  # noqa: E402

import zenodo  # noqa: E402


class FakeResp:
    def __init__(self, body, fail):
        self.status, self.body, self.fail = 206, body, fail
        self.headers = {"Content-Range": f"bytes 0-{len(body) - 1}/99"}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        if self.fail:
            raise self.fail
        return self.body


import errno  # noqa: E402
import ssl  # noqa: E402

real_request, real_sleep = zenodo.request, zenodo.time.sleep
zenodo.time.sleep = lambda s: None
for broken in (http.client.IncompleteRead(b"x"), ssl.SSLError("bad record mac"),
               OSError(errno.EHOSTUNREACH, "unreachable")):
    calls = []
    zenodo.request = lambda url, headers=None, timeout=0, b=broken: (
        calls.append(1) or FakeResp(b"abcd", fail=b if len(calls) == 1 else None))
    check(f"range retried after {type(broken).__name__}",
          (zenodo.get_range("u", 0, 3), len(calls)), (b"abcd", 2))
zenodo.request, zenodo.time.sleep = real_request, real_sleep
check("short Retry-After is waited out", zenodo.backoff("30", 1), 30.0)
try:
    zenodo.backoff(str(zenodo.MAX_WAIT + 1), 1)
    failures.append("a Retry-After above MAX_WAIT should stop the run")
except SystemExit:
    print("ok  long Retry-After stops instead of retrying early")

if failures:
    print("\n".join(f"FAIL {f}" for f in failures))
    sys.exit(1)
print("sync detection holds")
