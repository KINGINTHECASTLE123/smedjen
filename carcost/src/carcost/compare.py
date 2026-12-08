"""Compare two cars: the km per year where their total cost is the same.

Each car's monthly cost from ``total_cost`` (#27) splits into two parts:

- fixed part (kr/month): ``depreciation + fixed``; it does not depend on km.
- energy per km (kr/km): ``energy / km_per_month``.

Cost per month at ``k`` km per month is ``fixed part + energy per km * k``. The cars
cost the same at ``k = (fixed_b - fixed_a) / (energy_per_km_a - energy_per_km_b)``;
the break-even is ``round(12 * k)`` km per year. There is none when the energy per km
is equal or ``k <= 0``.
"""

from __future__ import annotations

import math


def _parts(result: dict[str, float]) -> tuple[float, float]:
    """Return ``(fixed part, energy per km)`` for a ``total_cost`` result."""
    return (
        result["depreciation"] + result["fixed"],
        result["energy"] / result["km_per_month"],
    )


def _same(x: float, y: float) -> bool:
    return math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9)


def break_even(a: dict[str, float], b: dict[str, float]) -> int | None:
    """Return the break-even in km per year for two ``total_cost`` results, or ``None``.

    The order of ``a`` and ``b`` does not change the result. Reads no files.
    """
    fixed_a, energy_a = _parts(a)
    fixed_b, energy_b = _parts(b)
    if _same(energy_a, energy_b):
        return None
    k = (fixed_b - fixed_a) / (energy_a - energy_b)
    if k <= 0 or _same(fixed_a, fixed_b):
        return None
    return round(12 * k)


def cheaper(a: dict[str, float], b: dict[str, float]) -> int:
    """Return which car is cheaper at low distances: ``0`` for ``a``, ``1`` for ``b``,
    or ``-1`` when they cost the same at any distance.

    Below a break-even (and at any distance when there is none) the car with the lower
    fixed part is cheaper; with equal fixed parts, the one with the lower energy per km.
    """
    fixed_a, energy_a = _parts(a)
    fixed_b, energy_b = _parts(b)
    if not _same(fixed_a, fixed_b):
        return 0 if fixed_a < fixed_b else 1
    if not _same(energy_a, energy_b):
        return 0 if energy_a < energy_b else 1
    return -1


def break_even_line(name_a: str, name_b: str, a: dict[str, float], b: dict[str, float]) -> str:
    """Return the break-even line for two named ``total_cost`` results (no newline)."""
    names = (name_a, name_b)
    km = break_even(a, b)
    first = cheaper(a, b)
    if km is not None:
        return (
            f"Break-even: {km} km/year. Below that {names[first]} is cheaper, "
            f"above it {names[1 - first]}."
        )
    if first == -1:
        return "Break-even: none. The cars cost the same at any distance."
    return f"Break-even: none. {names[first]} is cheaper at any distance."
