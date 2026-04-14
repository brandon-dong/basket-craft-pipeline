TRUNCATE analytics.monthly_sales_summary;

INSERT INTO analytics.monthly_sales_summary
    (month, product_name, order_count, gross_revenue, avg_order_value)
SELECT
    DATE_TRUNC('month', o.created_at)::DATE  AS month,
    p.product_name,
    COUNT(DISTINCT o.order_id)               AS order_count,
    ROUND(SUM(oi.price_usd), 2)              AS gross_revenue,
    ROUND(SUM(oi.price_usd) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM staging.stg_order_items  oi
JOIN staging.stg_orders        o  ON oi.order_id  = o.order_id
JOIN staging.stg_products      p  ON oi.product_id = p.product_id
GROUP BY DATE_TRUNC('month', o.created_at), p.product_name
ORDER BY month, product_name;
