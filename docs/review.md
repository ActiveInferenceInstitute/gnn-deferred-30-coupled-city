# Protocol, review and promotion-gate disposition

## Question and first coupled slice

“What happens when the bus fleet and the grid plan together?” This pilot
connects a Study 09-derived two-route electric bus depot to the pinned Study 12
two-building community-energy profile on one hourly clock. It tests whether
link availability and message delay change missed trips, waiting, coincident
peak and route-level distribution.

## Fixed choices

- **Clock/units:** integer hour 0..23 per service day; days 0..364 within
  held-out CityLearn year blocks 1–3 (1,095 days). Units: kWh electric per
  hourly step (= average kW), kW power, seats, passenger-hours and
  passenger-minutes per passenger, EUR.
- **Pinned inputs:** CityLearn `v3.8.4` four-file scenario plus license copied
  from Study 12; Study 09 public main `6a694566…` domain/model/settings/public
  receipts/license. All 12 file hashes in `data/source.json`.
- **Transit adaptation:** 2 routes × 3 buses, 20-seat capacity, hourly
  departures 06..21, schedule cycling per route. Bus battery 110 kWh; three
  45 kW chargers (0.95 one-way efficiency); charging only at depot, at most
  three buses per hour. Base trip energy A=55 / B=65 kWh × weather factor
  (outdoor temperature; clipped 1.0–1.35) × travel-shock factor 1.20 on days
  45, 140, 230, 320. Arrivals per route/hour use base A=8 / B=6 times fixed
  24-hour multipliers; capacity 20 passengers per departure.
- **Energy adaptation:** pinned CityLearn two-building demand (non-shiftable,
  DHW, heat-pump COP cooling/heating) minus PV; shared battery 220 kWh /
  115 kW with eta=sqrt(0.9); feeder stress 120 kW; load-shaving target 95 kW;
  fixed tariff; battery charges only from PV surplus and discharges above
  target. Annual/day SoC starts at 0 for both bus and community batteries.
- **Policies/variants:** separate (no links, transit just-in-time mandatory
  charging, energy building-only battery), routed (mandatory plus
  discretionary precharge if received headroom >=40 kW; energy uses received
  bus-charge message; links delay 0/2/4 or one link removed), centralized
  (service-first fill all available chargers with mandatory then discretionary
  eligible buses; battery uses actual current bus load).
- **Message contract:** `energy->transit` headroom = 120 − building-only net
  at source hour; `transit->energy` = actual bus charger load at source hour;
  `received_hour = issued_hour + delay`; messages before delay elapses are not
  delivered; removed links behave as no message.
- **Inference boundary:** deterministic 7 variants × 3 years × 365 days; no
  random seeds; 1,095 days per variant are descriptive blocks, not a population
  sample.

## Findings

1. **Gate passes:** all 7,665 day runs close energy balance with zero rounded
   residual, charger usage never exceeds 3, all metrics finite, and 15 tests
   plus a 5-file deterministic replay pass.
2. **Service vs grid peak/cost tradeoff:** separate leaves 3,523 missed trips
   and 23.85 waiting min/passenger on route B at mean peak 228.2 kW / cost
   611.7 EUR. Routed delay-0 cuts missed trips to 514, peak to 222.2 kW, route-B
   wait to 3.13 min/pax, and raises cost 15.5 EUR/day. Central reduces misses
   to 42, peak to 220.2 kW and route-B wait to 0.275 min/pax, cost 638.3 EUR.
3. **Delay is not monotone:** routed delay-2 has 421 missed trips and 2.14
   route-B min/pax vs routed delay-0's 514 and 3.13; delay-4 degrades to 2,141
   and 10.52. Stale headroom can accidentally allow precharging at different
   times; this is a diagnosed fixture effect, not a general law.
4. **Link removal identifies mechanism:** removing `transit->energy` leaves
   service equal to separate (3,523 missed) while mean cost changes 611.7→608.6;
   removing `energy->transit` leaves service equal to routed delay-0 (514) while
   cost rises to 630.2. So the service gain mainly comes from the energy→transit
   headroom signal, while the transit→energy message mainly adjusts battery
   energy cost.
5. **Distributional asymmetry:** all missed trips are on route B; route A never
   misses in any variant. Higher B trip energy (65 vs 55 kWh) and the charging
   schedule make route B absorb the service failures. This is a route-level
   distributional finding encoded in the adapter, not a claim about a real
   transit system.

## Promotion gate disposition

**Locally satisfied:** both component gates have local candidates (Study 09
public receipt; Study 12 local gate passed), and this two-system replay closes
energy/schedule constraints under shared clock, units, messages and equal
feasible action bounds. Link delay/removal replays; distributional metrics are
reported.

**Remains out of scope:** citywide or physical deployment claims, empirical bus
telemetry/charger data, full Study 09 hour-by-hour interchange integration,
network protocol delay, multiple depots/operators, supply deliveries, and
independent review. Study 30 remains unstarted in `Research.json`; this is a
local pilot only.

## Limitations

- The Study 09 upstream is a 3,600-second interchange, not a full-day fleet;
  the daily electric-depot schedule and charger parameters are a new adaptation
  layer (pinned, but not upstream-validated).
- Pinned CityLearn two-building profile and one synthetic route demand pattern;
  deterministic shocks and no empirical validation.
- Centralized fill-all-chargers rule optimizes service first, not joint welfare;
  higher energy cost is a real tradeoff of this declared rule, not a claim that
  all central coordination must cost more.
- Battery/day resets mean no cross-day energy arbitrage; fixed integer-hour
  delay abstracts network protocols.
- No remote, public, merged or archival action; previous receipts preserved.
