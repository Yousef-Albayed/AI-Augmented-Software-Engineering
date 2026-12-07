import uuid

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "ingredients": ["flour", "milk"],
            "tags": ["breakfast"],
        },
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


def _titles(resp):
    assert resp.status_code == 200
    return [rec["title"] for rec in resp.json()]


def test_tag_filter_match_and_no_match():
    # Unique tags per run: recipes.db is shared and persists between test runs.
    run = uuid.uuid4().hex[:8]
    client.post(
        "/recipes", json={"title": "TF Omelette", "tags": [f"tfbreakfast{run}"]}
    )
    client.post("/recipes", json={"title": "TF Steak", "tags": [f"tfdinner{run}"]})
    assert _titles(client.get(f"/recipes?tag=tfbreakfast{run}")) == ["TF Omelette"]
    assert _titles(client.get(f"/recipes?tag=tf-nonexistent{run}")) == []


def test_tag_filter_case_insensitive_and_trimmed():
    run = uuid.uuid4().hex[:8]
    client.post("/recipes", json={"title": "TF Case", "tags": [f"TfBrunch{run}"]})
    assert _titles(client.get(f"/recipes?tag=TFBRUNCH{run.upper()}")) == ["TF Case"]
    assert _titles(client.get(f"/recipes?tag=tfbrunch{run}")) == ["TF Case"]
    assert _titles(client.get(f"/recipes?tag=%20tfbrunch{run}%20")) == ["TF Case"]


def test_tag_filter_recipe_with_several_tags():
    client.post("/recipes", json={"title": "TF Multi", "tags": ["tfa", "tfb", "tfc"]})
    for t in ("tfa", "tfb", "tfc"):
        assert "TF Multi" in _titles(client.get(f"/recipes?tag={t}"))


def test_tag_filter_no_param_unchanged():
    client.post("/recipes", json={"title": "TF Plain", "tags": ["tfx"]})
    r = client.get("/recipes")
    assert r.status_code == 200
    ids = [rec["id"] for rec in r.json()]
    assert ids == sorted(ids)
    assert "TF Plain" in [rec["title"] for rec in r.json()]
    # blank tag behaves like no filter
    assert client.get("/recipes?tag=").json() == r.json()


def test_tag_filter_substring_does_not_match():
    client.post("/recipes", json={"title": "TF Sub", "tags": ["tfbreakfasty"]})
    assert "TF Sub" not in _titles(client.get("/recipes?tag=tfbreakfast"))
    assert "TF Sub" not in _titles(client.get("/recipes?tag=breakfasty"))
    assert "TF Sub" in _titles(client.get("/recipes?tag=tfbreakfasty"))


def _mk(title, ingredients):
    return client.post(
        "/recipes", json={"title": title, "ingredients": ingredients}
    ).json()["id"]


