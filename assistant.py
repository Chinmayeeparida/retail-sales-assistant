import os
import re
import math
import duckdb
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import SentenceTransformer

# ---------- 1. LOAD EVERYTHING ONCE ----------
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-20b"

con = duckdb.connect()
con.execute("CREATE TABLE clean_sales AS SELECT * FROM 'clean_sales.csv'")
con.execute("SET enable_external_access = false")
con.execute("SET lock_configuration = true")

with open("insight_cards.txt", encoding="utf-8") as f:
    cards = f.read().split("\n")
vectors = np.load("card_vectors.npy")
embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")


def ask_groq(rules, text):
    reply = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": rules},
            {"role": "user", "content": text},
        ],
    )
    return reply.choices[0].message.content.strip()


# ---------- 2. ROUTER (from rag8_router.py) ----------
ROUTER_RULES = """
You sort questions about a retail company's store sales into one of three types.
Reply with one word only: SQL, RAG or CLARIFY.

SQL = the question asks for numbers from the sales table (sales, bills, average bill,
discount %, customers) and it is clear what to show.
RAG = the question asks why something happened, what happened, or for an explanation.
CLARIFY = the question asks for numbers but is too vague to answer in one clear way
(for example, it does not say total, month-wise or store-wise).

Examples:
"Total sales in May 2026" -> SQL
"Month-wise sales of Store A in 2025" -> SQL
"Why did the discount drop?" -> RAG
"Which store closed and why?" -> RAG
"Sales for 2025" -> CLARIFY
"Show me the bills" -> CLARIFY
"Total bills in 2026" -> SQL
"Tell me about Store C in January 2026" -> RAG

Extra rules:
- If the question says "total", it is clear: use SQL, not CLARIFY.
- "Tell me about", "describe" or "summarise" one store in one month: use RAG.
"""


MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]


def is_clear(question):
    q = question.lower()
    if re.search(r"\btotal\b", q):
        return True
    for m in MONTHS:
        if re.search(r"\b" + m + r"\s+20\d\d\b", q):
            return True
    return False


def route(question):
    answer = ask_groq(ROUTER_RULES, question).upper()
    label = "CLARIFY"
    for name in ["SQL", "RAG", "CLARIFY"]:
        if name in answer:
            label = name
            break
    if label == "CLARIFY" and is_clear(question):
        label = "SQL"
    return label


# ---------- 3. SQL ROAD (from rag7_sql.py) ----------
TABLE_INFO = """
Table: clean_sales (one row = one bill)
Columns:
- date: bill date
- month: text like '2025-02' (year-month)
- store: store name, written exactly like 'Store A'. There are 12 stores: Store A to Store L
- customer_id: anonymous customer ID (empty if no phone number given)
- bill_amount: full price before discount
- net: amount the customer paid (this is 'sales')
- items: number of items in the bill
Rules:
- Sales = SUM(net). Number of bills = COUNT(*). Average bill = SUM(net) / COUNT(*).
- Discount % = 100 * (SUM(bill_amount) - SUM(net)) / SUM(bill_amount).
- Round money to whole rupees.
- Round percentages to 1 decimal place. Name percentage columns ending with _pct.
"""

SQL_RULES = (
    "You write one DuckDB SQL query to answer the question. "
    "Use only the table and columns described. "
    "Reply with the SQL query only, no explanation."
)

BLOCKED = ["insert", "update", "delete", "drop", "create", "alter", "copy",
           "attach", "detach", "install", "load", "pragma", "export", "import", "set", "call"]


def is_safe(sql):
    text = sql.strip().rstrip(";").lower()
    if ";" in text:
        return False, "only one query is allowed"
    if not (text.startswith("select") or text.startswith("with")):
        return False, "only SELECT queries are allowed"
    for word in BLOCKED:
        if re.search(r"\b" + word + r"\b", text):
            return False, f"the word '{word}' is not allowed"
    return True, "ok"


