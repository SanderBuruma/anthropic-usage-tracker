# Architecture

**Analysis Date:** 2026-02-26

## Pattern Overview

**Overall:** Two-tier application with dual-mode interception and reporting pattern.

**Key Characteristics:**
- Transparent HTTP interception via local proxy or explicit wrapper
- Single shared SQLite database for both modes
- Real-time metrics computation from accumulated usage logs
- TUI-based interactive reporting with watch mode

## Layers

**Data Persistence Layer:**
- Purpose: Durable storage and retrieval of Anthropic API usage events
- Location: `tracker.py` (functions `_init_db()`, `_db()`) and `proxy.py` (function `_log()`)
- Contains: SQLite connection management, schema definition, insert operations
- Depends on: Python `sqlite3` (stdlib), database file at `usage.db`
- Used by: Both proxy and wrapper modes; summary reporting reads from this layer

**Proxy Interception Layer:**
- Purpose: Intercept HTTP requests/responses to Anthropic API, extract usage metrics, forward transparently
- Location: `proxy.py` (main module)
- Contains: FastAPI application, HTTP routing, upstream delegation, header management
- Depends on: `fastapi`, `uvicorn`, `httpx`, tracker's `_db()`, request/response parsing
- Used by: External tools (Claude Code, scripts) pointed at `http://localhost:8888`

**Wrapper Integration Layer:**
- Purpose: Direct Python API for instrumented calls to Anthropic SDK
- Location: `tracker.py` (function `create()`)
- Contains: Drop-in replacement for `anthropic.Anthropic().messages.create()`
- Depends on: `anthropic` SDK, tracker's `_db()`
- Used by: User scripts that import `tracker` directly

**Reporting & Visualization Layer:**
- Purpose: Compute summaries, render formatted output with colors and graphs
- Location: `tracker.py` (functions `summary()`, `_hourly_graph()`)
- Contains: Cost calculations, window-based aggregations, ANSI rendering, interactive TUI
- Depends on: Data persistence layer, `math`, `time`, `termios` (TTY control)
- Used by: CLI invocations of `tracker.py`

## Data Flow

**Proxy Mode (streaming requests):**

1. Client makes request to `ANTHROPIC_BASE_URL=http://localhost:8888`
2. `proxy.py` receives request in `proxy()` function
3. For streaming requests: extract model from body, build upstream request, open SSE stream
4. `generate()` generator consumes stream chunks, parses `message_start` and `message_delta` events to extract `input_tokens` and `output_tokens`
5. Call `_log()` with aggregated tokens → writes to `usage.db`
6. Response streamed to client as-is (transparent passthrough)

**Proxy Mode (non-streaming requests):**

1. Client makes request to `http://localhost:8888/messages`
2. `proxy()` function receives request, identifies `stream=false`
3. Forward entire request to `https://api.anthropic.com/messages`, await full response
4. Parse response JSON, extract `usage` object
5. Call `_log()` → writes to `usage.db`
6. Return response to client unchanged

**Wrapper Mode:**

1. User calls `tracker.create(model="...", messages=[...], ...)`
2. Function instantiates `anthropic.Anthropic()` (or uses provided key), calls SDK's `client.messages.create()`
3. Response received with usage attached
4. Extract `response.usage.input_tokens` and `response.usage.output_tokens`
5. Call internal `_db()` context manager → INSERT to `usage.db`
6. Return SDK response object to caller

**Reporting (Summary):**

1. User runs `./venv/bin/python tracker.py [days] [--watch] [--once]`
2. Parse CLI args: days (default 30), watch mode, interval, graph window selection
3. Connect to `usage.db`, query aggregations:
   - Per-model summaries (SUM input, SUM output, COUNT calls) for date range
   - Recent activity windows (1h, 6h, 24h, 3 days, 7 days) with cost calculation
4. Compute cost per row using `_cost()` function: `(input_tokens * rate_input + output_tokens * rate_output) / 1_000_000`
5. Render table with colored output (green/yellow/red based on cost thresholds)
6. Render hourly bar graph: bucket tokens by time window, normalize heights, overlay as ANSI blocks
7. If watch mode: loop, refresh display every N seconds, listen for arrow key input to switch graph window

**State Management:**
- Graph window index `win_idx` is in-memory during watch mode; controls which time window is displayed
- All persistent state is in `usage.db` (immutable append-only log design)
- No inter-process state sharing; both proxy and wrapper independently access same database

## Key Abstractions

