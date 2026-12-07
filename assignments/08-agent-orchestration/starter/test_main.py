from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={"title": "Pancakes", "ingredients": ["flour", "milk"], "tags": ["breakfast"]},
    )
    assert r.status_code == 200
    rid = r.json()["id"]
    r2 = client.get(f"/recipes/{rid}")
    assert r2.status_code == 200
    assert r2.json()["title"] == "Pancakes"
    assert r2.json()["tags"] == ["breakfast"]


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404


def _mk(title, ingredients):
    return client.post("/recipes", json={"title": title, "ingredients": ingredients}).json()["id"]


def test_shopping_list_merges_two_recipes():
    a = _mk("A", ["flour", "milk"])
    b = _mk("B", ["eggs", "sugar"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json() == {"ids": [a, b], "ingredients": ["flour", "milk", "eggs", "sugar"]}


def test_shopping_list_dedupes_case_and_whitespace_keeps_first_spelling():
    a = _mk("A", ["Flour", "milk"])
    b = _mk("B", ["  flour ", "MILK", "Eggs"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.json()["ingredients"] == ["Flour", "milk", "Eggs"]


def test_shopping_list_order_follows_ids_order():
    a = _mk("A", ["x1"])
    b = _mk("B", ["y1"])
    r = client.get(f"/shopping-list?ids={b},{a}")
    assert r.json()["ingredients"] == ["y1", "x1"]


def test_shopping_list_single_id():
    a = _mk("A", ["salt", "pepper"])
    r = client.get(f"/shopping-list?ids={a}")
    assert r.status_code == 200
    assert r.json() == {"ids": [a], "ingredients": ["salt", "pepper"]}


def test_shopping_list_missing_id_404_names_id():
    a = _mk("A", ["salt"])
    r = client.get(f"/shopping-list?ids={a},99998,99999")
    assert r.status_code == 404
    assert "99998" in r.json()["detail"] and "99999" in r.json()["detail"]


def test_shopping_list_malformed_ids_422():
    for bad in ["abc", "1,x", "1,,2", "1.5"]:
        r = client.get(f"/shopping-list?ids={bad}")
        assert r.status_code == 422, bad


def test_shopping_list_empty_ids_422():
    assert client.get("/shopping-list?ids=").status_code == 422
    assert client.get("/shopping-list").status_code == 422


def test_shopping_list_too_many_ids_422():
    ids = ",".join(["1"] * 51)
    assert client.get(f"/shopping-list?ids={ids}").status_code == 422
