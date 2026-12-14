import pandas as pd

RAW = 'data/raw/online_retail_II.xlsx'
CLEAN = 'data/clean/'

# ------- 1. Load both sheet ---------
print("Loading data (1-2 minutes)...")
sheets = pd.read_excel(RAW, sheet_name = None)
df = pd.concat(sheets.values(), ignore_index = True)
df.columns = ['Invoice', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'Price', 'CustomerID', 'Country']
print("Raw rows:", len(df))
print("Missing Values: \n", df.isnull().sum())

# ------- Cleaning Log --------
log = []
def record(step, before, after, reason):
    log.append({"Step": step, "Rows Before": before, "Rows Removed": before - after, "Reason": reason})

# ------- 2. Remove duplicates --------
b = len(df)
df = df.drop_duplicates()
record("Duplicates", b, len(df), 'Exact duplicate rows')

# -------- 3. Missing CustomerID --------
no_id = df[df.CustomerID.isna()]
print("Revenue with no customer ID:", round((no_id.Quantity * no_id.Price).sum()))
b = len(df)
df = df[df.CustomerID.notna()].copy()
df['CustomerID'] = df.CustomerID.astype(int)
record("Missing CustomerID", b, len(df), "Cannot be linked to a customer")

# ------- 4. Separate Cancellations --------
df['Invoice'] = df.Invoice.astype(str)
cancels = df[df.Invoice.str.startswith("C")]
b = len(df)
df = df[~df.Invoice.str.startswith("C")]
record("Cancellations", b, len(df), "Invoices starting with C (saved separately)")

# -------- 4b. Remove orders that were fully cancelled -----------
# A cancellation has the same customer, product and quantity (negative)
cancel_keys = cancels[['CustomerID', 'StockCode', 'Quantity']].copy()
cancel_keys['StockCode'] = cancel_keys.StockCode.astype(str)
cancel_keys['Quantity'] = cancel_keys.Quantity.abs()
cancel_keys = cancel_keys.drop_duplicates()
df['StockCode'] = df.StockCode.astype(str)
df = df.merge(cancel_keys, on = ['CustomerID', 'StockCode', 'Quantity'], how = 'left', indicator = True)
df = df[df['_merge'] == 'left_only'].drop(columns = '_merge')
record('Cancelled originals', b, len(df), 'Sales later cancelled in full (same customer, product, quantity)')


# ------ 5. Invalid quantity / prive -----
print("\nSample of negative/zero quantity rows: \n", df[df.Quantity <= 0].head(10))
print("\nSample of negative/zero price rows: \n", df[df.Price <= 0].head(10))
b = len(df)
df = df[(df.Quantity > 0) & (df.Price > 0)] 
record("Invalid Quantity/Price", b, len(df), "Zero or negative values")

# ------ 6. Non-Product Stock Codes -----
df["StockCode"] = df.StockCode.astype(str)
odd = df[~df.StockCode.str.match(r'^\d{5}')].StockCode.value_counts()
print("\nNon-standard stock codes: \n", odd.head(25))
non_products = ["POST", "M", "m", "DOT", "BANK CHARGES", "C2", "D", "PADS", "AMAZONFEE", "ADJUST", "ADJUST2", "TEST001", "TEST002", "S", "B"]
b = len(df)
df = df[~df.StockCode.isin(non_products)]
record("Non-product codes", b, len(df), "Postage, fees, manual adjustments")

# ------- 7. New columns --------
df["Revenue"] = df.Quantity * df.Price
df["InvoiceMonth"] = df.InvoiceDate.dt.to_period("M").astype(str)
df["Description"] = df.Description.str.strip().str.upper()

#------ 8. Summary --------
log_df = pd.DataFrame(log)
print("\n ====== CLEANING LOG =======")
print(log_df.to_string(index = False))
print("\n ====== SUMMARY =======")
print("Final rows:", len(df))
print("Customers:", df.CustomerID.nunique())
print("Orders:", df.Invoice.nunique())
print("Products:", df.StockCode.nunique())
print("Countries:", df.Country.nunique())
print("Revenue:", round(df.Revenue.sum()))
print("Date Range:", df.InvoiceDate.min(), 'to', df.InvoiceDate.max())

# ------ 9. Save --------
df.to_csv(CLEAN + 'transactions_clean.csv', index = False)
cancels.to_csv(CLEAN + 'cancellations.csv', index = False)
log_df.to_csv(CLEAN + 'cleaning_log.csv', index = False)
print("\nSaved to data/clean/")