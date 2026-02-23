# anthropic-usage-tracker

Logs Anthropic API token usage to a local SQLite database and prints cost summaries.

Two modes:
- **`tracker.py`** — explicit wrapper for your own Python scripts
- **`proxy.py`** — local HTTP proxy that intercepts all API traffic, including Claude Code

## Setup

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

---

## Mode 1: Proxy (captures Claude Code + any other tool)

Start the proxy in one terminal:

```bash
./venv/bin/python proxy.py
```

Run Claude Code (or any other tool) in another terminal with the base URL pointed at the proxy:

```bash
ANTHROPIC_BASE_URL=http://localhost:8888 claude
```

To avoid typing this every time, add to your `~/.bashrc`:

```bash
alias claude='ANTHROPIC_BASE_URL=http://localhost:8888 claude'
```

Every request will be logged automatically. The proxy prints a line per call:

```
  logged: claude-sonnet-4-6  in=2,341  out=847
```

---

## Mode 2: Python wrapper (your own scripts)

```python
import sys
sys.path.insert(0, "/path/to/anthropic-usage-tracker")
import tracker

# Uses ANTHROPIC_API_KEY env var
response = tracker.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello"}]
)

# Or pass the key explicitly (e.g. a shared team key)
response = tracker.create(
    api_key="sk-ant-...",
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello"}]
)
```

---

## View summary

Both modes write to the same `usage.db`.

```bash
# Last 30 days (default)
./venv/bin/python tracker.py

# Last N days
./venv/bin/python tracker.py 7
```

Output:

```
Usage last 7 days:

Model                          Calls      Input     Output   Cost (USD)
------------------------------------------------------------------------
claude-sonnet-4-6                 42    124,500     38,200      $0.9465
------------------------------------------------------------------------
TOTAL                                                           $0.9465
```

---

## Pricing

Standard (non-batch) Anthropic rates. Models not in the `PRICING` dict in `tracker.py` show `$0.00 *`. Add missing models there as needed.

## Data

Usage is stored in `usage.db` (local, git-ignored). No data leaves your machine.
