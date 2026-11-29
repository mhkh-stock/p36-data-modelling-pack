"""P36 — generate the SAMPLE data for Khyber Mart, a fictional
general store in Peshawar: 12 months of sales, Jan–Dec 2025,
~1,200 sale lines across 4 categories and 3 channels.

Three files:
  sales_SAMPLE.csv     — one row per sale line (the fact, at grain)
  products_SAMPLE.csv  — the 20-product catalogue + the price history
                         (3 products changed price in 2025 — the SCD2 story)
  customers_SAMPLE.csv — the 300-customer pool (segment is SCD Type 1:
                         current segment only; 24 customers changed
                         segment during 2025 and the old value is gone
                         by design — see docs/modelling_guide.md)

The price schedule is the contract src/checks.py verifies: a sale
on a date before a product's change date carries the old price,
a sale on/after it carries the new price, and the SCD2 history in
dim_product reproduces exactly those prices and dates.

Seed 36, deterministic: re-running regenerates byte-identical files.
Usage:  python3 src/generate_data.py
"""
import csv
import json
import random
from calendar import monthrange
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 36

# 100 sale lines per month, Jan–Dec 2025 (1,200 lines total)
MONTH_LINES = {m: 100 for m in range(1, 13)}

CHANNELS = ["Store", "Online", "WhatsApp"]
CHANNEL_WEIGHTS = {"Store": 0.52, "Online": 0.33, "WhatsApp": 0.15}

STORES = [("ST-01", "Khyber Mart — Main Bazaar", "Main Bazaar"),
          ("ST-02", "Khyber Mart — University Road", "University Road"),
          ("ST-03", "Khyber Mart — Saddar", "Saddar")]
STORE_WEIGHTS = [0.45, 0.35, 0.20]

# (product_id, name, category, base price PKR, qty range)
PRODUCTS = [
    ("PRD-01", "Basmati Rice 5kg", "Groceries", 1500, (1, 3)),
    ("PRD-02", "Atta 10kg", "Groceries", 1150, (1, 3)),
    ("PRD-03", "Ghee 5kg", "Groceries", 3400, (1, 2)),
    ("PRD-04", "Sugar 5kg", "Groceries", 640, (1, 4)),
    ("PRD-05", "Tea 500g", "Groceries", 680, (1, 3)),
    ("PRD-06", "Smartphone 5G", "Electronics", 52000, (1, 1)),
    ("PRD-07", "LED TV 43in", "Electronics", 46000, (1, 1)),
    ("PRD-08", "Microwave Oven", "Electronics", 24000, (1, 1)),
    ("PRD-09", "Air Cooler", "Electronics", 18500, (1, 1)),
    ("PRD-10", "Ceiling Fan", "Electronics", 9200, (1, 2)),
    ("PRD-11", "Dinner Set 32pc", "Home & Kitchen", 12500, (1, 2)),
    ("PRD-12", "Pressure Cooker", "Home & Kitchen", 6800, (1, 2)),
    ("PRD-13", "Non-stick Cookware Set", "Home & Kitchen", 8900, (1, 2)),
    ("PRD-14", "Sofa Cover Set", "Home & Kitchen", 4600, (1, 2)),
    ("PRD-15", "Curtain Set", "Home & Kitchen", 5200, (1, 2)),
    ("PRD-16", "Kurti 2pc", "Clothing", 3800, (1, 2)),
    ("PRD-17", "Men Kurta", "Clothing", 3400, (1, 2)),
    ("PRD-18", "Winter Shawl", "Clothing", 2600, (1, 2)),
    ("PRD-19", "Kids Suit", "Clothing", 2100, (1, 2)),
    ("PRD-20", "Formal Shirt", "Clothing", 2800, (1, 2)),
]

# ---- the SCD Type 2 price changes (the contract) ----
# product_id -> (new price PKR, effective from ISO date)
PRICE_CHANGES = {
    "PRD-10": (9900, "2025-04-01"),    # Ceiling Fan 9,200 -> 9,900
    "PRD-01": (1650, "2025-07-01"),    # Basmati Rice 5kg 1,500 -> 1,650
    "PRD-07": (43500, "2025-09-01"),   # LED TV 43in 46,000 -> 43,500 (cut)
}

FIRST_NAMES = ["Ahmed", "Bilal", "Fatima", "Ayesha", "Usman", "Hassan",
               "Zainab", "Omar", "Maryam", "Ali", "Sana", "Imran", "Hira",
               "Tariq", "Nadia", "Khalid", "Rabia", "Faisal", "Sadia",
               "Waqar", "Mehwish", "Shahid", "Asma", "Noman", "Iqra"]
LAST_NAMES = ["Khan", "Afridi", "Shah", "Malik", "Ahmed", "Hussain",
              "Ali", "Begum", "Mahmood", "Raza", "Yousaf", "Javed"]
CITIES = ["Peshawar", "Mardan", "Nowshera", "Charsadda", "Kohat",
          "Swabi", "Abbottabad"]
N_SEGMENT_CHANGED = 24  # customers whose segment changed in 2025 (Type 1)


def price_on(product_id, base_price, sale_date):
    """The price in effect on a date: the new price from the change
    date onwards, the base price before it."""
    change = PRICE_CHANGES.get(product_id)
    if change and sale_date >= change[1]:
        return change[0]
    return base_price


