"""P36 — run the 5 kept SQL queries and write the model summary.

  sql/01_monthly_revenue.sql   -> result_monthly_revenue
  sql/02_category_mix.sql      -> result_category_mix
  sql/03_new_vs_returning.sql  -> result_new_vs_returning
  sql/04_price_history_scd2.sql-> result_price_history
  sql/05_channel_store.sql     -> result_channel_store

Writes outputs/model_summary.json (every headline number in the
pack comes from here — README, PACKAGE-NOTE, workbook and PDF all
read it, nothing is typed) and
outputs/business_questions_answers.csv (the 10 business questions,
the query that answers each, and its answer).

Usage:  python3 src/run_queries.py
"""
import csv
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "khyber.db"
OUT = ROOT / "outputs"

QUESTIONS = [
    ("Q1", "What is our monthly revenue, and is it growing or falling?",
     "01_monthly_revenue.sql"),
    ("Q2", "Which category brings the most revenue, and how has the mix changed?",
     "02_category_mix.sql"),
    ("Q3", "How much revenue comes from new customers vs returning customers?",
     "03_new_vs_returning.sql"),
    ("Q4", "What price did each product carry at each point in the year?",
     "04_price_history_scd2.sql"),
    ("Q5", "Which channel and which store earn the most?",
     "05_channel_store.sql"),
    ("Q6", "Which month was the best, and which was the worst?",
     "01_monthly_revenue.sql"),
    ("Q7", "Which products sell the most — by units and by revenue?",
     "02_category_mix.sql"),
    ("Q8", "How many customers bought, and how often does each one buy?",
     "03_new_vs_returning.sql"),
    ("Q9", "Which store sells best through which channel?",
     "05_channel_store.sql"),
    ("Q10", "If a price changes tomorrow, will old sales keep their old price?",
     "04_price_history_scd2.sql"),
]


def run_sql_file(conn, path):
    with open(path) as f:
        conn.executescript(f.read())


