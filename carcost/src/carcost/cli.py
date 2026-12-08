"""Command-line entry point for carcost.

Usage: ``carcost [--file PATH] add-car|list|show|add-reading|km-per-month|set-cost|fixed-costs|
add-fuel|consumption|
set-depreciation|depreciation|total|compare|forecast|export``. The data file defaults to ``carcost.json`` in the current directory.
"""

import argparse
import datetime
import math
import sys
from pathlib import Path

from carcost import __version__
from carcost.compare import break_even_line
from carcost.depreciation import load_depreciation, monthly_depreciation, set_depreciation, value_after
from carcost.driving import add_reading, km_per_month, load_readings
from carcost.forecast import forecast
from carcost.fixed_costs import KINDS, PERIODS, load_fixed_costs, monthly_fixed_costs, set_fixed_cost
from carcost.fuel import add_fuel, load_fuel, real_consumption
from carcost.model import FUEL_TYPES, Car, load_cars, save_cars
from carcost.report import car_report, comparison_report
from carcost.tco import total_cost

DEFAULT_FILE = "carcost.json"
UNITS = {"petrol": "km/l", "diesel": "km/l", "el": "kWh/100km"}
AMOUNT_UNITS = {"petrol": "l", "diesel": "l", "el": "kWh"}


class CliError(Exception):
    """An error reported as ``carcost: error: <message>`` with exit code 1."""


def _iso_date(value: str) -> datetime.date:
    try:
        date = datetime.date.fromisoformat(value)
    except ValueError:
        date = None
    if date is None or date.isoformat() != value:
        raise argparse.ArgumentTypeError(f"invalid date '{value}', expected YYYY-MM-DD")
    return date


def _amount(value: str) -> int | float:
    """Parse a kroner amount: a whole number stays an int, otherwise a finite float."""
    try:
        return int(value)
    except ValueError:
        pass
    try:
        amount = float(value)
    except ValueError:
        amount = None
    if amount is None or not math.isfinite(amount):
        raise argparse.ArgumentTypeError(f"invalid amount '{value}'")
    return amount


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="carcost",
        description="Calculate what a car really costs, per km and per month.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--file",
        default=DEFAULT_FILE,
        metavar="PATH",
        help=f"car data file (default: {DEFAULT_FILE} in the current directory)",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    add = subparsers.add_parser("add-car", help="add a car")
    add.add_argument("--name", required=True, help="name of the car")
    add.add_argument("--price", required=True, type=int, help="purchase price in whole kroner")
    add.add_argument("--fuel", required=True, choices=FUEL_TYPES, help="fuel type")
    add.add_argument(
        "--consumption",
        required=True,
        type=float,
        help="expected consumption (km/l for petrol and diesel, kWh/100km for el)",
    )

    subparsers.add_parser("list", help="list all cars")

    show = subparsers.add_parser("show", help="show one car")
    show.add_argument("name", help="name of the car")

    reading = subparsers.add_parser("add-reading", help="add an odometer reading")
    reading.add_argument("name", help="name of the car")
    reading.add_argument("--date", required=True, type=_iso_date, help="date of the reading (YYYY-MM-DD)")
    reading.add_argument("--km", required=True, type=int, help="odometer reading in whole km")

    per_month = subparsers.add_parser("km-per-month", help="show km driven per month")
    per_month.add_argument("name", help="name of the car")

    set_cost = subparsers.add_parser("set-cost", help="set a fixed cost for a car")
    set_cost.add_argument("name", help="name of the car")
    set_cost.add_argument("--kind", required=True, choices=KINDS, help="kind of fixed cost")
    set_cost.add_argument("--kr", required=True, type=_amount, help="amount on the bill in kroner")
    set_cost.add_argument(
        "--per", default="year", choices=PERIODS, help="period the bill covers (default: year)"
    )

    fixed = subparsers.add_parser("fixed-costs", help="show fixed costs per month")
    fixed.add_argument("name", help="name of the car")

    fuel = subparsers.add_parser("add-fuel", help="add a fuel or charging entry")
    fuel.add_argument("name", help="name of the car")
    fuel.add_argument("--date", required=True, type=_iso_date, help="date of the entry (YYYY-MM-DD)")
    fuel.add_argument(
        "--amount", required=True, type=float, help="litres for petrol and diesel, kWh for el"
    )
    fuel.add_argument("--kr", required=True, type=float, help="what the entry cost in kroner")

    consumption = subparsers.add_parser("consumption", help="show real consumption")
    consumption.add_argument("name", help="name of the car")

    set_dep = subparsers.add_parser("set-depreciation", help="set the yearly depreciation rate")
    set_dep.add_argument("name", help="name of the car")
    set_dep.add_argument(
        "--rate", required=True, type=_amount, help="percent of the remaining value lost per year"
    )

    dep = subparsers.add_parser("depreciation", help="show value and depreciation per month")
    dep.add_argument("name", help="name of the car")
    dep.add_argument("--months", required=True, type=int, help="ownership period in whole months")

    total = subparsers.add_parser("total", help="show total cost per month and per km")
    total.add_argument("name", help="name of the car")
    total.add_argument("--months", required=True, type=int, help="ownership period in whole months")

    compare = subparsers.add_parser("compare", help="compare two cars and show the break-even")
    compare.add_argument("name_a", metavar="NAME_A", help="name of the first car")
    compare.add_argument("name_b", metavar="NAME_B", help="name of the second car")
    compare.add_argument("--months", required=True, type=int, help="ownership period in whole months")

    fcast = subparsers.add_parser("forecast", help="forecast the cost of a whole year")
    fcast.add_argument("name", help="name of the car")
    fcast.add_argument("--year", required=True, type=int, help="calendar year to forecast")
    fcast.add_argument("--months", required=True, type=int, help="ownership period in whole months")

    export = subparsers.add_parser("export", help="export a cost report as Markdown")
    export.add_argument("name", help="name of the car")
    export.add_argument(
        "name_b", nargs="?", metavar="NAME_B", help="name of a second car to compare with"
    )
    export.add_argument("--months", required=True, type=int, help="ownership period in whole months")
    export.add_argument("--output", required=True, metavar="PATH", help="Markdown file to write")

    return parser


