# Codebase Concerns

**Analysis Date:** 2026-02-26

## Error Handling Gaps

**Proxy JSON parsing failures:**
- Issue: Silent exception swallowing in streaming response parsing
- Files: `proxy.py` (lines 54-72, 90-97)
- Impact: Malformed or unexpected JSON from API will be silently ignored, resulting in zero usage logged for that request. Users get no feedback about parsing failures.
- Fix approach: Log exceptions to stderr when JSON parsing fails. Consider raising or at least warning on repeated parse failures.

**Broken pipe / client disconnection:**
- Issue: No explicit handling for client disconnections during streaming
- Files: `proxy.py` (lines 46-77)
- Impact: If a client disconnects mid-stream, the generate() coroutine may attempt to send data to a closed connection or raise an unhandled exception.
- Fix approach: Wrap the chunk iteration and yield operations in try-except to catch and gracefully handle connection resets.

**Database lock contention:**
- Issue: Each request opens a new synchronous SQLite connection with no serialization control
- Files: `tracker.py` (lines 54-60), `proxy.py` (lines 19-24)
- Impact: Under high concurrent load (multiple simultaneous API calls), SQLite may raise "database is locked" errors. No retry logic exists.
- Fix approach: Implement connection pooling or add exponential backoff retry logic for INSERT operations.

## Token Usage Tracking Accuracy

**Streaming response token counts may be incomplete:**
- Issue: `message_delta` events only report cumulative output tokens at each delta event; the final output_tokens from `message_delta` is used directly
- Files: `proxy.py` (lines 69-70)
- Impact: If the final `message_delta` event is missed or dropped (connection loss, parsing error), output tokens will be wrong. The code relies on exactly one final delta being received.
- Fix approach: Track the latest cumulative output_tokens seen in message_delta events. Validate consistency.

**Missing models aren't caught:**
- Issue: Unknown models default to `{"input": 0, "output": 0}` pricing, silently reporting $0.00
- Files: `tracker.py` (lines 31-35, 38-39, 172-173)
- Impact: New Anthropic models (Claude Opus 5.0 or later) will appear as free in summaries, masking cost overruns.
- Fix approach: Require explicit model registration in PRICING before accepting usage data, or maintain a last-updated date for pricing and warn users if pricing is stale.

**Model name variability:**
- Issue: Model names can be passed as full versions (claude-opus-4-6) or with aliases; no normalization
- Files: `tracker.py` (lines 37-39, 88-92), `proxy.py` (lines 49, 67, 92)
- Impact: Same model logged under different names will split usage across rows, making aggregation and trend analysis fragmented.
- Fix approach: Implement a model normalization function that maps aliases to canonical names.

## Test Coverage

**No unit or integration tests:**
- What's not tested: Streaming response parsing, error paths, database schema migrations, pricing calculations
- Files: `proxy.py`, `tracker.py` (entire codebase)
- Risk: Regression bugs in core logic (streaming token extraction, cost calculations) won't be caught. The shell script test (`test-multipass.sh`) only validates systemd service startup, not functionality.
- Priority: High — this is critical infrastructure tracking real costs

**No validation of API responses:**
- What's not tested: Responses missing expected fields (usage, model, etc.)
- Files: `proxy.py` (lines 64-77, 91-95)
- Risk: Malformed Anthropic API responses could cause crashes or data loss without detection.
- Priority: High

## Fragile Areas

**Terminal control state leakage:**
- Files: `tracker.py` (lines 232-266)
- Why fragile: Manual terminal raw mode (`tty.setcbreak`) management with signal handlers. If KeyboardInterrupt doesn't fire properly (e.g., signal delivery delayed), the terminal can be left in raw mode, breaking the shell.
- Safe modification: Wrap terminal mode changes in a context manager; ensure finally block always restores state regardless of exception type.

**Watch mode input handling:**
- Files: `tracker.py` (lines 243-262)
- Why fragile: Raw escape sequence parsing assumes specific timing and order of character delivery. Slow terminals or high-latency stdin could cause incomplete escape sequences to be misinterpreted.
- Test coverage: No tests for arrow key parsing; manual testing only.
- Safe modification: Use a robust terminal input library (e.g., `blessed`, `curses`) instead of manual select/read.

**Hardcoded graph window sizes:**
- Files: `tracker.py` (lines 20-28, 83)
- Why fragile: `N = 60` buckets and 6 graph windows are baked in. Changing time windows requires recalculating bucket math. Adding or removing windows requires changes in multiple places.
- Fix approach: Make graph configuration data-driven; define windows as a structure with configurable bucket counts.

## Security Considerations

