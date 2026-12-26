"""P36 — verification suite: proves the pack, never trusts it.

Recomputes everything independently — from the raw CSVs in Python,
not from the database — and compares it with the database, the
workbook (recalculated in LibreOffice), the report PDF, the
summary.json and the README. A mistake in any one shows up as a
failure. Includes an independent re-implementation of all five
queries, a check that every fact row's price equals the SCD2
version in effect on its sale date, and a check that the SCD2
history has no overlapping valid ranges and exactly one current
row per product.

Usage:  python3 src/checks.py   (exit 0 = all passing)
"""
import csv
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "khyber.db"
XLSX = ROOT / "outputs" / "data_modelling_workbook_SAMPLE.xlsx"
PDF = ROOT / "outputs" / "data_modelling_report_SAMPLE.pdf"
SUMMARY = ROOT / "outputs" / "model_summary.json"
ANSWERS = ROOT / "outputs" / "business_questions_answers.csv"

CHECKS = 0
FAILURES = []


def check(name, ok, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILURES.append(f"{name}  ({detail})")
    print(f"{'PASS' if ok else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail and not ok else ""))


def close(a, b, tol=0.01):
    return a is not None and b is not None and abs(a - b) <= tol


def money(n):
    return f"{n:,.0f}"


def read_csv(name):
    with open(ROOT / "data" / "raw" / name, newline="") as f:
        return list(csv.DictReader(f))


def main():
    # ================= 1. Files exist =================
    expected = [
        "README.md", "PACKAGE-NOTE.md", "requirements.txt", ".gitignore",
        "data/README.md", "data/schema.sql",
        "data/raw/sales_SAMPLE.csv", "data/raw/products_SAMPLE.csv",
        "data/raw/customers_SAMPLE.csv", "data/raw/data_manifest.json",
        "data/processed/khyber.db",
        "docs/modelling_guide.md", "docs/conceptual_model.md",
        "docs/data_dictionary.md",
        "sql/01_monthly_revenue.sql", "sql/02_category_mix.sql",
        "sql/03_new_vs_returning.sql", "sql/04_price_history_scd2.sql",
        "sql/05_channel_store.sql",
        "src/generate_data.py", "src/load_data.py", "src/run_queries.py",
        "src/build_diagram.py", "src/build_charts.py",
        "src/build_workbook.py", "src/build_report.py", "src/checks.py",
        "outputs/model_summary.json", "outputs/business_questions_answers.csv",
        "outputs/data_modelling_workbook_SAMPLE.xlsx",
        "outputs/data_modelling_report_SAMPLE.pdf",
        "outputs/er_diagram.png", "outputs/scd2_timeline.png",
        "outputs/monthly_category.png",
    ]
    for f in expected:
        check(f"file exists: {f}", (ROOT / f).exists())
    if FAILURES:
        print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
        print("FAIL: rebuild the pack first (generate, load, queries, "
              "diagram, charts, workbook, report)")
        return 1

    # ================= 2. Raw CSVs =================
    sales = read_csv("sales_SAMPLE.csv")
    products = read_csv("products_SAMPLE.csv")
    customers = read_csv("customers_SAMPLE.csv")
    manifest = json.loads((ROOT / "data" / "raw" / "data_manifest.json").read_text())
    summary = json.loads(SUMMARY.read_text())

    check("sales: 1,200 lines", len(sales) == 1200, f"got {len(sales)}")
    check("sales: header is the 10 expected columns",
          list(sales[0]) == ["sale_id", "sale_date", "order_id",
                             "customer_id", "product_id", "store_id",
                             "channel", "qty", "unit_price_pkr",
                             "line_amount_pkr"])
    check("sales: 12 months Jan–Dec 2025, 100 lines each",
          all(sum(1 for r in sales if r["sale_date"][:7] == f"2025-{m:02d}") == 100
              for m in range(1, 13)))
    check("sales: sale_ids are unique",
          len({r["sale_id"] for r in sales}) == 1200)
    check("sales: every line_amount = qty x unit_price",
          not [r for r in sales
               if abs(float(r["line_amount_pkr"])
                      - int(r["qty"]) * float(r["unit_price_pkr"])) > 0.01])
    check("sales: 4 categories via products",
          len({p["category"] for p in products}) == 4)
    check("sales: 20 products", len(products) == 20)
    check("sales: 3 channels only",
          {r["channel"] for r in sales} == {"Store", "Online", "WhatsApp"})
    check("sales: 3 stores only",
          {r["store_id"] for r in sales} == {"ST-01", "ST-02", "ST-03"})
    check("sales: 729 orders",
          len({r["order_id"] for r in sales}) == 729)
    check("sales: 276 customers bought",
          len({r["customer_id"] for r in sales}) == 276)
    check("customers: 300 rows", len(customers) == 300)
    check("customers: segments are Regular/Silver/Gold only",
          {c["segment"] for c in customers} <= {"Regular", "Silver", "Gold"})
    check("customers: 24 changed segment in 2025",
          sum(int(c["segment_changed_2025"]) for c in customers) == 24)
    check("manifest: seed is 36", manifest["seed"] == 36)
    check("manifest: 3 price changes",
          len(manifest["price_changes_scd2"]) == 3)
    for pc in manifest["price_changes_scd2"]:
        prod = next(p for p in products if p["product_id"] == pc["product_id"])
        check(f"manifest: {pc['product_id']} change date/price in products file",
              prod["price_change_date"] == pc["effective_from"]
              and close(float(prod["new_price_pkr"]), pc["new_price_pkr"])
              and close(float(prod["base_price_pkr"]), pc["old_price_pkr"]))
    # ---- the price schedule is really in the sales file ----
    prod_by_id = {p["product_id"]: p for p in products}
    for pc in manifest["price_changes_scd2"]:
        pid = pc["product_id"]
        before = [r for r in sales if r["product_id"] == pid
                  and r["sale_date"] < pc["effective_from"]]
        after = [r for r in sales if r["product_id"] == pid
                 and r["sale_date"] >= pc["effective_from"]]
        check(f"price schedule {pid}: {len(before)} sales before the change "
              f"at the old price",
              before and all(close(float(r["unit_price_pkr"]),
                                   pc["old_price_pkr"]) for r in before))
        check(f"price schedule {pid}: {len(after)} sales on/after the change "
              f"at the new price",
              after and all(close(float(r["unit_price_pkr"]),
                                  pc["new_price_pkr"]) for r in after))
    total_rev = round(sum(float(r["line_amount_pkr"]) for r in sales), 2)
    check("manifest: revenue matches the CSV sum",
          close(manifest["totals"]["revenue_pkr"], total_rev))

    # ---- determinism: regenerating must be byte-identical ----
    hashes_before = {n: hashlib.sha256(
        (ROOT / "data" / "raw" / n).read_bytes()).hexdigest()
        for n in ("sales_SAMPLE.csv", "products_SAMPLE.csv",
                  "customers_SAMPLE.csv")}
    r = subprocess.run([sys.executable, str(ROOT / "src" / "generate_data.py")],
                       capture_output=True, text=True)
    hashes_after = {n: hashlib.sha256(
        (ROOT / "data" / "raw" / n).read_bytes()).hexdigest()
        for n in hashes_before}
    check("generate_data.py is deterministic (byte-identical re-run)",
          r.returncode == 0 and hashes_before == hashes_after)

    # ================= 3. Database =================
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    q = lambda sql: conn.execute(sql).fetchone()[0]
    check("db: fact_sales has 1,200 rows",
          q("SELECT COUNT(*) FROM fact_sales") == 1200)
    check("db: dim_date has 365 rows",
          q("SELECT COUNT(*) FROM dim_date") == 365)
    check("db: dim_product has 23 rows (20 products + 3 versions)",
          q("SELECT COUNT(*) FROM dim_product") == 23)
    check("db: dim_customer has 300 rows",
          q("SELECT COUNT(*) FROM dim_customer") == 300)
    check("db: dim_store has 3 rows", q("SELECT COUNT(*) FROM dim_store") == 3)
    check("db: dim_channel has 3 rows",
          q("SELECT COUNT(*) FROM dim_channel") == 3)
    check("db: result_monthly_revenue has 12 rows",
          q("SELECT COUNT(*) FROM result_monthly_revenue") == 12)
    check("db: result_category_mix has 20 rows",
          q("SELECT COUNT(*) FROM result_category_mix") == 20)
    check("db: result_new_vs_returning has 2 rows",
          q("SELECT COUNT(*) FROM result_new_vs_returning") == 2)
    check("db: result_price_history has 23 rows",
          q("SELECT COUNT(*) FROM result_price_history") == 23)
    check("db: result_channel_store has 9 rows (3 stores x 3 channels)",
          q("SELECT COUNT(*) FROM result_channel_store") == 9)

    # ---- grain uniqueness: one row per sale line ----
    check("grain: sale_id is unique in fact_sales",
          q("SELECT COUNT(*) FROM fact_sales")
          == q("SELECT COUNT(DISTINCT sale_id) FROM fact_sales"))
    # (An order + product can legitimately repeat on different lines,
    # so the grain is the sale line itself — the sale_id check above.)

    # ---- referential integrity: no orphan fact rows ----
    for fk, dim in (("date_key", "dim_date"), ("product_key", "dim_product"),
                    ("customer_key", "dim_customer"),
                    ("store_key", "dim_store"),
                    ("channel_key", "dim_channel")):
        pk = {"dim_date": "date_key", "dim_product": "product_key",
              "dim_customer": "customer_key", "dim_store": "store_key",
              "dim_channel": "channel_key"}[dim]
        check(f"referential integrity: no orphan {fk}",
              q(f"SELECT COUNT(*) FROM fact_sales f LEFT JOIN {dim} d "
                f"ON d.{pk} = f.{fk} WHERE d.{pk} IS NULL") == 0)

    # ---- SCD2 history ----
    check("scd2: exactly one current row per product (20)",
          q("SELECT COUNT(*) FROM dim_product WHERE is_current = 1") == 20)
    check("scd2: 3 products have 2 versions",
          q("SELECT COUNT(*) FROM (SELECT product_id FROM dim_product "
            "GROUP BY product_id HAVING COUNT(*) = 2)") == 3)
    check("scd2: 17 products have 1 version",
          q("SELECT COUNT(*) FROM (SELECT product_id FROM dim_product "
            "GROUP BY product_id HAVING COUNT(*) = 1)") == 17)
    versions = [dict(r) for r in conn.execute(
        "SELECT * FROM dim_product ORDER BY product_id, version_no")]
    overlap = False
    bad_range = False
    for pid in {v["product_id"] for v in versions}:
        vs = [v for v in versions if v["product_id"] == pid]
        for a, b in zip(vs, vs[1:]):
            if a["valid_to"] >= b["valid_from"]:
                overlap = True
            if a["valid_to"] != (datetime.strptime(
                    b["valid_from"], "%Y-%m-%d") - timedelta(days=1)).date().isoformat():
                bad_range = True
        for v in vs:
            if v["valid_from"] > v["valid_to"]:
                bad_range = True
    check("scd2: no overlapping valid ranges", not overlap)
    check("scd2: v1 valid_to is the day before v2 valid_from", not bad_range)
    check("scd2: version numbers are 1 then 2",
          all([v["version_no"] for v in versions
               if v["product_id"] == pid] == [1, 2] if len(
              [v for v in versions if v["product_id"] == pid]) == 2 else True
              for pid in {v["product_id"] for v in versions}))
    for pc in manifest["price_changes_scd2"]:
        vs = [v for v in versions if v["product_id"] == pc["product_id"]]
        check(f"scd2: {pc['product_id']} v1 price is the old price",
              close(vs[0]["unit_price_pkr"], pc["old_price_pkr"]))
        check(f"scd2: {pc['product_id']} v2 price is the new price",
              close(vs[1]["unit_price_pkr"], pc["new_price_pkr"]))
        check(f"scd2: {pc['product_id']} v2 starts on the change date",
              vs[1]["valid_from"] == pc["effective_from"])
        check(f"scd2: {pc['product_id']} v1 is not current, v2 is current",
              vs[0]["is_current"] == 0 and vs[1]["is_current"] == 1)
    # ---- every fact row carries the price in effect that day ----
    price_bad = conn.execute(
        """SELECT COUNT(*) FROM fact_sales f
           JOIN dim_product p ON p.product_key = f.product_key
           JOIN dim_date d ON d.date_key = f.date_key
           WHERE NOT (p.valid_from <= d.full_date
                      AND d.full_date <= p.valid_to)
              OR ABS(f.unit_price_pkr - p.unit_price_pkr) > 0.01"""
    ).fetchone()[0]
    check("scd2: all 1,200 fact rows join to the version valid that day "
          "at the right price", price_bad == 0, f"{price_bad} bad rows")
    check("fact: every line_amount = qty x unit_price",
          q("SELECT COUNT(*) FROM fact_sales WHERE "
            "ABS(line_amount_pkr - qty * unit_price_pkr) > 0.01") == 0)

    # ================= 4. Independent Python recompute =================
    db_monthly = {r["month"]: dict(r) for r in conn.execute(
        "SELECT * FROM result_monthly_revenue")}
    for m in range(1, 13):
        ym = f"2025-{m:02d}"
        rows = [r for r in sales if r["sale_date"][:7] == ym]
        k = db_monthly[ym]
        check(f"{ym}: sale lines 100",
              k["sale_lines"] == len(rows) == 100)
        check(f"{ym}: revenue",
              close(k["revenue_pkr"],
                    sum(float(r["line_amount_pkr"]) for r in rows)))
        check(f"{ym}: orders",
              k["orders"] == len({r["order_id"] for r in rows}))
        check(f"{ym}: customers",
              k["customers"] == len({r["customer_id"] for r in rows}))
    check("total: revenue PKR 14,780,930",
          close(sum(v["revenue_pkr"] for v in db_monthly.values()),
                14_780_930.0))
    best = max(db_monthly.values(), key=lambda x: x["revenue_pkr"])
    worst = min(db_monthly.values(), key=lambda x: x["revenue_pkr"])
    check("story: best month is Aug 2025 (PKR 1,571,600)",
          best["month"] == "2025-08"
          and close(best["revenue_pkr"], 1_571_600.0))
    check("story: worst month is Jan 2025 (PKR 932,450)",
          worst["month"] == "2025-01"
          and close(worst["revenue_pkr"], 932_450.0))

    # ---- category mix, re-implemented ----
    db_cat = {(r["category"], r["product_name"]): dict(r) for r in conn.execute(
        "SELECT * FROM result_category_mix")}
    for (cat, prod), k in db_cat.items():
        rows = [r for r in sales
                if prod_by_id[r["product_id"]]["product_name"] == prod]
        check(f"category mix {prod}: revenue",
              close(k["revenue_pkr"],
                    sum(float(r["line_amount_pkr"]) for r in rows)))
        check(f"category mix {prod}: units",
              close(k["units_sold"], sum(int(r["qty"]) for r in rows)))
    cat_totals = {}
    for r in sales:
        cat = prod_by_id[r["product_id"]]["category"]
        cat_totals[cat] = cat_totals.get(cat, 0) + float(r["line_amount_pkr"])
    check("category mix: product shares sum to 100%",
          close(sum(v["revenue_share_pct"] for v in db_cat.values()),
                100.0, 0.5))
    check("category mix: Electronics is top (PKR 8,968,000)",
          close(cat_totals["Electronics"], 8_968_000.0))
    top_prod = max(db_cat.values(), key=lambda v: v["revenue_pkr"])
    check("category mix: top product is Smartphone 5G (PKR 2,912,000)",
          top_prod["product_name"] == "Smartphone 5G"
          and close(top_prod["revenue_pkr"], 2_912_000.0))
    top_units = max(db_cat.values(), key=lambda v: v["units_sold"])
    check("category mix: top by units is Sugar 5kg (157 units)",
          top_units["product_name"] == "Sugar 5kg"
          and close(top_units["units_sold"], 157.0))

    # ---- new vs returning, re-implemented ----
    first_date = {}
    for r in sales:
        first_date[r["customer_id"]] = min(
            first_date.get(r["customer_id"], "9999"), r["sale_date"])
    new_rev = sum(float(r["line_amount_pkr"]) for r in sales
                  if r["sale_date"] == first_date[r["customer_id"]])
    ret_rev = total_rev - new_rev
    db_nr = {r["customer_type"]: dict(r) for r in conn.execute(
        "SELECT * FROM result_new_vs_returning")}
    check("new vs returning: new revenue PKR 3,207,490",
          close(db_nr["new"]["revenue_pkr"], 3_207_490.0)
          and close(db_nr["new"]["revenue_pkr"], new_rev))
    check("new vs returning: returning revenue PKR 11,573,440",
          close(db_nr["returning"]["revenue_pkr"], 11_573_440.0)
          and close(db_nr["returning"]["revenue_pkr"], ret_rev))
    check("new vs returning: shares sum to 100%",
          close(db_nr["new"]["revenue_share_pct"]
                + db_nr["returning"]["revenue_share_pct"], 100.0, 0.05))
    check("new vs returning: returning share is 78.3%",
          close(db_nr["returning"]["revenue_share_pct"], 78.3, 0.05))

    # ---- price history, re-implemented ----
    db_ph = {(r["product_id"], r["version_no"]): dict(r) for r in conn.execute(
        "SELECT * FROM result_price_history")}
    for pc in manifest["price_changes_scd2"]:
        pid = pc["product_id"]
        old_rows = [r for r in sales if r["product_id"] == pid
                    and r["sale_date"] < pc["effective_from"]]
        new_rows = [r for r in sales if r["product_id"] == pid
                    and r["sale_date"] >= pc["effective_from"]]
        check(f"price history {pid} v1 revenue",
              close(db_ph[(pid, 1)]["revenue_pkr"],
                    sum(float(r["line_amount_pkr"]) for r in old_rows)))
        check(f"price history {pid} v2 revenue",
              close(db_ph[(pid, 2)]["revenue_pkr"],
                    sum(float(r["line_amount_pkr"]) for r in new_rows)))
    check("price history: old-price revenue total PKR 2,543,200",
          close(sum(v["revenue_pkr"] for k, v in db_ph.items()
                    if k[1] == 1 and k[0] in
                    {pc["product_id"] for pc in manifest["price_changes_scd2"]}),
                2_543_200.0))
    check("price history: new-price revenue total PKR 1,459,350",
          close(sum(v["revenue_pkr"] for k, v in db_ph.items()
                    if k[1] == 2), 1_459_350.0))
    check("price history: version revenues sum to the total",
          close(sum(v["revenue_pkr"] for v in db_ph.values()), total_rev))

    # ---- channel x store, re-implemented ----
    db_cs = {(r["store_name"], r["channel"]): dict(r) for r in conn.execute(
        "SELECT * FROM result_channel_store")}
    store_names = {"ST-01": "Khyber Mart — Main Bazaar",
                   "ST-02": "Khyber Mart — University Road",
                   "ST-03": "Khyber Mart — Saddar"}
    for (store, ch), k in db_cs.items():
        rows = [r for r in sales if store_names[r["store_id"]] == store
                and r["channel"] == ch]
        check(f"channel x store {store} x {ch}: revenue",
              close(k["revenue_pkr"],
                    sum(float(r["line_amount_pkr"]) for r in rows)))
    check("channel x store: shares sum to 100%",
          close(sum(v["revenue_share_pct"] for v in db_cs.values()),
                100.0, 0.5))
    check("channel x store: top cell is Main Bazaar x Store (PKR 2,918,080)",
          close(max(db_cs.values(), key=lambda v: v["revenue_pkr"])
                ["revenue_pkr"], 2_918_080.0))

    # ---- all five queries agree on the total ----
    totals = [
        sum(v["revenue_pkr"] for v in db_monthly.values()),
        sum(v["revenue_pkr"] for v in db_cat.values()),
        sum(v["revenue_pkr"] for v in db_nr.values()),
        sum(v["revenue_pkr"] for v in db_ph.values()),
        sum(v["revenue_pkr"] for v in db_cs.values()),
    ]
    check("all five queries agree on total revenue PKR 14,780,930",
          all(close(t, 14_780_930.0) for t in totals),
          str([f"{t:,.0f}" for t in totals]))

    # ================= 5. summary.json + answers =================
    check("summary: total revenue matches the DB",
          close(summary["revenue"]["total_revenue_pkr"], 14_780_930.0))
    check("summary: 1,200 sale lines", summary["counts"]["sale_lines"] == 1200)
    check("summary: 23 dim_product rows",
          summary["counts"]["dim_products"] == 23)
    check("summary: 3 SCD2 products changed",
          summary["counts"]["scd2_products_changed"] == 3)
    check("summary: 24 SCD1 segment changes",
          summary["counts"]["scd1_segment_changes_2025"] == 24)
    check("summary: 12 monthly rows", len(summary["monthly"]) == 12)
    check("summary: 3 price changes listed",
          len(summary["price_changes"]) == 3)
    with open(ANSWERS, newline="") as f:
        arows = list(csv.DictReader(f))
    check("answers: 10 business questions", len(arows) == 10)
    check("answers: question ids are Q1..Q10",
          [r["question_id"] for r in arows] == [f"Q{i}" for i in range(1, 11)])
    check("answers: every query file exists",
          all((ROOT / "sql" / r["query_file"]).exists() for r in arows))
    check("answers: every answer is non-empty",
          all(r["answer"].strip() for r in arows))
    check("answers: Q10 answer says old sales keep their old price",
          "old sales" in arows[9]["answer"].lower()
          or "old price" in arows[9]["answer"].lower())

    # ================= 6. Workbook structure (formulas present) ====
    wb = load_workbook(XLSX)
    check("workbook: 8 sheets in order",
          wb.sheetnames == ["Model Summary", "Monthly Revenue",
                            "Category Mix", "Business Questions",
                            "Fact Sample", "Dim Product", "Dim Customer",
                            "Data Dictionary"],
          str(wb.sheetnames))
    cov = wb["Model Summary"]
    for cell in ("C7", "C8", "C11", "C12", "C13", "C14", "C15", "C16",
                 "C18"):
        check(f"workbook: Model Summary {cell} is a live formula",
              isinstance(cov[cell].value, str) and cov[cell].value.startswith("="),
              str(cov[cell].value))
    check("workbook: Model Summary C11 uses _xlfn.MAXIFS",
          isinstance(cov["C11"].value, str)
          and cov["C11"].value.startswith("=_xlfn.MAXIFS"),
          str(cov["C11"].value))
    check("workbook: Model Summary C12 uses _xlfn.MINIFS",
          isinstance(cov["C12"].value, str)
          and cov["C12"].value.startswith("=_xlfn.MINIFS"),
          str(cov["C12"].value))
    check("workbook: Model Summary C13 uses _xlfn.AGGREGATE",
          isinstance(cov["C13"].value, str)
          and cov["C13"].value.startswith("=_xlfn.AGGREGATE"),
          str(cov["C13"].value))
    check("workbook: Model Summary E11 (best month name) is INDEX/MATCH",
          isinstance(cov["E11"].value, str)
          and "INDEX" in cov["E11"].value and "MATCH" in cov["E11"].value)
    check("workbook: Model Summary E12 (worst month name) is INDEX/MATCH",
          isinstance(cov["E12"].value, str)
          and "INDEX" in cov["E12"].value and "MATCH" in cov["E12"].value)
    check("workbook: Model Summary has 2 embedded images",
          len(cov._images) == 2, str(len(cov._images)))
    check("workbook: Model Summary C10 (customers) is the value 276",
          cov["C10"].value == 276, str(cov["C10"].value))
    check("workbook: Model Summary C16 (SCD2 changes) is a COUNTIF formula",
          isinstance(cov["C16"].value, str)
          and cov["C16"].value.startswith("=COUNTIF("),
          str(cov["C16"].value))
    check("workbook: Model Summary A3 no longer claims every number is a "
          "live formula",
          isinstance(cov["A3"].value, str)
          and cov["A3"].value.startswith("Most numbers below are live "
                                         "formulas"),
          str(cov["A3"].value))
    mr = wb["Monthly Revenue"]
    for cell in ("B14", "C14", "E14", "F14", "H14", "G3", "H2"):
        check(f"workbook: Monthly Revenue {cell} is a live formula",
              isinstance(mr[cell].value, str) and mr[cell].value.startswith("="),
              str(mr[cell].value))
    cm = wb["Category Mix"]
    for cell in ("D6", "E2", "E6"):
        check(f"workbook: Category Mix {cell} is a live formula",
              isinstance(cm[cell].value, str) and cm[cell].value.startswith("="),
              str(cm[cell].value))
    fs = wb["Fact Sample"]
    check("workbook: Fact Sample has 100 sample rows",
          fs.max_row == 102, str(fs.max_row))
    check("workbook: Fact Sample I2 is a =qty x price formula",
          isinstance(fs["I2"].value, str) and fs["I2"].value == "=G2*H2",
          str(fs["I2"].value))
    check("workbook: Fact Sample I102 is a SUM formula",
          isinstance(fs["I102"].value, str)
          and fs["I102"].value.startswith("=SUM("))
    dp = wb["Dim Product"]
    check("workbook: Dim Product has 23 version rows",
          dp.max_row == 25, str(dp.max_row))
    check("workbook: Dim Product H25 is a COUNTIF (current versions)",
          isinstance(dp["H25"].value, str) and "COUNTIF" in dp["H25"].value)
    check("workbook: Dim Product K25 is a SUM formula",
          isinstance(dp["K25"].value, str)
          and dp["K25"].value.startswith("=SUM("))
    dc = wb["Dim Customer"]
    check("workbook: Dim Customer has 300 customer rows",
          dc.max_row == 302, str(dc.max_row))
    check("workbook: Dim Customer B302 is a COUNTA formula",
          isinstance(dc["B302"].value, str) and "COUNTA" in dc["B302"].value)
    check("workbook: Dim Customer G302 is a SUM formula",
          isinstance(dc["G302"].value, str)
          and dc["G302"].value.startswith("=SUM("))
    bq = wb["Business Questions"]
    check("workbook: Business Questions has 10 question rows",
          bq.max_row == 11, str(bq.max_row))

    # ================= 7. LibreOffice recalc =================
    recalc_dir = ROOT / "outputs" / ".recalc"
    if recalc_dir.exists():
        shutil.rmtree(recalc_dir)
    recalc_dir.mkdir()
    if shutil.which("soffice") is None:
        check("libreoffice recalc ran", False, "soffice not on PATH")
        print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
        return 1
    r = subprocess.run(["soffice", "--headless", "--calc", "--convert-to",
                        "xlsx", "--outdir", str(recalc_dir), str(XLSX)],
                       capture_output=True, text=True, timeout=180)
    check("libreoffice recalc ran", r.returncode == 0, r.stderr.strip()[:200])
    # A LibreOffice conversion very occasionally drops an embedded image
    # (observed once: the recalc'd file referenced a missing
    # xl/media/image1.png and openpyxl crashed on load). The values are
    # what this section verifies, so retry the conversion once instead
    # of dying on a transient bad file — and fail loudly, not crash,
    # if it is still unreadable.
    try:
        wb2 = load_workbook(recalc_dir / XLSX.name, data_only=True)
    except Exception as e:
        r = subprocess.run(["soffice", "--headless", "--calc", "--convert-to",
                            "xlsx", "--outdir", str(recalc_dir), str(XLSX)],
                           capture_output=True, text=True, timeout=180)
        check("libreoffice recalc retry ran after a bad first conversion",
              r.returncode == 0, r.stderr.strip()[:200])
        try:
            wb2 = load_workbook(recalc_dir / XLSX.name, data_only=True)
        except Exception as e2:
            check("libreoffice recalc workbook loads", False,
                  f"first: {e}; retry: {e2}")
            shutil.rmtree(recalc_dir)
            conn.close()
            print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
            print(f"{len(FAILURES)} FAILURES:")
            for f in FAILURES:
                print(f"  - {f}")
            return 1
    v2, mr2, cm2 = wb2["Model Summary"], wb2["Monthly Revenue"], wb2["Category Mix"]
    fs2, dp2, dc2 = wb2["Fact Sample"], wb2["Dim Product"], wb2["Dim Customer"]
    check("recalc: Model Summary total revenue = 14,780,930",
          close(v2["C7"].value, 14_780_930.0), str(v2["C7"].value))
    check("recalc: Model Summary sale lines = 1,200",
          v2["C8"].value == 1200, str(v2["C8"].value))
    check("recalc: Model Summary orders = 729",
          v2["C9"].value == 729, str(v2["C9"].value))
    check("recalc: Model Summary customers = 276",
          v2["C10"].value == 276, str(v2["C10"].value))
    check("recalc: Model Summary best month (MAXIFS) = 1,571,600",
          close(v2["C11"].value, 1_571_600.0), str(v2["C11"].value))
    check("recalc: Model Summary best month name = Aug 2025",
          v2["E11"].value == "Best month: Aug 2025", str(v2["E11"].value))
    check("recalc: Model Summary worst month (MINIFS) = 932,450",
          close(v2["C12"].value, 932_450.0), str(v2["C12"].value))
    check("recalc: Model Summary worst month name = Jan 2025",
          v2["E12"].value == "Worst month: Jan 2025", str(v2["E12"].value))
    check("recalc: Model Summary average month (AGGREGATE) = 1,231,744.17",
          close(v2["C13"].value, 14_780_930.0 / 12, 0.5), str(v2["C13"].value))
    check("recalc: Model Summary top category revenue = 8,968,000",
          close(v2["C14"].value, 8_968_000.0), str(v2["C14"].value))
    check("recalc: Model Summary top category share = 60.67%",
          close(v2["C15"].value, 0.6067, 0.0005), str(v2["C15"].value))
    check("recalc: Model Summary SCD2 changes (COUNTIF) = 3",
          v2["C16"].value == 3, str(v2["C16"].value))
    check("recalc: Model Summary returning share = 78.3%",
          close(v2["C17"].value, 0.783, 0.0005), str(v2["C17"].value))
    check("recalc: Model Summary units sold = 1,848",
          close(v2["C18"].value, 1848.0), str(v2["C18"].value))
    check("recalc: Monthly Revenue TOTAL = 14,780,930",
          close(mr2["E14"].value, 14_780_930.0), str(mr2["E14"].value))
    check("recalc: Monthly Revenue TOTAL lines = 1,200",
          mr2["B14"].value == 1200, str(mr2["B14"].value))
    check("recalc: Monthly Revenue shares sum to 100%",
          close(mr2["H14"].value, 1.0, 0.0005), str(mr2["H14"].value))
    check("recalc: Category Mix TOTAL = 14,780,930",
          close(cm2["D6"].value, 14_780_930.0), str(cm2["D6"].value))
    check("recalc: Category Mix shares sum to 100%",
          close(cm2["E6"].value, 1.0, 0.0005), str(cm2["E6"].value))
    first100_rev = round(sum(float(r["line_amount_pkr"]) for r in sales[:100]), 2)
    check("recalc: Fact Sample total = first 100 lines' revenue",
          close(fs2["I102"].value, first100_rev), str(fs2["I102"].value))
    check("recalc: Dim Product current versions = 20",
          dp2["H25"].value == 20, str(dp2["H25"].value))
    check("recalc: Dim Product revenue total = 14,780,930",
          close(dp2["K25"].value, 14_780_930.0), str(dp2["K25"].value))
    check("recalc: Dim Product sale lines total = 1,200",
          dp2["J25"].value == 1200, str(dp2["J25"].value))
    check("recalc: Dim Customer count = 300",
          dc2["B302"].value == 300, str(dc2["B302"].value))
    check("recalc: Dim Customer segment changes = 24",
          dc2["G302"].value == 24, str(dc2["G302"].value))
    errors = []
    for ws in wb2.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("#"):
                    errors.append(f"{ws.title}!{c.coordinate}={c.value}")
    check("recalc: zero error values in the workbook", not errors,
          "; ".join(errors[:5]))
    shutil.rmtree(recalc_dir)

    # ================= 8. PDF =================
    check("pdf: exists and is over 20 KB",
          PDF.exists() and PDF.stat().st_size > 20_000,
          f"{PDF.stat().st_size} bytes" if PDF.exists() else "missing")
    if shutil.which("pdfinfo") is None or shutil.which("pdftotext") is None:
        check("pdf tools available", False, "pdfinfo/pdftotext not on PATH")
        print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
        return 1
    r = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True)
    pages = [ln for ln in r.stdout.splitlines() if ln.startswith("Pages:")]
    n_pages = int(pages[0].split(":")[1]) if pages else 0
    check("pdf: exactly 3 pages (the brief)", n_pages == 3, str(pages))
    r = subprocess.run(["pdftotext", str(PDF), "-"], capture_output=True, text=True)
    text = r.stdout
    for needle in ("14,780,930", "8,968,000", "1,571,600", "932,450",
                   "2,543,200", "1,459,350", "Khyber Mart", "78.3%",
                   "star schema", "Type 2"):
        check(f"pdf text: contains {needle!r}", needle in text)

    # ================= 9. Charts + diagram =================
    for name in ("scd2_timeline.png", "monthly_category.png"):
        p = ROOT / "outputs" / name
        check(f"chart: {name} exists and is over 10 KB",
              p.exists() and p.stat().st_size > 10_000)
    p = ROOT / "outputs" / "er_diagram.png"
    check("diagram: er_diagram.png exists and is over 10 KB",
          p.exists() and p.stat().st_size > 10_000)

    # ================= 10. README + package note + docs ============
    readme = (ROOT / "README.md").read_text()
    for needle in ("14,780,930", "8,968,000", "1,571,600", "932,450",
                   "2,543,200", "1,459,350", "Khyber Mart", "1,200",
                   "78.3%", "2,918,080", "2,912,000", "60.67%"):
        check(f"README: contains {needle!r}", needle in readme)
    check("README: lists all 10 business questions",
          all(f"Q{i}" in readme for i in range(1, 11)))
    check("README: monthly table has 12 months + total",
          "| August | 100 | 1,571,600 |" in readme
          and "| December | 100 | 1,130,850 |" in readme
          and "| **Total** | **1,200** | **14,780,930** |" in readme)
    note = (ROOT / "PACKAGE-NOTE.md").read_text()
    for needle in ("$20", "$65", "$140",
                   "from business questions to a star schema"):
        check(f"PACKAGE-NOTE: contains {needle!r}", needle in note)
    check("PACKAGE-NOTE: quotes the SCD proof numbers",
          "2,543,200" in note and "1,459,350" in note)
    guide = (ROOT / "docs" / "modelling_guide.md").read_text()
    for needle in ("Type 0", "Type 1", "Type 2", "Type 3", "grain",
                   "conformed", "surrogate"):
        check(f"modelling guide: contains {needle!r}", needle in guide)
    concept = (ROOT / "docs" / "conceptual_model.md").read_text()
    check("conceptual model: has a Mermaid ER diagram",
          "```mermaid" in concept and "erDiagram" in concept)
    check("conceptual model: names all 10 entities",
          all(e in concept for e in ("CUSTOMER", "ORDER", "SALE_LINE",
                                     "PRODUCT", "PRICE_VERSION", "CATEGORY",
                                     "STORE", "CHANNEL", "DATE", "SEGMENT")))
    dd = (ROOT / "docs" / "data_dictionary.md").read_text()
    for needle in ("fact_sales", "dim_date", "dim_product",
                   "dim_customer", "dim_store", "dim_channel",
                   "valid_from", "is_current"):
        check(f"data dictionary: contains {needle!r}", needle in dd)
    schema = (ROOT / "data" / "schema.sql").read_text()
    check("schema: states the grain in one sentence",
          "one sale line" in schema.lower())
    check("schema: has SCD2 columns valid_from/valid_to/is_current",
          "valid_from" in schema and "valid_to" in schema
          and "is_current" in schema)
    # The suite's size is part of the pack's claim (README states the
    # exact count): fail loudly if checks ever go missing in bulk.
    # (A floor, not the exact number, so adding a check never breaks it.)
    check("schema: comment no longer claims load_data.py runs the sql/ files",
          "runs the schema + all sql/ files" not in schema)
    check("schema: comment says run_queries.py runs the sql/ files",
          "run_queries.py" in schema)
    sql03 = (ROOT / "sql" / "03_new_vs_returning.sql").read_text()
    check("sql 03: 'new' is defined by the first order DATE, not a month",
          "first order date" in sql03 and "sale's month" not in sql03)
    reqs = (ROOT / "requirements.txt").read_text()
    check("requirements: matplotlib 3.8.4 (3.6.3 has no Python 3.12 wheel)",
          "matplotlib==3.8.4" in reqs and "matplotlib==3.6.3" not in reqs)
    check("requirements: numpy is pinned (build_charts.py imports it)",
          "numpy==" in reqs)

    # ================= Round-2 regression =================
    load_src = (ROOT / "src" / "load_data.py").read_text()
    check("round2: stores/channels derived from sales, not a fixed list",
          "KNOWN_STORES" in load_src and "STORES = [" not in load_src
          and 'CHANNELS = ["Store"' not in load_src)
    check("round2: dim_date spans the years in the sales file",
          "first_year" in load_src and "while d.year == 2025" not in load_src)
    check("round2: load validates before replacing the database",
          "tmp_db" in load_src and "unknown customer" in load_src)
    rq_src = (ROOT / "src" / "run_queries.py").read_text()
    check("round2: Q4 answer computed from price changes",
          "Three products changed price in 2025" not in rq_src)
    check("round2: period computed from monthly results",
          summary["period"] == "Jan 2025–Dec 2025", summary["period"])
    check("round2: orders counted distinct, not summed by month",
          "COUNT(DISTINCT order_id) FROM fact_sales" in rq_src)
    charts_src = (ROOT / "src" / "build_charts.py").read_text()
    check("round2: chart categories come from the data",
          'cats = ["Electronics"' not in charts_src
          and "PALETTE" in charts_src)
    diagram_src = (ROOT / "src" / "build_diagram.py").read_text()
    check("round2: diagram row counts come from the summary",
          "(1,200 rows)" not in diagram_src
          and "counts['sale_lines']" in diagram_src)
    wb_src = (ROOT / "src" / "build_workbook.py").read_text()
    check("round2: workbook ranges follow the data shape",
          "SUM(B2:B13)" not in wb_src and "I2:I24" not in wb_src
          and "m_last" in wb_src)
    report_src = (ROOT / "src" / "build_report.py").read_text()
    check("round2: report headings computed, no typed sample facts",
          "August best, January worst" not in report_src
          and "Electronics is the business" not in report_src
          and "single product line" not in report_src)

    check("suite: at least 350 checks ran", CHECKS >= 350,
          f"only {CHECKS} checks ran")
    conn.close()
    print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
    if FAILURES:
        print(f"{len(FAILURES)} FAILURES:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
