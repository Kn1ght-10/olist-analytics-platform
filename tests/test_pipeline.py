"""Unit tests for the sample-data generator and loader contracts."""
import duckdb
import pandas as pd
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scripts.generate_sample_data import generate

@pytest.fixture(scope="module")
def tables():
    return generate(n_orders=4000, seed=7)

def test_deterministic():
    a = generate(500, seed=11)["olist_orders_dataset"]
    b = generate(500, seed=11)["olist_orders_dataset"]
    pd.testing.assert_frame_equal(a, b)

def test_all_tables_present(tables):
    assert len(tables) == 8

def test_order_ids_unique(tables):
    o = tables["olist_orders_dataset"]
    assert o["order_id"].is_unique

def test_items_reference_orders(tables):
    o, oi = tables["olist_orders_dataset"], tables["olist_order_items_dataset"]
    assert set(oi["order_id"]).issubset(set(o["order_id"]))

def test_delivery_never_before_purchase(tables):
    o = tables["olist_orders_dataset"]
    d = o.dropna(subset=["order_delivered_customer_date"])
    delivered = pd.to_datetime(d["order_delivered_customer_date"])
    purchased = pd.to_datetime(d["order_purchase_timestamp"])
    assert (delivered >= purchased).all()

def test_review_scores_in_range(tables):
    r = tables["olist_order_reviews_dataset"]
    assert r["review_score"].between(1, 5).all()

def test_late_reviews_worse_than_ontime(tables):
    """The key business signal must exist in generated data."""
    o = tables["olist_orders_dataset"].merge(tables["olist_order_reviews_dataset"], on="order_id")
    o = o[o["order_status"] == "delivered"].dropna(subset=["order_delivered_customer_date"])
    late = pd.to_datetime(o["order_delivered_customer_date"]) > pd.to_datetime(o["order_estimated_delivery_date"])
    assert o[late]["review_score"].mean() < o[~late]["review_score"].mean() - 0.5

def test_payments_match_item_totals(tables):
    oi, p = tables["olist_order_items_dataset"], tables["olist_order_payments_dataset"]
    totals = oi.groupby("order_id")[["price", "freight_value"]].sum().sum(axis=1)
    merged = p.set_index("order_id")["payment_value"].reindex(totals.index)
    assert ((merged - totals).abs() < 0.05).all()
