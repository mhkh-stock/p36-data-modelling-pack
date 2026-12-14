# P36 — Data Modelling Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer shops and small retailers: design the data model first, before anyone builds a warehouse or a dashboard on top of it.

This document explains the whole project in order. It covers the problem, the data, the model, the SQL, the outputs, the checks, and the limits. Every number in this document comes from the code or the data in this repo. I checked each number before writing it.

One warning first, because it matters. Khyber Mart is not a real shop. The customers, the products, and the 1,200 sale lines are synthetic SAMPLE data. I generated them in this repo with a fixed seed, 36. The files carry the `_SAMPLE` label for that reason. The method is the real product here. The same questions, grain, schema, and five SQL queries run on a client's real sales file. The 3 price changes in the sample were set on purpose. They exist so the price-history design can be proven against them, row for row.

## 1. Overview

This project turns 10 business questions into a star schema a warehouse can actually be built on.

The input is three files: sales, products, and customers. The outputs are:

- A SQLite star schema: one fact table, `fact_sales`, and five dimensions — date, product, customer, store, and channel.
- Five kept SQL queries in `sql/`. Together they answer the 10 business questions.
- An Excel workbook with 8 sheets. The headline numbers are mostly live formulas.
- A 3-page PDF modelling report.
- Three images: the star-schema diagram, a price-change timeline, and monthly revenue stacked by category.
- A machine-readable JSON summary and a CSV with the 10 questions and their computed answers.
- Three design documents: a conceptual model, a data dictionary, and a modelling guide.

The sample covers Jan–Dec 2025 for a fictional general store in Peshawar with 3 shops and 3 channels: Store, Online, and WhatsApp. It holds 1,200 sale lines, 729 orders, and 276 customers who bought. Total revenue is PKR 14,780,930.

Two design choices carry the whole pack. The first is questions before tables. I wrote the 10 questions before a single table existed. A table no question needs does not exist in this model. The second is history, decided per attribute. Product price is SCD Type 2: a price change opens a new version row, so an old sale keeps its old price forever. Customer segment is SCD Type 1: it is overwritten in place, because no question asks what segment a customer was in last March. Section 6 explains both.

The tools are plain on purpose:

- SQL on SQLite, through Python's built-in `sqlite3` module. No database server.
- Python 3.12 for data generation, loading, queries, charts, workbook, report, and checks. No pandas.
- `openpyxl` for the workbook, `reportlab` for the PDF, `matplotlib` and `numpy` for the charts and diagram. All four are pinned in `requirements.txt`.

There is no server and no paid service in this project. Everything runs locally from the repo.

## 2. Business problem

A shop that wants to analyse its sales usually asks for a dashboard first. That is the wrong order. A dashboard on top of undesigned tables shows whatever the tables happen to allow. When a price changes, last year's revenue quietly changes with it. When two reports group the same sales two different ways, the totals stop agreeing, and nobody knows which one to trust.

The real question behind this pack is the one in the README: "Give me a model my warehouse can actually be built on."

That question breaks into smaller ones. Which questions must the data answer? What is one row of sales — one order, or one line on an order? What is measured, and what is it sliced by? When a price changes, does history move? When a customer changes segment, does anyone care what it was before?

I turned that into 10 business questions, written before any table:

| # | Business question | Answered by |
|---|---|---|
| Q1 | What is our monthly revenue, and is it growing or falling? | `sql/01_monthly_revenue.sql` |
| Q2 | Which category brings the most revenue, and how has the mix changed? | `sql/02_category_mix.sql` |
| Q3 | How much revenue comes from new customers vs returning customers? | `sql/03_new_vs_returning.sql` |
| Q4 | What price did each product carry at each point in the year? | `sql/04_price_history_scd2.sql` |
| Q5 | Which channel and which store earn the most? | `sql/05_channel_store.sql` |
| Q6 | Which month was the best, and which was the worst? | `sql/01_monthly_revenue.sql` |
| Q7 | Which products sell the most — by units and by revenue? | `sql/02_category_mix.sql` |
| Q8 | How many customers bought, and how often does each one buy? | `sql/03_new_vs_returning.sql` |
| Q9 | Which store sells best through which channel? | `sql/05_channel_store.sql` |
| Q10 | If a price changes tomorrow, will old sales keep their old price? | `sql/04_price_history_scd2.sql` |

This is a design pack, not a warehouse build and not a dashboard. It says what to build, in what order, and which history to keep. A shop that does this step first builds its warehouse once, correctly. A shop that skips it rebuilds the warehouse when the first price change breaks last year's numbers.

## 3. What it delivers

The client gets a model, a worked example that proves the model works, and the method written down so their team can extend it.

Concretely, the pack delivers:

- The 10 business questions, agreed before any table, each mapped to the query that answers it.
- A conceptual model (`docs/conceptual_model.md`): 10 entities and their relationships as a Mermaid ER diagram, with no keys or types. That is the business view.
- A physical star schema (`data/schema.sql`): fact plus five dimensions, surrogate keys, the grain stated in one sentence, and the SCD columns.
- A built SQLite database (`data/processed/khyber.db`) loaded from the three input files. It is never committed. It rebuilds from the scripts.
- Five kept SQL queries that answer the 10 questions and stay with the client as runnable answers.
- The computed answers (`outputs/business_questions_answers.csv`) and the headline numbers (`outputs/model_summary.json`).
- An 8-sheet Excel workbook with live formulas, including MAXIFS, MINIFS, and AGGREGATE lookups.
- A 3-page PDF report: the model, the headline numbers, the monthly and category tables, and the price-history story.
- The rendered star-schema diagram and two charts.
- A data dictionary: every table, every column, every rule.
- A modelling guide: the method step by step, including the SCD Type 0/1/2/3 decision table.
- A verification suite, `src/checks.py`, with 365 automated checks. All 365 pass on the sample.

Headline numbers from the SAMPLE, each one recomputed from the loaded data:

