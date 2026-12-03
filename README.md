# P36 — Data Modelling Pack: from business questions to a star schema

**Client (SAMPLE):** Khyber Mart, Peshawar — general store with
3 shops selling through Store, Online and WhatsApp · **Period:**
Jan–Dec 2025 · **Status: SAMPLE delivery on synthetic data**
**Tools:** SQL (SQLite star schema) · Python (data + checks) ·
Excel (live formulas, MAXIFS/MINIFS/AGGREGATE)
**Deliverable:** `outputs/data_modelling_report_SAMPLE.pdf`
(3 pages) + `outputs/data_modelling_workbook_SAMPLE.xlsx` +
`outputs/er_diagram.png` — a model the warehouse can actually
be built on

> ⚠️ **What this is and is not.** Khyber Mart, the customers,
> the products and the 1,200 sale lines are synthetic SAMPLE data,
> generated in this repo with a fixed seed — not a real shop's
> books. What is real is the method: the same question → grain →
> fact → dimension → SCD steps, the same schema and the same five
> SQL queries run unchanged on the client's real sales file, and
> every number in the pack is recomputed from the loaded data,
> never typed. The 3 price changes in the sample were set on
> purpose so the SCD Type 2 history could be proven against
> them — the checks prove old sales keep their old price, row
> for row.

## Why this is not another warehouse build

P24/P25 built warehouses. P36 is the **design discipline behind**
those builds: the client pays for a model their warehouse can
actually be built on — "A model my warehouse can actually be
built on". A warehouse without this step is a pile of tables; a
model without a warehouse is still useful, because it says what
to build, in what order, and which history to keep. A shop that
ran P36 first builds P24/P25 once, correctly; a shop that skipped
it rebuilds them.

## Business question it answers

> "Give me a model my warehouse can actually be built on."

A general store that wants to analyse its sales does not want a
dashboard first — it wants to know which questions its data can
answer, what the grain of its sales is, and what happens when a
price changes. This delivery answers it with 10 business
questions written before a single table, a star schema built to
answer them, and a worked example that proves the model works:
total revenue PKR 14,780,930, every query agreeing on that
number because every query reads the same fact at the same grain.

## The 10 business questions (and which query answers each)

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

The computed answers are in `outputs/business_questions_answers.csv`
and in the workbook's Business Questions sheet.

## The method (plainly stated)

**Questions first:** the 10 questions above were written before
any table. A table no question needs does not exist.

**Grain:** one row of `fact_sales` = one sale line (one order,
one product, one day, one store, one channel). The grain is
stated in `data/schema.sql` and never changes — every query
groups from it.

**Facts vs dimensions:** what is measured (qty, price, amount)
goes in the fact; what it is sliced by (date, product, customer,
store, channel) becomes a dimension.

**Conformed dimensions:** the same store, channel and date keys
mean the same thing in every query, so channel × store crosses
cleanly.

**SCD choice, per attribute:** price is **Type 2** (a new row per
price change — history stays queryable); customer segment is
**Type 1** (overwritten in place — no question asks what segment
a customer was in last March). The full Type 0/1/2/3 decision
table is in `docs/modelling_guide.md`.

**Limits, stated upfront:** this is SAMPLE data — a fictional
store, one year, 4 categories, 3 channels, 3 stores. A shop with
several facts (sales + stock + returns) needs a fact
constellation, not a bigger star. Type 1 loses history by design:
if the client later asks what segment a customer was in, that
needs a Type 2 rebuild — it cannot be recovered from this model.

## What is inside

