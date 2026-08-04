"""Tests for the users_profile repository functions."""

import pytest

from app.db import get_cash_balance, get_user_profile, set_cash_balance


class TestUserProfile:
    def test_get_cash_balance(self, db):
        assert get_cash_balance() == 10000.0

    def test_set_cash_balance_returns_updated(self, db):
        profile = set_cash_balance(8450.12)
        assert profile.cash_balance == 8450.12
        assert get_cash_balance() == 8450.12

    def test_get_missing_profile_returns_none(self, db):
        assert get_user_profile("nobody") is None

    def test_get_cash_balance_missing_raises(self, db):
        with pytest.raises(KeyError):
            get_cash_balance("nobody")