- 1,200 sale lines, 729 orders, 276 customers bought, 1,848 units sold, revenue PKR 14,780,930.
- Top category Electronics: PKR 8,968,000, which is 60.67% of revenue.
- Top product by revenue: Smartphone 5G, PKR 2,912,000. Top product by units: Sugar 5kg, 157 units.
- Best month Aug 2025: PKR 1,571,600. Worst month Jan 2025: PKR 932,450.
- Returning customers bring PKR 11,573,440 (78.3%). New customers bring PKR 3,207,490 (21.7%).
- 3 price changes, all Type 2. Old-price versions earned PKR 2,543,200. New-price versions earned PKR 1,459,350.
- Top channel Store: PKR 7,666,020. Top store Main Bazaar: PKR 6,427,690. Best store and channel pair: Main Bazaar through Store, PKR 2,918,080.

Every one of the five queries agrees on the PKR 14,780,930 total. That is not a coincidence. Every query reads the same fact at the same grain, so they can only disagree if one of them changes the grain. The checks prove none of them did.

## 4. Data

All data in this repo is SAMPLE data. Khyber Mart, its 3 shops, its customers, and its products are fictional. `src/generate_data.py` generates the three files with seed 36. Re-running it regenerates byte-identical files. I verified that in a clean copy.

The three input files live in `data/raw/`:

| File | Rows | Grain | What it holds |
|---|---|---|---|
| `sales_SAMPLE.csv` | 1,200 | One row per sale line | Sale id, date, order id, customer, product, store, channel, qty, unit price, line amount |
| `products_SAMPLE.csv` | 20 | One row per product | Product id, name, category, base price, price-change date, new price, current price |
| `customers_SAMPLE.csv` | 300 | One row per customer | Customer id, name, current segment, city, signup date, segment-changed flag |
| `data_manifest.json` | — | — | Seed, counts, total revenue, and the price-change contract the checks verify |

The sales file covers Jan–Dec 2025, exactly 100 sale lines per month. That even spread is a property of the generator, not of any real shop. An order has 1 to 3 sale lines: 350 orders have 1 line, 287 have 2, and 92 have 3. Quantity per line runs from 1 to 4, depending on the product. Every line amount equals qty times unit price. I recomputed that on all 1,200 lines.

The catalogue has 20 products in 4 categories: Groceries, Electronics, Home & Kitchen, and Clothing, 5 products each. Base prices run from PKR 640 (Sugar 5kg) to PKR 52,000 (Smartphone 5G). Three products changed price during 2025:

| Product | Old price | New price | From |
|---|---|---|---|
| Ceiling Fan | PKR 9,200 | PKR 9,900 | 2025-04-01 |
| Basmati Rice 5kg | PKR 1,500 | PKR 1,650 | 2025-07-01 |
| LED TV 43in | PKR 46,000 | PKR 43,500 | 2025-09-01 |

The other 17 products never changed price. Their price-change columns are empty. One of the three changes is a price cut, on purpose. Type 2 handles a cut exactly like a rise. The version is what matters, not the direction.

The customer pool has 300 customers. Segments are Regular (178), Silver (85), and Gold (37) — current segment only. Cities are Peshawar, Mardan, Nowshera, Charsadda, Kohat, Swabi, and Abbottabad. 276 of the 300 bought during 2025. 24 never bought. 24 customers changed segment during 2025. Only the count and a flag survive, because segment is Type 1. The old segment values are gone by design, not by accident.

How the sample was generated matters for reading the results. Channel weights are Store 52%, Online 33%, WhatsApp 15%. Store weights are Main Bazaar 45%, University Road 35%, Saddar 20%. Products are picked uniformly, so each product gets roughly the same number of lines. That is why Electronics dominates revenue: its prices are far higher, not because it sells more lines. Electronics has 294 lines, the fewest of the four categories, and still takes 60.67% of the money. The sample proves the model. It does not prove anything about a real market.

## 5. Architecture / pipeline

The pipeline is a straight line of small scripts. Each step reads the previous step's output. Nothing runs on a schedule and nothing calls a network.

```
10 business questions ──▶ grain (one sale line) ──▶ star schema
data/raw/sales_SAMPLE.csv (1,200) ──▶ fact_sales (1,200)
data/raw/products_SAMPLE.csv (20) ──▶ dim_product (23 rows: 3 SCD2 versions)
data/raw/customers_SAMPLE.csv (300) ──▶ dim_customer (300, Type 1)
calendar 2025 ──▶ dim_date (365) · stores (3) · channels (3)
        (src/load_data.py: schema -> dims -> fact, data/schema.sql)
                                  │
                                  ▼
               sql/01_monthly_revenue.sql ──▶ result_monthly_revenue (12)
               sql/02_category_mix.sql    ──▶ result_category_mix (20)
               sql/03_new_vs_returning.sql──▶ result_new_vs_returning (2)
               sql/04_price_history_scd2.sql▶ result_price_history (23)
               sql/05_channel_store.sql   ──▶ result_channel_store (9)
                                  │
                                  ▼
               src/run_queries.py ──▶ model_summary.json
                                  │   + business_questions_answers.csv
                                  ▼
               src/build_diagram.py + src/build_charts.py ──▶ 3 images
               src/build_workbook.py ──▶ data_modelling_workbook_SAMPLE.xlsx
               src/build_report.py   ──▶ data_modelling_report_SAMPLE.pdf (3 pages)
                                  ▲ src/checks.py verifies all of it (incl. LibreOffice recalc)
```

Step by step:

1. `src/generate_data.py` writes the three SAMPLE files and the manifest. For a real client this step is replaced by the client's own files. It must not be run over client data, because it overwrites the three files with the sample.
2. `src/load_data.py` builds the database. It validates the files first, then runs `data/schema.sql`, builds the dimensions, and loads the fact. It builds into a temporary database and only replaces `data/processed/khyber.db` after a clean load. A failed load leaves the previous database untouched.
3. `src/run_queries.py` runs the five SQL files in order. Each one drops and recreates its result table. Then it reads the result tables and writes `outputs/model_summary.json` and `outputs/business_questions_answers.csv`.
4. `src/build_diagram.py` renders the star-schema diagram from the summary counts. `src/build_charts.py` renders the price timeline from the summary and the monthly category chart from a direct database query.
5. `src/build_workbook.py` builds the workbook from the database, the summary, the answers, and two of the images.
6. `src/build_report.py` builds the 3-page PDF from the summary, the answers, and two of the images.
7. `src/checks.py` verifies everything. Section 9 covers it.

