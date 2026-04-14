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


_SCHEMA_SQL = os.path.join(os.path.dirname(__file__), "schema.sql")


def create_schemas(pg_conn) -> None:
    with open(_SCHEMA_SQL) as f:
        sql = f.read()
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()
