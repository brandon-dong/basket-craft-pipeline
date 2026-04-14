def test_get_pg_conn_is_live(pg_conn):
    with pg_conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)


def test_get_mysql_conn_is_live():
    from pipeline.db import get_mysql_conn
    conn = get_mysql_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
    conn.close()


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
