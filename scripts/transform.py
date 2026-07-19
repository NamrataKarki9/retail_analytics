"""
transform.py
------------
TRANSFORM stage of the ETL pipeline.

Takes the raw DataFrames (dirty, untyped) and produces clean, validated,
feature-engineered DataFrames ready to be loaded into the star schema.

Responsibilities:
    - Missing value handling
    - Duplicate removal
    - Invalid data correction (negative prices/quantities, bad FKs)
    - Datatype conversion
    - String normalization (casing, whitespace)
    - Date parsing (multiple formats -> single ISO format)
    - Currency cleaning (normalize to USD-equivalent, single symbol)
    - Outlier handling
    - Validation (row-count / null / referential checks)
    - Feature engineering (revenue, profit, margin, CLV, order size, etc.)
"""

from __future__ import annotations
import re
from datetime import datetime
from typing import Tuple

import numpy as np
import pandas as pd

from config import DATA_CLEANED_DIR, get_logger

logger = get_logger("transform")

VALID_CATEGORIES = {
    "electronics": "Electronics",
    "furniture": "Furniture",
    "clothing": "Clothing",
    "groceries": "Groceries",
    "sports": "Sports",
    "sprts": "Sports",
}
VALID_REGIONS = {"west", "east", "north", "south", "central"}
CURRENCY_MAP = {
    "usd": 1.0, "us$": 1.0, "$": 1.0, "npr": 1 / 133.0,  # approx NPR->USD
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _clean_text(series: pd.Series) -> pd.Series:
    """Strip whitespace and collapse internal double-spaces."""
    return (
        series.astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .replace({"nan": np.nan, "None": np.nan, "": np.nan})
    )


def _parse_date(value) -> pd.Timestamp:
    """Try multiple known date formats; return NaT if all fail or if invalid."""
    if pd.isna(value):
        return pd.NaT
    value = str(value).strip()
    if value in ("0000-00-00", "", "nan", "NaT"):
        return pd.NaT
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return pd.to_datetime(value, format=fmt)
        except (ValueError, TypeError):
            continue
    return pd.to_datetime(value, errors="coerce")  # last resort fuzzy parse


# ---------------------------------------------------------------------------
# CUSTOMERS
# ---------------------------------------------------------------------------
def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Cleaning customers...")
    df = df.copy()
    before = len(df)

    df["customer_id"] = _clean_text(df["customer_id"]).str.upper()
    df["customer_id"] = df["customer_id"].str.replace("CUST_", "CUST-", regex=False)
    df["customer_name"] = _clean_text(df["customer_name"]).str.title()
    df["email"] = _clean_text(df["email"]).str.lower()
    df["region"] = _clean_text(df["region"]).str.lower().str.replace(r"[^a-z]", "", regex=True)
    df["region"] = df["region"].apply(lambda r: r.capitalize() if r in VALID_REGIONS else "Unknown")
    df["segment"] = _clean_text(df["segment"])
    df["signup_date"] = df["signup_date"].apply(_parse_date)

    # drop rows with no usable customer_id
    df = df.dropna(subset=["customer_id"])
    # deduplicate on business key, keep first occurrence
    df = df.drop_duplicates(subset=["customer_id"], keep="first")
    # fill missing email with placeholder (documented business rule)
    df["email"] = df["email"].fillna("unknown@example.com")
    # fill missing/invalid signup dates with dataset median date
    median_date = df["signup_date"].median()
    df["signup_date"] = df["signup_date"].fillna(median_date)

    logger.info(f"  Customers: {before} -> {len(df)} rows after cleaning "
                f"(removed {before - len(df)} duplicates/invalid)")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# PRODUCTS
# ---------------------------------------------------------------------------
def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Cleaning products...")
    df = df.copy()
    before = len(df)

    df["product_id"] = _clean_text(df["product_id"]).str.upper()
    df["product_name"] = _clean_text(df["product_name"]).str.title()
    df["category"] = _clean_text(df["category"]).str.lower()
    df["category"] = df["category"].map(VALID_CATEGORIES).fillna("Other")

    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["unit_cost"] = pd.to_numeric(df["unit_cost"], errors="coerce")

    # fix negative prices (data entry sign errors) -> take absolute value
    df["unit_price"] = df["unit_price"].abs()
    df["unit_cost"] = df["unit_cost"].abs()

    # impute missing price/cost with category median (documented business rule)
    df["unit_price"] = df.groupby("category")["unit_price"].transform(
        lambda s: s.fillna(s.median())
    )
    df["unit_cost"] = df.groupby("category")["unit_cost"].transform(
        lambda s: s.fillna(s.median())
    )
    # global fallback if a whole category was missing
    df["unit_price"] = df["unit_price"].fillna(df["unit_price"].median())
    df["unit_cost"] = df["unit_cost"].fillna(df["unit_cost"].median())

    # outlier handling: cap extreme prices at the 99th percentile (winsorize)
    cap = df["unit_price"].quantile(0.99)
    df["unit_price"] = df["unit_price"].clip(upper=cap)

    df = df.dropna(subset=["product_id"])
    df = df.drop_duplicates(subset=["product_id"], keep="first")

    logger.info(f"  Products: {before} -> {len(df)} rows after cleaning")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# ORDERS
# ---------------------------------------------------------------------------
def clean_orders(df: pd.DataFrame, valid_customer_ids: set, valid_product_ids: set) -> pd.DataFrame:
    logger.info("Cleaning orders...")
    df = df.copy()
    before = len(df)

    # drop fully-blank injected rows
    df = df.dropna(subset=["order_id"])

    df["order_id"] = _clean_text(df["order_id"]).str.upper()
    df["customer_id"] = _clean_text(df["customer_id"]).str.upper()
    df["product_id"] = _clean_text(df["product_id"]).str.upper()
    df["ship_mode"] = _clean_text(df["ship_mode"]).str.title()

    df["order_date"] = df["order_date"].apply(_parse_date)
    df["ship_date"] = df["ship_date"].apply(_parse_date)

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    # unit_price on raw orders was copied from raw (uncleaned) products, so it
    # can still carry sign errors / nulls -> correct the same way as products
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").abs()
    df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0)

    # currency normalization -> convert everything to a common USD basis
    df["currency"] = _clean_text(df["currency"]).str.lower()
    df["fx_rate"] = df["currency"].map(CURRENCY_MAP).fillna(1.0)
    df["unit_price"] = df["unit_price"] * df["fx_rate"]

    # -------- validation / invalid-row removal --------
    # remove duplicate order lines
    df = df.drop_duplicates(subset=["order_id", "product_id"], keep="first")

    # referential integrity: drop orders pointing to unknown customers/products
    df = df[df["customer_id"].isin(valid_customer_ids)]
    df = df[df["product_id"].isin(valid_product_ids)]

    # remove rows with missing/invalid critical fields
    df = df.dropna(subset=["order_date", "quantity", "unit_price"])

    # fix negative/zero quantities: negative -> likely a return, drop from sales fact;
    # zero -> invalid, drop
    df = df[df["quantity"] > 0]

    # cap discount to sane [0, 0.8] range
    df["discount"] = df["discount"].clip(lower=0, upper=0.8)

    # fill missing ship_date with order_date + median lead time (business rule)
    median_lead = (df["ship_date"] - df["order_date"]).dt.days.median()
    if pd.isna(median_lead):
        median_lead = 3
    missing_ship = df["ship_date"].isna()
    df.loc[missing_ship, "ship_date"] = df.loc[missing_ship, "order_date"] + pd.to_timedelta(median_lead, unit="D")

    # outlier handling on quantity (cap at 99th percentile)
    qty_cap = df["quantity"].quantile(0.99)
    df["quantity"] = df["quantity"].clip(upper=qty_cap)

    df = df.drop(columns=["fx_rate"])
    logger.info(f"  Orders: {before} -> {len(df)} rows after cleaning "
                f"(removed {before - len(df)} invalid/duplicate/orphan rows)")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# FEATURE ENGINEERING
