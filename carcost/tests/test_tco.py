import datetime
import json

import pytest

from carcost.cli import main
from carcost.fixed_costs import FixedCost
from carcost.driving import Reading
from carcost.fuel import FuelEntry
from carcost.model import Car, save_cars
from carcost.tco import total_cost

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NAME = AYGO.name
RATE = 15

D = datetime.date.fromisoformat

READINGS = [
    Reading(car=NAME, date=D("2025-01-01"), km=10000),
    Reading(car=NAME, date=D("2026-01-01"), km=28000),
]
ENTRIES = [
    FuelEntry(car=NAME, date=D("2025-01-01"), amount=30.0, kr=500.0),
    FuelEntry(car=NAME, date=D("2025-04-01"), amount=400.0, kr=6300.0),
    FuelEntry(car=NAME, date=D("2026-01-01"), amount=400.0, kr=6300.0),
]
COSTS = [
    FixedCost(car=NAME, kind="insurance", kr=6000, per="year"),
    FixedCost(car=NAME, kind="green_owner_tax", kr=1200, per="half-year"),
]


def base_document(**overrides):
    document = {
        "readings": [
            {"car": r.car, "date": r.date.isoformat(), "km": r.km} for r in READINGS
        ],
        "fuel": [
            {"car": e.car, "date": e.date.isoformat(), "amount": e.amount, "kr": e.kr}
            for e in ENTRIES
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
def test_total_cost_base():
    assert total_cost(AYGO, RATE, 12, READINGS, ENTRIES, COSTS) == {
        "depreciation": 1500.0,
        "energy": 1050.0,
        "fixed": 700.0,
        "total": 3250.0,
        "km_per_month": 1500.0,
        "per_km": 2.17,
    }


# AC2
def test_total_cost_longer_ownership():
    result = total_cost(AYGO, RATE, 24, READINGS, ENTRIES, COSTS)
    assert result["depreciation"] == 1387.5
    assert result["total"] == 3137.5
    assert result["per_km"] == 2.09


# AC3
def test_total_cost_short_log_no_fixed_costs():
    readings = [
        Reading(car=NAME, date=D("2025-01-01"), km=0),
        Reading(car=NAME, date=D("2025-03-02"), km=3000),
    ]
    entries = [FuelEntry(car=NAME, date=D("2025-02-01"), amount=80.0, kr=1200.0)]
    result = total_cost(AYGO, RATE, 12, readings, entries, [])
    assert result["energy"] == 608.33
    assert result["fixed"] == 0.0
    assert result["total"] == 2108.33
    assert result["km_per_month"] == 1520.8
    assert result["per_km"] == 1.39


# AC4
def test_total_cost_missing_data():
    with pytest.raises(ValueError, match="No depreciation rate set for 'Toyota Aygo'."):
        total_cost(AYGO, None, 12, READINGS, ENTRIES, COSTS)

    log_error = (
        "Not enough driving log for 'Toyota Aygo': need two odometer readings with km driven."
    )
    with pytest.raises(ValueError) as exc:
        total_cost(AYGO, RATE, 12, READINGS[:1], ENTRIES, COSTS)
    assert str(exc.value) == log_error

    same_km = [READINGS[0], Reading(car=NAME, date=D("2026-01-01"), km=10000)]
    with pytest.raises(ValueError) as exc:
        total_cost(AYGO, RATE, 12, same_km, ENTRIES, COSTS)
    assert str(exc.value) == log_error

    with pytest.raises(ValueError) as exc:
        total_cost(AYGO, RATE, 12, READINGS, ENTRIES[:1], COSTS)
    assert str(exc.value) == (
        "No fuel or charging entries for 'Toyota Aygo' in the driving log period."
    )

    with pytest.raises(ValueError, match="months must be at least 1"):
        total_cost(AYGO, RATE, 0, READINGS, ENTRIES, COSTS)


# AC5
def test_cli_total(tmp_path, capsys):
    path = write_file(tmp_path, base_document())

    assert run(path, "total", NAME, "--months", "12") == 0
    assert capsys.readouterr().out == (
        "Depreciation: 1500.00 kr/month\n"
        "Energy: 1050.00 kr/month\n"
        "Fixed costs: 700.00 kr/month\n"
        "Total: 3250.00 kr/month\n"
        "Driving: 1500 km/month\n"
        "Per km: 2.17 kr/km\n"
    )


# AC6
@pytest.mark.parametrize(
    ("name", "overrides", "message"),
    [
        ("Tesla Model Y", {}, "No car named 'Tesla Model Y' found."),
        (NAME, {"depreciation": []}, "No depreciation rate set for 'Toyota Aygo'."),
        (
            NAME,
            {"readings": []},
            "Not enough driving log for 'Toyota Aygo': need two odometer readings with km driven.",
        ),
        (
            NAME,
            {"fuel": []},
            "No fuel or charging entries for 'Toyota Aygo' in the driving log period.",
        ),
    ],
)
def test_cli_total_errors(tmp_path, capsys, name, overrides, message):
    path = write_file(tmp_path, base_document(**overrides))
    before = path.read_bytes()

    assert run(path, "total", name, "--months", "12") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"carcost: error: {message}\n"
    assert path.read_bytes() == before


def test_cli_total_months_below_one(tmp_path, capsys):
    path = write_file(tmp_path, base_document())

    assert run(path, "total", NAME, "--months", "0") == 1
    assert capsys.readouterr().err == "carcost: error: months must be at least 1, got 0\n"
