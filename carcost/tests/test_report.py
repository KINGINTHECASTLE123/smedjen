import datetime
import json

import pytest

from carcost.cli import main
from carcost.compare import break_even_line
from carcost.driving import Reading
from carcost.fixed_costs import FixedCost
from carcost.fuel import FuelEntry
from carcost.model import Car, save_cars
from carcost.report import car_report, comparison_report
from carcost.tco import total_cost

D = datetime.date.fromisoformat
RATE = 15

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
NIRO = Car(name="Kia e-Niro", purchase_price=160000, fuel_type="el", expected_consumption=15.0)

AYGO_READINGS = [
    Reading(car=AYGO.name, date=D("2025-01-01"), km=10000),
    Reading(car=AYGO.name, date=D("2026-01-01"), km=28000),
]
AYGO_ENTRIES = [
    FuelEntry(car=AYGO.name, date=D("2025-01-01"), amount=30.0, kr=500.0),
    FuelEntry(car=AYGO.name, date=D("2025-04-01"), amount=450.0, kr=6300.0),
    FuelEntry(car=AYGO.name, date=D("2026-01-01"), amount=450.0, kr=6300.0),
]
AYGO_COSTS = [
    FixedCost(car=AYGO.name, kind="insurance", kr=6000, per="year"),
    FixedCost(car=AYGO.name, kind="green_owner_tax", kr=1200, per="half-year"),
]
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

CAR_REPORT = """\
# Cost report: Toyota Aygo

Ownership period: 12 months. Amounts in kr per month; per km in kr/km.

| Part | Toyota Aygo |
|------|------------:|
| Depreciation | 1500.00 |
| Energy | 1050.00 |
| Fixed costs | 700.00 |
| **Total** | **3250.00** |
| Per km | 2.17 |

Driving: 1500 km/month.
"""

COMPARISON_REPORT = """\
# Cost comparison: Toyota Aygo vs Kia e-Niro

Ownership period: 12 months. Amounts in kr per month; per km in kr/km.

| Part | Toyota Aygo | Kia e-Niro |
|------|------------:|-----------:|
| Depreciation | 1500.00 | 2000.00 |
| Energy | 1050.00 | 450.00 |
| Fixed costs | 700.00 | 1000.00 |
| **Total** | **3250.00** | **3450.00** |
| Per km | 2.17 | 2.30 |

Break-even: 24000 km/year. Below that Toyota Aygo is cheaper, above it Kia e-Niro.
"""


def aygo_result(months=12):
    return total_cost(AYGO, RATE, months, AYGO_READINGS, AYGO_ENTRIES, AYGO_COSTS)


def niro_result(months=12, costs=NIRO_COSTS):
    return total_cost(NIRO, RATE, months, NIRO_READINGS, NIRO_ENTRIES, costs)


def write_file(tmp_path, rates=(AYGO.name, NIRO.name)):
    path = tmp_path / "carcost.json"
    document = {
        "cars": [],
        "readings": [
            {"car": r.car, "date": r.date.isoformat(), "km": r.km}
            for r in AYGO_READINGS + NIRO_READINGS
        ],
        "fuel": [
            {"car": e.car, "date": e.date.isoformat(), "amount": e.amount, "kr": e.kr}
            for e in AYGO_ENTRIES + NIRO_ENTRIES
        ],
        "fixed_costs": [
            {"car": c.car, "kind": c.kind, "kr": c.kr, "per": c.per}
            for c in AYGO_COSTS + NIRO_COSTS
        ],
        "depreciation": [{"car": n, "rate": RATE} for n in rates],
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    save_cars(path, [AYGO, NIRO])
    return path


def run(path, *args):
    return main(["--file", str(path), *args])


# AC1
def test_car_report():
    assert car_report("Toyota Aygo", 12, aygo_result()) == CAR_REPORT


# AC2
def test_comparison_report():
    report = comparison_report("Toyota Aygo", "Kia e-Niro", 12, aygo_result(), niro_result())
    assert report == COMPARISON_REPORT


# AC3
def test_break_even_line():
    aygo = aygo_result()
    assert break_even_line("Toyota Aygo", "Kia e-Niro", aygo, niro_result()) == (
        "Break-even: 24000 km/year. Below that Toyota Aygo is cheaper, above it Kia e-Niro."
    )
    assert break_even_line("Toyota Aygo", "Kia e-Niro", aygo, niro_result(costs=[])) == (
        "Break-even: none. Kia e-Niro is cheaper at any distance."
    )
    assert break_even_line("Toyota Aygo", "Toyota Aygo 2", aygo, aygo) == (
        "Break-even: none. The cars cost the same at any distance."
    )


# AC4
def test_cli_export_car(tmp_path, capsys):
    path = write_file(tmp_path)
    before = path.read_bytes()
    output = tmp_path / "aygo.md"

    assert run(path, "export", "Toyota Aygo", "--months", "12", "--output", str(output)) == 0
    assert output.read_text(encoding="utf-8") == CAR_REPORT
    assert capsys.readouterr().out == f"Wrote {output}.\n"
    assert path.read_bytes() == before


# AC5
def test_cli_export_comparison(tmp_path, capsys):
    path = write_file(tmp_path)
    before = path.read_bytes()
    output = tmp_path / "compare.md"

    args = ["export", "Toyota Aygo", "Kia e-Niro", "--months", "12", "--output", str(output)]
    assert run(path, *args) == 0
    assert output.read_text(encoding="utf-8") == COMPARISON_REPORT
    assert capsys.readouterr().out == f"Wrote {output}.\n"
    assert path.read_bytes() == before


# AC6
def test_cli_export_overwrites_report(tmp_path, capsys):
    path = write_file(tmp_path)
    output = tmp_path / "aygo.md"
    output.write_text("old report\n", encoding="utf-8")

    assert run(path, "export", "Toyota Aygo", "--months", "12", "--output", str(output)) == 0
    assert output.read_text(encoding="utf-8") == CAR_REPORT
    assert capsys.readouterr().out == f"Wrote {output}.\n"


# AC7
@pytest.mark.parametrize(
    ("names", "rates", "output", "message"),
    [
        (["Tesla Model Y"], None, "report.md", "No car named 'Tesla Model Y' found."),
        (["Toyota Aygo", "Tesla Model Y"], None, "report.md", "No car named 'Tesla Model Y' found."),
        (["Toyota Aygo", "Toyota Aygo"], None, "report.md", "Pick two different cars."),
        (
            ["Toyota Aygo", "Kia e-Niro"],
            ["Toyota Aygo"],
            "report.md",
            "No depreciation rate set for 'Kia e-Niro'.",
        ),
        (["Toyota Aygo"], None, "carcost.json", "Refusing to overwrite the data file '{output}'."),
        (
            ["Toyota Aygo"],
            None,
            "missing/report.md",
            "Could not write '{output}': No such file or directory.",
        ),
    ],
)
def test_cli_export_errors(tmp_path, capsys, names, rates, output, message):
    path = write_file(tmp_path, rates=(AYGO.name, NIRO.name) if rates is None else rates)
    before = path.read_bytes()
    output_path = tmp_path / output

    args = ["export", *names, "--months", "12", "--output", str(output_path)]
    assert run(path, *args) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"carcost: error: {message.format(output=output_path)}\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["carcost.json"]
    assert path.read_bytes() == before
