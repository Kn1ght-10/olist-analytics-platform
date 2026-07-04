"""Seeded synthetic sample of the Olist Brazilian e-commerce dataset.

Faithful to the real schema (8 tables) and its key statistical properties:
skewed state distribution, ~8% late deliveries, review scores correlated
with delivery lateness, lognormal prices, credit-card-dominant payments,
seasonal + growing order volume.

Used by CI and local dev so the pipeline runs with zero credentials.
For the real dataset run scripts/download_data.py instead - the pipeline
is identical either way.
"""
import argparse
import hashlib
import os
import numpy as np
import pandas as pd

STATES = ["SP","RJ","MG","RS","PR","SC","BA","DF","ES","GO","PE","CE","PA","MT","MA","MS","PB","PI","RN","AL","SE","TO","RO","AM","AC","AP","RR"]
STATE_W = np.array([0.42,0.13,0.12,0.055,0.05,0.037,0.034,0.021,0.020,0.020,0.016,0.013,0.010,0.009,0.007,0.007,0.005,0.005,0.005,0.004,0.003,0.003,0.003,0.002,0.001,0.001,0.001])
STATE_W = STATE_W / STATE_W.sum()
CATS = ["cama_mesa_banho","beleza_saude","esporte_lazer","moveis_decoracao","informatica_acessorios",
        "utilidades_domesticas","relogios_presentes","telefonia","ferramentas_jardim","automotivo",
        "brinquedos","cool_stuff","perfumaria","bebes","eletronicos","papelaria","fashion_bolsas_e_acessorios",
        "pet_shop","moveis_escritorio","consoles_games"]
CATS_EN = ["bed_bath_table","health_beauty","sports_leisure","furniture_decor","computers_accessories",
           "housewares","watches_gifts","telephony","garden_tools","auto",
           "toys","cool_stuff","perfumery","baby","electronics","stationery","fashion_bags_accessories",
           "pet_shop","office_furniture","consoles_games"]
CAT_W = np.array([0.115,0.10,0.09,0.085,0.08,0.07,0.062,0.047,0.045,0.044,0.042,0.039,0.035,0.031,0.028,0.026,0.021,0.020,0.018,0.012])
CAT_W = CAT_W / CAT_W.sum()
PAY_TYPES = ["credit_card","boleto","voucher","debit_card"]
PAY_W = [0.739,0.19,0.055,0.016]

def _hex_ids(rng, n, salt):
    """Deterministic 32-char hex ids."""
    base = rng.integers(0, 2**63 - 1, size=n, dtype=np.int64)
    return [hashlib.md5(f"{salt}-{b}-{i}".encode()).hexdigest() for i, b in enumerate(base)]