def main():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    # ---- customers (300) ----
    changed_ids = set(rng.sample(range(1, 301), N_SEGMENT_CHANGED))
    customers = []
    for i in range(1, 301):
        seg = rng.choices(["Regular", "Silver", "Gold"],
                          weights=[0.60, 0.28, 0.12])[0]
        customers.append({
            "customer_id": f"CUST-{i:03d}",
            "customer_name": f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
            "segment": seg,
            "city": rng.choice(CITIES),
            "signup_date": date(2024, rng.randint(1, 12),
                                rng.randint(1, 28)).isoformat()
            if rng.random() < 0.7 else
            date(2025, rng.randint(1, 12), rng.randint(1, 28)).isoformat(),
            "segment_changed_2025": 1 if i in changed_ids else 0,
        })

    # ---- sale lines (1,200) ----
    lines = []
    order_seq = 0
    for month in range(1, 13):
        days = monthrange(2025, month)[1]
        made = 0
        while made < MONTH_LINES[month]:
            n_lines = 1 if rng.random() < 0.45 else (2 if rng.random() < 0.75 else 3)
            n_lines = min(n_lines, MONTH_LINES[month] - made)
            order_seq += 1
            order_id = f"ORD-2025{month:02d}-{order_seq:04d}"
            cust = rng.choice(customers)
            channel = rng.choices(CHANNELS,
                                  weights=[CHANNEL_WEIGHTS[c] for c in CHANNELS])[0]
            store = rng.choices([s[0] for s in STORES], weights=STORE_WEIGHTS)[0]
            for _ in range(n_lines):
                pid, name, cat, base, (qlo, qhi) = rng.choice(PRODUCTS)
                sale_date = date(2025, month, rng.randint(1, days)).isoformat()
                unit_price = price_on(pid, base, sale_date)
                qty = rng.randint(qlo, qhi)
                lines.append({
                    "sale_id": f"S-{len(lines) + 1:04d}",
                    "sale_date": sale_date,
                    "order_id": order_id,
                    "customer_id": cust["customer_id"],
                    "product_id": pid,
                    "store_id": store,
                    "channel": channel,
                    "qty": qty,
                    "unit_price_pkr": unit_price,
                    "line_amount_pkr": round(qty * unit_price, 2),
                })
                made += 1
    lines.sort(key=lambda l: (l["sale_date"], l["sale_id"]))
    for i, ln in enumerate(lines):
        ln["sale_id"] = f"S-{i + 1:04d}"

    # ---- products file (catalogue + price history) ----
    products_rows = []
    for pid, name, cat, base, _qr in PRODUCTS:
        ch = PRICE_CHANGES.get(pid)
        products_rows.append({
            "product_id": pid,
            "product_name": name,
            "category": cat,
            "base_price_pkr": base,
            "price_change_date": ch[1] if ch else "",
            "new_price_pkr": ch[0] if ch else "",
            "current_price_pkr": ch[0] if ch else base,
        })

    sale_fields = ["sale_id", "sale_date", "order_id", "customer_id",
                   "product_id", "store_id", "channel", "qty",
                   "unit_price_pkr", "line_amount_pkr"]
    with open(RAW / "sales_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sale_fields)
        w.writeheader()
        w.writerows(lines)
    with open(RAW / "products_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(products_rows[0]))
        w.writeheader()
        w.writerows(products_rows)
    cust_fields = ["customer_id", "customer_name", "segment", "city",
                   "signup_date", "segment_changed_2025"]
    with open(RAW / "customers_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cust_fields)
        w.writeheader()
        w.writerows(customers)

    total_rev = round(sum(l["line_amount_pkr"] for l in lines), 2)
    manifest = {
        "seed": SEED,
        "scenario": "Khyber Mart — fictional general store, Peshawar (SAMPLE)",
        "price_changes_scd2": [
            {"product_id": pid, "product_name": next(p[1] for p in PRODUCTS if p[0] == pid),
             "old_price_pkr": next(p[3] for p in PRODUCTS if p[0] == pid),
             "new_price_pkr": ch[0], "effective_from": ch[1]}
            for pid, ch in sorted(PRICE_CHANGES.items(),
                                  key=lambda kv: kv[1][1])],
        "segment_changes_scd1": {
            "customers_changed_in_2025": N_SEGMENT_CHANGED,
            "note": "Segment is SCD Type 1: the old segment is overwritten "
                    "and not kept. Only the count is recorded here.",
        },
        "counts": {
            "sale_lines": len(lines),
            "orders": len({l["order_id"] for l in lines}),
            "products": len(PRODUCTS),
            "customers": len(customers),
            "customers_who_bought": len({l["customer_id"] for l in lines}),
            "stores": len(STORES),
            "channels": len(CHANNELS),
            "categories": len({p[2] for p in PRODUCTS}),
            "months": 12,
        },
        "totals": {"revenue_pkr": total_rev},
    }
    with open(RAW / "data_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"sale lines: {len(lines)} | orders: {manifest['counts']['orders']} | "
          f"customers who bought: {manifest['counts']['customers_who_bought']}")
    print(f"revenue PKR {total_rev:,.2f}")
    print("price changes (SCD2): " + "; ".join(
        f"{p['product_name']} {p['old_price_pkr']:,} -> {p['new_price_pkr']:,} "
        f"from {p['effective_from']}" for p in manifest["price_changes_scd2"]))


if __name__ == "__main__":
    main()
