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


def _titles(resp):
    assert resp.status_code == 200
    return [rec["title"] for rec in resp.json()]


def test_tag_filter_match_and_no_match():
    client.post("/recipes", json={"title": "TF Omelette", "tags": ["tfbreakfast"]})
    client.post("/recipes", json={"title": "TF Steak", "tags": ["tfdinner"]})
    assert _titles(client.get("/recipes?tag=tfbreakfast")) == ["TF Omelette"]
    assert _titles(client.get("/recipes?tag=tf-nonexistent")) == []


def test_tag_filter_case_insensitive_and_trimmed():
    client.post("/recipes", json={"title": "TF Case", "tags": ["TfBrunch"]})
    assert _titles(client.get("/recipes?tag=TFBRUNCH")) == ["TF Case"]
    assert _titles(client.get("/recipes?tag=tfbrunch")) == ["TF Case"]
    assert _titles(client.get("/recipes?tag=%20tfbrunch%20")) == ["TF Case"]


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
