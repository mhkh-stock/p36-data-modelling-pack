"""P36 — build the Data Modelling workbook (openpyxl, live formulas).

Sheets:
  Model Summary       — the cover: KPIs as live formulas on the
                        Monthly Revenue and Category Mix sheets.
                        Best/worst month via _xlfn.MAXIFS / MINIFS,
                        average month via _xlfn.AGGREGATE; the star
                        diagram and the SCD2 timeline embedded.
  Business Questions  — the 10 questions, the query that answers
                        each, and its computed answer
  Fact Sample         — the first 100 fact rows (line amount is a
                        live =qty x price formula on every row)
  Dim Product         — all SCD2 versions, incl. the price
                        changes, with live totals
  Dim Customer        — all customers (Type 1: current segment)
  Monthly Revenue     — 12 months + TOTAL, live share/variance
  Category Mix        — 4 categories + TOTAL, live shares
  Data Dictionary     — every table + column + rule

The _xlfn. prefix on MAXIFS/MINIFS/AGGREGATE is the 2026-11-08
lesson: openpyxl writes it verbatim and LibreOffice recalculates
it; src/checks.py recalculates the workbook in LibreOffice and
compares every KPI with an independent recompute.
Usage:  python3 src/build_workbook.py
"""
import csv
import json
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "khyber.db"
OUT = ROOT / "outputs" / "data_modelling_workbook_SAMPLE.xlsx"

NAVY = "1F3864"
TEAL = "2E7D6F"
AMBER = "C77D00"
NAVY_FILL = PatternFill("solid", fgColor=NAVY)
TEAL_FILL = PatternFill("solid", fgColor=TEAL)
LIGHT_FILL = PatternFill("solid", fgColor="E8EDF3")
WHITE_FONT = Font(color="FFFFFF", bold=True, size=12)
TITLE_FONT = Font(color=NAVY, bold=True, size=18)
SUB_FONT = Font(color="404040", size=11)
HEAD_FONT = Font(color="FFFFFF", bold=True, size=11)
BODY_FONT = Font(size=11)
SMALL_FONT = Font(size=10, color="404040")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
PKR_FMT = '#,##0'
PCT_FMT = '0.00%'

MONTH_NAMES = {"01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
               "05": "May", "06": "Jun", "07": "Jul", "08": "Aug",
               "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"}


def money(n):
    return f"PKR {n:,.0f}"


def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = NAVY_FILL
        cell.font = HEAD_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border = BOX


def section_head(ws, row, text, ncols=6):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = Font(color="FFFFFF", bold=True, size=11)
    cell.fill = NAVY_FILL
    cell.alignment = Alignment(horizontal="left", vertical="center")