def _format_consumption(car: Car) -> str:
    return f"{car.expected_consumption} {UNITS[car.fuel_type]}"


def _load(path: str) -> list[Car]:
    try:
        return load_cars(path)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    except OSError as exc:
        raise CliError(f"Could not open file '{path}': [Errno {exc.errno}] {exc.strerror}.") from exc


def _add_car(args: argparse.Namespace) -> None:
    if args.price < 0:
        raise CliError("Price must be a positive integer.")
    if args.consumption < 0:
        raise CliError("Consumption must be a positive number.")
    cars = _load(args.file)
    if any(car.name == args.name for car in cars):
        raise CliError(f"A car named '{args.name}' already exists.")
    car = Car(
        name=args.name,
        purchase_price=args.price,
        fuel_type=args.fuel,
        expected_consumption=args.consumption,
    )
    try:
        save_cars(args.file, cars + [car])
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    except OSError as exc:
        raise CliError(
            f"Could not open file '{args.file}': [Errno {exc.errno}] {exc.strerror}."
        ) from exc
    print(f"Added {args.name}.")


def _list(args: argparse.Namespace) -> None:
    cars = _load(args.file)
    if not cars:
        print(f"No cars in {args.file}.")
        return
    for car in cars:
        print(f"{car.name}: {car.fuel_type}, {car.purchase_price} kr, {_format_consumption(car)}")


def _show(args: argparse.Namespace) -> None:
    cars = _load(args.file)
    for car in cars:
        if car.name == args.name:
            print(f"Name: {car.name}")
            print(f"Fuel type: {car.fuel_type}")
            print(f"Purchase price: {car.purchase_price} kr")
            print(f"Expected consumption: {_format_consumption(car)}")
            return
    raise CliError(f"No car named '{args.name}' found.")


