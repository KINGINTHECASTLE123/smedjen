import datetime
import json

import pytest

from carcost.cli import main
from carcost.driving import Reading
from carcost.fixed_costs import FixedCost
from carcost.forecast import forecast
from carcost.fuel import FuelEntry
from carcost.model import Car, save_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NAME = AYGO.name
RATE = 15

D = datetime.date.fromisoformat

COSTS = [
    FixedCost(car=NAME, kind="insurance", kr=6000, per="year"),
    FixedCost(car=NAME, kind="green_owner_tax", kr=1200, per="half-year"),
]

FULL_READINGS = [
    Reading(car=NAME, date=D("2025-01-01"), km=10000),
    Reading(car=NAME, date=D("2026-01-01"), km=28000),
]
FULL_ENTRIES = [
    FuelEntry(car=NAME, date=D("2025-01-01"), amount=30.0, kr=500.0),
    FuelEntry(car=NAME, date=D("2025-04-01"), amount=450.0, kr=6300.0),
    FuelEntry(car=NAME, date=D("2026-01-01"), amount=450.0, kr=6300.0),
]

HALF_READINGS = [
    Reading(car=NAME, date=D("2024-07-02"), km=10000),
    Reading(car=NAME, date=D("2025-01-01"), km=19500),
    Reading(car=NAME, date=D("2025-07-02"), km=28000),
]
HALF_ENTRIES = [
    FuelEntry(car=NAME, date=D("2024-07-02"), amount=30.0, kr=500.0),
    FuelEntry(car=NAME, date=D("2024-12-01"), amount=450.0, kr=6300.0),
    FuelEntry(car=NAME, date=D("2025-07-02"), amount=450.0, kr=6300.0),
]


def half_year(months=12, year=2025, rate=RATE):
    return forecast(AYGO, rate, months, year, HALF_READINGS, HALF_ENTRIES, COSTS)


def half_document(**overrides):
    document = {
        "readings": [
            {"car": r.car, "date": r.date.isoformat(), "km": r.km} for r in HALF_READINGS
        ],
        "fuel": [
            {"car": e.car, "date": e.date.isoformat(), "amount": e.amount, "kr": e.kr}
            for e in HALF_ENTRIES
        ],
        "fixed_costs": [
            {"car": c.car, "kind": c.kind, "kr": c.kr, "per": c.per} for c in COSTS
        ],
        "depreciation": [{"car": NAME, "rate": RATE}],
    }
    document.update(overrides)
    return document


def write_file(tmp_path, document):
    path = tmp_path / "carcost.json"
    path.write_text(json.dumps({"cars": [], **document}), encoding="utf-8")
    save_cars(path, [AYGO])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


# AC1
def test_forecast_full_year():
    result = forecast(AYGO, RATE, 12, 2025, FULL_READINGS, FULL_ENTRIES, COSTS)
    assert result["days_so_far"] == 365
    assert result["km_so_far"] == 18000
    assert result["km"] == 18000
    assert result["energy"] == 12600.0
    assert result["depreciation"] == 18000.0
    assert result["fixed"] == 8400.0
    assert result["total"] == 39000.0
    assert result["per_km"] == 2.17


# AC2
def test_forecast_year_so_far():
    result = half_year()
    assert result == {
        "days_so_far": 182,
        "km_so_far": 8500,
        "km": 17525,
        "energy": 12267.26,
        "depreciation": 18000.0,
        "fixed": 8400.0,
        "total": 38667.26,
        "per_km": 2.21,
    }


# AC3
def test_forecast_leap_year():
    result = half_year(year=2024)
    assert result["days_so_far"] == 183
    assert result["km_so_far"] == 9500
    assert result["km"] == 18525
    assert result["total"] == 39367.26
    assert result["per_km"] == 2.13


# AC4
def test_forecast_longer_ownership():
    result = half_year(months=24)
    assert result["depreciation"] == 16650.0
    assert result["total"] == 37317.26


# AC5
def test_forecast_errors():
    with pytest.raises(ValueError) as exc:
        half_year(year=2026)
    assert str(exc.value) == "No driving log for 'Toyota Aygo' in 2026."

    with pytest.raises(ValueError, match="No depreciation rate set for 'Toyota Aygo'."):
        half_year(rate=None)

    with pytest.raises(ValueError, match="months must be at least 1"):
        half_year(months=0)


# AC6
def test_cli_forecast(tmp_path, capsys):
    path = write_file(tmp_path, half_document())

    assert run(path, "forecast", NAME, "--year", "2025", "--months", "12") == 0
    assert capsys.readouterr().out == (
        "Forecast for 2025 (182 of 365 days in the driving log)\n"
        "Driving: 17525 km (8500 km so far)\n"
        "Depreciation: 18000.00 kr\n"
        "Energy: 12267.26 kr\n"
        "Fixed costs: 8400.00 kr\n"
        "Total: 38667.26 kr\n"
        "Per km: 2.21 kr/km\n"
    )


# AC7
@pytest.mark.parametrize(
    ("name", "year", "overrides", "message"),
    [
        ("Tesla Model Y", "2025", {}, "No car named 'Tesla Model Y' found."),
        (NAME, "2026", {}, "No driving log for 'Toyota Aygo' in 2026."),
        (NAME, "2025", {"depreciation": []}, "No depreciation rate set for 'Toyota Aygo'."),
    ],
)
def test_cli_forecast_errors(tmp_path, capsys, name, year, overrides, message):
    path = write_file(tmp_path, half_document(**overrides))
    before = path.read_bytes()

    assert run(path, "forecast", name, "--year", year, "--months", "12") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"carcost: error: {message}\n"
    assert path.read_bytes() == before
