import datetime
import json

import pytest

from carcost.cli import main
from carcost.driving import Reading, add_reading, km_per_month, load_readings
from carcost.model import Car, load_cars, save_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NAME = AYGO.name


def d(text):
    return datetime.date.fromisoformat(text)


def aygo_file(tmp_path):
    path = tmp_path / "carcost.json"
    save_cars(path, [AYGO])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


# AC1
def test_load_readings_empty_for_missing_file_or_key(tmp_path):
    assert load_readings(tmp_path / "missing.json") == []

    path = tmp_path / "carcost.json"
    path.write_text(json.dumps({"cars": []}), encoding="utf-8")
    assert load_readings(path) == []

    # A file with readings returns them, whether or not it has cars.
    path.write_text(
        json.dumps({"readings": [{"car": NAME, "date": "2026-01-03", "km": 45000}]}), encoding="utf-8"
    )
    assert load_readings(path) == [Reading(NAME, d("2026-01-03"), 45000)]


# AC2
def test_add_reading_keeps_cars(tmp_path):
    path = aygo_file(tmp_path)
    cars_before = json.loads(path.read_text(encoding="utf-8"))["cars"]

    add_reading(path, NAME, d("2026-01-03"), 45000)

    assert load_readings(path) == [Reading(NAME, d("2026-01-03"), 45000)]
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["cars"] == cars_before
    assert document["readings"] == [{"car": NAME, "date": "2026-01-03", "km": 45000}]


# AC3
def test_save_cars_keeps_readings(tmp_path):
    path = aygo_file(tmp_path)
    add_reading(path, NAME, d("2026-01-03"), 45000)

    save_cars(path, load_cars(path))

    assert load_readings(path) == [Reading(NAME, d("2026-01-03"), 45000)]


# AC4
def test_km_per_month_example():
    readings = [Reading(NAME, d("2026-01-03"), 45000), Reading(NAME, d("2026-02-20"), 46500)]
    assert km_per_month(readings, NAME) == {"2026-01": 906, "2026-02": 594}


# AC5
def test_km_per_month_three_months():
    readings = [Reading(NAME, d("2026-03-10"), 10490), Reading(NAME, d("2026-01-20"), 10000)]
    assert km_per_month(readings, NAME) == {"2026-01": 120, "2026-02": 280, "2026-03": 90}


def test_km_per_month_ignores_other_cars_and_sums_several_stretches():
    readings = [
        Reading(NAME, d("2026-01-01"), 1000),
        Reading("Other", d("2026-01-01"), 0),
        Reading(NAME, d("2026-01-11"), 1100),
        Reading("Other", d("2026-03-01"), 99999),
        Reading(NAME, d("2026-02-05"), 1200),
    ]
    assert km_per_month(readings, NAME) == {"2026-01": 184, "2026-02": 16}


# AC6
def test_km_per_month_fewer_than_two_readings():
    assert km_per_month([], NAME) == {}
    assert km_per_month([Reading(NAME, d("2026-01-03"), 45000)], NAME) == {}
    assert km_per_month([Reading("Other", d("2026-01-03"), 1), Reading(NAME, d("2026-02-03"), 2)], NAME) == {}


# AC7
def test_add_reading_unknown_car(tmp_path):
    path = aygo_file(tmp_path)
    with pytest.raises(ValueError):
        add_reading(path, "Unknown", d("2026-01-03"), 45000)
    assert load_readings(path) == []


# AC8
def test_add_reading_negative_km(tmp_path):
    path = aygo_file(tmp_path)
    with pytest.raises(ValueError):
        add_reading(path, NAME, d("2026-01-03"), -1)
    assert load_readings(path) == []


# AC9
def test_add_reading_duplicate_date(tmp_path):
    path = aygo_file(tmp_path)
    add_reading(path, NAME, d("2026-01-03"), 45000)
    with pytest.raises(ValueError):
        add_reading(path, NAME, d("2026-01-03"), 45000)
    assert len(load_readings(path)) == 1


# AC10
def test_add_reading_odometer_backwards(tmp_path):
    path = aygo_file(tmp_path)
    add_reading(path, NAME, d("2026-01-03"), 45000)
    add_reading(path, NAME, d("2026-02-20"), 46500)

    # Lower than an earlier reading.
    with pytest.raises(ValueError):
        add_reading(path, NAME, d("2026-03-01"), 46000)
    # Higher than a later reading.
    with pytest.raises(ValueError):
        add_reading(path, NAME, d("2026-01-01"), 45001)
    # In between is fine; equal values are allowed.
    add_reading(path, NAME, d("2026-02-01"), 46500)
    assert len(load_readings(path)) == 3


# AC11
def test_cli_add_reading(tmp_path, capsys):
    path = aygo_file(tmp_path)
    code = main(["--file", str(path), "add-reading", "Toyota Aygo", "--date", "2026-01-03", "--km", "45000"])
    assert code == 0
    assert capsys.readouterr().out == "Added reading for Toyota Aygo: 45000 km on 2026-01-03.\n"
    assert load_readings(path) == [Reading(NAME, d("2026-01-03"), 45000)]


def test_cli_add_reading_invalid_date_is_usage_error(tmp_path):
    path = aygo_file(tmp_path)
    with pytest.raises(SystemExit) as exc:
        run(path, "add-reading", NAME, "--date", "2026-13-01", "--km", "1")
    assert exc.value.code == 2


# AC12
def test_cli_km_per_month(tmp_path, capsys):
    path = aygo_file(tmp_path)
    assert run(path, "add-reading", NAME, "--date", "2026-01-03", "--km", "45000") == 0
    assert run(path, "add-reading", NAME, "--date", "2026-02-20", "--km", "46500") == 0
    capsys.readouterr()

    assert run(path, "km-per-month", NAME) == 0
    assert capsys.readouterr().out == "2026-01: 906 km\n2026-02: 594 km\n"


# AC13
def test_cli_unknown_car_exits_1(tmp_path, capsys):
    path = aygo_file(tmp_path)
    before = path.read_text(encoding="utf-8")

    assert run(path, "add-reading", "Unknown", "--date", "2026-01-03", "--km", "45000") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("carcost: error: ")
    assert path.read_text(encoding="utf-8") == before

    assert run(path, "km-per-month", "Unknown") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("carcost: error: ")
    assert path.read_text(encoding="utf-8") == before


# AC14
def test_cli_km_per_month_needs_two_readings(tmp_path, capsys):
    path = aygo_file(tmp_path)
    assert run(path, "km-per-month", NAME) == 0
    assert capsys.readouterr().out == "Need at least two readings for Toyota Aygo.\n"

    assert run(path, "add-reading", NAME, "--date", "2026-01-03", "--km", "45000") == 0
    capsys.readouterr()
    assert run(path, "km-per-month", NAME) == 0
    assert capsys.readouterr().out == "Need at least two readings for Toyota Aygo.\n"
