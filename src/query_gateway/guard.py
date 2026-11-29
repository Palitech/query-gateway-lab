"""SQL guard: allow only one read-only SELECT.

The query is parsed with sqlglot in an explicit dialect, and the checks run
on the syntax tree, not the SQL text. Anything the guard doesn't recognize
is rejected. check_query returns the tree so scope can reuse it (decision 14).
"""

from sqlglot import exp


class QueryRejected(Exception):
    """Raised when a query is not allowed to run."""


def check_query(sql: str, dialect: str) -> exp.Expression:
    """Return the parsed query if it is allowed, else raise QueryRejected."""
    raise NotImplementedError("Query validation logic is not implemented.")
