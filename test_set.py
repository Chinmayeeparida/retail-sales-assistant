import re
import time
import pandas as pd
from assistant import answer

# expected answers, checked with SQL on the real data
tests = [
    # ---- number questions (SQL) ----
    ("Total sales in May 2026", "SQL", "16053963"),
    ("Total sales of Store A in May 2026", "SQL", "2376136"),
    ("How many bills did Store K have in March 2026?", "SQL", "2744"),
    ("Average bill amount in December 2025", "SQL", "718"),
    ("Discount % in February 2025", "SQL", "32.5"),
    ("Discount % in May 2026", "SQL", "3.2"),
    ("Which store had the highest sales in May 2026?", "SQL", "Store A"),
    ("Total sales in 2025", "SQL", "89607482"),
    ("Number of bills of Store J in November 2025", "SQL", "1873"),
    ("Total sales of Store B in 2025", "SQL", "15087156"),
    ("Which month had the highest total sales?", "SQL", "2026-05"),
    ("How many stores had bills in May 2026?", "SQL", "11"),
    ("Total sales of Store E", "SQL", "1899123"),
    ("Average bill of Store C in March 2026", "SQL", "834"),
    ("How many customers have 2 or more bills?", "SQL", "21836"),
    ("Total sales of all stores in December 2025", "SQL", "15967992"),
    ("Discount % of Store A in May 2025", "SQL", "35.9"),
    ("How many unique customers are there?", "SQL", "107139"),
    # ---- what happened questions (RAG) ----
    ("What happened to Store J sales in November 2025?", "RAG", "1390223"),
    ("Tell me about Store K in April 2026", "RAG", "1483436"),
    ("How did Store E do in March 2025?", "RAG", "718260"),
    ("Describe how Store D performed in May 2026", "RAG", "693145"),
    ("What happened at Store G in May 2025?", "RAG", "392376"),
    ("Summarise Store B in December 2025", "RAG", "1996745"),
    # ---- vague questions (CLARIFY) ----
    ("Sales for 2025", "CLARIFY", None),
    ("Show me the bills", "CLARIFY", None),
    ("Discount", "CLARIFY", None),
    ("Sales of Store A", "CLARIFY", None),
    ("Customers", "CLARIFY", None),
    ("Store performance", "CLARIFY", None),
]


def found(expected, text):
    text = text.replace(",", "").replace("Rs.", "").replace("Rs", "")
    if expected[0].isdigit():
        pattern = r"(?<![\d.])" + re.escape(expected) + r"(?![\d])"
        return re.search(pattern, text) is not None
    return expected.lower() in text.lower()


rows = []
for question, expected_road, expected in tests:
    try:
        result = answer(question)
        road = result["road"]
        if road == "SQL":
            if result["table"] is not None:
                text = result["table"].to_string()
            else:
                text = result["error"]
        else:
            text = result["text"]
        if expected is None:
            answer_ok = road == "CLARIFY"
        else:
            answer_ok = found(expected, text)
    except Exception as e:
        road, text, answer_ok = "ERROR", str(e), False

    road_ok = road == expected_road
    rows.append({"question": question, "expected_road": expected_road, "road": road,
                 "road_ok": road_ok, "expected": expected, "answer_ok": answer_ok,
                 "answer": text[:300]})
    print("PASS" if answer_ok else "FAIL", "|", road, "|", question)
    time.sleep(3)

results = pd.DataFrame(rows)
results.to_csv("test_results.csv", index=False)

print()
print("Road correct:  ", results["road_ok"].sum(), "of", len(results))
print("Answer correct:", results["answer_ok"].sum(), "of", len(results))
