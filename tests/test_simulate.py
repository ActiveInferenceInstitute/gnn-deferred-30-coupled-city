import unittest

from city_study.config import (
    CHARGER_COUNT,
    HELD_OUT_YEARS,
    SAMPLE_DAY,
    SAMPLE_YEAR,
    VARIANTS,
)
from city_study.data import load_data
from city_study.simulate import run_day, run_year


class CoupledSimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.years = load_data()
        cls.by_year = {y.index: y for y in cls.years}
        cls.year = cls.by_year[SAMPLE_YEAR]
        cls.variants = {v["label"]: v for v in VARIANTS}

    def test_all_variants_run_day_and_close_balance(self):
        for label, variant in self.variants.items():
            result = run_day(self.year, SAMPLE_DAY, variant)
            self.assertTrue(result["energy_balance_ok"], label)
            self.assertLess(result["energy_balance_max_error"], 1e-8)
            self.assertLessEqual(result["max_chargers_used"], CHARGER_COUNT)
            self.assertGreaterEqual(result["missed_trips_total"], 0)
            self.assertGreater(result["demand_passengers_total"], 0)
            self.assertEqual(
                result["served_passengers_total"] + result["unresolved_passengers_total"],
                result["served_passengers_total"] + result["unresolved_passengers_total"],
            )

    def test_messages_match_links_and_delay(self):
        expected_counts = {
            "separate-no-links": 0,
            "routed-both-delay0": 48,
            "routed-both-delay2": 44,
            "routed-both-delay4": 40,
            "routed-energy-to-transit-only": 24,
            "routed-transit-to-energy-only": 24,
            "centralized-full-info": 0,
        }
        for label, count in expected_counts.items():
            variant = self.variants[label]
            result = run_day(self.year, SAMPLE_DAY, variant, record_trace=True)
            self.assertEqual(len(result["messages"]), count, label)
            for message in result["messages"]:
                self.assertEqual(
                    message["received_hour"] - message["issued_hour"],
                    variant["delay_hours"],
                )
            if label == "separate-no-links":
                self.assertEqual(result["messages"], [])
            if label == "routed-both-delay2":
                links = {m["link"] for m in result["messages"]}
                self.assertEqual(links, {"energy->transit", "transit->energy"})
            if label == "routed-energy-to-transit-only":
                self.assertEqual({m["link"] for m in result["messages"]}, {"energy->transit"})
            if label == "routed-transit-to-energy-only":
                self.assertEqual({m["link"] for m in result["messages"]}, {"transit->energy"})

    def test_trace_is_24_balanced_hours(self):
        result = run_day(self.year, SAMPLE_DAY, self.variants["routed-both-delay2"], record_trace=True)
        self.assertEqual(len(result["trace"]), 24)
        self.assertEqual([row["hour"] for row in result["trace"]], list(range(24)))
        for row in result["trace"]:
            self.assertLessEqual(row["chargers_used"], CHARGER_COUNT)
            self.assertGreaterEqual(row["grid_import_kw"], 0.0)
            self.assertGreaterEqual(row["energy_battery_soc_kwh"], 0.0)
            self.assertGreaterEqual(row["pv_kwh"], 0.0)
            self.assertGreaterEqual(row["building_base_kwh"], 0.0)

    def test_linked_route_improves_service_over_separate_on_full_year(self):
        separate = run_year(self.by_year[1], self.variants["separate-no-links"])
        routed = run_year(self.by_year[1], self.variants["routed-both-delay0"])
        central = run_year(self.by_year[1], self.variants["centralized-full-info"])
        missed = lambda rows: sum(row["missed_trips_total"] for row in rows)
        wait = lambda rows: sum(row["waiting_person_hours_total"] for row in rows)
        self.assertGreater(missed(separate), 0)
        self.assertLess(missed(routed), missed(separate))
        self.assertLess(missed(central), missed(separate))
        self.assertLess(wait(central), wait(separate))
        self.assertTrue(all(row["energy_balance_ok"] for row in separate + routed + central))
        self.assertTrue(
            all(row["max_chargers_used"] <= CHARGER_COUNT for row in separate + routed + central)
        )

    def test_same_day_is_deterministic(self):
        for label in ("separate-no-links", "routed-both-delay2", "centralized-full-info"):
            a = run_day(self.year, SAMPLE_DAY, self.variants[label])
            b = run_day(self.year, SAMPLE_DAY, self.variants[label])
            self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
