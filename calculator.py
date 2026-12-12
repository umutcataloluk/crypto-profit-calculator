"""
Core profit / loss calculations for a single crypto trade.

All money math uses Decimal to avoid floating-point rounding errors
(e.g. 0.1 + 0.2 != 0.3 with floats).

Rules:
  * Exchange fees are charged on both the buy and the sell side.
  * Tax is charged only on a positive profit; a loss is never taxed.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

Number = int | float | str | Decimal

DEFAULT_FEE_RATE = Decimal("0.001")   # 0.1 % per trade side (typical exchange fee)
DEFAULT_TAX_RATE = Decimal("0.02")    # 2 % tax on profit
CENT = Decimal("0.01")


def to_decimal(value: Number, name: str) -> Decimal:
    """Convert a number to Decimal, with a clear error for bad input."""
    try:
        # str() first so that floats like 0.1 keep their written value.
        result = Decimal(str(value))
    except Exception as exc:  # decimal.InvalidOperation and friends
        raise ValueError(f"{name} must be a number, got {value!r}.") from exc
    if not result.is_finite():
        raise ValueError(f"{name} must be a finite number, got {value!r}.")
    return result


def _validate_rate(rate: Decimal, name: str) -> None:
    if not Decimal(0) <= rate < Decimal(1):
        raise ValueError(f"{name} must be between 0 and 1 (e.g. 0.02 for 2 %), got {rate}.")


def money(value: Decimal) -> Decimal:
    """Round to 2 decimal places, the way prices are shown."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class TradeResult:
    buy_price: Decimal
    sell_price: Decimal
    amount: Decimal
    cost: Decimal              # what you paid, including the buy fee
    proceeds: Decimal          # what you received, after the sell fee
    fees: Decimal              # buy fee + sell fee
    gross_profit: Decimal      # proceeds - cost (before tax)
    tax: Decimal               # 0 when the trade is a loss
    net_profit: Decimal        # gross_profit - tax
    roi_percent: Decimal       # net_profit / cost * 100
    break_even_price: Decimal  # sell price at which net profit is exactly 0

    @property
    def is_profit(self) -> bool:
        return self.net_profit > 0


def calculate_trade(
    buy_price: Number,
    sell_price: Number,
    amount: Number,
    fee_rate: Number = DEFAULT_FEE_RATE,
    tax_rate: Number = DEFAULT_TAX_RATE,
) -> TradeResult:
    """
    Calculate the full result of buying `amount` coins at `buy_price` and
    selling them at `sell_price`.

    `fee_rate` and `tax_rate` are fractions: 0.001 = 0.1 %, 0.02 = 2 %.
    """
    buy = to_decimal(buy_price, "buy_price")
    sell = to_decimal(sell_price, "sell_price")
    qty = to_decimal(amount, "amount")
    fee = to_decimal(fee_rate, "fee_rate")
    tax_r = to_decimal(tax_rate, "tax_rate")

    if buy <= 0:
        raise ValueError("buy_price must be greater than 0.")
    if sell < 0:
        raise ValueError("sell_price cannot be negative.")
    if qty <= 0:
        raise ValueError("amount must be greater than 0.")
    _validate_rate(fee, "fee_rate")
    _validate_rate(tax_r, "tax_rate")

    buy_value = buy * qty
    sell_value = sell * qty
    buy_fee = buy_value * fee
    sell_fee = sell_value * fee

    cost = buy_value + buy_fee
    proceeds = sell_value - sell_fee
    gross = proceeds - cost
    tax = gross * tax_r if gross > 0 else Decimal(0)
    net = gross - tax

    return TradeResult(
        buy_price=buy,
        sell_price=sell,
        amount=qty,
        cost=cost,
        proceeds=proceeds,
        fees=buy_fee + sell_fee,
        gross_profit=gross,
        tax=tax,
        net_profit=net,
        roi_percent=net / cost * 100,
        break_even_price=cost / (qty * (1 - fee)),
    )


def required_sell_price(
    buy_price: Number,
    amount: Number,
    target_profit: Number,
    fee_rate: Number = DEFAULT_FEE_RATE,
    tax_rate: Number = DEFAULT_TAX_RATE,
) -> Decimal:
    """
    Sell price needed to end up with exactly `target_profit` after fees
    and tax. A target of 0 gives the break-even price.
    """
    target = to_decimal(target_profit, "target_profit")
    if target < 0:
        raise ValueError("target_profit cannot be negative.")

    base = calculate_trade(buy_price, buy_price, amount, fee_rate, tax_rate)
    fee = to_decimal(fee_rate, "fee_rate")
    tax_r = to_decimal(tax_rate, "tax_rate")

    # net = (proceeds - cost) * (1 - tax)  =>  proceeds = cost + net / (1 - tax)
    needed_proceeds = base.cost + target / (1 - tax_r)
    return needed_proceeds / (base.amount * (1 - fee))


def calculate_profit_with_tax(buy_price, sell_price, amount, tax_rate=0.02) -> float:
    """
    Original simple API, kept for backward compatibility: net profit with
    tax and no exchange fees. Losses are no longer reduced by "tax".
    """
    result = calculate_trade(buy_price, sell_price, amount, fee_rate=0, tax_rate=tax_rate)
    return float(result.net_profit)
