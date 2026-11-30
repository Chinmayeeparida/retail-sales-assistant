import duckdb

query = """
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS bills, SUM(net) AS spent
    FROM 'clean_sales.csv'
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT COUNT(*) AS total_customers,
       SUM(CASE WHEN bills >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
       CAST(ROUND(100.0 * SUM(CASE WHEN bills >= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS VARCHAR) || '%' AS repeat_rate,
       CAST(ROUND(100.0 * SUM(CASE WHEN bills >= 2 THEN spent END) / SUM(spent), 1) AS VARCHAR) || '%' AS sales_from_repeat
FROM per_customer
"""

duckdb.sql(query).show()