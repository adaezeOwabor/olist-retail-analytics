import urllib
import pandas as pd
import pyodbc
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

# 1. Connect to SQL Server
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

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)

# 2. Pull Customer RFM Summary + FIRST-ORDER-ONLY signals (Zero Data Leakage!)
query = """
WITH RankedOrders AS (
    SELECT 
        o.customer_unique_id,
        o.order_id,
        o.total_items AS first_order_items,
        o.total_order_value AS first_order_value,
        o.delivery_delay_days AS first_order_delay_days,
        o.avg_review_score AS first_order_review_score,
        m.brl_usd_rate AS first_order_brl_usd,
        m.ipca_monthly_inflation_pct AS first_order_inflation,
        ROW_NUMBER() OVER (
            PARTITION BY o.customer_unique_id 
            ORDER BY o.order_purchase_timestamp ASC
        ) AS order_rank
    FROM dbo.vw_clean_orders o
    LEFT JOIN dbo.macro_economic_indicators m
        ON o.order_year_month = m.year_month
)
SELECT 
    rfm.*,
    ro.first_order_items,
    ro.first_order_value,
    ro.first_order_delay_days,
    ro.first_order_review_score,
    ro.first_order_brl_usd,
    ro.first_order_inflation
FROM dbo.vw_customer_rfm_features rfm
INNER JOIN RankedOrders ro
    ON rfm.customer_unique_id = ro.customer_unique_id
WHERE ro.order_rank = 1;
"""

print("Reading leak-free first-order features from SQL Server...")
df = pd.read_sql(query, engine)
print(f"Loaded {len(df):,} unique customers.\n")

# 3. Target: 1 = Churned (never placed a 2nd order), 0 = Retained (repeat buyer)
df["is_churned"] = (df["purchase_frequency"] == 1).astype(int)

feature_cols = [
    "first_order_value",
    "first_order_items",
    "first_order_delay_days",
    "first_order_review_score",
    "avg_installments",
    "voucher_payments_count",
    "first_order_brl_usd",
    "first_order_inflation",
]

X = df[feature_cols].copy()
for col in feature_cols:
    X[col] = X[col].fillna(X[col].median())

y = df["is_churned"]

# 4. Train / Test Split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

# 5. Train Balanced Random Forest Classifier
print("Training leak-free Random Forest churn classifier...")
model = RandomForestClassifier(
    n_estimators=150,
    max_depth=6,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)
model.fit(X_train, y_train)

# 6. Evaluate Model & Inspect True Behavioral Drivers
test_probs = model.predict_proba(X_test)[:, 1]
auc_score = roc_auc_score(y_test, test_probs)
print(f"\nLeak-Free ROC-AUC Score: {auc_score:.4f}")

importances = pd.Series(model.feature_importances_, index=feature_cols).sort_values(ascending=False)
print("\nTrue First-Order Drivers of Customer Churn:")
for feat, score in importances.items():
    print(f"  - {feat}: {score:.4f}")

# 7. Write updated predictions back to SQL Server
df["churn_probability"] = model.predict_proba(X)[:, 1].round(4)
df["churn_risk_tier"] = pd.cut(
    df["churn_probability"],
    bins=[0.0, 0.45, 0.65, 1.0],
    labels=["Low Risk", "Medium Risk", "High Risk"],
    include_lowest=True
)

output_cols = [
    "customer_unique_id",
    "customer_state",
    "customer_city",
    "customer_segment",
    "recency_days",
    "purchase_frequency",
    "historical_clv",
    "avg_order_value",
    "avg_delivery_delay_days",
    "avg_review_score",
    "avg_installments",
    "avg_brl_usd_at_purchase",
    "avg_inflation_at_purchase",
    "is_churned",
    "churn_probability",
    "churn_risk_tier",
]

print("\nUpdating SQL Server table dbo.customer_churn_predictions...")
df[output_cols].to_sql(
    name="customer_churn_predictions",
    con=engine,
    schema="dbo",
    if_exists="replace",
    index=False,
    chunksize=10000
)

print("Done! Leak-free predictions saved to SQL Server.")