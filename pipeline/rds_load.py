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