The load deserves one paragraph of its own, because it is where the model is enforced. Before touching the database, `load_data.py` checks that the required columns exist, that every sale names a known customer and a known product, that every date and number parses, and that every line amount equals qty times price. Then it builds the dimensions. Stores and channels are derived from the values actually present in the sales file, not from a fixed list. The calendar spans every year present in the sales file. Product versions are built from the price-change columns. Each fact row then joins to the product version valid on its sale date. If the fact's unit price disagrees with that version's price on any row, the whole load fails and nothing is kept. On the sample, all 1,200 rows agree.

`outputs/model_summary.json` is the single source for headline numbers. The workbook, the report, and the diagram read it. The README and package note quote it. Numbers are recomputed from the loaded data, never typed into the builders. A few labels are still typed, and section 12 names them.

## 6. Database design

The physical model is a star schema in SQLite. One fact table in the middle. Five dimension tables around it. Five result tables built by the queries. The full DDL is `data/schema.sql`, and the grain is stated at the top of that file.

The grain, in one sentence: one row of `fact_sales` is one sale line — one order, one product, one day, one store, one channel. This is the most important decision in the model. A coarser grain, one row per order, would lose the product split and Q2 and Q7 could never be answered. A finer grain would bloat the fact for no question asked. Every query groups up from this grain. The grain never changes.

### fact_sales — 1,200 rows

| Column | Type | Rule |
|---|---|---|
| `sale_id` | TEXT, primary key | Sale-line key, S-0001 to S-1200. Unique, never reused. |
| `date_key` | INTEGER, foreign key | YYYYMMDD of the sale date, joins to `dim_date`. |
| `product_key` | INTEGER, foreign key | The product version in effect on the sale date. This is the SCD2 join. |
| `customer_key` | INTEGER, foreign key | Surrogate key of the buying customer. |
| `store_key` | INTEGER, foreign key | Surrogate key of the shop. |
| `channel_key` | INTEGER, foreign key | Surrogate key of the channel. |
| `order_id` | TEXT | The order this line belongs to. There is no order table. |
| `qty` | INTEGER | Quantity sold, 1 to 4 in the sample. |
| `unit_price_pkr` | REAL | The price in effect on the sale date. |
| `line_amount_pkr` | REAL | Qty times unit price, always. |

What is measured goes in the fact: qty, unit price, line amount. What it is sliced by goes in dimensions. The order survives only as `order_id` on the fact, because no question needs order-level attributes. Orders are counted with `COUNT(DISTINCT order_id)`. If a client later needs a discount or delivery fee per order, the order becomes a dimension or a second fact. That is a deliberate extension, not an oversight.

### dim_date — 365 rows

One row per calendar day of 2025. `date_key` is YYYYMMDD as an integer, so a join never needs a string parse. Columns: `full_date` (ISO, unique), `day_of_month`, `month`, `month_name`, `year_month` (YYYY-MM), `quarter` (Q1 to Q4), `day_of_week`, and `is_weekend`. Every monthly query groups by `year_month` from this table. No query cuts a month out of a date string. That is what conformed means in practice: every query's "month" is the same month.

### dim_product — 23 rows, SCD Type 2 on price

One row per product version, not per product. 20 products, 23 rows, because 3 products have 2 versions each.

| Column | Rule |
|---|---|
| `product_key` | Surrogate key. One per version. Two versions of one product have two keys. |
| `product_id` | Natural key, PRD-01 to PRD-20. The same across versions. |
| `product_name`, `category` | Repeated on each version row. |
| `unit_price_pkr` | The price in this version. |
| `valid_from`, `valid_to` | Inclusive ISO dates this price applies. The current version runs to 9999-12-31. |
| `is_current` | 1 for the live version. Exactly one current row per product. |
| `version_no` | 1 for the original price, 2 after the change. |

A price change closes the old row: its `valid_to` becomes the day before the change and `is_current` becomes 0. A new row opens on the change date. A sale before the change joins to the old version and keeps the old price. A sale on or after the change joins to the new version. Category sits on this table as an attribute, because 4 categories are too small for their own table. Category has no history of its own. If a product moved category, both version rows would need the same edit, and past sales would show the new category.

### dim_customer — 300 rows, SCD Type 1 on segment

One row per customer. `customer_key` is the surrogate key. `customer_id` (CUST-001 to CUST-300) is the natural key and is unique. Columns: name, segment, city, signup date, and `segment_changed_2025`, a flag that is 1 for the 24 customers whose segment changed. Segment is overwritten in place. The table always shows today's segment. Old segments are not kept anywhere, because no question asks for them. Keeping that history would cost a join on every query and answer nothing.

### dim_store — 3 rows, and dim_channel — 3 rows

`dim_store` holds Main Bazaar, University Road, and Saddar, each with its natural key (ST-01 to ST-03) and area. `dim_channel` holds Store, Online, and WhatsApp. Both are static, conformed dimensions. The same store key and channel key mean the same thing in every query. That is why Q9 works: crossing two conformed dimensions on one fact only means something when both are shared, not redefined per query. The load derives both tables from the values present in the sales file. A store id the loader does not know gets its own id as its name, so nothing is silently dropped.

### Keys, naming, and result tables

Surrogate keys are what joins use. They never change when the business renames something, and they are what makes Type 2 work. Natural keys stay in the dimensions as attributes so the business can find its own codes. Nothing joins on a name. Names change. Keys do not.

Naming follows the guide: `fact_<thing>` and `dim_<thing>` for tables, `<thing>_key` for surrogate keys, `<thing>_id` for natural keys, `<measure>_pkr` for money so a query never silently mixes currencies, and `result_<question>` for result tables.

The five result tables are built by `sql/01` to `sql/05` with `CREATE TABLE AS`. Each SQL file stays the source of truth for its own answer:

| Result table | Rows | Holds |
|---|---|---|
| `result_monthly_revenue` | 12 | Month, sale lines, orders, customers, revenue, units |
| `result_category_mix` | 20 | Category and product: lines, units, revenue, share of total |
| `result_new_vs_returning` | 2 | New vs returning: lines, orders, customers, revenue, share, average line |
| `result_price_history` | 23 | One row per product version: price, valid range, current flag, lines, revenue |
| `result_channel_store` | 9 | Store and channel: lines, orders, revenue, share |

Result tables carry no primary keys or foreign keys. They are rebuilt from the fact on every run, so they are answers, not stored truth. The fact's foreign keys are declared in the DDL. SQLite does not enforce foreign keys unless `PRAGMA foreign_keys` is switched on, and the loader does not switch it on. Referential integrity is instead proven by the checks, which query for orphan fact rows on all five keys. Section 12 returns to this.

