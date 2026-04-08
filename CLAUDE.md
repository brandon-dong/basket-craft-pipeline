# Basket Craft Pipeline — Project Context

## What This Project Does

ELT pipeline for the Basket Craft e-commerce database. Extracts raw data from a MySQL source and loads it into AWS RDS PostgreSQL for downstream transformation with dbt.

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
```

## Key Files

| File | Purpose |
|---|---|
| `pipeline/db.py` | `get_mysql_conn()` and `get_rds_conn()` |
| `pipeline/rds_load.py` | `load_all()` — extracts MySQL tables, loads into RDS `raw` schema |
| `tests/conftest.py` | Pytest fixtures: `mysql_conn`, `rds_conn`, `loaded_counts` |

## Running Tests

```bash
python -m pytest tests/ -v
```

12 tests. Requires live connections to both MySQL and RDS — ensure `.env` is populated.

## Session History

- **Session 01:** Design spec and implementation plan written
- **Session 02:** RDS instance created, all 8 raw tables loaded into `raw` schema, tests passing
- **Session 03:** dbt transformations (upcoming)
