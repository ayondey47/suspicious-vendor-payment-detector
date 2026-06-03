import streamlit as st
import pandas as pd
import plotly.express as px
from src.database import init_db, get_scored_cases

st.set_page_config(page_title="Analytics | Vendor Detector", page_icon="📊", layout="wide")
init_db()

TIER_COLORS = {
    "Critical": "#dc2626",
    "High": "#f97316",
    "Medium": "#eab308",
    "Low": "#22c55e"
}

st.title("📊 Analytics")
st.markdown("Visual exploration of vendor payment risk patterns.")

scored = get_scored_cases()

if scored.empty:
    st.warning("No scored payments. Go to **2 Score** first.")
    st.stop()

scored["date_dt"] = pd.to_datetime(scored["date"], errors="coerce")
scored["amount"] = pd.to_numeric(scored["amount"], errors="coerce").fillna(0)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Risk Distribution",
    "🏢 By Department",
    "💰 Amount vs Risk",
    "🏪 Vendor Velocity",
    "🔗 Fuzzy Matches"
])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        tier_order = ["Critical", "High", "Medium", "Low"]
        tier_counts = scored["risk_tier"].value_counts().reindex(tier_order).fillna(0).reset_index()
        tier_counts.columns = ["Risk Tier", "Count"]
        fig = px.bar(
            tier_counts, x="Risk Tier", y="Count",
            color="Risk Tier", color_discrete_map=TIER_COLORS,
            title="Payments by Risk Tier", text="Count"
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")
    with col2:
        fig2 = px.histogram(
            scored, x="final_score", nbins=20,
            title="Risk Score Distribution",
            labels={"final_score": "Final Score"},
            color_discrete_sequence=["#3b82f6"]
        )
        fig2.add_vline(x=30, line_dash="dash", line_color="yellow", annotation_text="Medium")
        fig2.add_vline(x=60, line_dash="dash", line_color="orange", annotation_text="High")
        fig2.add_vline(x=80, line_dash="dash", line_color="red", annotation_text="Critical")
        st.plotly_chart(fig2, width="stretch")

with tab2:
    if scored["department"].str.strip().ne("").any():
        dept_stats = (
            scored[scored["department"].str.strip() != ""]
            .groupby("department")
            .agg(avg_score=("final_score", "mean"), count=("final_score", "count"))
            .sort_values("avg_score", ascending=False)
            .reset_index()
        )
        fig = px.bar(
            dept_stats, x="department", y="avg_score",
            color="avg_score", color_continuous_scale="RdYlGn_r",
            title="Average Risk Score by Department",
            labels={"avg_score": "Avg Risk Score", "department": "Department"},
            text=dept_stats["count"].apply(lambda c: f"n={c}")
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("No department data available in uploaded file.")

with tab3:
    fig = px.scatter(
        scored,
        x="amount", y="final_score",
        color="risk_tier",
        color_discrete_map=TIER_COLORS,
        hover_data=["vendor_name", "invoice_number", "date", "department"],
        title="Payment Amount vs Risk Score",
        labels={"amount": "Amount ($)", "final_score": "Risk Score"}
    )
    fig.add_hline(y=30, line_dash="dash", line_color="yellow", opacity=0.5)
    fig.add_hline(y=60, line_dash="dash", line_color="orange", opacity=0.5)
    fig.add_hline(y=80, line_dash="dash", line_color="red", opacity=0.5)
    st.plotly_chart(fig, width="stretch")

with tab4:
    vendor_stats = (
        scored.groupby("vendor_name")
        .agg(count=("final_score", "count"), avg_score=("final_score", "mean"),
             total_amount=("amount", "sum"))
        .sort_values("count", ascending=False)
        .head(20)
        .reset_index()
    )
    fig = px.bar(
        vendor_stats,
        x="count", y="vendor_name",
        orientation="h",
        color="avg_score", color_continuous_scale="RdYlGn_r",
        title="Top 20 Vendors by Payment Count (colored by avg risk)",
        labels={"count": "# Payments", "vendor_name": "Vendor", "avg_score": "Avg Risk"},
        text=vendor_stats["total_amount"].apply(lambda a: f"${a:,.0f}")
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, width="stretch")

with tab5:
    from src.fuzzy import find_similar_vendors
    all_vendors = scored["vendor_name"].unique().tolist()
    fuzzy_pairs = []
    seen = set()
    for v in all_vendors:
        similar = find_similar_vendors(v, all_vendors, threshold=2)
        for s in similar:
            pair = tuple(sorted([v, s]))
            if pair not in seen:
                seen.add(pair)
                fuzzy_pairs.append({"Vendor A": pair[0], "Vendor B": pair[1]})

    if fuzzy_pairs:
        st.subheader(f"⚠️ {len(fuzzy_pairs)} Suspicious Vendor Name Pair(s) Detected")
        st.dataframe(pd.DataFrame(fuzzy_pairs), width="stretch")
        st.caption("These vendor names are within edit distance 2 of each other, which may indicate shell company fraud.")
    else:
        st.success("No similar vendor names detected.")