## 7. Transformation & analysis logic

There is no cleaning stage in the usual sense. The input files are already at the grain. The transformation is the modelling itself: files become dimensions and a fact, and five queries turn the fact into answers. This section states each rule exactly as the code applies it.

### Building the dimensions

- Calendar: every day of every year present in the sales file. For the sample that is 365 rows for 2025. Quarter is `(month - 1) // 3 + 1`. Weekend is Saturday or Sunday.
- Stores and channels: the distinct values in the sales file, sorted. Known store ids get their shop names. Unknown ids keep the id as the name.
- Customers: one row per customer file row, in file order. Segment is taken as given. It is the current segment. No history is built.
- Products: a product with no price-change date gets one version, valid from 1 January of the first sales year to 9999-12-31, current. A product with a change gets two versions. Version 1 runs from 1 January of the first sales year to the day before the change. Version 2 runs from the change date to 9999-12-31 and is current. Only one price change per product is supported. The products file has one change date and one new price column, so a product that changed price twice in a year cannot be expressed. Section 12 states this plainly.

### Loading the fact

Each sale line joins to the one product version whose valid range covers the sale date. If zero or two versions cover a date, the load fails. If the version's price differs from the sale's unit price by more than PKR 0.01, the load fails and nothing is kept. The fact stores qty, the unit price from the sale line, and the line amount. The price is therefore held twice: once on the fact row and once on the product version. That duplication is deliberate. The fact records what was actually charged. The dimension records what the price was. The load proves the two agree on every row.

### The five queries

`sql/01_monthly_revenue.sql` (Q1, Q6) groups the fact by `dim_date.year_month`. Per month it counts sale lines, distinct orders, distinct customers, revenue, and units. Best and worst month are read from this result. The query shows the monthly shape. It does not compute a growth rate or a trend line, so Q1's "growing or falling" is answered by reading the 12 months, not by a fitted number. The workbook adds a change-versus-previous-month formula per month.

`sql/02_category_mix.sql` (Q2, Q7) groups by category and product name. Per product it counts lines, units, and revenue, plus revenue share: `100.0 * SUM(line_amount_pkr) / (SELECT SUM(line_amount_pkr) FROM fact_sales)`, rounded to 2 decimals. Category totals are summed from the product rows. Note what this query cannot do: it has no month dimension, so it cannot show how the mix changed over time. Q2's second half is answered by the monthly category chart, which runs its own month-and-category query against the database. The kept SQL file answers the totals half.

`sql/03_new_vs_returning.sql` (Q3, Q8) defines "new" from the fact itself. A customer's first order date is their minimum `date_key` in the fact. A sale line on that date counts as new. Every later line counts as returning. The result holds lines, distinct orders, distinct customers, revenue, share, and average line amount for each side. Two consequences follow from the definition, and both are visible in the sample. First, "new" means new to this data, not new to the shop. A customer who signed up in 2024 still counts as new on their first 2025 purchase. Second, the split is by line and date, not by order. If a customer's first order has lines on two different dates, the later lines count as returning. In the sample, 145 orders have lines on both sides of the split. That is why new orders (278) exceed customers who bought (276), and why new orders plus returning orders (278 + 596 = 874) exceed the 729 real orders. The revenue split is exact. The order counts on each side overlap. Read them as order appearances, not as a partition of orders.

`sql/04_price_history_scd2.sql` (Q4, Q10) left-joins every product version to the fact. Per version it shows the price, valid range, current flag, sale lines, and revenue. A version with no sales would still appear with zero revenue. Old-price revenue is the sum over version 1 rows of the 3 changed products. New-price revenue is the sum over version 2 rows. This query is the proof of Type 2: because each old sale joined to the old version at load time, re-running the query after a price change leaves old revenue untouched.

`sql/05_channel_store.sql` (Q5, Q9) groups by store name and channel. Per cell it counts lines, distinct orders, revenue, and share. The 9 cells are the full cross of 3 stores and 3 channels. Top store and top channel are summed from the cells. A store-and-channel pair with no sales would not appear as a row at all, because the query groups the fact rather than crossing the dimension tables. In the sample all 9 pairs have sales.

### From results to answers

`src/run_queries.py` reads the five result tables and derives the headlines: total revenue as the sum of monthly revenue, total orders as a distinct count on the fact, best and worst month by revenue, category totals by summing product rows, top product by revenue, average orders per customer as orders divided by customers who bought (729 / 276 = 2.64, rounded to 2 decimals), and the 10 written answers. Each answer is a sentence built from the computed numbers, with the query file named. The answers are written to `outputs/business_questions_answers.csv`. Q9's answer takes the first row of `result_channel_store`, which the SQL orders by revenue descending. That ordering is part of the contract between the query and the answer builder.

Rounding is light. Money in the sample is whole rupees, because every price and quantity is a whole number. Shares are rounded to 2 decimals in SQL and shown to 1 decimal in most text. The category shares sum to 100% within rounding. The checks allow a tolerance of PKR 0.01 on money comparisons.

### Workbook formulas

The workbook detail sheets hold values taken from the database. The totals and shares are live formulas over those values. Monthly Revenue has change-versus-previous-month and share-of-total formulas, plus a TOTAL row. Category Mix has share formulas and a TOTAL row. Fact Sample computes each line amount as `=G*H` and sums the 100 sample lines. Dim Product counts current versions with COUNTIF and sums lines and revenue. Dim Customer counts customers with COUNTA and sums the segment-changed flag.

The Model Summary cover mixes formulas and values, and says so on the sheet. Total revenue, sale lines, and units link to the Monthly Revenue TOTAL row. Best month revenue is `_xlfn.MAXIFS` over monthly revenue with a greater-than-zero condition. Worst month revenue is `_xlfn.MINIFS` the same way. Average monthly revenue is `_xlfn.AGGREGATE(1, 6, ...)` — average, ignoring errors. The best and worst month names are INDEX and MATCH formulas on those values. Top category revenue and share are MAX formulas over Category Mix. SCD Type 2 price changes is a COUNTIF for version 2 rows on Dim Product. Orders, customers who bought, and the returning share are values from the summary JSON, because no sheet holds them as a total. The `_xlfn.` prefix is how post-2007 Excel functions must be stored so that both Excel and LibreOffice calculate them. The checks recalculate the workbook in LibreOffice and compare every headline.

