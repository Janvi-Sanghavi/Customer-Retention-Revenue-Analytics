-- Q1. Headline KPIs
SELECT
    ROUND(SUM(revenue), 0) AS total_revenue,
    COUNT(DISTINCT invoice_no) AS total_orders,
    COUNT(DISTINCT customer_id) AS total_customers,
    ROUND(SUM(revenue) / COUNT(DISTINCT invoice_no), 2) AS avg_order_value,
    ROUND(SUM(revenue) / COUNT(DISTINCT customer_id), 2) AS revenue_per_customer
FROM fact_transactions;

-- Q2. Monthly revenue and month-over-month growth
WITH monthly AS (
    SELECT d.year_month, SUM(f.revenue) AS revenue
    FROM fact_transactions f
    JOIN dim_date d ON f.invoice_date = d.date
    GROUP BY d.year_month
)
SELECT year_month,
    ROUND(revenue, 0) AS revenue,
    ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year_month))
            / LAG(revenue) OVER (ORDER BY year_month), 1) AS mom_growth_pct
FROM monthly
ORDER BY year_month;

-- Q3: Top 10 countries by revenue with % share
SELECT country,
        ROUND(SUM(revenue), 0) AS revenue,
        ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS pct_share
FROM fact_transactions
GROUP BY country
ORDER BY revenue DESC
LIMIT 10;


-- Q4: Top 10 products by revenue
SELECT * FROM (
    SELECT p.description,
            ROUND(SUM(f.revenue), 0) AS revenue,
            SUM(f.quantity) AS units_sold,
            RANK() OVER (ORDER BY SUM(f.revenue) DESC) AS revenue_rank
    FROM fact_transactions f
    JOIN dim_product p ON f.stock_code = p.stock_code
    GROUP BY p.description
) t
WHERE revenue_rank <= 10;


-- Q5: Repeat Purchase Rate
WITH orders_per_customer AS (
    SELECT customer_id, COUNT(DISTINCT invoice_no) AS orders
    FROM fact_transactions
    GROUP BY customer_id
)
SELECT COUNT(*) AS total_customers,
        SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
        ROUND(100.0 * SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_pct
FROM orders_per_customer;

-- Q6: How many new vs returning customers each month?
WITH first_month AS (
    SELECT customer_id, TO_CHAR(MIN(invoice_date), 'YYYY-MM') AS first_month
    FROM fact_transactions
    GROUP BY customer_id
),
monthly_customers AS (
    SELECT DISTINCT customer_id, TO_CHAR(invoice_date, 'YYYY-MM') AS year_month
    FROM fact_transactions
)
SELECT m.year_month,
        SUM(CASE WHEN m.year_month = fm.first_month THEN 1 ELSE 0 END) AS new_customers,
        SUM(CASE WHEN m.year_month > fm.first_month THEN 1 ELSE 0 END) AS returning_customers
FROM monthly_customers m
JOIN first_month fm ON m.customer_id = fm.customer_id
GROUP BY m.year_month
ORDER BY m.year_month; 

-- Q7: How much revenue comes from each 10% group of customers?
WITH customer_rev AS (
    SELECT customer_id, SUM(revenue) AS revenue
    FROM fact_transactions
    GROUP BY customer_id
),
ranked AS (
    SELECT *, NTILE(10) OVER (ORDER BY revenue DESC) AS decile
    FROM customer_rev
)
SELECT decile,
        COUNT(*) AS customers,
        ROUND(SUM(revenue), 0) AS revenue,
        ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS pct_of_total
FROM ranked
GROUP BY decile
ORDER BY decile;

-- Q8: Who are the top 20 customers, and their cumulative revenue share?
WITH customer_rev AS (
    SELECT customer_id, SUM(revenue) AS revenue
    FROM fact_transactions
    GROUP BY customer_id
)
SELECT customer_id,
        ROUND(revenue, 0) AS revenue,
        ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC)
                / SUM(revenue) OVER (), 1) AS cumulative_pct
