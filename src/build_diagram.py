"""P36 — render the star-schema / ER diagram (matplotlib, not a
screenshot): dim_date, dim_product, dim_customer, dim_store and
dim_channel around the central fact_sales, with the join key on
each arrow and the SCD type on the dimension boxes.

Every label comes from data/schema.sql + outputs/model_summary.json
— the table and column names are the real ones.
Usage:  python3 src/build_diagram.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "er_diagram.png"

NAVY = "#1F3864"
TEAL = "#2E7D6F"
LIGHT = "#E8EDF3"
AMBER = "#C77D00"
GREY = "#404040"


def box(ax, x, y, w, h, title, lines, title_color=NAVY, edge=NAVY):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor="white", edgecolor=edge, lw=2))
    ax.add_patch(FancyBboxPatch(
        (x, y + h - 0.62), w, 0.62,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=title_color, edgecolor=title_color, lw=0))
    ax.text(x + w / 2, y + h - 0.31, title, ha="center", va="center",
            fontsize=11, fontweight="bold", color="white")
    for i, ln in enumerate(lines):
        ax.text(x + 0.18, y + h - 0.95 - i * 0.34, ln, ha="left",
                va="center", fontsize=8.5, color=GREY,
                fontweight="bold" if ln.startswith("PK") or ln.startswith("FK")
                else "normal")


def arrow(ax, p1, p2, label):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>",
                                 mutation_scale=14, color=TEAL, lw=1.8,
                                 connectionstyle="arc3,rad=0.08"))
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mx, my + 0.25, label, ha="center", va="bottom", fontsize=8,
            color=TEAL, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=TEAL, lw=0.8))


def main():
    summary_path = ROOT / "outputs" / "model_summary.json"
    if not summary_path.exists():
        print("FAIL: outputs/model_summary.json is missing — run "
              "src/run_queries.py first")
        return 1
    s = json.loads(summary_path.read_text())
    counts = s["counts"]
    fig, ax = plt.subplots(figsize=(14, 8.5))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.5)
    ax.axis("off")
    ax.set_title(f"Khyber Mart — star schema (SAMPLE, {s['period']})\n"
                 "one row of fact_sales = one sale line",
                 fontsize=14, fontweight="bold", color=NAVY, pad=12)

    # centre: the fact
    box(ax, 5.1, 2.9, 3.8, 3.6, f"fact_sales  ({counts['sale_lines']:,} rows)",
        ["PK  sale_id",
         "FK  date_key → dim_date",
         "FK  product_key → dim_product",
         "FK  customer_key → dim_customer",
         "FK  store_key → dim_store",
         "FK  channel_key → dim_channel",
         "     qty · unit_price_pkr",
         "     line_amount_pkr = qty × price"],
        title_color="#B3261E", edge="#B3261E")

    # top-left: dim_date
    box(ax, 0.3, 6.0, 3.6, 2.0, f"dim_date  ({counts['dim_date_rows']:,} rows)",
        ["PK  date_key (YYYYMMDD)",
         "     full_date · month · quarter",
         "     day_of_week · is_weekend"])
    # top-right: dim_product (SCD2)
    box(ax, 10.1, 6.0, 3.6, 2.3, f"dim_product  ({counts['dim_products']} rows) — SCD Type 2",
        ["PK  product_key (surrogate)",
         "     product_id · category",
         "     price · valid_from / valid_to",
         "     is_current · version_no"], title_color=AMBER, edge=AMBER)
    # bottom-left: dim_customer (SCD1)
    box(ax, 0.3, 0.5, 3.6, 2.0, f"dim_customer  ({counts['dim_customers']} rows) — SCD Type 1",
        ["PK  customer_key (surrogate)",
         "     customer_id · name · city",
         "     segment (overwritten)"])
    # bottom-centre: dim_store
    box(ax, 5.1, 0.5, 3.8, 1.7, f"dim_store  ({counts['dim_stores']} rows)",
        ["PK  store_key (surrogate)",
         "     store_id · store_name · area"])
    # bottom-right: dim_channel
    box(ax, 10.1, 0.5, 3.6, 1.7, f"dim_channel  ({counts['dim_channels']} rows)",
        ["PK  channel_key (surrogate)",
         f"     channel: {' / '.join(sorted({r['channel'] for r in s['channel_store']}))}"])

    arrow(ax, (2.1, 6.0), (5.6, 5.9), "date_key")
    arrow(ax, (11.9, 6.0), (8.9, 5.2), "product_key")
    arrow(ax, (2.1, 2.5), (5.6, 3.6), "customer_key")
    arrow(ax, (7.0, 2.2), (7.0, 2.9), "store_key")
    arrow(ax, (11.9, 2.2), (8.4, 3.6), "channel_key")

    ax.text(7.0, 0.12,
            f"Grain: one fact row = one sale line  ·  Revenue "
            f"PKR {s['revenue']['total_revenue_pkr']:,.0f}  ·  "
            f"{s['counts']['sale_lines']:,} lines  ·  "
            f"{s['counts']['scd2_products_changed']} products with a price "
            f"change (SCD Type 2)  ·  segment is Type 1 (overwritten)",
            ha="center", va="bottom", fontsize=9, color=GREY)
    fig.tight_layout()
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT.name}")


if __name__ == "__main__":
    main()