## 8. Outputs

Everything the pack produces lives in `outputs/`, plus the database in `data/processed/`.

| Output | What it shows |
|---|---|
| `data/processed/khyber.db` | The built star schema: fact, five dimensions, five result tables. Not committed. Rebuilds from the scripts. |
| `outputs/model_summary.json` | Every headline number in machine-readable form: counts, revenue headlines, monthly rows, category mix, new vs returning, price history, channel and store cells, price changes. The workbook, report, and diagram read it. |
| `outputs/business_questions_answers.csv` | The 10 questions, the query file that answers each, and the computed answer sentence. |
| `outputs/data_modelling_workbook_SAMPLE.xlsx` | The workbook deliverable. 8 sheets, described below. |
| `outputs/data_modelling_report_SAMPLE.pdf` | The report deliverable. 3 pages, A4. |
| `outputs/er_diagram.png` | The star schema rendered: fact in the centre, five dimensions around it, row counts and join keys on the boxes. |
| `outputs/scd2_timeline.png` | The 3 price changes as step lines across 2025, one step per change. |
| `outputs/monthly_category.png` | Monthly revenue stacked by category, with each month's total labelled. |

The workbook sheets, in order:

1. **Model Summary** — the cover. The grain statement, 12 KPI rows (mostly live formulas, section 7), the SCD story for the 3 price changes, the 10 questions with their answers shortened to 160 characters, and two embedded images: the ER diagram and the price timeline.
2. **Monthly Revenue** — 12 month rows: lines, orders, customers, revenue, units, change vs previous month, share of total. TOTAL row with formulas. The customers cell in the TOTAL row is a note, not a sum, because customers repeat across months.
3. **Category Mix** — 4 category rows: lines, units, revenue, share. TOTAL row with formulas.
4. **Business Questions** — the 10 questions, query files, and full computed answers.
5. **Fact Sample** — the first 100 fact rows by sale id, with product, category, store, and channel names joined in. Line amount is a formula. This is a sample of the fact, not the whole fact. The full 1,200 rows live in the database.
6. **Dim Product** — all 23 product versions with price, valid range, current flag, version, sale lines, and revenue. TOTAL row proves 20 current versions, 1,200 lines, and PKR 14,780,930.
7. **Dim Customer** — all 300 customers with segment, city, signup date, and the segment-changed flag. TOTAL row counts 300 customers and 24 segment changes.
8. **Data Dictionary** — the tables and columns explained inside the workbook, including how the MAXIFS, MINIFS, and AGGREGATE formulas work.

The PDF report is 3 pages. It carries the headline KPI table, the monthly revenue table, the category table, the SCD price-history table, the ER diagram, the price timeline, the 10 answers, a short reuse note, and the SAMPLE warning. Every number in it comes from `model_summary.json`. The shop name and the SAMPLE wording are typed in the builder, as section 12 notes.

The three design documents in `docs/` are also deliverables. `conceptual_model.md` is the business view with the Mermaid diagram. `data_dictionary.md` lists every table, column, type, and rule. `modelling_guide.md` teaches the method: questions first, grain, facts vs dimensions, conformed dimensions, the SCD decision table, surrogate keys, and naming conventions. `PACKAGE-NOTE.md` describes the service tiers. `README.md` is the front page. This document is the full technical record.

## 9. Data-quality checks

`src/checks.py` is the verification suite. It recomputes everything independently from the raw CSVs in Python, not from the database, and compares the database, the workbook, the PDF, the summary JSON, the answers CSV, the README, the package note, and the design documents against that recompute. A mistake in any one shows up as a failure.

On the sample, the suite runs 365 checks and all 365 pass. I ran it twice: once on the delivered files as they stand, and once on a clean copy rebuilt from the committed inputs with all binaries removed. Both runs pass 365 of 365. The clean rebuild regenerated the raw files byte-identical, and the rebuilt summary JSON and answers CSV match the delivered ones exactly.

The checks fall into groups:

1. **Files exist (33 checks).** Every expected file is present, including the database, workbook, PDF, and three images. If any file is missing, the suite stops early and says to rebuild the pack first.
2. **Raw CSVs and manifest.** 1,200 sale lines, the 10 expected sales columns, 12 months with 100 lines each, unique sale ids, every line amount equals qty times price, 4 categories, 20 products, 3 channels, 3 stores, 729 orders, 276 customers bought, 300 customers, valid segments, 24 segment changes, seed 36, and the 3 price changes matching the products file. The price schedule is proven in the sales file itself: sales before each change date carry the old price, sales on or after it carry the new price. The manifest revenue matches the CSV sum. Finally, the suite re-runs the generator and proves the three raw files come back byte-identical. That determinism check overwrites the raw files in place, so it must never run over a client's real files.
3. **Database shape.** Row counts for the fact, all five dimensions, and all five result tables. Grain uniqueness: sale id is unique in the fact. Referential integrity: no orphan fact rows on any of the five foreign keys.
4. **SCD2 history.** Exactly one current row per product (20). 3 products have 2 versions, 17 have 1. No overlapping valid ranges. Version 1 ends the day before version 2 starts. Version numbers are 1 then 2. Each changed product's version prices and start date match the contract. And the central proof: all 1,200 fact rows join to the product version valid on their sale date, at that version's price.
5. **Independent re-implementation of the five queries.** Monthly lines, revenue, orders, and customers for each of the 12 months. Category and product revenue and units. Product shares sum to 100%. New vs returning revenue and shares. Price-history revenue per version, old-price total PKR 2,543,200, new-price total PKR 1,459,350, and version revenues summing to the total. Channel and store cell revenue, shares summing to 100%, top cell Main Bazaar through Store. Then the agreement proof: all five queries sum to the same PKR 14,780,930.
6. **Summary and answers.** The JSON totals match the database. The answers CSV holds Q1 to Q10, every query file exists, every answer is non-empty, and the Q10 answer states that old sales keep their old price.
7. **Workbook structure.** 8 sheets in order. The Model Summary KPI cells are live formulas where they claim to be, including the `_xlfn.MAXIFS`, `_xlfn.MINIFS`, and `_xlfn.AGGREGATE` cells and the INDEX/MATCH month names. Two embedded images. The customers cell is the value 276, stated as a value. Monthly Revenue and Category Mix formula cells. Fact Sample has 100 rows with formula line amounts. Dim Product has 23 version rows. Dim Customer has 300 rows. Business Questions has 10 rows.
8. **LibreOffice recalculation.** The workbook is recalculated headlessly in LibreOffice. The recalculated values must match the recompute: total revenue, lines, orders, customers, best and worst month and their names, average month PKR 1,231,744.17, top category revenue and share, SCD2 change count, returning share, units, sheet totals, shares summing to 100%, and zero error values anywhere in the workbook. This group needs LibreOffice (`soffice`) on the machine. Without it, the check fails rather than skips.
9. **PDF, charts, diagram.** The PDF exists, is over 20 KB, and is exactly 3 pages, read with `pdfinfo`. Its text, read with `pdftotext`, contains the headline numbers and the SAMPLE wording. The two charts and the diagram exist and are each over 10 KB. This group needs the poppler tools. Without them, the check fails rather than skips.
10. **Documents and regression guards.** The README, package note, modelling guide, conceptual model, data dictionary, schema, SQL comments, and requirements file contain what they claim. A final group guards past fixes: stores and channels derived from the data, the calendar spanning the sales years, load validation before database replacement, computed period and answers, distinct order counting, and data-driven chart categories, diagram counts, workbook ranges, and report headings. The suite also asserts at least 350 checks ran, so checks cannot silently go missing in bulk.

