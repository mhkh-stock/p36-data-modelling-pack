"""P36 — load the SAMPLE files into the star schema (SQLite).

  data/raw/sales_SAMPLE.csv     -> fact_sales (via the dims)
  data/raw/products_SAMPLE.csv  -> dim_product (SCD Type 2 history)
  data/raw/customers_SAMPLE.csv -> dim_customer (SCD Type 1: current only)
  calendar 2025                 -> dim_date (365 days, built here)
  stores / channels             -> dim_store, dim_channel
  sql/01..05                    -> result_* tables (via run_queries.py)

SCD Type 2 build: for each product with a price change, two dim
rows — v1 valid 2025-01-01 .. day before the change (is_current 0),
v2 valid from the change date .. 9999-12-31 (is_current 1). Products
without a change get one row, valid 2025-01-01 .. 9999-12-31.
Each fact row joins to the product version valid on its sale date,
so an old sale keeps its old price — the load asserts the fact's
unit_price equals that version's price, and fails loudly if not.

The .db rebuilds from the scripts and is never committed.
Usage:  python3 src/load_data.py
"""
import csv
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "khyber.db"

STORES = [("ST-01", "Khyber Mart — Main Bazaar", "Main Bazaar"),
          ("ST-02", "Khyber Mart — University Road", "University Road"),
          ("ST-03", "Khyber Mart — Saddar", "Saddar")]
CHANNELS = ["Store", "Online", "WhatsApp"]
MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November",
               "December"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
             "Saturday", "Sunday"]


def run_sql_file(conn, path):
    with open(path) as f:
        conn.executescript(f.read())


def read_csv(name):
    with open(ROOT / "data" / "raw" / name, newline="") as f:
        return list(csv.DictReader(f))


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    conn = sqlite3.connect(DB)
    try:
        run_sql_file(conn, ROOT / "data" / "schema.sql")

        # ---- dim_date: every day of 2025 ----
        d = date(2025, 1, 1)
        n_dates = 0
        while d.year == 2025:
            conn.execute(
                """INSERT INTO dim_date
                   (date_key, full_date, day_of_month, month, month_name,
                    year_month, quarter, day_of_week, is_weekend)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (int(d.strftime("%Y%m%d")), d.isoformat(), d.day, d.month,
                 MONTH_NAMES[d.month - 1], d.strftime("%Y-%m"),
                 f"Q{(d.month - 1) // 3 + 1}", DAY_NAMES[d.weekday()],
                 1 if d.weekday() >= 5 else 0))
            d += timedelta(days=1)
            n_dates += 1

        # ---- dim_store / dim_channel ----
        store_keys = {}
        for i, (sid, name, area) in enumerate(STORES, start=1):
            conn.execute("INSERT INTO dim_store VALUES (?, ?, ?, ?)",
                         (i, sid, name, area))
            store_keys[sid] = i
        channel_keys = {}
        for i, ch in enumerate(CHANNELS, start=1):
            conn.execute("INSERT INTO dim_channel VALUES (?, ?)", (i, ch))
            channel_keys[ch] = i

        # ---- dim_customer (SCD Type 1: current segment only) ----
        customers = read_csv("customers_SAMPLE.csv")
        cust_keys = {}
        for i, c in enumerate(customers, start=1):
            conn.execute(
                """INSERT INTO dim_customer
                   (customer_key, customer_id, customer_name, segment,
                    city, signup_date, segment_changed_2025)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (i, c["customer_id"], c["customer_name"], c["segment"],
                 c["city"], c["signup_date"], int(c["segment_changed_2025"])))
            cust_keys[c["customer_id"]] = i

        # ---- dim_product (SCD Type 2 on price) ----
        products = read_csv("products_SAMPLE.csv")
        # product_id -> {valid_from: (product_key, price)} for the fact join
        versions = {}
        pkey = 0
        n_scd2_versions = 0
        for p in products:
            pid = p["product_id"]
            base = float(p["base_price_pkr"])
            versions[pid] = []
            if p["price_change_date"]:
                from datetime import datetime as _dt
                ch_date = _dt.strptime(p["price_change_date"], "%Y-%m-%d").date()
                v1_to = (ch_date - timedelta(days=1)).isoformat()
                pkey += 1
                conn.execute(
                    """INSERT INTO dim_product
                       (product_key, product_id, product_name, category,
                        unit_price_pkr, valid_from, valid_to, is_current,
                        version_no) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (pkey, pid, p["product_name"], p["category"], base,
                     "2025-01-01", v1_to, 0, 1))
                versions[pid].append(("2025-01-01", v1_to, pkey, base))
                pkey += 1
                conn.execute(
                    """INSERT INTO dim_product
                       (product_key, product_id, product_name, category,
                        unit_price_pkr, valid_from, valid_to, is_current,
                        version_no) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (pkey, pid, p["product_name"], p["category"],
                     float(p["new_price_pkr"]), p["price_change_date"],
                     "9999-12-31", 1, 2))
                versions[pid].append((p["price_change_date"], "9999-12-31",
                                      pkey, float(p["new_price_pkr"])))
                n_scd2_versions += 1
            else:
                pkey += 1
                conn.execute(
                    """INSERT INTO dim_product
                       (product_key, product_id, product_name, category,
                        unit_price_pkr, valid_from, valid_to, is_current,
                        version_no) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (pkey, pid, p["product_name"], p["category"], base,
                     "2025-01-01", "9999-12-31", 1, 1))
                versions[pid].append(("2025-01-01", "9999-12-31", pkey, base))

        # ---- fact_sales: join to the product version valid that day ----
        sales = read_csv("sales_SAMPLE.csv")
        price_mismatches = 0
        for s in sales:
            pid, sale_date = s["product_id"], s["sale_date"]
            match = [v for v in versions[pid]
                     if v[0] <= sale_date <= v[1]]
            assert len(match) == 1, f"{pid} on {sale_date}: {len(match)} versions"
            _vf, _vt, prod_key, version_price = match[0]
            if abs(version_price - float(s["unit_price_pkr"])) > 0.01:
                price_mismatches += 1
            conn.execute(
                """INSERT INTO fact_sales
                   (sale_id, date_key, product_key, customer_key,
                    store_key, channel_key, order_id, qty,
                    unit_price_pkr, line_amount_pkr)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (s["sale_id"], int(sale_date.replace("-", "")),
                 prod_key, cust_keys[s["customer_id"]],
                 store_keys[s["store_id"]], channel_keys[s["channel"]],
                 s["order_id"], int(s["qty"]), float(s["unit_price_pkr"]),
                 float(s["line_amount_pkr"])))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    assert price_mismatches == 0, \
        f"{price_mismatches} fact rows disagree with the SCD2 price"
    print(f"loaded: {len(sales)} fact rows, {n_dates} dim_date rows, "
          f"{pkey} dim_product rows ({n_scd2_versions} products with 2 "
          f"versions), {len(customers)} dim_customer rows")
    print(f"SCD2 price check: 0 mismatches — every fact row carries the "
          f"price in effect on its sale date")


if __name__ == "__main__":
    sys.exit(main())
