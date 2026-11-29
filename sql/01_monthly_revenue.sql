-- P36 — 01_monthly_revenue.sql: Q1 + Q6 — monthly revenue and its
-- trend, and which month was best / worst. Groups the fact at the
-- grain (one sale line) up to month via dim_date — the grain never
-- changes, only the grouping does.
-- Run: sqlite3 data/processed/khyber.db < sql/01_monthly_revenue.sql
-- (or via src/run_queries.py, which runs all sql/ files in order).

DROP TABLE IF EXISTS result_monthly_revenue;

CREATE TABLE result_monthly_revenue AS
SELECT
    d.year_month AS month,
    COUNT(*) AS sale_lines,
    COUNT(DISTINCT f.order_id) AS orders,
    COUNT(DISTINCT f.customer_key) AS customers,
    ROUND(SUM(f.line_amount_pkr), 2) AS revenue_pkr,
    ROUND(SUM(f.qty), 0) AS units_sold
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.year_month
ORDER BY d.year_month;
