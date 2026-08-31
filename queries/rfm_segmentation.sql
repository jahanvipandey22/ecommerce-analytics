-- RFM (Recency, Frequency, Monetary) Customer Segmentation
-- Uses CTEs to build each metric, then NTILE() window function to
-- score customers into quintiles per metric, combined into a segment.

WITH order_revenue AS (
    -- Monetary: total revenue per order, via join across order_items/products
    SELECT
        o.order_id,
        o.customer_id,
        o.order_date,
        SUM(oi.quantity * p.unit_price) AS order_total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY o.order_id, o.customer_id, o.order_date
),
customer_metrics AS (
    SELECT
        customer_id,
        JULIANDAY('2026-08-31') - JULIANDAY(MAX(order_date)) AS recency_days,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(order_total) AS monetary
    FROM order_revenue
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        -- lower recency_days is better, so invert the ranking direction
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
    FROM customer_metrics
)
SELECT
    customer_id,
    recency_days,
    frequency,
    ROUND(monetary, 2) AS monetary,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score) AS rfm_total,
    CASE
        WHEN (r_score + f_score + m_score) >= 12 THEN 'Champion'
        WHEN (r_score + f_score + m_score) >= 9  THEN 'Loyal'
        WHEN (r_score + f_score + m_score) >= 6  THEN 'At Risk'
        ELSE 'Churned'
    END AS segment
FROM rfm_scores
ORDER BY rfm_total DESC;