def rupees(x):
    if pd.isna(x):
        return ""
    x = int(round(x))
    digits = str(abs(x))
    if len(digits) > 3:
        last3 = digits[-3:]
        rest = digits[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        digits = ",".join(groups) + "," + last3
    sign = "-" if x < 0 else ""
    return sign + "Rs. " + digits


def percent(x):
    if pd.isna(x):
        return ""
    return f"{x:.1f}%"


MONEY_WORDS = ["_rs", "sales", "amount", "revenue", "avg_bill"]
NOT_MONEY = ["pct", "percent", "growth", "rate", "count", "no_of"]
PERCENT_WORDS = ["pct", "percent", "rate", "growth"]


def format_table(table):
    for col in table.columns:
        name = col.lower()
        if any(w in name for w in MONEY_WORDS) and not any(w in name for w in NOT_MONEY):
            table[col] = table[col].apply(rupees)
        elif any(w in name for w in PERCENT_WORDS):
            table[col] = table[col].apply(percent)
    return table


def ask_sql(question):
    sql = ask_groq(SQL_RULES + "\n" + TABLE_INFO, question)
    sql = sql.replace("```sql", "").replace("```", "").strip()
    ok, why = is_safe(sql)
    if not ok:
        return sql, None, None, "Query stopped: " + why
    try:
        table = con.sql(sql).df()
    except Exception as e:
        return sql, None, None, "The query did not run: " + str(e)
    return sql, table, format_table(table.copy()), None


# ---------- 4. RAG ROAD (from rag6_hybrid.py and rag4_answer.py) ----------
def words(text):
    text = re.sub(r"\bstore ([a-z])\b", r"store\1", text.lower())
    return re.findall(r"[a-z0-9]+", text)


card_words = [set(words(card)) for card in cards]


def rarity(word):
    cards_with_word = sum(word in cw for cw in card_words)
    if cards_with_word == 0:
        return 0
    return math.log(len(cards) / cards_with_word)


def search_cards(question, k=5):
    q = embedder.encode([question])[0]
    meaning_scores = vectors @ q / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(q))
    meaning_order = np.argsort(meaning_scores)[::-1]

    question_words = set(words(question))
    keyword_scores = [sum(rarity(w) for w in question_words if w in cw) for cw in card_words]
    keyword_order = np.argsort(keyword_scores)[::-1]

    points = {}
    for rank, i in enumerate(meaning_order):
        points[i] = points.get(i, 0) + 1 / (60 + rank)
    for rank, i in enumerate(keyword_order):
        if keyword_scores[i] > 0:
            points[i] = points.get(i, 0) + 1 / (60 + rank)

    top = sorted(points, key=points.get, reverse=True)[:k]
    return [cards[i] for i in top]


ANSWER_RULES = (
    "You answer questions about retail store sales. "
    "Use only the cards given below. "
    "If the cards do not contain the answer, say you could not find it. "
    "Do not add up or calculate totals. Write short and simple."
)


def ask_rag(question):
    best_cards = search_cards(question)
    message = "Cards:\n" + "\n".join(best_cards) + "\n\nQuestion: " + question
    return best_cards, ask_groq(ANSWER_RULES, message)


# ---------- 5. ONE FUNCTION FOR EVERYTHING ----------
CLARIFY_TEXT = ("Your question can be answered in more than one way. "
                "Do you want the total, month by month, or store by store? "
                "Please ask again with one of these.")


def answer(question):
    road = route(question)
    if road == "SQL":
        sql, raw, table, error = ask_sql(question)
        return {"road": road, "sql": sql, "raw": raw, "table": table, "error": error}
    if road == "RAG":
        best_cards, text = ask_rag(question)
        return {"road": road, "cards": best_cards, "text": text}
    return {"road": "CLARIFY", "text": CLARIFY_TEXT}


# ---------- 6. TEST IN THE CONSOLE ----------
if __name__ == "__main__":
    test_questions = [
        "Total sales of each store in May 2026",
        "What happened to Store A sales in May 2026?",
        "Sales for 2025",
    ]
    for q in test_questions:
        result = answer(q)
        print("=" * 60)
        print("QUESTION:", q)
        print("ROAD:", result["road"])
        if result["road"] == "SQL":
            print("SQL:", result["sql"])
            if result["error"]:
                print(result["error"])
            else:
                duckdb.from_df(result["table"]).show(max_rows=50)
        elif result["road"] == "RAG":
            print("CARDS USED:")
            for card in result["cards"]:
                print("-", card)
            print("ANSWER:", result["text"])
        else:
            print(result["text"])
