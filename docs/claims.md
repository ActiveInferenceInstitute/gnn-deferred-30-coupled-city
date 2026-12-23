# Evidence and claim provenance

| Claim | Source or executable measurement | Scope |
|---|---|---|
| All 7,665 day runs close energy balance, respect the 3-of-3 charger cap and satisfy message delay rules. | `evidence/analysis.json` (`gate_checks`, `variants`); `tests/test_simulate.py`, `tests/test_study.py`. | Deterministic paired co-simulation over three held-out CityLearn years; local synthetic adapters. |
| Centralized scheduling reduces missed trips and peak versus separate control while raising energy cost. | `evidence/analysis.json` (`variants.centralized-full-info`, `variants.separate-no-links`, `pairwise`); `evidence/report.md`. | Descriptive deterministic three-year comparison under shared shocks and bounds. |
| All missed trips occur on route B; centralization reduces route B waiting relative to separate. | `evidence/analysis.json` (`variants.*.totals`, `mean`); `tests/test_study.py`. | Route-level distributional description; no passenger survey or real network claim. |
| Message delay affects service non-monotonically and link removal identifies signal direction. | `evidence/analysis.json` (`pairwise`, `variants`); `evidence/report.md`. | Integer-hour stale-message mechanics in this fixture; not network protocol simulation. |

All headline estimates retain variant, shared clock, held-out years, units and feasible bounds in
the manuscript. No citywide, deployment or empirical transit/energy claim is made.
