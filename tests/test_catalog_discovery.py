import pytest

from app.catalog.discovery import discover_catalog, is_sensitive_column


def test_sensitive_column_flags():
    assert is_sensitive_column("customer_ssn")
    assert is_sensitive_column("email_address")
    assert not is_sensitive_column("account_status")
    assert not is_sensitive_column("current_balance")


def test_discover_requires_approved_schemas():
    with pytest.raises(ValueError):
        discover_catalog(engine=None, approved_schemas=())  # type: ignore[arg-type]
