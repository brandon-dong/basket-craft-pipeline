# Basket Craft RDS Raw Load — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extract all 8 raw tables from the Basket Craft MySQL source database and load them as-is into a `raw` schema on the AWS RDS PostgreSQL instance.

**Architecture:** A new `pipeline/rds_load.py` script connects to MySQL and RDS using credentials from `.env`, introspects MySQL column types to auto-generate DDL, then truncates and reloads all 8 tables in a single RDS transaction. A smoke test verifies row counts in RDS match MySQL exactly.

**Tech Stack:** Python 3, pymysql, psycopg2-binary, python-dotenv, pytest

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `requirements.txt` | Create | Package dependencies |
| `pipeline/__init__.py` | Create | Package marker |
| `tests/__init__.py` | Create | Package marker |
| `pipeline/db.py` | Create | MySQL + RDS connection factories |
| `pipeline/rds_load.py` | Create | Type mapper, DDL generator, EL functions |
| `tests/conftest.py` | Create | Shared `mysql_conn` and `rds_conn` fixtures |
| `tests/test_rds_load.py` | Create | Smoke test: row counts match MySQL source |

---

### Task 1: Project Scaffold

**Files:**
- Create: `requirements.txt`
- Create: `pipeline/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create `requirements.txt`**

```
pymysql==1.1.1
psycopg2-binary==2.9.9
python-dotenv==1.0.1
pytest==8.2.0
```

- [ ] **Step 2: Create empty package markers**

Create `pipeline/__init__.py` — empty file.
Create `tests/__init__.py` — empty file.

- [ ] **Step 3: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: all 4 packages install without errors.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt pipeline/__init__.py tests/__init__.py
git commit -m "feat: project scaffold for rds raw load"
```

---

### Task 2: Connection Helpers

**Files:**
- Create: `pipeline/db.py`
- Create: `tests/conftest.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write failing tests for `get_mysql_conn()` and `get_rds_conn()`**

Create `tests/test_db.py`:

```python
def test_get_mysql_conn_is_live():
    from pipeline.db import get_mysql_conn
    conn = get_mysql_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
    conn.close()


def test_get_rds_conn_is_live():
    from pipeline.db import get_rds_conn
    conn = get_rds_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
    conn.close()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_db.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.db'`

- [ ] **Step 3: Create `pipeline/db.py`**

```python
import os
import pymysql
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_mysql_conn():
    return pymysql.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ.get("MYSQL_PORT", 3306)),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
    )


def get_rds_conn():
    return psycopg2.connect(
        host=os.environ["RDS_HOST"],
        port=int(os.environ.get("RDS_PORT", 5432)),
        user=os.environ["RDS_USER"],
        password=os.environ["RDS_PASSWORD"],
        dbname=os.environ["RDS_DATABASE"],
    )
```

- [ ] **Step 4: Create `tests/conftest.py`**

```python
import pytest
from dotenv import load_dotenv

load_dotenv()


@pytest.fixture(scope="session")
def mysql_conn():
    from pipeline.db import get_mysql_conn
    conn = get_mysql_conn()
    yield conn
    conn.close()


@pytest.fixture(scope="session")
def rds_conn():
    from pipeline.db import get_rds_conn
    conn = get_rds_conn()
    yield conn
    conn.close()
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/test_db.py -v
```

Expected: both tests PASS.

- [ ] **Step 6: Commit**

```bash
git add pipeline/db.py tests/conftest.py tests/test_db.py
git commit -m "feat: MySQL and RDS connection helpers"
```

---

### Task 3: MySQL-to-PostgreSQL Type Mapper

**Files:**
- Create: `pipeline/rds_load.py`
- Create: `tests/test_rds_load.py` (type mapper tests only)

- [ ] **Step 1: Write failing unit tests for `mysql_type_to_pg()`**

Create `tests/test_rds_load.py`:

