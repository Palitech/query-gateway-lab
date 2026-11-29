import pytest
from sqlglot import exp

from query_gateway.guard import QueryRejected, check_query

DATABRICKS_SQL = "SELECT id FROM `sales`.`orders`"


def test_simple_select_is_allowed():
    tree = check_query("SELECT id FROM orders", dialect="postgres")
    assert isinstance(tree, exp.Select)


def test_allowed_in_databricks():
    tree = check_query(DATABRICKS_SQL, dialect="databricks")
    assert isinstance(tree, exp.Select)


def test_rejected_in_postgres():
    with pytest.raises(QueryRejected):
        check_query(DATABRICKS_SQL, dialect="postgres")


def test_cte_select_is_allowed():
    tree = check_query(
        "WITH c AS (SELECT id FROM orders) SELECT id FROM c", dialect="postgres"
    )
    assert isinstance(tree, exp.Select)


@pytest.mark.parametrize(
    "sql",
    [
        pytest.param("DELETE FROM orders", id="delete"),
        pytest.param("DROP TABLE orders", id="drop"),
        pytest.param("INSERT INTO orders VALUES (1) RETURNING id", id="insert"),
        pytest.param("UPDATE orders SET id = 2 RETURNING id", id="update"),
    ],
)
def test_writes_are_rejected(sql):
    with pytest.raises(QueryRejected):
        check_query(sql, dialect="postgres")


@pytest.mark.parametrize(
    "dialect",
    [
        pytest.param("postgress", id="typo"),
        pytest.param("mysql", id="unsupported"),
        pytest.param("Postgres", id="wrong-case"),
        pytest.param("", id="empty"),
        pytest.param(None, id="none"),
    ],
)
def test_dialect_is_rejected(dialect):
    with pytest.raises(ValueError):
        check_query("SELECT id FROM orders", dialect=dialect)


def test_trailing_semicolon_is_allowed():
    tree = check_query("SELECT id FROM orders;", dialect="postgres")
    assert isinstance(tree, exp.Select)


def test_multiple_statements_are_rejected():
    with pytest.raises(QueryRejected):
        check_query("SELECT 1; DROP TABLE orders", dialect="postgres")


@pytest.mark.parametrize(
    "sql",
    [
        pytest.param("SELEC id FROM orders", id="typo"),
        pytest.param("SELECT id FROM (SELECT 1", id="unclosed-paren"),
        pytest.param("SELECT 'abc", id="unterminated-string"),
    ],
)
def test_invalid_sql(sql):
    with pytest.raises(QueryRejected):
        check_query(sql, dialect="postgres")


@pytest.mark.parametrize(
    "sql",
    [
        pytest.param("", id="empty"),
        pytest.param("   ", id="blank"),
    ],
)
def test_empty_or_blank(sql):
    with pytest.raises(QueryRejected):
        check_query(sql, dialect="postgres")


def test_unknown_statements():
    with pytest.raises(QueryRejected):
        check_query("VACUUM orders", dialect="postgres")


@pytest.mark.parametrize(
    "sql",
    [
        pytest.param("SELECT id INTO new_t FROM orders", id="select-into"),
        pytest.param(
            "WITH d AS (DELETE FROM orders RETURNING id) SELECT id FROM d",
            id="cte-delete",
        ),
        pytest.param("SELECT id FROM orders FOR UPDATE", id="for-update"),
        pytest.param(
            "WITH d AS (UPDATE orders SET id = 1 RETURNING id) SELECT id FROM d",
            id="cte-update",
        ),
        pytest.param("SELECT id FROM orders FOR SHARE", id="for-share"),
        pytest.param(
            "WITH d AS (INSERT INTO orders RETURNING id) SELECT id FROM d",
            id="cte-insert",
        ),
        pytest.param(
            "SELECT id FROM (SELECT id FROM orders FOR UPDATE) s", id="subquery-lock"
        ),
    ],
)
def test_selects_not_read_only(sql):
    with pytest.raises(QueryRejected):
        check_query(sql, dialect="postgres")


def test_not_union():
    with pytest.raises(QueryRejected):
        check_query("SELECT 1 UNION SELECT 2", dialect="postgres")
