# Introduction

Electric bus fleets and district energy systems are physically coupled through charging demand and
grid capacity, yet they are usually planned and operated separately. A transit scheduler knows
which buses must run but treats charger power as available; an energy controller sees building
loads, solar generation and storage but not the timing of bus charging. Coordinating them could
reduce missed trips and coincident peaks, but it can also raise energy cost, concentrate service
gains on one route or fail when shared messages are stale. Co-simulation provides a way to test
these trade-offs under a common clock, common shocks and explicit feasible bounds.

This paper asks **when the bus fleet and the grid plan together** in a two-system coupled-city
study. It is GNN Research Study 30 of the Active Inference Institute GNN program, the `Integrate`
capstone that links Study 09 transit coordination and Study 12 community energy. We reuse pinned
public inputs: CityLearn `v3.8.4` challenge-2021 weather/load/PV/schema files for two buildings
[@citylearn; @activeinferenceenergy] and Study 09's public two-route, three-bus-per-route,
twenty-seat transit fixture [@study09transit]. Co-simulation architecture follows the shared
clock, unit and message-boundary discipline of multi-domain frameworks such as HELICS [@helics],
while the local adapters remain explicit Python modules with deterministic receipts.

**Research questions.** (1) Under a shared hourly clock, common travel and weather shocks and
equal feasible bounds, how do separate, routed (with message delay 0, 2 or 4 hours) and
centralized scheduling compare on missed trips, peak demand, energy cost and waiting time? (2) Do
energy balances, charger limits and message timestamps close in every service-day run? (3) Which
information link carries the service effect, and how are service and cost distributed across
routes?

**Contributions.** First, we define a shared-clock, unit-checked contract connecting Study 12's
two-building energy feeder, battery and 120 kW feeder limit to a Study 09-derived electric bus
depot with two routes, six buses and three 45 kW chargers. Second, we implement seven variants on
the same shocks and bounds: separate, routed with delay 0/2/4 hours, one-way link removal and
centralized full information. Third, we report that coordination improves service and peak while
raising energy cost, that delay is non-monotonic in this fixture, and that all missed trips occur
on route B, exposing a route-level distributional trade-off. Fourth, we retain every day run and
gate check in a deterministic receipt with no citywide or deployment claim.

## Relation to prior work

The two component systems have separate literatures and program history. Study 09 models transfer
protection and headway regulation in a stochastic transit network [@study09transit]; Study 12
models two cooperating buildings on a shared feeder with storage and forecast error
[@study12energy; @citylearn; @activeinferenceenergy]. This paper does not replace either component
model or claim their empirical calibration; it builds an explicit adapter layer that maps both into
a shared hourly electric-depot service day. The Study 09 upstream is a 3,600-second interchange
fixture; the hourly fleet, charger count/rate, busy-day demand and energy coupling are new local
choices documented in `evidence/protocol.json`.

Co-simulation frameworks such as HELICS motivate explicit time synchronization, unit discipline and
configurable communication links [@helics]. Our message contract records integer-hour issue and
receive times, delays and link removals, and verifies them in tests and receipts. The design also
follows simulation-study and preregistration practice with fixed inputs, all runs retained and
negative/trade-off outcomes reported [@morris2019simulation; @nosek2018preregistration], plus FAIR
data and software citation discipline [@wilkinson2016fair; @smith2016software]. The study is
registered in the program's GNN and active-inference ontology vocabulary [@gnnsoftware;
@ontologyvfive; @fepsoftware].

## Design at a glance

The study design is summarized in [@fig:design].

| Element | Choice |
|---|---|
| Energy system | CityLearn two buildings, PV, shared 220 kWh / 115 kW battery, 120 kW feeder limit |
| Transit system | Study 09-derived two routes, 3 buses/route, 6 buses, 3 chargers at 45 kW |
| Shared clock | integer local hour 0..23; 365 days/year over held-out CityLearn Years 1-3 |
| Variants | separate, routed delay 0/2/4 h, energy-only link, transit-only link, centralized |
| Message contract | headroom and charging payloads; delay satisfies received = issued + delay |
| Outcomes | missed trips, peak kW, energy cost EUR, waiting person-hours, route A/B distribution |
| Gate checks | 7,665 day runs; energy balance closure; charger cap 3-of-3; finite metrics |

The remainder describes the adapters, shared contract and variants (Section 2), reports gate,
variant, delay and link-removal results (Section 3), discusses validity boundaries and next tests
(Section 4), and records the reproduction protocol and claim register (Section 5).
