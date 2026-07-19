-- =============================================================================
-- schema.sql
-- Creates the RAW layer tables (landing zone for unmodified source data).
-- Written in ANSI-standard SQL that runs on both PostgreSQL and SQLite.
-- For PostgreSQL you may optionally add SERIAL/BIGSERIAL, schemas, etc.
-- =============================================================================

DROP TABLE IF EXISTS raw_orders;
DROP TABLE IF EXISTS raw_customers;
DROP TABLE IF EXISTS raw_products;

-- Raw customers exactly as exported from the source system (dirty, untyped)
CREATE TABLE raw_customers (
    customer_id     TEXT,
    customer_name   TEXT,
    email           TEXT,
    region          TEXT,
    segment         TEXT,
    signup_date     TEXT
);

-- Raw products exactly as exported from the source system (dirty, untyped)
CREATE TABLE raw_products (
    product_id      TEXT,
    product_name    TEXT,
    category        TEXT,
    unit_price      TEXT,
    unit_cost       TEXT
);

-- Raw orders / transactions exactly as exported (dirty, untyped)
CREATE TABLE raw_orders (
    order_id        TEXT,
    customer_id     TEXT,
    product_id      TEXT,
    order_date      TEXT,
    ship_date       TEXT,
    quantity        TEXT,
    unit_price      TEXT,
    discount        TEXT,
    currency        TEXT,
    ship_mode       TEXT
);

-- NOTE: All raw columns are intentionally TEXT. Typing and validation happen
-- in the transform stage (scripts/transform.py) — this mirrors how real raw
-- landing zones are built so bad source data never breaks the load step.
