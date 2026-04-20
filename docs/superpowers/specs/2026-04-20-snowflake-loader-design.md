# Snowflake Loader — Design Spec

**Date:** 2026-04-20
**Author:** Brandon Dong

## Overview

A standalone Python module (`pipeline/snowflake_load.py`) that reads all 8 raw tables from the AWS RDS PostgreSQL `raw` schema and loads them into Snowflake's `raw` schema using a full-refresh strategy. Mirrors the structure and interface of the existing `pipeline/rds_load.py`.

## Goals

- Load all 8 Basket Craft source tables into Snowflake `raw` schema
- Full-refresh on every run (CREATE OR REPLACE + write_pandas)
- Identifiers created as UPPERCASE to ensure dbt compatibility next session
- Callable as a standalone script: `python -m pipeline.snowflake_load`

## Non-Goals

- Incremental / upsert loading
- Integration into `run.py` (local pipeline orchestrator)
- Schema drift validation (handled upstream in extract.py for the local pipeline)

## Files Changed

| File | Change |
|---|---|
| `pipeline/db.py` | Add `get_snowflake_conn()` reading 6 `SNOWFLAKE_*` env vars |
| `pipeline/snowflake_load.py` | New module — `load_table()`, `load_all()`, `__main__` block |
| `requirements.txt` | Add `snowflake-connector-python` and `pandas` |

## Data Flow

For each of the 8 tables:

1. **Read** — `SELECT * FROM raw."<table>"` via psycopg2 into a pandas DataFrame
2. **Uppercase columns** — rename all DataFrame columns to uppercase (`df.columns.str.upper()`)
3. **Load** — `write_pandas(sf_conn, df, table_name=TABLE_UPPER, schema="RAW", database="BASKET_CRAFT", quote_identifiers=False, overwrite=True, auto_create_table=True)`

`overwrite=True` drops and recreates the table on each run (full-refresh). `auto_create_table=True` infers the DDL from the DataFrame dtypes — no manual type mapping required. `write_pandas` handles PUT + COPY internally; no manual staging code required.

## Identifier Casing

All Snowflake objects are created UPPERCASE and all SQL uses lowercase unquoted identifiers. Snowflake normalizes unquoted identifiers to uppercase, so the two meet in the middle. `quote_identifiers=False` is passed to `write_pandas` to enforce this. This is required for dbt compatibility.

## Connection

`get_snowflake_conn()` in `db.py` reads the following env vars (already present in `.env`):

```
SNOWFLAKE_ACCOUNT
SNOWFLAKE_USER
SNOWFLAKE_PASSWORD
SNOWFLAKE_ROLE
SNOWFLAKE_WAREHOUSE
SNOWFLAKE_DATABASE
SNOWFLAKE_SCHEMA
```

## API

```python
# pipeline/snowflake_load.py
TABLES: list[str]  # same 8 tables as rds_load.py

def load_table(rds_conn, sf_conn, table: str) -> int:
    """Loads one table. Returns row count."""

def load_all(rds_conn, sf_conn) -> dict[str, int]:
    """Loads all tables. Returns {table: row_count}."""
```

## Error Handling

- `load_all` logs and re-raises on any exception
- Snowflake connections are autocommit; `write_pandas` manages its own transaction — no explicit rollback needed
- Connections closed in `finally` block in `__main__`

## Entry Point

```bash
python -m pipeline.snowflake_load
```

Prints per-table row counts, mirrors output style of `run.py`.

## Tables

`employees`, `order_item_refunds`, `order_items`, `orders`, `products`, `users`, `website_pageviews`, `website_sessions`