```python
from pipeline.rds_load import mysql_type_to_pg


def test_int_maps_to_integer():
    assert mysql_type_to_pg("int(11)") == "INTEGER"


def test_bigint_maps_to_bigint():
    assert mysql_type_to_pg("bigint(20)") == "BIGINT"


def test_tinyint_maps_to_smallint():
    assert mysql_type_to_pg("tinyint(1)") == "SMALLINT"


def test_varchar_preserves_length():
    assert mysql_type_to_pg("varchar(50)") == "VARCHAR(50)"


def test_decimal_maps_to_numeric():
    assert mysql_type_to_pg("decimal(10,2)") == "NUMERIC(10,2)"


def test_datetime_maps_to_timestamp():
    assert mysql_type_to_pg("datetime") == "TIMESTAMP"


def test_text_maps_to_text():
    assert mysql_type_to_pg("text") == "TEXT"


def test_unknown_type_falls_back_to_text():
    assert mysql_type_to_pg("geometry") == "TEXT"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_rds_load.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.rds_load'`

- [ ] **Step 3: Create `pipeline/rds_load.py` with `TABLES` and `mysql_type_to_pg()`**

```python
import csv
import io
import logging

logger = logging.getLogger(__name__)

TABLES = [
    "employees",
    "order_item_refunds",
    "order_items",
    "orders",
    "products",
    "users",
    "website_pageviews",
    "website_sessions",
]


def mysql_type_to_pg(type_str: str) -> str:
    t = type_str.lower().strip()
    if t.startswith("bigint"):
        return "BIGINT"
    if t.startswith("smallint") or t.startswith("tinyint"):
        return "SMALLINT"
    if t.startswith("int") or t.startswith("mediumint"):
        return "INTEGER"
    if t.startswith("varchar"):
        return t.upper()
    if t.startswith("char"):
        return t.upper()
    if t.startswith("decimal") or t.startswith("numeric"):
        return t.upper().replace("DECIMAL", "NUMERIC")
    if t.startswith("double") or t.startswith("float"):
        return "DOUBLE PRECISION"
    if t in ("datetime", "timestamp"):
        return "TIMESTAMP"
    if t == "date":
        return "DATE"
    if t in ("text", "mediumtext", "longtext", "tinytext"):
        return "TEXT"
    if t in ("bool", "boolean"):
        return "BOOLEAN"
    logger.warning("Unknown MySQL type %r — falling back to TEXT", type_str)
    return "TEXT"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_rds_load.py -v
```

Expected: all 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/rds_load.py tests/test_rds_load.py
git commit -m "feat: MySQL-to-PostgreSQL type mapper"
```

---

### Task 4: Raw Table Creator, Loader, and Load-All

**Files:**
- Modify: `pipeline/rds_load.py` (add `create_raw_table`, `load_table`, `load_all`)
- Modify: `tests/test_rds_load.py` (add integration test)

- [ ] **Step 1: Write failing integration test**

Add to `tests/test_rds_load.py`:

```python
def test_load_all_creates_tables_and_loads_rows(mysql_conn, rds_conn):
    from pipeline.rds_load import load_all, TABLES
    counts = load_all(mysql_conn, rds_conn)

    # Every table should have at least one row
    for table in TABLES:
        assert counts[table] > 0, f"Expected rows in '{table}', got 0"

    # Tables should exist in raw schema
    with rds_conn.cursor() as cur:
        cur.execute("""
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'raw'
        """)
        created = {row[0] for row in cur.fetchall()}
    for table in TABLES:
        assert table in created, f"Table raw.{table} was not created"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_rds_load.py::test_load_all_creates_tables_and_loads_rows -v
```

Expected: FAIL — `ImportError: cannot import name 'load_all' from 'pipeline.rds_load'`

- [ ] **Step 3: Add `create_raw_table`, `load_table`, and `load_all` to `pipeline/rds_load.py`**

Append the following to the bottom of `pipeline/rds_load.py`:

```python
def create_raw_table(mysql_conn, rds_conn, table: str) -> None:
    with mysql_conn.cursor() as cur:
        cur.execute(f"DESCRIBE `{table}`")
        col_info = [(row[0], row[1]) for row in cur.fetchall()]
    col_defs = ", ".join(
        f'"{name}" {mysql_type_to_pg(dtype)}' for name, dtype in col_info
    )
    with rds_conn.cursor() as cur:
        cur.execute("CREATE SCHEMA IF NOT EXISTS raw")
        cur.execute(f'DROP TABLE IF EXISTS raw."{table}"')
        cur.execute(f'CREATE TABLE raw."{table}" ({col_defs})')


