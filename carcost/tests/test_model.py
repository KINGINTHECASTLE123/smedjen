import json

import pytest

from carcost.model import Car, load_cars, save_cars

AYGO = Car(name="Toyota Aygo", purchase_price=120000, fuel_type="petrol", expected_consumption=20.0)
MODEL_Y = Car(name="Tesla Model Y", purchase_price=350000, fuel_type="el", expected_consumption=16.5)


def car_dict(**overrides):
    data = {
        "name": "Toyota Aygo",
        "purchase_price": 120000,
        "fuel_type": "petrol",
        "expected_consumption": 20.0,
    }
    data.update(overrides)
    return data


def write_json(path, document):
    path.write_text(json.dumps(document), encoding="utf-8")


# AC1
def test_save_cars_preserves_existing_keys(tmp_path):
    path = tmp_path / "cars.json"
    write_json(path, {"trips": [{"km": 42}], "settings": {"currency": "kr"}, "cars": []})

    save_cars(path, [AYGO, MODEL_Y])

    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["trips"] == [{"km": 42}]
    assert document["settings"] == {"currency": "kr"}
    assert document["cars"] == [
        {"name": "Toyota Aygo", "purchase_price": 120000, "fuel_type": "petrol", "expected_consumption": 20.0},
        {"name": "Tesla Model Y", "purchase_price": 350000, "fuel_type": "el", "expected_consumption": 16.5},
    ]


def test_save_then_load_round_trip(tmp_path):
    path = tmp_path / "cars.json"
    save_cars(path, [AYGO, MODEL_Y])
    assert load_cars(path) == [AYGO, MODEL_Y]


def test_save_cars_does_not_create_missing_directories(tmp_path):
    path = tmp_path / "missing" / "cars.json"
    with pytest.raises(OSError):
        save_cars(path, [AYGO])
    assert not path.parent.exists()


def test_save_cars_rejects_invalid_car(tmp_path):
    path = tmp_path / "cars.json"
    with pytest.raises(ValueError, match="fuel_type"):
        save_cars(path, [Car("Moped", 1000, "hydrogen", 1.0)])
    assert not path.exists()


# AC2
def test_load_cars_returns_correct_data(tmp_path):
    path = tmp_path / "cars.json"
    write_json(path, {"cars": [
        car_dict(),
        car_dict(name="Tesla Model Y", purchase_price=350000, fuel_type="el", expected_consumption=16.5),
    ]})

    cars = load_cars(path)

    assert cars == [AYGO, MODEL_Y]
    assert all(isinstance(car, Car) for car in cars)


# AC3
@pytest.mark.parametrize(
    "content, message",
    [
        ("{not json", "invalid JSON"),
        (json.dumps([]), "top level"),
        (json.dumps({"other": 1}), "missing field cars"),
        (json.dumps({"cars": {}}), "cars must be a list"),
        (json.dumps({"cars": ["Aygo"]}), "JSON object"),
        (json.dumps({"cars": [{"name": "Aygo"}]}), "missing field"),
        (json.dumps({"cars": [car_dict(name="")]}), "name"),
        (json.dumps({"cars": [car_dict(purchase_price="cheap")]}), "purchase_price"),
        (json.dumps({"cars": [car_dict(purchase_price=99.5)]}), "purchase_price"),
        (json.dumps({"cars": [car_dict(expected_consumption="a lot")]}), "expected_consumption"),
    ],
)
def test_load_cars_raises_error_on_invalid_data(tmp_path, content, message):
    path = tmp_path / "cars.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_cars(path)


def test_load_cars_names_missing_field(tmp_path):
    path = tmp_path / "cars.json"
    data = car_dict()
    del data["fuel_type"]
    write_json(path, {"cars": [data]})
    with pytest.raises(ValueError, match="missing field.*fuel_type"):
        load_cars(path)


# AC4
def test_load_cars_returns_empty_list_on_missing_file(tmp_path):
    assert load_cars(tmp_path / "does_not_exist.json") == []


# AC5
def test_load_cars_raises_error_on_duplicate_car_names(tmp_path):
    path = tmp_path / "cars.json"
    write_json(path, {"cars": [car_dict(), car_dict(purchase_price=1)]})
    with pytest.raises(ValueError, match="duplicate car name 'Toyota Aygo'"):
        load_cars(path)


# AC6
def test_load_cars_raises_error_on_negative_purchase_price(tmp_path):
    path = tmp_path / "cars.json"
    write_json(path, {"cars": [car_dict(purchase_price=-1)]})
    with pytest.raises(ValueError, match="purchase_price must not be negative"):
        load_cars(path)


# AC7
def test_load_cars_raises_error_on_negative_expected_consumption(tmp_path):
    path = tmp_path / "cars.json"
    write_json(path, {"cars": [car_dict(expected_consumption=-0.5)]})
    with pytest.raises(ValueError, match="expected_consumption must not be negative"):
        load_cars(path)


# AC8
def test_load_cars_raises_error_on_unknown_fuel_type(tmp_path):
    path = tmp_path / "cars.json"
    write_json(path, {"cars": [car_dict(fuel_type="hydrogen")]})
    with pytest.raises(ValueError, match="unknown fuel_type 'hydrogen'"):
        load_cars(path)
