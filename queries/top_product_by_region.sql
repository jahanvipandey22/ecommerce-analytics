-- Top-Selling Product per Region
-- Uses RANK() window function partitioned by region to find each
-- region's best-selling product by units sold.

WITH region_product_sales AS (
    SELECT
        c.region,
        p.product_name,
        SUM(oi.quantity) AS units_sold
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY c.region, p.product_name
),
ranked AS (
    SELECT
        region,
        product_name,
        units_sold,
        RANK() OVER (PARTITION BY region ORDER BY units_sold DESC) AS rank_in_region
    FROM region_product_sales
)
SELECT region, product_name, units_sold
FROM ranked
WHERE rank_in_region = 1
ORDER BY region;
