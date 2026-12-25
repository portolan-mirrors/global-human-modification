<!-- ops-sync:begin — synced from portolan-sdi/portolan-ops. Edit there, not here. -->
# Portolan agent norms

All agents MUST read this document before starting work, with no exceptions, ever. (Claude Code does not read `AGENTS.md` but imports this file via a one-line `CLAUDE.md`.) Most of this content is synced downstream from `portolan-ops`. Put repo-specific instructions in `AGENTS.md`, never in `CLAUDE.md`, which the sync overwrites.

## Ground rules

Before you start work, read [norms/repos.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md). Also read each norm the task touches: [norms/ci.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/ci.md) for a workflow or CI change, [norms/prose.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/prose.md) for prose you publish, and [norms/docs.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/docs.md) for docs. The [policies](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/) cover contribution, conduct, AI use, and security. Read the policy a task touches. Report a vulnerability as [SECURITY.md](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/SECURITY.md) says.

The [portolan-spec](https://github.com/portolan-sdi/portolan-spec) repo is the absolute ground truth for the Portolan spec. All other tools are downstream of it.

Before documenting any command, flag, or API, verify that it exists.

Use conventional commits always.

All tickets and PRs MUST follow the [templates](https://github.com/portolan-sdi/portolan-ops/blob/main/templates/).

GitHub applies issue forms only in the web UI. With `gh issue create`, write each form field as a `### <field label>` heading, in the form's order. Include each field the selected form requires. When the form has a Priority field, give one of `P0` to `P3` from the [priority rubric](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md#priority). Pass the form's type label with `--label`, and pass the body with `--body-file`.

## Org-wide facts

The canonical homepage is <https://www.portolan-sdi.org/>.

Community discussion happens in the [Portolan Google Group](https://groups.google.com/g/portolan) and the [Portolan channel](https://cloudnativegeo.slack.com/archives/C0A1JBH9529) in Cloud-Native Geo Slack. Planning happens in [org-level GitHub projects](https://github.com/orgs/portolan-sdi/projects/1).

Files between `ops-sync` markers are synced from [portolan-ops](https://github.com/portolan-sdi/portolan-ops). They are overwritten on every sync run. To change one, edit it in portolan-ops.

One canonical home per fact. If a value like a color, URL, or policy line exists in portolan-ops, link to it rather than copying it.
<!-- ops-sync:end -->

# Global Human Modification v3: git-backed Portolan mirror

The tools and the tracked metadata of a Portolan catalog of Theobald et
al.'s Global Human Modification v3 (300 m, 1990-2020 change series and 2022
map, overall and eight threat classes), published to Source Cooperative at
`s3://portolan-mirrors/global-human-modification` and served at
<https://data.source.coop/portolan-mirrors/global-human-modification/catalog.json>.
Tracking issue: [portolan-data#135](https://github.com/portolan-sdi/portolan-data/issues/135).
Contact: nissim@radiant.earth.

The 72 GeoTIFFs (about 228 GB) stay on Zenodo, linked in place: Zenodo
answers cross-origin range requests, but serves well under 1 MB/s to one
reader, so copying them is neither cheap nor needed. The one exception is
`HMv20240801_2015c_PO.tif` (pollution 2015), which is striped, not a COG:
`tools/fetch_cogs.py` downloads it whole, checks its md5 and writes a COG
copy to `work/hosted/`, published as `pollution/pollution-2015/data.tif`.
The bucket holds that copy, metadata, item indexes, overviews (about 2.4 km
RGBA), styles and thumbnails.

### Be gentle with Zenodo

Every request to Zenodo goes through `tools/zenodo.py`: one at a time, at
least 1.1 s apart, honouring `Retry-After`. Never add a thread pool or a
second reader, and never route around a 429 or a block (for example by
rerunning the read from another machine). Other mirrors read Zenodo from
the same VM.

### Edit the generator, not its output

`tools/build_catalog.py` writes every STAC object, README.md and AGENTS.md
under `catalog/`, the styles and the `items.parquet` files, from `state/`;
`tools/content.py` holds the facts quoted from the paper and
`tools/palettes.py` the colour ramps. `tools/make_thumbnail.py` renders the
thumbnails and `tools/icon.py` the icon. Nothing under `catalog/` is
hand-written: edit the generator, run it, and commit its output.
`tests/test_generated.py` fails when a rebuild would change a tracked file.

### State

* `state/upstream.json`: the newest version of both Zenodo records, with
  each file's size and md5 (`tools/zenodo.py`).
* `state/cogs/<file>.json`: per COG, GDAL's COG check, the grid, and
  statistics over one internal overview level (`tools/fetch_cogs.py`).
* `state/overviews/<item>.json`: per item, its overview's digests and
  footprint (`tools/make_overview.py`); `state/display.json` the threat
  classes' ramp maxima, measured once.

Never hand-edit them. A clone with no data rebuilds every metadata file from
them.

### Rebuild from nothing

```bash
python3 -m venv --system-site-packages .venv   # or: uv venv --system-site-packages
.venv/bin/pip install -r requirements.txt
.venv/bin/python tools/zenodo.py > state/upstream.json
.venv/bin/python tools/fetch_cogs.py        # ~3 GB of range reads, about 2 h
.venv/bin/python tools/make_overview.py
.venv/bin/python tools/make_thumbnail.py
.venv/bin/python tools/icon.py
.venv/bin/python tools/build_catalog.py --data work/overviews
```

### Publishing

CI publishes: `.github/workflows/sync.yml` (weekly) and
`.github/workflows/publish.yml` (every push to main, while that commit is the
tip), both with the org's OIDC role. By hand from the VM, through the
`source-coop-proxy` AWS profile (`credential_process = source-coop creds`;
do not export credentials into the shell):

```bash
.venv/bin/python tools/build_catalog.py --data work/overviews
env -u AWS_PROFILE .venv/bin/python tools/publish.py --via-proxy --confirm
```

`publish.py` runs `tools/preflight.py` first, uploads only changed files
(overviews, leaf metadata, indexes, then the root catalog) and never deletes.
This repository does not use `portolan push`.

### Sync

`tools/sync.py --dry-run` prints what changed on Zenodo. When the sync issue
opens, read the failed run's log: a Zenodo 429 or 5xx after the retries is
retried by the next run; an unknown file name (a new threat code) stops the
run on purpose and needs a person to extend `tools/layers.py` and
`tools/content.py`.

### Validation

`CI_LIGHT=1 python3 tests/run_all.py` after a build (without CI_LIGHT the link
check needs every overview locally). `tests/test_doc_queries.py` runs the
documented queries (published URLs, or `DOCS_BASE=catalog` for the local item
indexes; the COG reads always go to Zenodo). Do not run `portolan check` or
rashid with the data scope `all`: it would read 228 GB from Zenodo. Use
`--data-scope local` or `--no-data`.
