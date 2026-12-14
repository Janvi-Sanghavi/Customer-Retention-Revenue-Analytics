import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

os.makedirs('images', exist_ok = True)

# --------- 1. Load clean data --------------
df = pd.read_csv('data/clean/transactions_clean.csv', parse_dates = ['InvoiceDate'], dtype = {'StockCode': str, 'Invoice': str})

# --------- 2. Analysis date ---------------
analysis_date = df.InvoiceDate.max().normalize() + pd.Timedelta(days = 1)
print("Analysis date: ", analysis_date.date())

#------------ 3. Calculate R, F, M for each customer ----------
rfm = df.groupby('CustomerID').agg(
    Recency = ('InvoiceDate', lambda x: (analysis_date - x.max()).days),
    Frequency = ('Invoice', 'nunique'),
    Monetary = ('Revenue', 'sum'),
).reset_index()


# ------------ 4. Score each from 1 to 5 ---------------
# rank(method = 'first') breaks ties so qcut can split into 5 equal groups
rfm['R'] = pd.qcut(rfm.Recency.rank(method = 'first'), 5, labels = [5, 4, 3, 2, 1]).astype(int)
rfm['F'] = pd.qcut(rfm.Frequency.rank(method = 'first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm['M'] = pd.qcut(rfm.Monetary.rank(method = 'first'), 5, labels= [1, 2, 3, 4, 5]).astype(int)
rfm['FM'] = ((rfm.F + rfm.M) / 2).round().astype(int)


# ------------------ 5. Assign segments ---------------
def segment(row):
    r, fm = row.R, row.FM
    if r >= 4 and fm >=4: return 'Champions'
    if r >= 3 and fm >= 3: return 'Loyal Customers'
    if r >= 4 and fm <= 2 and row.F == 1: return 'New Customers'
    if r >= 3 and fm <= 2: return 'Potential Loyalists'
    if r <= 2 and fm >= 3: return 'At-Risk'
    if r == 2 and fm <= 2: return 'Hibernating'
    return 'Lost'

rfm['Segment'] = rfm.apply(segment, axis = 1)


# --------------- 6. Segment Summary ------------------
summary = rfm.groupby('Segment').agg(
    Customers = ('CustomerID', 'count'),
    Avg_Recency_Days = ('Recency', 'mean'),
    Avg_Orders = ('Frequency', 'mean'),
    Avg_Spend = ('Monetary', 'mean'),
    Total_Revenue = ('Monetary', 'sum'),
).round(1)
summary['Pct_Customers'] = (100 * summary.Customers / summary.Customers.sum()).round(1)
summary['Pct_Revenue'] = (100 * summary.Total_Revenue / summary.Total_Revenue.sum()).round(1)
summary = summary.sort_values('Total_Revenue', ascending= False)

print("\n ======= RFM Segments ==========")
print(summary.to_string())


# ------------ 7. Key numbers --------------
at_risk = rfm[rfm.Segment == 'At-Risk']
champions = rfm[rfm.Segment == 'Champions']
print(f'\nChampions: {len(champions):,} customers = {100 * champions.Monetary.sum() / rfm.Monetary.sum():.1f}% of revenue')
print(f'At-Risk : {len(at_risk):,} customers, past spend {at_risk.Monetary.sum():,.0f}')


# --------------- 8. Save results ----------------
rfm.to_csv('data/clean/rfm_segments.csv', index = False)

# --------------- 9. Chart ------------------
chart = summary[['Pct_Customers', 'Pct_Revenue']].reset_index().melt(
    id_vars = 'Segment', var_name = 'Measure', value_name = 'Percent')
chart['Measure'] = chart.Measure.map({'Pct_Customers': '% of customers','Pct_Revenue': '% of revenue'})
plt.figure(figsize=(11, 6))
ax = sns.barplot(data = chart, x = 'Percent', y = 'Segment', hue = 'Measure', palette = ['#9db4d9', '#1f3a73'])
for container in ax.containers:
    ax.bar_label(container, fmt='%.1f%%', padding=3, fontsize=9)
plt.title("Customer Segments: Share of Customers vs Share of Revenue")
plt.xlabel("Share (%)")
plt.ylabel('')
plt.legend(title = '')
plt.xlim(0, chart.Percent.max() + 10)
plt.tight_layout()
plt.savefig('images/rfm_customer_vs_revenue.png', dpi = 150)
plt.close()
print("\n Saved: data/clean/rfm_segments.csv and images/rfm_customers_vs_revenue.png")