"""
Seed Data Generator
---------------------
Populates the SQLite database with synthetic but realistic e-commerce
data: customers with varying signup dates/regions, a small product
catalog, and orders with deliberately varied recency/frequency
patterns so that churn-prediction and RFM segmentation have real
signal to work with (not random noise).

Three customer behavior archetypes are generated:
  - "loyal":   frequent orders, recent activity
  - "churned": several orders early on, then nothing recent
  - "new":     signed up recently, only 1-2 orders so far
"""

import sqlite3
import random
from datetime import date, timedelta

random.seed(42)  # reproducible dataset

DB_PATH = "ecommerce.db"
TODAY = date(2026, 8, 31)

REGIONS = ["North", "South", "East", "West"]
CATEGORIES = ["Electronics", "Apparel", "Home", "Books", "Sports"]

PRODUCTS = [
    ("Wireless Earbuds", "Electronics", 1499.0),
    ("Laptop Stand", "Electronics", 899.0),
    ("Cotton T-Shirt", "Apparel", 499.0),
    ("Running Shoes", "Sports", 2999.0),
    ("Yoga Mat", "Sports", 799.0),
    ("Novel: The Silent Hour", "Books", 349.0),
    ("Ceramic Mug Set", "Home", 599.0),
    ("Desk Lamp", "Home", 1199.0),
    ("Bluetooth Speaker", "Electronics", 2199.0),
    ("Denim Jacket", "Apparel", 1899.0),
]


def build_database():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    with open("schema.sql") as f:
        cur.executescript(f.read())

    # products
    for i, (name, category, price) in enumerate(PRODUCTS, start=1):
        cur.execute(
            "INSERT INTO products VALUES (?, ?, ?, ?)", (i, name, category, price)
        )

    customer_id = 1
    order_id = 1
    order_item_id = 1

    archetypes = ["loyal"] * 30 + ["churned"] * 40 + ["new"] * 30
    random.shuffle(archetypes)

    for archetype in archetypes:
        region = random.choice(REGIONS)

        if archetype == "loyal":
            signup_date = TODAY - timedelta(days=random.randint(200, 700))
            n_orders = random.randint(6, 12)
            order_dates = [
                TODAY - timedelta(days=random.randint(1, 60)) for _ in range(n_orders)
            ]
        elif archetype == "churned":
            signup_date = TODAY - timedelta(days=random.randint(300, 900))
            n_orders = random.randint(3, 8)
            # all activity happened long ago, nothing recent
            order_dates = [
                TODAY - timedelta(days=random.randint(180, 400)) for _ in range(n_orders)
            ]
        else:  # new
            signup_date = TODAY - timedelta(days=random.randint(1, 45))
            n_orders = random.randint(1, 2)
            order_dates = [
                TODAY - timedelta(days=random.randint(0, 30)) for _ in range(n_orders)
            ]

        cur.execute(
            "INSERT INTO customers VALUES (?, ?, ?, ?)",
            (customer_id, f"Customer {customer_id}", signup_date.isoformat(), region),
        )

        for od in order_dates:
            cur.execute(
                "INSERT INTO orders VALUES (?, ?, ?)",
                (order_id, customer_id, od.isoformat()),
            )
            n_items = random.randint(1, 4)
            for _ in range(n_items):
                product_id = random.randint(1, len(PRODUCTS))
                quantity = random.randint(1, 3)
                cur.execute(
                    "INSERT INTO order_items VALUES (?, ?, ?, ?)",
                    (order_item_id, order_id, product_id, quantity),
                )
                order_item_id += 1
            order_id += 1

        customer_id += 1

    conn.commit()
    conn.close()
    print(f"Seeded {customer_id - 1} customers, {order_id - 1} orders, "
          f"{order_item_id - 1} order items into {DB_PATH}")


if __name__ == "__main__":
    build_database()
