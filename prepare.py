"""Download Olist and turn six CSV files into one order table."""

import sqlite3
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile

import pandas as pd

URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
ZIP = Path("cache/olist.zip")


def prepare():
    ZIP.parent.mkdir(exist_ok=True)
    if not ZIP.exists():
        urlretrieve(URL, ZIP)
    with ZipFile(ZIP) as z, sqlite3.connect(":memory:") as db:
        for table in [
            "orders",
            "customers",
            "order_items",
            "products",
            "sellers",
            "order_reviews",
        ]:
            with z.open(f"olist_{table}_dataset.csv") as f:
                pd.read_csv(f).to_sql(table, db, index=False)
        d = pd.read_sql_query(Path("orders.sql").read_text(), db)
    if not d.order_id.is_unique:
        raise ValueError("An order appeared twice")
    d.to_csv("cache/orders.csv", index=False)
    d.sample(50, random_state=7).drop(columns=["seller", "order_id"]).to_csv(
        "data/example.csv", index=False
    )
    return d


if __name__ == "__main__":
    print(prepare().shape)
