# BIWA practice orders dataset

A realistic operational orders dataset for the BIWA Technology Academy COURSE. It is set in the same world as the Global Retail Lakehouse capstone: **Zuvara Retail Group**, an invented retailer with stores in Nigeria, the United Arab Emirates, Canada and the United States. Beginners and advanced students work on the same company, so what you learn in SQL carries straight into the capstone.

**All data is invented.** Every person, email address and order was made up by `generate.py`. Email addresses use the reserved `example.com`, `example.net` and `example.org` domains, which never reach a real inbox. No employer or customer data is used anywhere.

## Get it

```bash
git clone https://github.com/Biwa-Technology/biwa-practice-data.git
cd biwa-practice-data
```

Then load it in whichever way suits you:

| You use | Run |
| --- | --- |
| PostgreSQL (Mac, Linux, Windows) | `psql -d practice -f sql/postgres/01_create_and_load.sql` |
| SQL Server or Azure SQL (Windows) | open `sql/sqlserver/01_create_and_load.sql` in SSMS or Azure Data Studio and run it |
| Excel, Python, DuckDB or anything else | read the CSV files in `data/` |

Both scripts drop and recreate the tables, so you can run them again at any time to get back to a clean start.

The **late-arriving batch** is separate on purpose. Load it only when a task asks you to:

| You use | Run |
| --- | --- |
| PostgreSQL | `psql -d practice -f sql/postgres/02_late_arrivals.sql` |
| SQL Server | run `sql/sqlserver/02_late_arrivals.sql` |
| CSV | `data/late/orders.csv` and `data/late/order_lines.csv` |

## The tables

| Table | One row is | Key columns |
| --- | --- | --- |
| `regions` | a sales region | `region_id` |
| `stores` | a store, with its country and the currency it sells in | `store_code` |
| `products` | a product, with its list price in US dollars | `product_code` |
| `customers` | a customer record (not always a unique person: see below) | `customer_id` |
| `orders` | an order header: who, where, when, status and the order total in the store's currency | `order_id` |
| `order_lines` | one product on one order | `order_id`, `line_no` |
| `fx_rates` | US dollars per unit of a currency, for one month | `currency`, `rate_month` |
| `orders_late`, `order_lines_late` | the batch that arrived a week later (loaded by `02_late_arrivals.sql`) | as above |

Orders run from 1 July to 31 December 2026. `order_total` and `unit_price` are in the store's local currency (NGN, AED, CAD or USD); use `fx_rates` to convert to US dollars. `loaded_at` says when a row reached the database, which is not the same as when the order happened.

The tables have **no primary or foreign keys on purpose**. Real operational data is not always clean, and finding out what is wrong is part of the work.

## What you will find in it

Like real company data, this dataset has problems. Nobody will tell you where each one is; part of every task is to find them, decide what to do, and explain why in your README.

- **Missing values.** Some orders have no customer (walk-in sales). Some order lines have no discount recorded, and a few have no product. Some shipped orders have no delivery date. Some customers have no city or segment.
- **Duplicates.** The same person can appear as more than one customer record, with small differences in the email, such as capital letters or stray spaces. Some order lines were loaded twice.
- **Records that point nowhere.** A few orders belong to a customer ID that is not in `customers`.
- **Ties.** Some customers placed two orders at exactly the same minute, and some duplicate customer records share the same `modified_at`. A query that picks "the latest" needs a tiebreaker to give the same answer every run.
- **Late-arriving records.** The late batch holds December orders that only reached the database on 8 January, plus orders sent again with a newer status. The newest `modified_at` is the true state of an order.
- **Header and line grain.** `orders.order_total` is stored once per order. Join it to `order_lines` and sum it, and you will count it once per line.
- **Products never sold**, and several currencies that must be converted before you add money together.

Do not "fix" the files by hand. Write the query that handles each problem, so it keeps working when new data arrives.

## Make your own copy

`generate.py` rebuilds every file. It needs Python 3.9 or later and nothing else.

```bash
python generate.py                                   # the published files (seed 2027)
python generate.py --seed 7 --out my_data            # a different but similar dataset
python generate.py --customers 5000 --orders 40000 --out big_data
```

The same seed always gives the same files. The product, store and exchange-rate lists in `seed/` come from the Zuvara capstone starter kit.

## Used in

- COURSE SQL tasks T5 (window functions) and T6 (deduplication), and later SQL tasks.
- The Advanced track, as a small version of the capstone's head-office data.

Questions about a task go through the **Stuck?** button on the platform, not GitHub issues.

---
BIWA Technology Limited. Free to use for learning.
