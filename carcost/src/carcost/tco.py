"""Total cost of ownership: depreciation + energy + fixed costs, per month and per km.

"Per month" is the average over the driving log. The log period runs from the car's
first to its last odometer reading: ``days`` is last date - first date and ``km`` is
last km - first km.

- Depreciation: ``monthly_depreciation(price, rate, months)`` (#26).
- Energy: ``energy_kr * 365 / (12 * days)``, where ``energy_kr`` is the sum of ``kr``
  of the car's fuel entries with first date < entry date <= last date (the same
  window as ``real_consumption``).
- Fixed costs: ``monthly_fixed_costs(costs, car)["total"]`` (#25); none counts as 0.
- Total: depreciation + energy + fixed.
- Km per month: ``km * 365 / (12 * days)``.
- Per km: total / the unrounded km per month.

Energy, total and per km are rounded to 2 decimals, km per month to 1 decimal.
"""

from __future__ import annotations

from carcost.depreciation import monthly_depreciation
from carcost.driving import Reading
from carcost.fixed_costs import FixedCost, monthly_fixed_costs
from carcost.fuel import FuelEntry
from carcost.model import Car


def total_cost(
    car: Car,
    rate: float | None,
    months: int,
    readings: list[Reading],
    entries: list[FuelEntry],
    costs: list[FixedCost],
) -> dict[str, float]:
    """Return the monthly cost of ``car`` split into parts, plus km per month and per km.

    Keys: ``depreciation``, ``energy``, ``fixed``, ``total``, ``km_per_month`` and
    ``per_km``. Raises ``ValueError`` when the rate is ``None``, ``months < 1``, the
    driving log has fewer than two readings or 0 km / 0 days between the first and
    last, or there are no fuel entries in the log period. Reads no files.
    """
    if rate is None:
        raise ValueError(f"No depreciation rate set for '{car.name}'.")
    depreciation = monthly_depreciation(car.purchase_price, rate, months)

    own = sorted((r for r in readings if r.car == car.name), key=lambda r: r.date)
    if len(own) >= 2:
        first, last = own[0], own[-1]
        days = (last.date - first.date).days
        km = last.km - first.km
    if len(own) < 2 or days <= 0 or km <= 0:
        raise ValueError(
            f"Not enough driving log for '{car.name}': "
            "need two odometer readings with km driven."
        )

    in_period = [
        e for e in entries if e.car == car.name and first.date < e.date <= last.date
    ]
    if not in_period:
        raise ValueError(
            f"No fuel or charging entries for '{car.name}' in the driving log period."
        )

    energy = round(sum(e.kr for e in in_period) * 365 / (12 * days), 2)
    fixed = monthly_fixed_costs(costs, car.name)["total"]
    total = round(depreciation + energy + fixed, 2)
    km_month = km * 365 / (12 * days)
    return {
        "depreciation": depreciation,
        "energy": energy,
        "fixed": float(fixed),
        "total": total,
        "km_per_month": round(km_month, 1),
        "per_km": round(total / km_month, 2),
    }
