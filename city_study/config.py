"""Fixed Study 30 coupling contract, fleet and energy constants."""

from __future__ import annotations

import math

ROUTES = ("A", "B")
BUSES_PER_ROUTE = 3
BUS_IDS = tuple(f"{route}{i}" for route in ROUTES for i in range(BUSES_PER_ROUTE))
BUS_ROUTE = {bus: bus[0] for bus in BUS_IDS}
SCHEDULE_HOURS = tuple(range(6, 22))
SEAT_CAPACITY = 20
BASE_TRIP_ENERGY_KWH = {"A": 55.0, "B": 65.0}
BUS_BATTERY_KWH = 110.0
BUS_CHARGE_POWER_KW = 45.0
BUS_CHARGE_EFFICIENCY = 0.95
BUS_STORED_PER_CHARGE_HOUR = BUS_CHARGE_POWER_KW * BUS_CHARGE_EFFICIENCY
CHARGER_COUNT = 3

# Study 12 community energy aggregate (two buildings) and feeder stress level.
ENERGY_BATTERY_KWH = 220.0
ENERGY_BATTERY_KW = 115.0
ENERGY_ETA = math.sqrt(0.9)
FEEDER_LIMIT_KW = 120.0
BATTERY_TARGET_KW = 95.0
PRICE_SCHEDULE = (
    0.10 if h < 7 or h >= 22 else (0.30 if 17 <= h <= 21 else 0.18)
    for h in range(24)
)
PRICE_SCHEDULE = tuple(PRICE_SCHEDULE)

# Synthetic transit demand adapted from the Study 09 two-route/20-seat fixture.
BASE_ARRIVALS_PER_HOUR = {"A": 8, "B": 6}
ARRIVAL_MULTIPLIER = tuple(
    1.5 if 6 <= h <= 9 else (0.8 if 10 <= h <= 15 else (1.4 if 16 <= h <= 19 else (0.7 if h in (20, 21) else 0.0)))
    for h in range(24)
)
TRAVEL_SHOCK_DAYS = frozenset({45, 140, 230, 320})
TRAVEL_SHOCK_FACTOR = 1.20
WEATHER_FACTOR_MIN = 1.0
WEATHER_FACTOR_MAX = 1.35
HEADROOM_ALLOW_DISCRETIONARY_KW = 40.0

HELD_OUT_YEARS = (1, 2, 3)
DAYS_PER_YEAR = 365
HOURS_PER_DAY = 24
SAMPLE_YEAR = 2
SAMPLE_DAY = 217

VARIANTS = (
    {
        "label": "separate-no-links",
        "family": "separate",
        "e_to_t_link": False,
        "t_to_e_link": False,
        "delay_hours": 0,
        "role": "separate",
    },
    {
        "label": "routed-both-delay0",
        "family": "routed",
        "e_to_t_link": True,
        "t_to_e_link": True,
        "delay_hours": 0,
        "role": "routed",
    },
    {
        "label": "routed-both-delay2",
        "family": "routed",
        "e_to_t_link": True,
        "t_to_e_link": True,
        "delay_hours": 2,
        "role": "routed",
    },
    {
        "label": "routed-both-delay4",
        "family": "routed",
        "e_to_t_link": True,
        "t_to_e_link": True,
        "delay_hours": 4,
        "role": "routed",
    },
    {
        "label": "routed-energy-to-transit-only",
        "family": "routed",
        "e_to_t_link": True,
        "t_to_e_link": False,
        "delay_hours": 0,
        "role": "routed",
    },
    {
        "label": "routed-transit-to-energy-only",
        "family": "routed",
        "e_to_t_link": False,
        "t_to_e_link": True,
        "delay_hours": 0,
        "role": "routed",
    },
    {
        "label": "centralized-full-info",
        "family": "centralized",
        "e_to_t_link": True,
        "t_to_e_link": True,
        "delay_hours": 0,
        "role": "central",
    },
)
VARIANT_LABELS = tuple(item["label"] for item in VARIANTS)


def arrivals_for(route: str, hour: int) -> int:
    return int(round(BASE_ARRIVALS_PER_HOUR[route] * ARRIVAL_MULTIPLIER[hour]))


def trip_energy(route: str, outdoor_temperature: float, day_index: int) -> tuple[float, float]:
    weather = 1.0 + 0.012 * max(0.0, 12.0 - outdoor_temperature) + 0.006 * max(
        0.0, outdoor_temperature - 26.0
    )
    weather = max(WEATHER_FACTOR_MIN, min(WEATHER_FACTOR_MAX, weather))
    travel = TRAVEL_SHOCK_FACTOR if day_index in TRAVEL_SHOCK_DAYS else 1.0
    return BASE_TRIP_ENERGY_KWH[route] * weather * travel, weather * travel


def bus_schedule() -> dict[str, tuple[int, ...]]:
    """Map each bus to its daily scheduled departure hours."""
    schedule: dict[str, list[int]] = {bus: [] for bus in BUS_IDS}
    for route in ROUTES:
        for departure_index, hour in enumerate(SCHEDULE_HOURS):
            bus = f"{route}{departure_index % BUSES_PER_ROUTE}"
            schedule[bus].append(hour)
    return {bus: tuple(hours) for bus, hours in schedule.items()}


BUS_SCHEDULE = bus_schedule()


def departures_by_hour() -> dict[int, tuple[tuple[str, str], ...]]:
    result: dict[int, tuple[tuple[str, str], ...]] = {hour: tuple() for hour in range(24)}
    for route in ROUTES:
        for departure_index, hour in enumerate(SCHEDULE_HOURS):
            bus = f"{route}{departure_index % BUSES_PER_ROUTE}"
            result[hour] = result[hour] + ((route, bus),)
    return result


DEPARTURES_BY_HOUR = departures_by_hour()
