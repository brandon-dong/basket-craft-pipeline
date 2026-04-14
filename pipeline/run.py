import os
import sys

from pipeline.db import get_mysql_conn, get_pg_conn
from pipeline.extract import create_schemas, extract_all

_TRANSFORM_SQL = os.path.join(os.path.dirname(__file__), "transform.sql")


def run() -> None:
    print("[PIPELINE] Starting Basket Craft monthly sales pipeline")

    try:
        mysql_conn = get_mysql_conn()
        pg_conn = get_pg_conn()
    except Exception as e:
        print(f"[ERROR] Connection failed: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        print("[SETUP] Creating schemas...")
        create_schemas(pg_conn)

        print("[EXTRACT] Loading staging tables...")
        counts = extract_all(mysql_conn, pg_conn)
        for table, n in counts.items():
            print(f"[EXTRACT] {table}: {n} rows")

        print("[TRANSFORM] Rebuilding analytics.monthly_sales_summary...")
        with open(_TRANSFORM_SQL) as f:
            sql = f.read()
        with pg_conn.cursor() as cur:
            cur.execute(sql)

        with pg_conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM analytics.monthly_sales_summary")
            n = cur.fetchone()[0]
        pg_conn.commit()
        print(f"[TRANSFORM] analytics.monthly_sales_summary: {n} rows")

    except Exception as e:
        pg_conn.rollback()
        print(f"[ERROR] Pipeline failed: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        mysql_conn.close()
        pg_conn.close()

    print("[PIPELINE] Done.")


if __name__ == "__main__":
    run()
