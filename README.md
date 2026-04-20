# Basket Craft Pipeline

ELT pipeline for the Basket Craft e-commerce database. Extracts raw data from a MySQL source and loads it into AWS RDS PostgreSQL for downstream transformation with dbt.

## Architecture

```
MySQL (db.isba.co/basket_craft)
        │
        │  pipeline/rds_load.py
        ▼
AWS RDS PostgreSQL (basket-craft-db, us-east-1)
  raw schema
  ├── employees
  ├── order_item_refunds
  ├── order_items
  ├── orders
  ├── products
  ├── users
  ├── website_pageviews
  └── website_sessions
        │
        ├──► dbt
        │
        │  pipeline/snowflake_load.py
        ▼
Snowflake (BASKET_CRAFT.RAW)
  ├── EMPLOYEES
  ├── ORDER_ITEM_REFUNDS
  ├── ORDER_ITEMS
  ├── ORDERS
  ├── PRODUCTS
  ├── USERS
  ├── WEBSITE_PAGEVIEWS
  └── WEBSITE_SESSIONS
```

## Setup

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Configure credentials**

Copy the `.env` template and fill in your values:
```
MYSQL_HOST=db.isba.co
MYSQL_PORT=3306
MYSQL_USER=analyst
MYSQL_PASSWORD=go_lions
MYSQL_DATABASE=basket_craft

RDS_HOST=basket-craft-db.cy5og4u6mrh5.us-east-1.rds.amazonaws.com
RDS_PORT=5432
RDS_USER=student
RDS_PASSWORD=go_lions
RDS_DATABASE=basket_craft

SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_USER=your_user
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_ROLE=your_role
SNOWFLAKE_WAREHOUSE=your_warehouse
SNOWFLAKE_DATABASE=BASKET_CRAFT
SNOWFLAKE_SCHEMA=RAW
```

## Running the Pipeline

Load all 8 raw tables from MySQL into RDS:

```python
python -c "
from dotenv import load_dotenv
load_dotenv()
from pipeline.db import get_mysql_conn, get_rds_conn
from pipeline.rds_load import load_all

mysql_conn = get_mysql_conn()
rds_conn = get_rds_conn()
counts = load_all(mysql_conn, rds_conn)
for table, n in counts.items():
    print(f'{table}: {n} rows')
mysql_conn.close()
rds_conn.close()
"
```

Load all 8 raw tables from RDS into Snowflake:

```bash
python -m pipeline.snowflake_load
```

## Running Tests

```bash
python -m pytest tests/ -v
```

12 tests — 2 live connection checks, 8 type-mapper unit tests, 2 integration tests (including row-count parity check against MySQL source).

## AWS RDS Instance

| Setting | Value |
|---|---|
| Instance | `basket-craft-db` |
| Region | `us-east-1` |
| Engine | PostgreSQL 17.6 |
| Host | `basket-craft-db.cy5og4u6mrh5.us-east-1.rds.amazonaws.com` |
| Port | `5432` |
| Database | `basket_craft` |
| Schema | `raw` |
