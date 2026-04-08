import csv
import io
import logging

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


def mysql_type_to_pg(type_str: str) -> str:
    t = type_str.lower().strip()
    if t.startswith("bigint"):
        return "BIGINT"
    if t.startswith("smallint") or t.startswith("tinyint"):
        return "SMALLINT"
    if t.startswith("int") or t.startswith("mediumint"):
        return "INTEGER"
    if t.startswith("varchar"):
        return t.upper()
    if t.startswith("char"):
        return t.upper()
    if t.startswith("decimal") or t.startswith("numeric"):
        return t.upper().replace("DECIMAL", "NUMERIC")
    if t.startswith("double") or t.startswith("float"):
        return "DOUBLE PRECISION"
    if t in ("datetime", "timestamp"):
        return "TIMESTAMP"
    if t == "date":
        return "DATE"
    if t in ("text", "mediumtext", "longtext", "tinytext"):
        return "TEXT"
    if t in ("bool", "boolean"):
        return "BOOLEAN"
    logger.warning("Unknown MySQL type %r — falling back to TEXT", type_str)
    return "TEXT"


def create_raw_table(mysql_conn, rds_conn, table: str) -> None:
    with mysql_conn.cursor() as cur:
        cur.execute(f"DESCRIBE `{table}`")
        col_info = [(row[0], row[1]) for row in cur.fetchall()]
    col_defs = ", ".join(
        f'"{name}" {mysql_type_to_pg(dtype)}' for name, dtype in col_info
    )
    with rds_conn.cursor() as cur:
        cur.execute("CREATE SCHEMA IF NOT EXISTS raw")
        cur.execute(f'DROP TABLE IF EXISTS raw."{table}"')
        cur.execute(f'CREATE TABLE raw."{table}" ({col_defs})')


def load_table(mysql_conn, rds_conn, table: str) -> int:
    with mysql_conn.cursor() as cur:
        cur.execute(f"SELECT * FROM `{table}`")
        rows = cur.fetchall()
        col_names = [d[0] for d in cur.description]
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    for row in rows:
        writer.writerow([r"\N" if v is None else v for v in row])
    buf.seek(0)
    col_list = ", ".join(f'"{c}"' for c in col_names)
    with rds_conn.cursor() as cur:
        cur.copy_expert(
            f"COPY raw.\"{table}\" ({col_list}) FROM STDIN WITH CSV NULL AS '\\N'",
            buf,
        )
    return len(rows)


def load_all(mysql_conn, rds_conn) -> dict:
    counts = {}
    try:
        for table in TABLES:
            create_raw_table(mysql_conn, rds_conn, table)
            counts[table] = load_table(mysql_conn, rds_conn, table)
        rds_conn.commit()
    except Exception:
        rds_conn.rollback()
        logger.exception("load_all failed; transaction rolled back")
        raise
    return counts
