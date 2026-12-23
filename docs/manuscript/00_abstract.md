# Abstract

**Context.** Urban services increasingly couple across sectors: electric buses need charging power
from a district grid, while grid operators need to know when charging demand will arrive. If each
subsystem plans independently, service and peak demand may be worse than necessary; if they share
information through delayed or absent links, coordination may redistribute benefits across routes
and costs. A controlled co-simulation can test when joint planning helps and what it trades away.

**Approach.** We couple an electric bus depot adapted from Study 09 transit (two routes, three
buses per route, six 110 kWh buses, three 45 kW chargers) to the pinned Study 12 CityLearn
two-building community-energy feeder and shared 220 kWh battery on a shared hourly clock, common
weather/travel shocks and equal feasible bounds. Seven variants compare `separate-no-links`,
`routed-both-delay0/2/4`, one-way link removals and `centralized-full-info` across three held-out
weather years (365 service days per year, 1,095 days per variant, 7,665 day runs total).

**Findings.** All 7,665 runs close energy balance (maximum residual `0.0`), respect the three-
charger cap and satisfy the message delay rule. Centralized scheduling cuts total missed trips
from `3523` to `42` and mean peak demand from `228.2` to `220.2 kW` versus separate control, while
mean energy cost rises from `611.7` to `638.3 EUR/day`. Routed delay-0 cuts missed trips to `514`
and peak to `222.2 kW` at `627.1 EUR/day`. Delay is non-monotonic in this fixture: delay 2 hours
performs better than delay 0 on missed trips (`421` versus `514`), while delay 4 hours degrades to
`2141` missed trips. All missed trips occur on route B, the higher-energy 65 kWh route; route A has
zero missed trips in every variant, and route B waiting falls from `23.846` to `0.275`
min/passenger under centralization.

**Scope.** One pinned CityLearn 2021 two-building scenario and a synthetic two-route electric bus
adaptation; a deterministic three-year stress test, not a citywide, deployment or physical-district
claim. Message delay is integer-hour staleness, not a network protocol simulation; central uses
current coupled state without messages.

**Outlook.** The coupled-city pilot provides a shared-clock, unit-checked contract for extending
service and energy coupling to more routes, depots, chargers and district resources.

**Keywords:** coupled infrastructure; electric bus depot; community energy; co-simulation; message
delay; route equity; reproducibility
