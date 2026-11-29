"""P36 — the two modelling charts (matplotlib renders, not screenshots).

  scd2_timeline.png     — the price of each of the 3 changed products
                          across 2025: a step at the change date, flat
                          before and after — the SCD Type 2 story as a
                          picture (old sales keep the old price)
  monthly_category.png  — monthly revenue stacked by category

Every number comes from outputs/model_summary.json (which comes
from the DB) — nothing is typed here.
Usage:  python3 src/build_charts.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

NAVY = "#1F3864"
TEAL = "#2E7D6F"
AMBER = "#C77D00"
RED = "#B3261E"
GREY = "#6B7280"
LIGHT = "#E8EDF3"
CAT_COLORS = {"Electronics": NAVY, "Home & Kitchen": TEAL,
              "Groceries": AMBER, "Clothing": "#7C3AED"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": "#CBD5E1",
    "axes.labelcolor": "#1F2937",
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "figure.facecolor": "white",
})


def pkr_m(x, _pos=None):
    if x >= 1_000_000:
        return f"PKR {x / 1_000_000:.1f}M"
    return f"PKR {x / 1_000:.0f}k"


def main():
    s = json.loads((ROOT / "outputs" / "model_summary.json").read_text())
    monthly = s["monthly"]
    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    # ---- 1. SCD2 price timeline ----
    import numpy as np
    months = np.arange(1, 13)
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for ch in s["price_changes"]:
        old, new = ch["old_price_pkr"], ch["new_price_pkr"]
        eff = int(ch["effective_from"][5:7])
        xs = list(range(1, 13))
        ys = [old if m < eff else new for m in xs]
        ax.step(xs, ys, where="post", lw=2.5,
                label=f"{ch['product_name']}: {old:,.0f} → {new:,.0f} "
                      f"from {ch['effective_from']}")
    ax.set_xticks(months)
    ax.set_xticklabels(labels)
    ax.set_xlim(0.7, 12.3)
    ax.set_ylabel("Price (PKR)")
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax.set_title("SCD Type 2 — price changes in 2025 (SAMPLE, Khyber Mart)")
    ax.grid(axis="y", color=LIGHT, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.text(0.01, 0.94,
            "A price change opens a new version — old sales keep the old price.",
            transform=ax.transAxes, fontsize=9, color=TEAL, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.4", fc="#E6F2EE", ec="none"))
    ax.legend(frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.13), ncol=1, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "scd2_timeline.png", dpi=150)
    plt.close(fig)

    # ---- 2. monthly revenue stacked by category ----
    # category revenue per month comes from the DB via the summary's
    # monthly totals + category mix; rebuild the monthly split here
    # from the summary's category totals is not enough, so the chart
    # reads the DB directly through model_summary.json's monthly list
    # and the per-month category split stored in the summary.
    import sqlite3
    conn = sqlite3.connect(ROOT / "data" / "processed" / "khyber.db")
    rows = conn.execute(
        """SELECT d.year_month, p.category, SUM(f.line_amount_pkr)
           FROM fact_sales f
           JOIN dim_date d ON d.date_key = f.date_key
           JOIN dim_product p ON p.product_key = f.product_key
           GROUP BY d.year_month, p.category
           ORDER BY d.year_month""").fetchall()
    conn.close()
    cats = ["Electronics", "Home & Kitchen", "Groceries", "Clothing"]
    data = {c: [0.0] * 12 for c in cats}
    for ym, cat, rev in rows:
        data[cat][int(ym[5:]) - 1] = rev
    x = np.arange(12)
    fig, ax = plt.subplots(figsize=(10, 4.4))
    bottom = np.zeros(12)
    for c in cats:
        vals = np.array(data[c])
        ax.bar(x, vals, 0.65, bottom=bottom, color=CAT_COLORS[c], label=c)
        bottom += vals
    totals = [m["revenue_pkr"] for m in monthly]
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax.set_ylabel("Revenue")
    ax.set_ylim(0, max(totals) * 1.18)
    ax.set_title("Khyber Mart — monthly revenue by category (SAMPLE, 2025)")
    ax.grid(axis="y", color=LIGHT, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for i, t in enumerate(totals):
        ax.text(i, t + 45_000, f"PKR {t / 1_000_000:.2f}M", ha="center",
                fontsize=8.5, color=NAVY, fontweight="bold")
    ax.legend(frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.12), ncol=4)
    fig.tight_layout()
    fig.savefig(OUT / "monthly_category.png", dpi=150)
    plt.close(fig)

    for name in ("scd2_timeline.png", "monthly_category.png"):
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