def _add_reading(args: argparse.Namespace) -> None:
    try:
        add_reading(args.file, args.name, args.date, args.km)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    except OSError as exc:
        raise CliError(
            f"Could not open file '{args.file}': [Errno {exc.errno}] {exc.strerror}."
        ) from exc
    print(f"Added reading for {args.name}: {args.km} km on {args.date.isoformat()}.")


def _km_per_month(args: argparse.Namespace) -> None:
    cars = _load(args.file)
    if not any(car.name == args.name for car in cars):
        raise CliError(f"No car named '{args.name}' found.")
    try:
        readings = load_readings(args.file)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    months = km_per_month(readings, args.name)
    if not months:
        print(f"Need at least two readings for {args.name}.")
        return
    for month, km in months.items():
        print(f"{month}: {km} km")


def _set_cost(args: argparse.Namespace) -> None:
    try:
        set_fixed_cost(args.file, args.name, args.kind, args.kr, args.per)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    except OSError as exc:
        raise CliError(
            f"Could not open file '{args.file}': [Errno {exc.errno}] {exc.strerror}."
        ) from exc
    print(f"Set {args.kind} for {args.name}: {args.kr} kr per {args.per}.")


def _fixed_costs(args: argparse.Namespace) -> None:
    cars = _load(args.file)
    if not any(car.name == args.name for car in cars):
        raise CliError(f"No car named '{args.name}' found.")
    try:
        costs = load_fixed_costs(args.file)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    monthly = monthly_fixed_costs(costs, args.name)
    total = monthly.pop("total")
    for kind, amount in monthly.items():
        print(f"{kind}: {amount} kr/month")
    print(f"Total: {total} kr/month")


def _find_car(args: argparse.Namespace) -> Car:
    for car in _load(args.file):
        if car.name == args.name:
            return car
    raise CliError(f"No car named '{args.name}' found.")


def _add_fuel(args: argparse.Namespace) -> None:
    car = _find_car(args)
    try:
        add_fuel(args.file, args.name, args.date, args.amount, args.kr)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    except OSError as exc:
        raise CliError(
            f"Could not open file '{args.file}': [Errno {exc.errno}] {exc.strerror}."
        ) from exc
    print(
        f"Added fuel for {args.name}: {args.amount} {AMOUNT_UNITS[car.fuel_type]} "
        f"for {args.kr} kr on {args.date.isoformat()}."
    )


def _consumption(args: argparse.Namespace) -> None:
    car = _find_car(args)
    try:
        readings = load_readings(args.file)
        entries = load_fuel(args.file)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    value = real_consumption(car, readings, entries)
    if value is None:
        print(f"Not enough data for {car.name}: need two readings and fuel bought between them.")
        return
    unit = UNITS[car.fuel_type]
    print(f"Real consumption: {value} {unit} (expected {car.expected_consumption} {unit})")


def _set_depreciation(args: argparse.Namespace) -> None:
    try:
        set_depreciation(args.file, args.name, args.rate)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    except OSError as exc:
        raise CliError(
            f"Could not open file '{args.file}': [Errno {exc.errno}] {exc.strerror}."
        ) from exc
    print(f"Set depreciation for {args.name}: {args.rate:g} % per year.")


def _depreciation(args: argparse.Namespace) -> None:
    car = _find_car(args)
    try:
        rates = load_depreciation(args.file)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    if car.name not in rates:
        raise CliError(f"No depreciation rate set for '{car.name}'.")
    rate = rates[car.name]
    try:
        value = value_after(car.purchase_price, rate, args.months)
        monthly = monthly_depreciation(car.purchase_price, rate, args.months)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    print(f"Value after {args.months} months: {value:.2f} kr")
    print(f"Depreciation: {monthly:.2f} kr/month")


