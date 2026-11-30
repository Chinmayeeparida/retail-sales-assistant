# Retail Sales Assistant (SQL + RAG)

Ask a retail chain's sales data a question in plain English, and get an exact answer with the evidence behind it.

Built on **2,22,455 real bills from 12 stores** of a retail chain (company renamed *xyz*, stores renamed *Store A–L*), February 2025 to May 2026.

## The problem

Managers ask the same kinds of questions every month: How did a store do? Did discounts work? Which store is growing? Each answer needed an analyst to write a new query. This assistant lets anyone ask in plain English.

## What the data showed

| Finding | Number |
|---|---|
| Discount given away, as a share of bill value | about 35% (Feb–Jul 2025) → 3.2% (May 2026) |
| Same-store sales growth, Feb–May 2026 vs 2025 (5 stores open in both years) | +31% to +43% |
| Repeat customers (2+ bills) and their share of sales | 20% of customers → 42% of sales |

## How it works

```
question ──► router ──► SQL road      Groq writes SQL ─► 2 safety locks ─► DuckDB ─► exact table + chart
               │
               ├──────► RAG road      hybrid search over 133 insight cards ─► Groq answers only from them
               │
               └──────► CLARIFY       vague question? asks: total, month by month, or store by store?
```

- **Router:** an LLM (Groq, `gpt-oss-20b`) picks the road. A fixed Python rule corrects its most common mistake (sending clear questions to "clarify").
- **SQL road:** the LLM writes one DuckDB query from a description of the table. Two locks keep it read-only: a Python check (one `SELECT` only, no `DELETE`/`DROP`/…), and DuckDB itself is locked from any file access after the data loads. Money is shown as `Rs. 8,51,782` and percentages as `32.5%` by Python, not by the model.
- **RAG road:** each store-month is turned into a short sentence ("insight card"). Search combines meaning (sentence embeddings) and exact words (rare words weigh more), joined by Reciprocal Rank Fusion. The LLM answers only from the cards it is given. RAG never does arithmetic: numbers come from SQL.
- **Evidence:** every answer shows the SQL it ran or the cards it used.

## Testing

`test_set.py` asks 30 questions whose right answers were worked out separately with SQL, and checks the assistant automatically.

| Run | Router correct | Answer correct |
|---|---|---|
| First run | 26 / 30 | 28 / 30 |
| After adding a rule-based router check | 30 / 30 | 30 / 30 |

The score is on this test set, which was also used while fixing the router, so it is not a guarantee on new questions. New questions are added as mistakes are found.

## Privacy

- Customer phone numbers are replaced with salted, irreversible anonymous IDs.
- Customer names are not included in this repository.
- Company and store names are masked.

## Run it

```bash
pip install -r requirements.txt
```

Create a file named `.env` with your own free Groq key (from console.groq.com):

```
GROQ_API_KEY=your_key_here
```

Then:

```bash
python -m streamlit run app.py --server.fileWatcherType none
python test_set.py        # runs the 30-question test
```

## Files

| File | What it does |
|---|---|
| `app.py` | Streamlit app: question box, charts, tables, evidence |
| `assistant.py` | The brain: router, SQL road with safety locks, hybrid RAG, `answer()` |
| `test_set.py` | 30 test questions with known answers, and the score |
| `step2_sql.py` … `step7_by_store.py` | The KPI queries: sales, bills, same-store growth, discount rate, repeat customers |
| `step8_cards.py`, `rag2_index.py` | Turn the numbers into insight cards, and index them |
| `mask_stores.py` | Replaces store names with Store A–L |

## Next steps

- Add management notes as "why" cards (for example, the discount policy change and the store closure)
- Product-level reports (top products, quantity by month)
- Report road: KPI tiles, charts and a written summary for one store and period
