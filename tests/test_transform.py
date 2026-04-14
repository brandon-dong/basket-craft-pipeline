import os
from decimal import Decimal, ROUND_HALF_UP
import pytest

_TRANSFORM_SQL = os.path.join(
    os.path.dirname(__file__), "..", "pipeline", "transform.sql"
)


def _run_transform(pg_conn):
    with open(_TRANSFORM_SQL) as f:
        sql = f.read()
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()


def test_transform_produces_three_rows(pg_conn, staging_fixtures):
    _run_transform(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM analytics.monthly_sales_summary")
        assert cur.fetchone()[0] == 3


def test_transform_jan_original_basket(pg_conn, staging_fixtures):
    _run_transform(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute("""
            SELECT order_count, gross_revenue, avg_order_value
            FROM analytics.monthly_sales_summary
            WHERE month = '2024-01-01'
              AND product_name = 'The Original Gift Basket'
        """)
        row = cur.fetchone()
    assert row == (1, Decimal("49.99"), Decimal("49.99"))


def test_transform_avg_order_value_equals_revenue_over_count(pg_conn, staging_fixtures):
    _run_transform(pg_conn)
    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT gross_revenue, avg_order_value, order_count "
            "FROM analytics.monthly_sales_summary"
        )
        rows = cur.fetchall()
    assert len(rows) > 0
    for gross, avg, count in rows:
        assert avg == (gross / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
