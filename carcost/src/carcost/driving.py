"""Driving log: odometer readings by date, and km driven per month.

Readings live in the same JSON file as the cars, under the top-level key
``readings``::

    {"cars": [...], "readings": [{"car": "<name>", "date": "YYYY-MM-DD", "km": <int>}]}

Saving readings keeps all other top-level keys, including ``cars``.
"""

from __future__ import annotations

import datetime
import json
import math
import os
from dataclasses import dataclass
from fractions import Fraction

from carcost.model import _read_document, load_cars


@dataclass
class Reading:
    car: str
    date: datetime.date
    km: int


def _parse_date(value: object, label: str) -> datetime.date:
    if not isinstance(value, str):
        raise ValueError(f"{label}: date must be a string in the form YYYY-MM-DD")
    try:
        date = datetime.date.fromisoformat(value)
    except ValueError:
        date = None
    if date is None or date.isoformat() != value:
        raise ValueError(f"{label}: invalid date {value!r}, expected YYYY-MM-DD")
    return date


def _reading_from_dict(data: object, label: str) -> Reading:
    if not isinstance(data, dict):
        raise ValueError(f"{label}: must be a JSON object")
    missing = [field for field in ("car", "date", "km") if field not in data]
    if missing:
        raise ValueError(f"{label}: missing field(s) {', '.join(missing)}")
    car, km = data["car"], data["km"]
    if not isinstance(car, str) or not car.strip():
        raise ValueError(f"{label}: car must be a non-empty string")
    if isinstance(km, bool) or not isinstance(km, int):
        raise ValueError(f"{label}: km must be a whole number")
    if km < 0:
        raise ValueError(f"{label}: km must not be negative, got {km}")
    return Reading(car=car, date=_parse_date(data["date"], label), km=km)


def load_readings(path: str | os.PathLike) -> list[Reading]:
    """Load all readings from ``path``. A missing file or ``readings`` key gives ``[]``."""
    document = _read_document(path)
    if document is None or "readings" not in document:
        return []
    raw = document["readings"]
    if not isinstance(raw, list):
        raise ValueError(f"{os.fspath(path)}: readings must be a list")
    return [_reading_from_dict(item, f"reading {i + 1}") for i, item in enumerate(raw)]


def add_reading(path: str | os.PathLike, car: str, date: datetime.date, km: int) -> None:
    """Add an odometer reading for ``car`` and save it, keeping other top-level keys.

    Raises ``ValueError`` for an unknown car, negative km, a second reading on the
    same date, or a reading that would make the odometer go backwards.
    """
    if not any(c.name == car for c in load_cars(path)):
        raise ValueError(f"No car named '{car}' found.")
    if isinstance(km, bool) or not isinstance(km, int):
        raise ValueError("km must be a whole number.")
    if km < 0:
        raise ValueError(f"km must not be negative, got {km}.")
    readings = load_readings(path)
    for r in readings:
        if r.car != car:
            continue
        if r.date == date:
            raise ValueError(f"'{car}' already has a reading on {date.isoformat()}.")
        if r.date < date and km < r.km:
            raise ValueError(
                f"Odometer cannot go backwards: '{car}' had {r.km} km on {r.date.isoformat()}."
            )
        if r.date > date and km > r.km:
            raise ValueError(
                f"Odometer cannot go backwards: '{car}' has {r.km} km on {r.date.isoformat()}."
            )
    readings.append(Reading(car=car, date=date, km=km))

    document = _read_document(path) or {}
    document["readings"] = [
        {"car": r.car, "date": r.date.isoformat(), "km": r.km} for r in readings
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(document, f, ensure_ascii=False, indent=2)
        f.write("\n")


def km_per_month(readings: list[Reading], car: str) -> dict[str, int]:
    """Return km driven per month (``"YYYY-MM"``) for ``car``, in month order.

    The distance between two consecutive readings is spread evenly over the days
    from the earlier date (inclusive) to the later one (exclusive). Each month's
    total is rounded to whole km (halves round up). Fewer than two readings → ``{}``.
    """
    own = sorted((r for r in readings if r.car == car), key=lambda r: r.date)
    totals: dict[str, Fraction] = {}
    for first, second in zip(own, own[1:]):
        days = (second.date - first.date).days
        if days <= 0:
            continue
        per_day = Fraction(second.km - first.km, days)
        day = first.date
        while day < second.date:
            month = f"{day.year:04d}-{day.month:02d}"
            totals[month] = totals.get(month, Fraction(0)) + per_day
            day += datetime.timedelta(days=1)
    return {month: math.floor(total + Fraction(1, 2)) for month, total in sorted(totals.items())}
