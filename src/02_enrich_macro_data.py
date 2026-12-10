import urllib
import pandas as pd
import pyodbc
from sqlalchemy import create_engine

# 1. Configure SQL Server connection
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

# 2. Historical Brazil Monthly Macro Indicators (2016-09 to 2018-10, matching Olist's date window)
# Source: Central Bank of Brazil (BCB) / IBGE historical series
macro_data = [
    ("2016-09", 3.25, 0.08, 14.25),
    ("2016-10", 3.18, 0.26, 14.00),
    ("2016-11", 3.34, 0.18, 14.00),
    ("2016-12", 3.35, 0.30, 13.75),
    ("2017-01", 3.20, 0.38, 13.00),
    ("2017-02", 3.10, 0.33, 12.25),
    ("2017-03", 3.13, 0.25, 12.25),
    ("2017-04", 3.14, 0.14, 11.25),
    ("2017-05", 3.21, 0.31, 11.25),
    ("2017-06", 3.30, -0.23, 10.25),
    ("2017-07", 3.20, 0.24, 9.25),
    ("2017-08", 3.15, 0.19, 9.25),
    ("2017-09", 3.13, 0.16, 8.25),
    ("2017-10", 3.19, 0.42, 7.50),
    ("2017-11", 3.26, 0.28, 7.50),
    ("2017-12", 3.29, 0.44, 7.00),
    ("2018-01", 3.21, 0.29, 7.00),
    ("2018-02", 3.24, 0.32, 6.75),
    ("2018-03", 3.28, 0.09, 6.50),
    ("2018-04", 3.41, 0.22, 6.50),
    ("2018-05", 3.63, 0.40, 6.50),
    ("2018-06", 3.77, 1.26, 6.50),
    ("2018-07", 3.83, 0.33, 6.50),
    ("2018-08", 3.93, -0.09, 6.50),
    ("2018-09", 4.11, 0.48, 6.50),
    ("2018-10", 3.76, 0.45, 6.50),
]

df_macro = pd.DataFrame(
    macro_data,
    columns=["year_month", "brl_usd_rate", "ipca_monthly_inflation_pct", "selic_interest_rate_pct"]
)

# 3. Load into SQL Server
df_macro.to_sql(
    name="macro_economic_indicators",
    con=engine,
    schema="dbo",
    if_exists="replace",
    index=False
)

print(f"Loaded {len(df_macro)} monthly macroeconomic rows into dbo.macro_economic_indicators!")