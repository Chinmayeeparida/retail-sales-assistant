import os
import string
import duckdb

# 1. keep a private copy with the real names (never upload this file)
if os.path.exists("clean_sales_named.csv"):
    raise SystemExit("Already done: clean_sales_named.csv exists. Nothing changed.")
duckdb.sql("COPY (SELECT * FROM 'clean_sales.csv') TO 'clean_sales_named.csv' (HEADER)")

# 2. order stores by their first bill date, then by name
stores = duckdb.sql("""
    SELECT store, MIN(date) AS first_bill
    FROM 'clean_sales_named.csv'
    GROUP BY store
    ORDER BY first_bill, store
""").fetchall()

# 3. give each store a letter: Store A, Store B, ...
mapping = {name: "Store " + string.ascii_uppercase[i] for i, (name, _) in enumerate(stores)}

duckdb.sql("CREATE TABLE store_map (store VARCHAR, masked VARCHAR)")
for name, masked in mapping.items():
    duckdb.execute("INSERT INTO store_map VALUES (?, ?)", [name, masked])
duckdb.sql("COPY store_map TO 'store_map.csv' (HEADER)")

# 4. rewrite clean_sales.csv with the masked names
duckdb.sql("""
    COPY (
        SELECT s.* REPLACE (m.masked AS store)
        FROM 'clean_sales_named.csv' s
        JOIN store_map m ON s.store = m.store
        ORDER BY s.date, s.invoice_no
    ) TO 'clean_sales.csv' (HEADER)
""")

for name, masked in mapping.items():
    print(masked, "=", name)
print(duckdb.sql("SELECT COUNT(*) AS rows, COUNT(DISTINCT store) AS stores FROM 'clean_sales.csv'").fetchall())
