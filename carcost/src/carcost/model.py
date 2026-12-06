"""Car data model, saved to and loaded from one JSON file.

File format::

    {"cars": [{"name": ..., "purchase_price": ..., "fuel_type": ..., "expected_consumption": ...}]}

Other top-level keys in the file belong to other parts of carcost and are kept by
``save_cars``.

Units: ``purchase_price`` is whole kroner. ``expected_consumption`` is km/l for
petrol and diesel and kWh/100km for el.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass

FUEL_TYPES = ("petrol", "diesel", "el")
FIELDS = ("name", "purchase_price", "fuel_type", "expected_consumption")


@dataclass
class Car:
    name: str
    purchase_price: int
    fuel_type: str
    expected_consumption: float


def _validate_car(car: Car, label: str) -> None:
    if not isinstance(car.name, str) or not car.name.strip():
        raise ValueError(f"{label}: name must be a non-empty string")
    if isinstance(car.purchase_price, bool) or not isinstance(car.purchase_price, int):
        raise ValueError(f"{label} ({car.name!r}): purchase_price must be a whole number of kroner")
    if car.purchase_price < 0:
        raise ValueError(f"{label} ({car.name!r}): purchase_price must not be negative, got {car.purchase_price}")
    if car.fuel_type not in FUEL_TYPES:
        raise ValueError(
            f"{label} ({car.name!r}): unknown fuel_type {car.fuel_type!r}, "
            f"expected one of {', '.join(FUEL_TYPES)}"
        )
    if isinstance(car.expected_consumption, bool) or not isinstance(car.expected_consumption, (int, float)):
        raise ValueError(f"{label} ({car.name!r}): expected_consumption must be a number")
    if car.expected_consumption < 0:
        raise ValueError(
            f"{label} ({car.name!r}): expected_consumption must not be negative, "
            f"got {car.expected_consumption}"
        )


def _validate_cars(cars: list[Car]) -> None:
    seen: set[str] = set()
    for i, car in enumerate(cars):
        _validate_car(car, f"car {i + 1}")
        if car.name in seen:
            raise ValueError(f"duplicate car name {car.name!r}")
        seen.add(car.name)


def _car_from_dict(data: object, label: str) -> Car:
    if not isinstance(data, dict):
        raise ValueError(f"{label}: must be a JSON object")
    missing = [field for field in FIELDS if field not in data]
    if missing:
        raise ValueError(f"{label}: missing field(s) {', '.join(missing)}")
    car = Car(
        name=data["name"],
        purchase_price=data["purchase_price"],
        fuel_type=data["fuel_type"],
        expected_consumption=data["expected_consumption"],
    )
    _validate_car(car, label)
    car.expected_consumption = float(car.expected_consumption)
    return car


def _read_document(path: str | os.PathLike) -> dict | None:
    """Return the top-level JSON object in ``path``, or None if the file does not exist."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        return None
    try:
        document = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{os.fspath(path)}: invalid JSON: {exc}") from exc
    if not isinstance(document, dict):
        raise ValueError(f"{os.fspath(path)}: top level must be a JSON object")
    return document


def load_cars(path: str | os.PathLike) -> list[Car]:
    """Load all cars from the JSON file at ``path``. A missing file gives ``[]``."""
    document = _read_document(path)
    if document is None:
        return []
    if "cars" not in document:
        raise ValueError(f"{os.fspath(path)}: missing field cars")
    raw_cars = document["cars"]
    if not isinstance(raw_cars, list):
        raise ValueError(f"{os.fspath(path)}: cars must be a list")
    cars = [_car_from_dict(item, f"car {i + 1}") for i, item in enumerate(raw_cars)]
    _validate_cars(cars)
    return cars


def save_cars(path: str | os.PathLike, cars: list[Car]) -> None:
    """Save ``cars`` to the JSON file at ``path``, keeping other top-level keys.

    Missing directories are not created; an ``OSError`` is raised instead.
    """
    _validate_cars(cars)
    document = _read_document(path) or {}
    document["cars"] = [asdict(car) for car in cars]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(document, f, ensure_ascii=False, indent=2)
        f.write("\n")
