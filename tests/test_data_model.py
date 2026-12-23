import json
import math
import unittest
from pathlib import Path

from city_study.config import (
    BUS_BATTERY_KWH,
    BUS_CHARGE_EFFICIENCY,
    BUS_CHARGE_POWER_KW,
    BUS_IDS,
    BUS_SCHEDULE,
    CHARGER_COUNT,
    DAYS_PER_YEAR,
    DEPARTURES_BY_HOUR,
    ENERGY_BATTERY_KWH,
    ENERGY_ETA,
    ENERGY_BATTERY_KW,
    FEEDER_LIMIT_KW,
    HELD_OUT_YEARS,
    ROUTES,
    SCHEDULE_HOURS,
    SEAT_CAPACITY,
    TRAVEL_SHOCK_DAYS,
    trip_energy,
)
from city_study.data import CITY_DIR, MANIFEST_PATH, load_data, raw_manifest_receipt
from city_study.model import (
    balance_residual,
    battery_rule,
    bus_can_charge,
    bus_charge_step,
    clamp_energy_battery,
    energy_account,
    next_energy_soc,
)


class DataAndModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt, cls.years = load_data()

    def test_manifest_pins_citylearn_and_transit09(self):
        self.assertEqual(len(self.receipt["files"]), 12)
        self.assertEqual(self.receipt["sources"]["citylearn"]["tag"], "v3.8.4")
        self.assertEqual(
            self.receipt["sources"]["transit09"]["commit"],
            "6a69456680f5e0d57e19bf5adbe032735a0c87de",
        )
        self.assertTrue((CITY_DIR / "weather.csv").is_file())
        domain = json.loads((Path(CITY_DIR.parent) / "transit09" / "domain.json").read_text())
        self.assertEqual(domain["id"], "09")
        self.assertEqual(domain["repository"], "gnn-domain-transit")

    def test_three_held_out_years_are_complete(self):
        self.assertEqual(tuple(y.index for y in self.years), HELD_OUT_YEARS)
        for year in self.years:
            self.assertEqual(len(year.temperature), 8760)
            self.assertEqual(len(year.building_base_kwh), 8760)
            self.assertEqual(len(year.pv_kwh), 8760)
            self.assertEqual(len(year.relative_forecast_error), 8760)
            self.assertTrue(all(v >= 0 for v in year.building_base_kwh))
            self.assertTrue(all(v >= 0 for v in year.pv_kwh))
            temp, base, pv = year.day_slice(0)
            self.assertEqual(len(temp), 24)
            self.assertEqual(len(base), 24)
            self.assertEqual(len(pv), 24)
        hashes = {
            json.dumps(
                [list(y.temperature), list(y.building_base_kwh), list(y.pv_kwh)]
            )
            for y in self.years
        }
        self.assertEqual(len(hashes), 3)

    def test_depot_schedule_matches_two_routes_three_buses(self):
        self.assertEqual(len(BUS_IDS), 6)
        self.assertEqual(len(ROUTES), 2)
        self.assertEqual(SEAT_CAPACITY, 20)
        self.assertEqual(CHARGER_COUNT, 3)
        self.assertEqual(SCHEDULE_HOURS, tuple(range(6, 22)))
        self.assertEqual(sum(len(v) for v in BUS_SCHEDULE.values()), 32)
        for route in ROUTES:
            route_trips = sum(1 for bus in BUS_IDS if bus[0] == route for _ in BUS_SCHEDULE[bus])
            self.assertEqual(route_trips, 16)
        for hour in range(24):
            self.assertEqual(len(DEPARTURES_BY_HOUR[hour]), 2 if 6 <= hour <= 21 else 0)

    def test_trip_energy_weather_and_shock(self):
        mild = trip_energy("A", 20.0, 1)[0]
        cold = trip_energy("A", 0.0, 1)[0]
        hot = trip_energy("A", 36.0, 1)[0]
        shock = trip_energy("A", 20.0, min(TRAVEL_SHOCK_DAYS))[0]
        self.assertGreater(cold, mild)
        self.assertGreater(hot, mild)
        self.assertGreater(shock, mild)
        self.assertLessEqual(trip_energy("A", -20.0, 1)[1], 1.35)
        self.assertGreaterEqual(trip_energy("A", 20.0, 1)[1], 1.0)

    def test_battery_rule_shaves_and_absorbs_surplus(self):
        self.assertLess(battery_rule(200.0, 0.0, 0.0, 100.0), 0.0)
        self.assertGreater(battery_rule(10.0, 50.0, 0.0, 50.0), 0.0)
        self.assertEqual(battery_rule(90.0, 0.0, 0.0, 100.0), 0.0)
        self.assertEqual(battery_rule(200.0, 0.0, 0.0, 0.0), 0.0)
        u = clamp_energy_battery(0.0, 1000.0)
        self.assertEqual(u, ENERGY_BATTERY_KW)
        u2 = clamp_energy_battery(0.0, -1000.0)
        self.assertEqual(u2, 0.0)
        self.assertEqual(clamp_energy_battery(ENERGY_BATTERY_KWH, 1000.0), 0.0)
        # Discharge is limited by available stored energy when that binds.
        u3 = battery_rule(250.0, 0.0, 0.0, 100.0)
        self.assertAlmostEqual(u3, -min(ENERGY_BATTERY_KW, 100.0 * ENERGY_ETA, 250.0 - 95.0))

    def test_energy_account_balances(self):
        cases = [
            (20.0, 45.0, 0.0, 0.0),
            (20.0, 45.0, 100.0, 0.0),
            (20.0, 45.0, 0.0, 50.0),
            (20.0, 45.0, 0.0, -50.0),
            (100.0, 135.0, 20.0, -115.0),
        ]
        for base, extra, pv, u in cases:
            grid, pv_used, discharge_used, spill = energy_account(base, extra, pv, u)
            self.assertLess(balance_residual(base, extra, pv, u, grid, pv_used, discharge_used), 1e-12)
            self.assertGreaterEqual(spill, 0.0)
            self.assertGreaterEqual(grid, 0.0)
        self.assertEqual(energy_account(20.0, 45.0, 100.0, 0.0)[0], 0.0)
        self.assertEqual(energy_account(100.0, 135.0, 20.0, -115.0)[0], 100.0)

    def test_bus_charge_step_and_soc_round_trip(self):
        grid, stored = bus_charge_step(0.0)
        self.assertAlmostEqual(grid, BUS_CHARGE_POWER_KW)
        self.assertAlmostEqual(stored, BUS_CHARGE_POWER_KW * BUS_CHARGE_EFFICIENCY)
        grid2, stored2 = bus_charge_step(BUS_BATTERY_KWH - 5.0)
        self.assertAlmostEqual(stored2, 5.0)
        self.assertAlmostEqual(grid2, 5.0 / BUS_CHARGE_EFFICIENCY)
        self.assertEqual(bus_charge_step(BUS_BATTERY_KWH), (0.0, 0.0))
        self.assertFalse(bus_can_charge(BUS_BATTERY_KWH))
        soc = next_energy_soc(0.0, 40.0)
        self.assertAlmostEqual(soc, 40.0 * ENERGY_ETA)
        with self.assertRaises(ValueError):
            next_energy_soc(ENERGY_BATTERY_KWH, 1000.0)
        self.assertLessEqual(next_energy_soc(ENERGY_BATTERY_KWH, 0.0), ENERGY_BATTERY_KWH)


if __name__ == "__main__":
    unittest.main()