**API key passed in query string risk (proxy mode):**
- Risk: Clients connecting to the proxy must route requests through it. If ANTHROPIC_API_KEY is ever passed in a request body, it could theoretically be logged.
- Files: `proxy.py` (lines 29-32, 35)
- Current mitigation: Headers and body are relayed; no explicit logging of request contents.
- Recommendations: Validate that API keys are never present in request bodies or logs. Add a filter to scrub Authorization headers from logs if they appear.

**No authentication on proxy:**
- Risk: The proxy listens on `127.0.0.1:8888`. If exposed (port forward, tunnel), any local user with network access could impersonate the authenticated client and make API calls on their behalf.
- Files: `proxy.py` (line 110)
- Current mitigation: Localhost-only binding (`127.0.0.1`)
- Recommendations: Document that the proxy must never be exposed beyond localhost. Consider adding optional client authentication (e.g., shared secret in header).

**Database stored as plaintext:**
- Risk: `usage.db` contains token usage records, which could reveal work patterns and API call frequency.
- Files: `tracker.py` (line 6)
- Current mitigation: Git-ignored; local file only.
- Recommendations: If multi-user system, encrypt or restrict file permissions.

## Performance Bottlenecks

**Synchronous database queries block on every request:**
- Problem: Each API call (streaming or non-streaming) calls `_db()` and executes INSERT + COMMIT. In non-streaming mode, this blocks until SQLite commits.
- Files: `proxy.py` (lines 19-24, 76-77), `tracker.py` (lines 70-76)
- Cause: SQLite is synchronous; no async wrapper or batching.
- Improvement path: Buffer usage records and batch-insert periodically, or use an async SQLite library (e.g., `aiosqlite`).

**Full table scans on every summary() call:**
- Problem: `summary()` function queries all usage rows multiple times per call (for model breakdown, recent windows, graph data)
- Files: `tracker.py` (lines 136-204)
- Cause: No indexes on (ts, model); graph generation re-queries entire dataset for each window selection.
- Improvement path: Add composite index on (ts, model). Cache graph data if multi-window view requested in same session.

**Terminal screen redraws on every refresh:**
- Problem: Watch mode calls `print("\033[H\033[2J", end="")` which clears screen and redraws all text. On slow terminals or high refresh rates, this causes flicker.
- Files: `tracker.py` (lines 239-240)
- Cause: No differential rendering; everything regenerated on tick.
- Improvement path: Use a TUI library (ncurses, rich, etc.) with region-based updates.

**Database file size unbounded:**
- Problem: `usage.db` grows indefinitely without pruning (currently 500KB at 378 lines of code)
- Files: `tracker.py`, `proxy.py` (no retention policy)
- Cause: No automatic cleanup of old records.
- Improvement path: Implement monthly archiving or add a `--prune` command to delete records older than N days.

## Dependencies at Risk

**httpx timeout hardcoded:**
- Risk: All proxy requests have a 300-second timeout. Long-running API calls may be prematurely terminated.
- Files: `proxy.py` (line 40)
- Impact: Orphaned streaming responses or incomplete token counts.
- Migration plan: Make timeout configurable via environment variable; match Anthropic SDK defaults.

**Anthropic SDK version pinning:**
- Risk: `requirements.txt` pins no version for `anthropic`. The SDK API could change without warning (e.g., response format changes).
- Files: `requirements.txt` (line 1)
- Impact: Future SDK updates could break `response.usage.input_tokens` access or pricing model.
- Migration plan: Pin to a specific major version (e.g., `anthropic>=0.7,<1.0`) and test on SDK updates.

## Missing Critical Features

**No cost alerts or budgets:**
- Problem: Users can only see cost *after* the fact. No warnings when daily/monthly spend exceeds a threshold.
- Blocks: Cost control; unexpected bill surprises.

**No filtering or detailed breakdowns:**
- Problem: Summary only groups by model. Can't see usage by date, endpoint, or request count trends over time.
- Blocks: Cost optimization (can't identify which feature or workflow is expensive).

**No data export:**
- Problem: Usage data is trapped in SQLite. No CSV, JSON, or API export.
- Blocks: Integration with accounting systems or dashboards.

**Database schema has no versioning:**
- Problem: If schema changes are needed in the future, there's no migration system in place.
- Blocks: Backward compatibility; safe upgrades.

## Known Limitations (By Design)

**Pricing hardcoded and manual:**
- Current: Pricing dict in `tracker.py` is manually maintained.
- Mitigation: README documents that users must update PRICING for new models.
- Trade-off: Minimalist approach; avoids external API dependency.

**No persistence of streaming errors:**
- Current: If streaming parse fails, the record isn't logged (silent drop).
- Trade-off: Keeps code simple; assumes Anthropic API is reliable.

---

*Concerns audit: 2026-02-26*