def _total(args: argparse.Namespace) -> None:
    car = _find_car(args)
    try:
        rates = load_depreciation(args.file)
        readings = load_readings(args.file)
        entries = load_fuel(args.file)
        costs = load_fixed_costs(args.file)
        result = total_cost(car, rates.get(car.name), args.months, readings, entries, costs)
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    print(f"Depreciation: {result['depreciation']:.2f} kr/month")
    print(f"Energy: {result['energy']:.2f} kr/month")
    print(f"Fixed costs: {result['fixed']:.2f} kr/month")
    print(f"Total: {result['total']:.2f} kr/month")
    print(f"Driving: {result['km_per_month']:.0f} km/month")
    print(f"Per km: {result['per_km']:.2f} kr/km")


def _total_costs(path: str, names: list[str], months: int) -> list[dict[str, float]]:
    """Return a ``total_cost`` result per named car; with two names they must differ."""
    cars = {car.name: car for car in _load(path)}
    for name in names:
        if name not in cars:
            raise CliError(f"No car named '{name}' found.")
    if len(names) == 2 and names[0] == names[1]:
        raise CliError("Pick two different cars.")
    try:
        rates = load_depreciation(path)
        readings = load_readings(path)
        entries = load_fuel(path)
        costs = load_fixed_costs(path)
        return [
            total_cost(cars[name], rates.get(name), months, readings, entries, costs)
            for name in names
        ]
    except ValueError as exc:
        raise CliError(str(exc)) from exc


def _compare(args: argparse.Namespace) -> None:
    a, b = _total_costs(args.file, [args.name_a, args.name_b], args.months)
    print(f"{'':<14}{args.name_a:>12}{args.name_b:>12}")
    for label, key in (
        ("Depreciation", "depreciation"),
        ("Energy", "energy"),
        ("Fixed costs", "fixed"),
        ("Total", "total"),
        ("Per km", "per_km"),
    ):
        print(f"{label:<14}{a[key]:>12.2f}{b[key]:>12.2f}")
    print(break_even_line(args.name_a, args.name_b, a, b))


def _export(args: argparse.Namespace) -> None:
    if Path(args.output).resolve() == Path(args.file).resolve():
        raise CliError(f"Refusing to overwrite the data file '{args.output}'.")
    names = [args.name] if args.name_b is None else [args.name, args.name_b]
    results = _total_costs(args.file, names, args.months)
    if len(results) == 1:
        text = car_report(args.name, args.months, results[0])
    else:
        text = comparison_report(args.name, args.name_b, args.months, *results)
    try:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError as exc:
        raise CliError(f"Could not write '{args.output}': {exc.strerror or exc}.") from exc
    print(f"Wrote {args.output}.")


def _forecast(args: argparse.Namespace) -> None:
    car = _find_car(args)
    try:
        rates = load_depreciation(args.file)
        readings = load_readings(args.file)
        entries = load_fuel(args.file)
        costs = load_fixed_costs(args.file)
        result = forecast(
            car, rates.get(car.name), args.months, args.year, readings, entries, costs
        )
    except ValueError as exc:
        raise CliError(str(exc)) from exc
    days_in_year = (datetime.date(args.year + 1, 1, 1) - datetime.date(args.year, 1, 1)).days
    print(
        f"Forecast for {args.year} ({result['days_so_far']} of {days_in_year} days "
        "in the driving log)"
    )
    print(f"Driving: {result['km']:.0f} km ({result['km_so_far']:.0f} km so far)")
    print(f"Depreciation: {result['depreciation']:.2f} kr")
    print(f"Energy: {result['energy']:.2f} kr")
    print(f"Fixed costs: {result['fixed']:.2f} kr")
    print(f"Total: {result['total']:.2f} kr")
    print(f"Per km: {result['per_km']:.2f} kr/km")


COMMANDS = {
    "add-car": _add_car,
    "list": _list,
    "show": _show,
    "add-reading": _add_reading,
    "km-per-month": _km_per_month,
    "set-cost": _set_cost,
    "fixed-costs": _fixed_costs,
    "add-fuel": _add_fuel,
    "consumption": _consumption,
    "set-depreciation": _set_depreciation,
    "depreciation": _depreciation,
    "total": _total,
    "compare": _compare,
    "forecast": _forecast,
    "export": _export,
}


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        COMMANDS[args.command](args)
    except CliError as exc:
        print(f"carcost: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
