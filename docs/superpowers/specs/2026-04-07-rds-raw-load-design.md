# Basket Craft RDS Raw Load — Design Spec

**Date:** 2026-04-07
**Author:** Brandon Dong
**Status:** Approved

---

## Overview

An EL (Extract-Load) script that extracts all 8 raw tables from the Basket Craft MySQL source database and loads them as-is into a `raw` schema on the AWS RDS PostgreSQL instance. No transformations. This raw layer serves as the source for dbt in Session 03, which will transform the data into a star schema (fact and dimension tables).

**Source:** MySQL at `db.isba.co / basket_craft`
**Destination:** AWS RDS PostgreSQL `basket-craft-db` (us-east-1)
**Pattern:** ELT — Extract + Load raw data first, Transform later (dbt, Session 03)

---

## Section 1: Architecture

```
┌──────────────────────────────────────────────────────┐
│         MySQL  (db.isba.co / basket_craft)           │
│  employees │ order_item_refunds │ order_items        │
│  orders    │ products           │ users              │
│  website_pageviews │ website_sessions               │
└────────────────────┬─────────────────────────────────┘
                     │  rds_load.py
                     │  (pymysql → introspect columns
                     │   → auto-generate DDL
                     │   → truncate + reload)
                     ▼
┌──────────────────────────────────────────────────────┐
│     AWS RDS PostgreSQL  (basket-craft-db)            │
│                                                      │
│  raw schema                                          │
│  ├── employees                                       │
│  ├── order_item_refunds                              │
│  ├── order_items                                     │
│  ├── orders                                          │
│  ├── products                                        │
│  ├── users                                           │
│  ├── website_pageviews                               │
│  └── website_sessions                                │
└──────────────────────────────────────────────────────┘
                     │
                     └──► dbt reads raw.* in Session 03
```

**Run sequence (monthly batch):**
1. `run.py` calls `load_all()` from `rds_load.py` after the existing `extract_all()` step
2. `rds_load.py` connects to both MySQL and RDS using `.env` credentials (`MYSQL_*` and `RDS_*`)
3. For each of the 8 tables: introspect MySQL columns → `CREATE TABLE IF NOT EXISTS` in `raw` schema → `TRUNCATE` → bulk `COPY` data in

---

## Section 2: Components

```
basket-craft-pipeline/
├── .env                      # existing — now also has RDS_* vars
├── pipeline/
│   ├── run.py                # existing — add call to load_all() after extract_all()
│   ├── extract.py            # existing — unchanged
│   ├── db.py                 # existing — add get_rds_conn()
│   ├── rds_load.py           # NEW — EL script for RDS raw schema
│   └── transform.sql         # existing — unchanged
└── tests/
    └── test_rds_load.py      # NEW — smoke test: row counts match MySQL
```

### `pipeline/db.py`
Add `get_rds_conn()` alongside existing `get_mysql_conn()` and `get_pg_conn()`, reading from `RDS_*` env vars (`RDS_HOST`, `RDS_PORT`, `RDS_USER`, `RDS_PASSWORD`, `RDS_DATABASE`).

### `pipeline/rds_load.py`
The core new file:

- **`TABLES`** — constant list of all 8 table names to load
- **`mysql_type_to_pg(type_str)`** — maps MySQL column types to PostgreSQL equivalents:
  - `int` / `bigint` → `INTEGER` / `BIGINT`
  - `varchar(n)` → `VARCHAR(n)`
  - `datetime` / `timestamp` → `TIMESTAMP`
  - `text` / `mediumtext` / `longtext` → `TEXT`
  - `decimal(p,s)` / `double` → `NUMERIC(p,s)` / `DOUBLE PRECISION`
  - `tinyint` / `smallint` → `SMALLINT`
  - Unmapped types → `TEXT` (with warning logged)
- **`create_raw_table(mysql_conn, rds_conn, table)`** — introspects MySQL `DESCRIBE <table>`, generates and executes `CREATE SCHEMA IF NOT EXISTS raw` + `DROP TABLE IF EXISTS raw.<table>` + `CREATE TABLE raw.<table>` with mapped column types
- **`load_table(mysql_conn, rds_conn, table)`** — fetches all rows from MySQL, bulk loads into RDS via `COPY ... FROM STDIN WITH CSV NULL AS ''`, returns row count
- **`load_all(mysql_conn, rds_conn)`** — loops all 8 tables calling `create_raw_table` then `load_table`, returns `dict[table_name, row_count]`

### `pipeline/run.py`
Add `load_all()` call after the existing `extract_all()` step. Log row counts per table using the same `[RDS]` prefix pattern.

### `tests/test_rds_load.py`
One smoke test: call `load_all()`, then for each of the 8 tables assert that `COUNT(*)` in `raw.<table>` on RDS matches `COUNT(*)` in MySQL. This satisfies the Session 02 checkpoint.

---

## Section 3: Error Handling & Testing

### Error Handling

- **Connection failures:** If MySQL or RDS is unreachable, log the error and exit non-zero. No retry — re-run manually.
- **Type mapping gaps:** Unknown MySQL types fall back to `TEXT` with a logged warning. Data is preserved; load does not fail.
- **Idempotent loads:** Each run drops and recreates `raw.*` tables (so schema changes in MySQL are picked up), then reloads from scratch. Safe to re-run anytime.
- **Transactional:** All 8 table loads run inside a single RDS transaction — either all succeed or none do.

### Testing

- **Smoke test (`tests/test_rds_load.py`):** Calls `load_all()` against real MySQL and RDS, asserts row counts in `raw.*` match MySQL source for all 8 tables. This is the Session 02 checkpoint: counts must match exactly.
- No unit tests for type mapping — end-to-end smoke test validates correctness.

---

## Source Tables

| Table | Description |
|---|---|
| `employees` | Internal employee records |
| `order_item_refunds` | Refund records per order item |
| `order_items` | Line items per order |
| `orders` | Order headers |
| `products` | Product catalog (4 rows) |
| `users` | Customer accounts |
| `website_pageviews` | Pageview events |
| `website_sessions` | Web session records |

---

## Credentials

Read from `.env`:

```
MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
RDS_HOST, RDS_PORT, RDS_USER, RDS_PASSWORD, RDS_DATABASE
```
