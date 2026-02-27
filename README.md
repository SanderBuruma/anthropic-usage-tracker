# Anthropic Usage Tracker

Passive API usage monitoring — no code changes required.

Drop-in tracking of Anthropic API calls with a local SQLite database and a TUI dashboard showing cost breakdowns, token activity, and hourly graphs.

**Two ways to use it:**
1. **Proxy Mode** — transparent HTTP proxy via systemd; works with Claude Code and any other tool, zero code changes
2. **Wrapper Mode** — explicit Python function call for your own scripts

---

## Table of Contents

- [Overview](#overview)
- [Prerequisites & Installation](#prerequisites--installation)
- [Proxy Mode](#proxy-mode)
- [Wrapper Mode](#wrapper-mode)
- [Dashboard Usage](#dashboard-usage)
- [Configuration](#configuration)
- [Example Output](#example-output)

---

## Overview

The tracker intercepts Anthropic API calls and logs each request — model name, input tokens, output tokens — to a local SQLite database. A TUI dashboard reads that database and shows cost summaries, recent activity windows, and a navigable hourly bar graph.

**Why use it:**
- Know exactly what each model costs you over any time window
- See a live feed of API activity while Claude Code is running
- No Anthropic account dashboard lag — data is local and updates in real time
- Works with any tool that calls the Anthropic API (Claude Code, custom scripts, SDKs)

**What it tracks:** Every `messages.create` call: timestamp, model, input tokens, output tokens. Cost is derived locally from the hardcoded pricing table.

**What it does not do:** It does not modify requests, cache responses, or send data anywhere. Logging failures are silent and do not block the API call.

---

## Prerequisites & Installation

**Requirements:**
- Python 3.6+
- pip
- bash (for the install script)
- Linux with systemd (for Proxy Mode only)

**Quick install (Proxy Mode setup):**

```bash
git clone https://github.com/your-username/anthropic-usage-tracker.git
cd anthropic-usage-tracker
bash install.sh
```

`install.sh` creates the virtualenv, installs dependencies, writes the systemd service, enables it, and adds a `claude` alias to `~/.bashrc`.

**Manual install (Wrapper Mode or custom setup):**

```bash
git clone https://github.com/your-username/anthropic-usage-tracker.git
cd anthropic-usage-tracker
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Set your API key** (required for Wrapper Mode; Proxy Mode passes it through):

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

Add to `~/.bashrc` or `~/.zshrc` to persist across sessions.

**Verify Python version:**

```bash
python3 --version   # must be 3.6+
```

---

## Proxy Mode

**What it is:** A transparent HTTP proxy that runs on `localhost:8888`. Point any tool at it and every Anthropic API call is automatically logged — no changes to your code or workflow.

### Install

```bash
bash install.sh
```

This performs all steps: venv, dependencies, systemd service, alias. The proxy starts immediately and restarts on login.

### Systemd service details

| Property | Value |
|----------|-------|
| Service name | `anthropic-proxy` |
| Service file | `~/.config/systemd/user/anthropic-proxy.service` |
| Startup | Automatic on user login |
| Binding | `127.0.0.1:8888` (localhost only, not externally exposed) |

### Activate

Point your tools at the proxy by setting `ANTHROPIC_BASE_URL`:

```bash
# One-off
ANTHROPIC_BASE_URL=http://localhost:8888 claude

# Persistent alias (added automatically by install.sh)
alias claude='ANTHROPIC_BASE_URL=http://localhost:8888 claude'
```

Run `source ~/.bashrc` after install to activate the alias in the current shell.

### Useful commands

```bash
# Check proxy is running
systemctl --user status anthropic-proxy

# Stream live logs (shows each logged call)
journalctl --user -u anthropic-proxy -f

# Restart after code changes
systemctl --user restart anthropic-proxy

# Stop the proxy
systemctl --user stop anthropic-proxy
```

### What you see in logs

Each intercepted call prints a line to the proxy log:

```
  logged: claude-sonnet-4-6  in=2,341  out=847
```

This is visible in `journalctl --user -u anthropic-proxy -f` while the proxy runs.

---

## Wrapper Mode

**What it is:** A drop-in Python function that replaces `client.messages.create()`. Call it from any script to log usage without running the proxy.

### Usage

```python
import sys
sys.path.insert(0, "/path/to/anthropic-usage-tracker")
import tracker

# Uses ANTHROPIC_API_KEY from environment
response = tracker.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello"}]
)

# Or pass the key explicitly
response = tracker.create(
    api_key="sk-ant-...",
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello"}]
)
```

`tracker.create()` returns the same `Message` object as `client.messages.create()`. It logs silently — no console output.

**Works with:** any Python environment, any OS, no systemd required. The only dependency is the `anthropic` SDK.

**Both modes write to the same `usage.db`.** You can mix proxy and wrapper calls and the dashboard shows unified data.

---

## Dashboard Usage

Run the dashboard with the virtualenv Python:

```bash
./venv/bin/python tracker.py [days] [options]
```

Or, if venv is activated:

```bash
python tracker.py [days] [options]
```

### CLI arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `days` | `30` | Number of past days to include in the per-model table |
| `--watch` / `-w` | enabled | Watch mode: refresh continuously |
| `--interval N` | `1` | Seconds between refreshes in watch mode |
| `--once` / `-1` | — | Show once and exit (disables watch mode) |

### Examples

```bash
# Default: last 30 days, watch mode, 1s refresh
python tracker.py

# Last 7 days
python tracker.py 7

# One-time snapshot (no watch mode)
python tracker.py 30 --once

# Watch mode with 5-second refresh
python tracker.py --watch 5
```

### Dashboard sections

**Per-model table** — one row per model in the selected time window:

| Column | Description |
|--------|-------------|
| Model | Model name (purple) |
| Calls | Number of API calls |
| Input | Total input tokens (blue) |
| Output | Total output tokens (blue) |
| Cost (USD) | Calculated cost (color-coded) |

**Recent activity** — fixed windows regardless of the `days` argument:

| Window | Description |
|--------|-------------|
| 1h | Last 60 minutes |
| 6h | Last 6 hours |
| 24h | Last 24 hours |
| 3 days | Last 3 days |
| 7 days | Last 7 days |

**Hourly bar graph** — visual token activity over time. 60 bars across the selected window.

### Color coding

| Color | Meaning |
|-------|---------|
| Purple | Model names |
| Blue | Token counts |
| Red | Cost > $1.00 |
| Yellow | Cost $0.10–$1.00 |
| Green | Cost < $0.10 |
| `*` on model | Unknown pricing (cost shown as $0.00) |

### Interactive controls (watch mode only)

| Key | Action |
|-----|--------|
| `←` `→` | Switch graph window (60 min, 6 hours, 1 day, 3 days, 7 days, 30 days) |
| `Ctrl+C` | Exit |

---

## Configuration

### Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes (Wrapper Mode) | Your Anthropic API key. Set in shell or `.bashrc`. |
| `ANTHROPIC_BASE_URL` | No | Set to `http://localhost:8888` to route through the proxy. |

### Adding unknown models

When a model name is not in the `PRICING` dict, costs display as `$0.00 *`. To add pricing:

1. Open `tracker.py`
2. Find the `PRICING` dict (around line 31):

```python
PRICING = {
    "claude-opus-4-6":           {"input": 15.00, "output": 75.00},
    "claude-sonnet-4-6":         {"input":  3.00, "output": 15.00},
    "claude-haiku-4-5-20251001": {"input":  0.80, "output":  4.00},
}
```

3. Add a new entry:

```python
"claude-new-model-name": {"input": X.XX, "output": Y.YY},
```

Rates are **per million tokens, in USD**. Check [Anthropic's pricing page](https://www.anthropic.com/pricing) for current values.

After saving, the dashboard recalculates immediately on next refresh — no restart needed.

### Database

| Property | Value |
|----------|-------|
| Format | SQLite |
| Path | `usage.db` in the project directory |
| Setup | Auto-created on first API call |
| Reset | Delete `usage.db`; it will be recreated |
| Privacy | Local only; no data leaves your machine |

---

## Example Output

Below is a representative dashboard snapshot (ANSI colors are rendered in terminal):

```
Anthropic Usage — last 30 days  2026-02-27 12:34:56 UTC

Model                          Calls        Input       Output   Cost (USD)
────────────────────────────────────────────────────────────────────────────
claude-opus-4-6                    3       45,200        8,100     $1.2885
claude-sonnet-4-6                 42      124,500       38,200     $0.9465
claude-haiku-4-5-20251001        108       89,300       61,400     $0.3168
claude-unknown-model               7       12,000        4,200     $0.0000 *
────────────────────────────────────────────────────────────────────────────
TOTAL                                                              $2.5518

  * Pricing unknown for this model — cost shown as $0.00

Recent activity
  Window       Calls        Input       Output       Cost
  ────────────────────────────────────────────────────────
  1h               6       18,400        6,100     $0.1476
  6h              14       41,200       13,800     $0.3378
  24h             31       84,600       28,400     $0.6804
  3 days          89      241,800       82,100     $1.9581
  7 days         160      432,000      148,300     $3.5145

60 min  6 hours  [1 day]  3 days  7 days  30 days  peak: $0.0312
  │                                          █
  │                             ▄            █
  │          ▂                  █    ▃       █     ▁
  │    ▁     █    ▁    ▃        █    █  ▂    █  ▁  █
  │▁   █  ▁  █    █    █   ▂   ██    █  █    █  █  █   ▁
  │█   █  █  █  ▃ █  ▂ █   █   ██  ▂ █  █  ▂ █  █  █  ▂█
  └────────────────────────────────────────────────────────────
  ← 1 day ago · 24m/bar · now →

  Refreshing every 1s — ← → to switch graph window — Ctrl+C to quit
```

**Reading the output:**
- `claude-opus-4-6` at `$1.2885` appears in red (cost > $1.00)
- `claude-sonnet-4-6` at `$0.9465` appears in yellow ($0.10–$1.00)
- `claude-haiku-4-5-20251001` at `$0.3168` appears in yellow
- `claude-unknown-model` shows `$0.0000 *` — add it to `PRICING` to see real cost
- The graph shows the `1 day` window selected (bracketed in the nav row)
- Arrow keys navigate between the 6 graph windows in real time

---

*Data stored locally in `usage.db`. No data sent to external services.*
