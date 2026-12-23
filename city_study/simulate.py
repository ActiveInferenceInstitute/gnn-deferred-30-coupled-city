"""Shared-clock daily co-simulation for Study 30.

Clock: integer hours 0..23 within each day; days 0..364 within held-out
CityLearn year blocks 1..3. Units: kWh electric, kW hourly average, seats,
passenger-hours, EUR. Policies receive only their declared messages/link view.
"""

from __future__ import annotations

import math
from typing import Any

from .config import (
    BUS_BATTERY_KWH,
    BUS_IDS,
    BUS_ROUTE,
    BUS_SCHEDULE,
    BUS_STORED_PER_CHARGE_HOUR,
    CHARGER_COUNT,
    DEPARTURES_BY_HOUR,
    FEEDER_LIMIT_KW,
    HEADROOM_ALLOW_DISCRETIONARY_KW,
    PRICE_SCHEDULE,
    ROUTES,
    SCHEDULE_HOURS,
    SEAT_CAPACITY,
    arrivals_for,
    trip_energy,
)
from .data import YearCoupledData
from .model import (
    balance_residual,
    battery_rule,
    bus_can_charge,
    bus_charge_step,
    clamp_energy_battery,
    energy_account,
    next_energy_soc,
)


def _future_departures(bus: str, hour: int) -> list[int]:
    return [item for item in BUS_SCHEDULE[bus] if item > hour]


