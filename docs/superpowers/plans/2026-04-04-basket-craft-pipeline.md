# Basket Craft Monthly Sales Pipeline — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a monthly batch ELT pipeline that extracts sales data from MySQL into PostgreSQL staging tables, then transforms it into `analytics.monthly_sales_summary` for the monthly sales dashboard.

**Architecture:** Python scripts extract `orders`, `order_items`, and `products` from MySQL in full on each run, load them into PostgreSQL staging tables (truncate + reload), then execute a SQL aggregation query to build the flat mart table. Everything runs inside transactions so partial failures leave the destination in a consistent state.

**Tech Stack:** Python 3, pymysql, psycopg2-binary, python-dotenv, PostgreSQL 16 (Docker), pytest

---

### Task 1: Project Scaffold

**Files:**
- Create: `docker-compose.yml`
- Create: `requirements.txt`
- Modify: `.env`
- Create: `pipeline/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create `docker-compose.yml`**

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: basket_craft
      POSTGRES_PASSWORD: basket_craft
      POSTGRES_DB: basket_craft
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

- [ ] **Step 2: Add PostgreSQL vars to `.env`**

Append these lines to the existing `.env` (keep the MYSQL_* lines):

```
PG_HOST=localhost
PG_PORT=5432
PG_USER=basket_craft
PG_PASSWORD=basket_craft
PG_DATABASE=basket_craft
```

- [ ] **Step 3: Create `requirements.txt`**

```
pymysql==1.1.1
psycopg2-binary==2.9.9
python-dotenv==1.0.1
pytest==8.2.0
```

- [ ] **Step 4: Create empty init files**

Create `pipeline/__init__.py` and `tests/__init__.py` — both empty files.

- [ ] **Step 5: Start Docker and verify Postgres is reachable**

```bash
docker compose up -d
```

Expected: container starts. Then verify:

```bash
docker compose ps
```

Expected output includes `postgres` with status `running`.

- [ ] **Step 6: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: all packages install without errors.

- [ ] **Step 7: Commit**

```bash
git add docker-compose.yml requirements.txt .env pipeline/__init__.py tests/__init__.py
git commit -m "feat: project scaffold — docker, deps, env"
```

---

### Task 2: Database Connection Helpers

**Files:**
- Create: `pipeline/db.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write failing test for `get_pg_conn()`**

Create `tests/conftest.py`:

```python
import os
import pytest
import psycopg2
from dotenv import load_dotenv

load_dotenv()


@pytest.fixture(scope="session")
def pg_conn():
    conn = psycopg2.connect(
        host=os.environ.get("PG_HOST", "localhost"),
        port=int(os.environ.get("PG_PORT", 5432)),
        user=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
        dbname=os.environ["PG_DATABASE"],
    )
    yield conn
    conn.close()
```

Create `tests/test_extract.py` with just this test for now:

```python
def test_get_pg_conn_is_live(pg_conn):
    with pg_conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_extract.py::test_get_pg_conn_is_live -v
```