def generate(n_orders: int, seed: int = 42):
    rng = np.random.default_rng(seed)

    # --- customers: ~5.4% of unique customers purchase more than once ---
    n_unique = int(n_orders * 0.95)
    unique_ids = _hex_ids(rng, n_unique, "cu")
    repeat_extra = n_orders - n_unique
    repeat_pool = rng.choice(n_unique, size=repeat_extra, replace=True,
                             p=(np.arange(n_unique, 0, -1) / np.arange(n_unique, 0, -1).sum()))
    owner_idx = np.concatenate([np.arange(n_unique), repeat_pool])
    rng.shuffle(owner_idx)

    cust_state = rng.choice(STATES, size=n_orders, p=STATE_W)
    customers = pd.DataFrame({
        "customer_id": _hex_ids(rng, n_orders, "c"),          # one per order, like real Olist
        "customer_unique_id": [unique_ids[i] for i in owner_idx],
        "customer_zip_code_prefix": rng.integers(1000, 99999, n_orders),
        "customer_city": pd.Series(cust_state).map(lambda s: f"cidade_{s.lower()}"),
        "customer_state": cust_state,
    })

    # --- orders: 30 months, growth + weekly seasonality + Nov spike ---
    start = np.datetime64("2024-01-01")
    days = 912  # ~30 months
    day_idx = np.arange(days)
    trend = np.linspace(0.55, 1.45, days)
    dow = np.tile([1.06,1.10,1.08,1.05,0.98,0.82,0.91], days // 7 + 1)[:days]
    month = ((day_idx // 30) % 12)
    nov_spike = np.where(month == 10, 1.6, 1.0)
    p_day = trend * dow * nov_spike
    p_day = p_day / p_day.sum()
    order_day = rng.choice(day_idx, size=n_orders, p=p_day)
    secs = rng.integers(8 * 3600, 23 * 3600, n_orders)
    purchase_ts = start + order_day.astype("timedelta64[D]") + secs.astype("timedelta64[s]")

    status = rng.choice(["delivered","shipped","canceled","invoiced","processing","unavailable"],
                        size=n_orders, p=[0.971,0.011,0.006,0.004,0.004,0.004])
    approved_ts = purchase_ts + rng.integers(600, 86400, n_orders).astype("timedelta64[s]")
    carrier_ts = approved_ts + rng.integers(1, 6 * 86400, n_orders).astype("timedelta64[s]")
    est_days = rng.integers(15, 35, n_orders)
    estimated_ts = (purchase_ts.astype("datetime64[D]") + est_days.astype("timedelta64[D]")).astype("datetime64[s]")

    # ~8% of delivered orders arrive after the estimate; delays are heavy-tailed
    late = rng.random(n_orders) < 0.082
    early_by = rng.gamma(3.5, 3.0, n_orders)          # days early
    late_by = rng.gamma(2.0, 5.0, n_orders) + 1.0     # days late
    delta_days = np.where(late, late_by, -early_by)
    total_days = np.clip(est_days + delta_days, 2.0, None)  # physical floor: >= 2 days to deliver
    delivered_ts = (purchase_ts + (total_days * 86400).astype("timedelta64[s]"))
    not_delivered = status != "delivered"
    delivered = pd.Series(delivered_ts)
    delivered[not_delivered] = pd.NaT
    carrier = pd.Series(carrier_ts)
    carrier[np.isin(status, ["invoiced","processing","unavailable","canceled"])] = pd.NaT

    order_ids = _hex_ids(rng, n_orders, "o")
    orders = pd.DataFrame({
        "order_id": order_ids,
        "customer_id": customers["customer_id"],
        "order_status": status,
        "order_purchase_timestamp": purchase_ts,
        "order_approved_at": approved_ts,
        "order_delivered_carrier_date": carrier,
        "order_delivered_customer_date": delivered,
        "order_estimated_delivery_date": estimated_ts,
    })

    # --- products & sellers ---
    n_products, n_sellers = 2400, 620
    prod_cat_idx = rng.choice(len(CATS), size=n_products, p=CAT_W)
    products = pd.DataFrame({
        "product_id": _hex_ids(rng, n_products, "p"),
        "product_category_name": [CATS[i] for i in prod_cat_idx],
        "product_name_lenght": rng.integers(20, 65, n_products).astype(float),
        "product_description_lenght": rng.integers(100, 2500, n_products).astype(float),
        "product_photos_qty": rng.integers(1, 7, n_products).astype(float),
        "product_weight_g": np.round(rng.gamma(2.0, 900.0, n_products)),
        "product_length_cm": rng.integers(10, 60, n_products).astype(float),
        "product_height_cm": rng.integers(5, 40, n_products).astype(float),
        "product_width_cm": rng.integers(10, 45, n_products).astype(float),
    })
    products.loc[rng.choice(n_products, 25, replace=False), "product_category_name"] = None
    seller_state = rng.choice(STATES, size=n_sellers, p=STATE_W)
    sellers = pd.DataFrame({
        "seller_id": _hex_ids(rng, n_sellers, "s"),
        "seller_zip_code_prefix": rng.integers(1000, 99999, n_sellers),
        "seller_city": pd.Series(seller_state).map(lambda s: f"cidade_{s.lower()}"),
        "seller_state": seller_state,
    })

    # --- order items: 1-5 per order, skewed to 1 ---
    n_items_per = rng.choice([1,2,3,4,5], size=n_orders, p=[0.878,0.082,0.025,0.010,0.005])
    item_order_idx = np.repeat(np.arange(n_orders), n_items_per)
    n_items = len(item_order_idx)
    prod_idx = rng.choice(n_products, size=n_items)
    # category price multipliers make expensive categories expensive
    cat_mult = {i: m for i, m in enumerate(rng.uniform(0.6, 2.4, len(CATS)))}
    base_price = rng.lognormal(4.05, 0.72, n_items)
    price = np.round(base_price * np.array([cat_mult[prod_cat_idx[p]] for p in prod_idx]), 2)
    price = np.clip(price, 3.9, 6735.0)
    freight = np.round(np.clip(rng.gamma(3.2, 6.2, n_items), 0.0, 410.0), 2)
    ship_limit = pd.Series(approved_ts[item_order_idx] + np.timedelta64(4, "D"))
    order_items = pd.DataFrame({
        "order_id": [order_ids[i] for i in item_order_idx],
        "order_item_id": np.concatenate([np.arange(1, k + 1) for k in n_items_per]),
        "product_id": products["product_id"].values[prod_idx],
        "seller_id": sellers["seller_id"].values[rng.choice(n_sellers, size=n_items)],
        "shipping_limit_date": ship_limit,
        "price": price,
        "freight_value": freight,
    })

    # --- payments: total = items + freight, split for some orders ---
    order_total = order_items.groupby("order_id", sort=False)[["price","freight_value"]].sum().sum(axis=1)
    order_total = order_total.reindex(order_ids).fillna(0.0)
    pay_type = rng.choice(PAY_TYPES, size=n_orders, p=PAY_W)
    installments = np.where(pay_type == "credit_card", rng.choice([1,2,3,4,5,6,8,10], size=n_orders, p=[0.51,0.12,0.10,0.07,0.05,0.05,0.06,0.04]), 1)
    order_payments = pd.DataFrame({
        "order_id": order_ids,
        "payment_sequential": 1,
        "payment_type": pay_type,
        "payment_installments": installments,
        "payment_value": np.round(order_total.values, 2),
    })

    # --- reviews: score correlated with lateness (the key business signal) ---
    has_review = rng.random(n_orders) < 0.988
    is_late_delivered = late & (status == "delivered")
    p_ontime = np.array([0.065,0.033,0.086,0.192,0.624])
    p_late = np.array([0.452,0.146,0.152,0.101,0.149])
    scores = np.where(is_late_delivered,
                      rng.choice([1,2,3,4,5], size=n_orders, p=p_late),
                      rng.choice([1,2,3,4,5], size=n_orders, p=p_ontime))
    creation = pd.Series(delivered).fillna(pd.Series(estimated_ts)) + pd.to_timedelta(rng.integers(1, 4, n_orders), unit="D")
    order_reviews = pd.DataFrame({
        "review_id": _hex_ids(rng, n_orders, "r"),
        "order_id": order_ids,
        "review_score": scores,
        "review_comment_title": None,
        "review_comment_message": None,
        "review_creation_date": creation,
        "review_answer_timestamp": creation + pd.to_timedelta(rng.integers(1, 72, n_orders), unit="h"),
    })[has_review]

    translation = pd.DataFrame({"product_category_name": CATS, "product_category_name_english": CATS_EN})
    return {
        "olist_customers_dataset": customers,
        "olist_orders_dataset": orders,
        "olist_order_items_dataset": order_items,
        "olist_order_payments_dataset": order_payments,
        "olist_order_reviews_dataset": order_reviews,
        "olist_products_dataset": products,
        "olist_sellers_dataset": sellers,
        "product_category_name_translation": translation,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", type=int, default=100000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    tables = generate(args.orders, args.seed)
    for name, df in tables.items():
        path = os.path.join(args.out, f"{name}.csv")
        df.to_csv(path, index=False)
        print(f"wrote {path}  ({len(df):,} rows)")

if __name__ == "__main__":
    main()
