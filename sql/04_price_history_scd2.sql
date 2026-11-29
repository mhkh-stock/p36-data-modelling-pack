-- P36 — 04_price_history_scd2.sql: Q4 + Q10 — what price each
-- product carried at each point in the year, and how much revenue
-- came from the old price vs the new price. This is the query that
-- proves SCD Type 2 works: an old sale joins to the old version,
-- so its amount never changes when the price moves.
-- Run: sqlite3 data/processed/khyber.db < sql/04_price_history_scd2.sql
-- (or via src/run_queries.py, which runs all sql/ files in order).

DROP TABLE IF EXISTS result_price_history;

CREATE TABLE result_price_history AS
SELECT
    p.product_id,
    p.product_name,
    p.version_no,
    p.unit_price_pkr AS price_pkr,
    p.valid_from,
    p.valid_to,
    p.is_current,
    COUNT(f.sale_id) AS sale_lines,
    ROUND(COALESCE(SUM(f.line_amount_pkr), 0), 2) AS revenue_pkr
FROM dim_product p
LEFT JOIN fact_sales f ON f.product_key = p.product_key
GROUP BY p.product_key
ORDER BY p.product_name, p.version_no;