Expected: FAIL — `KeyError: 'PG_USER'` (db.py not created yet, but conftest needs the env vars; if .env is loaded this may pass the fixture but let's verify the fixture connects).

> If this test already passes (conftest connects directly), that's fine — proceed.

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


def get_pg_conn():
    return psycopg2.connect(
        host=os.environ.get("PG_HOST", "localhost"),
        port=int(os.environ.get("PG_PORT", 5432)),
        user=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
        dbname=os.environ["PG_DATABASE"],
    )
```

Add a second test to `tests/test_extract.py`:

```python
def test_get_mysql_conn_is_live():
    from pipeline.db import get_mysql_conn
    conn = get_mysql_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
    conn.close()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_extract.py -v
```

Expected: both tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/db.py tests/conftest.py tests/test_extract.py
git commit -m "feat: database connection helpers"
```

---

### Task 3: Staging & Analytics DDL

**Files:**
- Create: `pipeline/schema.sql`
- Modify: `pipeline/extract.py` (create it with `create_schemas()`)
- Modify: `tests/conftest.py` (add `setup_schemas` session fixture)
- Modify: `tests/test_extract.py` (add DDL test)

- [ ] **Step 1: Write failing test for `create_schemas()`**

Add to `tests/test_extract.py`:

```python
def test_create_schemas_creates_stg_orders(pg_conn):
    from pipeline.extract import create_schemas
    create_schemas(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_schema = 'staging' AND table_name = 'stg_orders'
            )
        """)
        assert cur.fetchone()[0] is True
    pg_conn.commit()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_extract.py::test_create_schemas_creates_stg_orders -v
```

Expected: FAIL — `ImportError: cannot import name 'create_schemas'`

- [ ] **Step 3: Create `pipeline/schema.sql`**

```sql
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
```

- [ ] **Step 4: Create `pipeline/extract.py` with `create_schemas()`**

```python
import csv
import io
import os

EXPECTED_COLUMNS = {
    "orders":      {"order_id", "created_at"},
    "order_items": {"order_id", "product_id", "price_usd"},
    "products":    {"product_id", "product_name"},
}

TABLE_MAP = [
    ("orders",      "staging.stg_orders"),
    ("order_items", "staging.stg_order_items"),
    ("products",    "staging.stg_products"),
]

_SCHEMA_SQL = os.path.join(os.path.dirname(__file__), "schema.sql")


def create_schemas(pg_conn) -> None:
    with open(_SCHEMA_SQL) as f:
        sql = f.read()
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()
```

- [ ] **Step 5: Add `setup_schemas` fixture to `tests/conftest.py`**

Add after the `pg_conn` fixture:

```python
@pytest.fixture(scope="session", autouse=True)
def setup_schemas(pg_conn):
    from pipeline.extract import create_schemas
    create_schemas(pg_conn)
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
pytest tests/test_extract.py -v
```

Expected: all 3 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add pipeline/schema.sql pipeline/extract.py tests/conftest.py tests/test_extract.py
git commit -m "feat: staging and analytics DDL"
```

---

### Task 4: Schema Drift Validator

**Files:**
- Modify: `pipeline/extract.py` (add `check_schema()`)
- Modify: `tests/test_extract.py` (add unit tests)

- [ ] **Step 1: Write failing tests for `check_schema()`**

Add to `tests/test_extract.py`:

```python
def test_check_schema_raises_when_column_missing():
    from pipeline.extract import check_schema
    import pytest
    with pytest.raises(ValueError, match="Schema drift"):
        check_schema(
            actual={"order_id", "price_usd"},
            expected={"order_id", "created_at", "price_usd"},
            table_name="orders",
        )


def test_check_schema_passes_when_all_columns_present():
    from pipeline.extract import check_schema
    # extra columns in actual are fine — only check that expected ones exist
    check_schema(
        actual={"order_id", "created_at", "price_usd", "cogs_usd"},
        expected={"order_id", "created_at", "price_usd"},
        table_name="orders",
    )
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_extract.py::test_check_schema_raises_when_column_missing tests/test_extract.py::test_check_schema_passes_when_all_columns_present -v
```

Expected: FAIL — `ImportError: cannot import name 'check_schema'`

- [ ] **Step 3: Add `check_schema()` to `pipeline/extract.py`**

Add after the `TABLE_MAP` constant:

```python
def check_schema(actual: set, expected: set, table_name: str) -> None:
    missing = expected - actual
    if missing:
        raise ValueError(
            f"Schema drift in '{table_name}': missing columns {missing}"
        )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_extract.py -v
```

Expected: all 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/extract.py tests/test_extract.py
git commit -m "feat: schema drift validator"
```

---

### Task 5: Table Extractor

**Files:**
- Modify: `pipeline/extract.py` (add `load_table()`, `extract_all()`)
- Modify: `tests/test_extract.py` (add integration test)

- [ ] **Step 1: Write failing integration test for `extract_all()`**

Add to `tests/test_extract.py`:

```python
def test_extract_all_loads_rows(pg_conn):
    from pipeline.db import get_mysql_conn
    from pipeline.extract import extract_all
    mysql_conn = get_mysql_conn()
    counts = extract_all(mysql_conn, pg_conn)
    mysql_conn.close()
    assert counts["orders"] > 0
    assert counts["order_items"] > 0
    assert counts["products"] > 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_extract.py::test_extract_all_loads_rows -v
```

Expected: FAIL — `ImportError: cannot import name 'extract_all'`

- [ ] **Step 3: Add `load_table()` and `extract_all()` to `pipeline/extract.py`**

Add after `check_schema()`:

```python
def load_table(mysql_conn, pg_conn, mysql_table: str, pg_table: str) -> int:
    with mysql_conn.cursor() as cur:
        cur.execute(f"SELECT * FROM `{mysql_table}`")
        rows = cur.fetchall()
        columns = [d[0] for d in cur.description]

    check_schema(set(columns), EXPECTED_COLUMNS[mysql_table], mysql_table)

    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    for row in rows:
        writer.writerow([v if v is not None else "" for v in row])
    buf.seek(0)

    with pg_conn.cursor() as cur:
        cur.execute(f"TRUNCATE {pg_table}")
        cur.copy_expert(
            f"COPY {pg_table} ({', '.join(columns)}) FROM STDIN WITH CSV NULL AS ''",
            buf,
        )
    pg_conn.commit()
    return len(rows)


def extract_all(mysql_conn, pg_conn) -> dict:
    counts = {}
    for mysql_table, pg_table in TABLE_MAP:
        counts[mysql_table] = load_table(mysql_conn, pg_conn, mysql_table, pg_table)
    return counts
```

- [ ] **Step 4: Run all tests to verify they pass**

```bash
pytest tests/test_extract.py -v
```

Expected: all 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/extract.py tests/test_extract.py
git commit -m "feat: MySQL-to-staging extractor"
```

---

### Task 6: Transform SQL & Unit Tests

**Files:**
- Create: `tests/fixtures/products.csv`
- Create: `tests/fixtures/orders.csv`
- Create: `tests/fixtures/order_items.csv`
- Modify: `tests/conftest.py` (add `staging_fixtures` fixture)
- Create: `pipeline/transform.sql`
- Create: `tests/test_transform.py`

- [ ] **Step 1: Create fixture CSV files**

Create `tests/fixtures/products.csv`:

```csv
product_id,created_at,product_name,description
1,2023-01-01 00:00:00,The Original Gift Basket,A gift basket
2,2023-01-01 00:00:00,The Valentine's Gift Basket,A valentine basket
```

Create `tests/fixtures/orders.csv`:

```csv
order_id,created_at,website_session_id,user_id,primary_product_id,items_purchased,price_usd,cogs_usd
1,2024-01-15 10:00:00,1,1,1,1,49.99,20.00
2,2024-01-20 11:00:00,2,2,2,1,59.99,25.00
3,2024-02-10 12:00:00,3,3,1,1,49.99,20.00
```

Create `tests/fixtures/order_items.csv`:

```csv
order_item_id,created_at,order_id,product_id,is_primary_item,price_usd,cogs_usd
1,2024-01-15 10:00:00,1,1,1,49.99,20.00
2,2024-01-20 11:00:00,2,2,1,59.99,25.00
3,2024-02-10 12:00:00,3,1,1,49.99,20.00
```

Expected transform output from these fixtures:

| month | product_name | order_count | gross_revenue | avg_order_value |
|-------|-------------|-------------|---------------|-----------------|
| 2024-01-01 | The Original Gift Basket | 1 | 49.99 | 49.99 |
| 2024-01-01 | The Valentine's Gift Basket | 1 | 59.99 | 59.99 |
| 2024-02-01 | The Original Gift Basket | 1 | 49.99 | 49.99 |

- [ ] **Step 2: Add `staging_fixtures` to `tests/conftest.py`**

Add after the `setup_schemas` fixture:

```python
_FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
def staging_fixtures(pg_conn):
    cur = pg_conn.cursor()
    cur.execute(
        "TRUNCATE staging.stg_orders, staging.stg_order_items, "
        "staging.stg_products, analytics.monthly_sales_summary"
    )
    for table, filename in [
        ("staging.stg_orders",      "orders.csv"),
        ("staging.stg_order_items", "order_items.csv"),
        ("staging.stg_products",    "products.csv"),
    ]:
        with open(os.path.join(_FIXTURES_DIR, filename)) as f:
            cur.copy_expert(f"COPY {table} FROM STDIN WITH CSV HEADER", f)
    pg_conn.commit()
    yield
    cur.execute(
        "TRUNCATE staging.stg_orders, staging.stg_order_items, "
        "staging.stg_products, analytics.monthly_sales_summary"
    )
    pg_conn.commit()
    cur.close()
```

Also add `import os` to the top of `conftest.py`.

- [ ] **Step 3: Write failing tests in `tests/test_transform.py`**

```python
import os
from decimal import Decimal
import pytest

_TRANSFORM_SQL = os.path.join(
    os.path.dirname(__file__), "..", "pipeline", "transform.sql"
)


def _run_transform(pg_conn):
    with open(_TRANSFORM_SQL) as f:
        sql = f.read()
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()


def test_transform_produces_three_rows(pg_conn, staging_fixtures):
    _run_transform(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM analytics.monthly_sales_summary")
        assert cur.fetchone()[0] == 3


def test_transform_jan_original_basket(pg_conn, staging_fixtures):
    _run_transform(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute("""
            SELECT order_count, gross_revenue, avg_order_value
            FROM analytics.monthly_sales_summary
            WHERE month = '2024-01-01'
              AND product_name = 'The Original Gift Basket'
        """)
        row = cur.fetchone()
    assert row == (1, Decimal("49.99"), Decimal("49.99"))


def test_transform_avg_order_value_equals_revenue_over_count(pg_conn, staging_fixtures):
    _run_transform(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT gross_revenue, avg_order_value, order_count "
            "FROM analytics.monthly_sales_summary"
        )
        rows = cur.fetchall()
    assert len(rows) > 0
    for gross, avg, count in rows:
        assert avg == round(gross / count, 2)
```

- [ ] **Step 4: Run tests to verify they fail**

```bash
pytest tests/test_transform.py -v
```

Expected: FAIL — `FileNotFoundError: transform.sql` (file doesn't exist yet)

- [ ] **Step 5: Create `pipeline/transform.sql`**

```sql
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
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
pytest tests/test_transform.py -v
```

Expected: all 3 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add pipeline/transform.sql tests/fixtures/ tests/conftest.py tests/test_transform.py
git commit -m "feat: transform SQL and unit tests"
```

---

### Task 7: Orchestrator & Smoke Test

**Files:**
- Create: `pipeline/run.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Write failing smoke test in `tests/test_smoke.py`**

```python
def test_pipeline_end_to_end(pg_conn):
    from pipeline.run import run
    run()
    with pg_conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM analytics.monthly_sales_summary")
        count = cur.fetchone()[0]
    pg_conn.commit()
    assert count > 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_smoke.py -v
```

Expected: FAIL — `ImportError: cannot import name 'run'`

- [ ] **Step 3: Create `pipeline/run.py`**

```python
import os
import sys

from pipeline.db import get_mysql_conn, get_pg_conn
from pipeline.extract import create_schemas, extract_all

_TRANSFORM_SQL = os.path.join(os.path.dirname(__file__), "transform.sql")


def run() -> None:
    print("[PIPELINE] Starting Basket Craft monthly sales pipeline")

    try:
        mysql_conn = get_mysql_conn()
        pg_conn = get_pg_conn()
    except Exception as e:
        print(f"[ERROR] Connection failed: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        print("[SETUP] Creating schemas...")
        create_schemas(pg_conn)

        print("[EXTRACT] Loading staging tables...")
        counts = extract_all(mysql_conn, pg_conn)
        for table, n in counts.items():
            print(f"[EXTRACT] {table}: {n} rows")

        print("[TRANSFORM] Rebuilding analytics.monthly_sales_summary...")
        with open(_TRANSFORM_SQL) as f:
            sql = f.read()
        with pg_conn.cursor() as cur:
            cur.execute(sql)

        with pg_conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM analytics.monthly_sales_summary")
            n = cur.fetchone()[0]
        pg_conn.commit()
        print(f"[TRANSFORM] analytics.monthly_sales_summary: {n} rows")

    except Exception as e:
        pg_conn.rollback()
        print(f"[ERROR] Pipeline failed: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        mysql_conn.close()
        pg_conn.close()

    print("[PIPELINE] Done.")


if __name__ == "__main__":
    run()
```

- [ ] **Step 4: Run all tests to verify they pass**

```bash
pytest tests/ -v
```

Expected: all tests PASS. Final output includes `analytics.monthly_sales_summary: N rows` in stdout.

- [ ] **Step 5: Verify the pipeline runs from the command line**

```bash
python -m pipeline.run
```

Expected output:
```
[PIPELINE] Starting Basket Craft monthly sales pipeline
[SETUP] Creating schemas...
[EXTRACT] Loading staging tables...
[EXTRACT] orders: 32313 rows
[EXTRACT] order_items: <N> rows
[EXTRACT] products: 4 rows
[TRANSFORM] Rebuilding analytics.monthly_sales_summary...
[TRANSFORM] analytics.monthly_sales_summary: <N> rows
[PIPELINE] Done.
```

- [ ] **Step 6: Commit**

```bash
git add pipeline/run.py tests/test_smoke.py
git commit -m "feat: orchestrator and smoke test — pipeline complete"
```

---

## Running the Pipeline

**Monthly run:**
```bash
python -m pipeline.run
```

**Run tests:**
```bash
pytest tests/ -v
```

**Start/stop Docker Postgres:**
```bash
docker compose up -d      # start
docker compose down       # stop (data persists in named volume)
docker compose down -v    # stop and delete all data
```