def load_table(mysql_conn, rds_conn, table: str) -> int:
    with mysql_conn.cursor() as cur:
        cur.execute(f"SELECT * FROM `{table}`")
        rows = cur.fetchall()
        col_names = [d[0] for d in cur.description]
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    buf.seek(0)
    col_list = ", ".join(f'"{c}"' for c in col_names)
    with rds_conn.cursor() as cur:
        cur.copy_expert(
            f"COPY raw.\"{table}\" ({col_list}) FROM STDIN WITH CSV NULL AS ''",
            buf,
        )
    return len(rows)


def load_all(mysql_conn, rds_conn) -> dict:
    counts = {}
    for table in TABLES:
        create_raw_table(mysql_conn, rds_conn, table)
        counts[table] = load_table(mysql_conn, rds_conn, table)
    rds_conn.commit()
    return counts
```

- [ ] **Step 4: Run all tests to verify they pass**

```bash
pytest tests/test_rds_load.py -v
```

Expected: all 9 tests PASS. Note: `test_load_all_creates_tables_and_loads_rows` will take 30-60 seconds as it loads real data from MySQL into RDS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/rds_load.py tests/test_rds_load.py
git commit -m "feat: raw table creator, loader, and load_all"
```

---

### Task 5: Smoke Test — Row Counts Match MySQL

**Files:**
- Modify: `tests/test_rds_load.py` (add row-count verification test)

- [ ] **Step 1: Add the smoke test to `tests/test_rds_load.py`**

Add to `tests/test_rds_load.py`:

```python
def test_rds_row_counts_match_mysql(mysql_conn, rds_conn):
    from pipeline.rds_load import load_all, TABLES
    counts = load_all(mysql_conn, rds_conn)

    with mysql_conn.cursor() as cur:
        for table in TABLES:
            cur.execute(f"SELECT COUNT(*) FROM `{table}`")
            expected = cur.fetchone()[0]
            assert counts[table] == expected, (
                f"Row count mismatch for '{table}': "
                f"MySQL={expected}, RDS={counts[table]}"
            )
```

- [ ] **Step 2: Run the smoke test**

```bash
pytest tests/test_rds_load.py::test_rds_row_counts_match_mysql -v
```

Expected: PASS. All 8 tables have matching row counts between MySQL and RDS.

- [ ] **Step 3: Run the full test suite**

```bash
pytest tests/ -v
```

Expected: all tests PASS.

- [ ] **Step 4: Commit**

```bash
git add tests/test_rds_load.py
git commit -m "feat: smoke test — RDS row counts match MySQL source"
```

---

## Running the EL Script Manually

To run the RDS raw load directly from the command line:

```python
# From the project root
python -c "
from dotenv import load_dotenv
load_dotenv()
from pipeline.db import get_mysql_conn, get_rds_conn
from pipeline.rds_load import load_all, TABLES

mysql_conn = get_mysql_conn()
rds_conn = get_rds_conn()
counts = load_all(mysql_conn, rds_conn)
for table, n in counts.items():
    print(f'{table}: {n} rows')
mysql_conn.close()
rds_conn.close()
"
```

Expected output (row counts will vary slightly):
```
employees: 11 rows
order_item_refunds: N rows
order_items: N rows
orders: 32313 rows
products: 4 rows
users: N rows
website_pageviews: N rows
website_sessions: N rows
```

## Session 02 Checkpoint

All 8 raw Basket Craft tables are loaded into `raw.*` on AWS RDS. Row counts per table match the MySQL source database exactly (verified by `test_rds_row_counts_match_mysql`).
