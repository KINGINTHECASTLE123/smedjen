import datetime
import json

import pytest

from carcost.cli import main
from carcost.driving import Reading, add_reading, load_readings
from carcost.fuel import FuelEntry, add_fuel, load_fuel, real_consumption
from carcost.model import Car, save_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
MODEL_Y = Car(name="Tesla Model Y", purchase_price=350000, fuel_type="el", expected_consumption=17.0)
NAME = AYGO.name


def d(text):
    return datetime.date.fromisoformat(text)


def cars_file(tmp_path):
    path = tmp_path / "carcost.json"
    save_cars(path, [AYGO, MODEL_Y])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


AYGO_READINGS = [Reading(NAME, d("2026-01-01"), 45000), Reading(NAME, d("2026-03-01"), 46000)]
AYGO_ENTRIES = [
    FuelEntry(NAME, d("2026-01-20"), 25.0, 350.0),
    FuelEntry(NAME, d("2026-02-15"), 26.0, 364.0),
]


# AC3 (Jacob's AC1)
def test_load_fuel_empty_for_missing_file_or_key(tmp_path):
    assert load_fuel(tmp_path / "missing.json") == []

    path = tmp_path / "carcost.json"
    path.write_text(json.dumps({"cars": [], "readings": []}), encoding="utf-8")
    assert load_fuel(path) == []


# Jacob's AC2
def test_add_fuel_keeps_other_keys(tmp_path):
    path = cars_file(tmp_path)
    add_reading(path, NAME, d("2026-01-01"), 45000)
    before = json.loads(path.read_text(encoding="utf-8"))

    add_fuel(path, NAME, d("2026-01-20"), 25, 350)
    add_fuel(path, NAME, d("2026-01-20"), 5, 70)  # same date is allowed

    assert load_fuel(path) == [
        FuelEntry(NAME, d("2026-01-20"), 25.0, 350.0),
        FuelEntry(NAME, d("2026-01-20"), 5.0, 70.0),
    ]
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["cars"] == before["cars"]
    assert after["readings"] == before["readings"]
    assert after["fuel"][0] == {"car": NAME, "date": "2026-01-20", "amount": 25.0, "kr": 350.0}


# AC4 (Jacob's AC3)
def test_add_fuel_unknown_car(tmp_path):
    path = cars_file(tmp_path)
    with pytest.raises(ValueError):
        add_fuel(path, "Unknown", d("2026-01-20"), 25, 350)
    assert load_fuel(path) == []


# AC5 (Jacob's AC4)
def test_add_fuel_invalid_amount_or_kr(tmp_path):
    path = cars_file(tmp_path)
    for amount, kr in [(0, 350), (-1, 350), (25, -0.01)]:
        with pytest.raises(ValueError):
            add_fuel(path, NAME, d("2026-01-20"), amount, kr)
    assert load_fuel(path) == []

    add_fuel(path, NAME, d("2026-01-20"), 25, 0)  # kr 0 is allowed
    assert len(load_fuel(path)) == 1


# AC1, AC6 (Jacob's AC5)
def test_real_consumption_petrol():
    assert real_consumption(AYGO, AYGO_READINGS, AYGO_ENTRIES) == 19.6


def test_real_consumption_ignores_other_cars():
    readings = AYGO_READINGS + [Reading(MODEL_Y.name, d("2026-01-15"), 0)]
    entries = AYGO_ENTRIES + [FuelEntry(MODEL_Y.name, d("2026-02-01"), 99.0, 0.0)]
    assert real_consumption(AYGO, readings, entries) == 19.6


# AC7 (Jacob's AC6)
def test_real_consumption_ignores_entries_outside_period():
    entries = AYGO_ENTRIES + [
        FuelEntry(NAME, d("2026-01-01"), 30.0, 420.0),
        FuelEntry(NAME, d("2026-03-05"), 40.0, 560.0),
    ]
    assert real_consumption(AYGO, AYGO_READINGS, entries) == 19.6


# AC2, AC8 (Jacob's AC7)
def test_real_consumption_el():
    name = MODEL_Y.name
    readings = [Reading(name, d("2026-01-01"), 10000), Reading(name, d("2026-02-01"), 11200)]
    entries = [FuelEntry(name, d("2026-01-10"), 100.0, 250.0), FuelEntry(name, d("2026-01-25"), 98.0, 245.0)]
    assert real_consumption(MODEL_Y, readings, entries) == 16.5


