import altair as alt
import streamlit as st
from assistant import answer

st.set_page_config(page_title="Retail Sales Assistant", layout="wide")
st.title("Retail Sales Assistant")
st.caption("Ask about sales, bills, discounts and customers of the xyz stores (Feb 2025 to May 2026).")


@st.cache_data(show_spinner=False)
def get_answer(question):
    return answer(question)


def find_col(table, word):
    for col in table.columns:
        if word in col.lower():
            return col
    return None


def make_chart(raw, metric):
    month_col = find_col(raw, "month")
    store_col = find_col(raw, "store")
    if month_col:
        color = alt.Color(f"{store_col}:N", title="Store") if store_col else alt.value("#A84A15")
        return alt.Chart(raw).mark_line(point=True).encode(
            x=alt.X(f"{month_col}:N", title="Month"),
            y=alt.Y(f"{metric}:Q", title=metric),
            color=color,
            tooltip=list(raw.columns),
        )
    if store_col:
        return alt.Chart(raw).mark_bar(color="#A84A15").encode(
            x=alt.X(f"{metric}:Q", title=metric),
            y=alt.Y(f"{store_col}:N", sort="-x", title="Store"),
            tooltip=list(raw.columns),
        )
    return None


question = st.text_input("Ask a question about the sales")

if question:
    with st.spinner("Working on it..."):
        result = get_answer(question)

    if result["road"] == "SQL":
        if result["error"]:
            st.error(result["error"])
        else:
            raw = result["raw"]
            numbers = [c for c in raw.select_dtypes("number").columns
                       if not any(w in c.lower() for w in ["month", "year", "store"])]
            if len(raw) > 1 and numbers:
                metric = numbers[0]
                if len(numbers) > 1:
                    metric = st.selectbox("Show on chart", numbers)
                chart = make_chart(raw, metric)
                if chart is not None:
                    st.altair_chart(chart, use_container_width=True)
            st.dataframe(result["table"], hide_index=True)
        with st.expander("Show the SQL"):
            st.code(result["sql"], language="sql")

    elif result["road"] == "RAG":
        st.write(result["text"])
        with st.expander("Cards used"):
            for card in result["cards"]:
                st.write("- " + card)

    else:
        st.info(result["text"])

    st.caption("Answered using: " + result["road"])
