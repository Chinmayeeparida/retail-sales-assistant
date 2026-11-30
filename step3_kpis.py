import duckdb

query = """
SELECT month,
       COUNT(*) AS no_of_bills,
       format('{:,}', CAST(ROUND(SUM(net)) AS BIGINT)) AS sales_amount,
       CAST(ROUND(SUM(net) / COUNT(*)) AS BIGINT) AS avg_bill_amount
FROM 'clean_sales.csv'
GROUP BY month
ORDER BY month
"""

duckdb.sql(query).show(max_rows=20)