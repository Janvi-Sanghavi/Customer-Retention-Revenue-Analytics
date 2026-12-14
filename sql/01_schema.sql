-- Star Schema for Customer Retention project
-- Grain of fact table: one product line on one invoice

DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_customer (
    customer_id INT PRIMARY KEY,
    country VARCHAR(60),
    first_purchase_date DATE
);

CREATE TABLE dim_product(
    stock_code VARCHAR(20) PRIMARY KEY,
    description VARCHAR(255)
);

CREATE TABLE dim_date(
    date DATE PRIMARY KEY,
    year INT,
    quarter INT,
    month INT,
    month_name VARCHAR(3),
    year_month VARCHAR(7),
    day_of_week VARCHAR(3),
    is_weekend BOOLEAN
);

CREATE TABLE fact_transactions (
    transaction_id SERIAL PRIMARY KEY,
    invoice_no VARCHAR(20) NOT NULL,
    stock_code VARCHAR(20) REFERENCES dim_product(stock_code),
    customer_id INT REFERENCES dim_customer(customer_id),
    invoice_date DATE REFERENCES dim_date(date),
    invoice_datetime TIMESTAMP,
    quantity INT CHECK (quantity > 0),
    unit_price NUMERIC(10, 3) CHECK (unit_price > 0),
    revenue NUMERIC(12, 2),
    country VARCHAR(60)
);

CREATE INDEX idx_factor_customer ON fact_transactions(customer_id);
CREATE INDEX idx_fact_date ON fact_transactions(invoice_date);
CREATE INDEX idx_fact_invoice ON fact_transactions(invoice_no);