def test_shopping_list_merges_two_recipes():
    a = _mk("A", ["flour", "milk"])
    b = _mk("B", ["eggs", "sugar"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json() == {
        "ids": [a, b],
        "ingredients": ["flour", "milk", "eggs", "sugar"],
    }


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


def _scaled(ingredients, factor):
    rid = _mk("Scale", ingredients)
    r = client.get(f"/recipes/{rid}/scaled?factor={factor}")
    assert r.status_code == 200
    return r.json()["ingredients"]


def test_scaled_response_shape():
    rid = client.post(
        "/recipes", json={"title": "Sc", "ingredients": ["200 g flour"], "tags": ["t"]}
    ).json()["id"]
    r = client.get(f"/recipes/{rid}/scaled?factor=2")
    assert r.json() == {
        "id": rid,
        "title": "Sc",
        "tags": ["t"],
        "factor": 2.0,
        "ingredients": ["400 g flour"],
    }


def test_scaled_integers_decimals_and_attached_units():
    assert _scaled(["200 g flour", "2 eggs", "1.5 l milk", "100g butter"], 2) == [
        "400 g flour",
        "4 eggs",
        "3 l milk",
        "200g butter",
    ]


def test_scaled_fractions_and_mixed_numbers():
    assert _scaled(["1/2 cup sugar", "1 1/2 cups water"], 3) == [
        "1.5 cup sugar",
        "4.5 cups water",
    ]


def test_scaled_hyphenated_mixed_numbers():
    assert _scaled(["1-1/2 cups flour", "2-3/4 cup milk"], 2) == [
        "3 cups flour",
        "5.5 cup milk",
    ]


def test_scaled_unicode_fractions():
    assert _scaled(
        ["1\u00bd cups", "\u00bd cup sugar", "\u2153 tsp", "2\u00be kg"], 2
    ) == [
        "3 cups",
        "1 cup sugar",
        "0.667 tsp",
        "5.5 kg",
    ]


def test_scaled_ranges_are_normalised_to_hyphen():
    assert _scaled(["2-3 cloves garlic", "1 to 2 tbsp oil", "4\u20136 plums"], 2) == [
        "4-6 cloves garlic",
        "2-4 tbsp oil",
        "8-12 plums",
    ]
    assert _scaled(["1/2-3/4 cup"], 2) == ["1-1.5 cup"]


def test_scaled_descending_range_unchanged():
    assert _scaled(["4-2 eggs"], 2) == ["4-2 eggs"]


def test_scaled_ambiguous_quantities_unchanged():
    assert _scaled(["1 2 eggs", "2 to 3to", "2-3to"], 2) == [
        "1 2 eggs",
        "2 to 3to",
        "2-3to",
    ]
    assert _scaled(["1 to taste"], 2) == ["2 to taste"]


def test_scaled_chained_or_spaced_separators_unchanged():
    chained = ["2-3-4 x", "2-\u00bd cup", "1 to 2 to 3", "5 - 3/4 cup"]
    assert _scaled(chained, 2) == chained
    assert _scaled(["1 1/2 - 2 cups"], 2) == ["3-4 cups"]  # a real range


def test_scaled_non_ascii_digits_unchanged():
    assert _scaled(["\u0663 eggs"], 2) == ["\u0663 eggs"]


def test_scaled_overflowing_number_unchanged():
    huge = "9" * 400 + " grains"
    assert _scaled([huge], 2) == [huge]


def test_scaled_no_quantity_left_unchanged():
    assert _scaled(["salt to taste", "fresh basil", "", "1/0 cup odd"], 2) == [
        "salt to taste",
        "fresh basil",
        "",
        "1/0 cup odd",
    ]


def test_scaled_rounding_and_formatting():
    assert _scaled(["1/8 tsp", "1/3 cup", "3 eggs", "1 cup rice"], 1) == [
        "0.125 tsp",
        "0.333 cup",
        "3 eggs",
        "1 cup rice",
    ]
    assert _scaled(["3 eggs", "1 cup rice"], 0.5) == ["1.5 eggs", "0.5 cup rice"]
    assert _scaled(["1 pinch"], 0.01) == ["0.01 pinch"]


def test_scaled_does_not_modify_stored_recipe():
    rid = _mk("Immutable", ["2 eggs"])
    client.get(f"/recipes/{rid}/scaled?factor=10")
    assert client.get(f"/recipes/{rid}").json()["ingredients"] == ["2 eggs"]


def test_scaled_unknown_recipe_404():
    assert client.get("/recipes/99999/scaled?factor=2").status_code == 404
    assert client.get("/recipes/99999/scaled?factor=0").status_code == 404


def test_scaled_factor_boundaries_accepted():
    assert _scaled(["2 eggs"], 1000) == ["2000 eggs"]
    assert _scaled(["200 eggs"], 0.01) == ["2 eggs"]


def test_scaled_invalid_factor_422():
    rid = _mk("Bad factor", ["2 eggs"])
    bad_factors = [
        "0",
        "-1",
        "nan",
        "inf",
        "-inf",
        "abc",
        "",
        "1000.01",
        "0.009",
        "1e308",
    ]
    for bad in bad_factors:
        r = client.get(f"/recipes/{rid}/scaled?factor={bad}")
        assert r.status_code == 422, bad
    assert client.get(f"/recipes/{rid}/scaled").status_code == 422
