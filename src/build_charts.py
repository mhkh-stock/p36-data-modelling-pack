"""P36 — the two modelling charts (matplotlib renders, not screenshots).

  scd2_timeline.png     — the price of each changed product across
                          the period: a step at the change date, flat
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
PALETTE = [NAVY, TEAL, AMBER, "#7C3AED", "#0E7490", "#B3261E",
           "#4D7C0F", "#9D174D"]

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
    summary_path = ROOT / "outputs" / "model_summary.json"
    db_path = ROOT / "data" / "processed" / "khyber.db"
    if not summary_path.exists() or not db_path.exists():
        print("FAIL: model_summary.json or khyber.db is missing — run "
              "src/load_data.py then src/run_queries.py first")
        return 1
    s = json.loads(summary_path.read_text())
    monthly = s["monthly"]
    import calendar as _cal
    labels = [f"{_cal.month_abbr[int(m['month'][5:7])]}\n{m['month'][:4]}"
              for m in monthly]
    period = s.get("period", "")

    # ---- 1. SCD2 price timeline ----
    import numpy as np
    months = np.arange(len(monthly))
    fig, ax = plt.subplots(figsize=(10, 4.4))
    month_keys = [m["month"] for m in monthly]
    for ch in s["price_changes"]:
        old, new = ch["old_price_pkr"], ch["new_price_pkr"]
        eff = ch["effective_from"][:7]
        xs = list(range(len(monthly)))
        ys = [old if mk < eff else new for mk in month_keys]
        ax.step(xs, ys, where="post", lw=2.5,
                label=f"{ch['product_name']}: {old:,.0f} → {new:,.0f} "
                      f"from {ch['effective_from']}")
    ax.set_xticks(months)
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.3, len(monthly) - 0.7)
    ax.set_ylabel("Price (PKR)")
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax.set_title(f"SCD Type 2 — price changes (SAMPLE, Khyber Mart, {period})")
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
    cats = sorted({cat for _ym, cat, _rev in rows},
                  key=lambda c: -sum(r for _y, cc, r in rows if cc == c))
    month_idx = {m["month"]: i for i, m in enumerate(monthly)}
    data = {c: [0.0] * len(monthly) for c in cats}
    for ym, cat, rev in rows:
        if ym in month_idx:
            data[cat][month_idx[ym]] = rev
    x = np.arange(len(monthly))
    fig, ax = plt.subplots(figsize=(10, 4.4))
    bottom = np.zeros(len(monthly))
    for i, c in enumerate(cats):
        vals = np.array(data[c])
        ax.bar(x, vals, 0.65, bottom=bottom,
               color=CAT_COLORS.get(c, PALETTE[i % len(PALETTE)]), label=c)
        bottom += vals
    totals = [m["revenue_pkr"] for m in monthly]
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax.set_ylabel("Revenue")
    ax.set_ylim(0, max(totals) * 1.18)
    ax.set_title(f"Khyber Mart — monthly revenue by category (SAMPLE, {period})")
    ax.grid(axis="y", color=LIGHT, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for i, t in enumerate(totals):
        ax.text(i, t + 45_000, f"PKR {t / 1_000_000:.2f}M", ha="center",
                fontsize=8.5, color=NAVY, fontweight="bold")
    ax.legend(frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.12), ncol=min(4, len(cats)))
    fig.tight_layout()
    fig.savefig(OUT / "monthly_category.png", dpi=150)
    plt.close(fig)

    for name in ("scd2_timeline.png", "monthly_category.png"):
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
