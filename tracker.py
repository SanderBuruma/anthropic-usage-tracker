import sqlite3
import anthropic
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime

DB_PATH = Path(__file__).parent / "usage.db"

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
    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    response = client.messages.create(**kwargs)
    with _db() as conn:
        conn.execute(
            "INSERT INTO usage (ts, model, input_tokens, output_tokens) VALUES (?, ?, ?, ?)",
            (datetime.utcnow().isoformat(), kwargs["model"],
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
        print(f"No usage recorded in the last {days} days.")
        return

    print(f"\nUsage last {days} days:\n")
    print(f"{'Model':<30} {'Calls':>6} {'Input':>10} {'Output':>10} {'Cost (USD)':>12}")
    print("-" * 72)
    total = 0.0
    for model, inp, out, calls in rows:
        c = _cost(model, inp, out)
        total += c
        unknown = " *" if model not in PRICING else ""
        print(f"{model:<30} {calls:>6} {inp:>10,} {out:>10,} ${c:>11.4f}{unknown}")
    print("-" * 72)
    print(f"{'TOTAL':<30} {'':>6} {'':>10} {'':>10} ${total:>11.4f}")
    if any(row[0] not in PRICING for row in rows):
        print("\n  * Pricing unknown for this model — cost shown as $0.00")

if __name__ == "__main__":
    import sys
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    summary(days)
