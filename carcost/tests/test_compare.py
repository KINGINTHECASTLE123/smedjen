import datetime
import json

import pytest

from carcost.cli import main
from carcost.compare import break_even
from carcost.driving import Reading
from carcost.fixed_costs import FixedCost
from carcost.fuel import FuelEntry
from carcost.model import Car, save_cars
from carcost.tco import total_cost

D = datetime.date.fromisoformat
RATE = 15

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NIRO = Car(name="Kia e-Niro", purchase_price=160000, fuel_type="el", expected_consumption=15.0)
AYGO2 = Car(name="Toyota Aygo 2", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)


def aygo_data(name):
    readings = [
        Reading(car=name, date=D("2025-01-01"), km=10000),
        Reading(car=name, date=D("2026-01-01"), km=28000),
    ]
    entries = [
        FuelEntry(car=name, date=D("2025-01-01"), amount=30.0, kr=500.0),
        FuelEntry(car=name, date=D("2025-04-01"), amount=450.0, kr=6300.0),
        FuelEntry(car=name, date=D("2026-01-01"), amount=450.0, kr=6300.0),
    ]
    costs = [
        FixedCost(car=name, kind="insurance", kr=6000, per="year"),
        FixedCost(car=name, kind="green_owner_tax", kr=1200, per="half-year"),
    ]
    return readings, entries, costs


AYGO_READINGS, AYGO_ENTRIES, AYGO_COSTS = aygo_data(AYGO.name)
AYGO2_READINGS, AYGO2_ENTRIES, AYGO2_COSTS = aygo_data(AYGO2.name)

NIRO_READINGS = [
    Reading(car=NIRO.name, date=D("2025-01-01"), km=5000),
    Reading(car=NIRO.name, date=D("2026-01-01"), km=23000),
]
NIRO_ENTRIES = [
    FuelEntry(car=NIRO.name, date=D("2025-06-01"), amount=1350.0, kr=2700.0),
    FuelEntry(car=NIRO.name, date=D("2026-01-01"), amount=1350.0, kr=2700.0),
]
NIRO_COSTS = [
    FixedCost(car=NIRO.name, kind="insurance", kr=9000, per="year"),
    FixedCost(car=NIRO.name, kind="green_owner_tax", kr=1500, per="half-year"),
]


def aygo_result(months=12):
    return total_cost(AYGO, RATE, months, AYGO_READINGS, AYGO_ENTRIES, AYGO_COSTS)


def niro_result(months=12, costs=NIRO_COSTS):
    return total_cost(NIRO, RATE, months, NIRO_READINGS, NIRO_ENTRIES, costs)


def base_document(with_aygo2=False, niro_costs=True, rates=None):
    readings = AYGO_READINGS + NIRO_READINGS
    entries = AYGO_ENTRIES + NIRO_ENTRIES
    costs = AYGO_COSTS + (NIRO_COSTS if niro_costs else [])
    names = [AYGO.name, NIRO.name]
    if with_aygo2:
        readings += AYGO2_READINGS
        entries += AYGO2_ENTRIES
        costs += AYGO2_COSTS
        names.append(AYGO2.name)
    return {
        "readings": [{"car": r.car, "date": r.date.isoformat(), "km": r.km} for r in readings],
        "fuel": [
            {"car": e.car, "date": e.date.isoformat(), "amount": e.amount, "kr": e.kr}
            for e in entries
        ],
        "fixed_costs": [{"car": c.car, "kind": c.kind, "kr": c.kr, "per": c.per} for c in costs],
        "depreciation": [{"car": n, "rate": RATE} for n in (names if rates is None else rates)],
    }


def write_file(tmp_path, document):
    path = tmp_path / "carcost.json"
    path.write_text(json.dumps({"cars": [], **document}), encoding="utf-8")
    save_cars(path, [AYGO, NIRO, AYGO2])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


# AC1
def test_break_even_base():
    aygo, niro = aygo_result(), niro_result()
    assert break_even(aygo, niro) == 24000
    assert break_even(niro, aygo) == 24000


# AC2
def test_break_even_longer_ownership():
    assert break_even(aygo_result(24), niro_result(24)) == 22875


# AC3
def test_break_even_none_when_one_is_cheaper():
    assert break_even(aygo_result(), niro_result(costs=[])) is None


# AC4
def test_break_even_none_when_equal():
    aygo = aygo_result()
    assert break_even(aygo, aygo) is None


# AC5
def test_cli_compare(tmp_path, capsys):
    path = write_file(tmp_path, base_document())

    assert run(path, "compare", "Toyota Aygo", "Kia e-Niro", "--months", "12") == 0
    assert capsys.readouterr().out == (
        "               Toyota Aygo  Kia e-Niro\n"
        "Depreciation       1500.00     2000.00\n"
        "Energy             1050.00      450.00\n"
        "Fixed costs         700.00     1000.00\n"
        "Total              3250.00     3450.00\n"
        "Per km                2.17        2.30\n"
        "Break-even: 24000 km/year. Below that Toyota Aygo is cheaper, above it Kia e-Niro.\n"
    )


# AC6
def test_cli_compare_no_break_even(tmp_path, capsys):
    path = write_file(tmp_path, base_document(niro_costs=False))
    assert run(path, "compare", "Toyota Aygo", "Kia e-Niro", "--months", "12") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == "Break-even: none. Kia e-Niro is cheaper at any distance."

    path = write_file(tmp_path, base_document(with_aygo2=True))
    assert run(path, "compare", "Toyota Aygo", "Toyota Aygo 2", "--months", "12") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == "Break-even: none. The cars cost the same at any distance."


# AC7
@pytest.mark.parametrize(
    ("args", "rates", "message"),
    [
        (["Tesla Model Y", "Kia e-Niro", "--months", "12"], None, "No car named 'Tesla Model Y' found."),
        (["Toyota Aygo", "Tesla Model Y", "--months", "12"], None, "No car named 'Tesla Model Y' found."),
        (["Toyota Aygo", "Toyota Aygo", "--months", "12"], None, "Pick two different cars."),
        (
            ["Toyota Aygo", "Kia e-Niro", "--months", "12"],
            ["Toyota Aygo"],
            "No depreciation rate set for 'Kia e-Niro'.",
        ),
        (["Toyota Aygo", "Kia e-Niro", "--months", "0"], None, "months must be at least 1, got 0"),
    ],
)
def test_cli_compare_errors(tmp_path, capsys, args, rates, message):
    path = write_file(tmp_path, base_document(rates=rates))
    before = path.read_bytes()

    assert run(path, "compare", *args) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"carcost: error: {message}\n"
    assert path.read_bytes() == before
