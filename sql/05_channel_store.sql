-- P36 — 05_channel_store.sql: Q5 + Q9 — which channel and which
-- store earn the most, and which store sells best through which
-- channel. Two conformed dimensions (store, channel) crossed on
-- the same fact — the cross works because both are conformed: the
-- same store and channel keys mean the same thing in every query.
-- Run: sqlite3 data/processed/khyber.db < sql/05_channel_store.sql
-- (or via src/run_queries.py, which runs all sql/ files in order).

DROP TABLE IF EXISTS result_channel_store;

CREATE TABLE result_channel_store AS
SELECT
    s.store_name,
    c.channel,
    COUNT(*) AS sale_lines,
    COUNT(DISTINCT f.order_id) AS orders,
    ROUND(SUM(f.line_amount_pkr), 2) AS revenue_pkr,
    ROUND(100.0 * SUM(f.line_amount_pkr)
          / (SELECT SUM(line_amount_pkr) FROM fact_sales), 2)
        AS revenue_share_pct
FROM fact_sales f
JOIN dim_store s ON s.store_key = f.store_key
JOIN dim_channel c ON c.channel_key = f.channel_key
GROUP BY s.store_name, c.channel
ORDER BY revenue_pkr DESC;
