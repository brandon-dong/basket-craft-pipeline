import logging
import os
import sys

import pandas as pd
from snowflake.connector.pandas_tools import write_pandas

logger = logging.getLogger(__name__)

TABLES = [
    "employees",
    "order_item_refunds",
    "order_items",
    "orders",
    "products",
    "users",
    "website_pageviews",
    "website_sessions",
]


def load_table(rds_conn, sf_conn, table: str) -> int:
    with rds_conn.cursor() as cur:
        cur.execute(f'SELECT * FROM raw."{table}"')
        rows = cur.fetchall()
        col_names = [d[0].upper() for d in cur.description]

    df = pd.DataFrame(rows, columns=col_names)

    success, nchunks, nrows, *_ = write_pandas(
        conn=sf_conn,
        df=df,
        table_name=table.upper(),
        database=os.environ["SNOWFLAKE_DATABASE"].upper(),
        schema="RAW",
        quote_identifiers=False,
        overwrite=True,
        auto_create_table=True,
    )
    if not success:
        raise RuntimeError(f"write_pandas failed for table {table!r}")
    return nrows


def load_all(rds_conn, sf_conn) -> dict:
    counts = {}
    try:
        for table in TABLES:
            counts[table] = load_table(rds_conn, sf_conn, table)
    except Exception:
        logger.exception("load_all failed")
        raise
    return counts


if __name__ == "__main__":
    from pipeline.db import get_rds_conn, get_snowflake_conn

    print("[SNOWFLAKE] Starting Basket Craft Snowflake load")
    rds_conn = None
    sf_conn = None
    try:
        rds_conn = get_rds_conn()
        sf_conn = get_snowflake_conn()
        counts = load_all(rds_conn, sf_conn)
        for table, n in counts.items():
            print(f"[SNOWFLAKE] {table}: {n} rows")
    except Exception as e:
        print(f"[ERROR] Snowflake load failed: {e}", file=sys.stderr)
        raise RuntimeError("Snowflake load failed") from e
    finally:
        if rds_conn is not None:
            rds_conn.close()
        if sf_conn is not None:
            sf_conn.close()
    print("[SNOWFLAKE] Done.")
