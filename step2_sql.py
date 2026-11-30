import duckdb

query = """
SELECT store, format('{:,}', CAST(ROUND(SUM(net)) AS BIGINT)) AS sales_amount
FROM 'clean_sales.csv'
WHERE month = '2026-05'
GROUP BY store
ORDER BY SUM(net) DESC
"""

print(duckdb.sql(query))