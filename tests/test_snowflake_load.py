import os


def test_load_all_returns_nonzero_counts(snowflake_loaded_counts):
    from pipeline.snowflake_load import TABLES
    for table in TABLES:
        assert snowflake_loaded_counts[table] > 0, (
            f"Expected rows in Snowflake '{table}', got 0"
        )


def test_snowflake_tables_exist(snowflake_loaded_counts, sf_conn):
    from pipeline.snowflake_load import TABLES
    with sf_conn.cursor() as cur:
        cur.execute(f"""
            SELECT table_name
            FROM {os.environ.get("SNOWFLAKE_DATABASE", "basket_craft")}.information_schema.tables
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
        cur.execute(f"""
            SELECT column_name
            FROM {os.environ.get("SNOWFLAKE_DATABASE", "basket_craft")}.information_schema.columns
            WHERE table_schema = 'RAW' AND table_name = 'ORDERS'
        """)
        cols = [row[0] for row in cur.fetchall()]
    assert all(c == c.upper() for c in cols), (
        f"Found lowercase column names in Snowflake ORDERS: "
        f"{[c for c in cols if c != c.upper()]}"
    )
