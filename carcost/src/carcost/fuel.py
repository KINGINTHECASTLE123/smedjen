"""Fuel and charging entries, and real consumption from the driving log.

Entries live in the same JSON file as the cars, under the top-level key ``fuel``::

    {"cars": [...], "readings": [...],
     "fuel": [{"car": "<name>", "date": "YYYY-MM-DD", "amount": <number>, "kr": <number>}]}

``amount`` is litres for petrol and diesel, and kWh for el. ``kr`` is what the
entry cost; it is stored for later cost calculations and not used here. Saving
entries keeps all other top-level keys.
"""

from __future__ import annotations

import datetime
import json
import math
import os
from dataclasses import dataclass

from carcost.driving import Reading, _parse_date
from carcost.model import Car, _read_document, load_cars


@dataclass
class FuelEntry:
    car: str
    date: datetime.date
    amount: float
    kr: float


def _is_number(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def _entry_from_dict(data: object, label: str) -> FuelEntry:
    if not isinstance(data, dict):
        raise ValueError(f"{label}: must be a JSON object")
    missing = [field for field in ("car", "date", "amount", "kr") if field not in data]
    if missing:
        raise ValueError(f"{label}: missing field(s) {', '.join(missing)}")
    car, amount, kr = data["car"], data["amount"], data["kr"]
    if not isinstance(car, str) or not car.strip():
        raise ValueError(f"{label}: car must be a non-empty string")
    if not _is_number(amount) or amount <= 0:
        raise ValueError(f"{label}: amount must be a positive number")
    if not _is_number(kr) or kr < 0:
        raise ValueError(f"{label}: kr must be a number, not negative")
    return FuelEntry(
        car=car, date=_parse_date(data["date"], label), amount=float(amount), kr=float(kr)
    )


def load_fuel(path: str | os.PathLike) -> list[FuelEntry]:
    """Load all fuel and charging entries. A missing file or ``fuel`` key gives ``[]``."""
    document = _read_document(path)
    if document is None or "fuel" not in document:
        return []
    raw = document["fuel"]
    if not isinstance(raw, list):
        raise ValueError(f"{os.fspath(path)}: fuel must be a list")
    return [_entry_from_dict(item, f"fuel entry {i + 1}") for i, item in enumerate(raw)]


def add_fuel(
    path: str | os.PathLike, car: str, date: datetime.date, amount: float, kr: float
) -> None:
    """Add a fuel or charging entry for ``car`` and save it, keeping other top-level keys.

    Raises ``ValueError`` for an unknown car, ``amount <= 0`` or ``kr < 0``.
    Several entries on the same date are allowed.
    """
    if not any(c.name == car for c in load_cars(path)):
        raise ValueError(f"No car named '{car}' found.")
    if not _is_number(amount) or amount <= 0:
        raise ValueError(f"Amount must be a positive number, got {amount}.")
    if not _is_number(kr) or kr < 0:
        raise ValueError(f"kr must not be negative, got {kr}.")
    entries = load_fuel(path)
    entries.append(FuelEntry(car=car, date=date, amount=float(amount), kr=float(kr)))

    document = _read_document(path) or {}
    document["fuel"] = [
        {"car": e.car, "date": e.date.isoformat(), "amount": e.amount, "kr": e.kr}
        for e in entries
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(document, f, ensure_ascii=False, indent=2)
        f.write("\n")


def real_consumption(
    car: Car, readings: list[Reading], entries: list[FuelEntry]
) -> float | None:
    """Return the real consumption of ``car`` over the whole driving log.

    km is the last odometer reading minus the first. The amount is the sum of the
    car's entries with first date < entry date <= last date. Petrol and diesel give
    km/l, el gives kWh/100km, rounded to 1 decimal. Fewer than two readings, 0 km,
    or no entries in the period give ``None``.
    """
    own = sorted((r for r in readings if r.car == car.name), key=lambda r: r.date)
    if len(own) < 2:
        return None
    first, last = own[0], own[-1]
    km = last.km - first.km
    if km <= 0:
        return None
    amount = sum(
        e.amount for e in entries if e.car == car.name and first.date < e.date <= last.date
    )
    if amount <= 0:
        return None
    if car.fuel_type == "el":
        return round(amount / km * 100, 1)
    return round(km / amount, 1)