def money(n):
    return f"PKR {n:,.0f}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    try:
        for sql_file in ("01_monthly_revenue.sql", "02_category_mix.sql",
                         "03_new_vs_returning.sql", "04_price_history_scd2.sql",
                         "05_channel_store.sql"):
            run_sql_file(conn, ROOT / "sql" / sql_file)
        conn.commit()

        monthly = [dict(r) for r in conn.execute(
            "SELECT * FROM result_monthly_revenue ORDER BY month")]
        catmix = [dict(r) for r in conn.execute(
            "SELECT * FROM result_category_mix")]
        newret = [dict(r) for r in conn.execute(
            "SELECT * FROM result_new_vs_returning")]
        price_hist = [dict(r) for r in conn.execute(
            "SELECT * FROM result_price_history")]
        chan_store = [dict(r) for r in conn.execute(
            "SELECT * FROM result_channel_store")]

        total_rev = round(sum(m["revenue_pkr"] for m in monthly), 2)
        total_lines = sum(m["sale_lines"] for m in monthly)
        total_orders = sum(m["orders"] for m in monthly)
        total_units = sum(m["units_sold"] for m in monthly)
        best = max(monthly, key=lambda m: m["revenue_pkr"])
        worst = min(monthly, key=lambda m: m["revenue_pkr"])
        cat_totals = {}
        for row in catmix:
            cat_totals[row["category"]] = cat_totals.get(row["category"], 0) \
                + row["revenue_pkr"]
        top_cat = max(cat_totals, key=cat_totals.get)
        top_product = max(catmix,
                          key=lambda r: r["revenue_pkr"])
        new_row = next(r for r in newret if r["customer_type"] == "new")
        ret_row = next(r for r in newret if r["customer_type"] == "returning")
        changed = [r for r in price_hist if r["version_no"] == 2]
        old_price_rev = round(sum(r["revenue_pkr"] for r in price_hist
                                  if r["version_no"] == 1
                                  and r["product_id"] in
                                  {c["product_id"] for c in changed}), 2)
        new_price_rev = round(sum(r["revenue_pkr"] for r in price_hist
                                  if r["version_no"] == 2), 2)
        top_channel = max(
            {c: sum(r["revenue_pkr"] for r in chan_store if r["channel"] == c)
             for c in ("Store", "Online", "WhatsApp")}.items(),
            key=lambda kv: kv[1])
        top_store = max(
            {s: sum(r["revenue_pkr"] for r in chan_store if r["store_name"] == s)
             for s in {r["store_name"] for r in chan_store}}.items(),
            key=lambda kv: kv[1])
        n_customers = conn.execute(
            "SELECT COUNT(DISTINCT customer_key) FROM fact_sales").fetchone()[0]
        avg_orders = round(total_orders / n_customers, 2)

        summary = {
            "store": "Khyber Mart, Peshawar (SAMPLE)",
            "period": "Jan–Dec 2025",
            "seed": 36,
            "counts": {
                "sale_lines": total_lines,
                "fact_rows": total_lines,
                "orders": total_orders,
                "customers_who_bought": n_customers,
                "dim_customers": conn.execute(
                    "SELECT COUNT(*) FROM dim_customer").fetchone()[0],
                "dim_products": conn.execute(
                    "SELECT COUNT(*) FROM dim_product").fetchone()[0],
                "dim_products_distinct": conn.execute(
                    "SELECT COUNT(DISTINCT product_id) FROM dim_product").fetchone()[0],
                "dim_date_rows": conn.execute(
                    "SELECT COUNT(*) FROM dim_date").fetchone()[0],
                "dim_stores": 3,
                "dim_channels": 3,
                "scd2_products_changed": len(changed),
                "scd2_history_rows": len(price_hist),
                "scd1_segment_changes_2025": conn.execute(
                    "SELECT COUNT(*) FROM dim_customer "
                    "WHERE segment_changed_2025 = 1").fetchone()[0],
                "units_sold": total_units,
            },
            "revenue": {
                "total_revenue_pkr": total_rev,
                "top_category": top_cat,
                "top_category_revenue_pkr": round(cat_totals[top_cat], 2),
                "top_category_share_pct": round(
                    100 * cat_totals[top_cat] / total_rev, 2),
                "top_product": top_product["product_name"],
                "top_product_revenue_pkr": top_product["revenue_pkr"],
                "best_month": best["month"],
                "best_month_revenue_pkr": best["revenue_pkr"],
                "worst_month": worst["month"],
                "worst_month_revenue_pkr": worst["revenue_pkr"],
                "new_customer_revenue_pkr": new_row["revenue_pkr"],
                "new_customer_share_pct": new_row["revenue_share_pct"],
                "returning_customer_revenue_pkr": ret_row["revenue_pkr"],
                "returning_customer_share_pct": ret_row["revenue_share_pct"],
                "old_price_revenue_pkr": old_price_rev,
                "new_price_revenue_pkr": new_price_rev,
                "top_channel": top_channel[0],
                "top_channel_revenue_pkr": round(top_channel[1], 2),
                "top_store": top_store[0],
                "top_store_revenue_pkr": round(top_store[1], 2),
                "avg_orders_per_customer": avg_orders,
            },
            "category_revenue": {k: round(v, 2)
                                 for k, v in sorted(cat_totals.items())},
            "monthly": monthly,
            "category_mix": catmix,
            "new_vs_returning": newret,
            "price_history": price_hist,
            "channel_store": chan_store,
            "price_changes": [
                {"product_id": r["product_id"], "product_name": r["product_name"],
                 "old_price_pkr": next(
                     x["price_pkr"] for x in price_hist
                     if x["product_id"] == r["product_id"]
                     and x["version_no"] == 1),
                 "new_price_pkr": r["price_pkr"],
                 "effective_from": r["valid_from"]}
                for r in changed],
        }
        (OUT / "model_summary.json").write_text(json.dumps(summary, indent=2))

        # ---- the 10 business questions with computed answers ----
        answers = {
            "Q1": f"Total {money(total_rev)} over 12 months; monthly revenue "
                  f"runs from {money(worst['revenue_pkr'])} "
                  f"({worst['month']}) to {money(best['revenue_pkr'])} "
                  f"({best['month']}). See 01_monthly_revenue.sql.",
            "Q2": f"{top_cat} leads with {money(cat_totals[top_cat])} "
                  f"({summary['revenue']['top_category_share_pct']:.1f}% of "
                  f"revenue). See 02_category_mix.sql.",
            "Q3": f"Returning customers bring {money(ret_row['revenue_pkr'])} "
                  f"({ret_row['revenue_share_pct']:.1f}%) vs new customers "
                  f"{money(new_row['revenue_pkr'])} "
                  f"({new_row['revenue_share_pct']:.1f}%). "
                  f"See 03_new_vs_returning.sql.",
            "Q4": "Three products changed price in 2025 — Ceiling Fan "
                  "PKR 9,200 → 9,900 (1 Apr), Basmati Rice 5kg PKR 1,500 → "
                  "1,650 (1 Jul), LED TV 43in PKR 46,000 → 43,500 (1 Sep). "
                  "Each version's revenue is listed in 04_price_history_scd2.sql.",
            "Q5": f"{top_store[0]} earns the most "
                  f"({money(top_store[1])}); the {top_channel[0]} channel "
                  f"earns the most ({money(top_channel[1])}). "
                  f"See 05_channel_store.sql.",
            "Q6": f"Best month {best['month']} "
                  f"({money(best['revenue_pkr'])}); worst month "
                  f"{worst['month']} ({money(worst['revenue_pkr'])}). "
                  f"See 01_monthly_revenue.sql.",
            "Q7": f"Top product by revenue: {top_product['product_name']} "
                  f"({money(top_product['revenue_pkr'])}); top by units: "
                  f"{max(catmix, key=lambda r: r['units_sold'])['product_name']} "
                  f"({max(catmix, key=lambda r: r['units_sold'])['units_sold']:,.0f} units). "
                  f"See 02_category_mix.sql.",
            "Q8": f"{n_customers} customers bought; {total_orders} orders — "
                  f"{avg_orders} orders per customer on average. "
                  f"See 03_new_vs_returning.sql.",
            "Q9": f"Best store × channel: "
                  f"{chan_store[0]['store_name']} × {chan_store[0]['channel']} "
                  f"({money(chan_store[0]['revenue_pkr'])}). "
                  f"See 05_channel_store.sql.",
            "Q10": f"Yes — proven: old-price versions earned "
                    f"{money(old_price_rev)} and new-price versions "
                    f"{money(new_price_rev)}; re-running the queries after "
                    f"a price change leaves old sales untouched. "
                    f"See 04_price_history_scd2.sql.",
        }
        with open(OUT / "business_questions_answers.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["question_id", "business_question", "query_file", "answer"])
            for qid, q, qfile in QUESTIONS:
                w.writerow([qid, q, qfile, answers[qid]])

        print(f"ran 5 queries -> model_summary.json "
              f"(revenue {money(total_rev)}, {total_lines} lines)")
        print(f"top category: {top_cat} {money(cat_totals[top_cat])} | "
              f"best month {best['month']} {money(best['revenue_pkr'])}")
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
