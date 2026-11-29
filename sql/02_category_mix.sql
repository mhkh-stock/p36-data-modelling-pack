-- P36 — 02_category_mix.sql: Q2 + Q7 — revenue and units by
-- category, and the top products inside each category. The mix is
-- a share of the same total every other query uses, so the
-- category shares sum to 100%.
-- Run: sqlite3 data/processed/khyber.db < sql/02_category_mix.sql
-- (or via src/run_queries.py, which runs all sql/ files in order).

DROP TABLE IF EXISTS result_category_mix;

CREATE TABLE result_category_mix AS
SELECT
    p.category,
    p.product_name,
    COUNT(*) AS sale_lines,
    ROUND(SUM(f.qty), 0) AS units_sold,
    ROUND(SUM(f.line_amount_pkr), 2) AS revenue_pkr,
    ROUND(100.0 * SUM(f.line_amount_pkr)
          / (SELECT SUM(line_amount_pkr) FROM fact_sales), 2)
        AS revenue_share_pct
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category, p.product_name
ORDER BY revenue_pkr DESC;
