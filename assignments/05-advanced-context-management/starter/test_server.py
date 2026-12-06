"""Offline tests: the dataset is replaced with a small fixture, so no network is needed."""

import httpx
import pytest

import server

FIXTURE = [
    {
        "name": {"common": "Germany", "official": "Federal Republic of Germany"},
        "cca3": "DEU",
        "capital": ["Berlin"],
        "region": "Europe",
        "subregion": "Western Europe",
        "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
        "languages": {"deu": "German"},
        "borders": ["AUT", "BEL"],
    },
    {
        "name": {"common": "Niger", "official": "Republic of Niger"},
        "cca3": "NER",
        "capital": ["Niamey"],
        "region": "Africa",
    },
    {
        "name": {"common": "Nigeria", "official": "Federal Republic of Nigeria"},
        "cca3": "NGA",
        "capital": ["Abuja"],
        "region": "Africa",
    },
    {"cca3": "XXX"},  # malformed record: no name at all
]


@pytest.fixture(autouse=True)
def fake_dataset(monkeypatch):
    monkeypatch.setattr(server, "_countries", None)
    monkeypatch.setattr(server, "load_countries", lambda: FIXTURE)


def break_upstream(monkeypatch, exc):
    def boom():
        raise exc

    monkeypatch.setattr(server, "load_countries", boom)


def test_search_finds_by_partial_name():
    result = server.search_countries("germ")
    assert result == [
        {
            "name": "Germany",
            "capital": "Berlin",
            "region": "Europe",
            "subregion": "Western Europe",
        }
    ]


def test_search_no_match_is_empty_list():
    assert server.search_countries("atlantis") == []


def test_search_respects_limit_and_survives_malformed_records():
    assert len(server.search_countries("ni", limit=1)) == 1


@pytest.mark.parametrize("query", ["", "   ", "x" * 101])
def test_search_rejects_bad_query(query):
    assert "error" in server.search_countries(query)[0]


@pytest.mark.parametrize("limit", [0, -1, 51])
def test_search_rejects_bad_limit(limit):
    assert "error" in server.search_countries("ger", limit=limit)[0]


def test_details_shape():
    result = server.get_country_details("Germany")
    assert result == {
        "name": "Germany",
        "official_name": "Federal Republic of Germany",
        "cca3": "DEU",
        "capital": "Berlin",
        "region": "Europe",
        "currencies": [{"code": "EUR", "name": "Euro", "symbol": "€"}],
        "languages": ["German"],
        "borders": ["AUT", "BEL"],
        "flag_url": server.FLAG_URL.format(cca3="deu"),
    }


def test_details_is_case_insensitive_and_matches_official_name():
    assert server.get_country_details("GERMANY")["cca3"] == "DEU"
    assert server.get_country_details("federal republic of germany")["cca3"] == "DEU"


def test_details_exact_match_beats_partial():
    # "niger" is also a substring of "Nigeria", but the exact match must win.
    assert server.get_country_details("Niger")["cca3"] == "NER"


def test_details_missing_optional_fields_are_empty_not_crashes():
    result = server.get_country_details("Nigeria")
    assert result["currencies"] == []
    assert result["languages"] == []
    assert result["borders"] == []


def test_details_ambiguous_name_lists_candidates():
    result = server.get_country_details("nig")
    assert "error" in result
    assert result["candidates"] == ["Niger", "Nigeria"]


def test_details_no_match():
    assert "no country found" in server.get_country_details("atlantis")["error"]


@pytest.mark.parametrize("name", ["", "  ", "x" * 101])
def test_details_rejects_bad_name(name):
    assert "error" in server.get_country_details(name)


@pytest.mark.parametrize(
    "exc, fragment",
    [
        (httpx.ConnectTimeout("slow"), "timed out"),
        (httpx.ConnectError("dns"), "upstream request failed"),
        (ValueError("not json"), "invalid"),
    ],
)
def test_upstream_failures_return_structured_errors(monkeypatch, exc, fragment):
    break_upstream(monkeypatch, exc)
    assert fragment in server.search_countries("ger")[0]["error"]
    assert fragment in server.get_country_details("Germany")["error"]


def test_http_status_error_reports_status_code(monkeypatch):
    request = httpx.Request("GET", server.DATA_URL)
    response = httpx.Response(503, request=request)
    exc = httpx.HTTPStatusError("boom", request=request, response=response)
    break_upstream(monkeypatch, exc)
    assert "503" in server.get_country_details("Germany")["error"]
