# Results

## Gate verification

All 7,665 day runs (seven variants across three held-out years and 365 service days per year)
satisfy the gates: all energy balances close with maximum residual `0.0`, charger use is at most
`3` of 3 in every hour, all day metrics are finite, and message timestamps satisfy the delay rule
with link removal producing no messages [@fig:checks].

## Variant comparison

Over 1,095 service days per variant, centralized scheduling produces the lowest service loss and
peak demand: `42` missed trips and `220.2 kW` mean peak, compared with `3523` missed trips and
`228.2 kW` mean peak under separate control [@fig:results]. The improvement comes with higher
mean energy cost, `638.3 EUR/day` versus `611.7 EUR/day` under separate control. Routed delay-0
scheduling cuts missed trips to `514` and peak to `222.2 kW` at `627.1 EUR/day`; delay-2 reaches
`421` missed trips at `225.3 kW` and `620.2 EUR/day`; delay-4 degrades to `2141` missed trips at
`226.8 kW` and `613.8 EUR/day`.

| Variant | Mean peak (kW) | Mean cost (EUR/day) | Missed trips total | Waiting p-h/day | Route B wait (min/pax) |
|---|---:|---:|---:|---:|---:|
| `separate-no-links` | 228.2 | 611.7 | 3523 | 42.13 | 23.846 |
| `routed-both-delay0` | 222.2 | 627.1 | 514 | 5.52 | 3.125 |
| `routed-both-delay2` | 225.3 | 620.2 | 421 | 3.78 | 2.139 |
| `routed-both-delay4` | 226.8 | 613.8 | 2141 | 18.58 | 10.518 |
| `routed-energy-to-transit-only` | 222.2 | 630.2 | 514 | 5.52 | 3.125 |
| `routed-transit-to-energy-only` | 228.2 | 608.6 | 3523 | 42.13 | 23.846 |
| `centralized-full-info` | 220.2 | 638.3 | 42 | 0.49 | 0.275 |

: Coupled-city variant summary across 1,095 service days per variant. {#tbl:variants}

## Delay and link-removal effects

Delay is non-monotonic in this fixture [@fig:delay]. Routed delay-2 performs better than routed
delay-0 on missed trips (`421` versus `514`) and waiting person-hours (`3.78` versus `5.52`), while
delay-4 degrades service to `2141` missed trips and `18.58` waiting person-hours per day. Removing
the transit-to-energy link leaves service identical to separate control (`3523` missed trips,
`228.2 kW` peak) but lowers cost to `608.6 EUR/day`; removing energy-to-transit leaves service
identical to routed delay-0 (`514` missed trips, `222.2 kW` peak) while raising cost to
`630.2 EUR/day`. The service signal therefore travels mainly through the energy-to-transit
headroom message.

## Route-level distribution

All missed trips occur on route B, the higher-energy 65 kWh route, while route A has zero missed
trips in every variant [@fig:checks]. Under separate control route B waiting is `23.846`
min/passenger; centralized scheduling reduces it to `0.275` min/passenger while route A waiting
stays at zero. The adapter therefore exposes a route-level service and equity trade-off rather
than a uniform citywide effect: coordination gains concentrate on the more energy-constrained
route, and the cheaper separate/routed options trade service for cost.

## Evidence boundary

These results describe one deterministic three-year co-simulation with a synthetic two-route
electric bus adaptation and pinned CityLearn two-building energy profiles. They support
within-fixture statements about variant ranking, message direction and route distribution; they do
not establish citywide delivery, physical depot performance, network-protocol behavior or
empirical passenger welfare effects.
