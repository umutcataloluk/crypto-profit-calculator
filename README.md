# 💰 Crypto Profit Calculator

A small, well-tested Python tool that calculates the **real net profit** of a crypto trade after **exchange fees** and **tax**, and tells you the **break-even price** and the **sell price needed to hit a profit target**.

> Portfolio project focused on correct money math (`Decimal`), clean separation of logic and CLI, input validation and unit testing.

---

## ✨ Features

- **Net profit after fees and tax.** Fees are charged on both the buy and the sell side.
- **Tax only on gains.** A losing trade is never taxed (the first version of this project wrongly made losses look smaller).
- **ROI %** of the money you put in.
- **Break-even price.** The sell price where you neither win nor lose, fees included.
- **Target price.** "I want to earn 1,000 USDT, what price do I need to sell at?"
- **Precise money math.** Uses `Decimal` instead of `float`, so `0.1 + 0.2` really is `0.3`.
- **Two ways to use it.** Command-line flags or an interactive question-and-answer mode.
- **No dependencies.** Standard library only.
- **19 unit tests.**

---

## 📸 Sample Output

```
$ python main.py --buy 60000 --sell 65000 --amount 0.5
==============================================
  CRYPTO PROFIT CALCULATOR  |  PROFIT 🟢
==============================================
  Buy price                          60,000.00
  Sell price                         65,000.00
  Amount                                   0.5
----------------------------------------------
  Total cost (incl. buy fee)         30,030.00
  Proceeds (after sell fee)          32,467.50
  Exchange fees (0.1 % × 2)              62.50
  Profit before tax                  +2,437.50
  Tax (2 %, profit only)                 48.75
----------------------------------------------
  NET PROFIT                         +2,388.75
  Return on investment                 +7.95 %
  Break-even sell price              60,120.12
==============================================
```

```
$ python main.py --buy 60000 --amount 0.5 --target 1000

  ► To make a net profit of 1,000.00, sell at 62,162.98 or higher.
```

---

## 🚀 Quick Start

```bash
git clone https://github.com/umutcataloluk/crypto-profit-calculator.git
cd crypto-profit-calculator
python main.py --buy 60000 --sell 65000 --amount 0.5
```

Requires Python **3.10+**. Nothing to install.

### Options

| Option | Default | Description |
|---|---|---|
| `--buy` | required | Buy price per coin |
| `--sell` | none | Sell price per coin |
| `--amount` | required | Number of coins |
| `--fee` | `0.1` | Exchange fee per side, in % |
| `--tax` | `2` | Tax on profit, in % |
| `--target` | none | Desired net profit: prints the sell price needed |

Give `--sell`, `--target`, or both. Run `python main.py` with no options for interactive mode.

### Use it from your own code

```python
from calculator import calculate_trade, required_sell_price

result = calculate_trade(buy_price=60000, sell_price=65000, amount=0.5,
                         fee_rate=0.001, tax_rate=0.02)
print(result.net_profit)        # Decimal('2388.75')
print(result.break_even_price)  # Decimal('60120.12...')

print(required_sell_price(60000, 0.5, target_profit=1000))
```

In code, rates are fractions (`0.02` = 2 %). On the command line they are percentages (`--tax 2`).

---

## 🧮 How It Is Calculated

```
cost      = buy_price  × amount × (1 + fee)
proceeds  = sell_price × amount × (1 − fee)
gross     = proceeds − cost
tax       = gross × tax_rate   if gross > 0, otherwise 0
net       = gross − tax
ROI %     = net / cost × 100
break-even sell price = cost / (amount × (1 − fee))
```

---

## 🧪 Running the Tests

```bash
python -m unittest discover -s tests -v
```

---

## 📁 Project Structure

```
crypto-profit-calculator/
├── calculator.py          # All calculation logic (importable)
├── main.py                # Command-line interface
├── tests/
│   └── test_calculator.py
├── LICENSE
└── README.md
```

---

## ⚠️ Disclaimer

For educational purposes only and not financial or tax advice. Real tax rules depend on your country.

## 📄 License

[MIT](LICENSE)
