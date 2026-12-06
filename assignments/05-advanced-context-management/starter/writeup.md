# Week 5 Write-up — Build a Custom MCP Server: The Data Explorer

## 1. MCP Registration & Live Tool Transcript

The server was registered in `.gemini/settings.json` (`data-explorer` over STDIO, verified with `gemini mcp list`) and driven end-to-end over MCP STDIO (`mcp.client.stdio`) against the live `mledoze/countries` dataset on GitHub:

```text
INITIALIZED: data-explorer
TOOLS: ['search_countries', 'get_country_details']

CALL search_countries({"query": "Japan", "limit": 2}):
  -> {
  "name": "Japan",
  "capital": "Tokyo",
  "region": "Asia",
  "subregion": "Eastern Asia"
}

CALL get_country_details({"name": "Germany"}):
  -> {
  "name": "Germany",
  "official_name": "Federal Republic of Germany",
  "cca3": "DEU",
  "capital": "Berlin",
  "region": "Europe",
  "subregion": "Western Europe",
  "currencies": {
    "EUR": {
      "name": "Euro",
      "symbol": "€"
    }
  },
  "languages": {
    "deu": "German"
  },
  "borders": [
    "AUT",
    "BEL",
    "CZE",
    "DNK",
    "FRA",
    "LUX",
    "NLD",
    "POL",
    "CHE"
  ],
  "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"
}

CALL search_countries({"query": "   "}):
  -> {
  "error": "query must not be empty"
}

CALL search_countries({"query": "AtlantisNonExistent"}):

CALL get_country_details({"name": ""}):
  -> {
  "error": "name must not be empty"
}

CALL get_country_details({"name": "AtlantisNonExistent"}):
  -> {
  "error": "No country found matching 'AtlantisNonExistent'"
}
```

## 2. Error Handling & Hardening

Both `search_countries` and `get_country_details` share validation and upstream error-handling helpers so the STDIO server never throws unhandled exceptions:

- **Input validation (`_validate_text` & `limit` check):** Rejects empty/whitespace strings, inputs exceeding 100 characters, punctuation-only queries (e.g., `"???"`, `"---"`), and invalid `limit` values (`<= 0`, `> 50`, or booleans), returning `[{"error": "..."}]` or `{"error": "..."}`.
- **Network, HTTP, and payload failures (`_load_countries_or_error`):** Explicitly catches `httpx.TimeoutException`, `httpx.HTTPStatusError` (surfacing the HTTP status code), general `httpx.HTTPError`, and invalid/non-list JSON (`ValueError`/`TypeError`), returning structured error dictionaries.
- **Matching & no-result cases:** `search_countries` returns `[]` when no countries match; `get_country_details` prioritizes exact common/official name, then `cca3` code, then prefix/substring (preventing `"United States"` from matching `"United States Virgin Islands"`), normalizes `cca3.lower()` so flag SVG URLs resolve (`deu.svg` returns HTTP 200 whereas `DEU.svg` returns 404), and returns a clean `{"error": "No country found matching '...'"}` message when absent.
- **Automated validation (`tests/test_server.py`):** 22 `pytest` unit tests verify happy paths, empty dataset fields (e.g., Antarctica), invalid inputs, timeouts, HTTP 503 errors, and malformed JSON payloads.

## 3. What I Learned

Building an MCP server makes it concrete that tools act as the explicit boundary controlling what external context an agent can reach and in what shape that data enters its context window. Instead of dumping a 250-country JSON file into the prompt, exposing narrow, typed tools like `search_countries` and `get_country_details` keeps the agent's context focused and token-efficient. Consistent, structured error dictionaries are equally critical: when bad input, timeouts, or missing records return clear messages rather than crashing the STDIO process, the agent can recover gracefully and adjust its query. Finally, checking live assumptions against the real upstream dataset—such as lowercasing `cca3` for GitHub flag URLs—prevents subtle integration bugs before an agent ever invokes the tool.
