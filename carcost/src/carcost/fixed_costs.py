"""Fixed costs: insurance, green owner tax, service and parking, as a monthly amount.

Fixed costs live in the same JSON file as the cars, under the top-level key
``fixed_costs``::

    {"cars": [...], "fixed_costs": [{"car": "<name>", "kind": "<kind>", "kr": <number>, "per": "<period>"}]}

``kr`` is the amount on the bill and ``per`` the period the bill covers. There is at
most one entry per car and kind; setting it again replaces it. Saving keeps all
other top-level keys, including ``cars``.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

from carcost.model import _read_document, load_cars

KINDS = ("insurance", "green_owner_tax", "service", "parking")
MONTHS_PER = {"year": 12, "half-year": 6, "quarter": 3, "month": 1}
PERIODS = tuple(MONTHS_PER)


@dataclass
class FixedCost:
    car: str
    kind: str
    kr: int | float
    per: str = "year"


def _validate_values(kind: object, kr: object, per: object, label: str) -> None:
    if kind not in KINDS:
        raise ValueError(f"{label}unknown kind {kind!r}, expected one of {', '.join(KINDS)}")
    if isinstance(kr, bool) or not isinstance(kr, (int, float)):
        raise ValueError(f"{label}kr must be a number")
    if kr < 0:
        raise ValueError(f"{label}kr must not be negative, got {kr}")
    if per not in PERIODS:
        raise ValueError(f"{label}unknown per {per!r}, expected one of {', '.join(PERIODS)}")


def _cost_from_dict(data: object, label: str) -> FixedCost:
    if not isinstance(data, dict):
        raise ValueError(f"{label}: must be a JSON object")
    missing = [field for field in ("car", "kind", "kr", "per") if field not in data]
    if missing:
        raise ValueError(f"{label}: missing field(s) {', '.join(missing)}")
    car = data["car"]
    if not isinstance(car, str) or not car.strip():
        raise ValueError(f"{label}: car must be a non-empty string")
    _validate_values(data["kind"], data["kr"], data["per"], f"{label}: ")
    return FixedCost(car=car, kind=data["kind"], kr=data["kr"], per=data["per"])


def load_fixed_costs(path: str | os.PathLike) -> list[FixedCost]:
    """Load all fixed costs from ``path``. A missing file or ``fixed_costs`` key gives ``[]``."""
    document = _read_document(path)
    if document is None or "fixed_costs" not in document:
        return []
    raw = document["fixed_costs"]
    if not isinstance(raw, list):
        raise ValueError(f"{os.fspath(path)}: fixed_costs must be a list")
    return [_cost_from_dict(item, f"fixed cost {i + 1}") for i, item in enumerate(raw)]


def set_fixed_cost(
    path: str | os.PathLike, car: str, kind: str, kr: int | float, per: str = "year"
) -> None:
    """Set the fixed cost ``kind`` for ``car`` to ``kr`` kroner per ``per`` and save it.

    Replaces an existing entry for the same car and kind and keeps other top-level
    keys. Raises ``ValueError`` for an unknown car, kind or period, or a negative ``kr``.
    """
    if not any(c.name == car for c in load_cars(path)):
        raise ValueError(f"No car named '{car}' found.")
    _validate_values(kind, kr, per, "")
    costs = [c for c in load_fixed_costs(path) if not (c.car == car and c.kind == kind)]
    costs.append(FixedCost(car=car, kind=kind, kr=kr, per=per))

    document = _read_document(path) or {}
    document["fixed_costs"] = [
        {"car": c.car, "kind": c.kind, "kr": c.kr, "per": c.per} for c in costs
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(document, f, ensure_ascii=False, indent=2)
        f.write("\n")


def monthly_fixed_costs(costs: list[FixedCost], car: str) -> dict[str, float]:
    """Return the monthly amount per recorded kind for ``car``, plus ``"total"``.

    Kinds come in the order of ``KINDS``; kinds without an entry are left out.
    Every amount is rounded to 2 decimals, and the total is the sum of the
    rounded amounts.
    """
    own = {c.kind: c for c in costs if c.car == car}
    result: dict[str, float] = {}
    for kind in KINDS:
        if kind in own:
            cost = own[kind]
            result[kind] = round(cost.kr / MONTHS_PER[cost.per], 2)
    result["total"] = round(sum(result.values()), 2)
    return result
