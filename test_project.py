import sqlite3
from pathlib import Path

import nbformat
import pandas as pd
from delivery import FEATURES, flags, split


def test_saved_walkthrough():
    book = nbformat.read("analysis.ipynb", as_version=4)
    nbformat.validate(book)
    outputs = []
    for cell in book.cells:
        if cell.cell_type == "code":
            compile(cell.source, "analysis.ipynb", "exec")
            assert cell.execution_count
            outputs.extend(cell.outputs)
    assert all(o.output_type != "error" for o in outputs)
    assert any("image/png" in o.get("data", {}) for o in outputs)
    assert any(Path("reports").glob("*.png"))


def test_sql_keeps_one_order_with_two_reviews_and_two_items():
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
        CREATE TABLE orders(order_id,customer_id,order_status,order_approved_at,order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date);
        INSERT INTO orders VALUES(1,7,'delivered','2018-01-01','2018-01-02','2018-01-03','2018-01-04');
        CREATE TABLE customers(customer_id,customer_state);
        INSERT INTO customers VALUES(7,'MA');
        CREATE TABLE order_items(order_id,seller_id,product_id,price,freight_value);
        INSERT INTO order_items VALUES(1,2,3,10,1),(1,2,3,20,2);
        CREATE TABLE products(product_id,product_weight_g);
        INSERT INTO products VALUES(3,250);
        CREATE TABLE sellers(seller_id,seller_state);
        INSERT INTO sellers VALUES(2,'SP');
        CREATE TABLE order_reviews(order_id,review_score);
        INSERT INTO order_reviews VALUES(1,3),(1,5);
        """)
        result = pd.read_sql_query(Path("orders.sql").read_text(), db)
    assert len(result) == 1
    assert result.loc[
        0, ["items", "amount", "shipping", "kilos", "stars"]
    ].tolist() == [2, 30, 3, 0.5, 4]


def test_only_available_outcomes_used():
    d = pd.DataFrame(
        dict(
            approved=pd.to_datetime(
                ["2018-03-02", "2018-03-27", "2018-05-24", "2018-05-27", "2018-07-03"]
            ),
            delivered=pd.to_datetime(
                ["2018-03-09", "2018-04-02", "2018-06-21", "2018-07-04", "2018-07-22"]
            ),
        )
    )
    assert [part.index.tolist() for part in split(d)] == [[0], [2], [4]]
    assert not set(FEATURES) & {"delivered", "stars", "late", "seller", "order_id"}


def test_daily_limit_and_tie_order():
    assert flags([1] * 11 + [2] * 3, [3] * 11 + [1, 2, 1]).loc[
        lambda s: s
    ].index.tolist() == [0, 1, 12]


def test_equal_review_capacity():
    d = pd.read_csv("reports/test.csv")
    assert d.alerts.nunique() == 1 and d.orders.nunique() == 1
    assert (d.found / d.late - d.recall).abs().max() < 1e-10
    for f in ["states", "months"]:
        assert pd.read_csv("reports/" + f + ".csv").orders.sum() == 95082
