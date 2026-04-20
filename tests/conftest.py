import os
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


@pytest.fixture(scope="session")
def pg_conn():
    from pipeline.db import get_pg_conn
    conn = get_pg_conn()
    yield conn
    conn.close()


@pytest.fixture(scope="session", autouse=True)
def setup_schemas(pg_conn):
    from pipeline.extract import create_schemas
    create_schemas(pg_conn)


_FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
def staging_fixtures(pg_conn):
    with pg_conn.cursor() as cur:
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
    pg_conn.rollback()
    with pg_conn.cursor() as cur:
        cur.execute(
            "TRUNCATE staging.stg_orders, staging.stg_order_items, "
            "staging.stg_products, analytics.monthly_sales_summary"
        )
    pg_conn.commit()


@pytest.fixture(scope="session")
def loaded_counts(mysql_conn, rds_conn):
    from pipeline.rds_load import load_all
    return load_all(mysql_conn, rds_conn)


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
