# ROADMAP: Anthropic Usage Tracker

**Project:** Anthropic Usage Tracker
**Scope:** v1 Release (README Documentation)
**Depth:** Quick
**Coverage:** 7/7 requirements mapped ✓

---

## Phases

- [x] **Phase 1: README Documentation** - Write comprehensive README covering installation, proxy mode, wrapper mode, dashboard usage, and configuration

---

## Phase Details

### Phase 1: README Documentation

**Goal:** Users can clone the repository, understand the project's value, install dependencies, set up either proxy mode or wrapper mode, and use the dashboard with confidence.

**Depends on:** Nothing (foundation phase)

**Requirements:** DOC-01, DOC-02, DOC-03, DOC-04, DOC-05, DOC-06, DOC-07

**Success Criteria** (what must be TRUE when phase completes):

1. User reads README and understands what the tracker does (passive API monitoring), why they'd use it (no code changes required), and how it works (proxy + SQLite + dashboard)
   - Supports: DOC-01

2. User can follow step-by-step installation instructions to create a Python virtual environment and install all dependencies (FastAPI, uvicorn, httpx, anthropic SDK)
   - Supports: DOC-02

3. User can set up proxy mode by running `install.sh`, configuring systemd service, and activating via `ANTHROPIC_BASE_URL=http://localhost:8888` environment variable
   - Supports: DOC-03

4. User can set up wrapper mode by importing `tracker.create()` in their Python code and logging usage events without modifying existing API call patterns
   - Supports: DOC-04

5. User can run the dashboard CLI with different flags (`--days`, `--watch`, `--once`, `--interval`), navigate watch mode with arrow keys, and interpret per-model summaries and hourly bar graphs
   - Supports: DOC-05

6. User can configure the tracker by setting `ANTHROPIC_API_KEY` and `ANTHROPIC_BASE_URL` environment variables, and add unknown models to the `PRICING` dictionary
   - Supports: DOC-06

7. User sees concrete example output showing what the dashboard looks like with real-world usage data (table format, hourly graphs, per-model costs)
   - Supports: DOC-07

**Plans:** 1/1 plans complete

| Plan | Objective |
|------|-----------|
| 01-01 | Write comprehensive README.md covering all 7 v1 requirements |

---

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. README Documentation | 1/1 | Complete   | 2026-02-27 |

---

*Roadmap finalized: 2026-02-27*
