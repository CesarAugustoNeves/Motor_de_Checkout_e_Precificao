from decimal import Decimal

import pytest

from checkout.domain.exceptions import CurrencyMismatchError, InvalidAmountError
from checkout.domain.money import Money


def test_money_normalizes_to_two_decimal_places_with_bankers_rounding() -> None:
    assert Money(Decimal("10")).amount == Decimal("10.00")
    assert Money(Decimal("10.005")).amount == Decimal("10.00")
    assert Money(Decimal("10.015")).amount == Decimal("10.02")


def test_money_rejects_float_negative_and_invalid_currency() -> None:
    with pytest.raises(InvalidAmountError):
        Money(10.50)  # type: ignore[arg-type]

    with pytest.raises(InvalidAmountError):
        Money(Decimal("-0.01"))

    with pytest.raises(InvalidAmountError):
        Money(Decimal("10.00"), currency="BR")


def test_money_cents_conversion() -> None:
    value = Money.from_cents(1999)
    assert value == Money(Decimal("19.99"))
    assert value.to_cents() == 1999


def test_money_addition_and_subtraction() -> None:
    subtotal = Money(Decimal("100.00"))
    discount = Money(Decimal("15.50"))

    assert subtotal + discount == Money(Decimal("115.50"))
    assert subtotal - discount == Money(Decimal("84.50"))

    with pytest.raises(InvalidAmountError):
        discount - subtotal


def test_money_rejects_different_currencies() -> None:
    brl = Money(Decimal("10.00"), "BRL")
    usd = Money(Decimal("10.00"), "USD")

    with pytest.raises(CurrencyMismatchError):
        _ = brl + usd

    with pytest.raises(CurrencyMismatchError):
        _ = brl - usd


def test_money_multiply_and_percentage() -> None:
    unit_price = Money(Decimal("33.33"))
    assert unit_price.multiply(3) == Money(Decimal("99.99"))
    assert Money(Decimal("200.00")).percentage(Decimal("12.5")) == Money(Decimal("25.00"))

    with pytest.raises(InvalidAmountError):
        unit_price.percentage(101)


def test_money_zero_and_min_with() -> None:
    assert Money.zero() == Money(Decimal("0.00"))
    assert Money(Decimal("50.00")).min_with(Money(Decimal("30.00"))) == Money(Decimal("30.00"))
