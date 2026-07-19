# 📊 End-to-End Retail Sales Analytics Pipeline

A production-style analytics engineering project that takes messy, real-world
retail data from raw CSV files all the way to a BI-ready data warehouse and
dashboard — demonstrating the full analytics lifecycle a Data Analyst /
Analytics Engineer is expected to own.

```
Raw CSV (dirty) → Raw DB Layer → Python ETL → Star-Schema Warehouse → SQL Analysis → Power BI Dashboard → Business Report
```

> Built as a portfolio project to demonstrate SQL, Python (Pandas), data
> warehousing (dimensional modeling), ETL pipeline design, and BI reporting
> — the core toolkit for Data Analyst / Analytics Engineer roles.

---

## 🧱 Architecture

```
┌──────────────┐     ┌───────────────┐     ┌────────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Raw CSVs    │ --> │ Raw DB Layer  │ --> │  Python ETL     │ --> │ Star-Schema       │ --> │ Power BI /  │
│ (customers,  │     │ (raw_orders,  │     │ extract.py      │     │ Warehouse         │     │ SQL Reports │
│ products,    │     │ raw_customers,│     │ transform.py    │     │ dim_customer      │     │             │
│ orders)      │     │ raw_products) │     │ load.py         │     │ dim_product       │     │             │
└──────────────┘     └───────────────┘     │ pipeline.py     │     │ dim_region        │     └─────────────┘
                                            └────────────────┘     │ dim_date          │
                                                                    │ fact_sales        │
                                                                    └──────────────────┘
```

**Why a star schema?** The fact table (`fact_sales`) stays narrow — only
measures and foreign keys — so it aggregates fast even at high volume.
Dimension tables hold descriptive attributes once, which is exactly the
shape Power BI / Tableau expect for correct, performant DAX/measure
calculations.

---

## 🛠 Tech Stack

| Layer | Tools |
|---|---|
| Data processing | Python, Pandas, NumPy |
| Database | SQLite (zero-setup default) / PostgreSQL (production option) via SQLAlchemy |
| ETL | Custom modular pipeline (`extract → transform → load`) |
| Analysis | Jupyter Notebook, Matplotlib, Seaborn |
| BI / Dashboard | Power BI (DAX measures + build guide included) |
| Version control | Git |

---

## 📁 Repository Structure