# ---------------------------------------------------------------------------
def engineer_features(orders: pd.DataFrame, products: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    logger.info("Engineering features...")
    df = orders.merge(
        products[["product_id", "unit_cost", "category"]], on="product_id", how="left"
    )

    df["revenue"] = df["quantity"] * df["unit_price"] * (1 - df["discount"])
    df["cost_total"] = df["quantity"] * df["unit_cost"]
    df["profit"] = df["revenue"] - df["cost_total"]
    df["profit_margin_pct"] = np.where(
        df["revenue"] > 0, (df["profit"] / df["revenue"]) * 100, 0
    )
    df["shipping_days"] = (df["ship_date"] - df["order_date"]).dt.days.clip(lower=0)

    df["order_year"] = df["order_date"].dt.year
    df["order_quarter"] = df["order_date"].dt.quarter
    df["order_month"] = df["order_date"].dt.month
    df["order_week"] = df["order_date"].dt.isocalendar().week.astype(int)

    df["order_size_band"] = pd.cut(
        df["quantity"], bins=[0, 2, 5, np.inf], labels=["Small", "Medium", "Large"]
    )

    # Customer Lifetime Value (running total profit per customer) & segment
    clv = df.groupby("customer_id")["profit"].sum().rename("customer_lifetime_value")
    df = df.merge(clv, on="customer_id", how="left")

    logger.info(f"  Feature engineering complete: {df.shape[1]} columns")
    return df


# ---------------------------------------------------------------------------
# VALIDATION REPORT
# ---------------------------------------------------------------------------
def validate(customers: pd.DataFrame, products: pd.DataFrame, orders: pd.DataFrame) -> None:
    logger.info("Running validation checks...")
    assert customers["customer_id"].is_unique, "Duplicate customer_id after cleaning!"
    assert products["product_id"].is_unique, "Duplicate product_id after cleaning!"
    assert (orders["quantity"] > 0).all(), "Non-positive quantity found!"
    assert (orders["unit_price"] >= 0).all(), "Negative price found!"
    assert orders["order_date"].notna().all(), "Null order_date found!"
    assert orders["customer_id"].isin(customers["customer_id"]).all(), "Orphan customer_id in orders!"
    assert orders["product_id"].isin(products["product_id"]).all(), "Orphan product_id in orders!"
    logger.info("  All validation checks passed.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def run_transform(raw: dict) -> dict:
    customers = clean_customers(raw["raw_customers"])
    products = clean_products(raw["raw_products"])
    orders = clean_orders(
        raw["raw_orders"],
        valid_customer_ids=set(customers["customer_id"]),
        valid_product_ids=set(products["product_id"]),
    )
    orders_features = engineer_features(orders, products, customers)
    validate(customers, products, orders_features)

    customers.to_csv(DATA_CLEANED_DIR / "customers_clean.csv", index=False)
    products.to_csv(DATA_CLEANED_DIR / "products_clean.csv", index=False)
    orders_features.to_csv(DATA_CLEANED_DIR / "orders_clean.csv", index=False)

    logger.info("TRANSFORM stage complete.")
    return {"customers": customers, "products": products, "orders": orders_features}


if __name__ == "__main__":
    from extract import run_extract
    raw = run_extract()
    run_transform(raw)
