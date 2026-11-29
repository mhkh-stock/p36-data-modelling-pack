# Conceptual model — Khyber Mart (SAMPLE)

The conceptual model is the business view: what exists in the
shop, and how the pieces relate — before any table, key or type.
It is deliberately free of implementation: no surrogate keys, no
valid_from/valid_to, no data types. Those arrive in the logical
and physical models.

## The diagram

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ SALE_LINE : contains
    SALE_LINE }o--|| PRODUCT : "is a sale of"
    SALE_LINE }o--|| STORE : "sold at"
    SALE_LINE }o--|| CHANNEL : "sold through"
    SALE_LINE }o--|| DATE : "sold on"
    PRODUCT }o--|| CATEGORY : "belongs to"
    PRODUCT ||--o{ PRICE_VERSION : "priced by"
    CUSTOMER ||--o{ SEGMENT : "currently in"
```

## Entities

| Entity | What it is | Key facts about it |
|---|---|---|
| **CUSTOMER** | A person who buys from Khyber Mart | 300 in the sample; has a name, a city, a signup date and a current segment (Regular / Silver / Gold) |
| **ORDER** | One basket at one till (or one checkout) | 729 orders in the sample; an order has 1–3 sale lines; the order is the unit the customer experiences |
| **SALE_LINE** | One product on one order — the grain | 1,200 lines; carries the quantity, the price in effect that day, and the amount (qty × price) |
| **PRODUCT** | Something the shop sells | 20 products in 4 categories; a product's price can change, and each change is a new price version |
| **PRICE_VERSION** | One price of one product over one period | 23 versions for 20 products — 3 products changed price in 2025 |
| **CATEGORY** | A shelf the product sits on | 4: Groceries, Electronics, Home & Kitchen, Clothing |
| **STORE** | One of the 3 shops | Main Bazaar, University Road, Saddar |
| **CHANNEL** | How the sale reached the shop | Store, Online, WhatsApp |
| **DATE** | One calendar day | 365 days of 2025; month, quarter, weekday, weekend |
| **SEGMENT** | A customer band | Regular / Silver / Gold — current value only (Type 1) |

## Relationships (read them as sentences)

- A **customer places many orders**; an order belongs to one customer.
- An **order contains 1–3 sale lines**; a sale line belongs to one order.
- A **sale line is a sale of one product**, sold at **one store**,
  through **one channel**, on **one date**.
- A **product belongs to one category**; a category has many products.
- A **product is priced by many price versions** over time; at any
  date exactly one version is in effect.
- A **customer is currently in one segment**; the segment can
  change, and the old value is not kept (Type 1).

## What the conceptual model deliberately leaves out

- **Surrogate keys** — the business does not think in
  `product_key`; those arrive in the physical model.
- **The SCD mechanics** (`valid_from`, `valid_to`, `is_current`) —
  the concept is "a price has versions"; the mechanics are
  physical.
- **Data types and constraints** — those are logical/physical.
- **The order entity as a table** — in the physical model the
  order survives only as `order_id` on the fact. There is no
  `dim_order`, because no question asks about orders except by
  counting them and grouping their lines. If the client later
  needs order-level attributes (discount, delivery fee), the order
  becomes a dimension or a second fact — a deliberate extension,
  not an oversight.

## From here to the logical model

| Conceptual entity | Logical / physical table |
|---|---|
| SALE_LINE | `fact_sales` (grain: one sale line) |
| DATE | `dim_date` |
| PRODUCT + PRICE_VERSION | `dim_product` (one row per version — SCD Type 2) |
| CUSTOMER + SEGMENT | `dim_customer` (one row per customer — SCD Type 1) |
| STORE | `dim_store` |
| CHANNEL | `dim_channel` |
| CATEGORY | attribute `category` on `dim_product` (4 values — too small for its own table) |
| ORDER | `order_id` attribute on `fact_sales` (no table — see above) |

The rendered star-schema diagram is `outputs/er_diagram.png`.
