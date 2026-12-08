"""Depreciation with declining balance: the car loses ``rate`` % of its remaining value per year.

The rate is stored per car in the same JSON file as the cars, under the top-level
key ``depreciation``::

    {"cars": [...], "depreciation": [{"car": "<name>", "rate": <number>}]}

``rate`` is the percentage lost per year, ``0 <= rate <= 100``. There is at most one
entry per car; setting it again replaces it. Saving keeps all other top-level keys.

The value after ``months`` months is ``price * (1 - rate/100) ** (months / 12)``, and
the depreciation per month is ``(price - value) / months``. Only the final result is
rounded to 2 decimals.
"""

from __future__ import annotations

import json
import math
import os

from carcost.model import _read_document, load_cars


def _is_number(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def _validate_rate(rate: object, label: str = "") -> None:
    if not _is_number(rate):
        raise ValueError(f"{label}rate must be a number")
    if not 0 <= rate <= 100:
        raise ValueError(f"{label}rate must be between 0 and 100, got {rate}")


def _validate_months(months: object, minimum: int) -> None:
    if isinstance(months, bool) or not isinstance(months, int):
        raise ValueError("months must be a whole number")
    if months < minimum:
        raise ValueError(f"months must be at least {minimum}, got {months}")


def load_depreciation(path: str | os.PathLike) -> dict[str, float]:
    """Map car name to rate. A missing file or ``depreciation`` key gives ``{}``."""
    document = _read_document(path)
    if document is None or "depreciation" not in document:
        return {}
    raw = document["depreciation"]
    if not isinstance(raw, list):
        raise ValueError(f"{os.fspath(path)}: depreciation must be a list")
    rates: dict[str, float] = {}
    for i, item in enumerate(raw):
        label = f"depreciation {i + 1}: "
        if not isinstance(item, dict):
            raise ValueError(f"{label}must be a JSON object")
        missing = [field for field in ("car", "rate") if field not in item]
        if missing:
            raise ValueError(f"{label}missing field(s) {', '.join(missing)}")
        car = item["car"]
        if not isinstance(car, str) or not car.strip():
            raise ValueError(f"{label}car must be a non-empty string")
        _validate_rate(item["rate"], label)
        rates[car] = item["rate"]
    return rates


def set_depreciation(path: str | os.PathLike, car: str, rate: int | float) -> None:
    """Set the yearly depreciation rate for ``car`` and save it.

    Replaces an existing rate for the car and keeps other top-level keys. Raises
    ``ValueError`` for an unknown car or a rate that is not a number in 0 to 100.
    """
    if not any(c.name == car for c in load_cars(path)):
        raise ValueError(f"No car named '{car}' found.")
    _validate_rate(rate)
    rates = load_depreciation(path)
    rates.pop(car, None)
    rates[car] = rate

    document = _read_document(path) or {}
    document["depreciation"] = [{"car": name, "rate": r} for name, r in rates.items()]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(document, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _value(price: int | float, rate: int | float, months: int) -> float:
    return price * (1 - rate / 100) ** (months / 12)


def value_after(price: int | float, rate: int | float, months: int) -> float:
    """Return the value after ``months`` whole months (``>= 0``), rounded to 2 decimals."""
    _validate_rate(rate)
    _validate_months(months, 0)
    return round(_value(price, rate, months), 2)


def monthly_depreciation(price: int | float, rate: int | float, months: int) -> float:
    """Return the average depreciation per month over ``months`` (``>= 1``), rounded to 2 decimals."""
    _validate_rate(rate)
    _validate_months(months, 1)
    return round((price - _value(price, rate, months)) / months, 2)
