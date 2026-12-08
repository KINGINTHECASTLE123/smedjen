import json

import pytest

from carcost.cli import main
from carcost.depreciation import load_depreciation, monthly_depreciation, set_depreciation, value_after
from carcost.model import Car, load_cars, save_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NAME = AYGO.name


def aygo_file(tmp_path):
    path = tmp_path / "carcost.json"
    save_cars(path, [AYGO])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


# AC1
def test_load_depreciation_empty_for_missing_file_or_key(tmp_path):
    assert load_depreciation(tmp_path / "missing.json") == {}

    path = tmp_path / "carcost.json"
    path.write_text(json.dumps({"cars": []}), encoding="utf-8")
    assert load_depreciation(path) == {}


# AC2
def test_set_depreciation_keeps_other_keys(tmp_path):
    path = tmp_path / "carcost.json"
    readings = [{"car": NAME, "date": "2026-01-03", "km": 45000}]
    fuel = [{"car": NAME, "date": "2026-01-20", "amount": 25.0, "kr": 350.0}]
    fixed_costs = [{"car": NAME, "kind": "insurance", "kr": 4800, "per": "year"}]
    path.write_text(
        json.dumps({"cars": [], "readings": readings, "fuel": fuel, "fixed_costs": fixed_costs}),
        encoding="utf-8",
    )
    save_cars(path, [AYGO])

    set_depreciation(path, NAME, 15)

    assert load_depreciation(path) == {NAME: 15}
    document = json.loads(path.read_text(encoding="utf-8"))
    assert load_cars(path) == [AYGO]
    assert document["readings"] == readings
    assert document["fuel"] == fuel
    assert document["fixed_costs"] == fixed_costs
    assert document["depreciation"] == [{"car": NAME, "rate": 15}]


# AC3
def test_set_depreciation_replaces_existing_rate(tmp_path):
    path = aygo_file(tmp_path)
    set_depreciation(path, NAME, 15)

    set_depreciation(path, NAME, 12.5)

    assert load_depreciation(path) == {NAME: 12.5}
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["depreciation"] == [{"car": NAME, "rate": 12.5}]


# AC4
@pytest.mark.parametrize(
    "car, rate",
    [("Tesla Model Y", 15), (NAME, -1), (NAME, 100.5), (NAME, "15"), (NAME, None)],
)
def test_set_depreciation_invalid(tmp_path, car, rate):
    path = aygo_file(tmp_path)
    with pytest.raises(ValueError):
        set_depreciation(path, car, rate)
    assert load_depreciation(path) == {}

    set_depreciation(path, NAME, 0)
    assert load_depreciation(path) == {NAME: 0}
    set_depreciation(path, NAME, 100)
    assert load_depreciation(path) == {NAME: 100}


# AC5
def test_value_after():
    assert value_after(300000, 15, 12) == 255000.0
    assert value_after(300000, 10, 12) == 270000.0
    assert value_after(300000, 15, 24) == 216750.0
    assert value_after(300000, 15, 0) == 300000.0


# AC6
def test_monthly_depreciation():
    assert monthly_depreciation(300000, 15, 12) == 3750.0
    assert monthly_depreciation(300000, 10, 12) == 2500.0
    assert monthly_depreciation(300000, 15, 24) == 3468.75
    assert monthly_depreciation(300000, 15, 6) == 3902.28


# AC7
def test_months_out_of_range():
    with pytest.raises(ValueError):
        value_after(300000, 15, -1)
    with pytest.raises(ValueError):
        monthly_depreciation(300000, 15, 0)


# AC8
def test_rate_edges():
    assert monthly_depreciation(300000, 0, 12) == 0.0
    assert value_after(300000, 100, 12) == 0.0
    assert monthly_depreciation(300000, 100, 12) == 25000.0


# AC9
def test_cli_set_depreciation(tmp_path, capsys):
    path = aygo_file(tmp_path)

    assert run(path, "set-depreciation", NAME, "--rate", "15") == 0

    assert capsys.readouterr().out == "Set depreciation for Toyota Aygo: 15 % per year.\n"
    assert load_depreciation(path) == {NAME: 15}


# AC10
def test_cli_depreciation(tmp_path, capsys):
    path = aygo_file(tmp_path)
    assert run(path, "set-depreciation", NAME, "--rate", "15") == 0
    capsys.readouterr()

    assert run(path, "depreciation", NAME, "--months", "12") == 0

    assert capsys.readouterr().out == (
        "Value after 12 months: 102000.00 kr\n"
        "Depreciation: 1500.00 kr/month\n"
    )


# AC11
def test_cli_depreciation_errors(tmp_path, capsys):
    path = aygo_file(tmp_path)
    before = path.read_text(encoding="utf-8")

    assert run(path, "depreciation", NAME, "--months", "12") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "carcost: error: No depreciation rate set for 'Toyota Aygo'.\n"

    assert run(path, "set-depreciation", "Tesla Model Y", "--rate", "15") == 1
    assert capsys.readouterr().err == "carcost: error: No car named 'Tesla Model Y' found.\n"

    assert run(path, "depreciation", "Tesla Model Y", "--months", "12") == 1
    assert capsys.readouterr().err == "carcost: error: No car named 'Tesla Model Y' found.\n"

    assert path.read_text(encoding="utf-8") == before
