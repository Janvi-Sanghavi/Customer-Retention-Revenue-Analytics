CREATE OR REPLACE VIEW vw_cohort_retention AS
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
counts AS (
    SELECT cohort_month, month_number, COUNT(DISTINCT customer_id) AS active_customers
    FROM activity
    GROUP BY cohort_month, month_number
)
SELECT TO_CHAR(c.cohort_month, 'YYYY-MM') AS cohort,
        c.month_number,
        c.active_customers,
        s.active_customers AS cohort_size,
        ROUND(100.0 * c.active_customers / s.active_customers, 1) AS retention_pct
FROM counts c
JOIN counts s ON c.cohort_month = s.cohort_month AND s.month_number = 0
WHERE c.cohort_month > '2009-12-01' AND c.month_number <= 12;

SELECT * FROM vw_cohort_retention LIMIT 10;