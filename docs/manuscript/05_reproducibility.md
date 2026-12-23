# Reproducibility

## Environment and commands

Use Python 3.14 or 3.15 from the repository root and run checks under both interpreters:

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh verify
PYTHON=python3.15 sh run.sh evidence
```

`sh run.sh check` runs the 15 pilot unit tests and publication metadata checks. `sh run.sh verify`
checks the evidence manifest and deterministically replays all five evidence files in a temporary
directory, requiring byte-for-byte equality. `sh run.sh evidence` performs fast committed-evidence
and source manifest hash verification without rewriting evidence. `sh run.sh paper` builds the
manuscript with `TEMPLATE_ROOT` pointing at the pinned Template checkout whose Git tree is
`30248e8722ff73227b3c090829a57e913ef517f6`; the wrapper verifies the renderer tree, checks
evidence, regenerates `data/measurements.json` and figures, renders PDF and HTML, validates
outputs and writes the offline edition and receipt.

## Evidence file map

| File | Role | Scope |
|---|---|---|
| `data/source.json` | Pinned Study 09 and CityLearn source manifest with URLs, revisions and SHA-256 digests | 12 pinned input files |
| `evidence/protocol.json` | Shared clock, units, adapters, message contract, variants and bounds | Fixed co-simulation protocol |
| `evidence/day-results.json` | Per-day outcomes for all variants and years | 7,665 day runs |
| `evidence/analysis.json` | Variant totals, means, pairwise contrasts and gate checks | All reported results |
| `evidence/sample-trace.json` | Documentation trace for one service day | Mechanics illustration |
| `evidence/report.md` | Human-readable generated tables and interpretation boundary | Supporting summary |
| `evidence/manifest.json` | SHA-256 digests of evidence and study code files | Committed evidence identity |

: Evidence map from reported claims to local records and scope. {#tbl:evidence-map}

The historical local pilot receipt is `verification.json` (schema
`gnn-research-study-verification/v1`), with logs and test inventory under `verification/`. The
paper receipt is `paper/receipt.json`; it records page count, figure count, offline HTML digest,
PDF digest, source revision, release status and evidence manifest digest. The tracked manuscript
artifacts are `paper/gnn-domain-coupled-city.pdf` and `.html`.

## Claims, attribution and boundaries

Every numerical statement in the manuscript traces to `data/measurements.json`, generated
deterministically by `scripts/register.py` from committed evidence files; the Template evidence
registry validates strict numeric claims and figure references against these records.
`docs/claims.md` summarizes the claim-to-evidence map. Pinned Study 09 and CityLearn source
receipts are preserved under `data/` with attribution to the upstream repositories and references
[@study09transit; @study12energy; @citylearn; @helics]. Software and data provenance follow
citation and FAIR-data practice [@smith2016software; @wilkinson2016fair].

This is a public research preprint: the version DOI is
[10.5281/zenodo.25579913](https://doi.org/10.5281/zenodo.25579913), the concept DOI is
[10.5281/zenodo.25579912](https://doi.org/10.5281/zenodo.25579912), the source release is
[v2026.12.23.1](https://github.com/ActiveInferenceInstitute/gnn-domain-coupled-city/releases/tag/v2026.12.23.1),
and no peer review is implied. The historical pilot receipt records the pilot state before publication
preparation; the current receipt is regenerated from the same committed evidence and code during
the manuscript build. All findings remain bounded by the synthetic two-route electric bus
adaptation, one pinned CityLearn two-building scenario, shared-clock stress mechanics and
limitations in `docs/review.md`.
