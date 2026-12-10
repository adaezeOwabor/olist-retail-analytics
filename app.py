import urllib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine

# Page Configuration
st.set_page_config(
    page_title="Olist Retail Retention & Churn Intelligence",
    page_icon="📊",
    layout="wide"
)

# Data Loader: Connects live to SQL Server locally, falls back to Parquet snapshot on GitHub/Cloud
@st.cache_data(ttl=600)
def load_data():
    try:
        import pyodbc
        available_drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
        driver = "ODBC Driver 18 for SQL Server" if "ODBC Driver 18 for SQL Server" in available_drivers else "ODBC Driver 17 for SQL Server"
        params = urllib.parse.quote_plus(
            f"DRIVER={{{driver}}};"
            f"SERVER=MY-DEVICE\\SQLEXPRESS;"
            f"DATABASE=OlistRetailDW;"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"
        )
        engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}", connect_args={"timeout": 3})
        df_cust = pd.read_sql("SELECT * FROM dbo.customer_churn_predictions", engine)
        df_trends = pd.read_sql("""
            SELECT 
                o.order_year_month,
                COUNT(DISTINCT o.order_id) AS total_orders,
                COUNT(DISTINCT o.customer_unique_id) AS active_customers,
                CAST(SUM(o.total_order_value) AS FLOAT) AS total_revenue,
                CAST(AVG(o.total_order_value) AS FLOAT) AS avg_order_value,
                CAST(AVG(o.avg_review_score) AS FLOAT) AS avg_review_score,
                MAX(m.brl_usd_rate) AS brl_usd_rate,
                MAX(m.ipca_monthly_inflation_pct) AS ipca_inflation_pct
            FROM dbo.vw_clean_orders o
            LEFT JOIN dbo.macro_economic_indicators m ON o.order_year_month = m.year_month
            GROUP BY o.order_year_month
            ORDER BY o.order_year_month
        """, engine)
        return df_cust, df_trends, "Live MS SQL Server (OlistRetailDW)"
    except Exception:
        df_cust = pd.read_parquet("data/processed/customer_churn_snapshot.parquet")
        df_trends = pd.read_parquet("data/processed/monthly_macro_trends.parquet")
        return df_cust, df_trends, "Deployed Snapshot (Parquet)"

df_customers, df_monthly, data_source_label = load_data()

# Sidebar Filters
st.sidebar.header("Retention Campaign Filters")
st.sidebar.caption(f"Data Source: **{data_source_label}**")

selected_segments = st.sidebar.multiselect(
    "Customer Segments",
    options=sorted(df_customers["customer_segment"].unique()),
    default=sorted(df_customers["customer_segment"].unique())
)

selected_states = st.sidebar.multiselect(
    "Brazilian States (Leave empty for All)",
    options=sorted(df_customers["customer_state"].dropna().unique()),
    default=[]
)

churn_threshold = st.sidebar.slider(
    "Minimum Churn Probability Threshold",
    min_value=0.0,
    max_value=1.0,
    value=0.50,
    step=0.05
)

min_clv = st.sidebar.number_input(
    "Minimum Historical CLV (R$)",
    min_value=0,
    max_value=5000,
    value=150,
    step=25
)

# Apply Filters
filtered_df = df_customers[df_customers["customer_segment"].isin(selected_segments)]
if selected_states:
    filtered_df = filtered_df[filtered_df["customer_state"].isin(selected_states)]

# Header & Executive KPIs
st.title("Retail Customer Retention & Churn Intelligence")
st.markdown("End-to-end RFM segmentation, macroeconomic enrichment, and leak-free Random Forest churn scoring across **94,990 unique Olist customers**.")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
total_rev = filtered_df["historical_clv"].sum()
repeat_rate = (filtered_df["purchase_frequency"] >= 2).mean() * 100
avg_churn_prob = filtered_df["churn_probability"].mean() * 100

target_cohort = filtered_df[
    (filtered_df["churn_probability"] >= churn_threshold) &
    (filtered_df["historical_clv"] >= min_clv) &
    (filtered_df["purchase_frequency"] == 1)
]

kpi1.metric("Filtered Customers", f"{len(filtered_df):,}")
kpi2.metric("Total Revenue (CLV)", f"R$ {total_rev:,.2f}")
kpi3.metric("Repeat Buyer Rate", f"{repeat_rate:.2f}%")
kpi4.metric("Win-Back Target Cohort", f"{len(target_cohort):,} buyers", f"R$ {target_cohort['historical_clv'].sum():,.0f} at risk")

