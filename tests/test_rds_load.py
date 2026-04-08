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
