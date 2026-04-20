# Basket Craft Pipeline — Project Context

## What This Project Does

ELT pipeline for the Basket Craft e-commerce database. Extracts sales data from a MySQL source, loads it into both a local Docker PostgreSQL (for analytics) and AWS RDS PostgreSQL (for dbt). The local pipeline aggregates monthly sales into `analytics.monthly_sales_summary`.

## AWS RDS PostgreSQL

A PostgreSQL 17.6 instance on AWS RDS (us-east-1) holds all raw Basket Craft source tables.

| Setting | Value |
|---|---|
| Instance | `basket-craft-db` |
| Host | `basket-craft-db.cy5og4u6mrh5.us-east-1.rds.amazonaws.com` |
| Port | `5432` |
| Database | `basket_craft` |
| Schema | `raw` |
| Region | `us-east-1` |

All 8 source tables are loaded as-is into the `raw` schema:
`employees`, `order_item_refunds`, `order_items`, `orders`, `products`, `users`, `website_pageviews`, `website_sessions`

## Snowflake

Target for the RDS→Snowflake loader. All 8 raw tables land in the `RAW` schema as UPPERCASE-named tables and columns.

| Setting | Value |
|---|---|
| Database | `BASKET_CRAFT` |
| Schema | `RAW` |
| Warehouse | `basket_craft_wh` |
| Role | `basket_craft_loader` |

Credentials are stored in `.env` under the `SNOWFLAKE_*` variables (see Credentials section). Never commit credentials.

## Source Database (MySQL)

| Setting | Value |
|---|---|
| Host | `db.isba.co` |
| Port | `3306` |
| Database | `basket_craft` |

## Credentials

Stored in `.env` (not committed). Required variables:

```
MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
RDS_HOST, RDS_PORT, RDS_USER, RDS_PASSWORD, RDS_DATABASE
SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, SNOWFLAKE_ROLE, SNOWFLAKE_WAREHOUSE, SNOWFLAKE_DATABASE, SNOWFLAKE_SCHEMA
```

## Key Files

| File | Purpose |
|---|---|
| `pipeline/db.py` | `get_mysql_conn()`, `get_rds_conn()`, `get_pg_conn()`, `get_snowflake_conn()` |
| `pipeline/extract.py` | MySQL→staging extractor with schema drift validation |
| `pipeline/transform.sql` | Monthly sales aggregation query |
| `pipeline/run.py` | Orchestrator — run with `python -m pipeline.run` |
| `pipeline/schema.sql` | DDL for `staging.*` and `analytics.*` tables |
| `pipeline/rds_load.py` | `load_all()` — loads all 8 tables into RDS `raw` schema |
| `pipeline/snowflake_load.py` | `load_all()` — loads all 8 tables into Snowflake `raw` schema |
| `tests/conftest.py` | Pytest fixtures: `pg_conn`, `mysql_conn`, `rds_conn`, `staging_fixtures` |

## Running Tests

```bash
# Local pipeline tests (fast — no RDS required)
python -m pytest tests/test_extract.py tests/test_transform.py tests/test_smoke.py -v

# Full suite (slow — requires live MySQL + RDS connections)
python -m pytest tests/ -v
```

## Running the Snowflake Loader

Reads all 8 tables from RDS `raw` schema and full-refreshes them into Snowflake `BASKET_CRAFT.RAW`. Requires `SNOWFLAKE_*` and `RDS_*` variables in `.env`.

```bash
python -m pipeline.snowflake_load
```

## Running the Local Pipeline

```bash
docker compose up -d      # start local Postgres
python -m pipeline.run    # extract → transform → load
```

## Session History

- **Session 01:** Local Docker pipeline built — extracts `orders`, `order_items`, `products` from MySQL, aggregates into `analytics.monthly_sales_summary` (94 rows). 10 tests passing.
- **Session 02:** RDS instance created, all 8 raw tables loaded into `raw` schema, 12 tests passing.
- **Session 03:** Snowflake loader added — `pipeline/snowflake_load.py` loads all 8 RDS raw tables into Snowflake `BASKET_CRAFT.RAW` via `write_pandas`, full-refresh strategy, UPPERCASE identifiers for dbt compatibility. 17 tests passing.
