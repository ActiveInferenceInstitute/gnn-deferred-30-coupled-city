# The city as coupled infrastructure pilot

Local exploratory two-system co-simulation for GNN Research Study 30: pinned CityLearn 2021 two-building community energy and a Study 09-derived electric bus depot. No remote write or public release occurred.

## Gate checks

- Day runs: **7665** (7 variants x 3 held-out years x 365 days); expected **7665**.
- All energy balances close: **True**; max residual **0.000e+00**.
- Charger cap respected: **True** (max chargers used **3** of 3).
- Held-out years: **[1, 2, 3]**; all metrics finite: **True**.

## Variant comparison (mean per service day over 1,095 days; totals where noted)

| Variant | Peak kW | Cost EUR | Missed trips total | Days missed | Waiting p-h/day | Unresolved total | Route A wait min/pax | Route B wait min/pax |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| separate-no-links | 228.20 | 611.7 | 3523 | 1095 | 42.13 | 172 | 0.000 | 23.846 |
| routed-both-delay0 | 222.24 | 627.1 | 514 | 332 | 5.52 | 292 | 0.000 | 3.125 |
| routed-both-delay2 | 225.27 | 620.2 | 421 | 292 | 3.78 | 40 | 0.000 | 2.139 |
| routed-both-delay4 | 226.78 | 613.8 | 2141 | 1095 | 18.58 | 56 | 0.000 | 10.518 |
| routed-energy-to-transit-only | 222.24 | 630.2 | 514 | 332 | 5.52 | 292 | 0.000 | 3.125 |
| routed-transit-to-energy-only | 228.20 | 608.6 | 3523 | 1095 | 42.13 | 172 | 0.000 | 23.846 |
| centralized-full-info | 220.22 | 638.3 | 42 | 14 | 0.49 | 32 | 0.000 | 0.275 |

## Paired link/scheduler effects (left minus right; mean across 1,095 days)

| Pair | Peak kW | Energy cost EUR | Missed trips | Waiting p-h | Unresolved pax | Route B wait min/pax | Days left lower (missed) |
|---|---:|---:|---:|---:|---:|---:|---:|
| routed-both-delay0_minus_separate-no-links | -5.96 | +15.5 | -2.748 | -36.607 | +0.110 | -20.721 | 1076 |
| routed-both-delay2_minus_separate-no-links | -2.93 | +8.5 | -2.833 | -38.350 | -0.121 | -21.707 | 1095 |
| routed-both-delay4_minus_separate-no-links | -1.42 | +2.1 | -1.262 | -23.546 | -0.106 | -13.328 | 706 |
| centralized-full-info_minus_separate-no-links | -7.98 | +26.7 | -3.179 | -41.643 | -0.128 | -23.571 | 1095 |
| centralized-full-info_minus_routed-both-delay0 | -2.02 | +11.2 | -0.431 | -5.036 | -0.237 | -2.850 | 327 |

## Interpretation boundary

The Study 09 upstream models a 3,600-second interchange; the daily route/charger layer is a new explicit adaptation using its two routes, three buses per route and twenty-seat capacity. The energy profile uses pinned CityLearn two-building data and a shared battery. All variants receive the same weather/travel shocks, feasible action bounds and service-day clock. Message delay is integer-hour staleness; central uses current coupled state without messages. Results are a deterministic three-year local stress test, not a citywide or deployment claim.
