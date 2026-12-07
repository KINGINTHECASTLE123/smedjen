import json

import pytest

from carcost.cli import main
from carcost.fixed_costs import FixedCost, load_fixed_costs, monthly_fixed_costs, set_fixed_cost
from carcost.model import Car, load_cars, save_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NAME = AYGO.name


def aygo_file(tmp_path):
    path = tmp_path / "carcost.json"
    save_cars(path, [AYGO])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


def set_aygo_costs(path):
    set_fixed_cost(path, NAME, "insurance", 4800)
    set_fixed_cost(path, NAME, "green_owner_tax", 660, per="half-year")
    set_fixed_cost(path, NAME, "service", 2400, per="year")
    set_fixed_cost(path, NAME, "parking", 0, per="month")


# AC1
def test_load_fixed_costs_missing_file_or_key(tmp_path):
    assert load_fixed_costs(tmp_path / "missing.json") == []

    path = tmp_path / "carcost.json"
    path.write_text(json.dumps({"cars": []}), encoding="utf-8")
    assert load_fixed_costs(path) == []


# AC2
def test_set_fixed_cost_keeps_other_keys(tmp_path):
    path = tmp_path / "carcost.json"
    readings = [{"car": NAME, "date": "2026-01-03", "km": 45000}]
    path.write_text(
        json.dumps({"cars": [], "readings": readings, "settings": {"currency": "kr"}}),
        encoding="utf-8",
    )
    save_cars(path, [AYGO])

    set_fixed_cost(path, NAME, "insurance", 4800)

    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["readings"] == readings
    assert document["settings"] == {"currency": "kr"}
    assert load_cars(path) == [AYGO]
    assert document["fixed_costs"] == [
        {"car": NAME, "kind": "insurance", "kr": 4800, "per": "year"}
    ]
    assert load_fixed_costs(path) == [FixedCost(NAME, "insurance", 4800, "year")]


# AC3
def test_set_fixed_cost_replaces_existing_entry(tmp_path):
    path = aygo_file(tmp_path)
    set_fixed_cost(path, NAME, "insurance", 4800)
    set_fixed_cost(path, NAME, "service", 2400)

    set_fixed_cost(path, NAME, "insurance", 5100, per="half-year")

    costs = load_fixed_costs(path)
    assert sorted(costs, key=lambda c: c.kind) == [
        FixedCost(NAME, "insurance", 5100, "half-year"),
        FixedCost(NAME, "service", 2400, "year"),
    ]


# AC4
@pytest.mark.parametrize(
    "car, kind, kr, message",
    [
        ("Tesla Model Y", "insurance", 4800, "No car named 'Tesla Model Y'"),
        (NAME, "fuel", 4800, "unknown kind 'fuel'"),
        (NAME, "insurance", -1, "kr must not be negative"),
    ],
)
def test_set_fixed_cost_raises_value_error(tmp_path, car, kind, kr, message):
    path = aygo_file(tmp_path)
    with pytest.raises(ValueError, match=message):
        set_fixed_cost(path, car, kind, kr)
    assert load_fixed_costs(path) == []


def test_set_fixed_cost_unknown_per(tmp_path):
    path = aygo_file(tmp_path)
    with pytest.raises(ValueError, match="unknown per 'week'"):
        set_fixed_cost(path, NAME, "insurance", 4800, per="week")
    assert load_fixed_costs(path) == []


# AC5
def test_monthly_fixed_costs_aygo(tmp_path):
    path = aygo_file(tmp_path)
    set_aygo_costs(path)

    assert monthly_fixed_costs(load_fixed_costs(path), NAME) == {
        "insurance": 400.0,
        "green_owner_tax": 110.0,
        "service": 200.0,
        "parking": 0.0,
        "total": 710.0,
    }


def test_monthly_fixed_costs_quarter():
    costs = [FixedCost(NAME, "insurance", 1200, "quarter")]
    assert monthly_fixed_costs(costs, NAME) == {"insurance": 400.0, "total": 400.0}


def test_monthly_fixed_costs_rounds_and_ignores_other_cars():
    costs = [
        FixedCost(NAME, "insurance", 1000, "year"),
        FixedCost("Tesla Model Y", "insurance", 9000, "year"),
    ]
    assert monthly_fixed_costs(costs, NAME) == {"insurance": 83.33, "total": 83.33}
    assert monthly_fixed_costs(costs, "Unknown") == {"total": 0.0}


# AC6
def test_cli_set_cost(tmp_path, capsys):
    path = aygo_file(tmp_path)

    assert run(path, "set-cost", NAME, "--kind", "insurance", "--kr", "4800") == 0
    assert capsys.readouterr().out == "Set insurance for Toyota Aygo: 4800 kr per year.\n"

    assert run(path, "set-cost", NAME, "--kind", "green_owner_tax", "--kr", "660", "--per", "half-year") == 0
    assert capsys.readouterr().out == "Set green_owner_tax for Toyota Aygo: 660 kr per half-year.\n"

    assert load_fixed_costs(path) == [
        FixedCost(NAME, "insurance", 4800, "year"),
        FixedCost(NAME, "green_owner_tax", 660, "half-year"),
    ]


def test_cli_set_cost_invalid_per_is_usage_error(tmp_path):
    path = aygo_file(tmp_path)
    with pytest.raises(SystemExit) as exc_info:
        run(path, "set-cost", NAME, "--kind", "insurance", "--kr", "4800", "--per", "week")
    assert exc_info.value.code == 2


def test_cli_set_cost_negative_kr_exits_1(tmp_path, capsys):
    path = aygo_file(tmp_path)
    assert run(path, "set-cost", NAME, "--kind", "insurance", "--kr", "-5") == 1
    assert capsys.readouterr().err.startswith("carcost: error: ")


# AC7
def test_cli_fixed_costs(tmp_path, capsys):
    path = aygo_file(tmp_path)
    set_aygo_costs(path)

    assert run(path, "fixed-costs", NAME) == 0
    assert capsys.readouterr().out == (
        "insurance: 400.0 kr/month\n"
        "green_owner_tax: 110.0 kr/month\n"
        "service: 200.0 kr/month\n"
        "parking: 0.0 kr/month\n"
        "Total: 710.0 kr/month\n"
    )


# AC8
def test_cli_fixed_costs_unknown_car(tmp_path, capsys):
    path = aygo_file(tmp_path)

    assert run(path, "fixed-costs", "Tesla Model Y") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "carcost: error: No car named 'Tesla Model Y' found.\n"

    assert run(path, "set-cost", "Tesla Model Y", "--kind", "insurance", "--kr", "4800") == 1
    assert capsys.readouterr().err == "carcost: error: No car named 'Tesla Model Y' found.\n"
