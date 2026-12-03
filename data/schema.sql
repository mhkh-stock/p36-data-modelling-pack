-- P36 — Data Modelling Pack: the physical star schema (Khyber Mart).
-- The model, in one file:
--   fact_sales     — one row per sale line (the grain, stated below)
--   dim_date       — one row per calendar day of 2025 (365 rows)
--   dim_product    — SCD Type 2: a new row when a price changes, so an
--                     old sale keeps its old price forever
--   dim_customer   — SCD Type 1: segment is overwritten in place, so
--                     only the current segment survives (see the docs
--                     for why that choice is right for segment)
--   dim_store      — the 3 shops (static dimension)
--   dim_channel    — Store / Online / WhatsApp (static dimension)
-- Grain statement: ONE ROW OF fact_sales = ONE SALE LINE on one
-- order, one product, one day, one store, one channel. Nothing in
-- this fact is ever aggregated twice, because the grain is fixed
-- here and every query in sql/ groups from it.
-- Surrogate keys (product_key, customer_key, ...) are the join keys.
-- Natural keys (product_id, customer_id) are kept as attributes so
-- the business can still find its own codes. The .db rebuilds from
-- the scripts and is never committed.
-- Run: sqlite3 data/processed/khyber.db < data/schema.sql
-- (or via src/load_data.py, which runs the schema; the five
-- sql/ files are run by src/run_queries.py, not by load_data.py).

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_store;
DROP TABLE IF EXISTS dim_channel;
DROP TABLE IF EXISTS result_monthly_revenue;
DROP TABLE IF EXISTS result_category_mix;
DROP TABLE IF EXISTS result_new_vs_returning;
DROP TABLE IF EXISTS result_price_history;
DROP TABLE IF EXISTS result_channel_store;

-- ---------- dim_date: the conformed calendar ----------
-- date_key is YYYYMMDD as an integer (20250101), so a join never
-- needs a string parse. One row per day of 2025.
CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,   -- YYYYMMDD
    full_date       TEXT NOT NULL UNIQUE,  -- ISO YYYY-MM-DD
    day_of_month    INTEGER NOT NULL,
    month           INTEGER NOT NULL,      -- 1-12
    month_name      TEXT NOT NULL,
    year_month      TEXT NOT NULL,         -- YYYY-MM
    quarter         TEXT NOT NULL,         -- Q1..Q4
    day_of_week     TEXT NOT NULL,
    is_weekend      INTEGER NOT NULL       -- 1 = Saturday/Sunday
);

-- ---------- dim_product: SCD Type 2 on price ----------
-- A price change closes the old row (valid_to = day before the
-- change, is_current = 0) and opens a new row (valid_from = the
-- change date, is_current = 1). At any date exactly one row per
-- product is current — src/checks.py proves it, including that no
-- two versions of one product overlap.
CREATE TABLE dim_product (
    product_key     INTEGER PRIMARY KEY,   -- surrogate key
    product_id      TEXT NOT NULL,         -- natural key, e.g. PRD-01
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    unit_price_pkr  REAL NOT NULL,         -- the price in this version
    valid_from      TEXT NOT NULL,         -- ISO date, inclusive
    valid_to        TEXT NOT NULL,         -- ISO date, inclusive
    is_current      INTEGER NOT NULL,      -- 1 = the live version
    version_no      INTEGER NOT NULL       -- 1 = original, 2 = after change
);

-- ---------- dim_customer: SCD Type 1 on segment ----------
-- Segment is overwritten in place: there is ONE row per customer
-- and it always shows today's segment. Old segments are NOT kept,
-- because no business question in this model asks "what segment
-- was this customer in March?" — the question is "what segment are
-- they in now, and how much have they spent?" Keeping history
-- would cost a join on every query and answer nothing. The choice
-- is justified in docs/modelling_guide.md.
CREATE TABLE dim_customer (
    customer_key    INTEGER PRIMARY KEY,   -- surrogate key
    customer_id     TEXT NOT NULL UNIQUE,  -- natural key, CUST-nnn
    customer_name   TEXT NOT NULL,
    segment         TEXT NOT NULL,         -- Regular / Silver / Gold
    city            TEXT NOT NULL,
    signup_date     TEXT NOT NULL,         -- ISO date
    segment_changed_2025 INTEGER NOT NULL  -- 1 = segment changed in 2025
                                           -- (old value lost, by Type 1 design)
);

-- ---------- dim_store: static ----------
CREATE TABLE dim_store (
    store_key       INTEGER PRIMARY KEY,
    store_id        TEXT NOT NULL UNIQUE,  -- ST-01..
    store_name      TEXT NOT NULL,
    area            TEXT NOT NULL
);

-- ---------- dim_channel: static ----------
CREATE TABLE dim_channel (
    channel_key     INTEGER PRIMARY KEY,
    channel         TEXT NOT NULL UNIQUE   -- Store / Online / WhatsApp
);

-- ---------- fact_sales: the grain is one sale line ----------
CREATE TABLE fact_sales (
    sale_id         TEXT PRIMARY KEY,      -- S-nnnn, the sale-line key
    date_key        INTEGER NOT NULL REFERENCES dim_date(date_key),
    product_key     INTEGER NOT NULL REFERENCES dim_product(product_key),
    customer_key    INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    store_key       INTEGER NOT NULL REFERENCES dim_store(store_key),
    channel_key     INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    order_id        TEXT NOT NULL,
    qty             INTEGER NOT NULL,
    unit_price_pkr  REAL NOT NULL,         -- price in effect on the sale date
    line_amount_pkr REAL NOT NULL          -- qty x unit_price, always
);

-- result_monthly_revenue, result_category_mix,
-- result_new_vs_returning, result_price_history and
-- result_channel_store are built by sql/01..05 (CREATE TABLE AS),
-- run by src/run_queries.py — each sql/ file stays the source of
-- truth for its own answer.
