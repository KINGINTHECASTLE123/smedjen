"""Year forecast: the cost of a whole calendar year from the driving and costs so far.

The forecast is the year so far plus the rest of the year projected:

- ``days_so_far``: the days of ``year`` from the first reading's date (inclusive) to
  the last reading's date (exclusive).
- ``km_so_far``: each pair of consecutive readings contributes its km × (the pair's
  days inside ``year`` / the pair's days), as in ``km_per_month`` (#23).
- km per day: (last km - first km) / (last date - first date), over the whole log.
- ``km``: ``km_so_far + km per day × (days in the year - days_so_far)``.
- ``energy``: ``km × energy / km_per_month`` from ``total_cost`` (#27).
- ``depreciation`` and ``fixed``: 12 × the monthly amounts from ``total_cost``.
- ``total``: depreciation + energy + fixed (the rounded parts); ``per_km``: total / km.

Only the returned values are rounded: km to whole km, kr amounts and ``per_km`` to 2
decimals. ``energy`` and ``per_km`` use the unrounded ``km``.
"""

from __future__ import annotations

import datetime

from carcost.driving import Reading
from carcost.fixed_costs import FixedCost
from carcost.fuel import FuelEntry
from carcost.model import Car
from carcost.tco import total_cost


def _days_in(start: datetime.date, end: datetime.date, year: int) -> int:
    """Days from ``start`` (inclusive) to ``end`` (exclusive) that lie in ``year``."""
    lo = max(start, datetime.date(year, 1, 1))
    hi = min(end, datetime.date(year + 1, 1, 1))
    return max((hi - lo).days, 0)


def forecast(
    car: Car,
    rate: float | None,
    months: int,
    year: int,
    readings: list[Reading],
    entries: list[FuelEntry],
    costs: list[FixedCost],
) -> dict[str, float]:
    """Return the forecast cost of ``car`` for the calendar year ``year``.

    Keys: ``days_so_far``, ``km_so_far``, ``km``, ``energy``, ``depreciation``,
    ``fixed``, ``total`` and ``per_km``. Raises ``ValueError`` for everything
    ``total_cost`` raises, and when no day of ``year`` lies between the first and the
    last reading. Reads no files.
    """
    monthly = total_cost(car, rate, months, readings, entries, costs)

    own = sorted((r for r in readings if r.car == car.name), key=lambda r: r.date)
    first, last = own[0], own[-1]
    days_so_far = _days_in(first.date, last.date, year)
    if days_so_far == 0:
        raise ValueError(f"No driving log for '{car.name}' in {year}.")

    km_so_far = 0.0
    for a, b in zip(own, own[1:]):
        days = (b.date - a.date).days
        if days > 0:
            km_so_far += (b.km - a.km) * _days_in(a.date, b.date, year) / days

    days_in_year = (datetime.date(year + 1, 1, 1) - datetime.date(year, 1, 1)).days
    km_per_day = (last.km - first.km) / (last.date - first.date).days
    km = km_so_far + km_per_day * (days_in_year - days_so_far)

    energy = round(km * monthly["energy"] / monthly["km_per_month"], 2)
    depreciation = round(12 * monthly["depreciation"], 2)
    fixed = round(12 * monthly["fixed"], 2)
    total = round(depreciation + energy + fixed, 2)
    return {
        "days_so_far": days_so_far,
        "km_so_far": round(km_so_far),
        "km": round(km),
        "energy": energy,
        "depreciation": depreciation,
        "fixed": fixed,
        "total": total,
        "per_km": round(total / km, 2),
    }
