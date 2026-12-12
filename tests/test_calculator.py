"""Unit tests for the Crypto Profit Calculator. Run with: python -m unittest -v"""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import calculator  # noqa: E402
import main  # noqa: E402

D = Decimal


class CalculateTradeTests(unittest.TestCase):
    def test_profit_without_fees(self):
        r = calculator.calculate_trade(100, 120, 2, fee_rate=0, tax_rate=0.02)
        self.assertEqual(r.gross_profit, D("40"))
        self.assertEqual(r.tax, D("0.80"))
        self.assertEqual(r.net_profit, D("39.20"))
        self.assertTrue(r.is_profit)

    def test_loss_is_not_taxed(self):
        # The original version returned -98 here: the loss shrank because "tax" was subtracted.
        r = calculator.calculate_trade(100, 50, 2, fee_rate=0, tax_rate=0.02)
        self.assertEqual(r.tax, 0)
        self.assertEqual(r.net_profit, D("-100"))
        self.assertFalse(r.is_profit)

    def test_fees_on_both_sides(self):
        r = calculator.calculate_trade(100, 120, 1, fee_rate=0.01, tax_rate=0)
        self.assertEqual(r.cost, D("101.00"))       # 100 + 1 % buy fee
        self.assertEqual(r.proceeds, D("118.80"))   # 120 - 1 % sell fee
        self.assertEqual(r.fees, D("2.20"))
        self.assertEqual(r.net_profit, D("17.80"))

    def test_fees_can_turn_flat_trade_into_loss(self):
        r = calculator.calculate_trade(100, 100, 1, fee_rate=0.001, tax_rate=0.02)
        self.assertLess(r.net_profit, 0)
        self.assertEqual(r.tax, 0)

    def test_roi(self):
        r = calculator.calculate_trade(100, 150, 1, fee_rate=0, tax_rate=0)
        self.assertEqual(r.roi_percent, D("50"))

    def test_break_even_price_gives_zero_profit(self):
        r = calculator.calculate_trade(60000, 61000, 0.5, fee_rate=0.001, tax_rate=0.02)
        check = calculator.calculate_trade(60000, r.break_even_price, 0.5, fee_rate=0.001, tax_rate=0.02)
        self.assertAlmostEqual(float(check.net_profit), 0, places=8)

    def test_decimal_precision(self):
        # With floats, (0.3 - 0.1) * 3 = 0.6000000000000001
        r = calculator.calculate_trade("0.1", "0.3", 3, fee_rate=0, tax_rate=0)
        self.assertEqual(r.net_profit, D("0.6"))

    def test_accepts_strings_and_floats(self):
        r = calculator.calculate_trade("100", 110.5, "1", fee_rate=0, tax_rate=0)
        self.assertEqual(r.net_profit, D("10.5"))


class ValidationTests(unittest.TestCase):
    def test_rejects_bad_values(self):
        bad_calls = [
            dict(buy_price=0, sell_price=10, amount=1),
            dict(buy_price=-5, sell_price=10, amount=1),
            dict(buy_price=10, sell_price=-1, amount=1),
            dict(buy_price=10, sell_price=10, amount=0),
            dict(buy_price="abc", sell_price=10, amount=1),
            dict(buy_price="nan", sell_price=10, amount=1),
            dict(buy_price=10, sell_price=10, amount=1, fee_rate=1),
            dict(buy_price=10, sell_price=10, amount=1, tax_rate=-0.1),
        ]
        for kwargs in bad_calls:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                calculator.calculate_trade(**kwargs)


class RequiredSellPriceTests(unittest.TestCase):
    def test_reaches_target_profit(self):
        price = calculator.required_sell_price(60000, 0.5, 1000, fee_rate=0.001, tax_rate=0.02)
        r = calculator.calculate_trade(60000, price, 0.5, fee_rate=0.001, tax_rate=0.02)
        self.assertAlmostEqual(float(r.net_profit), 1000, places=6)

    def test_zero_target_is_break_even(self):
        price = calculator.required_sell_price(100, 1, 0, fee_rate=0.001, tax_rate=0.02)
        r = calculator.calculate_trade(100, 120, 1, fee_rate=0.001, tax_rate=0.02)
        self.assertAlmostEqual(float(price), float(r.break_even_price), places=8)

    def test_negative_target_rejected(self):
        with self.assertRaises(ValueError):
            calculator.required_sell_price(100, 1, -5)


class BackwardCompatibilityTests(unittest.TestCase):
    def test_old_function_profit(self):
        self.assertAlmostEqual(calculator.calculate_profit_with_tax(100, 120, 2), 39.2)

    def test_old_function_loss_fixed(self):
        self.assertAlmostEqual(calculator.calculate_profit_with_tax(100, 50, 2), -100.0)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main.main(list(args))
        return code, out.getvalue()

    def test_profit_report(self):
        code, out = self.run_cli("--buy", "100", "--sell", "120", "--amount", "2", "--fee", "0", "--tax", "2")
        self.assertEqual(code, 0)
        self.assertIn("PROFIT", out)
        self.assertIn("+39.20", out)

    def test_loss_report(self):
        code, out = self.run_cli("--buy", "100", "--sell", "50", "--amount", "2", "--fee", "0")
        self.assertEqual(code, 0)
        self.assertIn("LOSS", out)
        self.assertIn("-100.00", out)

    def test_target_only(self):
        code, out = self.run_cli("--buy", "100", "--amount", "1", "--fee", "0", "--tax", "0", "--target", "50")
        self.assertEqual(code, 0)
        self.assertIn("sell at 150.00", out)

    def test_missing_sell_and_target(self):
        code, out = self.run_cli("--buy", "100", "--amount", "1")
        self.assertEqual(code, 1)
        self.assertIn("[ERROR]", out)

    def test_invalid_number(self):
        code, out = self.run_cli("--buy", "abc", "--sell", "1", "--amount", "1")
        self.assertEqual(code, 1)
        self.assertIn("must be a number", out)


if __name__ == "__main__":
    unittest.main()
