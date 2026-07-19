-- =============================================================================
-- warehouse.sql
-- Creates the ANALYTICS layer: a star schema optimized for BI / Power BI.
--
-- Why a star schema?
--   - Fact table (fact_sales) holds only numeric measures + foreign keys,
--     keeping it narrow and fast to aggregate (millions of rows in production).
--   - Dimension tables hold descriptive attributes once, denormalized for
--     easy slicing ("filter by region", "filter by category") with a single
--     JOIN instead of multi-level normalized joins (snowflake).
--   - This is exactly the shape Power BI / Tableau / any BI tool expects:
--     one fact + several dimensions connected in a star, which lets DAX
--     measures aggregate correctly and keeps report performance high.
-- =============================================================================

DROP VIEW IF EXISTS vw_sales_flat;
DROP VIEW IF EXISTS vw_monthly_sales;
DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_region;
DROP TABLE IF EXISTS dim_date;
-- ---------------------------------------------------------------------------
-- DIMENSION: Customer
-- ---------------------------------------------------------------------------
CREATE TABLE dim_customer (
    customer_key    INTEGER PRIMARY KEY AUTOINCREMENT,   -- surrogate key
    customer_id     TEXT NOT NULL UNIQUE,                -- natural/business key
    customer_name   TEXT NOT NULL,
    email           TEXT,
    segment         TEXT,
    region          TEXT,
    signup_date     DATE
);

-- ---------------------------------------------------------------------------
-- DIMENSION: Product
-- ---------------------------------------------------------------------------
CREATE TABLE dim_product (
    product_key     INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      TEXT NOT NULL UNIQUE,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    unit_price      REAL NOT NULL CHECK (unit_price >= 0),
    unit_cost       REAL NOT NULL CHECK (unit_cost >= 0)
);

-- ---------------------------------------------------------------------------
-- DIMENSION: Region
-- ---------------------------------------------------------------------------
CREATE TABLE dim_region (
    region_key      INTEGER PRIMARY KEY AUTOINCREMENT,
    region_name     TEXT NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------------
-- DIMENSION: Date  (standard BI date dimension, one row per calendar day)
-- ---------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,   -- YYYYMMDD integer surrogate key
    full_date       DATE NOT NULL UNIQUE,
    day             INTEGER NOT NULL,
    week            INTEGER NOT NULL,
    month           INTEGER NOT NULL,
    month_name      TEXT NOT NULL,
    quarter         INTEGER NOT NULL,
    year            INTEGER NOT NULL,
    is_weekend      INTEGER NOT NULL       -- 0/1 boolean
);

-- ---------------------------------------------------------------------------
-- FACT: Sales  (one row per order line)
-- ---------------------------------------------------------------------------
CREATE TABLE fact_sales (
    sales_key           INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id            TEXT NOT NULL,
    customer_key        INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    product_key         INTEGER NOT NULL REFERENCES dim_product(product_key),
    region_key          INTEGER NOT NULL REFERENCES dim_region(region_key),
    order_date_key      INTEGER NOT NULL REFERENCES dim_date(date_key),
    ship_date_key       INTEGER REFERENCES dim_date(date_key),
    quantity            INTEGER NOT NULL CHECK (quantity > 0),
    unit_price          REAL NOT NULL CHECK (unit_price >= 0),
    unit_cost           REAL NOT NULL CHECK (unit_cost >= 0),
    discount_pct        REAL NOT NULL DEFAULT 0,
    revenue             REAL NOT NULL,     -- quantity * unit_price * (1-discount)
    profit              REAL NOT NULL,     -- revenue - (quantity * unit_cost)
    profit_margin_pct   REAL NOT NULL,     -- profit / revenue * 100
    shipping_days        INTEGER,
    ship_mode            TEXT
);

-- ---------------------------------------------------------------------------
-- Indexes (fact table lookups & joins are the most frequent BI query pattern)
-- ---------------------------------------------------------------------------
CREATE INDEX idx_fact_customer   ON fact_sales(customer_key);
CREATE INDEX idx_fact_product    ON fact_sales(product_key);
CREATE INDEX idx_fact_region     ON fact_sales(region_key);
CREATE INDEX idx_fact_order_date ON fact_sales(order_date_key);
CREATE INDEX idx_dim_customer_id ON dim_customer(customer_id);
CREATE INDEX idx_dim_product_id  ON dim_product(product_id);

-- ---------------------------------------------------------------------------
-- Views (convenience layer Power BI / analysts can query directly)
-- ---------------------------------------------------------------------------
CREATE VIEW vw_sales_flat AS
SELECT
    f.sales_key,
    f.order_id,
    c.customer_id,
    c.customer_name,
    c.segment,
    r.region_name,
    p.product_id,
    p.product_name,
    p.category,
    d.full_date       AS order_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    f.quantity,
    f.unit_price,
    f.discount_pct,
    f.revenue,
    f.profit,
    f.profit_margin_pct,
    f.shipping_days,
    f.ship_mode
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
JOIN dim_product  p ON f.product_key  = p.product_key
JOIN dim_region   r ON f.region_key   = r.region_key
JOIN dim_date     d ON f.order_date_key = d.date_key;

CREATE VIEW vw_monthly_sales AS
SELECT
    d.year,
    d.month,
    d.month_name,
    SUM(f.revenue) AS total_revenue,
    SUM(f.profit)  AS total_profit,
    COUNT(DISTINCT f.order_id) AS total_orders
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;
