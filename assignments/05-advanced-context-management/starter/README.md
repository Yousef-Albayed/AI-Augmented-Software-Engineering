# Starter — Data Explorer MCP Server

A `FastMCP` server over the open, no-key **[mledoze/countries](https://github.com/mledoze/countries)**
dataset (the data REST Countries was built on). `search_countries` is a worked example;
you implement a second tool and harden both.

> REST Countries' free v3.1 API was retired in October 2026 and its replacement needs an
> API key, so this starter fetches the dataset directly from GitHub instead. It is still
> an HTTPS call with real failure modes (timeouts, HTTP errors) to handle.

## Setup
```bash
pip install -r requirements.txt
```

## Run (STDIO)
```bash
python server.py
```
This speaks MCP over STDIO. It prints nothing and waits for a client; that is normal.
Register the command in an MCP client (Claude Desktop or an MCP-aware IDE), then invoke
the tools from the client's chat.

## Register in Claude Desktop (example)
Add to your client's MCP config:
```json
{
  "mcpServers": {
    "data-explorer": { "command": "python", "args": ["/absolute/path/to/server.py"] }
  }
}
```

## Tool reference

Both tools return structured data and never raise: every failure becomes `{"error": "..."}`
(or `[{"error": "..."}]` for the list-returning tool).

### `search_countries(query: str, limit: int = 5) -> list[dict]`
Case-insensitive substring search over common and official names.

| Parameter | Type | Rules |
|---|---|---|
| `query` | string | required, non-blank, at most 100 characters |
| `limit` | integer | 1–50, default 5 |

Example input: `{"query": "germ"}`

```json
[{"name": "Germany", "capital": "Berlin", "region": "Europe", "subregion": "Western Europe"}]
```

No matches returns `[]` (not an error). Bad input or upstream trouble returns
`[{"error": "query must be a non-empty string"}]`, `[{"error": "upstream request timed out; try again in a moment"}]`, etc.

### `get_country_details(name: str) -> dict`
Details for one country. An exact (case-insensitive) common/official name wins; otherwise a
partial name must match exactly one country.

| Parameter | Type | Rules |
|---|---|---|
| `name` | string | required, non-blank, at most 100 characters |

Example input: `{"name": "Germany"}`

```json
{
  "name": "Germany",
  "official_name": "Federal Republic of Germany",
  "cca3": "DEU",
  "capital": "Berlin",
  "region": "Europe",
  "currencies": [{"code": "EUR", "name": "Euro", "symbol": "€"}],
  "languages": ["German"],
  "borders": ["AUT", "BEL", "CZE", "DNK", "FRA", "LUX", "NLD", "POL", "CHE"],
  "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"
}
```

`borders` are `cca3` codes of neighbouring countries. Errors:

```json
{"error": "no country found matching 'atlantis'"}
{"error": "'nig' matches 2 countries; use a more specific name", "candidates": ["Niger", "Nigeria"]}
```

## Error handling
| Situation | Result |
|---|---|
| empty / blank / too-long input, bad `limit` | `error` explaining the rule |
| no match | `search_countries`: `[]`; `get_country_details`: `error` |
| several matches for `get_country_details` | `error` + `candidates` |
| timeout | `error`: "upstream request timed out" |
| HTTP error status | `error` with the status code |
| network failure, invalid JSON, wrong data format | `error` describing the failure |
| record missing optional fields | empty list / `null`, never a crash |

A failed download is never cached, so the next call retries.

## Tests
```bash
pytest   # offline: uses a small fixture instead of the real dataset
```
