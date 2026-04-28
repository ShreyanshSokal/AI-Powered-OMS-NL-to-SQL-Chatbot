import pytest

from services.oms.query_validator import UnsafeQueryError, validate_select_query


def test_select_query_is_allowed() -> None:
    result = validate_select_query("SELECT id, order_date FROM orders WHERE order_date >= :start_date")
    assert result.is_safe


@pytest.mark.parametrize("query", ["DELETE FROM orders", "UPDATE orders SET status = 'paid'", "DROP TABLE orders", "SELECT 1; DELETE FROM users"])
def test_mutating_queries_are_rejected(query: str) -> None:
    with pytest.raises(UnsafeQueryError):
        validate_select_query(query)
