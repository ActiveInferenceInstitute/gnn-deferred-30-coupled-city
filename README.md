# The city as coupled infrastructure: when should the bus fleet and the grid plan together?

[Read the paper](paper/gnn-domain-coupled-city.pdf) · [Manuscript source](docs/manuscript/) · [Reproduce the work](docs/release.md) · [Evidence](evidence/) · [Source release v2026.12.23.1](https://github.com/ActiveInferenceInstitute/gnn-domain-coupled-city/tree/v2026.12.23.1)

Daniel Ari Friedman · Active Inference Institute · [daniel@activeinference.institute](mailto:daniel@activeinference.institute)

**Preprint** · [DOI 10.5281/zenodo.25579913](https://doi.org/10.5281/zenodo.25579913) · [Concept DOI 10.5281/zenodo.25579912](https://doi.org/10.5281/zenodo.25579912) · [Zenodo record 25579913](https://zenodo.org/records/25579913) · [alphaXiv AI Track discussion](https://www.alphaxiv.org/abs/2612.bus-fleet-grid-joint-planning) · [Source release v2026.12.23.1](https://github.com/ActiveInferenceInstitute/gnn-domain-coupled-city/releases/tag/v2026.12.23.1) · [Offline HTML](paper/gnn-domain-coupled-city.html) · [Source on main](https://github.com/ActiveInferenceInstitute/gnn-domain-coupled-city/tree/main)

**Status: published research preprint; DOI [10.5281/zenodo.25579913](https://doi.org/10.5281/zenodo.25579913) · Source release [v2026.12.23.1](https://github.com/ActiveInferenceInstitute/gnn-domain-coupled-city/tree/v2026.12.23.1).** Publication-ready manuscript for GNN Research Study 30 of the Active Inference Institute GNN program, with the verified two-system pilot code,
pinned inputs, evidence, tests, local receipt, six-chapter manuscript and tracked PDF, HTML and
offline receipt.

## Question

What happens when the bus fleet and the grid plan together? Seven variants couple an electric bus
depot (two routes, three buses per route, six 110 kWh buses, three 45 kW chargers) to the pinned
Study 12 CityLearn two-building community-energy feeder and shared 220 kWh battery over an hourly
shared clock, common shocks and feasible bounds. Variants are `separate-no-links`,
`routed-both-delay0/2/4`, `routed-energy-to-transit-only`, `routed-transit-to-energy-only` and
`centralized-full-info`. Across three held-out weather years and 365 service days per year, each
variant runs 1,095 days (7,665 day runs total).

## Findings

- Gate: all 7,665 runs close energy balance with maximum residual `0.0`, charger use never exceeds
  `3` of 3, and every message timestamp satisfies the delay rule; Years 1–3 are year-disjoint.
- Coordination improves service and peak but costs more: centralized scheduling cuts missed trips
  from `3,523` to `42` and mean peak from `228.2` to `220.2 kW` versus separate control, while
  mean energy cost rises from `611.7` to `638.3 EUR/day`.
- Routed delay-0 cuts missed trips to `514` and peak to `222.2 kW` (cost `627.1 EUR/day`). Delay
  matters non-monotonically: delay 2 h performs better than delay 0 on missed trips/waiting in this
  fixture (`421` vs `514`), while delay 4 h degrades to `2,141` missed trips.
- All missed trips occur on route B (higher-energy 65 kWh route); route A has zero missed trips in
  every variant. Centralization reduces route B waiting from `23.846` to `0.275 min/passenger`.

## Reproduce

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh verify
PYTHON=python3.15 sh run.sh paper   # requires TEMPLATE_ROOT pinned Template checkout
```

`sh run.sh check` runs the 15 pilot tests plus publication checks. `sh run.sh verify` checks the
evidence manifest and replays all five evidence files byte-for-byte. `sh run.sh evidence` verifies
committed evidence and source manifest hashes quickly without rewriting evidence. Tracked
artifacts are `paper/gnn-domain-coupled-city.pdf`, `paper/gnn-domain-coupled-city.html` and `paper/receipt.json`.

## Scope and boundary

One pinned CityLearn 2021 two-building scenario and a synthetic two-route electric bus adaptation
of the Study 09 interchanges; deterministic three-year stress test, not a citywide, deployment or
physical-district claim. Message delay is integer-hour staleness, not a network protocol simulation;
central uses current coupled state without messages. See `docs/review.md` and `docs/claims.md`.