**Usage Event:**
- Purpose: Atomic record of a single API call with tokens consumed
- Fields: `ts` (ISO 8601 UTC), `model` (string), `input_tokens` (int), `output_tokens` (int)
- Pattern: Inserted immediately after call completes; never updated or deleted
- Examples: `tracker.py` lines 70-76 (wrapper), `proxy.py` lines 18-25 (proxy log), database schema lines 42-50 (tracker.py)

**Cost Calculation:**
- Purpose: Convert token counts to USD using per-model rate tables
- Function: `_cost(model, input_tokens, output_tokens)` in `tracker.py` lines 37-39
- Pattern: Lookup model in `PRICING` dict; if missing, return 0 (with asterisk indicator in output)
- Formula: `(input_tokens * rate_input + output_tokens * rate_output) / 1_000_000`

**Graph Window:**
- Purpose: Time-bucketing strategy for hourly graphs
- Data: `GRAPH_WINDOWS` list in `tracker.py` lines 21-28
- Each entry: `(label, sqlite_interval, bucket_seconds)` — e.g., `("60 min", "-60 minutes", 60)`
- Pattern: 60 bars per graph; most recent bar is rightmost; older bars fade left

**Report Table:**
- Purpose: Human-readable summary of usage by model and time window
- Structure: Fixed-width columns (model, calls, input tokens, output tokens, USD cost)
- Pattern: Model row colored purple; numbers colored blue; costs red/green/yellow by magnitude
- Examples: `summary()` function lines 165-202 in `tracker.py`

## Entry Points

**Proxy Entry Point:**
- Location: `proxy.py` lines 106-110
- Triggers: `./venv/bin/python proxy.py` or systemd service invocation
- Responsibilities: Start FastAPI app on port 8888, listen for HTTP requests, log usage, forward to upstream

**Wrapper Entry Point:**
- Location: `tracker.py` function `create()` lines 62-77
- Triggers: `import tracker; tracker.create(...)`
- Responsibilities: Wrap Anthropic SDK call, capture usage, persist to database, return response

**CLI Reporting Entry Point:**
- Location: `tracker.py` `__main__` block lines 207-269
- Triggers: `./venv/bin/python tracker.py [days] [--watch N] [--once]`
- Responsibilities: Parse arguments, enter watch loop or print once, render summary and graphs

## Error Handling

**Strategy:** Fail-open with graceful degradation. Errors in logging do not block API calls.

**Patterns:**

- Proxy streaming parser (`proxy.py` lines 71-72): bare `except Exception: pass` on JSON parse failures; malformed SSE data is silently dropped, but response still streams to client
- Proxy non-streaming (`proxy.py` lines 96): bare `except Exception: pass` on response JSON parse; if response is not valid JSON, logging is skipped but response still sent to client
- Wrapper (`tracker.py` lines 70-77): database writes are inside context manager; if INSERT fails, response is still returned to caller
- Database connection (`tracker.py` lines 54-60): `try/finally` ensures connection is closed even if query fails
- Summary display (`tracker.py` lines 159-161): if no rows found, print message and return; no crash

**No exception re-raising:** Logging failures are silent to preserve transparency for the client.

## Cross-Cutting Concerns

**Logging:**

- Proxy mode: Print one line per call to stdout: `logged: {model}  in={input_tokens:,}  out={output_tokens:,}` (line 25, proxy.py)
- Wrapper mode: No console output; silent database writes
- Summary mode: Renders formatted output to stdout with ANSI colors and status messages

**Validation:**

- Proxy: Validates JSON of body and SSE events with bare except blocks (no validation errors thrown)
- Wrapper: No explicit validation; relies on Anthropic SDK validation before `create()` is called
- Database: No constraints beyond primary key; relies on correct values from upstream

**Database Access:**

- All access goes through `_db()` context manager (tracker.py lines 53-60)
- Each usage of `_db()` opens a fresh connection; no connection pooling
- Suitable for low-concurrency use (single user, serial API calls)
- SQLite's default locking handles concurrent reads; writes are serialized

**API Key Management:**

- Proxy: Transparent passthrough; keys in request headers are forwarded to Anthropic unchanged
- Wrapper: User provides `api_key` param or relies on `ANTHROPIC_API_KEY` env var; passed to Anthropic SDK
- No logging of API keys; no interception at proxy level

**Model Coverage:**

- `PRICING` dict in `tracker.py` contains hardcoded rates for three models: claude-opus-4-6, claude-sonnet-4-6, claude-haiku-4-5-20251001
- Unknown models cost as $0.00 with warning asterisk; user must add to PRICING dict to fix
- No dynamic pricing lookup

---

*Architecture analysis: 2026-02-26*
