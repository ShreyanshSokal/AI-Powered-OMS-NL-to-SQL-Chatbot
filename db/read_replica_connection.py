import logging
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from config.settings import get_settings
from services.oms.query_validator import validate_select_query

logger = logging.getLogger(__name__)
settings = get_settings()

engine: Engine = create_engine(
    settings.read_replica_database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    future=True,
)


@event.listens_for(engine, "connect")
def configure_readonly_session(dbapi_connection: Any, _: Any) -> None:
    with dbapi_connection.cursor() as cursor:
        cursor.execute("SET default_transaction_read_only = on")
        cursor.execute("SET statement_timeout = %s", (settings.database_statement_timeout_ms,))


def execute_read_query(
    query: str,
    params: Mapping[str, Any] | None = None,
    *,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    validate_select_query(query)
    max_rows = min(limit or settings.query_row_limit, settings.query_row_limit)
    safe_params = dict(params or {})
    safe_params["__limit"] = max_rows

    wrapped_query = f"SELECT * FROM ({query}) AS read_only_result LIMIT :__limit"
    logger.debug("Executing read replica query", extra={"query": query})

    with engine.connect() as connection:
        result = connection.execute(text(wrapped_query), safe_params)
        rows: Sequence[Mapping[str, Any]] = result.mappings().all()
        return [dict(row) for row in rows]
