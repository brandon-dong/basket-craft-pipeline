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
