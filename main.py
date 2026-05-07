def calculate_profit_with_tax(buy_price, sell_price, amount, tax_rate=0.02): profit = (sell_price - buy_price) * amount; return profit - (profit * tax_rate)