| File | What it does |
|---|---|
| `outputs/data_modelling_report_SAMPLE.pdf` | The deliverable: 3-page modelling report — the model, the 10 answers, the SCD story |
| `outputs/data_modelling_workbook_SAMPLE.xlsx` | The deliverable: Model Summary (live KPIs, MAXIFS/MINIFS/AGGREGATE) + Business Questions + Fact Sample + Dim Product + Dim Customer + Monthly Revenue + Category Mix + Data Dictionary |
| `outputs/er_diagram.png` | The star schema, rendered: fact_sales + 5 dimensions, join keys on the arrows |
| `outputs/scd2_timeline.png` | The 3 price changes as steps across 2025 |
| `outputs/monthly_category.png` | Monthly revenue stacked by category |
| `outputs/model_summary.json` | Machine-readable headline numbers — every other file reads it |
| `outputs/business_questions_answers.csv` | The 10 questions, the query file, and the computed answer |
| `data/raw/sales_SAMPLE.csv` (1,200 lines) | One row per sale line, Jan–Dec 2025 |
| `data/raw/products_SAMPLE.csv` (20 rows) | The catalogue + the 3 price changes |
| `data/raw/customers_SAMPLE.csv` (300 rows) | The customer pool (current segment only — Type 1) |
| `data/raw/data_manifest.json` | Counts + the price-change contract the checks verify |
| `data/processed/khyber.db` | The built star schema (NOT committed; rebuilds from the scripts) |
| `data/README.md` | Data dictionary + the SCD story, by design |
| `data/schema.sql` | The full physical model: fact + 5 dimensions, SCD2 columns, grain statement |
| `docs/modelling_guide.md` | The method, step by step, incl. the SCD decision table |
| `docs/conceptual_model.md` | Mermaid ER diagram + entity descriptions |
| `docs/data_dictionary.md` | Every table + column + type + rule |
| `sql/01_monthly_revenue.sql` | Q1 + Q6 — monthly revenue and trend |
| `sql/02_category_mix.sql` | Q2 + Q7 — revenue and units by category and product |
| `sql/03_new_vs_returning.sql` | Q3 + Q8 — new vs returning customers |
| `sql/04_price_history_scd2.sql` | Q4 + Q10 — price history per version, old vs new price revenue |
| `sql/05_channel_store.sql` | Q5 + Q9 — revenue by store × channel |
| `src/generate_data.py` | Generates the 3 SAMPLE files (seed 36, deterministic) |
| `src/load_data.py` | Builds the dims (SCD2 history) + the fact, asserting the price on every row |
| `src/run_queries.py` | Runs the 5 SQL queries, writes the summary + the 10 answers |
| `src/build_diagram.py` | Renders the star-schema diagram |
| `src/build_charts.py` | The 2 charts |
| `src/build_workbook.py` | Builds the workbook: 8 sheets, live formulas incl. _xlfn. MAXIFS/MINIFS/AGGREGATE |
| `src/build_report.py` | Builds the 3-page modelling report PDF |
| `src/checks.py` | Verification suite — 356 automated checks, all passing (incl. LibreOffice recalc) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4`, `numpy==1.26.4` (Python 3.12) |

## How it fits together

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

## Headline numbers (SAMPLE — Khyber Mart, Jan–Dec 2025)

- **1,200 sale lines · 729 orders · 276 customers bought · revenue PKR 14,780,930**
- **Top category Electronics PKR 8,968,000 (60.67%)** — led by Smartphone 5G (PKR 2,912,000)
- **Best month Aug 2025 PKR 1,571,600 · worst month Jan 2025 PKR 932,450**
- **Returning customers bring 78.3% of revenue (PKR 11,573,440)** vs new customers 21.7% (PKR 3,207,490)
- **3 price changes, all Type 2:** old-price versions earned PKR 2,543,200, new-price versions PKR 1,459,350 — old sales keep their old price
- **Top channel Store PKR 7,666,020 · top store Main Bazaar PKR 6,427,690** — best store × channel is Main Bazaar × Store (PKR 2,918,080)

## Monthly revenue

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

The shape is not a steady climb: February beats March, and
November is the second-weakest month. A model that only kept
monthly totals could show this; a model that keeps the grain can
also say why — which category and which channel moved each month.

## Category mix

| Category | Sale lines | Units | Revenue (PKR) | Share |
|---|---|---|---|---|
| Electronics | 294 | 324 | 8,968,000 | 60.67% |
| Home & Kitchen | 306 | 465 | 3,671,600 | 24.84% |
| Clothing | 299 | 442 | 1,285,700 | 8.70% |
| Groceries | 301 | 617 | 855,630 | 5.79% |
| **Total** | **1,200** | **1,848** | **14,780,930** | **100%** |

Groceries sell the most units (617) but the least money
(PKR 855,630). The model keeps units and revenue apart on
purpose, because "what sells most" has two different answers
and the shop needs both: top by units is Sugar 5kg (157 units),
top by revenue is Smartphone 5G (PKR 2,912,000).

## The SCD story — three real price changes

| Product | Old price | New price | From | Old-price revenue | New-price revenue |
|---|---|---|---|---|---|
| Ceiling Fan | PKR 9,200 | PKR 9,900 | 2025-04-01 | PKR 239,200 | PKR 712,800 |
| Basmati Rice 5kg | PKR 1,500 | PKR 1,650 | 2025-07-01 | PKR 96,000 | PKR 94,050 |
| LED TV 43in | PKR 46,000 | PKR 43,500 | 2025-09-01 | PKR 2,208,000 | PKR 652,500 |
| **Total** | | | | **PKR 2,543,200** | **PKR 1,459,350** |

Each change closed the old product version and opened a new one.
A sale before the change still carries the old price; a sale
after it carries the new one. The LED TV's price was *cut* —
Type 2 handles a cut exactly like a rise, because the version,
not the direction, is what matters. And 24 customers changed
segment in 2025 — Type 1, so those old segments are gone by
design, not by accident.

## Same logic, four ways — and they must agree

The headline numbers exist in four forms: the three CSVs, the SQL
database, the workbook's formulas, and the report PDF.
`src/checks.py` recomputes all of them from the raw files
independently and compares them — a mistake in any one shows up
as a failure — including an independent re-implementation of the
five queries, a check that every fact row's price equals the SCD2
version in effect on its sale date, and a check that the SCD2
history has no overlapping valid ranges and exactly one current
row per product. The workbook's formulas were also recalculated
in LibreOffice: every total matches the recompute exactly,
including the `_xlfn.`-prefixed MAXIFS/MINIFS/AGGREGATE lookups,
with zero error values.

## Reproduce it (2 minutes)

```bash
pip install -r requirements.txt
python3 src/generate_data.py   # 3 SAMPLE files -> data/raw/
python3 src/load_data.py       # schema -> dims (SCD2) -> fact -> data/processed/khyber.db
python3 src/run_queries.py     # 5 SQL queries -> outputs/model_summary.json + answers
python3 src/build_diagram.py   # outputs/er_diagram.png
python3 src/build_charts.py    # 2 charts -> outputs/
python3 src/build_workbook.py  # outputs/data_modelling_workbook_SAMPLE.xlsx
python3 src/build_report.py    # outputs/data_modelling_report_SAMPLE.pdf (3 pages)
python3 src/checks.py          # verification suite — expect all passing
```

To reuse it for a real client: put their sales, products and
customers files in place of the demo files (same column names, or
update `data/schema.sql` to their names), list their own 10
questions, decide the grain in one sentence and the SCD choice
per attribute — then re-run steps 2–8. The model, the workbook
and the PDF rebuild themselves from the new rows, and the five
SQL queries in `sql/` stay with the client as the kept, runnable
answers. The `.db` file is never committed; it rebuilds from the
scripts.
