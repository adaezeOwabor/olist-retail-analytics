import os
import urllib
import pandas as pd
import pyodbc
from sqlalchemy import create_engine

SERVER_NAME = "MY-DEVICE\\SQLEXPRESS"
DATABASE_NAME = "OlistRetailDW"

available_drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
driver = "ODBC Driver 18 for SQL Server" if "ODBC Driver 18 for SQL Server" in available_drivers else "ODBC Driver 17 for SQL Server"

params = urllib.parse.quote_plus(
    f"DRIVER={{{driver}}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
    f"TrustServerCertificate=yes;"
)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

os.makedirs("data/processed", exist_ok=True)

# 1. Export scored customer predictions
print("Exporting customer churn predictions from SQL Server...")
df_customers = pd.read_sql("SELECT * FROM dbo.customer_churn_predictions", engine)
df_customers.to_parquet("data/processed/customer_churn_snapshot.parquet", index=False)
print(f"  -> Saved {len(df_customers):,} customer rows to data/processed/customer_churn_snapshot.parquet")

# 2. Export monthly trend + macro enrichment summary
print("Exporting monthly revenue & macro trends from SQL Server...")
monthly_query = """
SELECT 
    o.order_year_month,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT o.customer_unique_id) AS active_customers,
    CAST(SUM(o.total_order_value) AS DECIMAL(12,2)) AS total_revenue,
    CAST(AVG(o.total_order_value) AS DECIMAL(10,2)) AS avg_order_value,
    CAST(AVG(o.avg_review_score) AS DECIMAL(4,2)) AS avg_review_score,
    MAX(m.brl_usd_rate) AS brl_usd_rate,
    MAX(m.ipca_monthly_inflation_pct) AS ipca_inflation_pct
FROM dbo.vw_clean_orders o
LEFT JOIN dbo.macro_economic_indicators m
    ON o.order_year_month = m.year_month
GROUP BY o.order_year_month
ORDER BY o.order_year_month;
"""
df_monthly = pd.read_sql(monthly_query, engine)
df_monthly.to_parquet("data/processed/monthly_macro_trends.parquet", index=False)
print(f"  -> Saved {len(df_monthly):,} monthly rows to data/processed/monthly_macro_trends.parquet")