# P36 — Package Note (Fiverr-ready)

**Gig title:** I will design your data model — from business questions to a star schema you can build on

**What the client gets:** a data modelling pack that turns their
business questions into a warehouse-ready model: 10 business
questions agreed before any table is drawn, a conceptual model
(entities + relationships, as a Mermaid diagram), a logical model
(tables, keys, relationships, a grain statement for the fact), a
physical star schema in SQLite they can build from (fact + date,
product, customer, store and channel dimensions, surrogate keys,
SCD Type 2 on price with valid-from/valid-to history and SCD
Type 1 on customer segment, each choice justified in writing),
five kept SQL queries that answer the 10 questions, a live-formula
Excel workbook (Model Summary + Business Questions + Fact Sample
+ Dim Product with the SCD2 history + Dim Customer + Monthly
Revenue + Category Mix + Data Dictionary), a 3-page modelling
report PDF, the rendered star-schema diagram, two charts (the
SCD2 price-change timeline and monthly revenue by category), a
full data dictionary, and a modelling guide that teaches their
team the method (question → grain → facts vs dimensions →
conformed dimensions → SCD decision table → naming conventions)
so they can extend the model themselves. Delivered as a GitHub
repo they can re-run on their own data.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — a fictional general store in
Peshawar, 1,200 sale lines, Jan–Dec 2025, total revenue
PKR 14,780,930. The skill and the method are real, the business
is not. The 3 price changes in the sample were set on purpose so
the SCD Type 2 history could be proven against them: Ceiling Fan
PKR 9,200 → 9,900 (1 Apr 2025), Basmati Rice 5kg PKR 1,500 →
1,650 (1 Jul 2025), LED TV 43in PKR 46,000 → 43,500 (1 Sep 2025).
Old-price versions earned PKR 2,543,200 and new-price versions
PKR 1,459,350 — and the checks prove every one of the 1,200 fact
rows carries the price in effect on its sale date, with no
overlapping valid ranges and exactly one current row per product.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | The 10 business questions agreed with the client, the conceptual model (Mermaid ER diagram + entity descriptions), the logical model (tables, keys, grain statement), and the physical star schema as SQL DDL they can run |
| Standard | $65 | 4 days | Everything in Basic + the SQLite database built from their sales file, the five kept SQL queries that answer the 10 questions, the full workbook (Model Summary + Business Questions + Fact Sample + Dim Product with SCD2 history + Dim Customer + Monthly Revenue + Category Mix + Data Dictionary), the rendered star-schema diagram, the two charts, the 3-page modelling report PDF, the data dictionary, the data-quality checks as code |
| Premium | $140 | 6 days | Everything in Standard + the modelling guide written for their team (the method, the SCD decision table for every attribute that can change, naming conventions, what to change for their own data), a worked example on their own data with the 10 answers computed, 1 revision round |

**What's NOT included:** the client's data itself (this service
designs the model from the sales, products and customers files
they share — a sample of each is enough to start); building the
warehouse itself (this service delivers the model the warehouse
is built on — the warehouse build is the companion service, P24/
P25); a dashboard (this service answers the questions in SQL and
Excel — the dashboard build is a separate pack); accounting or
tax advice (this service models revenue as the files state it —
the books stay with their accountant).

**Delivery time note:** counts from the day the client shares
their sales file and their 10 questions (or the workshop call
that agrees them), not from order placement.

**Proof this service works:** this repo's SAMPLE — 1,200 sale
lines, 729 orders, 276 customers who bought, revenue
PKR 14,780,930, every one of the five queries agreeing on that
total because every query reads the same fact at the same grain;
top category Electronics PKR 8,968,000 (60.67%), best month
August 2025 PKR 1,571,600, worst month January 2025 PKR 932,450,
returning customers 78.3% of revenue (PKR 11,573,440) vs new
customers 21.7% (PKR 3,207,490); three real price changes with
old sales provably keeping their old price; a verified 3-page
modelling report PDF, a workbook whose formulas were recalculated
in LibreOffice with zero error values (including the
MAXIFS/MINIFS/AGGREGATE lookups), and a full verification suite
passing.
