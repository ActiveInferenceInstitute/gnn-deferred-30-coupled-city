"""Energy accounting, depot charger physics and shared-battery rule."""

from __future__ import annotations

from .config import (
    BATTERY_TARGET_KW,
    BUS_BATTERY_KWH,
    BUS_CHARGE_EFFICIENCY,
    BUS_CHARGE_POWER_KW,
    ENERGY_BATTERY_KWH,
    ENERGY_BATTERY_KW,
    ENERGY_ETA,
)


def energy_account(
    base_e: float,
    extra_load_kw: float,
    pv_e: float,
    battery_bus_kwh: float,
) -> tuple[float, float, float, float]:
    """Return grid_import, pv_used, discharge_used, discharge_spill.

    Positive battery_bus_kwh charges from the bus; negative injects discharge.
    Balance:
      charge: grid + pv_used = base + extra + battery_bus_kwh
      discharge: grid + pv_used + discharge_used = base + extra
    """
    if min(base_e, extra_load_kw, pv_e) < -1e-12:
        raise ValueError("Negative load")
    if battery_bus_kwh >= 0.0:
        demand = base_e + extra_load_kw + battery_bus_kwh
        pv_used = min(pv_e, demand)
        return max(0.0, demand - pv_used), max(0.0, pv_used), 0.0, 0.0
    requested = -battery_bus_kwh
    pv_used = min(pv_e, base_e + extra_load_kw)
    residual = max(0.0, base_e + extra_load_kw - pv_used)
    used = min(requested, residual)
    return max(0.0, residual - used), max(0.0, pv_used), used, requested - used


def balance_residual(
    base_e: float,
    extra_load_kw: float,
    pv_e: float,
    battery_u: float,
    grid: float,
    pv_used: float,
    discharge_used: float,
) -> float:
    if battery_u >= 0.0:
        return abs((grid + pv_used) - (base_e + extra_load_kw + battery_u))
    return abs((grid + pv_used + discharge_used) - (base_e + extra_load_kw))


def clamp_energy_battery(soc_kwh: float, requested_kwh: float) -> float:
    u = max(-ENERGY_BATTERY_KW, min(ENERGY_BATTERY_KW, requested_kwh))
    if u >= 0.0:
        return min(u, max(0.0, (ENERGY_BATTERY_KWH - soc_kwh) / ENERGY_ETA))
    return -min(-u, max(0.0, soc_kwh * ENERGY_ETA))


def next_energy_soc(soc_kwh: float, battery_u: float) -> float:
    value = soc_kwh + (battery_u * ENERGY_ETA if battery_u >= 0.0 else battery_u / ENERGY_ETA)
    if value < -1e-7 or value > ENERGY_BATTERY_KWH + 1e-7:
        raise ValueError("Community battery SoC out of bounds")
    return min(ENERGY_BATTERY_KWH, max(0.0, value))


def battery_rule(
    building_base_kwh: float,
    pv_kwh: float,
    estimated_bus_charge_kw: float,
    soc_kwh: float,
) -> float:
    """Shave net load to the 95 kW target or absorb PV surplus; never grid-charge."""
    net = building_base_kwh + estimated_bus_charge_kw - pv_kwh
    if net > BATTERY_TARGET_KW and soc_kwh > 0.0:
        return -min(ENERGY_BATTERY_KW, soc_kwh * ENERGY_ETA, net - BATTERY_TARGET_KW)
    if net < 0.0 and soc_kwh < ENERGY_BATTERY_KWH:
        return min(ENERGY_BATTERY_KW, (ENERGY_BATTERY_KWH - soc_kwh) / ENERGY_ETA, -net)
    return 0.0


def bus_charge_step(soc_kwh: float) -> tuple[float, float]:
    """One charger-hour: return (grid draw kW, stored energy kWh)."""
    if soc_kwh >= BUS_BATTERY_KWH - 1e-9:
        return 0.0, 0.0
    stored = min(
        BUS_CHARGE_POWER_KW * BUS_CHARGE_EFFICIENCY,
        BUS_BATTERY_KWH - soc_kwh,
    )
    return stored / BUS_CHARGE_EFFICIENCY, stored


def bus_can_charge(soc_kwh: float) -> bool:
    return soc_kwh < BUS_BATTERY_KWH - 1e-9
