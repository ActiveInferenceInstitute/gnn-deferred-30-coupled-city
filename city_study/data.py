"""Load and pin CityLearn energy profiles plus Study 09 transit artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

from .config import DAYS_PER_YEAR, HELD_OUT_YEARS, HOURS_PER_DAY

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data"
CITY_DIR = DATA_ROOT / "citylearn_v3.8.4_challenge_2021"
TRANSIT_DIR = DATA_ROOT / "transit09"
MANIFEST_PATH = DATA_ROOT / "source.json"
ROWS = 35040
HOURS_PER_YEAR = 8760


@dataclass(frozen=True)
class YearCoupledData:
    index: int
    temperature: tuple[float, ...]
    building_base_kwh: tuple[float, ...]
    pv_kwh: tuple[float, ...]
    relative_forecast_error: tuple[float, ...]

    def day_slice(self, day_index: int) -> tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]]:
        start = day_index * HOURS_PER_DAY
        end = start + HOURS_PER_DAY
        return (
            self.temperature[start:end],
            self.building_base_kwh[start:end],
            self.pv_kwh[start:end],
        )


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_manifest(path: Path = MANIFEST_PATH, root: Path = ROOT) -> dict[str, str]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    hashes = {}
    for row in manifest["files"]:
        target = root / row["source_path"]
        if not target.is_file() or target.is_symlink():
            raise ValueError(f"Missing pinned source file: {row['source_path']}")
        actual = sha256_file(target)
        if actual != row["sha256"] or target.stat().st_size != row["bytes"]:
            raise ValueError(f"Source file changed: {row['source_path']}")
        hashes[row["source_path"]] = actual
    return hashes


def raw_manifest_receipt() -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    hashes = verify_manifest()
    return {
        "manifest": str(MANIFEST_PATH.relative_to(ROOT)),
        "manifest_sha256": sha256_file(MANIFEST_PATH),
        "sources": manifest["sources"],
        "files": hashes,
    }


def _csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError(f"Missing header {path.name}")
        rows = list(reader)
    if len(rows) != ROWS:
        raise ValueError(f"{path.name} rows={len(rows)} expected={ROWS}")
    return rows


def _cop(outdoor: float, efficiency: float, target: float) -> float:
    denominator = outdoor - target
    if denominator == 0:
        return 20.0
    value = efficiency * (target + 273.15) / denominator
    return 20.0 if value < 0.0 or value > 20.0 else value


def load_data() -> tuple[dict, tuple[YearCoupledData, ...]]:
    receipt = raw_manifest_receipt()
    schema = json.loads((CITY_DIR / "schema.json").read_text(encoding="utf-8"))
    if schema.get("seconds_per_time_step") != 3600.0 or schema.get("simulation_end_time_step") != ROWS - 1:
        raise ValueError("Unexpected CityLearn time grid")
    weather = _csv_rows(CITY_DIR / "weather.csv")
    buildings = {name: _csv_rows(CITY_DIR / f"{name}.csv") for name in ("Building_1", "Building_2")}
    hours = [int(row["hour"]) - 1 for row in buildings["Building_1"]]
    if hours[:24] != list(range(24)) or hours[-24:] != list(range(24)):
        raise ValueError("Unexpected hour sequence")
    base_series: list[float] = []
    pv_series: list[float] = []
    for index in range(ROWS):
        outdoor = float(weather[index]["outdoor_dry_bulb_temperature"])
        demand = 0.0
        pv_total = 0.0
        for name in ("Building_1", "Building_2"):
            config = schema["buildings"][name]
            cooling = config["cooling_device"]["attributes"]
            heating = config.get("heating_device", {}).get("attributes") or {}
            dhw = config["dhw_device"]["attributes"]
            pv = config.get("pv", {}).get("attributes") or {}
            row = buildings[name][index]
            cool_e = float(row["cooling_demand"]) / _cop(
                outdoor, float(cooling["efficiency"]), float(cooling["target_cooling_temperature"])
            ) if float(row["cooling_demand"]) else 0.0
            if float(row["heating_demand"]):
                heat_target = float(heating.get("target_heating_temperature", 45.0))
                denominator = heat_target - outdoor
                cop_heat = 20.0 if denominator == 0 else float(heating.get("efficiency", 0.2)) * (heat_target + 273.15) / denominator
                cop_heat = max(0.0, min(20.0, cop_heat))
                heat_e = float(row["heating_demand"]) / cop_heat if cop_heat else 0.0
            else:
                heat_e = 0.0
            base = float(row["non_shiftable_load"]) + float(row["dhw_demand"]) / float(dhw["efficiency"]) + heat_e
            pv_nominal = float(pv.get("nominal_power", 0.0))
            pv_e = pv_nominal * float(row["solar_generation"]) / 1000.0 if pv_nominal else 0.0
            demand += base + cool_e
            pv_total += pv_e
        if not (math.isfinite(demand) and math.isfinite(pv_total)) or demand < -1e-9 or pv_total < -1e-9:
            raise ValueError("Invalid derived energy profile")
        base_series.append(max(0.0, demand))
        pv_series.append(max(0.0, pv_total))
    temperatures = [float(row["outdoor_dry_bulb_temperature"]) for row in weather]
    relative = [
        max(-0.5, min(0.5, (float(row["outdoor_dry_bulb_temperature_predicted_1"]) - temperatures[i]) / 10.0))
        for i, row in enumerate(weather)
    ]
    years = []
    for year_index in sorted(HELD_OUT_YEARS):
        start = year_index * HOURS_PER_YEAR
        end = start + HOURS_PER_YEAR
        years.append(
            YearCoupledData(
                index=year_index,
                temperature=tuple(temperatures[start:end]),
                building_base_kwh=tuple(base_series[start:end]),
                pv_kwh=tuple(pv_series[start:end]),
                relative_forecast_error=tuple(relative[start:end]),
            )
        )
    return receipt, tuple(years)
