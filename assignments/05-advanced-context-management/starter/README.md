# Data Explorer MCP Server

A `FastMCP` server over the open, no-key **[mledoze/countries](https://github.com/mledoze/countries)** dataset (the data REST Countries was built on), exposing two hardened country-lookup tools over MCP STDIO transport.

> REST Countries' free v3.1 API was retired in October 2026 and its replacement needs an API key, so this server fetches the dataset directly from GitHub on the first call and caches it in memory.

## Setup

```bash
pip install -r requirements.txt
```

Run the test suite (optional):

```bash
pytest -v
```

## Run (STDIO)

```bash
python server.py
```

This speaks MCP over STDIO. It prints nothing and waits for an MCP client connection.

## Register in an MCP Client

### Claude Desktop (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "data-explorer": {
      "command": "python",
      "args": ["/absolute/path/to/assignments/05-advanced-context-management/starter/server.py"]
    }
  }
}
```

### Gemini CLI / MCP-Aware IDEs (`.gemini/settings.json`)

This directory includes a ready-to-use `.gemini/settings.json`:

```json
{
  "mcpServers": {
    "data-explorer": {
      "command": "python",
      "args": ["server.py"]
    }
  }
}
```

---

## Tool Reference

### 1. `search_countries`

Search countries by common or official name (case-insensitive substring match).

- **Parameters:**
  - `query` (`str`, required): Non-empty country search string (1–100 characters, must include at least one letter or digit).
  - `limit` (`int`, optional, default `5`): Maximum results to return (`1` to `50`).
- **Returns:** `list[dict]` — each item contains `name`, `capital`, `region`, and `subregion`. Returns `[]` when no countries match, or `[{"error": "..."}]` on validation or upstream failure.

**Example Input:**

```json
{ "query": "Japan", "limit": 2 }
```

**Example Output:**

```json
[
  {
    "name": "Japan",
    "capital": "Tokyo",
    "region": "Asia",
    "subregion": "Eastern Asia"
  }
]
```

### 2. `get_country_details`

Retrieve detailed metadata for a single country: currencies, languages, bordering `cca3` codes, and flag SVG URL. Matches by exact common/official name first, then `cca3` code, then prefix/substring.

- **Parameters:**
  - `name` (`str`, required): Non-empty country name or 3-letter `cca3` code (1–100 characters, must include at least one letter or digit).
- **Returns:** `dict` with `name`, `official_name`, `cca3`, `capital`, `region`, `subregion`, `currencies`, `languages`, `borders`, and `flag_url` (or `{"error": "..."}` on invalid input, missing country, or upstream failure).

**Example Input:**

```json
{ "name": "Germany" }
```

**Example Output:**

```json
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
  "borders": ["AUT", "BEL", "CZE", "DNK", "FRA", "LUX", "NLD", "POL", "CHE"],
  "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"
}
```
