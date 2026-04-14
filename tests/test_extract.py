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
    check_schema(
        actual={"order_id", "created_at", "price_usd", "cogs_usd"},
        expected={"order_id", "created_at", "price_usd"},
        table_name="orders",
    )


def test_extract_all_loads_rows(pg_conn):
    from pipeline.db import get_mysql_conn
    from pipeline.extract import extract_all
    mysql_conn = get_mysql_conn()
    try:
        counts = extract_all(mysql_conn, pg_conn)
    finally:
        mysql_conn.close()
    assert counts["orders"] > 0
    assert counts["order_items"] > 0
    assert counts["products"] > 0
    # Verify rows actually landed in Postgres
    with pg_conn.cursor() as cur:
        for mysql_table, pg_table in [
            ("orders",      "staging.stg_orders"),
            ("order_items", "staging.stg_order_items"),
            ("products",    "staging.stg_products"),
        ]:
            cur.execute(f"SELECT COUNT(*) FROM {pg_table}")
            pg_count = cur.fetchone()[0]
            assert pg_count == counts[mysql_table], (
                f"{pg_table}: expected {counts[mysql_table]} rows in Postgres, got {pg_count}"
            )
