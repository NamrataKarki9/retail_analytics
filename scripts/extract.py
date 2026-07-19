"""
extract.py
----------
EXTRACT stage of the ETL pipeline.

Reads the raw CSV files (simulating a source-system export) and loads
them, untouched, into the RAW layer of the database (raw_customers,
raw_products, raw_orders) as defined in database/schema.sql.

This mirrors a real pipeline where a landing zone stores an unmodified
copy of source data before any cleaning happens, for auditability.
"""

import pandas as pd
from sqlalchemy import create_engine, text
from pathlib import Path

from config import SQLALCHEMY_DATABASE_URL, DATA_RAW_DIR, DATABASE_DIR, get_logger

logger = get_logger("extract")


def get_engine():
    return create_engine(SQLALCHEMY_DATABASE_URL)


def create_raw_schema(engine) -> None:
    """Execute database/schema.sql to (re)create the raw layer tables."""
    schema_path = DATABASE_DIR / "schema.sql"
    logger.info(f"Creating raw schema from {schema_path}")
    sql_script = schema_path.read_text()
    with engine.begin() as conn:
        for statement in sql_script.split(";"):
            statement = statement.strip()
            if statement:
                conn.execute(text(statement))
    logger.info("Raw schema created successfully.")


def extract_csv(filename: str) -> pd.DataFrame:
    """Read a raw CSV file into a pandas DataFrame, keeping everything as text."""
    path = DATA_RAW_DIR / filename
    logger.info(f"Extracting {path}")
    df = pd.read_csv(path, dtype=str, keep_default_na=True)
    logger.info(f"  -> {len(df)} rows, {len(df.columns)} columns extracted")
    return df


def load_raw_tables(engine) -> dict:
    """Extract all three source CSVs and load them into the raw_* tables."""
    tables = {
        "raw_customers": "raw_customers.csv",
        "raw_products": "raw_products.csv",
        "raw_orders": "raw_orders.csv",
    }
    dataframes = {}
    for table_name, filename in tables.items():
        df = extract_csv(filename)
        df.to_sql(table_name, engine, if_exists="append", index=False)
        dataframes[table_name] = df
        logger.info(f"Loaded {len(df)} rows into '{table_name}'")
    return dataframes


def run_extract() -> dict:
    """Entry point for the extract stage. Returns dict of raw DataFrames."""
    engine = get_engine()
    create_raw_schema(engine)
    dataframes = load_raw_tables(engine)
    logger.info("EXTRACT stage complete.")
    return dataframes


if __name__ == "__main__":
    run_extract()
