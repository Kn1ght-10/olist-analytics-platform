"""Executive analytics dashboard over the DuckDB marts.

Run locally:   streamlit run app/dashboard.py
Deploy free:   Streamlit Community Cloud (point it at this file; commit a
               small sample db or build it in a startup hook).
"""
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Olist Revenue & Retention", layout="wide")
DB = st.sidebar.text_input("DuckDB path", "data/olist.duckdb")

@st.cache_data(ttl=600)
def q(sql: str) -> pd.DataFrame:
    with duckdb.connect(DB, read_only=True) as con:
        return con.execute(sql).df()

M = "main_marts"
kpis = q(f"select * from {M}.mart_daily_kpis order by purchase_date")
kpis["purchase_date"] = pd.to_datetime(kpis["purchase_date"])

# ---- sidebar filters ----
dmin, dmax = kpis["purchase_date"].min(), kpis["purchase_date"].max()
start, end = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)
mask = (kpis["purchase_date"] >= pd.Timestamp(start)) & (kpis["purchase_date"] <= pd.Timestamp(end))
k = kpis[mask]

# ---- KPI header ----
st.title("Revenue & Retention - Executive View")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"R$ {k['revenue'].sum():,.0f}")
c2.metric("Orders", f"{int(k['orders'].sum()):,}")
c3.metric("AOV", f"R$ {k['revenue'].sum() / max(k['orders'].sum(), 1):,.2f}")
c4.metric("Late delivery rate", f"{(k['late_delivery_rate'] * k['orders']).sum() / max(k['orders'].sum(), 1):.1%}")
c5.metric("Avg review score", f"{(k['avg_review_score'] * k['orders']).sum() / max(k['orders'].sum(), 1):.2f}")

tab1, tab2, tab3, tab4 = st.tabs(["Revenue", "Retention cohorts", "RFM segments", "Delivery impact"])

with tab1:
    monthly = k.set_index("purchase_date").resample("MS")[["revenue", "orders"]].sum().reset_index()
    st.plotly_chart(px.bar(monthly, x="purchase_date", y="revenue", title="Monthly revenue"), use_container_width=True)
    st.plotly_chart(px.line(k, x="purchase_date", y="orders", title="Daily orders"), use_container_width=True)

with tab2:
    coh = q(f"select * from {M}.mart_cohort_retention where month_index <= 12")
    coh["cohort"] = pd.to_datetime(coh["cohort_month"]).dt.strftime("%Y-%m")
    pivot = coh.pivot_table(index="cohort", columns="month_index", values="retention_rate")
    st.plotly_chart(px.imshow(pivot, text_auto=".1%", aspect="auto", color_continuous_scale="Blues",
                              title="Monthly cohort retention (customer_unique_id)"), use_container_width=True)

with tab3:
    seg = q(f"""select rfm_segment, count(*) as customers, sum(lifetime_value) as revenue,
                avg(lifetime_value) as avg_ltv from {M}.mart_rfm_segments group by 1 order by revenue desc""")
    left, right = st.columns(2)
    left.plotly_chart(px.bar(seg, x="rfm_segment", y="revenue", title="Revenue by RFM segment"), use_container_width=True)
    right.dataframe(seg.style.format({"revenue": "R$ {:,.0f}", "avg_ltv": "R$ {:,.2f}"}), use_container_width=True)

with tab4:
    imp = q(f"select * from {M}.mart_delivery_review_impact")
    left, right = st.columns(2)
    left.plotly_chart(px.bar(imp, x="delivery_bucket", y="one_star_rate", title="1-star review rate: late vs on-time",
                             text_auto=".1%"), use_container_width=True)
    right.plotly_chart(px.bar(imp, x="delivery_bucket", y="avg_review_score", title="Avg review score",
                              text_auto=".2f"), use_container_width=True)
    states = q(f"select * from {M}.mart_state_performance order by orders desc limit 15")
    st.plotly_chart(px.scatter(states, x="late_delivery_rate", y="avg_review_score", size="orders",
                               text="customer_state", title="States: late rate vs satisfaction"), use_container_width=True)
