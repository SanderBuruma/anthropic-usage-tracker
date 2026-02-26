# Anthropic Usage Tracker

## What This Is

A local Python tool for passively tracking and visualizing Anthropic API token usage
and costs. It intercepts API calls transparently via a local HTTP proxy (`proxy.py`)
or an explicit Python wrapper, logs usage events to SQLite, and renders colored
terminal dashboards with per-model breakdowns and hourly bar graphs (`tracker.py`).

## Core Value

Anyone — including future-me — can clone this repo and have passive usage tracking
running in minutes, with no changes to their existing API calls.

## Requirements

### Validated

<!-- Shipped and confirmed valuable — the tracker itself already exists. -->

- ✓ Proxy mode (`proxy.py`) — transparent HTTP proxy on port 8888 that intercepts
  and logs usage without modifying API responses — existing
- ✓ Wrapper mode (`tracker.create()`) — drop-in Python wrapper for instrumented calls — existing
- ✓ SQLite storage (`usage.db`) — append-only log of usage events with model, tokens,
  timestamps — existing
- ✓ CLI dashboard (`tracker.py`) — colored terminal table of per-model usage/cost
  summaries across configurable time windows — existing
- ✓ Watch mode — auto-refreshing display (default 1s), interactive arrow key window
  switching for hourly bar graph — existing
- ✓ Recent activity block — quick-glance breakdowns for 1h/6h/24h/3d/7d windows — existing
- ✓ systemd service (`install.sh`) — installs proxy as a user service that starts on
  login — existing

### Active

<!-- Writing the documentation deliverable. -->

- [ ] README.md — installation steps, proxy setup, wrapper usage, dashboard usage,
  configuration reference, suitable for GitHub public + personal reference

### Out of Scope

- New tracker features — this project scope is documentation only
- Cache hit tracking — known gap, future work after README is done
- Pricing config file — hardcoded rates are fine for now

## Context

This is a personal developer tool built for solo use. The existing code has no tests
and minimal error handling by design (fail-open to preserve API call transparency).
The codebase map is in `.planning/codebase/` for reference during README authoring.

Key implementation details for the README:
- Python 3.6+ required; FastAPI + uvicorn + httpx + anthropic SDK as dependencies
- `ANTHROPIC_BASE_URL=http://localhost:8888` is the env var to redirect traffic
- DB stored at `usage.db` in the working directory
- Proxy bound to `127.0.0.1:8888` only (not externally exposed)
- Unknown models show `$0.00*` — user must add to `PRICING` dict in `tracker.py`

## Constraints

- **Language**: Python only — no new languages
- **Scope**: README.md only — no code changes
- **Audience**: Dual (personal + GitHub public) — must be clear without being bloated

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Document before adding features | README gap means tool is undiscoverable | — Pending |

---
*Last updated: 2026-02-26 after initialization*
