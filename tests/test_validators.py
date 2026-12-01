"""Тест-кейсы ЛР 28 (чёрный и белый ящик) для validators.py."""
from datetime import date, timedelta

import pytest

import validators as v


# --- calculate_discount: классы эквивалентности и границы (TC1-TC6) ---
@pytest.mark.parametrize("count, expected", [(0, 0), (2, 0), (3, 5), (9, 5), (10, 10), (25, 10)])
def test_discount_values(count, expected):
    assert v.calculate_discount(count) == expected


def test_discount_negative_raises():
    with pytest.raises(ValueError):
        v.calculate_discount(-1)


# --- validate_client ---
def test_client_valid():
    assert v.validate_client("Иванов Иван", "+7 900 111-22-33") == []


@pytest.mark.parametrize("fio", ["", "   ", "А", "12345", "Я" * 101])
def test_client_bad_fio(fio):
    assert v.validate_client(fio, "+7 900 111-22-33")


@pytest.mark.parametrize("phone", ["", "abc", "12345", "+7 900 111-22-33 доб. 5"])
def test_client_bad_phone(phone):
    assert v.validate_client("Иванов Иван", phone)


# --- validate_bike ---
def test_bike_valid():
    assert v.validate_bike("Stels", "Городской", "150") == []


@pytest.mark.parametrize("model, kind, price", [("", "Городской", "100"), ("X", "Самокат", "100"),
                                                ("X", "Горный", "0"), ("X", "Горный", "-5"), ("X", "Горный", "abc")])
def test_bike_invalid(model, kind, price):
    assert v.validate_bike(model, kind, price)


# --- validate_rental: ветви (WB1-WB..) ---
def good_form(**over):
    form = {"client_id": "1", "bike_id": "1", "hours": "3", "start_date": date.today().isoformat(),
            "deposit": "1000", "comment": ""}
    form.update(over)
    return form


def test_rental_valid():
    assert v.validate_rental(good_form()) == []


@pytest.mark.parametrize("field, value", [
    ("client_id", ""), ("client_id", "abc"), ("bike_id", ""), ("hours", ""), ("hours", "abc"), ("hours", "0"),
    ("hours", "73"), ("hours", "-3"), ("start_date", ""), ("start_date", "2026-13-45"), ("start_date", "вчера"),
    ("deposit", "abc"), ("deposit", "-1"), ("deposit", "10001"), ("comment", "я" * 201),
    ("start_date", (date.today() - timedelta(days=31)).isoformat()),
    ("start_date", (date.today() + timedelta(days=31)).isoformat()),
])
def test_rental_invalid(field, value):
    assert v.validate_rental(good_form(**{field: value}))


@pytest.mark.parametrize("hours", ["1", "72"])
def test_rental_hours_boundaries_ok(hours):
    assert v.validate_rental(good_form(hours=hours)) == []


def test_rental_deposit_empty_means_zero():
    assert v.validate_rental(good_form(deposit="")) == []


def test_rental_deposit_comma():
    assert v.validate_rental(good_form(deposit="1500,50")) == []


def test_rental_deposit_boundary():
    assert v.validate_rental(good_form(deposit="10000")) == []
