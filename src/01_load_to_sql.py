import os
import pandas as pd
from sqlalchemy import create_engine
import urllib

# 1. Configure your SQL Server connection
SERVER_NAME = "MY-DEVICE\SQLEXPRESS" 
DATABASE_NAME = "OlistRetailDW"

params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# 2. Map each CSV file to its exact SQL table name
files_to_tables = {
    "olist_customers_dataset.csv": "olist_customers",
    "olist_sellers_dataset.csv": "olist_sellers",
    "product_category_name_translation.csv": "product_category_translation",
    "olist_products_dataset.csv": "olist_products",
    "olist_orders_dataset.csv": "olist_orders",
    "olist_order_items_dataset.csv": "olist_order_items",
    "olist_order_payments_dataset.csv": "olist_order_payments",
    "olist_order_reviews_dataset.csv": "olist_order_reviews",
    "olist_geolocation_dataset.csv": "olist_geolocation",
}

DATA_FOLDER = "data"

# 3. Load each CSV into SQL Server
for csv_file, table_name in files_to_tables.items():
    file_path = os.path.join(DATA_FOLDER, csv_file)
    print(f"Loading {csv_file} into dbo.{table_name}...")
    
    df = pd.read_csv(file_path)
    
    # Convert date/timestamp columns cleanly before inserting
    for col in df.columns:
        if "date" in col or "timestamp" in col or "approved_at" in col:
            df[col] = pd.to_datetime(df[col], errors="coerce")
            
    # Append into our pre-built SQL tables in chunks
    df.to_sql(
        name=table_name,
        con=engine,
        schema="dbo",
        if_exists="append",
        index=False,
        chunksize=5000
    )
    print(f"  -> Done! Loaded {len(df):,} rows.\n")

print("All 9 Olist tables loaded successfully!")