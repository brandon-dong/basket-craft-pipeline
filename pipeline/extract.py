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


def check_schema(actual: set, expected: set, table_name: str) -> None:
    missing = expected - actual
    if missing:
        raise ValueError(
            f"Schema drift in '{table_name}': missing columns {missing}"
        )


def load_table(mysql_conn, pg_conn, mysql_table: str, pg_table: str) -> int:
    with mysql_conn.cursor() as cur:
        cur.execute(f"SELECT * FROM `{mysql_table}`")
        rows = cur.fetchall()
        columns = [d[0] for d in cur.description]

    if mysql_table not in EXPECTED_COLUMNS:
        raise ValueError(f"No expected columns registered for table '{mysql_table}'")
    check_schema(set(columns), EXPECTED_COLUMNS[mysql_table], mysql_table)

    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    for row in rows:
        writer.writerow([r"\N" if v is None else v for v in row])
    buf.seek(0)

    with pg_conn.cursor() as cur:
        cur.execute(f"TRUNCATE {pg_table}")
        cur.copy_expert(
            f"COPY {pg_table} ({', '.join(columns)}) FROM STDIN WITH CSV NULL AS '\\N'",
            buf,
        )
    return len(rows)


def extract_all(mysql_conn, pg_conn) -> dict:
    counts = {}
    try:
        for mysql_table, pg_table in TABLE_MAP:
            counts[mysql_table] = load_table(mysql_conn, pg_conn, mysql_table, pg_table)
        pg_conn.commit()
    except Exception:
        pg_conn.rollback()
        raise
    return counts


_SCHEMA_SQL = os.path.join(os.path.dirname(__file__), "schema.sql")


def create_schemas(pg_conn) -> None:
    with open(_SCHEMA_SQL) as f:
        sql = f.read()
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()
