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


@pytest.fixture(scope="session")
def loaded_counts(mysql_conn, rds_conn):
    from pipeline.rds_load import load_all
    return load_all(mysql_conn, rds_conn)