What the checks prove is consistency: the CSVs, the database, the workbook formulas, the PDF, and the documents all carry the same numbers, and the SCD2 history is internally exact. What they do not prove is that the sample resembles a real shop. It does not need to. It is SAMPLE data, labelled as such everywhere.

One naming slip to know about: the sales-header check is labelled "12 expected columns" but the sales file has 10 columns, and the check compares against the correct 10. The label is wrong. The comparison is right. Section 12 lists it with the other honest notes.

The suite is fitted to the sample. Counts like 1,200 lines, 729 orders, 23 product rows, and the headline rupees are written into the checks. On a client's real data the model, queries, workbook, and report rebuild from the new rows, but the pinned checks fail until their expected values are updated. That is stated here so nobody mistakes a pinned-check failure for a model failure.

## 10. How to run / reproduce

From a fresh clone, in 5 steps:

1. Install the pinned packages: `pip install -r requirements.txt` (Python 3.12; `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4`, `numpy==1.26.4`). The checks also need LibreOffice and the poppler tools (`pdfinfo`, `pdftotext`) on the machine.
2. Generate the SAMPLE data: `python3 src/generate_data.py`. This writes the three files and the manifest in `data/raw/`. Skip this step for real client data and put the client's files in `data/raw/` instead, with the same column names.
3. Build the model and run the queries: `python3 src/load_data.py` then `python3 src/run_queries.py`. This creates `data/processed/khyber.db`, `outputs/model_summary.json`, and `outputs/business_questions_answers.csv`.
4. Build the pictures and deliverables: `python3 src/build_diagram.py`, `python3 src/build_charts.py`, `python3 src/build_workbook.py`, then `python3 src/build_report.py`. Order matters. The workbook and report embed the images, so the images come first.
5. Verify: `python3 src/checks.py`. Expect `365/365 checks passed` and exit code 0.

I verified this path on a clean copy with the database, workbook, PDF, and images removed. Every step ran, the regenerated raw files were byte-identical to the delivered ones, and the checks passed 365 of 365. I used a Python 3.12 environment with the exact pinned versions. The system Python on my machine has an older matplotlib and no reportlab, so the pinned install in step 1 is not optional decoration. The requirements file explains why matplotlib 3.8.4 is the floor: the older pin has no Python 3.12 wheel, so a fresh clone could not install at all.

To reuse the pack for a real client: replace the three SAMPLE files with the client's sales, products, and customers, list their own 10 questions, decide the grain in one sentence, walk the SCD decision table for every attribute that can change, then run steps 3 to 5. Do not run step 2 over client files. It regenerates the sample and overwrites them. The same warning applies to `src/checks.py`, whose determinism check re-runs the generator. On client data, update the pinned expected values in the checks first, or the suite reports sample mismatches that say nothing about the client's model.

## 11. Results

All results below are SAMPLE results for the fictional Khyber Mart, Jan–Dec 2025. They show what the model can answer. They are not findings about any real business.

The model at a glance: 1,200 sale lines in `fact_sales`, 729 orders, 276 customers who bought out of 300 in `dim_customer`, 1,848 units sold, revenue PKR 14,780,930. Average line amount is PKR 12,317.44. Average orders per buying customer is 2.64. The five queries agree on the total, the workbook recalculates to the same total in LibreOffice with zero error values, and the PDF carries the same numbers. That agreement is the main result. The model holds together.

Monthly revenue (Q1, Q6). Every month has exactly 100 sale lines, by generator design, so the movement is mix and price, not volume:

| Month | Sale lines | Revenue (PKR) |
|---|---|---|
| January | 100 | 932,450 |
| February | 100 | 1,199,020 |
| March | 100 | 975,050 |
| April | 100 | 1,292,290 |
| May | 100 | 1,223,520 |
| June | 100 | 1,372,480 |
| July | 100 | 1,374,590 |
| August | 100 | 1,571,600 |
| September | 100 | 1,348,230 |
| October | 100 | 1,387,070 |
| November | 100 | 973,780 |
| December | 100 | 1,130,850 |
| **Total** | **1,200** | **14,780,930** |

August is the best month and January the worst. The shape is not a steady climb. February beats March. November, at PKR 973,780, is the second-weakest month. Average monthly revenue is PKR 1,231,744.17. A model that kept only monthly totals could show this shape. A model that keeps the grain can also say which category and which channel moved each month.

Category mix (Q2, Q7):

| Category | Sale lines | Units | Revenue (PKR) | Share |
|---|---|---|---|---|
| Electronics | 294 | 324 | 8,968,000 | 60.67% |
| Home & Kitchen | 306 | 465 | 3,671,600 | 24.84% |
| Clothing | 299 | 442 | 1,285,700 | 8.70% |
| Groceries | 301 | 617 | 855,630 | 5.79% |
| **Total** | **1,200** | **1,848** | **14,780,930** | **100%** |

