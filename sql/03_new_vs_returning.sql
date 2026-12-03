-- P36 — 03_new_vs_returning.sql: Q3 + Q8 — how much revenue comes
-- from new vs returning customers, and how often customers buy.
-- "New" = the customer's FIRST-EVER order in this model: a sale line
-- counts as new when its date is the customer's first order date
-- (their first date_key in the fact); "returning" = any later order. The first-order date is computed from the fact itself, so
-- the answer stays true even though dim_customer is Type 1 and
-- keeps no segment history.
-- Run: sqlite3 data/processed/khyber.db < sql/03_new_vs_returning.sql
-- (or via src/run_queries.py, which runs all sql/ files in order).

DROP TABLE IF EXISTS result_new_vs_returning;

CREATE TABLE result_new_vs_returning AS
WITH first_order AS (
    SELECT customer_key, MIN(date_key) AS first_date_key
    FROM fact_sales
    GROUP BY customer_key
),
classified AS (
    SELECT
        f.*,
        CASE WHEN f.date_key = fo.first_date_key THEN 'new' ELSE 'returning' END
            AS customer_type
    FROM fact_sales f
    JOIN first_order fo ON fo.customer_key = f.customer_key
)
SELECT
    customer_type,
    COUNT(*) AS sale_lines,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(DISTINCT customer_key) AS customers,
    ROUND(SUM(line_amount_pkr), 2) AS revenue_pkr,
    ROUND(100.0 * SUM(line_amount_pkr)
          / (SELECT SUM(line_amount_pkr) FROM fact_sales), 2)
        AS revenue_share_pct,
    ROUND(AVG(line_amount_pkr), 2) AS avg_line_pkr
FROM classified
GROUP BY customer_type
ORDER BY customer_type;
