#!/usr/bin/env python3
"""BIWA practice orders dataset generator.

Builds an operational orders dataset for Zuvara Retail Group, the invented
company of the BIWA Global Retail Lakehouse capstone. All people, emails and
orders are invented. Python 3.9+, standard library only.

    python generate.py                  # rebuild the published files (seed 2027)
    python generate.py --seed 7 --out my_data --customers 3000 --orders 12000

Same seed, same files: the output is deterministic.
"""
import argparse
import csv
import os
import random
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
SEED_DIR = os.path.join(HERE, "seed")

COUNTRY = {
    "Nigeria": {"code": "NG", "currency": "NGN", "cities": ["Lagos", "Abuja", "Ibadan", "Kano", "Port Harcourt", "Enugu"],
                "first": ["Amaka", "Chidi", "Tunde", "Fatima", "Ngozi", "Emeka", "Aisha", "Segun", "Bola", "Ifeoma", "Musa", "Kemi", "Obinna", "Zainab", "Yemi", "Chioma"],
                "last": ["Okafor", "Adeyemi", "Bello", "Eze", "Balogun", "Nwosu", "Ibrahim", "Ogunleye", "Okonkwo", "Abubakar", "Adebayo", "Umeh"]},
    "United Arab Emirates": {"code": "AE", "currency": "AED", "cities": ["Dubai", "Abu Dhabi", "Sharjah"],
                "first": ["Omar", "Layla", "Khalid", "Mariam", "Rashid", "Noura", "Saeed", "Huda", "Priya", "Arjun", "Maria", "Jose"],
                "last": ["Al Mansoori", "Al Hashimi", "Haddad", "Nair", "Khan", "Santos", "Rahman", "Farouk", "Menon", "Reyes"]},
    "Canada": {"code": "CA", "currency": "CAD", "cities": ["Toronto", "Vancouver", "Calgary", "Ottawa", "Montreal"],
                "first": ["Liam", "Olivia", "Noah", "Emma", "Ethan", "Chloe", "Lucas", "Mia", "Adaeze", "Wei", "Sofia", "Daniel"],
                "last": ["Tremblay", "Roy", "Smith", "Martin", "Chen", "Wong", "Campbell", "Gagnon", "Singh", "Brown"]},
    "United States": {"code": "US", "currency": "USD", "cities": ["New York", "Houston", "Chicago", "Atlanta", "Dallas"],
                "first": ["James", "Ava", "Michael", "Sophia", "David", "Isabella", "Kwame", "Grace", "Carlos", "Hannah", "Tyler", "Nia"],
                "last": ["Johnson", "Williams", "Garcia", "Miller", "Davis", "Lopez", "Wilson", "Moore", "Jackson", "Lee"]},
}
REGION_IDS = {"Africa": 1, "Middle East": 2, "North America": 3}
SEGMENTS = ["Retail", "Retail", "Retail", "Loyalty", "Loyalty", "Business"]
STATUSES = ["COMPLETED"] * 17 + ["CANCELLED", "RETURNED", "PENDING"]
EMAIL_DOMAINS = ["example.com", "example.net", "example.org"]  # reserved domains: never real inboxes

START = datetime(2026, 7, 1)
END = datetime(2026, 12, 31, 23, 59)
LOADED_DAY1 = "2027-01-01T06:00:00"
LOADED_LATE = "2027-01-08T06:00:00"


