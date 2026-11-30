import duckdb

query = """
SELECT month,
       CAST(ROUND(SUM(bill_amount)) AS BIGINT) AS total_bill_amount,
       CAST(ROUND(SUM(net)) AS BIGINT) AS paid_amount,
       CAST(ROUND(100.0 * (SUM(bill_amount) - SUM(net)) / SUM(bill_amount), 1) AS VARCHAR) || '%' AS discount_rate
FROM 'clean_sales.csv'
GROUP BY month
ORDER BY month
"""

duckdb.sql(query).show(max_rows=20)