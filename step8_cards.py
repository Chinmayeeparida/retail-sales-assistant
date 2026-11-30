import duckdb
from datetime import datetime

query = """
SELECT store, month,
       COUNT(*) AS bills,
       CAST(ROUND(SUM(net)) AS BIGINT) AS sales,
       CAST(ROUND(SUM(net) / COUNT(*)) AS BIGINT) AS avg_bill,
       ROUND(100.0 * (SUM(bill_amount) - SUM(net)) / SUM(bill_amount), 1) AS discount_pct
FROM 'clean_sales.csv'
GROUP BY store, month
ORDER BY store, month
"""

rows = duckdb.sql(query).fetchall()

cards = []
for store, month, bills, sales, avg_bill, discount_pct in rows:
    month_name = datetime.strptime(month, "%Y-%m").strftime("%B %Y")
    text = (f"In {month_name} ({month}), {store} had {bills:,} bills and sales of Rs {sales:,}. "
            f"The average bill was Rs {avg_bill:,} and the discount was {discount_pct}%.")
    cards.append(text)

with open("insight_cards.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(cards))

print(len(cards), "cards saved")
print(cards[0])
