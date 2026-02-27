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
_PURPLE = "\033[35m"
_WHITE = "\033[97m"

# Graph windows: (label, sqlite_interval, bucket_seconds)
GRAPH_WINDOWS = [
    ("60 min",  "-60 minutes",  60),
    ("6 hours", "-6 hours",    360),
    ("1 day",   "-1 days",    1440),
    ("3 days",  "-3 days",    4320),
    ("7 days",  "-7 days",   10080),
    ("30 days", "-30 days",  43200),
]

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

def _hourly_graph(window_idx=0):
    import math
    import time as _time
    BLOCKS = " ▁▂▃▄▅▆▇█"
    N = 60
    label, window, bucket_secs = GRAPH_WINDOWS[window_idx]

    with _db() as conn:
        rows = conn.execute(
            "SELECT CAST(strftime('%s', ts) / ? AS INTEGER), model, "
            "SUM(input_tokens), SUM(output_tokens) "
            "FROM usage WHERE ts >= datetime('now', ?) GROUP BY 1, 2 ORDER BY 1",
            (bucket_secs, window)
        ).fetchall()

    now_bnum = int(_time.time()) // bucket_secs
    buckets = [0] * N
    costs   = [0.0] * N
    for bnum, model, inp, out in rows:
        slot = N - 1 - (now_bnum - bnum)
        if 0 <= slot < N:
            buckets[slot] += (inp or 0) + (out or 0)
            costs[slot]   += _cost(model, inp or 0, out or 0)

    max_val = max(buckets)
    if not max_val:
        print(f"\n  {_DIM}No token activity in {label}.{_R}")
        return

    peak_cost = costs[buckets.index(max_val)]
    H = 6
    heights = [v / max_val * H for v in buckets]

    nav = "  ".join(
        f"{_BOLD}{_WHITE}[{lbl}]{_R}" if i == window_idx else f"{_DIM}{lbl}{_R}"
        for i, (lbl, _, _) in enumerate(GRAPH_WINDOWS)
    )
    print(f"\n{nav}  {_DIM}peak: ${peak_cost:.4f}{_R}")
    for row in range(H, 0, -1):
        line = []
        for h in heights:
            full = int(h)
            frac = h - full
            if row <= full:
                line.append("█")
            elif row == full + 1 and frac > 0:
                line.append(BLOCKS[math.ceil(frac * 8)])
            else:
                line.append(" ")
        print(f"  {_DIM}│{_R}{_PURPLE}{''.join(line)}{_R}")
    mins = bucket_secs // 60
    step = f"{mins}m/bar" if mins < 60 else f"{mins // 60}h/bar"
    print(f"  {_DIM}└{'─' * N}{_R}")
    print(f"  {_DIM}← {label} ago · {step} · now →{_R}")


def summary(days=30, graph_window=0):
    with _db() as conn:
        rows = conn.execute("""
            SELECT model, SUM(input_tokens), SUM(output_tokens), COUNT(*)
            FROM usage
            WHERE datetime(ts) >= datetime('now', ?)
            GROUP BY model
        """, (f"-{days} days",)).fetchall()

        recent = {}
        for label, window in (("1h", "-1 hours"), ("6h", "-6 hours"), ("24h", "-1 days"), ("3 days", "-3 days"), ("7 days", "-7 days")):
            wrow = conn.execute(
                "SELECT SUM(input_tokens), SUM(output_tokens), COUNT(*) "
                "FROM usage WHERE datetime(ts) >= datetime('now', ?)", (window,)
            ).fetchone()
            wi, wo, wc = (wrow[0] or 0, wrow[1] or 0, wrow[2] or 0) if wrow else (0, 0, 0)
            wcost = sum(
                _cost(r[0], r[1], r[2]) for r in conn.execute(
                    "SELECT model, SUM(input_tokens), SUM(output_tokens) FROM usage "
                    "WHERE datetime(ts) >= datetime('now', ?) GROUP BY model", (window,)
                ).fetchall()
            )
            recent[label] = (wc, wi, wo, wcost)

    if not rows:
        print(f"{_YELLOW}No usage recorded in the last {days} days.{_R}")
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"\n{_BOLD}{_PURPLE}Anthropic Usage — last {days} days{_R}  {_DIM}{now}{_R}\n")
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
            f"{_PURPLE}{model:<30}{_R}"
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

    print(f"\n{_BOLD}{_WHITE}Recent activity{_R}")
    print(f"{_DIM}  {'Window':<10} {'Calls':>6} {'Input':>12} {'Output':>12} {'Cost':>10}{_R}")
    print(f"{_DIM}  {'─' * 56}{_R}")
    for label, (wc, wi, wo, wcost) in recent.items():
        cost_color = _RED if wcost > 1.0 else _GREEN if wcost < 0.10 else _YELLOW
        print(
            f"  {_PURPLE}{label:<10}{_R}"
            f" {_WHITE}{wc:>6}{_R}"
            f" {_BLUE}{wi:>12,}{_R}"
            f" {_BLUE}{wo:>12,}{_R}"
            f" {cost_color}${wcost:>9.4f}{_R}"
        )

    _hourly_graph(graph_window)


if __name__ == "__main__":
    import sys
    import time

    args = sys.argv[1:]
    watch = True
    interval = 1

    filtered = []
    i = 0
    while i < len(args):
        if args[i] in ("-w", "--watch"):
            watch = True
            if i + 1 < len(args) and args[i + 1].isdigit():
                interval = int(args[i + 1])
                i += 1
        elif args[i] in ("-1", "--once"):
            watch = False
        else:
            filtered.append(args[i])
        i += 1

    days = int(filtered[0]) if filtered else 30

    if watch:
        import tty, termios, select, os
        fd = sys.stdin.fileno()
        old_term = termios.tcgetattr(fd)
        win_idx = 0
        try:
            tty.setcbreak(fd)
            while True:
                print("\033[H\033[2J", end="")
                summary(days, win_idx)
                print(f"\n  {_DIM}Refreshing every {interval}s — ← → to switch graph window — Ctrl+C to quit{_R}")
                deadline = time.time() + interval
                while time.time() < deadline:
                    remaining = deadline - time.time()
                    r, _, _ = select.select([fd], [], [], max(0, remaining))
                    if not r:
                        break
                    ch = os.read(fd, 1)
                    if ch == b'\x1b':
                        r2, _, _ = select.select([fd], [], [], 0.05)
                        if r2:
                            ch2 = os.read(fd, 1)
                            if ch2 == b'[':
                                r3, _, _ = select.select([fd], [], [], 0.05)
                                if r3:
                                    ch3 = os.read(fd, 1)
                                    if ch3 == b'C':
                                        win_idx = min(win_idx + 1, len(GRAPH_WINDOWS) - 1)
                                        break
                                    elif ch3 == b'D':
                                        win_idx = max(win_idx - 1, 0)
                                        break
        except KeyboardInterrupt:
            pass
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_term)
    else:
        summary(days)
