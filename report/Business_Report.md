# Retail Sales Analytics — Business Report

## Executive Summary

This report summarizes findings from an end-to-end analysis of retail sales
transactions, covering data spanning multiple years across five regions,
five product categories, and 800 customers. The analysis pipeline ingested
raw, imperfect source data, cleaned and validated it, and modeled it into a
star-schema warehouse for BI reporting.

Headline metrics from the current dataset run (regenerate via
`python scripts/pipeline.py` — see printed summary):

- **Total Revenue**, **Total Profit**, **Profit Margin %**, **Total Orders**,
  and **Total Customers** are printed automatically at the end of every
  pipeline run and available live via `database/queries.sql`.

## Methodology

1. Raw CSV exports (customers, products, orders) were loaded unmodified into
   a raw database layer for auditability.
2. A Python ETL pipeline (`scripts/transform.py`) cleaned the data: fixed
   inconsistent casing, invalid/negative values, mixed date formats and
   currencies, removed duplicates and orphaned records, and engineered
   business features (revenue, profit, margin, shipping days, CLV, etc.).
3. Cleaned data was loaded into a dimensional star schema
   (`database/warehouse.sql`) optimized for BI querying.
4. 22 business questions were answered directly in SQL (`database/queries.sql`)
   and explored visually in `notebooks/EDA.ipynb`.

## Key Findings

- **Category concentration:** revenue and profit are concentrated in a
  handful of product categories (see EDA §5, `queries.sql` Q6). Categories
  outside the top performers should be reviewed for pricing or reduced
  inventory investment.
- **Discount erosion:** order lines with discounts above ~20% show a
  materially lower average profit margin than lower-discount or full-price
  lines (`queries.sql` Q13; EDA §9). Recommendation: cap or restrict
  high-discount bands unless tied to clearance/inventory-clearing goals.
- **Regional variance:** average order value differs meaningfully by region
  (`queries.sql` Q15). Regions below the overall average AOV are flagged as
  underperforming and are candidates for either investment or cost review.
- **Customer concentration:** a small group of top customers by lifetime
  profit contributes disproportionately to total profit (`queries.sql` Q17).
  These are strong loyalty-program candidates.
- **Seasonality:** monthly and quarterly revenue shows recurring peaks and
  troughs (`queries.sql` Q4, Q16) — useful for inventory and staffing
  planning.

## Recommendations

1. Introduce a discount governance policy: cap standard discounts and require
   approval for anything above the identified profitable threshold.
2. Launch a loyalty/retention program targeted at the top-decile customers
   ranked by lifetime profit.
3. Reallocate a portion of marketing budget away from consistently
   underperforming regions toward high-AOV regions, or investigate root
   cause (pricing, logistics cost, assortment) in underperforming regions.
4. Review the bottom 10 products by revenue (`queries.sql` Q3) for potential
   discontinuation or repositioning.
5. Use the identified seasonal peaks to align inventory purchasing and
   staffing schedules ahead of high-demand months.

## Supporting Artifacts

- Full SQL evidence for every claim above: `database/queries.sql`
- Full exploratory analysis with charts: `notebooks/EDA.ipynb`
- Live, interactive version of all of the above: Power BI dashboard
  (see `dashboard/POWER_BI_GUIDE.md` to build it from the provided data)

*This report is generated from a synthetic dataset created for portfolio
purposes; the pipeline and methodology are directly transferable to a real
retail dataset.*
