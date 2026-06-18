# Snowflake Loader Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `pipeline/snowflake_load.py` that reads all 8 raw tables from AWS RDS PostgreSQL and loads them into Snowflake's `raw` schema using a full-refresh strategy.

**Architecture:** Standalone module mirroring `rds_load.py`. For each table: fetch from RDS into a pandas DataFrame, uppercase column names, then call `write_pandas(..., overwrite=True, auto_create_table=True, quote_identifiers=False)` to drop-and-recreate the Snowflake table. `get_snowflake_conn()` added to `db.py` alongside existing connection helpers.

**Tech Stack:** `snowflake-connector-python`, `pandas`, `psycopg2` (existing), `python-dotenv` (existing)

---

## File Map

| Action | Path | Responsibility |
|---|---|---|
| Modify | `requirements.txt` | Add `snowflake-connector-python` and `pandas` |
| Modify | `pipeline/db.py` | Add `get_snowflake_conn()` |
| Modify | `tests/conftest.py` | Add `sf_conn` and `snowflake_loaded_counts` fixtures |
| Modify | `tests/test_db.py` | Add `test_get_snowflake_conn_is_live()` |
| Create | `pipeline/snowflake_load.py` | `TABLES`, `load_table()`, `load_all()`, `__main__` |
| Create | `tests/test_snowflake_load.py` | Integration tests: row counts match RDS |

---

## Task 1: Add Dependencies

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Add packages to requirements.txt**

Open `requirements.txt` and add these two lines:

```
snowflake-connector-python
pandas
```

The final file should look like:
```
pymysql==1.1.1
psycopg2-binary==2.9.11
python-dotenv==1.0.1
pytest==8.2.0
snowflake-connector-python
pandas
```

- [ ] **Step 2: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: packages install without errors. Snowflake connector pulls in several sub-dependencies (cryptography, pyOpenSSL, etc.) — this is normal.

- [ ] **Step 3: Verify imports work**

```bash
python -c "import snowflake.connector; import pandas; print('OK')"
```

Expected output: `OK`

- [ ] **Step 4: Commit**

```bash
git add requirements.txt
git commit -m "chore: add snowflake-connector-python and pandas dependencies"
```

---

## Task 2: Add `get_snowflake_conn()` to `pipeline/db.py`

**Files:**
- Modify: `pipeline/db.py`
- Modify: `tests/test_db.py`

- [ ] **Step 1: Write the failing test**

Add to the bottom of `tests/test_db.py`:

```python
def test_get_snowflake_conn_is_live():
    from pipeline.db import get_snowflake_conn
    conn = get_snowflake_conn()
    cur = conn.cursor()
    cur.execute("SELECT 1")
    assert cur.fetchone() == (1,)
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_db.py::test_get_snowflake_conn_is_live -v
```

Expected: FAIL with `ImportError: cannot import name 'get_snowflake_conn'`

- [ ] **Step 3: Implement `get_snowflake_conn()` in `pipeline/db.py`**

Add this import at the top of `pipeline/db.py` (after the existing imports):

```python
import snowflake.connector
```

Add this function after `get_pg_conn()`:

```python
def get_snowflake_conn():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema=os.environ["SNOWFLAKE_SCHEMA"],
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_db.py::test_get_snowflake_conn_is_live -v
```

Expected: PASS

- [ ] **Step 5: Add `sf_conn` and `snowflake_loaded_counts` fixtures to `tests/conftest.py`**

Add these two fixtures at the bottom of `tests/conftest.py`:

```python
@pytest.fixture(scope="session")
def sf_conn():
    from pipeline.db import get_snowflake_conn
    conn = get_snowflake_conn()
    yield conn
    conn.close()


@pytest.fixture(scope="session")
def snowflake_loaded_counts(rds_conn, sf_conn):
    from pipeline.snowflake_load import load_all
    return load_all(rds_conn, sf_conn)
```

- [ ] **Step 6: Commit**

```bash
git add pipeline/db.py tests/test_db.py tests/conftest.py
git commit -m "feat: add get_snowflake_conn() and Snowflake test fixtures"
```

---

## Task 3: Write Failing Tests for `pipeline/snowflake_load.py`

**Files:**
- Create: `tests/test_snowflake_load.py`

- [ ] **Step 1: Create `tests/test_snowflake_load.py` with all tests**