def run_day(
    year: YearCoupledData,
    day_index: int,
    variant: dict[str, Any],
    record_trace: bool = False,
) -> dict[str, Any]:
    temperature, building_base, pv = year.day_slice(day_index)
    if len(temperature) != 24 or len(building_base) != 24 or len(pv) != 24:
        raise ValueError("Day slice must contain 24 hours")
    # Trip energy is fixed by public schedule, weather and shared shock day.
    trip_energy_by_hour: dict[tuple[str, int], float] = {}
    for route in ROUTES:
        for bus, departures in BUS_SCHEDULE.items():
            if BUS_ROUTE[bus] != route:
                continue
            for hour in departures:
                energy, _factor = trip_energy(route, temperature[hour], day_index)
                trip_energy_by_hour[(route, hour)] = energy

    building_net = [building_base[h] - pv[h] for h in range(24)]
    headroom_source = [FEEDER_LIMIT_KW - building_net[h] for h in range(24)]
    bus_soc = {bus: 0.0 for bus in BUS_IDS}
    energy_soc = 0.0
    queues = {route: 0 for route in ROUTES}
    waiting = {route: 0 for route in ROUTES}
    missed = {route: 0 for route in ROUTES}
    boarded = {route: 0 for route in ROUTES}
    demand = {route: 0 for route in ROUTES}
    bus_charge_history = [0.0] * 24
    peak = 0.0
    cost = 0.0
    grid_total = 0.0
    max_balance = 0.0
    max_chargers = 0
    battery_spill = 0.0
    messages: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    family = variant["family"]
    delay = int(variant["delay_hours"])

    for hour in range(24):
        price = PRICE_SCHEDULE[hour]
        # 1. Passenger arrivals and waiting accrual.
        for route in ROUTES:
            arriving = arrivals_for(route, hour)
            queues[route] += arriving
            demand[route] += arriving

        # 2. Scheduled trips at this hour: depart at start of hour if charged.
        away: set[str] = set()
        for route, bus in DEPARTURES_BY_HOUR[hour]:
            energy = trip_energy_by_hour[(route, hour)]
            if bus_soc[bus] >= energy - 1e-9:
                bus_soc[bus] -= energy
                away.add(bus)
                take = min(SEAT_CAPACITY, queues[route])
                queues[route] -= take
                boarded[route] += take
            else:
                missed[route] += 1

        # 3. Queue waiting area during this hour.
        for route in ROUTES:
            waiting[route] += queues[route]

        # 4. Charger selection (at most two buses).
        eligible: list[str] = []
        for bus in BUS_IDS:
            if bus in away or not bus_can_charge(bus_soc[bus]):
                continue
            future = _future_departures(bus, hour)
            if not future:
                continue
            route = BUS_ROUTE[bus]
            next_hour = future[0]
            next_energy = trip_energy_by_hour[(route, next_hour)]
            deficit = max(0.0, next_energy - bus_soc[bus])
            slots_needed = (
                math.ceil(deficit / BUS_STORED_PER_CHARGE_HOUR - 1e-12)
                if deficit > 1e-9
                else 0
            )
            available_slots = next_hour - hour
            mandatory = deficit > 1e-9 and slots_needed >= available_slots
            target = min(
                BUS_BATTERY_KWH,
                sum(trip_energy_by_hour[(route, f)] for f in future[:2]),
            )
            discretionary = bus_soc[bus] < target - 1e-9
            eligible.append((bus, mandatory, discretionary, available_slots, -deficit))
        mandatory_buses = sorted(
            [row for row in eligible if row[1]], key=lambda row: (row[3], row[0])
        )
        discretionary_buses = sorted(
            [row for row in eligible if not row[1] and row[2]],
            key=lambda row: (row[3], row[0]),
        )

        e_to_t_payload = None
        if family == "routed" and variant["e_to_t_link"] and hour - delay >= 0:
            source = hour - delay
            e_to_t_payload = headroom_source[source]
            messages.append(
                {
                    "issued_hour": source,
                    "received_hour": hour,
                    "link": "energy->transit",
                    "payload_headroom_kw": round(e_to_t_payload, 6),
                }
            )

        if family == "separate":
            selected = [row[0] for row in mandatory_buses[:CHARGER_COUNT]]
        elif family == "routed":
            selected = [row[0] for row in mandatory_buses[:CHARGER_COUNT]]
            free = CHARGER_COUNT - len(selected)
            allow_discretionary = (
                e_to_t_payload is not None
                and e_to_t_payload >= HEADROOM_ALLOW_DISCRETIONARY_KW
            )
            if free > 0 and allow_discretionary:
                selected.extend(row[0] for row in discretionary_buses[:free])
        elif family == "centralized":
            # Service-first joint scheduler: mandatory buses first, then fill
            # every remaining charger slot with eligible discretionary buses.
            selected = [row[0] for row in mandatory_buses[:CHARGER_COUNT]]
            free = CHARGER_COUNT - len(selected)
            if free > 0:
                selected.extend(row[0] for row in discretionary_buses[:free])
        else:
            raise ValueError(f"Unknown policy family {family}")

        if len(selected) > CHARGER_COUNT:
            raise AssertionError("Charger limit exceeded")
        max_chargers = max(max_chargers, len(selected))
        bus_charge_kw = 0.0
        for bus in selected:
            grid_kw, stored = bus_charge_step(bus_soc[bus])
            bus_charge_kw += grid_kw
            bus_soc[bus] = min(BUS_BATTERY_KWH, bus_soc[bus] + stored)
        bus_charge_history[hour] = bus_charge_kw

        t_to_e_payload = None
        if family == "centralized":
            estimated_bus_charge = bus_charge_kw
        elif family == "routed" and variant["t_to_e_link"] and hour - delay >= 0:
            source = hour - delay
            t_to_e_payload = bus_charge_history[source]
            estimated_bus_charge = t_to_e_payload
            messages.append(
                {
                    "issued_hour": source,
                    "received_hour": hour,
                    "link": "transit->energy",
                    "payload_bus_charge_kw": round(t_to_e_payload, 6),
                }
            )
        else:
            estimated_bus_charge = 0.0

        # 5. Community battery dispatch and exact feeder accounting.
        requested = battery_rule(
            building_base[hour], pv[hour], estimated_bus_charge, energy_soc
        )
        battery_u = clamp_energy_battery(energy_soc, requested)
        grid, pv_used, discharge_used, discharge_spill = energy_account(
            building_base[hour], bus_charge_kw, pv[hour], battery_u
        )
        residual = balance_residual(
            building_base[hour],
            bus_charge_kw,
            pv[hour],
            battery_u,
            grid,
            pv_used,
            discharge_used,
        )
        if not math.isfinite(residual) or residual > 1e-8:
            raise AssertionError(f"Energy balance failed: {residual}")
        max_balance = max(max_balance, residual)
        battery_spill += discharge_spill
        energy_soc = next_energy_soc(energy_soc, battery_u)
        peak = max(peak, grid)
        cost += price * grid
        grid_total += grid

        if record_trace:
            trace.append(
                {
                    "hour": hour,
                    "price_eur_per_kwh": price,
                    "building_base_kwh": round(building_base[hour], 6),
                    "pv_kwh": round(pv[hour], 6),
                    "bus_charge_kw": round(bus_charge_kw, 6),
                    "battery_bus_kwh": round(battery_u, 6),
                    "grid_import_kw": round(grid, 6),
                    "energy_battery_soc_kwh": round(energy_soc, 6),
                    "chargers_used": len(selected),
                    "queues": {route: queues[route] for route in ROUTES},
                    "missed_trips_cumulative": {route: missed[route] for route in ROUTES},
                    "waiting_person_hours_cumulative": {
                        route: round(waiting[route], 6) for route in ROUTES
                    },
                    "headroom_message_kw": None if e_to_t_payload is None else round(e_to_t_payload, 6),
                    "transit_message_bus_kw": None if t_to_e_payload is None else round(t_to_e_payload, 6),
                    "buses_soc_kwh": {bus: round(bus_soc[bus], 6) for bus in BUS_IDS},
                }
            )

    waiting_total = sum(waiting.values())
    demand_total = sum(demand.values())
    missed_total = sum(missed.values())
    unresolved_total = sum(queues.values())
    metrics = {
        "peak_kw": peak,
        "energy_cost_eur": cost,
        "grid_import_kwh": grid_total,
        "missed_trips_total": missed_total,
        "missed_trips_A": missed["A"],
        "missed_trips_B": missed["B"],
        "served_trips_total": len(ROUTES) * len(SCHEDULE_HOURS) - missed_total,
        "served_trips_A": len(SCHEDULE_HOURS) - missed["A"],
        "served_trips_B": len(SCHEDULE_HOURS) - missed["B"],
        "waiting_person_hours_total": waiting_total,
        "waiting_person_hours_A": waiting["A"],
        "waiting_person_hours_B": waiting["B"],
        "unresolved_passengers_total": unresolved_total,
        "unresolved_passengers_A": queues["A"],
        "unresolved_passengers_B": queues["B"],
        "served_passengers_total": sum(boarded.values()),
        "served_passengers_A": boarded["A"],
        "served_passengers_B": boarded["B"],
        "demand_passengers_total": demand_total,
        "demand_passengers_A": demand["A"],
        "demand_passengers_B": demand["B"],
        "waiting_minutes_per_passenger_A": (
            60.0 * waiting["A"] / demand["A"] if demand["A"] else 0.0
        ),
        "waiting_minutes_per_passenger_B": (
            60.0 * waiting["B"] / demand["B"] if demand["B"] else 0.0
        ),
        "max_chargers_used": max_chargers,
        "energy_balance_max_error": max_balance,
        "energy_balance_ok": max_balance < 1e-8,
        "charger_cap_violations": 0,
        "battery_spill_kwh": battery_spill,
        "messages_delivered": len(messages),
    }
    if record_trace:
        metrics["trace"] = trace
        metrics["messages"] = messages
    return metrics


def run_year(year: YearCoupledData, variant: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for day in range(365):
        metrics = run_day(year, day, variant)
        rows.append(
            {
                "year_index": year.index,
                "day_index": day,
                **metrics,
            }
        )
    return rows
