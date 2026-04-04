# Basket Craft Monthly Sales Pipeline — Design Spec

**Date:** 2026-04-04
**Author:** Brandon Dong
**Status:** Approved

---

## Overview

A monthly batch ELT pipeline that extracts sales data from the Basket Craft MySQL database, loads raw copies into a local PostgreSQL instance (Docker), and transforms them into a flat summary table for the monthly sales dashboard.

**Dashboard metrics:** gross revenue, order count, and average order value — grouped by product (category) and month.

---

## Section 1: Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                  MySQL  (db.isba.co / basket_craft)             │
│   orders  │  order_items  │  products                          │
└────────────────────┬────────────────────────────────────────────┘
                     │  extract.py  (pymysql → full table pulls)
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              PostgreSQL  (Docker, local)                        │
│                                                                 │
│  staging schema                                                 │
│  ├── stg_orders          (raw copy of orders)                  │
│  ├── stg_order_items     (raw copy of order_items)             │
│  └── stg_products        (raw copy of products)                │
│                     │                                           │
│                     │  transform.sql  (pure SQL aggregation)   │
│                     ▼                                           │
│  analytics schema                                               │
│  └── monthly_sales_summary                                     │
│      ├── month           DATE  (first day of month)            │
│      ├── product_name    TEXT  (= "category")                  │
│      ├── order_count     INT      (distinct order_ids)         │
│      ├── gross_revenue   NUMERIC  (sum of order_items.price_usd)│
│      └── avg_order_value NUMERIC  (gross_revenue / order_count) │
└─────────────────────────────────────────────────────────────────┘
                     │
                     └──► Dashboard / BI tool reads analytics.monthly_sales_summary
```

**Source tables used:**

| MySQL Table   | Role                                         |
|---------------|----------------------------------------------|
| `orders`      | Provides `created_at` for month grouping     |
| `order_items` | Provides `price_usd` (gross revenue)         |
| `products`    | Provides `product_name` (serves as category) |

> Note: There is no `categories` table. The 4 products (Original, Valentine's, Birthday, Holiday) are themselves the dashboard categories. Revenue is gross only — `order_item_refunds` is excluded.

**Run sequence (monthly batch):**
1. `run.py` is invoked manually (or via cron) once per month
2. `extract.py` truncates staging tables and reloads all three source tables from MySQL
3. `transform.sql` truncates `analytics.monthly_sales_summary` and rebuilds it from staging

---

## Section 2: Components

```
basket-craft-pipeline/
├── .env                        # MySQL + PostgreSQL credentials
├── docker-compose.yml          # PostgreSQL 16 container + named volume
├── requirements.txt            # pymysql, psycopg2-binary, python-dotenv
├── pipeline/
│   ├── run.py                  # Orchestrator: calls extract then transform
│   ├── extract.py              # MySQL → PostgreSQL staging (full reload)
│   └── transform.sql           # SQL that builds analytics.monthly_sales_summary
└── tests/
    ├── fixtures/               # Small CSV fixture data for unit tests
    ├── test_transform.py       # Unit tests: transform SQL against fixture data
    └── test_smoke.py           # Smoke test: end-to-end sample run
```

**`extract.py`**
Connects to MySQL via `pymysql`, reads `orders`, `order_items`, and `products` in full, and writes them to PostgreSQL staging schema using `psycopg2`. All three truncate+load operations run inside a single PostgreSQL transaction — either all succeed or none do.

**`transform.sql`**
A single `INSERT INTO analytics.monthly_sales_summary … SELECT` query that joins `stg_orders → stg_order_items → stg_products`, groups by `DATE_TRUNC('month', o.created_at)` and `p.product_name`, and computes the three metrics. Runs inside a transaction.

**`run.py`**
Entry point. Validates connections, calls extract, executes transform.sql, logs row counts at each stage, exits non-zero on any failure.

**`docker-compose.yml`**
Single PostgreSQL 16 service with a named volume for persistence, port 5432 exposed locally.

---

## Section 3: Error Handling & Testing

**Error handling** — kept simple since this is a manually triggered pipeline:

- **Connection failures:** The pipeline logs the error and exits with a non-zero code if it can't reach MySQL or Postgres. No retry logic — you just re-run it.
- **Schema drift:** Before loading, verify that expected source columns exist. If the MySQL schema has changed, fail fast with a clear message rather than loading bad data silently.
- **Idempotent loads:** Each run truncates the staging tables and rebuilds `analytics.monthly_sales_summary` from scratch. Safe to re-run anytime — no duplicates, no partial state.

**Testing:**

- **Unit tests:** Test the transform SQL logic against a small fixture dataset loaded into the Dockerized Postgres.
- **Smoke test:** A quick end-to-end run that extracts a small sample from MySQL, loads into Postgres, and verifies the summary table has expected columns and non-null values.
- **pytest** as the test runner, using the same Docker Postgres instance.

---

## Source Schema Reference

```
orders
  order_id (PK), created_at, website_session_id, user_id,
  primary_product_id, items_purchased, price_usd, cogs_usd

order_items
  order_item_id (PK), created_at, order_id (FK), product_id (FK),
  is_primary_item, price_usd, cogs_usd

products
  product_id (PK), created_at, product_name, description
  (4 rows: Original, Valentine's, Birthday, Holiday)
```

**Date range in source:** 2023-03-19 → 2026-03-19 (~32K orders)
