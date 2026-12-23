# Methods

## Pinned inputs and adapters

The energy adapter uses pinned CityLearn `v3.8.4` challenge-2021 weather, building, PV and schema
files copied from Study 12, with two buildings and held-out year blocks 1–3 (1,095 service days per
variant). CityLearn load, domestic hot-water, heating, cooling and PV profiles are combined into a
community net load; a shared 220 kWh / 115 kW battery with round-trip efficiency 0.9 follows a rule
that discharges toward a 95 kW target and charges only from PV surplus, never grid-charging, under
a 120 kW feeder stress limit and fixed 24-hour tariff.

The transit adapter keeps Study 09's two routes, three buses per route and twenty-seat capacity,
and maps them to an hourly electric-depot service day with 16 departures per route per day. Six
buses have 110 kWh batteries; three chargers supply 45 kW each with 0.95 one-way charging
efficiency. Trip energy is 55 kWh on route A and 65 kWh on route B, scaled by the pinned outdoor
temperature factor and by four travel-shock days at 1.20×. Passenger arrivals follow a fixed
route-by-hour profile. All variants receive identical weather, travel shocks, demand and feasible
action bounds.

## Shared clock and message contract

An integer local hour indexes 0..23 within each day and day 0..364 within each held-out CityLearn
year. Units are kWh, kW, seats, passenger-hours/minutes and EUR. Two message types can cross the
system boundary: `energy->transit` carries feeder headroom computed from building net load, and
`transit->energy` carries actual bus charger load. A delivered message obeys
`received_hour - issued_hour = delay_hours`, with no message delivered before its delay reaches
zero. Link removal produces no messages; separate has both links removed, and central uses current
full coupled state without message delay.

## Seven variants and policies

The seven variants are: `separate-no-links` (independent transit just-in-time charging and
building-only battery rule), `routed-both-delay0`, `routed-both-delay2`, `routed-both-delay4`
(routed controllers exchange both message types with the given integer delay),
`routed-energy-to-transit-only`, `routed-transit-to-energy-only` (one link removed) and
`centralized-full-info` (service-first joint scheduler with current full state and a community
battery rule). The routed controller uses threshold mandatory charging plus discretionary
precharging when received energy-to-transit headroom meets its threshold, and the battery rule uses
received charger-demand estimates. Centralized scheduling fills charger slots with mandatory then
discretionary eligible buses using current coupled state.

## Outcomes, gates and receipts

Per-day outcomes include grid peak and energy cost, missed trips, unresolved passengers, waiting
person-hours and route A/B waiting minutes per passenger, aggregated across 1,095 days per variant.
Gate checks require all 7,665 day runs finite, energy balance closure per day, charger use at most
3 of 3, message timestamps obeying the delay rule and three held-out years. All numerical
statements trace to `data/measurements.json`, regenerated deterministically from committed
evidence. The manuscript is built through the pinned Template rendering checkout; `sh run.sh paper`
verifies committed evidence, regenerates figures and measurements, renders PDF and self-contained
HTML, validates outputs and writes a portable offline edition and receipt.
