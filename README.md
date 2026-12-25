# Global Human Modification v3: Portolan mirror

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/global-human-modification/catalog.json) · [Source repository](https://github.com/portolan-mirrors/global-human-modification) · [Report a problem](https://github.com/portolan-mirrors/global-human-modification/issues) · [Hosting repository](https://source.coop/portolan-mirrors/global-human-modification)

The tooling and tracked metadata of a [Portolan](https://www.portolan-sdi.org/)
catalog of the Global Human Modification v3 datasets by Theobald, Oakleaf,
Moncrieff, Voigt, Kiesecker and Kennedy
([Scientific Data 12, 489, 2025](https://doi.org/10.1038/s41597-025-04892-2)):
the degree of human modification of every 300 m of land, from 0 to 1, as a
1990-2020 change series every five years and a 2022 map, overall and for
eight threat classes.

- Catalog: <https://data.source.coop/portolan-mirrors/global-human-modification/catalog.json>
- Upstream: Zenodo records [16907328](https://zenodo.org/records/16907328)
  (1990-2020) and [14502573](https://zenodo.org/records/14502573) (2022), CC BY 4.0
- Tracking issue: [portolan-data#135](https://github.com/portolan-sdi/portolan-data/issues/135)
- Contact: nissim@radiant.earth

## What is here

| Path | What it is |
|---|---|
| `catalog/` | The published tree (generated; do not hand-edit) |
| `state/` | What the build knows about Zenodo and each COG |
| `tools/` | The generator, the Zenodo reader, overviews, thumbnails, sync and publish |
| `tests/` | The gates CI runs |
| `docs/conformance.md` | Validator findings this catalog accepts (none) |

The 72 GeoTIFFs (about 228 GB) are linked in place on Zenodo, which answers
cross-origin range requests, except pollution 2015: Zenodo's file is striped,
not a COG, so the bucket hosts a checked COG copy (2.3 GB) and the item links
Zenodo's file as its source. The bucket also holds the STAC JSON, one
stac-geoparquet item index per collection, an RGBA web overview per item,
styles, thumbnails and documentation. The repository's [AGENTS.md](AGENTS.md)
has the rebuild, publish and validation commands.

## How this mirror stays current

`.github/workflows/sync.yml` runs every Monday. It asks Zenodo for the newest
version of each of the two concept records (two API requests) and compares
them with `state/upstream.json`:

- nothing changed: the run stops, reads nothing else and publishes nothing;
- a new version or a metadata edit with the same files: the state and the
  tree are rebuilt and republished; no COG is read;
- a new or re-made COG: its header and one overview level are read by range
  through `tools/zenodo.py` (one request at a time, at least 1.1 s apart), its
  overview is rendered, the tree is rebuilt, gated, and published as a new
  version (overviews first, the root catalog last), and a second job commits
  `state/` and the tracked metadata to main;
- a file name the catalog cannot place (a new threat code) fails the run and
  opens an issue for a person.

Weekly suits the source: the authors issue new versions of a frozen dataset a
few times a year (the change series has had three, the 2022 map one). The
job writes to Source Cooperative with the org's OIDC role
(`arn:aws:iam::939788573396:role/source-coop-portolan-mirrors`); no secrets are
stored. `.github/workflows/publish.yml` republishes main after every merge,
and `.github/workflows/docs-check.yml` runs every documented query against
the publication each week.

## Licence

The tooling is Apache-2.0 ([LICENSE](LICENSE)). The data is CC BY 4.0, by
its authors; the catalog README explains why that is the licence.
