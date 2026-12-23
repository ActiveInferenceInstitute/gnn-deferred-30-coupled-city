# Discussion

## What the evidence supports

Across 7,665 deterministic service-day runs on a shared hourly clock, coupling an electric bus
depot to a two-building community-energy feeder exposes a service–peak–cost trade-off. Centralized
full-information scheduling cuts total missed trips from 3,523 under separate control to 42 and
mean peak demand from 228.2 to 220.2 kW, while raising mean energy cost from 611.7 to
638.3 EUR/day. Routed coordination with both links at zero delay captures much of the service
improvement (514 missed trips, 222.2 kW peak) at a smaller cost increase (627.1 EUR/day), but the
benefit is not monotone in delay: in this fixture delay 2 hours outperforms delay 0 on missed trips
(421 versus 514) and waiting, while delay 4 hours degrades to 2,141 missed trips.

The link-removal variants identify where the service effect travels. Removing the energy-to-transit
headroom message leaves service identical to routed delay-0 while changing cost; removing the
transit-to-energy charging message leaves service identical to separate control while lowering
cost. Thus the bus schedule's access to feeder headroom is the dominant service channel in this
adapter, whereas charging-load feedback mainly affects energy cost and peak management. The result
is a mechanism finding within the fixture, not a general claim about all coupled infrastructure.

## Route-level distribution

Every missed trip occurs on route B, the higher-energy 65 kWh route. Route A has zero missed trips
in every variant, while route B waiting falls from 23.846 to 0.275 minutes per passenger under
centralized scheduling (and from 42.13 to 0.49 waiting person-hours per day overall). Coordination
therefore does not deliver a uniform citywide improvement: it concentrates service gains on the
more energy-constrained route and requires comparing service, peak and cost together. A planner
optimizing only aggregate cost could prefer separate control, whereas a service-first scheduler
accepts higher energy cost to reduce route B waiting.

## Relation to prior work and program context

Study 09 provides the transit coordination fixture [@study09transit] and Study 12 provides the
pinned CityLearn two-building energy model and shared-feeder stress boundary [@study12energy;
@citylearn; @activeinferenceenergy]. This paper connects them through an explicit co-simulation
contract with integer-hour messaging, units, clocks, shock sharing and link removal, motivated by
multi-domain co-simulation practice such as HELICS [@helics]. It does not replace either component
model or claim their empirical calibration: the Study 09 upstream models a 3,600-second
interchange, whereas the hourly fleet, charger count/rate, busy-day demand and energy coupling are
explicit local adaptation choices.

The study follows simulation-study and preregistration practice with fixed inputs, all runs
retained and trade-offs reported [@morris2019simulation; @nosek2018preregistration], plus FAIR data
and software citation discipline [@wilkinson2016fair; @smith2016software]. It is registered in the
program's GNN and active-inference ontology vocabulary [@gnnsoftware; @ontologyvfive;
@fepsoftware].

## Threats to validity and limitations

- **Adaptation validity.** The Study 09 upstream is a 3,600-second interchange fixture; the hourly
  electric bus depot, charger parameters, route energy values and passenger profile are synthetic
  adaptations, not calibrated operational data.
- **Single scenario and weather blocks.** One pinned CityLearn 2021 two-building scenario and
  three deterministic held-out years describe this fixture only; they are not a citywide or
  population sample.
- **Message model.** Delay is integer-hour staleness; there is no packet loss, jitter, bandwidth
  limit or network protocol simulation, and central uses current full state without messages.
- **Control scope.** The centralized comparator is a service-first scheduler with full current
  state and is not optimized jointly for cost and service; different weights could change the
  cost–service frontier, though the route B concentration and link-direction findings are directly
  checked in the evidence.
- **Equity scope.** Route B waiting is a modeled passenger-minute average without demand
  heterogeneity, transfers, accessibility needs or distributional welfare weights.
- **Deterministic inference.** The three-year comparison has no sampling intervals; it is a
  deterministic stress test, not an estimate of uncertainty across real days or cities.

## Implications and next tests

For coupled infrastructure planning, the study suggests that coordination benefits depend on
which messages are available and fresh, and that aggregate improvements can hide route-level
concentration. Co-simulation contracts should log message issue/receive times, verify unit and
balance closure, and report service, peak, cost and distributional outcomes separately.

Next tests should (1) calibrate the transit and energy adapters on real depot schedules, charger
curves and feeder limits; (2) add multiple depots, routes and district resources with competing
service constraints; (3) optimize a joint service–cost objective and trace its Pareto frontier;
(4) introduce stochastic travel times, weather years and demand with calibrated uncertainty; and
(5) test packet delay/jitter and partial observability rather than integer staleness alone.

## Conclusion

A seven-variant coupled-city co-simulation on a shared hourly clock shows that joint bus–grid
planning reduces missed trips and peak demand while raising energy cost relative to separate
control, that message delay is non-monotonic in this fixture, and that all missed trips concentrate
on route B. The result is a bounded, reproducible integration testbed and mechanism finding, not
a citywide, deployment or physical-district claim.
