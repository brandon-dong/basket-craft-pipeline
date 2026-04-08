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
