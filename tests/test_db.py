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


def test_get_snowflake_conn_is_live():
    from pipeline.db import get_snowflake_conn
    conn = get_snowflake_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
    conn.close()
