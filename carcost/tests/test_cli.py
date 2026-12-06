import json

import pytest

from carcost.cli import main
from carcost.model import Car, load_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
MODEL_Y = Car(name="Tesla Model Y", purchase_price=350000, fuel_type="el", expected_consumption=16.5)

AYGO_ARGS = ["add-car", "--name", "Toyota Aygo", "--price", "120000", "--fuel", "petrol", "--consumption", "20.0"]
MODEL_Y_ARGS = ["add-car", "--name", "Tesla Model Y", "--price", "350000", "--fuel", "el", "--consumption", "16.5"]


def run(path, *args):
    return main(["--file", str(path), *args])


def add_both(path):
    assert run(path, *AYGO_ARGS) == 0
    assert run(path, *MODEL_Y_ARGS) == 0


# AC1
def test_add_car_saves_to_json(tmp_path, capsys):
    path = tmp_path / "cars.json"
    code = run(path, "add-car", "--name", "MyCar", "--price", "200000", "--fuel", "petrol", "--consumption", "10")
    assert code == 0
    assert capsys.readouterr().out == "Added MyCar.\n"
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["cars"] == [
        {"name": "MyCar", "purchase_price": 200000, "fuel_type": "petrol", "expected_consumption": 10.0}
    ]


# AC2
def test_list_shows_all_cars(tmp_path, capsys):
    path = tmp_path / "cars.json"
    add_both(path)
    capsys.readouterr()

    assert run(path, "list") == 0
    assert capsys.readouterr().out == (
        "Toyota Aygo: petrol, 120000 kr, 20.0 km/l\n"
        "Tesla Model Y: el, 350000 kr, 16.5 kWh/100km\n"
    )


# AC3
def test_show_displays_car_details(tmp_path, capsys):
    path = tmp_path / "cars.json"
    assert run(path, "add-car", "--name", "MyCar", "--price", "200000", "--fuel", "petrol", "--consumption", "10") == 0
    capsys.readouterr()

    assert run(path, "show", "MyCar") == 0
    assert capsys.readouterr().out == (
        "Name: MyCar\n"
        "Fuel type: petrol\n"
        "Purchase price: 200000 kr\n"
        "Expected consumption: 10.0 km/l\n"
    )


# AC4
def test_add_car_saves_Aygo(tmp_path, capsys):
    path = tmp_path / "cars.json"
    assert run(path, *AYGO_ARGS) == 0
    assert capsys.readouterr().out == "Added Toyota Aygo.\n"
    assert load_cars(path) == [AYGO]


# AC5
def test_add_car_saves_Model_Y(tmp_path, capsys):
    path = tmp_path / "cars.json"
    assert run(path, *MODEL_Y_ARGS) == 0
    assert capsys.readouterr().out == "Added Tesla Model Y.\n"
    assert load_cars(path) == [MODEL_Y]


# AC6
def test_list_with_no_file(tmp_path, capsys):
    path = tmp_path / "cars.json"
    assert run(path, "list") == 0
    assert capsys.readouterr().out == f"No cars in {path}.\n"
    assert not path.exists()


# AC7
def test_show_Model_Y_with_kWh_100km(tmp_path, capsys):
    path = tmp_path / "cars.json"
    add_both(path)
    capsys.readouterr()

    assert run(path, "show", "Tesla Model Y") == 0
    assert capsys.readouterr().out == (
        "Name: Tesla Model Y\n"
        "Fuel type: el\n"
        "Purchase price: 350000 kr\n"
        "Expected consumption: 16.5 kWh/100km\n"
    )


# AC8
def test_show_unknown_name_exits_1(tmp_path, capsys):
    path = tmp_path / "cars.json"
    add_both(path)
    capsys.readouterr()

    assert run(path, "show", "UnknownCar") == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "carcost: error: No car named 'UnknownCar' found.\n"


# AC9
def test_add_car_duplicate_name_exits_1(tmp_path, capsys):
    path = tmp_path / "cars.json"
    args = ["add-car", "--name", "DuplicateCar", "--price", "100000", "--fuel", "petrol", "--consumption", "15"]
    assert run(path, *args) == 0
    before = path.read_bytes()
    capsys.readouterr()

    assert run(path, *args) == 1
    assert capsys.readouterr().err == "carcost: error: A car named 'DuplicateCar' already exists.\n"
    assert path.read_bytes() == before


# AC10
def test_add_car_negative_price_exits_1(tmp_path, capsys):
    path = tmp_path / "cars.json"
    assert run(path, *AYGO_ARGS) == 0
    before = path.read_bytes()
    capsys.readouterr()

    code = run(path, "add-car", "--name", "NegativePriceCar", "--price", "-50000", "--fuel", "diesel", "--consumption", "12")
    assert code == 1
    assert capsys.readouterr().err == "carcost: error: Price must be a positive integer.\n"
    assert path.read_bytes() == before


# AC11
def test_add_car_invalid_fuel_exits_2(tmp_path, capsys):
    path = tmp_path / "cars.json"
    with pytest.raises(SystemExit) as exc:
        run(path, "add-car", "--name", "InvalidFuelCar", "--price", "100000", "--fuel", "gasoline", "--consumption", "15")
    assert exc.value.code == 2
    assert "invalid choice: 'gasoline'" in capsys.readouterr().err
    assert not path.exists()


# AC12
def test_add_car_missing_directory_exits_1(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code = main(
        ["--file", "missing_dir/carcost.json", "add-car", "--name", "TestCar",
         "--price", "100000", "--fuel", "petrol", "--consumption", "15"]
    )
    assert code == 1
    assert capsys.readouterr().err == (
        "carcost: error: Could not open file 'missing_dir/carcost.json': "
        "[Errno 2] No such file or directory.\n"
    )
    assert not (tmp_path / "missing_dir").exists()


# AC13
def test_list_default_file(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(AYGO_ARGS) == 0
    assert (tmp_path / "carcost.json").exists()
    capsys.readouterr()

    assert main(["list"]) == 0
    assert capsys.readouterr().out == "Toyota Aygo: petrol, 120000 kr, 20.0 km/l\n"