# AC9 (Jacob's AC8)
def test_real_consumption_not_enough_data():
    assert real_consumption(AYGO, [], AYGO_ENTRIES) is None
    assert real_consumption(AYGO, AYGO_READINGS[:1], AYGO_ENTRIES) is None
    assert real_consumption(AYGO, AYGO_READINGS, []) is None
    outside = [FuelEntry(NAME, d("2026-01-01"), 30.0, 420.0), FuelEntry(NAME, d("2026-03-05"), 40.0, 560.0)]
    assert real_consumption(AYGO, AYGO_READINGS, outside) is None
    # 0 km between the readings.
    same_km = [Reading(NAME, d("2026-01-01"), 45000), Reading(NAME, d("2026-03-01"), 45000)]
    assert real_consumption(AYGO, same_km, AYGO_ENTRIES) is None


# AC10 (Jacob's AC9)
def test_cli_add_fuel(tmp_path, capsys):
    path = cars_file(tmp_path)
    assert run(path, "add-fuel", "Toyota Aygo", "--date", "2026-01-20", "--amount", "25", "--kr", "350") == 0
    assert capsys.readouterr().out == "Added fuel for Toyota Aygo: 25.0 l for 350.0 kr on 2026-01-20.\n"
    assert load_fuel(path) == [FuelEntry(NAME, d("2026-01-20"), 25.0, 350.0)]

    assert run(path, "add-fuel", MODEL_Y.name, "--date", "2026-01-10", "--amount", "100", "--kr", "250") == 0
    assert capsys.readouterr().out == "Added fuel for Tesla Model Y: 100.0 kWh for 250.0 kr on 2026-01-10.\n"


def test_cli_add_fuel_invalid_amount_exits_1(tmp_path, capsys):
    path = cars_file(tmp_path)
    before = path.read_text(encoding="utf-8")
    assert run(path, "add-fuel", NAME, "--date", "2026-01-20", "--amount", "0", "--kr", "350") == 1
    assert capsys.readouterr().err.startswith("carcost: error: ")
    assert path.read_text(encoding="utf-8") == before


# AC11 (Jacob's AC10)
def test_cli_consumption(tmp_path, capsys):
    path = cars_file(tmp_path)
    assert run(path, "add-reading", NAME, "--date", "2026-01-01", "--km", "45000") == 0
    assert run(path, "add-reading", NAME, "--date", "2026-03-01", "--km", "46000") == 0
    assert run(path, "add-fuel", NAME, "--date", "2026-01-20", "--amount", "25", "--kr", "350") == 0
    assert run(path, "add-fuel", NAME, "--date", "2026-02-15", "--amount", "26", "--kr", "364") == 0
    capsys.readouterr()

    assert run(path, "consumption", NAME) == 0
    assert capsys.readouterr().out == "Real consumption: 19.6 km/l (expected 20.0 km/l)\n"


# AC12 (Jacob's AC11)
def test_cli_consumption_not_enough_data(tmp_path, capsys):
    path = cars_file(tmp_path)
    expected = "Not enough data for Toyota Aygo: need two readings and fuel bought between them.\n"
    assert run(path, "consumption", NAME) == 0
    assert capsys.readouterr().out == expected

    assert run(path, "add-reading", NAME, "--date", "2026-01-01", "--km", "45000") == 0
    assert run(path, "add-reading", NAME, "--date", "2026-03-01", "--km", "46000") == 0
    capsys.readouterr()
    assert run(path, "consumption", NAME) == 0
    assert capsys.readouterr().out == expected


# AC13 (Jacob's AC12)
def test_cli_fuel_unknown_car_exits_1(tmp_path, capsys):
    path = cars_file(tmp_path)
    before = path.read_text(encoding="utf-8")

    assert run(path, "add-fuel", "Unknown", "--date", "2026-01-20", "--amount", "25", "--kr", "350") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("carcost: error: ")
    assert path.read_text(encoding="utf-8") == before

    assert run(path, "consumption", "Unknown") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("carcost: error: ")
    assert path.read_text(encoding="utf-8") == before
    assert load_readings(path) == []
