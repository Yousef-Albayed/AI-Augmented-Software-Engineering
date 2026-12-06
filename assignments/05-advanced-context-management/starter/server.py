"""Data Explorer — MCP server skeleton for Week 5.

Wraps an open country dataset and exposes it to an agent as MCP tools over STDIO.
One tool is implemented as a worked example; finish the second (and improve error
handling) to complete the assignment.

Data source: the open `mledoze/countries` dataset (the data REST Countries was built
on), served as one JSON file from GitHub. No API key. It is fetched over HTTPS on the
first call and cached in memory, so HTTP errors and timeouts are still real failure
modes your tools must handle.

Setup:
    pip install -r requirements.txt
Run (STDIO) — register this command in your MCP client (e.g. Claude Desktop / an IDE):
    python server.py
"""

import httpx
from mcp.server.fastmcp import FastMCP

DATA_URL = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
# Each country has a 3-letter `cca3` code; its flag lives at this URL.
FLAG_URL = "https://raw.githubusercontent.com/mledoze/countries/master/data/{cca3}.svg"

MAX_QUERY_LENGTH = 100
MAX_LIMIT = 50

mcp = FastMCP("data-explorer")

_countries: list[dict] | None = None  # in-memory cache of the dataset


def load_countries() -> list[dict]:
    """Download the dataset once and cache it. Raises httpx.HTTPError or ValueError."""
    global _countries
    if _countries is None:
        resp = httpx.get(DATA_URL, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        data = resp.json()  # ValueError if the body is not JSON
        if not isinstance(data, list):
            raise ValueError("unexpected dataset format (expected a JSON list)")
        _countries = data  # only cache a good download
    return _countries


def _load_or_error() -> tuple[list[dict] | None, str | None]:
    """Return (countries, None) on success or (None, message) on any load failure."""
    try:
        return load_countries(), None
    except httpx.TimeoutException:
        return None, "upstream request timed out; try again in a moment"
    except httpx.HTTPStatusError as exc:
        return None, f"upstream returned HTTP {exc.response.status_code}"
    except httpx.HTTPError as exc:
        return None, f"upstream request failed: {exc}"
    except ValueError as exc:
        return None, f"upstream data was invalid: {exc}"


def _names(c: dict) -> tuple[str, str]:
    """Lower-cased (common, official) names of a record; empty strings if missing."""
    name = c.get("name") or {}
    return (name.get("common") or "").lower(), (name.get("official") or "").lower()


@mcp.tool()
def search_countries(query: str, limit: int = 5) -> list[dict]:
    """Search countries by name. Returns a list of {name, capital, region, subregion}.

    This tool is a WORKED EXAMPLE — study how it validates input, fetches the data,
    handles errors, and returns model-friendly data.
    """
    if not isinstance(query, str) or not query.strip():
        return [{"error": "query must be a non-empty string"}]
    if len(query) > MAX_QUERY_LENGTH:
        return [{"error": f"query must be at most {MAX_QUERY_LENGTH} characters"}]
    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or not 1 <= limit <= MAX_LIMIT
    ):
        return [{"error": f"limit must be an integer between 1 and {MAX_LIMIT}"}]

    countries, error = _load_or_error()
    if error:
        return [{"error": error}]

    q = query.strip().lower()
    matches = [c for c in countries if any(q in n for n in _names(c))]
    # No matches is not an error: return an empty list.
    results = []
    for c in matches[:limit]:
        results.append(
            {
                "name": (c.get("name") or {}).get("common"),
                "capital": (c.get("capital") or [None])[0],
                "region": c.get("region"),
                "subregion": c.get("subregion"),
            }
        )
    return results


@mcp.tool()
def get_country_details(name: str) -> dict:
    """Get details for ONE country: currencies, languages, borders and flag URL.

    `name` is matched against common and official names (exact match wins, then a
    unique partial match). Returns {name, official_name, cca3, capital, region,
    currencies: [{code, name, symbol}], languages: [str], borders: [cca3 codes],
    flag_url}. On failure returns {"error": "..."}; if several countries match, the
    error lists them in `candidates` so the caller can retry with a precise name.
    """
    if not isinstance(name, str) or not name.strip():
        return {"error": "name must be a non-empty string"}
    if len(name) > MAX_QUERY_LENGTH:
        return {"error": f"name must be at most {MAX_QUERY_LENGTH} characters"}

    countries, error = _load_or_error()
    if error:
        return {"error": error}

    q = name.strip().lower()
    exact = [c for c in countries if q in _names(c)]
    matches = exact or [c for c in countries if any(q in n for n in _names(c))]
    if not matches:
        return {"error": f"no country found matching '{name.strip()}'"}
    if len(matches) > 1:
        return {
            "error": f"'{name.strip()}' matches {len(matches)} countries; use a more specific name",
            "candidates": [(c.get("name") or {}).get("common") for c in matches[:10]],
        }

    c = matches[0]
    cca3 = c.get("cca3")
    return {
        "name": (c.get("name") or {}).get("common"),
        "official_name": (c.get("name") or {}).get("official"),
        "cca3": cca3,
        "capital": (c.get("capital") or [None])[0],
        "region": c.get("region"),
        "currencies": [
            {"code": code, "name": cur.get("name"), "symbol": cur.get("symbol")}
            for code, cur in (c.get("currencies") or {}).items()
        ],
        "languages": list((c.get("languages") or {}).values()),
        "borders": list(c.get("borders") or []),
        "flag_url": FLAG_URL.format(cca3=cca3.lower()) if cca3 else None,
    }


if __name__ == "__main__":
    mcp.run()
