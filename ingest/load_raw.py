"""Load raw Olist CSVs into a DuckDB `raw` schema with light validation."""
import argparse
import os
import sys
import duckdb

TABLES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

REQUIRED_COLS = {
    "orders": {"order_id", "customer_id", "order_status", "order_purchase_timestamp"},
    "order_items": {"order_id", "product_id", "seller_id", "price", "freight_value"},
    "customers": {"customer_id", "customer_unique_id", "customer_state"},
    "order_reviews": {"review_id", "order_id", "review_score"},
}

def main(raw_dir: str, db_path: str) -> None:
    missing = [f for f in TABLES.values() if not os.path.exists(os.path.join(raw_dir, f))]
    if missing:
        sys.exit(f"Missing raw files {missing} - run `make sample-data` or `make real-data` first.")
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table, fname in TABLES.items():
        path = os.path.join(raw_dir, fname)
        con.execute(f"CREATE OR REPLACE TABLE raw.{table} AS SELECT * FROM read_csv_auto('{path}', header=true)")
        cols = {r[0] for r in con.execute(f"DESCRIBE raw.{table}").fetchall()}
        need = REQUIRED_COLS.get(table, set())
        if not need.issubset(cols):
            sys.exit(f"raw.{table} missing required columns: {need - cols}")
        n = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
        print(f"raw.{table:<22} {n:>10,} rows")
    con.close()
    print(f"loaded -> {db_path}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default="data/raw")
    ap.add_argument("--db", default="data/olist.duckdb")
    args = ap.parse_args()
    main(args.raw_dir, args.db)
