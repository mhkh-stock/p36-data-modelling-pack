"""P36 — build the 3-page data modelling report PDF (reportlab).

Page 1: the model (grain, star schema diagram) + headline numbers.
Page 2: the worked example's answers — the 10 business questions,
monthly revenue, category mix, new vs returning.
Page 3: the SCD story (the price changes, old vs new price
revenue) + the method + how the client reuses it.

Every number comes from outputs/model_summary.json (which comes
from the DB) — nothing is typed here.
Usage:  python3 src/build_report.py
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "data_modelling_report_SAMPLE.pdf"

NAVY = colors.HexColor("#1F3864")
TEAL = colors.HexColor("#2E7D6F")
GREY = colors.HexColor("#404040")
LIGHT = colors.HexColor("#E8EDF3")

MONTH_NAMES = {"01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
               "05": "May", "06": "Jun", "07": "Jul", "08": "Aug",
               "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"}


def money(n):
    return f"PKR {n:,.0f}"


def main():
    for needed in ("model_summary.json", "business_questions_answers.csv",
                   "er_diagram.png", "scd2_timeline.png"):
        if not (ROOT / "outputs" / needed).exists():
            print(f"FAIL: outputs/{needed} is missing — run the earlier "
                  f"steps first (load, queries, diagram, charts)")
            return 1
    s = json.loads((ROOT / "outputs" / "model_summary.json").read_text())
    rev = s["revenue"]
    counts = s["counts"]

    styles = {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold",
                                fontSize=17, leading=20, textColor=NAVY),
        "sub": ParagraphStyle("sub", fontName="Helvetica", fontSize=9.5,
                              leading=12, textColor=GREY),
        "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11,
                            leading=13, textColor=NAVY, spaceBefore=8,
                            spaceAfter=3),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5,
                               leading=13.5, textColor=colors.black,
                               spaceAfter=4),
        "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9,
                               leading=11),
        "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold",
                                fontSize=9, leading=11),
        "cellc": ParagraphStyle("cellc", fontName="Helvetica", fontSize=9,
                                leading=11, alignment=1),
        "cellcb": ParagraphStyle("cellcb", fontName="Helvetica-Bold",
                                 fontSize=9, leading=11, alignment=1),
        "foot": ParagraphStyle("foot", fontName="Helvetica", fontSize=8,
                               leading=10, textColor=GREY),
    }

    def styled_table(data, widths, total_row=False):
        t = Table(data, colWidths=widths)
        style = [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BFBFBF")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2 if total_row else -1),
             [colors.white, LIGHT]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
        if total_row:
            style.append(("BACKGROUND", (0, -1), (-1, -1), LIGHT))
        t.setStyle(TableStyle(style))
        return t

    # ---- KPI table ----
    kpi_rows = [
        ("Sale lines (fact rows)", f"{counts['sale_lines']:,}",
         f"one row = one sale line, {s['period']}"),
        ("Orders", f"{counts['orders']:,}",
         f"{counts['customers_who_bought']} customers bought"),
        ("Total revenue", money(rev["total_revenue_pkr"]),
         "the fact, summed — every query agrees on it"),
        ("Top category", rev["top_category"],
         f"{money(rev['top_category_revenue_pkr'])} — "
         f"{rev['top_category_share_pct']:.2f}% of revenue"),
        ("Top product", rev["top_product"],
         money(rev["top_product_revenue_pkr"])),
        ("Best month", f"{MONTH_NAMES[rev['best_month'][5:]]} "
         f"{rev['best_month'][:4]}",
         money(rev["best_month_revenue_pkr"])),
        ("Worst month", f"{MONTH_NAMES[rev['worst_month'][5:]]} "
         f"{rev['worst_month'][:4]}",
         money(rev["worst_month_revenue_pkr"])),
        ("Returning customers",
         f"{rev['returning_customer_share_pct']:.1f}% of revenue",
         money(rev["returning_customer_revenue_pkr"])),
        ("Price changes (SCD Type 2)",
         str(counts["scd2_products_changed"]),
         "old price kept its revenue, new price earned its own"),
    ]
    header = [Paragraph("<b>Headline</b>", styles["cellc"]),
              Paragraph("<b>Figure</b>", styles["cellc"]),
              Paragraph("<b>What it means</b>", styles["cellc"])]
    table_data = [header]
    for label, fig, mean in kpi_rows:
        table_data.append([
            Paragraph(label, styles["cell"]),
            Paragraph(f"<b>{fig}</b>", styles["cellc"]),
            Paragraph(mean, styles["cell"]),
        ])
    kpi_table = styled_table(table_data, [140, 120, 230])

    # ---- monthly table ----
    m_header = [Paragraph("<b>Month</b>", styles["cellc"]),
                Paragraph("<b>Sale lines</b>", styles["cellc"]),
                Paragraph("<b>Orders</b>", styles["cellc"]),
                Paragraph("<b>Revenue</b>", styles["cellc"]),
                Paragraph("<b>Share</b>", styles["cellc"])]
    m_data = [m_header]
    for m in s["monthly"]:
        m_data.append([
            Paragraph(f"{MONTH_NAMES[m['month'][5:]]} {m['month'][:4]}",
                      styles["cellc"]),
            Paragraph(str(m["sale_lines"]), styles["cellc"]),
            Paragraph(str(m["orders"]), styles["cellc"]),
            Paragraph(money(m["revenue_pkr"]), styles["cellc"]),
            Paragraph(f"{100 * m['revenue_pkr'] / rev['total_revenue_pkr']:.1f}%",
                      styles["cellc"]),
        ])
    m_data.append([
        Paragraph("<b>TOTAL</b>", styles["cellcb"]),
        Paragraph(f"<b>{counts['sale_lines']:,}</b>", styles["cellcb"]),
        Paragraph(f"<b>{counts['orders']:,}</b>", styles["cellcb"]),
        Paragraph(f"<b>{money(rev['total_revenue_pkr'])}</b>", styles["cellcb"]),
        Paragraph("<b>100%</b>", styles["cellcb"]),
    ])
    monthly_table = styled_table(m_data, [90, 90, 80, 130, 100], total_row=True)

    # ---- category table ----
    c_header = [Paragraph("<b>Category</b>", styles["cellc"]),
                Paragraph("<b>Sale lines</b>", styles["cellc"]),
                Paragraph("<b>Units</b>", styles["cellc"]),
                Paragraph("<b>Revenue</b>", styles["cellc"]),
                Paragraph("<b>Share</b>", styles["cellc"])]
    c_data = [c_header]
    for cat in sorted(s["category_revenue"],
                      key=lambda c: s["category_revenue"][c], reverse=True):
        lines = sum(r["sale_lines"] for r in s["category_mix"]
                    if r["category"] == cat)
        units = sum(r["units_sold"] for r in s["category_mix"]
                    if r["category"] == cat)
        c_data.append([
            Paragraph(cat, styles["cell"]),
            Paragraph(str(lines), styles["cellc"]),
            Paragraph(f"{units:,.0f}", styles["cellc"]),
            Paragraph(money(s["category_revenue"][cat]), styles["cellc"]),
            Paragraph(f"{100 * s['category_revenue'][cat] / rev['total_revenue_pkr']:.1f}%",
                      styles["cellc"]),
        ])
    c_data.append([
        Paragraph("<b>TOTAL</b>", styles["cellb"]),
        Paragraph(f"<b>{counts['sale_lines']:,}</b>", styles["cellcb"]),
        Paragraph(f"<b>{counts['units_sold']:,.0f}</b>", styles["cellcb"]),
        Paragraph(f"<b>{money(rev['total_revenue_pkr'])}</b>", styles["cellcb"]),
        Paragraph("<b>100%</b>", styles["cellcb"]),
    ])
    cat_table = styled_table(c_data, [120, 90, 80, 120, 80], total_row=True)

    # ---- SCD table ----
    scd_header = [Paragraph("<b>Product</b>", styles["cellc"]),
                  Paragraph("<b>Old price</b>", styles["cellc"]),
                  Paragraph("<b>New price</b>", styles["cellc"]),
                  Paragraph("<b>From</b>", styles["cellc"]),
                  Paragraph("<b>Old-price revenue</b>", styles["cellc"]),
                  Paragraph("<b>New-price revenue</b>", styles["cellc"])]
    scd_data = [scd_header]
    for ch in s["price_changes"]:
        old_rev = next(x["revenue_pkr"] for x in s["price_history"]
                       if x["product_id"] == ch["product_id"]
                       and x["version_no"] == 1)
        new_rev = next(x["revenue_pkr"] for x in s["price_history"]
                       if x["product_id"] == ch["product_id"]
                       and x["version_no"] == 2)
        scd_data.append([
            Paragraph(ch["product_name"], styles["cell"]),
            Paragraph(money(ch["old_price_pkr"]), styles["cellc"]),
            Paragraph(money(ch["new_price_pkr"]), styles["cellc"]),
            Paragraph(ch["effective_from"], styles["cellc"]),
            Paragraph(money(old_rev), styles["cellc"]),
            Paragraph(money(new_rev), styles["cellc"]),
        ])
    scd_data.append([
        Paragraph("<b>TOTAL</b>", styles["cellb"]),
        Paragraph("", styles["cellc"]),
        Paragraph("", styles["cellc"]),
        Paragraph("", styles["cellc"]),
        Paragraph(f"<b>{money(rev['old_price_revenue_pkr'])}</b>",
                  styles["cellcb"]),
        Paragraph(f"<b>{money(rev['new_price_revenue_pkr'])}</b>",
                  styles["cellcb"]),
    ])
    scd_table = styled_table(scd_data, [110, 70, 70, 75, 85, 80], total_row=True)

    def section(heading, text):
        return [Paragraph(heading, styles["h"]),
                Paragraph(text, styles["body"])]

    import csv as _csv
    with open(ROOT / "outputs" / "business_questions_answers.csv",
              newline="") as f:
        qrows = list(_csv.DictReader(f))

    flow = [
        Paragraph("Khyber Mart — data modelling report", styles["title"]),
        Paragraph(f"Data Modelling Pack  ·  {s['period']}  ·  "
                  "SAMPLE data — fictional general store, Peshawar",
                  styles["sub"]),
        Paragraph(f"A shop that wants a warehouse it can actually build "
                  f"on does not start with tables — it starts with the "
                  f"questions the warehouse must answer. This pack asked "
                  f"10 business questions first, then built the model "
                  f"that answers them: a star schema with one fact "
                  f"(fact_sales, {counts['sale_lines']:,} sale lines) and "
                  f"five dimensions. Total revenue in the worked example "
                  f"is {money(rev['total_revenue_pkr'])}, and every query "
                  f"in sql/ agrees on that number because every query "
                  f"reads the same fact at the same grain.",
                  styles["body"]),
        Paragraph("1 · The model — a star schema, not a pile of tables",
                  styles["h"]),
        Paragraph("Grain: <b>one row of fact_sales = one sale line</b> "
                  "(one order, one product, one day, one store, one "
                  "channel). The five dimensions hang off it on surrogate "
                  f"keys: dim_date ({counts['dim_date_rows']:,} days), "
                  f"dim_product ({counts['dim_products_distinct']} "
                  f"products, {counts['dim_products']} versions — SCD "
                  f"Type 2 on price), dim_customer "
                  f"({counts['dim_customers']} customers — SCD Type 1 on "
                  f"segment), dim_store ({counts['dim_stores']} shops) "
                  f"and dim_channel ("
                  + " / ".join(sorted({r['channel']
                                       for r in s['channel_store']}))
                  + "). Natural keys (product_id, customer_id) stay "
                  "as attributes, so the business can still find its own "
                  "codes; the surrogate keys are what the joins use.",
                  styles["body"]),
        Image(str(ROOT / "outputs" / "er_diagram.png"),
              width=430, height=262),
        kpi_table,
    ]
    flow += section("2 · The worked example answers its 10 questions",
                    "The questions came first; the model was built to "
                    "answer them. The full question → query → answer list "
                    "is in outputs/business_questions_answers.csv and in "
                    "the workbook's Business Questions sheet; the headline "
                    "answers are below.")
    for q in qrows:
        flow.append(Paragraph(
            f"<b>{q['question_id']}.</b> {q['business_question']} — "
            f"{q['answer']}", styles["body"]))
    flow += section(f"3 · Monthly revenue — "
                    f"{MONTH_NAMES[rev['best_month'][5:]]} best, "
                    f"{MONTH_NAMES[rev['worst_month'][5:]]} worst",
                    f"Revenue runs from {money(rev['worst_month_revenue_pkr'])} "
                    f"in {MONTH_NAMES[rev['worst_month'][5:]]} to "
                    f"{money(rev['best_month_revenue_pkr'])} in "
                    f"{MONTH_NAMES[rev['best_month'][5:]]}. The shape is "
                    f"not a steady climb — the monthly table below shows "
                    f"the ups and downs. A model that only kept "
                    f"monthly totals could show this; a model that keeps "
                    f"the grain can also say <i>why</i> — which category "
                    f"and which channel moved each month.")
    flow.append(monthly_table)
    flow += section(f"4 · Category mix — {rev['top_category']} leads",
                    f"{rev['top_category']} brings "
                    f"{money(rev['top_category_revenue_pkr'])} — "
                    f"{rev['top_category_share_pct']:.1f}% of all revenue "
                    f"— led by "
                    f"{rev['top_product']} "
                    f"({money(rev['top_product_revenue_pkr'])}). "
                    f"{max(s['category_mix'], key=lambda r: r['units_sold'])['category']} "
                    f"sells the most units in its top product while "
                    f"{min(s['category_revenue'], key=s['category_revenue'].get)} "
                    f"brings the least category revenue: the model "
                    f"keeps units and revenue apart on purpose, because a "
                    f"question about 'what sells most' has two different "
                    f"answers and the shop needs both.")
    flow.append(cat_table)
    flow += section("5 · New vs returning — the regulars pay the bills",
                    f"Returning customers bring "
                    f"{money(rev['returning_customer_revenue_pkr'])} "
                    f"({rev['returning_customer_share_pct']:.1f}% of "
                    f"revenue) against "
                    f"{money(rev['new_customer_revenue_pkr'])} "
                    f"({rev['new_customer_share_pct']:.1f}%) from new "
                    f"customers. 'New' means the customer's first-ever "
                    f"order in this model, computed from the fact itself — "
                    f"so the answer stays true even though the customer "
                    f"dimension is Type 1 and keeps no segment history. On "
                    f"average each of the {counts['customers_who_bought']} "
                    f"buying customers placed "
                    f"{rev['avg_orders_per_customer']} orders in the year.")
    flow += section(f"6 · The SCD story — "
                    f"{counts['scd2_products_changed']} price changes",
                    f"{counts['scd2_products_changed']} product(s) changed "
                    f"price in the period. Each change "
                    "closed the old product version and opened a new one, "
                    "so a sale before the change still carries the old "
                    "price and a sale after it carries the new one. The "
                    "old-price versions earned "
                    f"{money(rev['old_price_revenue_pkr'])} and the "
                    f"new-price versions earned "
                    f"{money(rev['new_price_revenue_pkr'])} — and if a "
                    "price changes again tomorrow, re-running the queries "
                    "leaves every old sale untouched. That is the whole "
                    "point of Type 2: history you can still query. "
                    "Customer segment is the opposite choice — Type 1, "
                    "overwritten — because no question in this model asks "
                    "what segment a customer was in last March; "
                    f"{counts['scd1_segment_changes_2025']} customers "
                    f"changed segment and the old values are gone "
                    f"by design, not by accident.")
    flow.append(scd_table)
    flow.append(Image(str(ROOT / "outputs" / "scd2_timeline.png"),
                      width=470, height=190))
    flow += section("Method — question → grain → facts → dimensions → SCD",
                    "Step 1, the 10 business questions, written before a "
                    "single table. Step 2, the grain: one sale line. Step "
                    "3, facts vs dimensions: what is measured (qty, "
                    "amount) goes in the fact; what it is sliced by (date, "
                    "product, customer, store, channel) becomes a "
                    "dimension. Step 4, conformed dimensions: the same "
                    "store and channel keys mean the same thing in every "
                    "query. Step 5, the SCD decision per attribute (the "
                    "full Type 0/1/2/3 table is in docs/modelling_guide.md). "
                    "Step 6, the physical model in data/schema.sql, loaded "
                    "by src/load_data.py, answered by the five SQL queries "
                    "in sql/. src/checks.py recomputes everything "
                    "independently from the raw files — grain uniqueness, "
                    "SCD2 history, referential integrity, query results, "
                    "and the workbook recalculated in LibreOffice.")
    flow += section("How the client reuses this",
                    "Replace the three SAMPLE CSVs with their own sales, "
                    "products and customers, re-run generate → load → "
                    "queries → workbook → report, and the same 10 questions "
                    "get answered on their data. A new price change is one "
                    "row in products_SAMPLE.csv — the load builds the new "
                    "version and the old sales keep their old price. The "
                    "five SQL queries stay with the client: they are the "
                    "kept, runnable answers, not screenshots.")
    flow.append(Spacer(1, 4 * mm))
    flow.append(Paragraph(
        f"SAMPLE — Khyber Mart is fictional; the "
        f"{counts['sale_lines']:,} sale lines are generated with seed "
        f"36, and the {counts['scd2_products_changed']} price changes "
        f"were set on "
        "purpose so the SCD Type 2 history could be proven against them. "
        "What is real is the method: the same question → grain → fact → "
        "dimension → SCD steps, the same schema and the same five queries "
        "run unchanged on the client's real sales file.",
        styles["foot"]))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=12 * mm, bottomMargin=10 * mm,
                            title="Khyber Mart — Data Modelling Report (SAMPLE)",
                            author="Muhammad Hashir")
    doc.build(flow)
    print(f"wrote {OUT.name}")


if __name__ == "__main__":
    main()
