"""Reproducible exploratory pilot for Study 30 (coupled city).

Run from study directory:
    PYTHONPATH=. python3.13 -m city_study.study run --out evidence
    PYTHONPATH=. python3.13 -m city_study.study verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from .config import (
    ARRIVAL_MULTIPLIER,
    BASE_ARRIVALS_PER_HOUR,
    BASE_TRIP_ENERGY_KWH,
    BUS_BATTERY_KWH,
    BUS_CHARGE_EFFICIENCY,
    BUS_CHARGE_POWER_KW,
    BUS_IDS,
    BUS_SCHEDULE,
    BUS_STORED_PER_CHARGE_HOUR,
    CHARGER_COUNT,
    DAYS_PER_YEAR,
    ENERGY_BATTERY_KWH,
    ENERGY_BATTERY_KW,
    ENERGY_ETA,
    FEEDER_LIMIT_KW,
    HEADROOM_ALLOW_DISCRETIONARY_KW,
    HELD_OUT_YEARS,
    HOURS_PER_DAY,
    PRICE_SCHEDULE,
    ROUTES,
    SAMPLE_DAY,
    SAMPLE_YEAR,
    SCHEDULE_HOURS,
    SEAT_CAPACITY,
    TRAVEL_SHOCK_DAYS,
    TRAVEL_SHOCK_FACTOR,
    VARIANTS,
)
from .data import ROOT, load_data, raw_manifest_receipt, sha256_file
from .simulate import run_day

EVIDENCE_DIR = ROOT / "evidence"

METRICS = (
    "peak_kw",
    "energy_cost_eur",
    "grid_import_kwh",
    "missed_trips_total",
    "missed_trips_A",
    "missed_trips_B",
    "waiting_person_hours_total",
    "waiting_person_hours_A",
    "waiting_person_hours_B",
    "unresolved_passengers_total",
    "unresolved_passengers_A",
    "unresolved_passengers_B",
    "served_passengers_total",
    "served_passengers_A",
    "served_passengers_B",
    "demand_passengers_total",
    "demand_passengers_A",
    "demand_passengers_B",
    "waiting_minutes_per_passenger_A",
    "waiting_minutes_per_passenger_B",
    "battery_spill_kwh",
    "energy_balance_max_error",
    "max_chargers_used",
    "messages_delivered",
)
PAIR_METRICS = (
    "peak_kw",
    "energy_cost_eur",
    "missed_trips_total",
    "waiting_person_hours_total",
    "unresolved_passengers_total",
    "waiting_minutes_per_passenger_A",
    "waiting_minutes_per_passenger_B",
)


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json_bytes(value))


def collect_protocol() -> dict[str, Any]:
    return {
        "schema": "coupled-city-pilot-protocol/v1",
        "study": "GNN Research Study 30: The city as coupled infrastructure",
        "date": "2026-12-22",
        "release_boundary": "Local exploratory co-simulation only. No remote writes, publication, merge or deposit. No citywide or delivery claim.",
        "sources": raw_manifest_receipt(),
        "shared_clock": {
            "hours_per_day": HOURS_PER_DAY,
            "days_per_year": DAYS_PER_YEAR,
            "held_out_citylearn_years": list(HELD_OUT_YEARS),
            "clock": "integer local hour 0..23 within each day; day 0..364 within pinned CityLearn year blocks 1..3",
        },
        "units": {
            "time": "one hour per step (kWh = average kW over one hour)",
            "electric_energy": "kWh",
            "electric_power": "kW",
            "seats": "passengers per scheduled trip",
            "waiting": "passenger-hours then passenger-minutes per passenger",
            "cost": "EUR",
        },
        "transit09_adapter": {
            "upstream_repository": "ActiveInferenceInstitute/gnn-domain-transit",
            "upstream_commit": "6a69456680f5e0d57e19bf5adbe032735a0c87de",
            "upstream_fixture": "two routes, three buses per route, twenty-seat capacity, 600-second scheduled spacing in Study 09 primary fixture",
            "daily_adaptation": "two routes and three buses per route are retained; departures are adapted to hourly service hours 06..21 on a daily electric-depot episode",
            "routes": list(ROUTES),
            "buses": list(BUS_IDS),
            "buses_per_route": 3,
            "seat_capacity": SEAT_CAPACITY,
            "schedule_hours": list(SCHEDULE_HOURS),
            "bus_battery_kwh": BUS_BATTERY_KWH,
            "charger_count": CHARGER_COUNT,
            "charger_power_kw": BUS_CHARGE_POWER_KW,
            "charge_efficiency": BUS_CHARGE_EFFICIENCY,
            "stored_per_charge_hour_kwh": BUS_STORED_PER_CHARGE_HOUR,
            "base_trip_energy_kwh": dict(BASE_TRIP_ENERGY_KWH),
            "bus_schedule": {bus: list(hours) for bus, hours in sorted(BUS_SCHEDULE.items())},
            "arrivals_base_per_hour": dict(BASE_ARRIVALS_PER_HOUR),
            "arrival_multiplier_24h": list(ARRIVAL_MULTIPLIER),
            "travel_shock_days": sorted(TRAVEL_SHOCK_DAYS),
            "travel_shock_factor": TRAVEL_SHOCK_FACTOR,
            "weather_energy_factor": "1 + 0.012*max(0, 12-T_out) + 0.006*max(0, T_out-26), clipped [1.0, 1.35]",
        },
        "energy12_adapter": {
            "source": "pinned CityLearn challenge_2021 weather/load/PV/schema files copied from Study 12",
            "community_building_base": "sum over two buildings of non_shiftable_load + dhw_demand/dhw_efficiency + cooling_demand/cooling_COP + heating_demand/heating_COP",
            "community_pv": "sum of PV nominal_power * solar_generation_W_per_kW / 1000",
            "shared_battery_kwh": ENERGY_BATTERY_KWH,
            "shared_battery_power_kw": ENERGY_BATTERY_KW,
            "battery_round_trip_efficiency": 0.9,
            "battery_eta_one_way": ENERGY_ETA,
            "feeder_limit_kw": FEEDER_LIMIT_KW,
            "battery_target_kw": 95.0,
            "tariff_schedule_eur_per_kwh": list(PRICE_SCHEDULE),
            "battery_rule": "discharge above 95 kW target down to target; charge only from PV surplus; never grid-charge",
        },
        "message_contract": {
            "energy->transit": "headroom message payload = feeder_limit - building_net(source hour); issued hour = received hour - delay; used only when received and payload >= %.1f kW to permit discretionary precharging" % HEADROOM_ALLOW_DISCRETIONARY_KW,
            "transit->energy": "bus charging demand message payload = actual bus charger load at source hour; used as battery-rule estimate when received",
            "delay_rule": "received_hour = issued_hour + delay_hours; no message delivered before delay reaches 0",
            "link_removal": "missing link behaves as no message; separate has both links removed; central uses current full state without message delay",
        },
        "variants": list(VARIANTS),
        "policies": {
            "separate": "independent transit just-in-time charging and building-only battery rule; no messages",
            "routed": "threshold mandatory charging plus discretionary precharging when received energy->transit headroom >= threshold; energy battery uses delayed transit->energy message if present",
            "centralized": "service-first joint scheduler fills all charger slots with mandatory then discretionary eligible buses; community battery uses actual current bus charging",
        },
        "limitations": [
            "One pinned CityLearn 2021 two-building energy scenario and synthetic two-route electric bus adaptation; not a physical district.",
            "Study 09 upstream is a 3,600-second interchange fixture; daily fleet schedule and charger parameters are an explicit new adaptation layer, not a claim about the upstream fixture.",
            "Fleet/day populations are deterministic weather-shock days; no independent empirical sample or statistical generalization.",
            "Link delay is a fixed integer-hour age, not a network protocol simulation.",
        ],
    }


def run_experiment(years: tuple) -> list[dict[str, Any]]:
    rows = []
    for variant in VARIANTS:
        for year in years:
            for day in range(DAYS_PER_YEAR):
                metrics = run_day(year, day, variant)
                row = {
                    "variant": variant["label"],
                    "family": variant["family"],
                    "e_to_t_link": variant["e_to_t_link"],
                    "t_to_e_link": variant["t_to_e_link"],
                    "delay_hours": variant["delay_hours"],
                    "year_index": year.index,
                    "day_index": day,
                }
                for key in METRICS:
                    row[key] = round(float(metrics[key]), 9) if key != "max_chargers_used" else metrics[key]
                rows.append(row)
    return rows


def _mean(values: list[float]) -> float:
    return round(statistics.fmean(values), 9)


def _sum(values: list[float]) -> float:
    return round(sum(values), 9)


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_variant: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_variant[row["variant"]].append(row)
    variants: dict[str, Any] = {}
    lookup: dict[str, dict[tuple[int, int], dict[str, Any]]] = {}
    for variant in VARIANTS:
        label = variant["label"]
        data = by_variant[label]
        if len(data) != len(HELD_OUT_YEARS) * DAYS_PER_YEAR:
            raise AssertionError(f"Incomplete days for {label}")
        lookup[label] = {(row["year_index"], row["day_index"]): row for row in data}
        by_year = {}
        for year_index in HELD_OUT_YEARS:
            year_rows = [row for row in data if row["year_index"] == year_index]
            by_year[str(year_index)] = {
                "days": len(year_rows),
                "mean_peak_kw": _mean([row["peak_kw"] for row in year_rows]),
                "mean_energy_cost_eur": _mean([row["energy_cost_eur"] for row in year_rows]),
                "total_missed_trips": int(sum(row["missed_trips_total"] for row in year_rows)),
                "total_waiting_person_hours": _sum([row["waiting_person_hours_total"] for row in year_rows]),
                "total_unresolved_passengers": int(sum(row["unresolved_passengers_total"] for row in year_rows)),
            }
        total_wait_A = sum(row["waiting_person_hours_A"] for row in data)
        total_wait_B = sum(row["waiting_person_hours_B"] for row in data)
        demand_A = sum(row["demand_passengers_A"] for row in data)
        demand_B = sum(row["demand_passengers_B"] for row in data)
        variants[label] = {
            "role": variant["role"],
            "family": variant["family"],
            "e_to_t_link": variant["e_to_t_link"],
            "t_to_e_link": variant["t_to_e_link"],
            "delay_hours": variant["delay_hours"],
            "days": len(data),
            "mean": {
                "peak_kw": _mean([row["peak_kw"] for row in data]),
                "energy_cost_eur": _mean([row["energy_cost_eur"] for row in data]),
                "grid_import_kwh": _mean([row["grid_import_kwh"] for row in data]),
                "missed_trips_total": _mean([row["missed_trips_total"] for row in data]),
                "waiting_person_hours_total": _mean([row["waiting_person_hours_total"] for row in data]),
                "waiting_person_hours_A": _mean([row["waiting_person_hours_A"] for row in data]),
                "waiting_person_hours_B": _mean([row["waiting_person_hours_B"] for row in data]),
                "unresolved_passengers_total": _mean([row["unresolved_passengers_total"] for row in data]),
                "battery_spill_kwh": _mean([row["battery_spill_kwh"] for row in data]),
            },
            "by_year": by_year,
            "totals": {
                "days": len(data),
                "missed_trips_total": int(sum(row["missed_trips_total"] for row in data)),
                "missed_trips_A": int(sum(row["missed_trips_A"] for row in data)),
                "missed_trips_B": int(sum(row["missed_trips_B"] for row in data)),
                "days_with_missed_trips": int(sum(row["missed_trips_total"] > 0 for row in data)),
                "waiting_person_hours_total": round(total_wait_A + total_wait_B, 9),
                "waiting_person_hours_A": round(total_wait_A, 9),
                "waiting_person_hours_B": round(total_wait_B, 9),
                "unresolved_passengers_total": int(sum(row["unresolved_passengers_total"] for row in data)),
                "served_passengers_total": int(sum(row["served_passengers_total"] for row in data)),
                "demand_passengers_total": int(sum(row["demand_passengers_total"] for row in data)),
                "route_A_waiting_minutes_per_passenger": round(60.0 * total_wait_A / demand_A, 9),
                "route_B_waiting_minutes_per_passenger": round(60.0 * total_wait_B / demand_B, 9),
                "route_B_minus_A_waiting_minutes_per_passenger": round(
                    60.0 * total_wait_B / demand_B - 60.0 * total_wait_A / demand_A, 9
                ),
                "max_chargers_used": max(row["max_chargers_used"] for row in data),
                "max_energy_balance_error": max(row["energy_balance_max_error"] for row in data),
            },
        }

    pairwise = {}
    for left, right in (
        ("routed-both-delay0", "separate-no-links"),
        ("routed-both-delay2", "separate-no-links"),
        ("routed-both-delay4", "separate-no-links"),
        ("centralized-full-info", "separate-no-links"),
        ("centralized-full-info", "routed-both-delay0"),
    ):
        metrics = {}
        for metric in PAIR_METRICS:
            diffs = [
                lookup[left][key][metric] - lookup[right][key][metric]
                for key in sorted(lookup[left])
            ]
            metrics[metric] = {
                "mean_difference_left_minus_right": _mean(diffs),
                "by_year": {
                    str(year): _mean(
                        [
                            lookup[left][(year, day)][metric] - lookup[right][(year, day)][metric]
                            for day in range(DAYS_PER_YEAR)
                        ]
                    )
                    for year in HELD_OUT_YEARS
                },
                "days_left_lower": sum(value < -1e-9 for value in diffs),
                "days_left_higher": sum(value > 1e-9 for value in diffs),
                "days_tied": sum(abs(value) <= 1e-9 for value in diffs),
            }
        pairwise[f"{left}_minus_{right}"] = metrics

    max_residual = max(row["energy_balance_max_error"] for row in rows)
    max_chargers = max(row["max_chargers_used"] for row in rows)
    gate = {
        "day_runs": len(rows),
        "expected_day_runs": len(VARIANTS) * len(HELD_OUT_YEARS) * DAYS_PER_YEAR,
        "held_out_years": list(HELD_OUT_YEARS),
        "all_energy_balances_ok": max_residual < 1e-8,
        "max_energy_balance_error": max_residual,
        "charger_cap_respected": max_chargers <= CHARGER_COUNT,
        "max_chargers_used": max_chargers,
        "all_day_metrics_finite": all(
            all(isinstance(row[key], (int, float)) for key in METRICS) for row in rows
        ),
        "pilot_gate_satisfied": (
            len(rows) == len(VARIANTS) * len(HELD_OUT_YEARS) * DAYS_PER_YEAR
            and max_residual < 1e-8
            and max_chargers <= CHARGER_COUNT
        ),
    }
    return {
        "schema": "coupled-city-pilot-analysis/v1",
        "unit_of_analysis": "service day inside three held-out 8,760-hour CityLearn year blocks (1,095 days per variant); descriptive deterministic pilot",
        "variants": variants,
        "pairwise": pairwise,
        "gate_checks": gate,
    }


def make_sample_trace(years: tuple) -> dict[str, Any]:
    year = next(y for y in years if y.index == SAMPLE_YEAR)
    output = {
        "schema": "coupled-city-sample-trace/v1",
        "sample_year": SAMPLE_YEAR,
        "sample_day": SAMPLE_DAY,
        "clock_hours": list(range(24)),
        "units": "kWh electric per hour step; kW hourly average; queues in passengers; passenger-hours cumulative",
        "note": "Full-truth evaluator documentation trace for one day; policies saw only their own observations and any messages declared for their variant.",
        "variants": {},
    }
    for variant in VARIANTS:
        result = run_day(year, SAMPLE_DAY, variant, record_trace=True)
        output["variants"][variant["label"]] = {
            "family": variant["family"],
            "link_configuration": {
                "e_to_t": variant["e_to_t_link"],
                "t_to_e": variant["t_to_e_link"],
                "delay_hours": variant["delay_hours"],
            },
            "metrics": {key: round(float(result[key]), 9) for key in METRICS},
            "messages": result["messages"],
            "trace": result["trace"],
        }
    return output


def write_report(path: Path, analysis: dict[str, Any]) -> None:
    gate = analysis["gate_checks"]
    lines = [
        "# The city as coupled infrastructure pilot",
        "",
        "Local exploratory two-system co-simulation for GNN Research Study 30: pinned CityLearn 2021 two-building community energy and a Study 09-derived electric bus depot. No remote write or public release occurred.",
        "",
        "## Gate checks",
        "",
        f"- Day runs: **{gate['day_runs']}** (7 variants x 3 held-out years x 365 days); expected **{gate['expected_day_runs']}**.",
        f"- All energy balances close: **{gate['all_energy_balances_ok']}**; max residual **{gate['max_energy_balance_error']:.3e}**.",
        f"- Charger cap respected: **{gate['charger_cap_respected']}** (max chargers used **{gate['max_chargers_used']}** of {CHARGER_COUNT}).",
        f"- Held-out years: **{gate['held_out_years']}**; all metrics finite: **{gate['all_day_metrics_finite']}**.",
        "",
        "## Variant comparison (mean per service day over 1,095 days; totals where noted)",
        "",
        "| Variant | Peak kW | Cost EUR | Missed trips total | Days missed | Waiting p-h/day | Unresolved total | Route A wait min/pax | Route B wait min/pax |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    order = [item["label"] for item in VARIANTS]
    for label in order:
        record = analysis["variants"][label]
        mean = record["mean"]
        totals = record["totals"]
        lines.append(
            f"| {label} | {mean['peak_kw']:.2f} | {mean['energy_cost_eur']:.1f} | "
            f"{totals['missed_trips_total']} | {totals['days_with_missed_trips']} | "
            f"{mean['waiting_person_hours_total']:.2f} | {totals['unresolved_passengers_total']} | "
            f"{totals['route_A_waiting_minutes_per_passenger']:.3f} | "
            f"{totals['route_B_waiting_minutes_per_passenger']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Paired link/scheduler effects (left minus right; mean across 1,095 days)",
            "",
            "| Pair | Peak kW | Energy cost EUR | Missed trips | Waiting p-h | Unresolved pax | Route B wait min/pax | Days left lower (missed) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for pair in (
        "routed-both-delay0_minus_separate-no-links",
        "routed-both-delay2_minus_separate-no-links",
        "routed-both-delay4_minus_separate-no-links",
        "centralized-full-info_minus_separate-no-links",
        "centralized-full-info_minus_routed-both-delay0",
    ):
        metrics = analysis["pairwise"][pair]
        lines.append(
            f"| {pair} | {metrics['peak_kw']['mean_difference_left_minus_right']:+.2f} | "
            f"{metrics['energy_cost_eur']['mean_difference_left_minus_right']:+.1f} | "
            f"{metrics['missed_trips_total']['mean_difference_left_minus_right']:+.3f} | "
            f"{metrics['waiting_person_hours_total']['mean_difference_left_minus_right']:+.3f} | "
            f"{metrics['unresolved_passengers_total']['mean_difference_left_minus_right']:+.3f} | "
            f"{metrics['waiting_minutes_per_passenger_B']['mean_difference_left_minus_right']:+.3f} | "
            f"{metrics['missed_trips_total']['days_left_lower']} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "The Study 09 upstream models a 3,600-second interchange; the daily route/charger layer is a new explicit adaptation using its two routes, three buses per route and twenty-seat capacity. The energy profile uses pinned CityLearn two-building data and a shared battery. All variants receive the same weather/travel shocks, feasible action bounds and service-day clock. Message delay is integer-hour staleness; central uses current coupled state without messages. Results are a deterministic three-year local stress test, not a citywide or deployment claim.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def generate_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=False)
    receipt, years = load_data()
    protocol = collect_protocol()
    rows = run_experiment(years)
    analysis = summarize(rows)
    sample = make_sample_trace(years)
    write_json(out_dir / "protocol.json", protocol)
    write_json(out_dir / "day-results.json", rows)
    write_json(out_dir / "analysis.json", analysis)
    write_report(out_dir / "report.md", analysis)
    write_json(out_dir / "sample-trace.json", sample)
    manifest_files = {}
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            manifest_files[path.relative_to(out_dir).as_posix()] = {
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
    code_files = {
        path.name: sha256_file(path) for path in sorted((ROOT / "city_study").glob("*.py"))
    }
    manifest = {
        "schema": "coupled-city-manifest/v1",
        "created_by": "city_study.study",
        "source_manifest_sha256": sha256_file(ROOT / "data" / "source.json"),
        "evidence_files": manifest_files,
        "code_files": code_files,
    }
    write_json(out_dir / "manifest.json", manifest)


def verify_existing() -> dict[str, Any]:
    existing = EVIDENCE_DIR
    if not existing.is_dir():
        raise ValueError("Evidence directory is missing; run the study first")
    protocol = json.loads((existing / "protocol.json").read_text(encoding="utf-8"))
    if protocol["variants"] != list(VARIANTS):
        raise ValueError("Stored variants differ from current code")
    manifest = json.loads((existing / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["evidence_files"].items():
        if sha256_file(existing / relative) != expected["sha256"]:
            raise ValueError(f"Evidence file changed: {relative}")
    for name, digest in manifest["code_files"].items():
        if sha256_file(ROOT / "city_study" / name) != digest:
            raise ValueError(f"Code file changed: {name}")
    if sha256_file(ROOT / "data" / "source.json") != manifest["source_manifest_sha256"]:
        raise ValueError("Source manifest changed")
    with tempfile.TemporaryDirectory(prefix="coupled-city-replay-") as folder:
        replay_dir = Path(folder) / "evidence"
        generate_all(replay_dir)
        for relative in (
            "protocol.json",
            "day-results.json",
            "analysis.json",
            "report.md",
            "sample-trace.json",
        ):
            if (existing / relative).read_bytes() != (replay_dir / relative).read_bytes():
                raise ValueError(f"Replay mismatch: {relative}")
    return {
        "ok": True,
        "evidence_files_checked": len(manifest["evidence_files"]),
        "replayed_files": 5,
        "manifest_sha256": sha256_file(existing / "manifest.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="Generate evidence into a new output directory")
    run_parser.add_argument("--out", type=Path, default=EVIDENCE_DIR)
    sub.add_parser("verify", help="Verify hashes and deterministically replay all evidence")
    args = parser.parse_args()
    if args.command == "run":
        target = args.out.resolve()
        if target.exists():
            raise SystemExit(f"Refusing to overwrite existing evidence: {target}")
        generate_all(target)
        print(f"Wrote evidence to {target}")
    else:
        print(json.dumps(verify_existing(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