```
retail-analytics-pipeline/
├── data/
│   ├── raw/            # Intentionally dirty source CSVs
│   ├── cleaned/         # Cleaned, validated CSVs (output of transform.py)
│   └── processed/       # Final fact table extract
├── database/
│   ├── schema.sql        # Raw layer DDL
│   ├── warehouse.sql     # Star schema DDL (dims + fact + views)
│   └── queries.sql       # 22 business analysis queries
├── scripts/
│   ├── config.py          # Env-based configuration + logging
│   ├── generate_raw_data.py  # Creates the synthetic dirty dataset
│   ├── extract.py         # EXTRACT stage
│   ├── transform.py       # TRANSFORM stage (cleaning + feature engineering)
│   ├── load.py             # LOAD stage (star schema load)
│   └── pipeline.py         # Orchestrates the full ETL run
├── notebooks/
│   └── EDA.ipynb           # Full exploratory analysis, pre-executed with output
├── dashboard/
│   ├── POWER_BI_GUIDE.md   # Step-by-step Power BI build guide + DAX measures
│   └── screenshots/         # Chart previews
├── report/
│   └── Business_Report.md   # Findings & recommendations
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🗃 Dataset

Synthetic but realistic retail e-commerce data (800 customers, 120 products,
~6,000 order lines) generated with intentional, documented data quality
issues to simulate a real operational export:

- Missing values (emails, prices, ship dates)
- Duplicate customer and order records
- Invalid/negative prices and quantities
- Inconsistent category & region naming (`"electronics"`, `"GROCERIES"`, `" North"`)
- Mixed date formats (`2023-12-31` vs `31-12-2023` vs corrupt `0000-00-00`)
- Mixed currencies (USD, NPR, symbols)
- Orphaned foreign keys (orders referencing non-existent customers)

Regenerate the raw dataset anytime with:
```bash
python scripts/generate_raw_data.py
```

---

## 🧮 Database Design

**Raw layer** (`database/schema.sql`): `raw_customers`, `raw_products`,
`raw_orders` — unmodified landing tables, all-text columns, for auditability.

**Analytics layer** (`database/warehouse.sql`): star schema —
`dim_customer`, `dim_product`, `dim_region`, `dim_date`, `fact_sales`, with
primary/foreign keys, `CHECK` constraints, indexes on all join keys, and two
convenience views (`vw_sales_flat`, `vw_monthly_sales`).

---

## 🔄 ETL Pipeline

| Module | Responsibility |
|---|---|
| `extract.py` | Creates raw schema, loads raw CSVs into raw DB tables |
| `transform.py` | Missing-value handling, dedup, invalid-data correction, type conversion, string/date/currency normalization, outlier capping, referential validation, feature engineering |
| `load.py` | Builds `dim_date`, loads all dimensions, resolves surrogate keys, loads `fact_sales` |
| `pipeline.py` | Runs extract → transform → load end-to-end and prints a KPI summary |

**Feature engineering** includes: revenue, profit, profit margin %,
discount %, shipping days, order year/quarter/month/week, order size band,
and customer lifetime value.

---

## ⚙️ Installation & Setup

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd retail-analytics-pipeline

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Default DB_ENGINE=sqlite needs no further changes.
# To use PostgreSQL instead, edit .env and set DB_ENGINE=postgres
# plus your DB_USER/DB_PASSWORD/DB_HOST/DB_PORT/DB_NAME.
```

## ▶️ How to Run the Pipeline

```bash
# (Optional) regenerate the raw synthetic dataset
python scripts/generate_raw_data.py

# Run the full ETL pipeline
cd scripts
python pipeline.py
```

This will:
1. Create the raw database layer and load the raw CSVs
2. Clean, validate, and feature-engineer the data
3. Build the star-schema warehouse and load it
4. Print a KPI summary (Total Revenue, Profit, Margin, Orders, Customers)

Run the business queries directly:
```bash
sqlite3 database/retail_analytics.db < database/queries.sql
```

Explore the analysis notebook:
```bash
jupyter notebook notebooks/EDA.ipynb
```

Build the Power BI dashboard: see `dashboard/POWER_BI_GUIDE.md` for a full
walkthrough, including copy-paste DAX measures.

---

## 📈 Dashboard Preview

Preview charts (built from the same warehouse data these dashboards would
query) are in `dashboard/screenshots/`. Full interactive Power BI report
pages (Executive, Sales, Customer, Product, Regional) are specified in
`dashboard/POWER_BI_GUIDE.md`.

---

## 💡 Business Insights

Full write-up in `report/Business_Report.md` and `notebooks/EDA.ipynb`.
Highlights:
- Revenue and profit are concentrated in a handful of product categories.
- Discounts above ~20% materially erode profit margin.
- Regional performance varies meaningfully in average order value.
- A small group of top customers drives a disproportionate share of profit.
- Clear monthly/quarterly seasonality exists in revenue.

---

## 🚀 Future Improvements

- Orchestrate the pipeline with Airflow/Prefect for scheduled runs
- Add incremental/delta loading instead of full refresh
- Add data quality testing framework (e.g., Great Expectations)
- Add CI (GitHub Actions) to run the pipeline + tests on every push
- Containerize with Docker Compose (Postgres + pipeline in one command)
- Add a live Streamlit dashboard as a Power-BI-free alternative

---

## 📄 License

This project uses synthetic data generated for portfolio/demonstration
purposes and is free to use as a reference or starting point.
