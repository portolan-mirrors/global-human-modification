"""Polite access to the two Zenodo records this mirror catalogs.

Zenodo throttles heavy readers (the API answers ``X-RateLimit-*`` and
``Retry-After``) and other mirrors read it from the same machine, so every
request here goes through one throttle: one request at a time, at least
``MIN_INTERVAL`` seconds apart, and a 429 or 5xx waits for ``Retry-After``
(or backs off) before it retries. Never add a thread pool.

    python tools/zenodo.py      # print each record's version, date and files
"""
from __future__ import annotations

import http.client
import json
import sys
import time
import urllib.error
import urllib.request

API = "https://zenodo.org/api/records"
# The two concept records (every version of a record shares its concept id).
# 14449494 is the 1990-2020 change series; 14502572 is the 2022 map.
RECORDS = {
    "change": {"concept": "14449494", "record": "16907328"},
    "static": {"concept": "14502572", "record": "14502573"},
}
USER_AGENT = ("portolan-mirrors-global-human-modification/1.0 "
              "(+https://github.com/portolan-mirrors/global-human-modification)")
MIN_INTERVAL = 1.1
ATTEMPTS = 6
_last = 0.0


def _wait() -> None:
    global _last
    gap = time.monotonic() - _last
    if gap < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - gap)
    _last = time.monotonic()


MAX_WAIT = 900   # seconds: a longer Retry-After ends the run instead


def backoff(retry_after: str | None, attempt: int) -> float:
    """How long to wait before the next try. Never shorter than Retry-After
    asks; a wait longer than MAX_WAIT stops the run (the next scheduled run
    tries again) rather than retrying early."""
    if retry_after and retry_after.strip().isdigit():
        delay = float(retry_after)
        if delay > MAX_WAIT:
            raise SystemExit(f"Zenodo asks to wait {delay:.0f} s (Retry-After); stopping")
        return delay
    return 10 * 2 ** attempt


def request(url: str, headers: dict | None = None, timeout: float = 120):
    """urlopen through the throttle, honouring Retry-After on 429 and 5xx."""
    hdrs = {"User-Agent": USER_AGENT, **(headers or {})}
    for attempt in range(1, ATTEMPTS + 1):
        _wait()
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=hdrs),
                                          timeout=timeout)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and exc.code < 500 or attempt == ATTEMPTS:
                raise
            time.sleep(backoff(exc.headers.get("Retry-After"), attempt))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * 2 ** attempt)
    raise AssertionError("unreachable")


def get_json(url: str) -> dict:
    with request(url, headers={"Accept": "application/json"}) as resp:
        return json.load(resp)


def get_range(url: str, start: int, end: int) -> bytes:
    """Bytes start..end inclusive. Refuses an answer that is not that range;
    a transport error or a short body retries the same range, through the
    same throttle and backoff."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with request(url, headers={"Range": f"bytes={start}-{end}"},
                         timeout=1800) as resp:
                if resp.status != 206:
                    raise SystemExit(f"{url}: asked for a range, got HTTP {resp.status}")
                want = f"bytes {start}-{end}/"
                got = resp.headers.get("Content-Range", "")
                if not got.startswith(want):
                    raise SystemExit(f"{url}: Content-Range {got!r}, expected {want}...")
                data = resp.read()
            if len(data) == end - start + 1:
                return data
            problem = f"short read ({len(data)} of {end - start + 1} bytes)"
        except (http.client.IncompleteRead, urllib.error.URLError, TimeoutError,
                ConnectionError, OSError) as exc:
            if isinstance(exc, urllib.error.HTTPError):
                raise
            problem = f"{type(exc).__name__}: {exc}"
        if attempt == ATTEMPTS:
            raise SystemExit(f"{url}: {problem}, after {ATTEMPTS} tries")
        print(f"{url}: {problem}; retrying", file=sys.stderr)
        time.sleep(10 * 2 ** attempt)
    raise AssertionError("unreachable")


def content_url(record: str, key: str) -> str:
    return f"{API}/{record}/files/{key}/content"


def latest(concept: str) -> dict:
    """The newest published version of a concept record (one request)."""
    hits = get_json(f"{API}?q=conceptrecid:{concept}&all_versions=false&size=5")["hits"]["hits"]
    if len(hits) != 1:
        raise SystemExit(f"concept {concept}: expected one latest version, got {len(hits)}")
    return hits[0]


def describe(rec: dict) -> dict:
    """The facts the mirror keeps about a record version."""
    files = []
    for f in rec["files"]:
        algo, _, digest = f["checksum"].partition(":")
        if algo != "md5":
            raise SystemExit(f"{rec['id']}/{f['key']}: checksum {f['checksum']!r} is not md5")
        files.append({"key": f["key"], "size": f["size"], "md5": digest})
    return {
        "record": str(rec["id"]),
        "concept": str(rec["conceptrecid"]),
        "doi": rec["doi"],
        "title": rec["metadata"]["title"],
        "license": rec["metadata"]["license"]["id"],
        "publication_date": rec["metadata"]["publication_date"],
        "updated": rec["updated"],
        "files": sorted(files, key=lambda f: f["key"]),
    }


def probe() -> dict[str, dict]:
    """Each series' latest version, described. Two requests."""
    return {series: describe(latest(ids["concept"])) for series, ids in RECORDS.items()}


def main() -> int:
    print(json.dumps(probe(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
