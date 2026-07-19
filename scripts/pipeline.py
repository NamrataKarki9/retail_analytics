"""
pipeline.py
-----------
Orchestrates the full ETL pipeline: EXTRACT -> TRANSFORM -> LOAD.

Run:
    python scripts/pipeline.py
"""

import time
import pandas as pd
from sqlalchemy import create_engine

from config import SQLALCHEMY_DATABASE_URL, get_logger
from extract import run_extract
from transform import run_transform
from load import run_load

logger = get_logger("pipeline")


def print_summary():
    engine = create_engine(SQLALCHEMY_DATABASE_URL)
    total_revenue = pd.read_sql("SELECT SUM(revenue) AS r FROM fact_sales", engine)["r"][0]
    total_profit = pd.read_sql("SELECT SUM(profit) AS p FROM fact_sales", engine)["p"][0]
    total_orders = pd.read_sql("SELECT COUNT(DISTINCT order_id) AS o FROM fact_sales", engine)["o"][0]
    total_customers = pd.read_sql("SELECT COUNT(*) AS c FROM dim_customer", engine)["c"][0]
    total_products = pd.read_sql("SELECT COUNT(*) AS p FROM dim_product", engine)["p"][0]

    print("\n" + "=" * 60)
    print(" PIPELINE SUMMARY")
    print("=" * 60)
    print(f" Total Revenue      : ${total_revenue:,.2f}")
    print(f" Total Profit       : ${total_profit:,.2f}")
    print(f" Profit Margin      : {total_profit / total_revenue * 100:.2f}%")
    print(f" Total Orders       : {total_orders:,}")
    print(f" Total Customers    : {total_customers:,}")
    print(f" Total Products     : {total_products:,}")
    print("=" * 60 + "\n")


def main():
    start = time.time()
    logger.info("=" * 60)
    logger.info("STARTING RETAIL ANALYTICS ETL PIPELINE")
    logger.info("=" * 60)

    logger.info("STAGE 1/3: EXTRACT")
    raw = run_extract()

    logger.info("STAGE 2/3: TRANSFORM")
    clean = run_transform(raw)

    logger.info("STAGE 3/3: LOAD")
    run_load(clean)

    elapsed = time.time() - start
    logger.info(f"PIPELINE COMPLETE in {elapsed:.2f} seconds.")
    print_summary()


if __name__ == "__main__":
    main()
