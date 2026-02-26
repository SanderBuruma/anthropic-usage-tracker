# Codebase Structure

**Analysis Date:** 2026-02-26

## Directory Layout

```
anthropic-usage-tracker/
├── tracker.py              # Wrapper API + reporting/visualization CLI
├── proxy.py                # Local HTTP proxy server
├── requirements.txt        # Python dependencies
├── install.sh              # Systemd installation script
├── test-multipass.sh       # Integration tests (VM-based)
├── README.md               # User documentation
├── usage.db                # SQLite database (git-ignored, runtime-created)
├── .gitignore              # Git exclusions (venv/, __pycache__, *.db)
└── venv/                   # Python virtual environment (git-ignored)
```

## Directory Purposes

**Project Root:**
- Purpose: Single-file Python application; no subdirectories for source code
- Contains: Executable Python modules, shell scripts, dependencies list, docs
- Key files: `tracker.py`, `proxy.py` (main logic); `install.sh` (systemd setup)

## Key File Locations

**Entry Points:**

- `proxy.py`: HTTP server; start with `./venv/bin/python proxy.py` — listens on `http://localhost:8888`
- `tracker.py`: Dual-mode; import as module or run CLI with `./venv/bin/python tracker.py [days]`
- `install.sh`: One-time setup; run with `bash install.sh` to configure systemd service and bash alias

**Configuration:**

- `requirements.txt`: List of pip dependencies (anthropic, fastapi, uvicorn, httpx)
- Pricing rates: Hardcoded in `tracker.py` at `PRICING` dict (lines 31-35)
- Graph windows: Hardcoded in `tracker.py` at `GRAPH_WINDOWS` list (lines 21-28)
- Proxy port: Hardcoded in `proxy.py` at `PORT = 8888` (line 10)
- Upstream API: Hardcoded in `proxy.py` at `UPSTREAM = "https://api.anthropic.com"` (line 9)

**Core Logic:**

- Database schema & context manager: `tracker.py` lines 41-60 (`_init_db()`, `_db()`)
- Cost calculation: `tracker.py` lines 37-39 (`_cost()`)
- Wrapper API: `tracker.py` lines 62-77 (`create()`)
- Summary reporting: `tracker.py` lines 135-204 (`summary()`, `_hourly_graph()`)
- Proxy request handling: `proxy.py` lines 28-103 (`proxy()` handler with streaming/non-streaming branches)
- Proxy usage logging: `proxy.py` lines 18-25 (`_log()`)
- CLI interface: `tracker.py` lines 207-269 (`__main__` block with watch mode loop)

**Testing:**

- `test-multipass.sh`: End-to-end integration tests (creates VM, runs install, verifies systemd service)
- Verifies: Fresh install success, idempotency, port listening, service activation

**Data Storage:**

- `usage.db`: SQLite database, created at runtime on first import/run
- Location: Same directory as `tracker.py` (via `Path(__file__).parent / "usage.db"`)
- Committed: No (in `.gitignore`)
- Schema: Single table `usage` with columns `id`, `ts`, `model`, `input_tokens`, `output_tokens`

## Naming Conventions

**Files:**
- Lowercase with underscores: `tracker.py`, `proxy.py`, `install.sh`, `test-multipass.sh`, `requirements.txt`
- No subdirectories; all Python code at root level

**Functions:**
- Lowercase with underscores: `_init_db()`, `_db()`, `_cost()`, `_log()`, `create()`, `summary()`, `_hourly_graph()`
- Private functions prefixed with underscore: `_db`, `_cost`, `_init_db`, `_log`, `_hourly_graph`
- Public functions: `create()`, `summary()`

**Variables:**
- Module-level constants in CAPS: `DB_PATH`, `PORT`, `UPSTREAM`, `PRICING`, `GRAPH_WINDOWS`, `BLOCKS`
- ANSI codes in CAPS with underscore: `_R`, `_BOLD`, `_DIM`, `_CYAN`, `_GREEN`, `_YELLOW`, `_RED`, `_BLUE`, `_PURPLE`, `_WHITE`
- Private constants prefixed with underscore: `_STRIP_REQ`, `_STRIP_RESP`
- Loop variables short: `i`, `h`, `row`, `slot`, `bnum`, `inp`, `out`, `wc`, `wi`, `wo`

