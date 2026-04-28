import logging
from dataclasses import dataclass

import sqlglot
from sqlglot import exp

logger = logging.getLogger(__name__)


FORBIDDEN_EXPRESSIONS = (
    exp.Delete,
    exp.Drop,
    exp.Insert,
    exp.Update,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.Merge,
    exp.TruncateTable,
)


class UnsafeQueryError(ValueError):
    pass


@dataclass(frozen=True)
class QueryValidationResult:
    is_safe: bool
    reason: str = ""


def validate_select_query(query: str) -> QueryValidationResult:
    try:
        parsed = sqlglot.parse(query, read="postgres")
    except Exception as exc:
        logger.warning("SQL validation parse failure", exc_info=exc)
        raise UnsafeQueryError("Query could not be parsed safely.") from exc

    if len(parsed) != 1:
        raise UnsafeQueryError("Only a single SELECT statement is allowed.")

    expression = parsed[0]
    if not isinstance(expression, exp.Select):
        raise UnsafeQueryError("Only SELECT statements are allowed.")

    for node in expression.walk():
        if isinstance(node, FORBIDDEN_EXPRESSIONS):
            raise UnsafeQueryError("Forbidden SQL operation detected.")

    return QueryValidationResult(is_safe=True)
