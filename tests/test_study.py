import unittest

from city_study.config import (
    CHARGER_COUNT,
    DAYS_PER_YEAR,
    HELD_OUT_YEARS,
    SAMPLE_DAY,
    SAMPLE_YEAR,
    VARIANTS,
)
from city_study.data import load_data
from city_study.study import (
    collect_protocol,
    make_sample_trace,
    run_experiment,
    summarize,
)


class CoupledStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt, cls.years = load_data()

    def test_protocol_shared_clock_units_messages(self):
        protocol = collect_protocol()
        self.assertEqual(protocol["shared_clock"]["hours_per_day"], 24)
        self.assertEqual(protocol["shared_clock"]["days_per_year"], 365)
        self.assertEqual(protocol["shared_clock"]["held_out_citylearn_years"], list(HELD_OUT_YEARS))
        self.assertEqual(set(protocol["units"]), {"time", "electric_energy", "electric_power", "seats", "waiting", "cost"})
        self.assertEqual(len(protocol["variants"]), len(VARIANTS))
        self.assertIn("delay_rule", protocol["message_contract"])
        self.assertIn("energy->transit", protocol["message_contract"])
        self.assertIn("transit->energy", protocol["message_contract"])
        self.assertIn("not a claim about the upstream fixture", " ".join(protocol["limitations"]))

    def test_sample_trace_clock_messages_and_delay(self):
        trace = make_sample_trace(self.years)
        self.assertEqual(trace["sample_year"], SAMPLE_YEAR)
        self.assertEqual(trace["sample_day"], SAMPLE_DAY)
        self.assertEqual(set(trace["variants"]), {v["label"] for v in VARIANTS})
        for label, record in trace["variants"].items():
            self.assertEqual(len(record["trace"]), 24)
            self.assertEqual(len(record["messages"]), record["metrics"]["messages_delivered"])
            delay = record["link_configuration"]["delay_hours"]
            for message in record["messages"]:
                self.assertEqual(message["received_hour"] - message["issued_hour"], delay)
                self.assertGreaterEqual(message["issued_hour"], 0)
                self.assertLessEqual(message["received_hour"], 23)
            if not record["link_configuration"]["e_to_t"] and not record["link_configuration"]["t_to_e"]:
                self.assertEqual(record["messages"], [])

    def test_full_experiment_gate_and_summary(self):
        rows = run_experiment(self.years)
        self.assertEqual(len(rows), len(VARIANTS) * len(HELD_OUT_YEARS) * DAYS_PER_YEAR)
        analysis = summarize(rows)
        gate = analysis["gate_checks"]
        self.assertEqual(gate["day_runs"], 7665)
        self.assertTrue(gate["all_energy_balances_ok"])
        self.assertTrue(gate["charger_cap_respected"])
        self.assertTrue(gate["pilot_gate_satisfied"])
        self.assertLessEqual(gate["max_chargers_used"], CHARGER_COUNT)
        self.assertEqual(len(analysis["variants"]), len(VARIANTS))
        separate = analysis["variants"]["separate-no-links"]["totals"]
        routed = analysis["variants"]["routed-both-delay0"]["totals"]
        central = analysis["variants"]["centralized-full-info"]["totals"]
        self.assertGreater(separate["missed_trips_total"], 0)
        self.assertLess(routed["missed_trips_total"], separate["missed_trips_total"])
        self.assertLess(central["missed_trips_total"], separate["missed_trips_total"])
        self.assertLess(central["missed_trips_total"], routed["missed_trips_total"])
        for variant in analysis["variants"].values():
            self.assertEqual(variant["totals"]["days"], 1095)
            self.assertIn("route_A_waiting_minutes_per_passenger", variant["totals"])
            self.assertIn("route_B_minus_A_waiting_minutes_per_passenger", variant["totals"])
        self.assertIn(
            "centralized-full-info_minus_separate-no-links", analysis["pairwise"]
        )


if __name__ == "__main__":
    unittest.main()