**Types:**
- No explicit type hints (Python 3.6+ compatible style, no annotations)
- Function docstrings present (e.g., `create()` line 63-66)
- SQL queries inline as strings; no type stubs

## Where to Add New Code

**New Feature (e.g., export to CSV):**
- Primary code: `tracker.py` (add new function to report module, export logic)
- Invoke from: CLI `__main__` block (lines 207-269) or add new entry point
- Database: Use existing `_db()` context manager to query `usage` table
- No new files needed for single-function features

**New Pricing Model:**
- Add entry to `PRICING` dict in `tracker.py` lines 31-35
- Pattern: `"model-name": {"input": X.XX, "output": Y.YY}`
- Cost will automatically calculate in `_cost()` function; no code change needed

**New Time Window (graph):**
- Add entry to `GRAPH_WINDOWS` list in `tracker.py` lines 21-28
- Pattern: `("label", "-N (days|hours|minutes)", bucket_seconds)`
- UI automatically includes new window in navigation

**New Proxy Feature (e.g., request logging):**
- Add logic to `proxy.py` in the `proxy()` handler (lines 28-103) or `_log()` function
- Use existing `_db()` from tracker module (already imported line 7)
- Streaming and non-streaming branches must both handle the feature

**Integration Tests:**
- Add test cases to `test-multipass.sh` (lines 62-88)
- Use `vm_exec()` helper to run commands in test VM with proper systemd environment
- Follow existing pattern: setup, assertion, status check

## Special Directories

**venv/ (Python Virtual Environment):**
- Purpose: Isolated Python environment with dependencies
- Generated: Yes (by `python3 -m venv venv`)
- Committed: No (in `.gitignore`)
- Reason: Large; dependencies are in `requirements.txt`

**__pycache__/ (Python Cache):**
- Purpose: Compiled bytecode for faster imports
- Generated: Yes (automatic by Python runtime)
- Committed: No (in `.gitignore`)

**.git/ (Version Control):**
- Purpose: Git repository history and refs
- Special handling: Installation script uses git timestamps or file paths

**.planning/ (GSD Planning)**
- Purpose: Analysis documents and implementation plans
- Committed: Yes (tracked in git, but may be git-ignored in some configs)

## Dependencies Location

- **Python packages:** `venv/lib/python3.12/site-packages/` (managed by pip)
- **Defined in:** `requirements.txt` (4 packages: anthropic, fastapi, uvicorn, httpx)
- **Installation:** `./venv/bin/pip install -r requirements.txt` (run by `install.sh`)

## System Integration

**Systemd Service:**
- Created by: `install.sh` script (lines 36-52)
- Location: `~/.config/systemd/user/anthropic-proxy.service`
- Runs: `$SCRIPT_DIR/venv/bin/python proxy.py` with `WorkingDirectory=$SCRIPT_DIR`
- Auto-restart: On failure, with 5-second delay
- Logs: `journalctl --user -u anthropic-proxy`

**Bash Alias:**
- Created by: `install.sh` script (lines 66-74)
- Added to: `~/.bashrc`
- Alias: `alias claude='ANTHROPIC_BASE_URL=http://localhost:8888 claude'`
- Effect: All `claude` commands use proxy instead of direct Anthropic API

## Performance Characteristics

**Database:**
- No indexing; queries use full table scans (suitable for typical 10k-100k rows)
- No connection pooling; each operation opens/closes connection (overhead ~1-5ms per query)
- SQLite locking: writes serialized; reads can be concurrent
- Suitable for: Single-user, serial API call pattern

**Proxy Streaming:**
- Chunk-by-chunk passthrough; no buffering of full response
- Memory: Constant (buffers single chunk + partial line buffer ~64KB)
- Latency: Minimal overhead; only JSON parse of event headers

**Proxy Non-Streaming:**
- Full response buffered before sending (required by FastAPI)
- Suitable for: API calls returning <10MB responses (typical for Claude API)

**Summary Reporting:**
- Full table scan for date range; no WHERE index
- Reasonable for typical usage: 10k rows = ~100ms query
- Watch mode: refresh every 1+ seconds; CPU negligible between refreshes

---

*Structure analysis: 2026-02-26*
