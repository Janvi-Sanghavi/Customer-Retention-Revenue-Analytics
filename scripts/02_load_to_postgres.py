import os
import pandas as pd 
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()    #reads the .env file in the project folder

USER = os.getenv("DB_USER")
PASSWORD = os.getenv("DB_PASSWORD")
HOST = os.getenv("DB_HOST", "localhost")
PORT = os.getenv("DB_PORT", "5432")
DB = os.getenv("DB_NAME", "retail_analytics")
engine = create_engine(f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB}")

print("Reading clean data...")
df = pd.read_csv("data/clean/transactions_clean.csv", parse_dates = ["InvoiceDate"], dtype = {"StockCode": str, "Invoice": str})


#----------- dim_customer-----------
dim_customer = (df.groupby('CustomerID')
                .agg(country = ('Country', lambda s: s.mode()[0]),
                     first_purchase_date = ('InvoiceDate', 'min'))
                .reset_index()
                .rename(columns = {'CustomerID': 'customer_id'}))
dim_customer['first_purchase_date'] = dim_customer.first_purchase_date.dt.date


# ---------- dim_product -----------
dim_product = (df.groupby('StockCode')['Description']
                .agg(lambda s: s.mode()[0] if not s.mode().empty else 'UNKNOWN')
                .reset_index()
                .rename(columns= {'StockCode': 'stock_code', 'Description': 'description'}))


# ---------- dim_date -----------
dates = pd.date_range(df.InvoiceDate.min().normalize(), df.InvoiceDate.max().normalize())
dim_date = pd.DataFrame({'date': dates.date})
dim_date['year'] = dates.year
dim_date['quarter'] = dates.quarter
dim_date['month'] = dates.month
dim_date['month_name'] = dates.strftime('%b')
dim_date['year_month'] = dates.strftime('%Y-%m')
dim_date['day_of_week'] = dates.strftime('%a')
dim_date['is_weekend'] = dates.dayofweek >= 5


# ---------- fact_transaction -----------
fact = pd.DataFrame({
    'invoice_no': df.Invoice,
    'stock_code': df.StockCode,
    'customer_id': df.CustomerID,
    'invoice_date': df.InvoiceDate.dt.date,
    'invoice_datetime': df.InvoiceDate,
    'quantity': df.Quantity,
    'unit_price': df.Price,
    'revenue': df.Revenue,
    'country': df.Country,
})


# Empty the tables first, so the script can be re-run safely
with engine.begin() as conn:
    conn.execute(text('TRUNCATE fact_transactions, dim_customer, dim_product, dim_date CASCADE')) 

print("Loading dimensions...")
dim_customer.to_sql('dim_customer', engine, if_exists = 'append', index = False)
dim_product.to_sql('dim_product', engine, if_exists = 'append', index = False)
dim_date.to_sql('dim_date', engine, if_exists = 'append', index = False)

print("Loading fact table...")
fact.to_sql('fact_transactions', engine, if_exists = 'append', index = False, chunksize = 20000, method = 'multi')


# ---------- Check the load -----------
with engine.connect() as con:
    db_rows = con.execute(text('SELECT COUNT(*) FROM fact_transactions')).scalar()
    db_rev = con.execute(text('SELECT SUM(revenue) FROM fact_transactions')).scalar()
print(f'Rows: CSV {len(fact):,} | DB {db_rows:,}')
print(f'Revenue: CSV {fact.revenue.sum():,.0f} | DB {float(db_rev):,.0f}')
print('Match!' if db_rows == len(fact) else 'MISMATCH - check the load')
