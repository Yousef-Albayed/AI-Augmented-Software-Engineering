# Week 5 Write-up — Build a Custom MCP Server: The Data Explorer

## 1. MCP Registration & Live Agent Transcript

The `data-explorer` MCP server (`python server.py` over STDIO) was registered in `.gemini/settings.json` and driven by a live `llama3.1:8b` agent connected through the MCP Python STDIO client (`mcp.client.stdio.stdio_client`). Below is the captured session transcript across both tools, including happy-path lookups and bad-input / no-match error handling:

```text
[MCP] Connected to data-explorer; tools=['search_countries', 'get_country_details']

USER: Search for countries matching 'Japan' with limit 2, and get the full country details (currencies, languages, borders, flag URL) for 'Germany'.

AGENT -> MCP CALL: search_countries({"limit": "2", "query": "Japan"})
MCP RESULT (search_countries):
{
  "name": "Japan",
  "capital": "Tokyo",
  "region": "Asia",
  "subregion": "Eastern Asia"
}

AGENT -> MCP CALL: get_country_details({"name": "Germany"})
MCP RESULT (get_country_details):
{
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

AGENT: The countries matching 'Japan' are:

1. Japan

The details for 'Germany' are:

* Official Name: Federal Republic of Germany
* CCA3: DEU
* Capital: Berlin
* Region: Europe
* Subregion: Western Europe
* Currencies: Euro (EUR)
* Languages: German (deu)
* Borders: Austria (AUT), Belgium (BEL), Czechia (CZE), Denmark (DNK), France (FRA), Luxembourg (LUX), Netherlands (NLD), Poland (POL), Switzerland (CHE)
* Flag URL: https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg

USER: Now test calling get_country_details with 'AtlantisNonExistent' and search_countries with an empty query '   ', and summarize how both errors were handled.

AGENT -> MCP CALL: get_country_details({"name": "AtlantisNonExistent"})
MCP RESULT (get_country_details):
{
  "error": "No country found matching 'AtlantisNonExistent'"
}

AGENT -> MCP CALL: search_countries({"query": "   ", "limit": "2"})
MCP RESULT (search_countries):
{
  "error": "query must not be empty"
}

AGENT: The `get_country_details` function was called with a non-existent country name 'AtlantisNonExistent'. The MCP server responded with an error message indicating that no country was found matching the given name.

The `search_countries` function was called with an empty query '   '. The MCP server responded with an error message indicating that the query must not be empty.

In both cases, the MCP server handled the errors by returning a dictionary with an 'error' key containing a descriptive error message.
```

## 2. Error Handling & Hardening

Both `search_countries` and `get_country_details` share validation and upstream error-handling helpers so the STDIO server never throws unhandled exceptions:

- **Input validation (`_validate_text` & `limit` check):** Rejects empty/whitespace strings, inputs exceeding 100 characters, punctuation-only queries (e.g., `"???"`, `"---"`), and invalid `limit` values (`<= 0`, `> 50`, or booleans), returning `[{"error": "..."}]` or `{"error": "..."}`.
- **Network, HTTP, and payload failures (`_load_countries_or_error`):** Explicitly catches `httpx.TimeoutException`, `httpx.HTTPStatusError` (surfacing the HTTP status code), general `httpx.HTTPError`, and invalid/non-list JSON (`ValueError`/`TypeError`), returning structured error dictionaries.
- **Matching & no-result cases:** `search_countries` returns `[]` when no countries match; `get_country_details` prioritizes exact common/official name, then `cca3` code, then prefix/substring (preventing `"United States"` from matching `"United States Virgin Islands"`), normalizes `cca3.lower()` so flag SVG URLs resolve (`deu.svg` returns HTTP 200 whereas `DEU.svg` returns 404), and returns a clean `{"error": "No country found matching '...'"}` message when absent.
- **Automated validation (`tests/test_server.py`):** 22 `pytest` unit tests verify happy paths, empty country fields, invalid inputs, timeouts, HTTP 503 errors, and malformed JSON payloads.

## 3. What I Learned

Building an MCP server makes it concrete that tools act as the explicit boundary controlling what external context an agent can reach and in what shape that data enters its context window. Instead of dumping a 250-country JSON file into the prompt, exposing narrow, typed tools like `search_countries` and `get_country_details` keeps the agent's context focused and token-efficient. Consistent, structured error dictionaries are equally critical: when bad input, timeouts, or missing records return clear messages rather than crashing the STDIO process, the agent can recover gracefully and adjust its query. Finally, checking live assumptions against the real upstream dataset—such as lowercasing `cca3` for GitHub flag URLs—prevents subtle integration bugs before an agent ever invokes the tool.
