"""
Crypto Profit Calculator – command-line interface.

Usage:
    python main.py --buy 60000 --sell 65000 --amount 0.5
    python main.py --buy 60000 --sell 65000 --amount 0.5 --fee 0.1 --tax 2
    python main.py --buy 60000 --amount 0.5 --target 1000
    python main.py                # interactive mode, asks for each value
"""

from __future__ import annotations

import argparse
import sys
from decimal import Decimal

from calculator import (
    DEFAULT_FEE_RATE,
    DEFAULT_TAX_RATE,
    TradeResult,
    calculate_trade,
    money,
    required_sell_price,
    to_decimal,
)

WIDTH = 46


def percent_to_rate(value: str | None, default: Decimal, name: str) -> Decimal:
    """'0.1' (meaning 0.1 %) -> Decimal('0.001'). Empty input uses the default."""
    if value is None or str(value).strip() == "":
        return default
    return to_decimal(value, name) / 100


def pct(rate: Decimal) -> str:
    """Decimal('0.001') -> '0.1' (as a percent, without trailing zeros)."""
    return f"{(rate * 100).normalize():f}"


def fmt(value: Decimal, sign: bool = False) -> str:
    text = f"{money(value):,.2f}"
    return f"+{text}" if sign and value > 0 else text


def print_result(r: TradeResult, fee_rate: Decimal, tax_rate: Decimal) -> None:
    status = "PROFIT 🟢" if r.net_profit > 0 else "LOSS 🔴" if r.net_profit < 0 else "BREAK-EVEN ⚪"
    rows = [
        ("Buy price", fmt(r.buy_price)),
        ("Sell price", fmt(r.sell_price)),
        ("Amount", f"{r.amount.normalize():f}"),
        ("", ""),
        ("Total cost (incl. buy fee)", fmt(r.cost)),
        ("Proceeds (after sell fee)", fmt(r.proceeds)),
        (f"Exchange fees ({pct(fee_rate)} % × 2)", fmt(r.fees)),
        ("Profit before tax", fmt(r.gross_profit, sign=True)),
        (f"Tax ({pct(tax_rate)} %, profit only)", fmt(r.tax)),
        ("", ""),
        ("NET PROFIT", fmt(r.net_profit, sign=True)),
        ("Return on investment", f"{fmt(r.roi_percent, sign=True)} %"),
        ("Break-even sell price", fmt(r.break_even_price)),
    ]
    print("=" * WIDTH)
    print(f"  CRYPTO PROFIT CALCULATOR  |  {status}")
    print("=" * WIDTH)
    for label, value in rows:
        print(f"  {label:<28}{value:>16}" if label else "-" * WIDTH)
    print("=" * WIDTH)


def ask(prompt: str, required: bool = True) -> str | None:
    while True:
        answer = input(prompt).strip().replace(",", ".")
        if answer or not required:
            return answer or None
        print("  Please enter a value.")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate the net profit of a crypto trade after exchange fees and tax."
    )
    parser.add_argument("--buy", help="Buy price per coin")
    parser.add_argument("--sell", help="Sell price per coin")
    parser.add_argument("--amount", help="Number of coins")
    parser.add_argument("--fee", help=f"Exchange fee per side in %% (default: {pct(DEFAULT_FEE_RATE)})")
    parser.add_argument("--tax", help=f"Tax on profit in %% (default: {pct(DEFAULT_TAX_RATE)})")
    parser.add_argument("--target", help="Desired net profit: prints the sell price needed to reach it")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.buy is None and args.amount is None:
        print("Interactive mode. Press Enter to accept a default.\n")
        args.buy = ask("Buy price per coin: ")
        args.amount = ask("Amount of coins: ")
        args.sell = ask("Sell price per coin (empty = only show target/break-even): ", required=False)
        args.fee = ask(f"Exchange fee % [{pct(DEFAULT_FEE_RATE)}]: ", required=False)
        args.tax = ask(f"Tax on profit % [{pct(DEFAULT_TAX_RATE)}]: ", required=False)
        if args.sell is None:
            args.target = ask("Target net profit [0]: ", required=False) or "0"
        print()

    try:
        if args.buy is None or args.amount is None:
            raise ValueError("--buy and --amount are required.")
        if args.sell is None and args.target is None:
            raise ValueError("Give --sell to calculate profit, or --target to get the required sell price.")

        fee_rate = percent_to_rate(args.fee, DEFAULT_FEE_RATE, "fee")
        tax_rate = percent_to_rate(args.tax, DEFAULT_TAX_RATE, "tax")

        if args.sell is not None:
            result = calculate_trade(args.buy, args.sell, args.amount, fee_rate, tax_rate)
            print_result(result, fee_rate, tax_rate)

        if args.target is not None:
            price = required_sell_price(args.buy, args.amount, args.target, fee_rate, tax_rate)
            print(f"\n  ► To make a net profit of {fmt(to_decimal(args.target, 'target'))}, "
                  f"sell at {fmt(price)} or higher.")
    except ValueError as exc:
        print(f"[ERROR] {exc}")
        return 1

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        sys.exit(130)
