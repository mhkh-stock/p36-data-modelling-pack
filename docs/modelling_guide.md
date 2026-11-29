# The modelling method — from business questions to a star schema

This is the method the client pays for. The worked example
(Khyber Mart, SAMPLE) is the proof that the method works; the
method itself is what transfers to the client's own data. Read
this before changing anything in `data/schema.sql`.

## Step 1 — Write the questions first, before a single table

A model built before its questions is a pile of tables. This pack
asked 10 business questions first (README + `outputs/
business_questions_answers.csv`), and every table exists because
a question needs it. A table no question needs is a table that
should not exist yet.

Rule: if a new question arrives later, add it to the list, then
decide whether the model already answers it. Most new questions
are answered by a new query on the same model — that is the test
that the model was built right.

## Step 2 — Fix the grain, in one sentence

> **One row of fact_sales = one sale line** (one order, one
> product, one day, one store, one channel).

The grain is the most important decision in the model, and it is
made once, here, in `data/schema.sql`. Everything else follows:

- A finer grain (one row per item scanned) would double-count
  nothing but would bloat the fact for no question asked.
- A coarser grain (one row per order) would lose the product
  split — Q2 and Q7 could never be answered.
- Every query in `sql/` groups from this grain. Two queries can
  only disagree if one of them changed the grain, and
  `src/checks.py` proves none of them did: the monthly revenue,
  the category mix, the new-vs-returning split and the channel ×
  store split all sum to the same total, PKR 14,780,930.

## Step 3 — Facts vs dimensions

| Goes in the fact | Goes in a dimension |
|---|---|
| What is **measured**: qty, unit_price_pkr, line_amount_pkr | What a measure is **sliced by**: date, product, customer, store, channel |
| Numbers you sum, average or compare | Text you group, filter or sort by |
| One row per grain | One row per member (per day, per product version, per customer) |

If a column is a number you would add up, it is a fact. If it is
a word you would put on an axis, it is a dimension. A column that
is neither is probably not needed.

## Step 4 — Conformed dimensions

`dim_store` and `dim_channel` are **conformed**: the same store
key and the same channel key mean the same thing in every query.
That is why Q9 (which store sells best through which channel?)
works at all — the cross of two dimensions on one fact only
means something when both dimensions are shared, not redefined
per query. `dim_date` is conformed the same way: every query's
"month" is `dim_date.year_month`, never a string cut from a date
in SQL.

## Step 5 — The SCD decision (which history to keep)

"SCD" = slowly changing dimension: what happens when a
dimension's attribute changes. The choice is per attribute, not
per table — and the wrong choice either loses history the business
needs or keeps history nobody asks for.

| Type | What happens on a change | Keep it when… | In this model |
|---|---|---|---|
| **Type 0** | Never change; the value is fixed forever | The attribute cannot change by definition (e.g. a product's category as sold — actually it can, so not used here) | — |
| **Type 1** | Overwrite in place; old value is lost | No question asks what the old value was; only "now" matters | `dim_customer.segment` — no question asks "what segment was this customer in March?"; 24 customers changed segment in 2025 and the old values are gone by design |
| **Type 2** | New row; old row closed with valid_to, new row opens with valid_from | History must stay queryable: old facts must keep their old value | `dim_product.unit_price_pkr` — 3 price changes in 2025, each a new version; old sales keep the old price (old-price revenue PKR 2,543,200 vs new-price PKR 1,459,350) |
| **Type 3** | Keep previous value in a separate column | Only the immediately-previous value matters (e.g. "previous price" on a report) | Not needed here — Type 2 already answers "what was the price then?" for any date |

How to decide for a new attribute: ask one question — **"will
anyone ever ask what this value was on a past date?"** Yes →
Type 2. No → Type 1. "Only the last one" → Type 3. "It cannot
change" → Type 0. Write the answer in `data/schema.sql` next to
the column, the way this model does.

## Step 6 — Surrogate keys, natural keys, and why both

- **Surrogate key** (`product_key`, `customer_key`, …): an
  integer the warehouse owns. It is what joins use — it never
  changes even when the business renames a product, and it is
  what makes Type 2 work (two versions of one product have two
  different surrogate keys).
- **Natural key** (`product_id`, `customer_id`): the business's
  own code. It stays in the dimension as an attribute so the
  business can still find its own products — but nothing joins
  on it.

Never join on a name. Names change; keys do not.

## Step 7 — Naming conventions

- Tables: `fact_<thing>` for facts, `dim_<thing>` for dimensions.
- Keys: `<thing>_key` for surrogate keys, `<thing>_id` for natural
  keys.
- Money: `<measure>_pkr` — the currency is in the name, so a
  query never silently mixes currencies.
- Dates: `valid_from` / `valid_to` (inclusive) on every Type 2
  row; `full_date` is always ISO YYYY-MM-DD; `date_key` is
  YYYYMMDD as an integer.
- Result tables: `result_<question>` — one per kept query.

## What the client changes for their own data

1. Replace the three SAMPLE CSVs with their own sales, products
   and customers (same column names, or update `data/schema.sql`).
2. List their own 10 questions — keep the ones that fit, replace
   the ones that do not.
3. Decide the grain in one sentence. If their grain is "one row
   per order line" it is the same model; if it is "one row per
   day per product" the fact changes and the queries change with it.
4. Walk the SCD table above for every attribute that can change
   (price, segment, store area, channel name) and record the
   choice next to the column.
5. Re-run: `generate → load → run_queries → charts → workbook →
   report → checks`. The checks fail loudly if the grain, the
   SCD history or any total breaks.

## Limits, stated plainly

- This is a **star schema for one fact**. A shop with several
  facts (sales + stock + returns) needs a fact constellation, not
  a bigger star — the method is the same, the schema grows.
- Type 1 loses history by design. If the client later asks "what
  segment were they in?", the answer is a rebuild of the customer
  dimension as Type 2 — it cannot be recovered from this model.
- The sample covers one year, 4 categories, 3 channels, 3 stores.
  A real shop's catalogue is bigger; the schema does not care,
  but the load time and the workbook size will grow with it.