st.divider()

# Tabs for Multi-Department Stakeholders (Marketing, Merchandising, Retention Ops)
tab1, tab2, tab3 = st.tabs([
    "1. Segment & CLV Breakdown",
    "2. Macro Enrichment & Revenue Trends",
    "3. Retention Campaign Export & ROI Simulator"
])

with tab1:
    col_left, col_right = st.columns(2)
    
    seg_summary = (
        filtered_df.groupby("customer_segment", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            total_revenue=("historical_clv", "sum"),
            avg_clv=("historical_clv", "mean"),
            avg_churn=("churn_probability", "mean")
        )
        .sort_values("total_revenue", ascending=False)
    )
    
    with col_left:
        st.subheader("Total Revenue by Customer Segment (R$)")
        fig_rev = px.bar(
            seg_summary,
            x="total_revenue",
            y="customer_segment",
            orientation="h",
            text_auto=".2s",
            color="avg_clv",
            color_continuous_scale="Blues",
            labels={"total_revenue": "Total Revenue (R$)", "customer_segment": "Segment", "avg_clv": "Avg CLV (R$)"}
        )
        fig_rev.update_layout(yaxis={"categoryorder": "total ascending"}, height=420)
        st.plotly_chart(fig_rev, use_container_width=True)
        
    with col_right:
        st.subheader("Customer Count vs. Average CLV")
        fig_scatter = px.scatter(
            seg_summary,
            x="customers",
            y="avg_clv",
            size="total_revenue",
            color="customer_segment",
            text="customer_segment",
            labels={"customers": "Number of Customers", "avg_clv": "Average CLV (R$)"}
        )
        fig_scatter.update_traces(textposition="top center")
        fig_scatter.update_layout(showlegend=False, height=420)
        st.plotly_chart(fig_scatter, use_container_width=True)

with tab2:
    st.subheader("Monthly Order Volume vs. BRL/USD Exchange Rate (Macro Enrichment)")
    fig_macro = go.Figure()
    fig_macro.add_trace(go.Bar(
        x=df_monthly["order_year_month"],
        y=df_monthly["total_orders"],
        name="Monthly Orders",
        marker_color="#2B5B84"
    ))
    fig_macro.add_trace(go.Scatter(
        x=df_monthly["order_year_month"],
        y=df_monthly["brl_usd_rate"],
        name="BRL / USD Rate",
        yaxis="y2",
        mode="lines+markers",
        line=dict(color="#E05A47", width=3)
    ))
    fig_macro.update_layout(
        yaxis=dict(title="Total Orders"),
        yaxis2=dict(title="BRL per 1 USD", overlaying="y", side="right"),
        legend=dict(orientation="h", y=1.12),
        height=450
    )
    st.plotly_chart(fig_macro, use_container_width=True)
    st.info("Notice how currency devaluation (BRL/USD rising from ~3.20 to 4.11 in mid-2018) correlates with heightened installment dependency and first-order churn sensitivity.")

with tab3:
    st.subheader("Actionable Win-Back Campaign Simulator")
    sim_col1, sim_col2, sim_col3 = st.columns(3)
    voucher_cost = sim_col1.number_input("Win-Back Voucher Cost per Customer (R$)", min_value=5, max_value=100, value=20, step=5)
    expected_conversion = sim_col2.slider("Expected Win-Back Conversion Rate (%)", min_value=1, max_value=30, value=8)
    
    cohort_size = len(target_cohort)
    campaign_spend = cohort_size * voucher_cost
    recovered_buyers = int(cohort_size * (expected_conversion / 100.0))
    projected_gross_rev = recovered_buyers * target_cohort["avg_order_value"].mean() if cohort_size > 0 else 0
    net_impact = projected_gross_rev - campaign_spend
    
    sim_col3.metric("Projected Net Revenue Gain", f"R$ {net_impact:,.2f}", f"{recovered_buyers:,} recovered buyers")
    
    st.markdown(f"**Target Cohort Preview** (Showing top 20 of **{cohort_size:,}** high-value at-risk customers matching your sidebar filters):")
    display_cols = [
        "customer_unique_id", "customer_state", "customer_segment",
        "historical_clv", "avg_installments", "avg_review_score", "churn_probability"
    ]
    st.dataframe(target_cohort[display_cols].sort_values("historical_clv", ascending=False).head(20), use_container_width=True)
    
    csv_export = target_cohort[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered Win-Back Target List (CSV)",
        data=csv_export,
        file_name="olist_winback_target_cohort.csv",
        mime="text/csv"
    )