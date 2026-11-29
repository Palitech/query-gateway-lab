"""SQL guard: allow only one read-only SELECT.

The query is parsed with sqlglot in an explicit dialect, and the checks run
on the syntax tree, not the SQL text. Anything the guard doesn't recognize
is rejected. check_query returns the tree so scope can reuse it (decision 14).
"""

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

ALLOWED_DIALECTS = frozenset({"postgres", "databricks"})
FORBIDDEN_NODES = (exp.Into, exp.Lock, exp.Insert, exp.Update, exp.Delete, exp.Merge)


class QueryRejected(Exception):
    """Raised when a query is not allowed to run."""


def check_query(sql: str, dialect: str) -> exp.Expression:
    """Return the parsed query if it is allowed, else raise QueryRejected."""
    if dialect not in ALLOWED_DIALECTS:
        allowed = ", ".join(sorted(ALLOWED_DIALECTS))
        raise ValueError(f"Dialect '{dialect}' is not allowed. Allowed: {allowed}")

    try:
        trees = sqlglot.parse(sql, read=dialect)
    except SqlglotError as e:
        raise QueryRejected("Query could not be parsed") from e
    if len(trees) != 1:
        raise QueryRejected("Only one statement is allowed")
    tree = trees[0]
    if tree is None:
        raise QueryRejected("Empty tree")
    if not isinstance(tree, exp.Select):
        raise QueryRejected("Only SELECT statements are allowed")
    forbidden = tree.find(*FORBIDDEN_NODES)
    if forbidden is not None:
        raise QueryRejected(
            f"{type(forbidden).__name__} is not allowed in a read-only query"
        )
    return tree
