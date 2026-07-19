"""
generate_raw_data.py
---------------------
Generates a realistic, intentionally 'dirty' retail e-commerce dataset
(raw_customers.csv, raw_products.csv, raw_orders.csv) to simulate data
exported from a real operational system.

This script is only used ONCE to create the raw/ data. In a real company
this raw data would come from production databases, POS systems, etc.
It exists here purely so the project is fully reproducible from scratch.

Run:
    python scripts/generate_raw_data.py
"""

import random
import numpy as np
import pandas as pd
from faker import Faker
from datetime import datetime, timedelta
import os

random.seed(42)
np.random.seed(42)
fake = Faker()
Faker.seed(42)

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

N_CUSTOMERS = 800
N_PRODUCTS = 120
N_ORDERS = 6000

REGIONS = ["West", "East", "North", "South", "Central", "west", "EAST", " North", "Northh", ""]
CLEAN_REGIONS = ["West", "East", "North", "South", "Central"]
CATEGORIES = ["Electronics", "Furniture", "Clothing", "Groceries", "Sports",
              "electronics", "Furniture ", " Clothing", "GROCERIES", "Sprts"]
CLEAN_CATEGORIES = ["Electronics", "Furniture", "Clothing", "Groceries", "Sports"]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SHIP_MODES = ["Standard Class", "First Class", "Second Class", "Same Day"]
CURRENCIES = ["USD", "usd", "US$", "$", "NPR"]

# ---------------------------------------------------------------------------
# 1. CUSTOMERS
# ---------------------------------------------------------------------------
customers = []
for i in range(1, N_CUSTOMERS + 1):
    cust_id = f"CUST-{i:05d}"
    # inject some invalid / duplicate / malformed customer IDs
    if random.random() < 0.02:
        cust_id = f"cust_{i}"
    name = fake.name()
    email = fake.email()
    if random.random() < 0.05:
        email = None  # missing email
    region = random.choice(REGIONS)
    segment = random.choice(SEGMENTS)
    signup_date = fake.date_between(start_date="-4y", end_date="today")
    if random.random() < 0.03:
        signup_date = "31/02/2023"  # invalid date string
    customers.append({
        "customer_id": cust_id,
        "customer_name": name if random.random() > 0.02 else f"  {name.upper()}  ",
        "email": email,
        "region": region,
        "segment": segment,
        "signup_date": signup_date,
    })

# inject duplicate customer rows
customers += random.sample(customers, 25)
customers_df = pd.DataFrame(customers)
customers_df.to_csv(os.path.join(RAW_DIR, "raw_customers.csv"), index=False)

# ---------------------------------------------------------------------------
# 2. PRODUCTS
# ---------------------------------------------------------------------------
products = []
for i in range(1, N_PRODUCTS + 1):
    prod_id = f"PROD-{i:04d}"
    category = random.choice(CATEGORIES)
    base_price = round(np.random.uniform(5, 900), 2)
    cost = round(base_price * np.random.uniform(0.4, 0.75), 2)
    product_name = f"{fake.word().capitalize()} {category.strip().capitalize()} Item {i}"
    if random.random() < 0.04:
        base_price = -abs(base_price)  # invalid negative price
    if random.random() < 0.03:
        base_price = None  # missing price
    products.append({
        "product_id": prod_id,
        "product_name": product_name if random.random() > 0.03 else f"{product_name}   ",
        "category": category,
        "unit_price": base_price,
        "unit_cost": cost,
    })

products_df = pd.DataFrame(products)
products_df.to_csv(os.path.join(RAW_DIR, "raw_products.csv"), index=False)

# ---------------------------------------------------------------------------
# 3. ORDERS  (the fact-ish transactional table, deliberately messy)
# ---------------------------------------------------------------------------
customer_ids = customers_df["customer_id"].tolist()
product_ids = products_df["product_id"].tolist()

start = datetime(2022, 1, 1)
end = datetime(2025, 12, 31)

orders = []
for i in range(1, N_ORDERS + 1):
    order_id = f"ORD-{i:06d}"
    cust_id = random.choice(customer_ids)
    if random.random() < 0.02:
        cust_id = f"CUST-{random.randint(90000, 99999)}"  # invalid FK, no matching customer
    prod_id = random.choice(product_ids)
    order_date = start + timedelta(days=random.randint(0, (end - start).days))
    ship_days = random.randint(0, 12)
    ship_date = order_date + timedelta(days=ship_days)

    order_date_str = order_date.strftime("%Y-%m-%d")
    if random.random() < 0.05:
        order_date_str = order_date.strftime("%d-%m-%Y")  # inconsistent format
    if random.random() < 0.01:
        order_date_str = "0000-00-00"  # corrupt date

    quantity = random.randint(1, 8)
    if random.random() < 0.03:
        quantity = -quantity  # negative quantity (return/entry error)
    if random.random() < 0.01:
        quantity = 0

    discount = round(random.choice([0, 0, 0, 0.05, 0.1, 0.15, 0.2, 0.3]), 2)
    currency = random.choice(CURRENCIES)
    ship_mode = random.choice(SHIP_MODES)

    row_price = products_df.loc[products_df.product_id == prod_id, "unit_price"].values[0]

    orders.append({
        "order_id": order_id,
        "customer_id": cust_id,
        "product_id": prod_id,
        "order_date": order_date_str,
        "ship_date": ship_date.strftime("%Y-%m-%d") if random.random() > 0.02 else None,
        "quantity": quantity,
        "unit_price": row_price,
        "discount": discount,
        "currency": currency,
        "ship_mode": ship_mode if random.random() > 0.02 else ship_mode.lower(),
    })

orders_df = pd.DataFrame(orders)
# inject duplicate order rows
orders_df = pd.concat([orders_df, orders_df.sample(60, random_state=1)], ignore_index=True)
# inject fully null rows
blank_rows = pd.DataFrame([{c: None for c in orders_df.columns} for _ in range(10)])
orders_df = pd.concat([orders_df, blank_rows], ignore_index=True)
orders_df.to_csv(os.path.join(RAW_DIR, "raw_orders.csv"), index=False)

print("Raw data generated:")
print(f"  raw_customers.csv -> {len(customers_df)} rows")
print(f"  raw_products.csv  -> {len(products_df)} rows")
print(f"  raw_orders.csv    -> {len(orders_df)} rows")