FROM customer_rev
ORDER BY revenue DESC
LIMIT 20;

-- Q9: How many days do customers wait between orders?
WITH orders AS (
    SELECT customer_id, invoice_no, MIN(invoice_date) AS order_date
    FROM fact_transactions
    GROUP BY customer_id, invoice_no
),
gaps AS (
    SELECT customer_id,
            order_date - LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS days_gap
    FROM orders
)
SELECT ROUND(AVG(days_gap), 1) AS avg_days_between_orders,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY days_gap) AS median_days_between_orders
FROM gaps
WHERE days_gap IS NOT NULL;

-- Q10: How many customers have stopped buying(90+days) and what did they spend before?
WITH last_order AS (
    SELECT customer_id, MAX(invoice_date) AS last_date, SUM(revenue) AS lifetime_revenue
    FROM fact_transactions
    GROUP BY customer_id
)
SELECT COUNT(*) AS inactive_customers,
        ROUND(100.0 * COUNT(*) / (SELECT COUNT(DISTINCT customer_id) FROM fact_transactions), 1) AS pct_of_customers,
        ROUND(SUM(lifetime_revenue), 0) AS their_past_revenue
FROM last_order
WHERE (SELECT MAX(invoice_date) FROM fact_transactions) - last_date > 90;

-- Q11. Cohort retention: of the customers who first bought in a month, how many are still buying 1,2,3.... months lateer?
WITH first_purchase AS (
    SELECT customer_id, DATE_TRUNC('month', MIN(invoice_date)) AS cohort_month
    FROM fact_transactions
    GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT f.customer_id, fp.cohort_month,
            (EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', f.invoice_date), fp.cohort_month)) * 12
            + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', f.invoice_date), fp.cohort_month)))::INT AS month_number
    FROM fact_transactions f
    JOIN first_purchase fp ON f.customer_id = fp.customer_id
),
cohort_counts AS (
    SELECT cohort_month, month_number, COUNT(DISTINCT customer_id) AS active_customers
    FROM activity
    GROUP BY cohort_month, month_number
)
SELECT TO_CHAR(c.cohort_month, 'YYYY-MM') AS cohort,
        s.active_customers AS cohort_size,
        ROUND(100.0 * MAX(CASE WHEN c.month_number = 1 THEN c.active_customers END) / s.active_customers, 1) AS m1_pct,
        ROUND(100.0 * MAX(CASE WHEN c.month_number = 2 THEN c.active_customers END) / s.active_customers, 1) AS m2_pct,
        ROUND(100.0 * MAX(CASE WHEN c.month_number = 3 THEN c.active_customers END) / s.active_customers, 1) AS m3_pct,
        ROUND(100.0 * MAX(CASE WHEN c.month_number = 6 THEN c.active_customers END) / s.active_customers, 1) AS m6_pct,
        ROUND(100.0 * MAX(CASE WHEN c.month_number = 12 THEN c.active_customers END) / s.active_customers, 1) AS m12_pct
FROM cohort_counts c
JOIN cohort_counts s ON c.cohort_month = s.cohort_month AND s.month_number = 0
GROUP BY c.cohort_month, s.active_customers
ORDER BY c.cohort_month;

-- Q12: 3-month rolling average revenue(smooths out monthly ups and downs)
WITH monthly AS (
    SELECT d.year_month, SUM(f.revenue) AS revenue
    FROM fact_transactions f
    JOIN dim_date d ON f.invoice_date = d.date
    GROUP BY d.year_month
)
SELECT year_month,
        ROUND(revenue, 0) AS revenue,
        ROUND(AVG(revenue) OVER (ORDER BY year_month
                ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS rolling_3m_avg
FROM monthly
ORDER BY year_month;

-- Q13: How fast does a queery run?
EXPLAIN ANALYZE
SELECT customer_id, SUM(revenue)
FROM fact_transactions
WHERE invoice_date >= '2011-01-01'
GROUP BY customer_id;