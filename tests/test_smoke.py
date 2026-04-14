def test_pipeline_end_to_end(pg_conn):
    from pipeline.run import run
    run()
    with pg_conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM analytics.monthly_sales_summary")
        count = cur.fetchone()[0]
    pg_conn.commit()
    assert count > 0, f"Expected rows in analytics.monthly_sales_summary after pipeline run, got {count}"
