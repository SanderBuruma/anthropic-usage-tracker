import sqlite3
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = Path(__file__).parent / "usage.db"

# ANSI color helpers
_R = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"
_CYAN = "\033[36m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"
_RED = "\033[31m"
_BLUE = "\033[34m"
_WHITE = "\033[97m"

# Standard (non-batch) pricing per million tokens (USD)
PRICING = {
    "claude-opus-4-6":           {"input": 15.00, "output": 75.00},
    "claude-sonnet-4-6":         {"input":  3.00, "output": 15.00},
    "claude-haiku-4-5-20251001": {"input":  0.80, "output":  4.00},
}

def _cost(model, input_tokens, output_tokens):
    rates = PRICING.get(model, {"input": 0, "output": 0})
    return (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000

def _init_db(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS usage (
            id INTEGER PRIMARY KEY,
            ts TEXT NOT NULL,
            model TEXT NOT NULL,
            input_tokens INTEGER NOT NULL,
            output_tokens INTEGER NOT NULL
        )
    """)
    conn.commit()

@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH)
    _init_db(conn)
    try:
        yield conn
    finally:
        conn.close()

def create(api_key=None, **kwargs):
    """Drop-in replacement for client.messages.create() with usage logging.

    api_key: optional override; falls back to ANTHROPIC_API_KEY env var.
    """
    import anthropic
    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    response = client.messages.create(**kwargs)
    with _db() as conn:
        conn.execute(
            "INSERT INTO usage (ts, model, input_tokens, output_tokens) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), kwargs["model"],
             response.usage.input_tokens, response.usage.output_tokens)
        )
        conn.commit()
    return response

def summary(days=30):
    with _db() as conn:
        rows = conn.execute("""
            SELECT model, SUM(input_tokens), SUM(output_tokens), COUNT(*)
            FROM usage
            WHERE ts >= datetime('now', ?)
            GROUP BY model
        """, (f"-{days} days",)).fetchall()

    if not rows:
        print(f"{_YELLOW}No usage recorded in the last {days} days.{_R}")
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"\n{_BOLD}{_CYAN}Anthropic Usage — last {days} days{_R}  {_DIM}{now}{_R}\n")
    header = f"{'Model':<30} {'Calls':>6} {'Input':>12} {'Output':>12} {'Cost (USD)':>12}"
    print(f"{_BOLD}{_WHITE}{header}{_R}")
    print(f"{_DIM}{'─' * 76}{_R}")
    total = 0.0
    for model, inp, out, calls in rows:
        c = _cost(model, inp, out)
        total += c
        unknown = f" {_YELLOW}*{_R}" if model not in PRICING else ""
        cost_color = _RED if c > 1.0 else _GREEN if c < 0.10 else _YELLOW
        print(
            f"{_CYAN}{model:<30}{_R}"
            f" {_WHITE}{calls:>6}{_R}"
            f" {_BLUE}{inp:>12,}{_R}"
            f" {_BLUE}{out:>12,}{_R}"
            f" {cost_color}${c:>11.4f}{_R}{unknown}"
        )
    print(f"{_DIM}{'─' * 76}{_R}")
    total_color = _RED if total > 5.0 else _GREEN if total < 0.50 else _YELLOW
    print(
        f"{_BOLD}{'TOTAL':<30}{_R}"
        f" {'':>6} {'':>12} {'':>12}"
        f" {_BOLD}{total_color}${total:>11.4f}{_R}"
    )
    if any(row[0] not in PRICING for row in rows):
        print(f"\n  {_YELLOW}* Pricing unknown for this model — cost shown as $0.00{_R}")

if __name__ == "__main__":
    import sys
    import time

    args = sys.argv[1:]
    watch = False
    interval = 5

    filtered = []
    i = 0
    while i < len(args):
        if args[i] in ("-w", "--watch"):
            watch = True
            if i + 1 < len(args) and args[i + 1].isdigit():
                interval = int(args[i + 1])
                i += 1
        else:
            filtered.append(args[i])
        i += 1

    days = int(filtered[0]) if filtered else 30

    if watch:
        while True:
            print("\033[H\033[2J", end="")
            summary(days)
            print(f"\n  Refreshing every {interval}s — Ctrl+C to quit")
            time.sleep(interval)
    else:
        summary(days)
