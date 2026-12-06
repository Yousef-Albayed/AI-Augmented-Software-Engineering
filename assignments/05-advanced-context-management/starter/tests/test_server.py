import httpx
import pytest

import server

SAMPLE_COUNTRIES = [
    {
        "name": {"common": "Germany", "official": "Federal Republic of Germany"},
        "cca3": "DEU",
        "capital": ["Berlin"],
        "region": "Europe",
        "subregion": "Western Europe",
        "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
        "languages": {"deu": "German"},
        "borders": ["AUT", "BEL", "CZE", "DNK", "FRA", "LUX", "NLD", "POL", "CHE"],
    },
    {
        "name": {"common": "United States", "official": "United States of America"},
        "cca3": "USA",
        "capital": ["Washington, D.C."],
        "region": "Americas",
        "subregion": "North America",
        "currencies": {"USD": {"name": "United States dollar", "symbol": "$"}},
        "languages": {"eng": "English"},
        "borders": ["CAN", "MEX"],
    },
    {
        "name": {"common": "United States Virgin Islands", "official": "Virgin Islands of the United States"},
        "cca3": "VIR",
        "capital": ["Charlotte Amalie"],
        "region": "Americas",
        "subregion": "Caribbean",
        "currencies": {"USD": {"name": "United States dollar", "symbol": "$"}},
        "languages": {"eng": "English"},
        "borders": [],
    },
    {
        "name": {"common": "Antarctica", "official": "Antarctica"},
        "cca3": "ATA",
        "capital": [],
        "region": "Antarctic",
        "subregion": "",
        "currencies": {},
        "languages": {},
        "borders": [],
    },
]


@pytest.fixture(autouse=True)
def reset_cache(monkeypatch):
    monkeypatch.setattr(server, "_countries", None)


def _mock_success(monkeypatch):
    monkeypatch.setattr(server, "load_countries", lambda: SAMPLE_COUNTRIES)


def test_search_countries_success(monkeypatch):
    _mock_success(monkeypatch)
    res = server.search_countries("united", limit=1)
    assert len(res) == 1
    assert res[0] == {
        "name": "United States",
        "capital": "Washington, D.C.",
        "region": "Americas",
        "subregion": "North America",
    }


def test_search_countries_no_matches(monkeypatch):
    _mock_success(monkeypatch)
    assert server.search_countries("Atlantis") == []


@pytest.mark.parametrize("bad_query", ["", "   ", "???", "a" * 101])
def test_search_countries_invalid_query(bad_query):
    res = server.search_countries(bad_query)
    assert len(res) == 1
    assert "error" in res[0]


@pytest.mark.parametrize("bad_limit", [0, -5, 51, True])
def test_search_countries_invalid_limit(bad_limit):
    res = server.search_countries("Germany", limit=bad_limit)
    assert len(res) == 1
    assert "error" in res[0]


def test_get_country_details_exact_and_flag_url(monkeypatch):
    _mock_success(monkeypatch)
    res = server.get_country_details("germany")
    assert res["name"] == "Germany"
    assert res["currencies"] == {"EUR": {"name": "Euro", "symbol": "€"}}
    assert res["languages"] == {"deu": "German"}
    assert "FRA" in res["borders"]
    assert res["flag_url"] == "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"


def test_get_country_details_prefers_exact_match(monkeypatch):
    _mock_success(monkeypatch)
    res = server.get_country_details("United States")
    assert res["name"] == "United States"
    assert res["cca3"] == "USA"


def test_get_country_details_by_cca3(monkeypatch):
    _mock_success(monkeypatch)
    res = server.get_country_details("deu")
    assert res["name"] == "Germany"


def test_get_country_details_empty_fields(monkeypatch):
    _mock_success(monkeypatch)
    res = server.get_country_details("Antarctica")
    assert res["name"] == "Antarctica"
    assert res["capital"] is None
    assert res["subregion"] is None
    assert res["currencies"] == {}
    assert res["languages"] == {}
    assert res["borders"] == []
    assert res["flag_url"] == "https://raw.githubusercontent.com/mledoze/countries/master/data/ata.svg"


def test_get_country_details_not_found(monkeypatch):
    _mock_success(monkeypatch)
    res = server.get_country_details("Atlantis")
    assert "error" in res
    assert "Atlantis" in res["error"]


@pytest.mark.parametrize("bad_name", ["", "   ", "---", "x" * 101])
def test_get_country_details_invalid_name(bad_name):
    res = server.get_country_details(bad_name)
    assert "error" in res


def test_handles_timeout(monkeypatch):
    def raise_timeout(*args, **kwargs):
        raise httpx.ReadTimeout("read timed out")

    monkeypatch.setattr(httpx, "get", raise_timeout)
    s_res = server.search_countries("Germany")
    assert "timed out" in s_res[0]["error"]

    d_res = server.get_country_details("Germany")
    assert "timed out" in d_res["error"]


def test_handles_http_status_error(monkeypatch):
    def raise_http(*args, **kwargs):
        req = httpx.Request("GET", server.DATA_URL)
        resp = httpx.Response(503, request=req)
        raise httpx.HTTPStatusError("service unavailable", request=req, response=resp)

    monkeypatch.setattr(httpx, "get", raise_http)
    s_res = server.search_countries("Germany")
    assert "HTTP 503" in s_res[0]["error"]

    d_res = server.get_country_details("Germany")
    assert "HTTP 503" in d_res["error"]


def test_handles_invalid_json_payload(monkeypatch):
    class BadResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"not": "a list"}

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: BadResponse())
    d_res = server.get_country_details("Germany")
    assert "invalid dataset format" in d_res["error"]
