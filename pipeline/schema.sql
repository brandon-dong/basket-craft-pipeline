CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS staging.stg_orders (
    order_id           INT,
    created_at         TIMESTAMP,
    website_session_id INT,
    user_id            INT,
    primary_product_id INT,
    items_purchased    SMALLINT,
    price_usd          NUMERIC(6,2),
    cogs_usd           NUMERIC(6,2)
);

CREATE TABLE IF NOT EXISTS staging.stg_order_items (
    order_item_id  INT,
    created_at     TIMESTAMP,
    order_id       INT,
    product_id     INT,
    is_primary_item SMALLINT,
    price_usd      NUMERIC(6,2),
    cogs_usd       NUMERIC(6,2)
);

CREATE TABLE IF NOT EXISTS staging.stg_products (
    product_id   INT,
    created_at   TIMESTAMP,
    product_name VARCHAR(50),
    description  TEXT
);

CREATE TABLE IF NOT EXISTS analytics.monthly_sales_summary (
    month            DATE,
    product_name     TEXT,
    order_count      INT,
    gross_revenue    NUMERIC(10,2),
    avg_order_value  NUMERIC(10,2)
);
