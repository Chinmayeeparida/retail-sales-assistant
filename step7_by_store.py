import duckdb

query = """
WITH same_stores AS (
    SELECT store FROM 'clean_sales.csv' WHERE month = '2025-02'
    INTERSECT
    SELECT store FROM 'clean_sales.csv' WHERE month = '2026-05'
)
SELECT store,
       CAST(ROUND(SUM(CASE WHEN substr(month, 1, 4) = '2025' THEN net END)) AS BIGINT) AS sales_2025,
       CAST(ROUND(SUM(CASE WHEN substr(month, 1, 4) = '2026' THEN net END)) AS BIGINT) AS sales_2026,
       CAST(ROUND(100.0 * (SUM(CASE WHEN substr(month, 1, 4) = '2026' THEN net END)
                    / SUM(CASE WHEN substr(month, 1, 4) = '2025' THEN net END) - 1), 1) AS VARCHAR) || '%' AS growth
FROM 'clean_sales.csv'
WHERE store IN (SELECT store FROM same_stores)
  AND substr(month, 6, 2) IN ('02', '03', '04', '05')
GROUP BY store
ORDER BY SUM(CASE WHEN substr(month, 1, 4) = '2026' THEN net END) DESC
"""

duckdb.sql(query).show()