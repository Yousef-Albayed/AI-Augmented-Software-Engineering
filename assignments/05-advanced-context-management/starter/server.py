"""Data Explorer — MCP server for Week 5.

Wraps an open country dataset and exposes it to an agent as MCP tools over STDIO.
Exposes `search_countries` and `get_country_details`, with shared input validation
and resilient HTTP/timeout/no-result error handling.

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
# Each country has a 3-letter `cca3` code; its flag lives at this URL (lowercase filename).
FLAG_URL = "https://raw.githubusercontent.com/mledoze/countries/master/data/{cca3}.svg"
REQUEST_TIMEOUT_SECONDS = 30
MAX_QUERY_LENGTH = 100
MAX_LIMIT = 50

mcp = FastMCP("data-explorer")

_countries: list[dict] | None = None  # in-memory cache of the dataset


def load_countries() -> list[dict]:
    """Download the dataset once and cache it. Raises httpx.HTTPError or ValueError on failure."""
    global _countries
    if _countries is None:
        resp = httpx.get(DATA_URL, timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list):
            raise ValueError("expected a JSON list of country records")
        _countries = data
    return _countries


def _load_countries_or_error() -> tuple[list[dict] | None, str | None]:
    """Fetch cached countries or return a structured upstream error message."""
    try:
        return load_countries(), None
    except httpx.TimeoutException as exc:
        return None, f"upstream request timed out after {REQUEST_TIMEOUT_SECONDS}s: {exc}"
    except httpx.HTTPStatusError as exc:
        return None, f"upstream HTTP {exc.response.status_code} error: {exc}"
    except httpx.HTTPError as exc:
        return None, f"upstream request failed: {exc}"
    except (ValueError, TypeError) as exc:
        return None, f"invalid dataset format from upstream: {exc}"


def _validate_text(value: str, field_name: str) -> str | None:
    """Validate non-empty, bounded text containing at least one alphanumeric character."""
    if not isinstance(value, str) or not value.strip():
        return f"{field_name} must not be empty"
    cleaned = value.strip()
    if len(cleaned) > MAX_QUERY_LENGTH:
        return f"{field_name} must be {MAX_QUERY_LENGTH} characters or fewer"
    if not any(ch.isalnum() for ch in cleaned):
        return f"{field_name} must contain at least one letter or digit"
    return None


def _country_names(country: dict) -> tuple[str, str]:
    """Safely extract (common_name, official_name) strings from a country record."""
    name_obj = country.get("name")
    if not isinstance(name_obj, dict):
        return "", ""
    common = str(name_obj.get("common") or "")
    official = str(name_obj.get("official") or "")
    return common, official


def _find_country(countries: list[dict], target: str) -> dict | None:
    """Find the best-matching country by exact name, cca3 code, prefix, or substring."""
    q = target.lower()

    for c in countries:
        common, official = _country_names(c)
        if q == common.lower() or q == official.lower():
            return c

    for c in countries:
        cca3 = str(c.get("cca3") or "").lower()
        if cca3 and q == cca3:
            return c

    for c in countries:
        common, official = _country_names(c)
        if common.lower().startswith(q) or official.lower().startswith(q):
            return c

    for c in countries:
        common, official = _country_names(c)
        if q in common.lower() or q in official.lower():
            return c

    return None


@mcp.tool()
def search_countries(query: str, limit: int = 5) -> list[dict]:
    """Search countries by name. Returns a list of {name, capital, region, subregion}."""
    if err := _validate_text(query, "query"):
        return [{"error": err}]
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > MAX_LIMIT:
        return [{"error": f"limit must be an integer between 1 and {MAX_LIMIT}"}]

    countries, err = _load_countries_or_error()
    if err:
        return [{"error": err}]

    q = query.strip().lower()
    matches = []
    for c in countries:
        common, official = _country_names(c)
        if q in common.lower() or q in official.lower():
            matches.append(c)

    # No matches is not an error: return an empty list.
    results = []
    for c in matches[:limit]:
        common, _ = _country_names(c)
        results.append(
            {
                "name": common or None,
                "capital": (c.get("capital") or [None])[0],
                "region": c.get("region"),
                "subregion": c.get("subregion") or None,
            }
        )
    return results


@mcp.tool()
def get_country_details(name: str) -> dict:
    """Get detailed info for a country: currencies, languages, borders, and flag URL."""
    if err := _validate_text(name, "name"):
        return {"error": err}

    countries, err = _load_countries_or_error()
    if err:
        return {"error": err}

    cleaned = name.strip()
    match = _find_country(countries, cleaned)
    if match is None:
        return {"error": f"No country found matching '{cleaned}'"}

    common, official = _country_names(match)
    cca3 = str(match.get("cca3") or "").strip()
    flag_url = FLAG_URL.format(cca3=cca3.lower()) if cca3 else None

    return {
        "name": common or None,
        "official_name": official or None,
        "cca3": cca3 or None,
        "capital": (match.get("capital") or [None])[0],
        "region": match.get("region"),
        "subregion": match.get("subregion") or None,
        "currencies": match.get("currencies") or {},
        "languages": match.get("languages") or {},
        "borders": match.get("borders") or [],
        "flag_url": flag_url,
    }


if __name__ == "__main__":
    mcp.run()
