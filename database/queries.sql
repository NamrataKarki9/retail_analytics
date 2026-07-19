-- =============================================================================
-- queries.sql
-- Business analysis queries against the analytics star schema.
-- Run these directly, or open vw_sales_flat in any BI tool.
-- =============================================================================

-- 1. Top 10 customers by total revenue
SELECT customer_name, SUM(revenue) AS total_revenue
FROM vw_sales_flat
GROUP BY customer_name
ORDER BY total_revenue DESC
LIMIT 10;

-- 2. Top 10 products by revenue
SELECT product_name, SUM(revenue) AS total_revenue
FROM vw_sales_flat
GROUP BY product_name
ORDER BY total_revenue DESC
LIMIT 10;

-- 3. Bottom 10 products by revenue (candidates for discontinuation)
SELECT product_name, SUM(revenue) AS total_revenue, SUM(quantity) AS units_sold
FROM vw_sales_flat
GROUP BY product_name
ORDER BY total_revenue ASC
LIMIT 10;

-- 4. Monthly sales trend
SELECT year, month, month_name, SUM(revenue) AS total_revenue
FROM vw_sales_flat
GROUP BY year, month, month_name
ORDER BY year, month;

-- 5. Revenue and profit by region
SELECT region_name,
       SUM(revenue) AS total_revenue,
       SUM(profit)  AS total_profit,
       ROUND(SUM(profit) * 100.0 / SUM(revenue), 2) AS profit_margin_pct
FROM vw_sales_flat
GROUP BY region_name
ORDER BY total_revenue DESC;

-- 6. Profit by product category
SELECT category, SUM(revenue) AS total_revenue, SUM(profit) AS total_profit
FROM vw_sales_flat
GROUP BY category
ORDER BY total_profit DESC;

-- 7. Year-over-year sales growth
SELECT year,
       SUM(revenue) AS total_revenue,
       SUM(revenue) - LAG(SUM(revenue)) OVER (ORDER BY year) AS yoy_change,
       ROUND(
         (SUM(revenue) - LAG(SUM(revenue)) OVER (ORDER BY year)) * 100.0
         / LAG(SUM(revenue)) OVER (ORDER BY year), 2
       ) AS yoy_growth_pct
FROM vw_sales_flat
GROUP BY year
ORDER BY year;

-- 8. Customer retention: customers who ordered in 2+ distinct years
SELECT customer_name, COUNT(DISTINCT year) AS active_years
FROM vw_sales_flat
GROUP BY customer_name
HAVING COUNT(DISTINCT year) >= 2
ORDER BY active_years DESC;

-- 9. Average order value (AOV)
SELECT ROUND(SUM(revenue) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM vw_sales_flat;

-- 10. Average order value by customer segment
SELECT segment, ROUND(SUM(revenue) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM vw_sales_flat
GROUP BY segment;

-- 11. Shipping performance: average shipping days by ship mode
SELECT ship_mode, ROUND(AVG(shipping_days), 2) AS avg_shipping_days, COUNT(*) AS orders
FROM vw_sales_flat
GROUP BY ship_mode
ORDER BY avg_shipping_days;

-- 12. Inventory / product velocity: units sold per product
SELECT product_name, SUM(quantity) AS units_sold
FROM vw_sales_flat
GROUP BY product_name
ORDER BY units_sold DESC
LIMIT 15;

-- 13. Discount impact on profit margin
SELECT
  CASE
    WHEN discount_pct = 0 THEN 'No Discount'
    WHEN discount_pct <= 0.1 THEN 'Low (<=10%)'
    WHEN discount_pct <= 0.2 THEN 'Medium (10-20%)'
    ELSE 'High (>20%)'
  END AS discount_band,
  ROUND(AVG(profit_margin_pct), 2) AS avg_profit_margin_pct,
  COUNT(*) AS order_lines
FROM vw_sales_flat
GROUP BY discount_band
ORDER BY avg_profit_margin_pct DESC;

-- 14. Most profitable customer segment
SELECT segment, SUM(profit) AS total_profit,
       ROUND(SUM(profit) * 100.0 / SUM(revenue), 2) AS margin_pct
FROM vw_sales_flat
GROUP BY segment
ORDER BY total_profit DESC;

-- 15. Underperforming regions (below overall average revenue per order)
SELECT region_name,
       ROUND(SUM(revenue) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM vw_sales_flat
GROUP BY region_name
HAVING avg_order_value < (SELECT SUM(revenue) / COUNT(DISTINCT order_id) FROM vw_sales_flat)
ORDER BY avg_order_value;

-- 16. Seasonal trend: revenue by quarter across all years
SELECT quarter, SUM(revenue) AS total_revenue
FROM vw_sales_flat
GROUP BY quarter
ORDER BY quarter;

-- 17. Top 5 customers by lifetime value (CLV = total profit generated)
SELECT customer_name, SUM(profit) AS lifetime_profit, COUNT(DISTINCT order_id) AS total_orders
FROM vw_sales_flat
GROUP BY customer_name
ORDER BY lifetime_profit DESC
LIMIT 5;

-- 18. Order size distribution (small / medium / large basket)
SELECT
  CASE
    WHEN quantity <= 2 THEN 'Small (1-2)'
    WHEN quantity <= 5 THEN 'Medium (3-5)'
    ELSE 'Large (6+)'
  END AS order_size_band,
  COUNT(*) AS order_lines,
  SUM(revenue) AS total_revenue
FROM vw_sales_flat
GROUP BY order_size_band;

-- 19. Category performance by region (cross-tab style)
SELECT region_name, category, SUM(revenue) AS total_revenue
FROM vw_sales_flat
GROUP BY region_name, category
ORDER BY region_name, total_revenue DESC;

-- 20. Repeat vs one-time customers
SELECT
  CASE WHEN order_count > 1 THEN 'Repeat Customer' ELSE 'One-time Customer' END AS customer_type,
  COUNT(*) AS num_customers
FROM (
  SELECT customer_name, COUNT(DISTINCT order_id) AS order_count
  FROM vw_sales_flat
  GROUP BY customer_name
) t
GROUP BY customer_type;

-- 21. Best shipping mode by profit margin
SELECT ship_mode, ROUND(AVG(profit_margin_pct), 2) AS avg_margin_pct
FROM vw_sales_flat
GROUP BY ship_mode
ORDER BY avg_margin_pct DESC;

-- 22. Monthly active customers trend
SELECT year, month_name, COUNT(DISTINCT customer_id) AS active_customers
FROM vw_sales_flat
GROUP BY year, month, month_name
ORDER BY year, month;
