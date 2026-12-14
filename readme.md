# Customer Retention & Revenue Analytics

**Which customers drive revenue, who is slipping away, and where can a UK online retailer win revenue back?**

An end-to-end analytics project on 1M+ real e-commerce transactions: Python cleaning, a PostgreSQL star schema, SQL analysis, RFM segmentation, cohort retention, hypothesis testing, customer lifetime value, and a 3-page Power BI dashboard.

**Tools:** Python (Pandas, SciPy, Matplotlib, Seaborn) · PostgreSQL · SQL · Power BI (DAX, Power Query) · Docker
**Data:** [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) — 1,067,371 transactions from a UK online retailer, Dec 2009 – Dec 2011

---

## Dashboard

![Overview](images/dashboard_overview.png)
![Customer Segments](images/dashboard_customer_segments.png)
![Cohort Analysis](images/dashboard_cohort_analysis.png)

---

## Key Findings

| # | Finding |
|---|---|
| 1 | **27% of customers (Champions) generate 71.6% of revenue**; the top 10% of customers generate 62.7%, and the top 20 customers alone 21.2% |
| 2 | **80% of new customers do not return in their second month**, but retention then holds steady at about 13–21% through month 12 |
| 3 | **682 At-Risk customers** (frequent, high-value buyers who stopped ordering) spent **£1.46M** in the past, about **£725K a year** |
| 4 | **Repeat customers spend 26.7% more per order** than one-time buyers (median £289 vs £228; Mann-Whitney U, p < 0.001; small effect size 0.18) |
| 5 | **£866K (5%) of recorded sales were later cancelled in full**; without matching cancellations to their original orders, revenue would be overstated |
| 6 | Revenue peaks every **November** (Christmas wholesale demand); the **UK is 83.6% of revenue** and no other country exceeds 3.3% |
| 7 | A typical customer reorders every **26 days** (median); December first-time buyers retain worst (9% in month 1) |

## Recommendations

| Finding | Action | Estimated impact |
|---|---|---|
| 682 At-Risk customers used to spend ~£725K/year | Personal win-back campaign | **~£72K/year** if 10% return |
| 80% of new customers don't return in month 2 | Second-order offer 2–3 weeks after first purchase (before the 26-day reorder gap) | **~£37K** if 10% of 1,611 one-time buyers reorder |
| Champions drive 71.6% of revenue | VIP tier, priority service, early stock access | Protects **~£11.6M** of revenue |
| Lost + Hibernating = 28% of customers, 3.5% of revenue | Low-cost email reminders only | Avoids wasted marketing spend |

---

## Data Cleaning

| Step | Rows removed | Reason |
|---|---|---|
| Duplicates | 34,335 | Exact duplicate rows |
| Missing Customer ID | 235,151 | Cannot be linked to a customer (£2.57M revenue checked before removal) |
| Cancellations | 18,390 | Invoices starting with "C" — kept in a separate table, not deleted |
| Cancelled originals | 12,624 | Original sales later cancelled in full (matched on customer, product and quantity) |
| Invalid quantity / price | 70 | Zero or negative values |
| Non-product codes | 2,846 | Postage, bank charges, manual adjustments (POST, M, BANK CHARGES…) |

**Final dataset:** 763,955 rows · 5,830 customers · 36,087 orders · £16.2M revenue
**Reconciliation:** row count and revenue match exactly between the cleaned CSV and PostgreSQL.

## Method

1. **Cleaning** (`scripts/01_data_cleaning.py`) — documented rules with an audit log of every removed row
2. **Data model** (`sql/01_schema.sql`) — PostgreSQL star schema: `fact_transactions` (grain: one product line on one invoice) with customer, product and date dimensions; primary/foreign keys, CHECK constraints and indexes
3. **Load** (`scripts/02_load_to_postgres.py`) — builds dimensions, loads the fact table, reconciles row counts and revenue
4. **SQL analysis** (`sql/02_business_analysis.sql`) — 13 business questions using CTEs, window functions (LAG, RANK, NTILE), cohort logic and `EXPLAIN ANALYZE`
5. **Cohort view** (`sql/03_cohort_view.sql`) — monthly cohort retention table for Power BI
6. **RFM segmentation** (`scripts/03_rfm_segmentation.py`) — Recency, Frequency, Monetary scores (1–5) mapped to 7 segments
7. **Statistics & CLV** (`scripts/04_stats_clv.py`) — Mann-Whitney U test, historical CLV by segment, revenue impact estimates
8. **Dashboard** (`dashboard/customer_retention_dashboard.pbix`) — 3 linked pages: Overview, Customer Segments, Cohort Analysis

## Limitations

- RFM uses past behaviour only; "inactive" (no order in 90+ days) is not confirmed churn
- About 23% of raw rows had no Customer ID and are excluded from customer-level analysis
- Cancellation matching uses customer, product and quantity, so a rare identical repeat order could also be removed
- The December 2009 cohort includes customers who were already buying before the data starts, so it is excluded from retention averages
- Revenue impact figures are estimates based on stated win-back rates, not measured results

## Project Structure

```
├── data/clean/cleaning_log.csv
├── scripts/
│   ├── 01_data_cleaning.py
│   ├── 02_load_to_postgres.py
│   ├── 03_rfm_segmentation.py
│   └── 04_stats_clv.py
├── sql/
│   ├── 01_schema.sql
│   ├── 02_business_analysis.sql
│   └── 03_cohort_view.sql
├── dashboard/customer_retention_dashboard.pbix
└── images/
```

## How to Run

1. Download `online_retail_II.xlsx` from the UCI link above into `data/raw/`
2. `pip install pandas numpy openpyxl sqlalchemy psycopg2-binary matplotlib seaborn scipy`
3. `python scripts/01_data_cleaning.py`
4. Start PostgreSQL (e.g. in Docker), create the database `retail_analytics`, run `sql/01_schema.sql`
5. Set your database password in `scripts/02_load_to_postgres.py`, then run it
6. Run `sql/02_business_analysis.sql` and `sql/03_cohort_view.sql`
7. `python scripts/03_rfm_segmentation.py` then `python scripts/04_stats_clv.py`
8. Open the `.pbix` in Power BI Desktop and refresh