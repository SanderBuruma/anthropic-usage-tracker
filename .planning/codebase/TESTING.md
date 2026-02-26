# Testing Patterns

**Analysis Date:** 2026-02-26

## Test Strategy

**Approach:** Integration testing via Multipass VM, no unit test framework

**Framework:** Not detected
- No pytest, unittest, or similar dependency in `requirements.txt`
- No test discovery configuration

**Run Commands:**
```bash
./venv/bin/python tracker.py          # Manual verification of summary output
./venv/bin/python tracker.py 7        # Verify different time windows
./venv/bin/python proxy.py            # Manual start + visual inspection
./test-multipass.sh                   # Full VM integration test
```

## Test File Organization

**Location:** `/home/sanderburuma/Projects/anthropic-usage-tracker/test-multipass.sh`

**Scope:** Integration testing via Ubuntu VM launched with Multipass

**Architecture:**
- Launches isolated VM (ephemeral, cleaned up via trap)
- Transfers project files to VM
- Runs install.sh twice to verify idempotency
- Checks systemd service activation and port binding
- Validates fresh install and re-run scenarios

## Test Structure

**File:** `test-multipass.sh` (lines 1-89)

**Setup phase:**
```bash
VM_NAME="tracker-test-$(date +%s)"    # Unique VM per test run
multipass launch --name "$VM_NAME"    # Create isolated test environment
multipass exec "$VM_NAME" -- sudo apt-get install -y -qq python3-venv python3-pip
```

**Helper function:**
```bash
vm_exec() {
    multipass exec "$VM_NAME" -- bash -c "
        export HOME=/home/ubuntu
        export XDG_RUNTIME_DIR=$XDG_DIR
        export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_DIR/bus
        $*
    "
}
```

**Cleanup:**
```bash
cleanup() {
    multipass delete "$VM_NAME" --purge  # Always remove VM, even on failure
}
trap cleanup EXIT  # Ensures cleanup runs
```

## Test Passes

**PASS 1: Fresh install**
- Transfers: `install.sh`, `proxy.py`, `tracker.py`, `requirements.txt`
- Executes: `bash install.sh`
- Validates:
  - Service starts (systemctl --user status)
  - Port 8888 is listening (ss -tlnp check)

**PASS 2: Idempotency**
- Re-runs: `bash install.sh`
- Validates:
  - Service remains active after re-run
  - No conflicts or errors on second execution

## Assertions

**Validation checks:**
```bash
systemctl --user status anthropic-proxy --no-pager    # Service status output
ss -tlnp | grep ':8888'                               # Port binding check
systemctl --user is-active anthropic-proxy            # Boolean check: active or not
```

**Error handling:**
- Script exits on first error (`set -e`) unless explicitly allowed
- Multipass prerequisite validated: `command -v multipass &>/dev/null`
- Systemd user session waits up to 10 seconds before failing (lines 35-41)

## What Is NOT Tested

**Unit testing gaps:**
- No isolated tests for `_cost()` calculation logic
- No tests for `_hourly_graph()` rendering (visual output)
- No tests for database schema and SQL queries
- No tests for streaming response parsing in proxy
- No tests for ANSI color output correctness

**Functional testing gaps:**
- No actual API calls to Anthropic (would require valid key in CI)
- No mocked API responses to verify tracking behavior
- No verification of usage.db content after calls
- No tests for edge cases: unknown models, malformed JSON, connection timeouts

**Manual verification required:**
- Output formatting (table alignment, color codes)
- Database persistence across multiple calls
- Proxy transparently forwards responses
- Watch mode keyboard input handling (← → arrow keys, Ctrl+C)

## Integration Testing Characteristics

**Multipass Approach (test-multipass.sh):**
- Tests entire deployment (install script, systemd service)
- Validates OS-level integration (systemd user session, port binding)
- High cost (VM creation/deletion per run)
- Good for smoke testing but not fast iteration

**Manual Testing:**
- Developer runs `./venv/bin/python tracker.py` and inspects output
- Developer sets `ANTHROPIC_BASE_URL=http://localhost:8888` and tests with Claude Code
- Requires actual API key and API call budget

## Test Data

**Fixtures:** None explicit
- Tests use real database: `usage.db`
- On first run, schema is created by `_init_db()`
- Multipass test transfers files fresh each time

**Teardown:**
- Multipass VM deleted automatically (trap cleanup EXIT)
- No database reset between test passes
- To reset manually: delete `usage.db` before running tracker.py

## Coverage Assessment

**Coverage Status:** Not measured
- No coverage tool configured
- No coverage target specified

**Estimated coverage (by code path):**
- `_db()` context manager: tested via integration (used in both modes)
- `create()` wrapper: tested manually when used from Python scripts
- `summary()` output: tested by running tracker.py directly
- `_hourly_graph()`: tested by running tracker.py with graph output
- `proxy()` FastAPI route: tested by making requests through proxy
- Streaming path: tested by streaming requests to proxy

**Untested code paths:**
- Error branches in JSON parsing (silent except clauses)
- Edge cases in graph rendering (zero values, single bucket)
- Watch mode with no input (timeout path tested, input handling not)
- Unknown model pricing fallback (no tests verify $0.00 behavior)

---

*Testing analysis: 2026-02-26*