def money(x):
    return str(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def read_seed(name):
    with open(os.path.join(SEED_DIR, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S") if dt else ""


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(["" if v is None else v for v in r])


def build(seed, n_customers, n_orders):
    rng = random.Random(seed)
    products = read_seed("products.csv")
    stores = read_seed("stores.csv")
    fx = {(r["currency"], r["rate_month"]): float(r["usd_per_unit"]) for r in read_seed("fx_rates.csv")}

    regions = [(rid, name) for name, rid in REGION_IDS.items()]
    store_rows = []
    for s in stores:
        cur = COUNTRY[s["country"]]["currency"]
        store_rows.append((s["store_code"], s["store_name"], s["city"], s["country"], REGION_IDS[s["region"]], cur))
    stores_by_country = {}
    for s in store_rows:
        stores_by_country.setdefault(s[3], []).append(s)

    # Products: a few launched late, a few never sold (edge case: anti-join tasks).
    never_sold = set(rng.sample([p["product_code"] for p in products], 4))
    product_rows = []
    for p in products:
        launched = datetime(2025, 1, 1) + timedelta(days=rng.randint(0, 540))
        product_rows.append((p["product_code"], p["product_name"], p["category"], p["list_price_usd"], launched.date().isoformat()))
    sellable = [p for p in products if p["product_code"] not in never_sold]

    # Customers, with deliberate duplicates of the same person.
    countries = list(COUNTRY)
    weights = [45, 20, 15, 20]
    customers = []
    for i in range(1, n_customers + 1):
        country = rng.choices(countries, weights)[0]
        c = COUNTRY[country]
        first, last = rng.choice(c["first"]), rng.choice(c["last"])
        email = f"{first}.{last}{rng.randint(1, 999)}@{rng.choice(EMAIL_DOMAINS)}".lower().replace(" ", "")
        created = datetime(2024, 1, 1) + timedelta(days=rng.randint(0, 900), minutes=rng.randint(0, 1439))
        modified = created + timedelta(days=rng.randint(0, 200))
        customers.append([f"C{i:05d}", first, last, email, rng.choice(c["cities"]), country,
                          rng.choice(SEGMENTS), iso(created), iso(modified)])
    dup_rows = []
    next_id = n_customers + 1
    for base in rng.sample(customers, max(1, n_customers // 25)):
        dup = list(base)
        dup[0] = f"C{next_id:05d}"
        next_id += 1
        variant = rng.randint(0, 3)
        if variant == 0:
            dup[3] = base[3].upper()                      # same email, different case
        elif variant == 1:
            dup[3] = " " + base[3] + " "                  # stray spaces
        elif variant == 2:
            dup[4] = rng.choice(COUNTRY[base[5]]["cities"])  # moved city, same email
        if rng.random() < 0.4:
            dup[8] = base[8]                              # tie on modified_at: needs a tiebreaker
        else:
            dup[8] = iso(datetime.fromisoformat(base[8]) + timedelta(days=rng.randint(1, 60)))
        dup_rows.append(dup)
    # A few customers with missing city or segment.
    for c in rng.sample(customers, max(1, n_customers // 100)):
        c[rng.choice([4, 6])] = None
    all_customers = customers + dup_rows
    all_customers.sort(key=lambda r: r[0])

    # Orders and lines.
    span = int((END - START).total_seconds() // 60)
    orders, lines = [], []

    def make_order(oid, when, loaded_at):
        cust = rng.choice(customers)
        country = cust[5]
        store = rng.choice(stores_by_country[country])
        cust_id = cust[0]
        r = rng.random()
        if r < 0.03:
            cust_id = None                                   # walk-in, no customer
        elif r < 0.04:
            cust_id = f"C{rng.randint(n_customers + 500, n_customers + 900):05d}"  # orphan: not in customers
        status = rng.choice(STATUSES)
        cur = store[5]
        rate = fx[(cur, when.strftime("%Y-%m-01"))]
        n_lines = rng.choices([1, 2, 3, 4, 5], [40, 28, 17, 10, 5])[0]
        order_lines = []
        total = Decimal("0")
        for ln in range(1, n_lines + 1):
            p = rng.choice(sellable)
            qty = rng.choices([1, 2, 3, 4, 6], [55, 25, 10, 6, 4])[0]
            unit = float(p["list_price_usd"]) / rate * rng.uniform(0.97, 1.03)
            disc = rng.choices([0, 0.05, 0.1, 0.15, None], [70, 12, 10, 5, 3])[0]
            pcode = p["product_code"] if rng.random() > 0.004 else None   # rare NULL product
            order_lines.append([oid, ln, pcode, qty, money(unit), None if disc is None else f"{disc:.2f}", loaded_at])
            total += Decimal(money(unit)) * qty * (Decimal(1) - Decimal(str(disc or 0)))
        shipped = delivered = None
        if status in ("COMPLETED", "RETURNED"):
            shipped = when + timedelta(hours=rng.randint(4, 72))
            if rng.random() > 0.05:                         # some deliveries never recorded
                delivered = shipped + timedelta(hours=rng.randint(12, 240))
        order = [oid, cust_id, store[0], iso(when), status, cur, money(total), iso(shipped), iso(delivered),
                 iso(when + timedelta(minutes=rng.randint(5, 180))), loaded_at]
        return order, order_lines

    for i in range(1, n_orders + 1):
        when = START + timedelta(minutes=rng.randint(0, span))
        o, ls = make_order(f"ZR{i:07d}", when, LOADED_DAY1)
        orders.append(o)
        lines.extend(ls)

    # Ties: the same customer places two orders at the exact same minute.
    with_cust = [o for o in orders if o[1] and o[1] <= f"C{n_customers:05d}"]
    for o in rng.sample(with_cust, max(1, n_orders // 200)):
        twin = rng.choice([x for x in orders if x is not o and x[5] == o[5]])
        twin[1], twin[2], twin[3], twin[5] = o[1], o[2], o[3], o[5]
        twin[9] = o[9]

    # Double-loaded lines: exact duplicate rows in the file.
    for ln in rng.sample(lines, max(1, len(lines) // 200)):
        lines.append(list(ln))

    # Late-arriving batch, loaded a week later.
    late_orders, late_lines = [], []
    n_late = max(1, n_orders // 50)
    for j in range(1, n_late + 1):
        when = datetime(2026, 12, rng.randint(20, 31), rng.randint(8, 21), rng.randint(0, 59))
        o, ls = make_order(f"ZR{n_orders + j:07d}", when, LOADED_LATE)
        late_orders.append(o)
        late_lines.extend(ls)
    # Re-sent orders: same order_id, later status (the newest modified_at wins).
    for o in rng.sample([x for x in orders if x[4] in ("PENDING", "COMPLETED")], max(1, n_orders // 100)):
        upd = list(o)
        upd[4] = "COMPLETED" if o[4] == "PENDING" else rng.choice(["RETURNED", "CANCELLED"])
        upd[9] = iso(datetime.fromisoformat(o[9]) + timedelta(days=rng.randint(3, 12)))
        upd[10] = LOADED_LATE
        late_orders.append(upd)

    orders.sort(key=lambda r: (r[0], r[9]))
    lines.sort(key=lambda r: (r[0], r[1]))
    late_orders.sort(key=lambda r: (r[0], r[9]))
    late_lines.sort(key=lambda r: (r[0], r[1]))
    fx_rows = sorted((k[0], k[1], v) for k, v in fx.items())
    return {
        "regions": regions, "stores": store_rows, "products": product_rows, "customers": all_customers,
        "orders": orders, "order_lines": lines, "orders_late": late_orders, "order_lines_late": late_lines,
        "fx_rates": fx_rows,
    }


SCHEMA = {
    "regions": [("region_id", "INT", "INT"), ("region_name", "VARCHAR(50)", "NVARCHAR(50)")],
    "stores": [("store_code", "VARCHAR(10)", "VARCHAR(10)"), ("store_name", "VARCHAR(100)", "NVARCHAR(100)"),
               ("city", "VARCHAR(50)", "NVARCHAR(50)"), ("country", "VARCHAR(50)", "NVARCHAR(50)"),
               ("region_id", "INT", "INT"), ("currency", "CHAR(3)", "CHAR(3)")],
    "products": [("product_code", "VARCHAR(10)", "VARCHAR(10)"), ("product_name", "VARCHAR(100)", "NVARCHAR(100)"),
                 ("category", "VARCHAR(50)", "NVARCHAR(50)"), ("list_price_usd", "NUMERIC(10,2)", "DECIMAL(10,2)"),
                 ("launched_on", "DATE", "DATE")],
    "customers": [("customer_id", "VARCHAR(12)", "VARCHAR(12)"), ("first_name", "VARCHAR(50)", "NVARCHAR(50)"),
                  ("last_name", "VARCHAR(50)", "NVARCHAR(50)"), ("email", "VARCHAR(120)", "NVARCHAR(120)"),
                  ("city", "VARCHAR(50)", "NVARCHAR(50)"), ("country", "VARCHAR(50)", "NVARCHAR(50)"),
                  ("segment", "VARCHAR(20)", "NVARCHAR(20)"), ("created_at", "TIMESTAMP", "DATETIME2(0)"),
                  ("modified_at", "TIMESTAMP", "DATETIME2(0)")],
    "orders": [("order_id", "VARCHAR(12)", "VARCHAR(12)"), ("customer_id", "VARCHAR(12)", "VARCHAR(12)"),
               ("store_code", "VARCHAR(10)", "VARCHAR(10)"), ("order_ts", "TIMESTAMP", "DATETIME2(0)"),
               ("status", "VARCHAR(12)", "VARCHAR(12)"), ("currency", "CHAR(3)", "CHAR(3)"),
               ("order_total", "NUMERIC(18,2)", "DECIMAL(18,2)"), ("shipped_at", "TIMESTAMP", "DATETIME2(0)"),
               ("delivered_at", "TIMESTAMP", "DATETIME2(0)"), ("modified_at", "TIMESTAMP", "DATETIME2(0)"),
               ("loaded_at", "TIMESTAMP", "DATETIME2(0)")],
    "order_lines": [("order_id", "VARCHAR(12)", "VARCHAR(12)"), ("line_no", "INT", "INT"),
                    ("product_code", "VARCHAR(10)", "VARCHAR(10)"), ("quantity", "INT", "INT"),
                    ("unit_price", "NUMERIC(18,2)", "DECIMAL(18,2)"), ("discount_rate", "NUMERIC(5,2)", "DECIMAL(5,2)"),
                    ("loaded_at", "TIMESTAMP", "DATETIME2(0)")],
    "fx_rates": [("currency", "CHAR(3)", "CHAR(3)"), ("rate_month", "DATE", "DATE"),
                 ("usd_per_unit", "NUMERIC(18,8)", "DECIMAL(18,8)")],
}
NUMERIC = {"INT", "NUMERIC(10,2)", "NUMERIC(18,2)", "NUMERIC(5,2)", "NUMERIC(18,8)"}
LATE = {"orders_late": "orders", "order_lines_late": "order_lines"}


def sql_literal(v, col, dialect):
    if v is None or v == "":
        return "NULL"
    if col[1] in NUMERIC:
        return str(v)
    s = str(v).replace("'", "''")
    if dialect == "sqlserver" and col[2].startswith("NVARCHAR"):
        return "N'%s'" % s
    return "'%s'" % s


def write_sql(path, data, dialect, tables):
    idx = 1 if dialect == "postgres" else 2
    out = []
    out.append("-- BIWA practice orders dataset (Zuvara Retail Group, invented data).")
    out.append("-- Generated by generate.py. %s. Safe to run more than once: it drops and recreates the tables." %
               ("PostgreSQL" if dialect == "postgres" else "SQL Server / Azure SQL"))
    out.append("-- No primary or foreign keys on purpose: the raw data has duplicates and orphans to find.")
    sep = ";" if dialect == "postgres" else ";\nGO"
    for t in tables:
        base = LATE.get(t, t)
        cols = SCHEMA[base]
        out.append("DROP TABLE IF EXISTS %s%s" % (t, sep))
        out.append("CREATE TABLE %s (\n  %s\n)%s" % (t, ",\n  ".join("%s %s" % (c[0], c[idx]) for c in cols), sep))
    for t in tables:
        base = LATE.get(t, t)
        cols = SCHEMA[base]
        rows = data[t]
        names = ", ".join(c[0] for c in cols)
        chunk = 500 if dialect == "postgres" else 900  # SQL Server allows 1,000 rows per VALUES
        for i in range(0, len(rows), chunk):
            vals = []
            for r in rows[i:i + chunk]:
                vals.append("(" + ", ".join(sql_literal(v, c, dialect) for v, c in zip(r, cols)) + ")")
            out.append("INSERT INTO %s (%s) VALUES\n%s%s" % (t, names, ",\n".join(vals), sep))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--customers", type=int, default=1200)
    ap.add_argument("--orders", type=int, default=5000)
    ap.add_argument("--out", default=HERE, help="folder to write data/ and sql/ into (default: this repository)")
    a = ap.parse_args()
    data = build(a.seed, a.customers, a.orders)
    day1 = ["regions", "stores", "products", "customers", "orders", "order_lines", "fx_rates"]
    for t in day1:
        write_csv(os.path.join(a.out, "data", t + ".csv"), [c[0] for c in SCHEMA[t]], data[t])
    for t in LATE:
        write_csv(os.path.join(a.out, "data", "late", t.replace("_late", "") + ".csv"),
                  [c[0] for c in SCHEMA[LATE[t]]], data[t])
    for d in ("postgres", "sqlserver"):
        write_sql(os.path.join(a.out, "sql", d, "01_create_and_load.sql"), data, d, day1)
        write_sql(os.path.join(a.out, "sql", d, "02_late_arrivals.sql"), data, d, list(LATE))
    for t in day1 + list(LATE):
        print("%-18s %6d rows" % (t, len(data[t])))


if __name__ == "__main__":
    main()
