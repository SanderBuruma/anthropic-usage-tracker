# Coding Conventions

**Analysis Date:** 2026-02-26

## Naming Patterns

**Files:**
- Lowercase with underscores for modules: `tracker.py`, `proxy.py`
- Shell scripts in kebab-case: `test-multipass.sh`, `install.sh`

**Functions:**
- Snake_case for all functions: `create()`, `_init_db()`, `_hourly_graph()`, `summary()`
- Private functions prefixed with underscore: `_cost()`, `_db()`, `_log()`, `_hourly_graph()`
- Public API functions (no leading underscore): `create()`, `summary()`

**Variables:**
- Snake_case for local variables: `max_val`, `bucket_secs`, `peak_cost`, `win_idx`
- UPPER_CASE for module-level constants: `DB_PATH`, `UPSTREAM`, `PORT`, `PRICING`, `GRAPH_WINDOWS`
- Single/double letter names for loop counters: `i`, `h`, `row`
- Underscore-prefixed for temporary/internal variables: `_R`, `_BOLD`, `_DIM` (ANSI codes)

**Types:**
- No type hints used in this codebase
- Classes not used; all code is procedural

## Code Style

**Formatting:**
- 4-space indentation (Python standard)
- Line length: no explicit limit observed, but pragmatic (max observed ~120 characters)
- No trailing blank lines between sections

**Linting:**
- No linting tool configuration detected (no `.pylintrc`, `.flake8`, `pyproject.toml`)
- No format enforcement (no Black, isort, or similar)
- Code follows PEP 8 style conventionally but without automation

**Exception Handling:**
- Bare `except:` used pragmatically: `except Exception:` is preferred in streaming/parsing contexts where any error should be silently caught
- Try/finally for resource cleanup: `_db()` context manager uses this pattern (lines 54-60 in `tracker.py`)
- Silent failures in streaming (lines 71-72 in `proxy.py`): JSON parsing errors during stream processing are caught and ignored

## Import Organization

**Order:**
1. Standard library (e.g., `sqlite3`, `json`, `sys`)
2. Third-party packages (e.g., `httpx`, `fastapi`, `anthropic`)
3. Local imports from same project: `from tracker import _db`

**Example from `tracker.py`:**
```python
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
```

**Example from `proxy.py`:**
```python
import json
import uvicorn
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, Response
from datetime import datetime, timezone
from tracker import _db
```

**Path Aliases:**
- Not used; absolute imports only

## Comments

**When to Comment:**
- Minimal commenting; code is self-documenting
- Comments used for non-obvious intent: ANSI color definitions (lines 8-18 in `tracker.py`)
- Configuration comments: Graph windows (line 20), pricing (line 30)

**Docstrings:**
- Single function with docstring: `create()` in `tracker.py` (lines 62-66)
- Single-line docstring style for API functions: explains parameters and behavior concisely
- No module-level docstring
- No class docstrings (no classes used)

**Example from `tracker.py`:**
```python
def create(api_key=None, **kwargs):
    """Drop-in replacement for client.messages.create() with usage logging.

    api_key: optional override; falls back to ANTHROPIC_API_KEY env var.
    """
```

## Function Design

**Size:**
- Small, focused functions (5-40 lines typical)
- Largest function is `summary()` at ~80 lines (legitimate complexity for output formatting)
- `_hourly_graph()` is ~55 lines (legitimate complexity for ASCII art rendering)

**Parameters:**
- Minimal parameters; functions use closure over module-level constants
- Kwargs used for pass-through: `create(**kwargs)` delegates to Anthropic client
- Optional parameters with defaults: `summary(days=30, graph_window=0)`

**Return Values:**
- Explicit return types: SQLite connection from `_db()`, response objects from `create()`
- Most output functions return `None` and print directly: `summary()`, `_hourly_graph()`

## Module Design

**Exports:**
- `tracker.py` exports public functions: `create()`, `summary()`
- Helper functions prefixed with `_`: `_cost()`, `_db()`, `_init_db()`, `_hourly_graph()`
- `proxy.py` exports FastAPI app instance: `app`

**Context Managers:**
- `@contextmanager` decorator used for database connection handling: `_db()` (lines 53-60)
- Ensures connection cleanup even on exceptions

**Constants:**
- ANSI color codes defined as module-level constants for reuse
- Configuration tuples for graph windows and pricing models
- Makes maintenance easy; pricing update location is clear

## Error Handling

**Patterns:**
- Database operations committed explicitly: `conn.commit()` called after INSERT
- Streaming errors silently caught and ignored (graceful degradation):
  - JSON parse errors in stream (line 71)
  - Non-JSON responses (line 96)
- API key fallback: explicit parameter takes precedence over env var

**Subprocess Integration:**
- Shell scripts use `set -euo pipefail` for strict error handling
- Exit codes validated in test script (line 1 of `test-multipass.sh`)

## Logging

**Framework:** `print()` only (no logging module)

**Patterns:**
- Direct stdout for user-facing output
- Colored output with ANSI codes for readability
- Proxy logs each API call: `print(f"  logged: {model}  in={...}  out={...}")` (line 25 in `proxy.py`)
- Timestamps included in summary output (line 163 in `tracker.py`)

## Async Patterns

**AsyncIO:**
- FastAPI app uses async/await for I/O-bound operations
- `async def proxy()` (line 29 in `proxy.py`)
- `async def generate()` inner coroutine for streaming (line 46)
- `await` used for non-blocking I/O: `await client.send()`, `await upstream.aclose()`
- `async for` for streaming chunks (line 52)

---

*Convention analysis: 2026-02-26*
