"""P36 — load the SAMPLE files into the star schema (SQLite).

  data/raw/sales_SAMPLE.csv     -> fact_sales (via the dims)
  data/raw/products_SAMPLE.csv  -> dim_product (SCD Type 2 history)
  data/raw/customers_SAMPLE.csv -> dim_customer (SCD Type 1: current only)
  calendar (years in sales)     -> dim_date (built here)
  stores / channels in sales    -> dim_store, dim_channel (derived)
  sql/01..05                    -> result_* tables (via run_queries.py)

SCD Type 2 build: for each product with a price change, two dim
rows — v1 valid from 1 January of the first sales year .. day before
the change (is_current 0), v2 valid from the change date ..
9999-12-31 (is_current 1). Products without a change get one row.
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

KNOWN_STORES = {"ST-01": ("Khyber Mart — Main Bazaar", "Main Bazaar"),
                "ST-02": ("Khyber Mart — University Road",
                          "University Road"),
                "ST-03": ("Khyber Mart — Saddar", "Saddar")}
MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November",
               "December"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
             "Saturday", "Sunday"]


def run_sql_file(conn, path):
    with open(path) as f:
        conn.executescript(f.read())


def read_csv(name, required):
    path = ROOT / "data" / "raw" / name
    if not path.exists():
        print(f"FAIL: {path} is missing — run src/generate_data.py "
              f"first (or put the client's file there)")
        sys.exit(1)
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            print(f"FAIL: {name} is missing column(s): "
                  f"{', '.join(missing)}")
            sys.exit(1)
        rows = list(reader)
    if not rows:
        print(f"FAIL: {name} has no data rows")
        sys.exit(1)
    return rows


def main():
    sales = read_csv("sales_SAMPLE.csv",
                     ["sale_id", "sale_date", "order_id", "customer_id",
                      "product_id", "store_id", "channel", "qty",
                      "unit_price_pkr", "line_amount_pkr"])
    products = read_csv("products_SAMPLE.csv",
                        ["product_id", "product_name", "category",
                         "base_price_pkr", "price_change_date",
                         "new_price_pkr"])
    customers = read_csv("customers_SAMPLE.csv",
                         ["customer_id", "customer_name", "segment",
                          "city", "signup_date", "segment_changed_2025"])
    if not (ROOT / "data" / "schema.sql").exists():
        print("FAIL: data/schema.sql is missing")
        return 1
    # validate references + arithmetic before touching the database
    cust_ids = {c["customer_id"] for c in customers}
    prod_ids = {p["product_id"] for p in products}
    years = []
    for s_ in sales:
        try:
            y, m, dd = (int(x) for x in s_["sale_date"].split("-"))
            date(y, m, dd)
            qty, price, amt = (float(s_["qty"]),
                               float(s_["unit_price_pkr"]),
                               float(s_["line_amount_pkr"]))
        except (ValueError, TypeError):
            print(f"FAIL: sale {s_['sale_id']} has an unparseable date "
                  f"or number — fix the row, nothing was loaded")
            return 1
        years.append(y)
        if s_["customer_id"] not in cust_ids:
            print(f"FAIL: sale {s_['sale_id']} names unknown customer "
                  f"{s_['customer_id']}")
            return 1
        if s_["product_id"] not in prod_ids:
            print(f"FAIL: sale {s_['sale_id']} names unknown product "
                  f"{s_['product_id']}")
            return 1
        if abs(qty * price - amt) > 0.01:
            print(f"FAIL: sale {s_['sale_id']} amount {amt:,.0f} is not "
                  f"qty x price ({qty:,.0f} x {price:,.0f})")
            return 1
    first_year, last_year = min(years), max(years)
    valid_from = f"{first_year}-01-01"
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = DB.with_suffix(".tmp.db")
    if tmp_db.exists():
        tmp_db.unlink()
    conn = sqlite3.connect(tmp_db)
    try:
        run_sql_file(conn, ROOT / "data" / "schema.sql")

        # ---- dim_date: every day of every year the sales span ----
        d = date(first_year, 1, 1)
        n_dates = 0
        while d.year <= last_year:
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

        # ---- dim_store / dim_channel: derived from the sales file ----
        store_keys = {}
        for sid in sorted({s_["store_id"] for s_ in sales}):
            name, area = KNOWN_STORES.get(sid, (sid, sid))
            key = len(store_keys) + 1
            conn.execute("INSERT INTO dim_store VALUES (?, ?, ?, ?)",
                         (key, sid, name, area))
            store_keys[sid] = key
        channel_keys = {}
        for ch in sorted({s_["channel"] for s_ in sales}):
            key = len(channel_keys) + 1
            conn.execute("INSERT INTO dim_channel VALUES (?, ?)", (key, ch))
            channel_keys[ch] = key

        # ---- dim_customer (SCD Type 1: current segment only) ----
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
                     valid_from, v1_to, 0, 1))
                versions[pid].append((valid_from, v1_to, pkey, base))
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
                     valid_from, "9999-12-31", 1, 1))
                versions[pid].append((valid_from, "9999-12-31", pkey, base))

        # ---- fact_sales: join to the product version valid that day ----
        price_mismatches = 0
        for s in sales:
            pid, sale_date = s["product_id"], s["sale_date"]
            match = [v for v in versions[pid]
                     if v[0] <= sale_date <= v[1]]
            if len(match) != 1:
                raise ValueError(
                    f"{pid} on {sale_date}: {len(match)} price versions "
                    f"cover that date")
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
    except Exception as exc:
        conn.rollback()
        conn.close()
        tmp_db.unlink(missing_ok=True)
        print(f"FAIL: load stopped — {exc}; the previous database "
              f"was left untouched")
        return 1
    conn.close()
    if price_mismatches:
        tmp_db.unlink(missing_ok=True)
        print(f"FAIL: {price_mismatches} fact row(s) disagree with the "
              f"SCD2 price in effect on their sale date — nothing loaded")
        return 1
    tmp_db.replace(DB)
    print(f"loaded: {len(sales)} fact rows, {n_dates} dim_date rows, "
          f"{pkey} dim_product rows ({n_scd2_versions} products with 2 "
          f"versions), {len(customers)} dim_customer rows")
    print(f"SCD2 price check: 0 mismatches — every fact row carries the "
          f"price in effect on its sale date")


if __name__ == "__main__":
    sys.exit(main())
