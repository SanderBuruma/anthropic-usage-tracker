# Technology Stack

**Analysis Date:** 2026-02-26

## Languages

**Primary:**
- Python 3 - All application code (tracker and proxy)

## Runtime

**Environment:**
- Python 3 (no specific version pinned, checked via `python3` command availability)

**Package Manager:**
- pip
- Lockfile: Not present (requirements.txt without version pinning)

## Frameworks

**Core:**
- FastAPI 0.x - HTTP proxy server in `proxy.py` for intercepting API requests
- uvicorn 0.x - ASGI server for running FastAPI application

**Standard Library (no framework):**
- sqlite3 - Local database for usage tracking
- pathlib - File path handling
- datetime, timezone - Timestamp recording and queries

**CLI/Terminal:**
- select, tty, termios - Terminal interaction for watch mode with arrow key support in `tracker.py`

## Key Dependencies

**Critical:**
- anthropic - Official Anthropic Python SDK for making API calls with usage data
- fastapi - Web framework for proxy server that intercepts HTTP traffic
- uvicorn - ASGI server for running the proxy
- httpx - Async HTTP client for proxying requests to Anthropic API upstream

**Infrastructure:**
- None (local only, no external services required)

## Configuration

**Environment:**
- ANTHROPIC_API_KEY - Required for authenticating to Anthropic API (loaded by anthropic SDK)
- ANTHROPIC_BASE_URL - Optional override to point SDK to local proxy (set to `http://localhost:8888`)

**Runtime Configuration:**
- No configuration files (.json, .yaml, .toml) - hardcoded values in source:
  - UPSTREAM: `https://api.anthropic.com` in `proxy.py`
  - PORT: 8888 in `proxy.py`
  - DB_PATH: `usage.db` in working directory (set in `tracker.py`)
  - PRICING: Dictionary of models and per-million-token costs in `tracker.py`

## Database

**Storage:**
- SQLite3 (local file: `usage.db`)
- Single table: `usage` with columns:
  - id (INTEGER PRIMARY KEY)
  - ts (TEXT - ISO format UTC timestamp)
  - model (TEXT - model name)
  - input_tokens (INTEGER)
  - output_tokens (INTEGER)
- No ORM layer; raw SQL via sqlite3 module

## Platform Requirements

**Development:**
- Python 3.6+ (uses f-strings, async/await, type hints)
- bash shell (install.sh uses bash)
- systemd (user services on Linux)

**Production:**
- Linux with systemd for service management (via `install.sh`)
- Runs as user service: `~/.config/systemd/user/anthropic-proxy.service`
- Listens on localhost:8888 only (bound to 127.0.0.1, not exposed externally)

---

*Stack analysis: 2026-02-26*