```python
def test_load_all_returns_nonzero_counts(snowflake_loaded_counts):
    from pipeline.snowflake_load import TABLES
    for table in TABLES:
        assert snowflake_loaded_counts[table] > 0, (
            f"Expected rows in Snowflake '{table}', got 0"
        )


def test_snowflake_tables_exist(snowflake_loaded_counts, sf_conn):
    from pipeline.snowflake_load import TABLES
    with sf_conn.cursor() as cur:
        cur.execute("""
            SELECT table_name
            FROM basket_craft.information_schema.tables
            WHERE table_schema = 'RAW'
        """)
        created = {row[0].lower() for row in cur.fetchall()}
    for table in TABLES:
        assert table in created, f"Table RAW.{table.upper()} not found in Snowflake"


def test_snowflake_row_counts_match_rds(snowflake_loaded_counts, rds_conn):
    from pipeline.snowflake_load import TABLES
    with rds_conn.cursor() as cur:
        for table in TABLES:
            cur.execute(f'SELECT COUNT(*) FROM raw."{table}"')
            expected = cur.fetchone()[0]
            assert snowflake_loaded_counts[table] == expected, (
                f"Row count mismatch for '{table}': "
                f"RDS={expected}, Snowflake={snowflake_loaded_counts[table]}"
            )


def test_snowflake_columns_are_uppercase(snowflake_loaded_counts, sf_conn):
    with sf_conn.cursor() as cur:
        cur.execute("""
            SELECT column_name
            FROM basket_craft.information_schema.columns
            WHERE table_schema = 'RAW' AND table_name = 'ORDERS'
        """)
        cols = [row[0] for row in cur.fetchall()]
    assert all(c == c.upper() for c in cols), (
        f"Found lowercase column names in Snowflake ORDERS: "
        f"{[c for c in cols if c != c.upper()]}"
    )
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_snowflake_load.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pipeline.snowflake_load'`

- [ ] **Step 3: Commit the failing tests**

```bash
git add tests/test_snowflake_load.py
git commit -m "test: add failing tests for Snowflake loader"
```

---

## Task 4: Implement `pipeline/snowflake_load.py`

**Files:**
- Create: `pipeline/snowflake_load.py`

- [ ] **Step 1: Create `pipeline/snowflake_load.py`**

```python
import logging
import sys

import pandas as pd
from snowflake.connector.pandas_tools import write_pandas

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


def load_table(rds_conn, sf_conn, table: str) -> int:
    with rds_conn.cursor() as cur:
        cur.execute(f'SELECT * FROM raw."{table}"')
        rows = cur.fetchall()
        col_names = [d[0].upper() for d in cur.description]

    df = pd.DataFrame(rows, columns=col_names)

    success, nchunks, nrows, *_ = write_pandas(
        conn=sf_conn,
        df=df,
        table_name=table.upper(),
        database=sf_conn.database.upper(),
        schema="RAW",
        quote_identifiers=False,
        overwrite=True,
        auto_create_table=True,
    )
    return nrows


def load_all(rds_conn, sf_conn) -> dict:
    counts = {}
    try:
        for table in TABLES:
            counts[table] = load_table(rds_conn, sf_conn, table)
    except Exception:
        logger.exception("load_all failed")
        raise
    return counts


if __name__ == "__main__":
    from pipeline.db import get_rds_conn, get_snowflake_conn

    print("[SNOWFLAKE] Starting Basket Craft Snowflake load")
    rds_conn = None
    sf_conn = None
    try:
        rds_conn = get_rds_conn()
        sf_conn = get_snowflake_conn()
        counts = load_all(rds_conn, sf_conn)
        for table, n in counts.items():
            print(f"[SNOWFLAKE] {table}: {n} rows")
    except Exception as e:
        print(f"[ERROR] Snowflake load failed: {e}", file=sys.stderr)
        raise RuntimeError("Snowflake load failed") from e
    finally:
        if rds_conn is not None:
            rds_conn.close()
        if sf_conn is not None:
            sf_conn.close()
    print("[SNOWFLAKE] Done.")
```

- [ ] **Step 2: Run all Snowflake tests to verify they pass**

```bash
python -m pytest tests/test_snowflake_load.py -v
```

Expected: all 4 tests PASS. Each table should report > 0 rows and match the RDS counts.

- [ ] **Step 3: Run the full test suite to check for regressions**

```bash
python -m pytest tests/test_extract.py tests/test_transform.py tests/test_smoke.py tests/test_db.py -v
```

Expected: all existing tests still PASS.

- [ ] **Step 4: Smoke-run the loader as a script**

```bash
python -m pipeline.snowflake_load
```

Expected output (row counts will vary):
```
[SNOWFLAKE] Starting Basket Craft Snowflake load
[SNOWFLAKE] employees: 11 rows
[SNOWFLAKE] order_item_refunds: 1208 rows
[SNOWFLAKE] order_items: 49515 rows
[SNOWFLAKE] orders: 32313 rows
[SNOWFLAKE] products: 72 rows
[SNOWFLAKE] users: 30291 rows
[SNOWFLAKE] website_pageviews: 1188124 rows
[SNOWFLAKE] website_sessions: 472871 rows
[SNOWFLAKE] Done.
```

- [ ] **Step 5: Commit**

```bash
git add pipeline/snowflake_load.py
git commit -m "feat: add Snowflake loader — RDS raw schema -> Snowflake raw schema"
```
