# Week 5 — Data Explorer MCP server: writeup

## Setup used
- MCP client: <!-- TODO: Claude Desktop / IDE name and version -->
- Config used to register the server:
```json
{
  "mcpServers": {
    "data-explorer": { "command": "python", "args": ["/absolute/path/to/server.py"] }
  }
}
```

## Transcript: agent calling both tools
<!-- TODO: paste the real transcript from your MCP client. Suggested prompts:
  1. "Search for countries with 'ger' in the name."            -> search_countries
  2. "Give me the currencies, languages, borders and flag of Germany."  -> get_country_details
  3. "Give me details for 'nig'."                               -> ambiguous-name error with candidates
  4. "Give me details for Atlantis."                            -> no-match error
-->

## How I handled errors
- **Input validation first:** blank or over-long strings and out-of-range `limit` return an `error` before any network call.
- **One place for upstream failures:** `_load_or_error()` converts timeouts, HTTP status errors, other network errors and
  invalid/unexpected JSON into a short message, so neither tool can raise into the MCP server.
- **Timeouts and HTTP errors are reported differently** (timeout vs status code), so an agent can decide whether to retry.
- **No cache poisoning:** the dataset is cached only after a successful, correctly shaped download.
- **Ambiguity is not guessed:** `get_country_details("nig")` returns candidates instead of silently picking Niger or Nigeria.
- **Messy records:** missing `name`, `currencies`, `languages` or `borders` give empty values, not exceptions.
- Validated offline with 22 pytest tests (fixture data + simulated timeout, DNS failure, 503, invalid JSON).

## What I learned
<!-- TODO: write 3–5 sentences in your own words about controlling what context an agent can reach
(e.g. tools as a narrow, typed window onto data; validation and structured errors as part of that control). -->
