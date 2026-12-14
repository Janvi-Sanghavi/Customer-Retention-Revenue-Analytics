import pandas as pd
from scipy import stats

df = pd.read_csv('data/clean/transactions_clean.csv', parse_dates = ['InvoiceDate'],
                 dtype = {'StockCode': str, 'Invoice': str})
rfm = pd.read_csv('data/clean/rfm_segments.csv')

# Part A: Do repeat customers spend more per order than one time customers?
# H0: There is no difference in order value between the two groupd
# H1: Repeat customers have higher order values
# Test: Mann-Whitney U (order values are very skewed, so not a t-test)

orders = df.groupby(['CustomerID', 'Invoice']).Revenue.sum().reset_index()
avg_order = orders.groupby('CustomerID').Revenue.mean()
n_orders = orders.groupby("CustomerID").Invoice.nunique()

repeat = avg_order[n_orders >= 2]
one_time = avg_order[n_orders == 1]

u, p = stats.mannwhitneyu(repeat, one_time, alternative = 'greater')
effect = 2 * u / (len(repeat) * len(one_time)) - 1 # ranl-biserial: 0.1 small, 0.3 medium, 0.5 large

print("===== HYPOTHESIS TEST ====")
print(f"Repeat customers : {len(repeat):,} | median order value {repeat.median():.2f}")
print(f"One-Time customers: {len(one_time):,} | median order value {one_time.median():.2f}")
print(f"Difference in medians: {100 * (repeat.median() / one_time.median() - 1):.1f}%")
print(f"p-value: {p:.2e}")
print(f"Effect size: {effect:.2f}")
print("Result:", "Reject H0 - repeat customers spend more per order"
      if p < 0.05 else "Fail to reject H0 - no significant difference")

# Part B: Customer Lifetime Value
cust = df.groupby("CustomerID").agg(
    Revenue = ('Revenue', 'sum'),
    Orders = ("Invoice", "nunique"),
).reset_index()
clv = cust.merge(rfm[['CustomerID', 'Segment']], on = 'CustomerID')
print("\n ==== Customer Lifetime Value By Segment =====")

seg = clv.groupby("Segment").agg(
    Customers = ("CustomerID", "count"),
    Avg_CLV = ("Revenue", "mean"),
    Median_CLV = ("Revenue", "median"),
    Avg_Orders = ('Orders', 'mean'),
).round(1).sort_values('Avg_CLV', ascending = False)
print(seg.to_string())
print(f"\n Average CLV (all customers): {cust.Revenue.mean():,.0f} | Median: {cust.Revenue.median():,.0f}")

# ------ Part C: Business Impact - money for your recommendations
months = (df.InvoiceDate.max() - df.InvoiceDate.min()).days / 30.44
at_risk = clv[clv.Segment == "At-Risk"]
at_risk_yearly = at_risk.Revenue.sum() / months * 12 # what they used to spend per year

print('\n ==== BUSINESS IMPACT ====')
print(f'At-Risk: {len(at_risk):,} customers, used to spend about {at_risk_yearly:,.0f} per year')
for pct in (0.05, 0.10, 0.20):
    print(f"Win back {int(pct * 100)} % -> about {at_risk_yearly * pct:,.0f} per year")

one_timers = n_orders[n_orders == 1].index
second_order_value = one_time.median()
print(f'\n One-time buyers: {len(one_timers):,}')
print(f"If 10% place a 2nd order -> about {len(one_timers) * 0.10 * second_order_value:,.0f}")
clv.to_csv('data/clean/customer_clv.csv', index = False)
print("\n Saved: data/clean/customer_clv.csv")