Groceries sell the most units, 617, and bring the least money, PKR 855,630. Electronics sells the fewest units, 324, and brings the most money. "What sells most" has two different answers, and the shop needs both. By product: top by revenue is Smartphone 5G at PKR 2,912,000 from 56 lines. Top by units is Sugar 5kg at 157 units from 61 lines, worth PKR 100,480. The model keeps units and revenue apart on purpose, so neither answer hides the other.

New vs returning (Q3, Q8), with "new" meaning the customer's first order date in the data, as section 7 defines it:

| Customer type | Sale lines | Orders | Customers | Revenue (PKR) | Share | Avg line (PKR) |
|---|---|---|---|---|---|---|
| New | 285 | 278 | 276 | 3,207,490 | 21.7% | 11,254.35 |
| Returning | 915 | 596 | 238 | 11,573,440 | 78.3% | 12,648.57 |

Returning customers bring more than three quarters of revenue. 276 customers bought. 238 of them bought again on a later date. Remember the order counts overlap: 145 first orders have lines on both sides of the split, so the two order counts sum to more than 729. The revenue split has no overlap. Every line is on exactly one side.

Price history (Q4, Q10):

| Product | Old price | New price | From | Old-price lines | Old-price revenue | New-price lines | New-price revenue |
|---|---|---|---|---|---|---|---|
| Ceiling Fan | PKR 9,200 | PKR 9,900 | 2025-04-01 | 20 | PKR 239,200 | 48 | PKR 712,800 |
| Basmati Rice 5kg | PKR 1,500 | PKR 1,650 | 2025-07-01 | 38 | PKR 96,000 | 29 | PKR 94,050 |
| LED TV 43in | PKR 46,000 | PKR 43,500 | 2025-09-01 | 48 | PKR 2,208,000 | 15 | PKR 652,500 |
| **Total** | | | | | **PKR 2,543,200** | | **PKR 1,459,350** |

Each change closed the old version and opened a new one. Every sale before a change carries the old price. Every sale on or after it carries the new price. The checks prove this on all 1,200 fact rows, not just on these three products. So Q10's answer is yes, proven: if a price changes tomorrow, old sales keep their old price, because they joined to the old version at load time and nothing rewrites them.

Channel and store (Q5, Q9). By channel: Store PKR 7,666,020 from 617 lines, Online PKR 4,936,220 from 399 lines, WhatsApp PKR 2,178,690 from 184 lines. By store: Main Bazaar PKR 6,427,690 from 546 lines, University Road PKR 5,382,480 from 420 lines, Saddar PKR 2,970,760 from 234 lines. The best pair is Main Bazaar through Store at PKR 2,918,080. The weakest is Saddar through WhatsApp at PKR 418,310. These shares mostly reflect the generator weights (Store 52%, Main Bazaar 45%), so they demonstrate the cross, not a market truth.

The SCD contrast is the other result. Price history is fully queryable: 23 version rows answer what every product cost on any date in 2025. Segment history is gone: 24 customers changed segment, and the model cannot say what any of them was before. Both outcomes are the design working as decided. The guide's one question decides each attribute: will anyone ever ask what this value was on a past date? For price, yes. For segment, no.

## 12. Limitations & honest notes

What this pack is not, stated plainly:

- **The data is SAMPLE.** Khyber Mart is fictional. The 1,200 sale lines, 729 orders, and PKR 14,780,930 are generated with seed 36. Channel, store, product, and segment mixes reflect generator weights, not customer behaviour. No result in section 11 is a finding about a real shop. The method is the deliverable.
- **One fact only.** This is a star schema for sales. A shop with stock, returns, or purchases needs a fact constellation: more facts sharing the same conformed dimensions. The method is the same. The schema grows. This pack does not build that.
- **No cost, profit, discount, tax, or returns.** Revenue is qty times price as the file states it. There is no cost column, so no margin. There are no discounts, delivery fees, taxes, refunds, or returned goods. A client who needs profit needs cost on the fact or on the product version, and that is a modelling decision to make with them, not a column to invent.
- **One price change per product.** The products file carries one change date and one new price. The loader builds at most 2 versions per product. A product that changed price twice in the period cannot be represented without extending the file format and the loader. The workbook's SCD count also assumes version 2 means "changed", which holds only under the one-change rule.
- **Type 1 loses history by design.** Segment history cannot be recovered from this model. If the client later asks what segment a customer was in, the answer is a Type 2 rebuild of the customer dimension, and the past is still lost. Category is similar: it is an attribute on `dim_product` with no history. A category move would restate past sales under the new category.
- **"New customer" means new to the data.** The split uses the first order date inside the loaded period. It ignores signup date. In the sample, 206 customers signed up in 2024 and still count as new on their first 2025 line. A client with older history must load that history, or accept that the first period overstates new-customer revenue.
- **The new/returning order counts overlap.** The split is by line date. 145 first orders have lines on both sides. New orders (278) plus returning orders (596) exceed the 729 orders. Revenue and lines partition cleanly. Orders do not. The answers CSV and workbook do not warn about this. This document does.
- **Sample orders span dates.** The generator picks a random day in the month for each line, independently. So 369 of the 729 orders have lines on more than one date. A real order is one basket on one day. This quirk is also what makes the overlap above so large. On real till data, where an order has one date, the overlap mostly disappears. The same product can also appear twice on one sample order: 21 orders do this. The grain allows it. A real feed may need a rule for it.
- **Signup dates do not bound purchases.** 60 customers buy before their signup date in the sample, because signup and sales were generated independently. The loader does not check this. On client data, a sale before signup is a data-quality signal worth catching. Here it is a generator artefact.
- **Two questions are only partly answered by their query.** Q1 asks growing or falling. Query 01 gives the 12 monthly totals. No growth rate or trend is computed in SQL. Q2 asks how the mix changed. Query 02 has no month, so it gives category totals only. The monthly category chart answers the change half, but it runs its own query inside `build_charts.py`, not a kept SQL file. A client who wants those answers in kept SQL needs two more queries.
- **Foreign keys are declared, not enforced.** SQLite needs `PRAGMA foreign_keys = ON` per connection. The loader never sets it. Integrity holds because the loader validates references before loading and the checks query for orphans. But the database itself will accept an orphan row from any other writer. Result tables have no keys at all. They are rebuilt answers, and they should be treated that way.
- **No guard rails on dimension values.** There is no unique constraint on product id plus version, no check that `is_current` is 0 or 1, no check that valid ranges do not overlap, and no check on segment values. The loader builds correct rows from correct files. The schema alone does not stop a bad manual edit. The checks catch the damage after the fact.
- **Loader edges.** Quantity is validated as a number, then stored with `int()`, so a decimal quantity like 1.5 would be truncated to 1 after passing the amount check. Duplicate customer or product ids in the input files are not rejected up front. A duplicate sale id fails the load on the primary key, which is safe but blunt. Stores and channels appear in the dimensions only if they appear in sales. A new shop with no sales yet is invisible. An unknown store id is shown as its own name until someone adds it to the loader's known-stores map.
- **Version start dates are assumed.** Every product version 1 starts on 1 January of the first sales year, even if the product launched later. A price change dated before the first sales year would produce an empty or inverted first version. The sample does not hit this. A client file might.
- **Workbook detail is values.** Monthly, category, fact sample, and dimension sheets hold values from the database. Totals, shares, and changes are formulas over those values. Editing a detail value updates the totals, but nothing flows back to the database, and re-running the builder overwrites the edit. The Model Summary orders, customers, and returning share are values, stated on the sheet. Cover answers are shortened to 160 characters. The full answers are on the Business Questions sheet. The Fact Sample total row sits at a fixed row 102, which assumes exactly 100 sample rows. The Monthly Revenue TOTAL sums monthly distinct orders. That equals 729 here because sample orders stay inside one month. An order spanning two months would be counted twice in that total.
- **Names and labels are typed in the builders.** The shop name Khyber Mart, the SAMPLE wording, seed 36, and the segment-changed column heading are written into the workbook, report, chart, and diagram builders. The numbers follow the data. The labels do not. Reuse for a real client means editing those strings, not just swapping files. The summary JSON also hardcodes the store label and seed.
- **The generator and the checks can destroy client files.** `generate_data.py` overwrites the three raw files with the sample. `checks.py` re-runs the generator as its determinism check. Both are correct for the sample and dangerous over client data. The README reuse note says to re-run steps 2 to 8, and step 2 is the generator. Follow section 10 of this document instead: client files in, steps 3 to 5 only.
- **Checks are pinned to the sample.** Expected counts and rupees are written into `checks.py`. They prove this sample exactly. They fail on any other data until updated. The suite also needs LibreOffice and poppler tools, which are not in `requirements.txt`. Without them it fails rather than skips. And one check label is wrong: "12 expected columns" for a 10-column sales file. The comparison itself is correct.
- **Scale is sample scale.** One year, 4 categories, 3 channels, 3 stores, 20 products, 300 customers. The schema does not care about size. The workbook does: it embeds every customer and every product version as rows. A real catalogue makes a bigger workbook and a slower load. Nothing here is tuned for millions of fact rows, because no question in this pack needs that yet.

