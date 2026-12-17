from decimal import Decimal, localcontext
import json
from pathlib import Path
import unittest

from ipo_intelligence.calculations import compare_exits, size_position
from ipo_intelligence.domain import ValidationError


ROOT = Path(__file__).resolve().parents[1]


class SizingTests(unittest.TestCase):
    def setUp(self):
        self.inputs = json.loads((ROOT / "examples/sizing.synthetic.json").read_text())

    def size(self, **changes):
        return size_position(**{**self.inputs, **changes})

    def test_exact_synthetic_case(self):
        result = self.size()
        self.assertEqual(result["quantity"], 90)
        self.assertEqual(result["lots"], 9)
        self.assertEqual(Decimal(result["cash_required_with_cost_reserve"]), Decimal("9100"))
        self.assertEqual(Decimal(result["hypothetical_loss_at_stop_with_cost"]), Decimal("1000"))

    def test_unaffordable_lot_and_fees(self):
        result = self.size(capital="10")
        self.assertEqual(result["quantity"], 0)
        self.assertEqual(result["cost_reserve"], "0")
        self.assertEqual(result["status"], "NO_AFFORDABLE_LOT")
        self.assertEqual(result["cash_remaining_after_reserve"], "10")

    def test_cost_can_use_entire_loss_budget(self):
        self.assertEqual(self.size(estimated_round_trip_cost="1000")["quantity"], 0)

    def test_exact_cash_boundary(self):
        result = self.size(capital="10000", allocation_fraction="1", risk_fraction="1",
                           estimated_round_trip_cost="0")
        self.assertEqual(result["quantity"], 100)
        self.assertEqual(Decimal(result["cash_remaining_after_reserve"]), Decimal(0))

    def test_smaller_risk_budget_limits_lots(self):
        self.assertEqual(self.size(risk_fraction="0.005")["quantity"], 40)

    def test_sizing_invariants_over_variable_capital(self):
        for capital in ("1", "1000", "10000", "100000", "1234567.89"):
            for lot in (1, 10, 500):
                for cost in ("0", "10", "101.25"):
                    with self.subTest(capital=capital, lot=lot, cost=cost):
                        result = self.size(capital=capital, lot_size=lot,
                                           estimated_round_trip_cost=cost)
                        self.assertEqual(result["quantity"] % lot, 0)
                        self.assertLessEqual(
                            Decimal(result["cash_required_with_cost_reserve"]),
                            Decimal(result["cash_budget"])
                        )
                        self.assertLessEqual(
                            Decimal(result["hypothetical_loss_at_stop_with_cost"]),
                            Decimal(result["loss_budget"])
                        )
                        self.assertGreaterEqual(
                            Decimal(result["cash_remaining_after_reserve"]), 0
                        )

    def test_invalid_sizing_inputs(self):
        for changes in (
            {"capital": "0"}, {"capital": 1000}, {"entry_price": "NaN"},
            {"stop_price": "100"}, {"stop_price": "101"}, {"stop_price": "0"},
            {"allocation_fraction": "1.01"}, {"allocation_fraction": "0"},
            {"risk_fraction": "-0.1"}, {"risk_fraction": "2"},
            {"lot_size": True}, {"lot_size": 1.5}, {"estimated_round_trip_cost": "-1"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                self.size(**changes)

    def test_calculations_isolate_decimal_precision(self):
        expected = self.size()
        with localcontext() as context:
            context.prec = 6
            self.assertEqual(self.size(), expected)


class ExitTests(unittest.TestCase):
    def setUp(self):
        self.inputs = json.loads((ROOT / "examples/exits.synthetic.json").read_text())

    def compare(self, **changes):
        return compare_exits(**{**self.inputs, **changes})

    def path(self, prices):
        return [
            {"at": f"2026-01-01T{10 + index:02}:00:00+05:30", "price": price}
            for index, price in enumerate(prices)
        ]

    def test_all_four_synthetic_strategies(self):
        result = self.compare()
        strategies = result["strategies"]
        self.assertEqual(set(strategies),
                         {"FIRST_OBSERVATION", "END_OF_WINDOW", "TARGET_AND_STOP", "TRAILING_STOP"})
        self.assertEqual(strategies["FIRST_OBSERVATION"]["net_pnl"], "40")
        self.assertEqual(strategies["END_OF_WINDOW"]["net_pnl"], "-60")
        self.assertEqual(strategies["TARGET_AND_STOP"]["net_pnl"], "210")
        self.assertEqual(strategies["TARGET_AND_STOP"]["observed_exit_price"], "122")
        self.assertEqual(strategies["TRAILING_STOP"]["observed_exit_price"], "108")
        self.assertEqual(result["classification"], "ASSUMPTION_SCENARIO")
        self.assertNotIn("best_strategy", result)

    def test_gap_exit_is_observed_price_not_stop(self):
        result = self.compare(observations=self.path(["85", "125"]))
        exit = result["strategies"]["TARGET_AND_STOP"]
        self.assertEqual(exit["observed_exit_price"], "85")
        self.assertEqual(exit["reason"], "STOP_OBSERVED")
        self.assertEqual(exit["net_pnl"], "-160")

    def test_first_trigger_wins_without_hindsight(self):
        result = self.compare(observations=self.path(["121", "80", "150"]))
        self.assertEqual(result["strategies"]["TARGET_AND_STOP"]["observed_exit_price"], "121")

    def test_trailing_peak_is_not_future_peak(self):
        result = self.compare(observations=self.path(["105", "100", "140"]))
        self.assertEqual(result["strategies"]["TRAILING_STOP"]["reason"], "END_OF_WINDOW")
        self.assertEqual(result["strategies"]["TRAILING_STOP"]["observed_exit_price"], "140")

    def test_target_and_stop_exact_boundary(self):
        for price, reason in (("120", "TARGET_OBSERVED"), ("90", "STOP_OBSERVED")):
            with self.subTest(price=price):
                result = self.compare(observations=self.path([price]))
                self.assertEqual(result["strategies"]["TARGET_AND_STOP"]["reason"], reason)

    def test_target_can_change_as_explicit_assumption(self):
        low = self.compare(target_fraction="0.04")
        high = self.compare(target_fraction="0.30")
        self.assertEqual(low["strategies"]["TARGET_AND_STOP"]["observed_exit_price"], "105")
        self.assertEqual(high["strategies"]["TARGET_AND_STOP"]["reason"], "END_OF_WINDOW")

    def test_cost_deducted_once(self):
        result = self.compare(observations=self.path(["100"]), estimated_round_trip_cost="1.25")
        for strategy in result["strategies"].values():
            self.assertEqual(strategy["net_pnl"], "-1.25")
            self.assertEqual(Decimal(strategy["net_return_fraction_on_entry_notional"]),
                             Decimal("-0.00125"))

    def test_reject_duplicate_unsorted_preentry_and_naive_observations(self):
        paths = [
            [], [{"at": "2026-01-01T08:00:00+05:30", "price": "100"}],
            [{"at": self.inputs["entry_at"], "price": "100"}],
            [{"at": "2026-01-01T10:00:00", "price": "100"}],
            self.path(["100"]) * 2,
            list(reversed(self.path(["100", "101"]))),
            [{"at": "2026-01-01T10:00:00Z", "price": "100", "extra": 1}],
            [{"at": "2026-01-01T10:00:00Z", "price": 100.0}],
            [{"at": "2026-01-01T10:00:00Z", "price": "-1"}],
        ]
        for path in paths:
            with self.subTest(path=path), self.assertRaises(ValidationError):
                self.compare(observations=path)

    def test_bad_scenario_parameters(self):
        for changes in ({"target_fraction": "0"}, {"target_fraction": "11"},
                        {"stop_fraction": "1"}, {"trailing_fraction": "1"},
                        {"quantity": 0}, {"quantity": True},
                        {"estimated_round_trip_cost": "-1"}, {"entry_at": "bad"}):
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                self.compare(**changes)

    def test_results_do_not_depend_on_global_precision(self):
        expected = self.compare()
        with localcontext() as context:
            context.prec = 6
            self.assertEqual(self.compare(), expected)
