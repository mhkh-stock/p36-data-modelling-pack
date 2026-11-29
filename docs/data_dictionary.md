# Data dictionary — Khyber Mart star schema (SAMPLE)

Every table, every column, every rule. If a column is not listed
here, it does not exist in the model.

## fact_sales — the fact (1,200 rows)

Grain: **one row = one sale line** (one order, one product, one
day, one store, one channel).

| Column | Type | Rule |
|---|---|---|
| sale_id | TEXT, PK | Sale-line key, S-nnnn. Unique; never reused. |
| date_key | INTEGER, FK → dim_date | YYYYMMDD of the sale date. |
| product_key | INTEGER, FK → dim_product | The product VERSION in effect on the sale date (SCD2 join). |
| customer_key | INTEGER, FK → dim_customer | Surrogate key of the buying customer. |
| store_key | INTEGER, FK → dim_store | Surrogate key of the shop. |
| channel_key | INTEGER, FK → dim_channel | Surrogate key of the channel. |
| order_id | TEXT | ORD-2025MM-nnnn. An order has 1–3 sale lines. |
| qty | INTEGER | Quantity sold. 1–4 depending on the product. |
| unit_price_pkr | REAL | The price in effect on the sale date — must equal the dim_product version's price for that date (checked by the load). |
| line_amount_pkr | REAL | qty × unit_price_pkr, always. |

## dim_date — the calendar (365 rows)

| Column | Type | Rule |
|---|---|---|
| date_key | INTEGER, PK | YYYYMMDD (e.g. 20250101). |
| full_date | TEXT, UNIQUE | ISO YYYY-MM-DD. |
| day_of_month | INTEGER | 1–31. |
| month | INTEGER | 1–12. |
| month_name | TEXT | January … December. |
| year_month | TEXT | YYYY-MM — the grouping every monthly query uses. |
| quarter | TEXT | Q1 … Q4. |
| day_of_week | TEXT | Monday … Sunday. |
| is_weekend | INTEGER | 1 = Saturday/Sunday, else 0. |

## dim_product — SCD Type 2 (23 rows: 20 products, 3 with 2 versions)

| Column | Type | Rule |
|---|---|---|
| product_key | INTEGER, PK | Surrogate key — one per VERSION, not per product. |
| product_id | TEXT | Natural key, PRD-nn. Same across versions of one product. |
| product_name | TEXT | e.g. "Basmati Rice 5kg". |
| category | TEXT | Groceries / Electronics / Home & Kitchen / Clothing. |
| unit_price_pkr | REAL | The price in this version. |
| valid_from | TEXT | ISO date, inclusive — the first day this price applies. |
| valid_to | TEXT | ISO date, inclusive — the last day this price applies (9999-12-31 while current). |
| is_current | INTEGER | 1 = the live version. Exactly one current row per product. |
| version_no | INTEGER | 1 = original price, 2 = after the change. |

Price changes in the sample: Ceiling Fan PKR 9,200 → 9,900 from
2025-04-01; Basmati Rice 5kg PKR 1,500 → 1,650 from 2025-07-01;
LED TV 43in PKR 46,000 → 43,500 from 2025-09-01.

## dim_customer — SCD Type 1 (300 rows)

| Column | Type | Rule |
|---|---|---|
| customer_key | INTEGER, PK | Surrogate key. |
| customer_id | TEXT, UNIQUE | Natural key, CUST-nnn. |
| customer_name | TEXT | Sample name (fictional). |
| segment | TEXT | Regular / Silver / Gold — CURRENT segment only (Type 1: overwritten, no history). |
| city | TEXT | Peshawar, Mardan, Nowshera, Charsadda, Kohat, Swabi, Abbottabad. |
| signup_date | TEXT | ISO date the customer first signed up. |
| segment_changed_2025 | INTEGER | 1 = this customer's segment changed during 2025 (24 customers). The old segment is not kept. |

## dim_store — static (3 rows)

| Column | Type | Rule |
|---|---|---|
| store_key | INTEGER, PK | Surrogate key. |
| store_id | TEXT, UNIQUE | ST-01 / ST-02 / ST-03. |
| store_name | TEXT | Khyber Mart — Main Bazaar / University Road / Saddar. |
| area | TEXT | Main Bazaar / University Road / Saddar. |

## dim_channel — static (3 rows)

| Column | Type | Rule |
|---|---|---|
| channel_key | INTEGER, PK | Surrogate key. |
| channel | TEXT, UNIQUE | Store / Online / WhatsApp. |

## Result tables (built by sql/01–05, via src/run_queries.py)

| Table | Rows | What it holds |
|---|---|---|
| result_monthly_revenue | 12 | Month, sale lines, orders, customers, revenue, units. |
| result_category_mix | 20 | Category × product: lines, units, revenue, share of total. |
| result_new_vs_returning | 2 | New vs returning: lines, orders, customers, revenue, share, avg line. "New" = the customer's first-ever order in this model. |
| result_price_history | 23 | One row per product version: price, valid range, current flag, lines, revenue. |
| result_channel_store | 9 | Store × channel: lines, orders, revenue, share. |

## KPIs (all from outputs/model_summary.json)

| KPI | Value (SAMPLE) |
|---|---|
| Total revenue | PKR 14,780,930 |
| Sale lines / orders / customers who bought | 1,200 / 729 / 276 |
| Top category | Electronics, PKR 8,968,000 (60.67%) |
| Top product by revenue | Smartphone 5G, PKR 2,912,000 |
| Top product by units | Sugar 5kg, 157 units |
| Best / worst month | Aug 2025, PKR 1,571,600 / Jan 2025, PKR 932,450 |
| New vs returning revenue | PKR 3,207,490 (21.7%) / PKR 11,573,440 (78.3%) |
| Old-price vs new-price revenue (3 changed products) | PKR 2,543,200 / PKR 1,459,350 |
| Top channel / top store | Store, PKR 7,666,020 / Main Bazaar, PKR 6,427,690 |
| Average orders per customer | 2.64 |