None of these limits break the sample. All 365 checks pass, and the clean rebuild reproduces the pack. The limits mark where the next modelling conversation with a real client starts.

## 13. File structure

Every file in the repo, one line each. The database is listed because the pipeline builds it, but it is not committed.

```
p36-data-modelling-pack/
├── README.md                  Front page: questions, method, headlines, reproduce steps
├── DOCUMENTATION.md           This document: the full technical record
├── PACKAGE-NOTE.md            Service description and tiers for the client offer
├── LICENSE                    Copyright notice: public for viewing only
├── requirements.txt           Pinned packages: openpyxl, reportlab, matplotlib, numpy
├── .gitignore                 Keeps the database, caches, and recalc output out of git
├── data/
│   ├── README.md              Data dictionary summary and the SCD story
│   ├── schema.sql             Physical model: fact, five dimensions, grain statement
│   ├── raw/
│   │   ├── sales_SAMPLE.csv       1,200 sale lines, Jan–Dec 2025
│   │   ├── products_SAMPLE.csv    20 products and the 3 price changes
│   │   ├── customers_SAMPLE.csv   300 customers, current segment only
│   │   └── data_manifest.json     Seed, counts, total, price-change contract
│   └── processed/
│       └── khyber.db          Built star schema (not committed, rebuilds)
├── docs/
│   ├── conceptual_model.md    Business view: 10 entities, Mermaid ER diagram
│   ├── data_dictionary.md     Every table, column, type, and rule
│   └── modelling_guide.md     The method: questions, grain, SCD table, naming
├── sql/
│   ├── 01_monthly_revenue.sql     Q1 + Q6: monthly revenue, best and worst month
│   ├── 02_category_mix.sql        Q2 + Q7: category and product revenue and units
│   ├── 03_new_vs_returning.sql    Q3 + Q8: new vs returning customers
│   ├── 04_price_history_scd2.sql   Q4 + Q10: price versions and their revenue
│   └── 05_channel_store.sql       Q5 + Q9: revenue by store and channel
├── src/
│   ├── generate_data.py       Generates the SAMPLE files, seed 36, deterministic
│   ├── load_data.py           Validates files, builds dims and fact, asserts prices
│   ├── run_queries.py         Runs the 5 queries, writes summary and answers
│   ├── build_diagram.py       Renders the star-schema diagram
│   ├── build_charts.py        Renders the price timeline and monthly category chart
│   ├── build_workbook.py      Builds the 8-sheet workbook with live formulas
│   ├── build_report.py        Builds the 3-page PDF report
│   └── checks.py              Verification suite: 365 checks, incl. LibreOffice recalc
└── outputs/
    ├── model_summary.json                 Headline numbers, machine-readable
    ├── business_questions_answers.csv     10 questions with computed answers
    ├── data_modelling_workbook_SAMPLE.xlsx  Workbook deliverable, 8 sheets
    ├── data_modelling_report_SAMPLE.pdf     Report deliverable, 3 pages
    ├── er_diagram.png                     Star schema rendered
    ├── scd2_timeline.png                  3 price changes as steps across 2025
    └── monthly_category.png               Monthly revenue stacked by category
```

That is the whole pack. Questions first. Grain fixed in one sentence. History kept where a question needs it, dropped where none does. Five queries that agree because they read one fact. And checks that recompute the lot from the raw files, so the model is proven, not just drawn.

— Muhammad Hashir