def main():
    for needed in (DB, ROOT / "outputs" / "model_summary.json",
                   ROOT / "outputs" / "business_questions_answers.csv",
                   ROOT / "outputs" / "er_diagram.png",
                   ROOT / "outputs" / "scd2_timeline.png"):
        if not needed.exists():
            print(f"FAIL: {needed.name} is missing — run load_data, "
                  f"run_queries, build_diagram and build_charts first")
            return 1
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    monthly = [dict(r) for r in conn.execute(
        "SELECT * FROM result_monthly_revenue ORDER BY month")]
    catmix = [dict(r) for r in conn.execute(
        "SELECT * FROM result_category_mix")]
    cat_totals = {}
    for row in catmix:
        cat_totals[row["category"]] = cat_totals.get(row["category"], 0) \
            + row["revenue_pkr"]
    cat_units = {}
    for row in catmix:
        cat_units[row["category"]] = cat_units.get(row["category"], 0) \
            + row["units_sold"]
    cat_lines = {}
    for row in catmix:
        cat_lines[row["category"]] = cat_lines.get(row["category"], 0) \
            + row["sale_lines"]
    products = [dict(r) for r in conn.execute(
        "SELECT p.*, COALESCE(COUNT(f.sale_id), 0) AS sale_lines, "
        "COALESCE(SUM(f.line_amount_pkr), 0) AS revenue_pkr "
        "FROM dim_product p LEFT JOIN fact_sales f "
        "ON f.product_key = p.product_key "
        "GROUP BY p.product_key ORDER BY p.product_name, p.version_no")]
    customers = [dict(r) for r in conn.execute(
        "SELECT * FROM dim_customer ORDER BY customer_key")]
    fact_sample = [dict(r) for r in conn.execute(
        "SELECT f.sale_id, d.full_date, p.product_name, p.category, "
        "s.store_name, c.channel, f.qty, f.unit_price_pkr, "
        "f.line_amount_pkr FROM fact_sales f "
        "JOIN dim_date d ON d.date_key = f.date_key "
        "JOIN dim_product p ON p.product_key = f.product_key "
        "JOIN dim_store s ON s.store_key = f.store_key "
        "JOIN dim_channel c ON c.channel_key = f.channel_key "
        "ORDER BY f.sale_id LIMIT 100")]
    conn.close()
    s = json.loads((ROOT / "outputs" / "model_summary.json").read_text())
    answers = {}
    with open(ROOT / "outputs" / "business_questions_answers.csv",
              newline="") as f:
        for row in csv.DictReader(f):
            answers[row["question_id"]] = row

    m_last = 1 + len(monthly)
    m_total = m_last + 1
    c_last = 1 + len(cat_totals)
    c_total = c_last + 1
    f_last = 1 + len(fact_sample)
    p_last = 1 + len(products)
    p_total = p_last + 1
    cu_last = 1 + len(customers)
    cu_total = cu_last + 1
    counts0 = s["counts"]
    wb = Workbook()

    # ================= Monthly Revenue =================
    ws = wb.active
    ws.title = "Monthly Revenue"
    headers = ["Month", "Sale lines", "Orders", "Customers",
               "Revenue (PKR)", "Units sold",
               "Change vs prev month", "Share of total"]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    for i, m in enumerate(monthly):
        r = i + 2
        ws.cell(row=r, column=1,
               value=f"{MONTH_NAMES[m['month'][5:]]} {m['month'][:4]}")
        ws.cell(row=r, column=2, value=m["sale_lines"])
        ws.cell(row=r, column=3, value=m["orders"])
        ws.cell(row=r, column=4, value=m["customers"])
        ws.cell(row=r, column=5, value=m["revenue_pkr"])
        ws.cell(row=r, column=6, value=m["units_sold"])
        if i == 0:
            ws.cell(row=r, column=7, value="— first month")
        else:
            ws.cell(row=r, column=7, value=f"=E{r}/E{r - 1}-1")
        ws.cell(row=r, column=7).number_format = PCT_FMT
        ws.cell(row=r, column=8, value=f"=IF(E${m_total}=0,\"\",E{r}/E${m_total})")
        ws.cell(row=r, column=8).number_format = PCT_FMT
        for c in (2, 3, 4, 6):
            ws.cell(row=r, column=c).number_format = '#,##0'
        ws.cell(row=r, column=5).number_format = PKR_FMT
        for c in range(1, len(headers) + 1):
            ws.cell(row=r, column=c).border = BOX
            ws.cell(row=r, column=c).font = BODY_FONT
    r = m_total
    ws.cell(row=r, column=1, value="TOTAL").font = Font(bold=True, size=11)
    for c, f in ((2, f"=SUM(B2:B{m_last})"), (3, f"=SUM(C2:C{m_last})"),
                 (5, f"=SUM(E2:E{m_last})"), (6, f"=SUM(F2:F{m_last})"),
                 (8, f"=SUM(H2:H{m_last})")):
        ws.cell(row=r, column=c, value=f).font = Font(bold=True, size=11)
        ws.cell(row=r, column=c).number_format = \
            '#,##0' if c in (2, 3, 6) else (PKR_FMT if c == 5 else PCT_FMT)
    ws.cell(row=r, column=4,
           value="— customers repeat across months, do not sum").font = SMALL_FONT
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BOX
        ws.cell(row=r, column=c).fill = LIGHT_FILL
    for i, w in enumerate([14, 12, 10, 11, 18, 12, 20, 14], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1

    # ================= Category Mix =================
    wc = wb.create_sheet("Category Mix")
    cheaders = ["Category", "Sale lines", "Units sold",
                "Revenue (PKR)", "Share of revenue"]
    wc.append(cheaders)
    style_header(wc, 1, len(cheaders))
    cats_sorted = sorted(cat_totals, key=lambda c: cat_totals[c], reverse=True)
    for i, cat in enumerate(cats_sorted):
        r = i + 2
        wc.cell(row=r, column=1, value=cat)
        wc.cell(row=r, column=2, value=cat_lines[cat])
        wc.cell(row=r, column=3, value=cat_units[cat])
        wc.cell(row=r, column=4, value=cat_totals[cat])
        wc.cell(row=r, column=5, value=f"=IF(D${c_total}=0,\"\",D{r}/D${c_total})")
        wc.cell(row=r, column=5).number_format = PCT_FMT
        for c in (2, 3):
            wc.cell(row=r, column=c).number_format = '#,##0'
        wc.cell(row=r, column=4).number_format = PKR_FMT
        for c in range(1, len(cheaders) + 1):
            wc.cell(row=r, column=c).border = BOX
            wc.cell(row=r, column=c).font = BODY_FONT
    r = c_total
    wc.cell(row=r, column=1, value="TOTAL").font = Font(bold=True, size=11)
    for c, f in ((2, f"=SUM(B2:B{c_last})"), (3, f"=SUM(C2:C{c_last})"),
                 (4, f"=SUM(D2:D{c_last})"), (5, f"=SUM(E2:E{c_last})")):
        wc.cell(row=r, column=c, value=f).font = Font(bold=True, size=11)
        wc.cell(row=r, column=c).number_format = \
            '#,##0' if c in (2, 3) else (PKR_FMT if c == 4 else PCT_FMT)
    for c in range(1, len(cheaders) + 1):
        wc.cell(row=r, column=c).border = BOX
        wc.cell(row=r, column=c).fill = LIGHT_FILL
    for i, w in enumerate([18, 12, 12, 18, 18], start=1):
        wc.column_dimensions[get_column_letter(i)].width = w
    wc.freeze_panes = "A2"
    wc.sheet_properties.pageSetUpPr.fitToPage = True
    wc.page_setup.orientation = "landscape"
    wc.page_setup.fitToWidth = 1
    wc.page_setup.fitToHeight = 1

    # ================= Business Questions =================
    wq = wb.create_sheet("Business Questions")
    wq.column_dimensions["A"].width = 10
    wq.column_dimensions["B"].width = 62
    wq.column_dimensions["C"].width = 26
    wq.column_dimensions["D"].width = 72
    for c, h in enumerate(["Question", "Business question", "Query file",
                           "Answer (computed from the model)"], start=1):
        cell = wq.cell(row=1, column=c, value=h)
        cell.fill = NAVY_FILL
        cell.font = HEAD_FONT
        cell.border = BOX
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
    for i in range(1, 11):
        qid = f"Q{i}"
        a = answers[qid]
        r = i + 1
        wq.cell(row=r, column=1, value=qid)
        wq.cell(row=r, column=2, value=a["business_question"])
        wq.cell(row=r, column=3, value=a["query_file"])
        wq.cell(row=r, column=4, value=a["answer"])
        for c in range(1, 5):
            cell = wq.cell(row=r, column=c)
            cell.border = BOX
            cell.font = BODY_FONT
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        wq.row_dimensions[r].height = 45
    wq.freeze_panes = "A2"
    wq.sheet_properties.pageSetUpPr.fitToPage = True
    wq.page_setup.orientation = "landscape"
    wq.page_setup.fitToWidth = 1
    wq.page_setup.fitToHeight = 1

    # ================= Fact Sample =================
    wf = wb.create_sheet("Fact Sample")
    fheaders = ["Sale ID", "Sale date", "Product", "Category", "Store",
                "Channel", "Qty", "Unit price (PKR)", "Line amount (PKR)"]
    wf.append(fheaders)
    style_header(wf, 1, len(fheaders))
    for i, frow in enumerate(fact_sample):
        r = i + 2
        wf.cell(row=r, column=1, value=frow["sale_id"])
        wf.cell(row=r, column=2, value=frow["full_date"])
        wf.cell(row=r, column=3, value=frow["product_name"])
        wf.cell(row=r, column=4, value=frow["category"])
        wf.cell(row=r, column=5, value=frow["store_name"])
        wf.cell(row=r, column=6, value=frow["channel"])
        wf.cell(row=r, column=7, value=frow["qty"])
        wf.cell(row=r, column=8, value=frow["unit_price_pkr"])
        wf.cell(row=r, column=9, value=f"=G{r}*H{r}")
        for c in (7,):
            wf.cell(row=r, column=c).number_format = '#,##0'
        for c in (8, 9):
            wf.cell(row=r, column=c).number_format = PKR_FMT
        for c in range(1, len(fheaders) + 1):
            wf.cell(row=r, column=c).border = BOX
            wf.cell(row=r, column=c).font = BODY_FONT
    r = 102
    wf.cell(row=r, column=1, value=f"TOTAL (first {len(fact_sample)} lines)").font = Font(bold=True, size=11)
    wf.cell(row=r, column=7, value=f"=SUM(G2:G{f_last})").font = Font(bold=True, size=11)
    wf.cell(row=r, column=7).number_format = '#,##0'
    wf.cell(row=r, column=9, value=f"=SUM(I2:I{f_last})").font = Font(bold=True, size=11)
    wf.cell(row=r, column=9).number_format = PKR_FMT
    for c in range(1, len(fheaders) + 1):
        wf.cell(row=r, column=c).border = BOX
        wf.cell(row=r, column=c).fill = LIGHT_FILL
    for i, w in enumerate([11, 12, 26, 16, 30, 11, 7, 17, 18], start=1):
        wf.column_dimensions[get_column_letter(i)].width = w
    wf.freeze_panes = "A2"
    wf.sheet_properties.pageSetUpPr.fitToPage = True
    wf.page_setup.orientation = "landscape"
    wf.page_setup.fitToWidth = 1
    wf.page_setup.fitToHeight = 1

    # ================= Dim Product =================
    wp = wb.create_sheet("Dim Product")
    pheaders = ["Product key", "Product ID", "Product", "Category",
                "Price (PKR)", "Valid from", "Valid to", "Is current",
                "Version", "Sale lines", "Revenue (PKR)"]
    wp.append(pheaders)
    style_header(wp, 1, len(pheaders))
    for i, p in enumerate(products):
        r = i + 2
        wp.cell(row=r, column=1, value=p["product_key"])
        wp.cell(row=r, column=2, value=p["product_id"])
        wp.cell(row=r, column=3, value=p["product_name"])
        wp.cell(row=r, column=4, value=p["category"])
        wp.cell(row=r, column=5, value=p["unit_price_pkr"])
        wp.cell(row=r, column=6, value=p["valid_from"])
        wp.cell(row=r, column=7, value=p["valid_to"])
        wp.cell(row=r, column=8, value=p["is_current"])
        wp.cell(row=r, column=9, value=p["version_no"])
        wp.cell(row=r, column=10, value=p["sale_lines"])
        wp.cell(row=r, column=11, value=p["revenue_pkr"])
        for c in (1, 8, 9, 10):
            wp.cell(row=r, column=c).number_format = '#,##0'
        for c in (5, 11):
            wp.cell(row=r, column=c).number_format = PKR_FMT
        for c in range(1, len(pheaders) + 1):
            wp.cell(row=r, column=c).border = BOX
            wp.cell(row=r, column=c).font = BODY_FONT
    r = p_total
    wp.cell(row=r, column=1, value=f"TOTAL ({len(products)} versions)").font = Font(bold=True, size=11)
    wp.cell(row=r, column=8, value=f"=COUNTIF(H2:H{p_last},1)").font = Font(bold=True, size=11)
    wp.cell(row=r, column=10, value=f"=SUM(J2:J{p_last})").font = Font(bold=True, size=11)
    wp.cell(row=r, column=10).number_format = '#,##0'
    wp.cell(row=r, column=11, value=f"=SUM(K2:K{p_last})").font = Font(bold=True, size=11)
    wp.cell(row=r, column=11).number_format = PKR_FMT
    wp.cell(row=r, column=3,
           value=f"H{p_total} = current versions (must be {counts0['dim_products_distinct']}, one per product)").font = SMALL_FONT
    for c in range(1, len(pheaders) + 1):
        wp.cell(row=r, column=c).border = BOX
        wp.cell(row=r, column=c).fill = LIGHT_FILL
    for i, w in enumerate([12, 11, 26, 16, 12, 12, 12, 10, 9, 11, 16], start=1):
        wp.column_dimensions[get_column_letter(i)].width = w
    wp.freeze_panes = "A2"
    wp.sheet_properties.pageSetUpPr.fitToPage = True
    wp.page_setup.orientation = "landscape"
    wp.page_setup.fitToWidth = 1
    wp.page_setup.fitToHeight = 1

    # ================= Dim Customer =================
    wcu = wb.create_sheet("Dim Customer")
    cuheaders = ["Customer key", "Customer ID", "Customer name", "Segment",
                 "City", "Signup date", "Segment changed in 2025"]
    wcu.append(cuheaders)
    style_header(wcu, 1, len(cuheaders))
    for i, c in enumerate(customers):
        r = i + 2
        wcu.cell(row=r, column=1, value=c["customer_key"])
        wcu.cell(row=r, column=2, value=c["customer_id"])
        wcu.cell(row=r, column=3, value=c["customer_name"])
        wcu.cell(row=r, column=4, value=c["segment"])
        wcu.cell(row=r, column=5, value=c["city"])
        wcu.cell(row=r, column=6, value=c["signup_date"])
        wcu.cell(row=r, column=7, value=c["segment_changed_2025"])
        for c in range(1, len(cuheaders) + 1):
            wcu.cell(row=r, column=c).border = BOX
            wcu.cell(row=r, column=c).font = BODY_FONT
    r = cu_total
    wcu.cell(row=r, column=1, value="TOTAL").font = Font(bold=True, size=11)
    wcu.cell(row=r, column=2, value=f"=COUNTA(B2:B{cu_last})").font = Font(bold=True, size=11)
    wcu.cell(row=r, column=7, value=f"=SUM(G2:G{cu_last})").font = Font(bold=True, size=11)
    wcu.cell(row=r, column=3,
            value=f"G{cu_total} = customers whose segment changed "
                  "(Type 1: old segment not kept)").font = SMALL_FONT
    for c in range(1, len(cuheaders) + 1):
        wcu.cell(row=r, column=c).border = BOX
        wcu.cell(row=r, column=c).fill = LIGHT_FILL
    for i, w in enumerate([13, 12, 24, 11, 14, 13, 22], start=1):
        wcu.column_dimensions[get_column_letter(i)].width = w
    wcu.freeze_panes = "A2"
    wcu.sheet_properties.pageSetUpPr.fitToPage = True
    wcu.page_setup.orientation = "landscape"
    wcu.page_setup.fitToWidth = 1
    wcu.page_setup.fitToHeight = 1

    # ================= Data Dictionary =================
    wdd = wb.create_sheet("Data Dictionary")
    wdd.column_dimensions["A"].width = 26
    wdd.column_dimensions["B"].width = 24
    wdd.column_dimensions["C"].width = 78
    wdd.merge_cells("A1:C1")
    wdd["A1"] = "Data dictionary — Khyber Mart SAMPLE model"
    wdd["A1"].font = TITLE_FONT
    rows = [
        ("TABLE", "COLUMN", "MEANING / RULE"),
        ("fact_sales", "sale_id",
         f"Sale-line key ({counts0['sale_lines']:,} lines, {s['period']}). The grain: "
         "one row = one sale line."),
        ("fact_sales", "date_key / product_key / customer_key / "
         "store_key / channel_key",
         "Surrogate keys into the five dimensions. Never join on a name."),
        ("fact_sales", "qty / unit_price_pkr",
         "Quantity and the price in effect on the sale date (SCD2 version)."),
        ("fact_sales", "line_amount_pkr",
         "qty x unit_price — always. The workbook checks it with a formula."),
        ("dim_date", "date_key (YYYYMMDD)",
         f"Conformed calendar, {counts0['dim_date_rows']:,} rows. month, quarter, "
         "day_of_week, is_weekend."),
        ("dim_product", "product_key (surrogate)",
         f"One row per product VERSION. {counts0['dim_products_distinct']} products, {counts0['dim_products']} rows — {counts0['scd2_products_changed']} products "
         "have 2 versions."),
        ("dim_product", "valid_from / valid_to / is_current",
         "SCD Type 2: a price change closes the old row and opens a new "
         "one. Exactly one current row per product."),
        ("dim_product", "unit_price_pkr",
         "The price in that version. Old sales keep the old price."),
        ("dim_customer", "customer_key (surrogate)",
         f"One row per customer ({counts0['dim_customers']}). Segment is SCD Type 1: overwritten, "
         "no history kept."),
        ("dim_customer", "segment_changed_2025",
         f"1 for the {counts0['scd1_segment_changes_2025']} customers whose segment changed — the old "
         "segment is gone by design."),
        ("dim_store", "store_key / store_name / area",
         f"{counts0['dim_stores']} shops (see dim_store in the database)."),
        ("dim_channel", "channel_key / channel",
         " / ".join(sorted({r['channel'] for r in s['channel_store']})) + "."),
        ("KPI — total revenue", "Model Summary C7",
         f"SUM of monthly revenue ({money(s['revenue']['total_revenue_pkr'])} in the SAMPLE)."),
        ("KPI — best / worst month", "Model Summary C11 / C12",
         "MAXIFS / MINIFS over monthly revenue, written with the _xlfn. "
         "prefix so LibreOffice recalculates them."),
        ("KPI — average month", "Model Summary C13",
         "AGGREGATE(1, 6, …) — average ignoring errors — also _xlfn.-prefixed."),
        ("KPI — top category", "Model Summary C14",
         "MAX over the Category Mix revenue column."),
        ("KPI — returning share", "Model Summary C17",
         f"Returning-customer revenue ÷ total revenue ({s['revenue']['returning_customer_share_pct']:.1f}% in the SAMPLE)."),
        ("DATABASE", "data/processed/khyber.db",
         "SQLite star schema (fact_sales + 5 dimensions + 5 result tables). "
         "Rebuilds from the scripts; never uploaded."),
    ]
    r = 3
    for a, b, c in rows:
        wdd.cell(row=r, column=1, value=a)
        wdd.cell(row=r, column=2, value=b)
        wdd.cell(row=r, column=3, value=c)
        for col in range(1, 4):
            cell = wdd.cell(row=r, column=col)
            cell.border = BOX
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if r == 3:
                cell.fill = NAVY_FILL
                cell.font = HEAD_FONT
            else:
                cell.font = BODY_FONT
        wdd.row_dimensions[r].height = 30 if r > 3 else 18
        r += 1

    # ================= Model Summary (cover) =================
    cov = wb.create_sheet("Model Summary", 0)
    cov.sheet_properties.pageSetUpPr.fitToPage = True
    cov.page_setup.orientation = "portrait"
    cov.page_setup.paperSize = cov.PAPERSIZE_A4
    cov.page_setup.fitToWidth = 1
    cov.page_setup.fitToHeight = 0
    for col, w in zip("ABCDEF", (36, 20, 20, 15, 15, 16)):
        cov.column_dimensions[col].width = w

    cov.merge_cells("A1:F1")
    cov["A1"] = "Khyber Mart — Data Modelling Pack"
    cov["A1"].font = TITLE_FONT
    cov.merge_cells("A2:F2")
    cov["A2"] = (f"{s['period']}  ·  From business questions to a "
                 "star schema  ·  SAMPLE data — fictional general store, "
                 "Peshawar")
    cov["A2"].font = SUB_FONT
    cov.merge_cells("A3:F3")
    cov["A3"] = ("Most numbers below are live formulas on the Monthly "
                 "Revenue, Category Mix, Fact Sample and Dim Product sheets"
                 f" — customers who bought ({counts0['customers_who_bought']}), "
                 f"orders and the returning share "
                 f"({s['revenue']['returning_customer_share_pct']:.1f}%) are "
                 f"values from the model, because no sheet holds them "
                 f"as a total")
    cov["A3"].font = SMALL_FONT

    section_head(cov, 4, "THE MODEL AT A GLANCE")
    cov.merge_cells("A5:F5")
    cov["A5"] = ("GRAIN: one row of fact_sales = one sale line (one order, "
                 "one product, one day, one store, one channel). Five "
                 "dimensions: date, product (SCD Type 2), customer "
                 "(SCD Type 1), store, channel.")
    cov["A5"].font = BODY_FONT
    cov["A5"].alignment = Alignment(wrap_text=True, vertical="top")
    cov.row_dimensions[5].height = 30

    cov.merge_cells("A6:B6")
    cov["A6"] = "KPI"
    cov.merge_cells("C6:D6")
    cov["C6"] = "Value"
    cov.merge_cells("E6:F6")
    cov["E6"] = "Note"
    for col in ("A6", "C6", "E6"):
        cov[col].fill = NAVY_FILL
        cov[col].font = HEAD_FONT
        cov[col].alignment = Alignment(horizontal="center", vertical="center")
        cov[col].border = BOX

    rev = s["revenue"]
    counts = s["counts"]
    cards = [
        ("Total revenue (PKR)", f"='Monthly Revenue'!E{m_total}", "PKR",
         f"{counts['sale_lines']:,} sale lines, {s['period']}"),
        ("Sale lines", f"='Monthly Revenue'!B{m_total}", "num",
         f"{counts['orders']:,} orders"),
        ("Orders", None, "num",
         f"{counts['customers_who_bought']} customers bought"),
        ("Customers who bought", None, "num",
         f"{counts['customers_who_bought']} of the "
         f"{counts['dim_customers']} in dim_customer bought"),
        ("Best month revenue (MAXIFS)",
         f"=_xlfn.MAXIFS('Monthly Revenue'!E2:E{m_last},'Monthly Revenue'!E2:E{m_last},\">0\")",
         "PKR",
         f"=\"Best month: \"&INDEX('Monthly Revenue'!A2:A{m_last},MATCH(_xlfn.MAXIFS("
         f"'Monthly Revenue'!E2:E{m_last},'Monthly Revenue'!E2:E{m_last},\">0\"),"
         f"'Monthly Revenue'!E2:E{m_last},0))"),
        ("Worst month revenue (MINIFS)",
         f"=_xlfn.MINIFS('Monthly Revenue'!E2:E{m_last},'Monthly Revenue'!E2:E{m_last},\">0\")",
         "PKR",
         f"=\"Worst month: \"&INDEX('Monthly Revenue'!A2:A{m_last},MATCH(_xlfn.MINIFS("
         f"'Monthly Revenue'!E2:E{m_last},'Monthly Revenue'!E2:E{m_last},\">0\"),"
         f"'Monthly Revenue'!E2:E{m_last},0))"),
        ("Average monthly revenue (AGGREGATE)",
         f"=_xlfn.AGGREGATE(1,6,'Monthly Revenue'!E2:E{m_last})", "PKR",
         f"average of the {len(monthly)} monthly revenues, errors ignored"),
        ("Top category revenue (MAX)",
         f"=MAX('Category Mix'!D2:D{c_last})", "PKR",
         f"{rev['top_category']} — "
         f"{rev['top_category_share_pct']:.2f}% of revenue"),
        ("Top category share",
         f"=MAX('Category Mix'!E2:E{c_last})", "pct",
         "largest share on the Category Mix sheet"),
        ("SCD Type 2 price changes",
         f"=COUNTIF('Dim Product'!I2:I{p_last},2)", "num",
         ", ".join(ch["product_name"] for ch in s["price_changes"])
         + " — see Dim Product"),
        ("Returning-customer share", None, "pct",
         "returning revenue ÷ total revenue"),
        ("Units sold", f"='Monthly Revenue'!F{m_total}", "num",
         f"across {counts['sale_lines']:,} sale lines"),
    ]
    for i, (label, formula, kind, note) in enumerate(cards):
        r = 7 + i
        cov.merge_cells(f"A{r}:B{r}")
        cov.cell(row=r, column=1, value=label).font = BODY_FONT
        cov.cell(row=r, column=1).border = BOX
        cov.merge_cells(f"C{r}:D{r}")
        v = cov.cell(row=r, column=3)
        v.border = BOX
        v.font = Font(bold=True, size=11)
        if formula is None:
            if label == "Customers who bought":
                v.value = counts["customers_who_bought"]
            elif label == "Orders":
                v.value = counts["orders"]
            elif label == "SCD Type 2 price changes":
                v.value = counts["scd2_products_changed"]
            elif label == "Returning-customer share":
                v.value = rev["returning_customer_share_pct"] / 100
        else:
            v.value = formula
        if kind == "PKR":
            v.number_format = PKR_FMT
        elif kind == "pct":
            v.number_format = PCT_FMT
        cov.merge_cells(f"E{r}:F{r}")
        n = cov.cell(row=r, column=5)
        n.border = BOX
        n.font = BODY_FONT
        n.value = note

    sr = 20
    section_head(cov, sr, f"THE SCD STORY — {counts['scd2_products_changed']} PRICE CHANGES")
    sr += 1
    for ch in s["price_changes"]:
        old_rev = next(x["revenue_pkr"] for x in s["price_history"]
                       if x["product_id"] == ch["product_id"]
                       and x["version_no"] == 1)
        new_rev = next(x["revenue_pkr"] for x in s["price_history"]
                       if x["product_id"] == ch["product_id"]
                       and x["version_no"] == 2)
        cov.merge_cells(f"A{sr}:F{sr}")
        cell = cov.cell(row=sr, column=1,
                       value=f"{ch['product_name']}: "
                             f"{money(ch['old_price_pkr'])} → "
                             f"{money(ch['new_price_pkr'])} from "
                             f"{ch['effective_from']} — old price earned "
                             f"{money(old_rev)}, new price earned "
                             f"{money(new_rev)}")
        cell.font = BODY_FONT
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cov.row_dimensions[sr].height = 30
        sr += 1
    sr += 1
    section_head(cov, sr, "THE 10 BUSINESS QUESTIONS — ANSWERED")
    sr += 1
    for i in range(1, 11):
        a = answers[f"Q{i}"]
        cov.merge_cells(f"A{sr}:F{sr}")
        cell = cov.cell(row=sr, column=1,
                       value=f"Q{i}. {a['business_question']} — "
                             f"{a['answer'][:160]}")
        cell.font = BODY_FONT
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cov.row_dimensions[sr].height = 30
        sr += 1
    sr += 1
    section_head(cov, sr, "THE MODEL IN TWO PICTURES")
    chart_row = sr + 1
    img1 = XLImage(str(ROOT / "outputs" / "er_diagram.png"))
    img1.width, img1.height = 760, 463
    cov.add_image(img1, f"A{chart_row}")
    img2 = XLImage(str(ROOT / "outputs" / "scd2_timeline.png"))
    img2.width, img2.height = 760, 334
    cov.add_image(img2, f"A{chart_row + 24}")
    foot_row = chart_row + 43
    cov.merge_cells(f"A{foot_row}:F{foot_row}")
    cov.cell(row=foot_row, column=1, value=(
        f"SAMPLE — Khyber Mart is fictional; the {counts['sale_lines']:,} sale lines are "
        "generated with seed 36. What is real is the method: business "
        "question → grain → facts and dimensions → SCD choice → the five "
        "SQL queries in sql/ answer the 10 questions. Best/worst month "
        "use MAXIFS/MINIFS and the average month uses AGGREGATE, written "
        "with the _xlfn. prefix so LibreOffice recalculates them. Total "
        f"revenue {money(rev['total_revenue_pkr'])} · top category "
        f"{rev['top_category']} {money(rev['top_category_revenue_pkr'])} · "
        f"best month {rev['best_month']} "
        f"{money(rev['best_month_revenue_pkr'])}."
    )).font = SMALL_FONT
    cov.cell(row=foot_row, column=1).alignment = Alignment(
        wrap_text=True, vertical="top")
    cov.row_dimensions[foot_row].height = 60

    wb.save(OUT)
    print(f"wrote {OUT.name} — sheets: {wb.sheetnames}")


if __name__ == "__main__":
    main()
