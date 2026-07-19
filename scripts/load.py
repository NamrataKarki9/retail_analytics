"""
load.py
-------
LOAD stage of the ETL pipeline.

Builds the star-schema warehouse (dim_customer, dim_product, dim_region,
dim_date, fact_sales) from the cleaned DataFrames produced by transform.py,
and loads it into the analytics database defined by database/warehouse.sql.
"""

import pandas as pd
from sqlalchemy import create_engine, text

from config import SQLALCHEMY_DATABASE_URL, DATABASE_DIR, DATA_PROCESSED_DIR, get_logger

logger = get_logger("load")


def get_engine():
    return create_engine(SQLALCHEMY_DATABASE_URL)


def create_warehouse_schema(engine) -> None:
    schema_path = DATABASE_DIR / "warehouse.sql"
    logger.info(f"Creating warehouse schema from {schema_path}")
    sql_script = schema_path.read_text()
    with engine.begin() as conn:
        for statement in sql_script.split(";"):
            statement = statement.strip()
            if statement:
                conn.execute(text(statement))
    logger.info("Warehouse schema created successfully.")


def build_dim_date(min_date, max_date) -> pd.DataFrame:
    dates = pd.date_range(min_date, max_date, freq="D")
    dim = pd.DataFrame({"full_date": dates})
    dim["date_key"] = dim["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim["day"] = dim["full_date"].dt.day
    dim["week"] = dim["full_date"].dt.isocalendar().week.astype(int)
    dim["month"] = dim["full_date"].dt.month
    dim["month_name"] = dim["full_date"].dt.strftime("%B")
    dim["quarter"] = dim["full_date"].dt.quarter
    dim["year"] = dim["full_date"].dt.year
    dim["is_weekend"] = dim["full_date"].dt.dayofweek.isin([5, 6]).astype(int)
    return dim[["date_key", "full_date", "day", "week", "month", "month_name",
                "quarter", "year", "is_weekend"]]


def run_load(clean: dict) -> None:
    engine = get_engine()
    create_warehouse_schema(engine)

    customers = clean["customers"]
    products = clean["products"]
    orders = clean["orders"]

    # ---------------- dim_customer ----------------
    dim_customer = customers.rename(columns={})[
        ["customer_id", "customer_name", "email", "segment", "region", "signup_date"]
    ].copy()
    dim_customer.to_sql("dim_customer", engine, if_exists="append", index=False)
    logger.info(f"Loaded {len(dim_customer)} rows into dim_customer")

    # ---------------- dim_product ----------------
    dim_product = products[["product_id", "product_name", "category", "unit_price", "unit_cost"]].copy()
    dim_product.to_sql("dim_product", engine, if_exists="append", index=False)
    logger.info(f"Loaded {len(dim_product)} rows into dim_product")

    # ---------------- dim_region ----------------
    dim_region = pd.DataFrame({"region_name": customers["region"].dropna().unique()})
    dim_region.to_sql("dim_region", engine, if_exists="append", index=False)
    logger.info(f"Loaded {len(dim_region)} rows into dim_region")

    # ---------------- dim_date ----------------
    min_date = min(orders["order_date"].min(), orders["ship_date"].min())
    max_date = max(orders["order_date"].max(), orders["ship_date"].max())
    dim_date = build_dim_date(min_date, max_date)
    dim_date.to_sql("dim_date", engine, if_exists="append", index=False)
    logger.info(f"Loaded {len(dim_date)} rows into dim_date")

    # ---------------- lookups for fact table ----------------
    cust_lookup = pd.read_sql("SELECT customer_key, customer_id, region FROM dim_customer", engine)
    prod_lookup = pd.read_sql("SELECT product_key, product_id FROM dim_product", engine)
    region_lookup = pd.read_sql("SELECT region_key, region_name FROM dim_region", engine)

    fact = orders.merge(cust_lookup, on="customer_id", how="inner")
    fact = fact.merge(prod_lookup, on="product_id", how="inner")
    fact = fact.merge(region_lookup, left_on="region", right_on="region_name", how="inner")

    fact["order_date_key"] = fact["order_date"].dt.strftime("%Y%m%d").astype(int)
    fact["ship_date_key"] = fact["ship_date"].dt.strftime("%Y%m%d").astype(int)

    fact_sales = fact[[
        "order_id", "customer_key", "product_key", "region_key",
        "order_date_key", "ship_date_key", "quantity", "unit_price",
        "unit_cost", "discount", "revenue", "profit", "profit_margin_pct",
        "shipping_days", "ship_mode",
    ]].rename(columns={"discount": "discount_pct"})

    fact_sales.to_sql("fact_sales", engine, if_exists="append", index=False)
    logger.info(f"Loaded {len(fact_sales)} rows into fact_sales")

    fact_sales.to_csv(DATA_PROCESSED_DIR / "fact_sales.csv", index=False)
    logger.info("LOAD stage complete.")


if __name__ == "__main__":
    from extract import run_extract
    from transform import run_transform
    raw = run_extract()
    clean = run_transform(raw)
    run_load(clean)
