# Requirements: Anthropic Usage Tracker

**Defined:** 2026-02-26
**Core Value:** Anyone can clone this repo and have passive usage tracking running in
minutes, with no changes to their existing API calls.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Documentation

- [x] **DOC-01**: README covers what the project is and why someone would use it
- [x] **DOC-02**: README covers prerequisites and installation (Python 3.6+, pip, venv)
- [x] **DOC-03**: README covers proxy mode setup — systemd install and ANTHROPIC_BASE_URL env var
- [x] **DOC-04**: README covers wrapper mode — how to import tracker and call tracker.create()
- [x] **DOC-05**: README covers dashboard usage — CLI args (days, --watch, --once, --interval)
- [x] **DOC-06**: README covers configuration — ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, adding models to PRICING
- [x] **DOC-07**: README includes example output of the dashboard

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Documentation

- **DOC-08**: Document cache hit tracking (blocked on feature not existing yet)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| API reference docs | Small tool; inline examples in README suffice |
| Contributing guide | Solo project |
| New tracker features | This scope is documentation only |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DOC-01 | Phase 1 | Complete |
| DOC-02 | Phase 1 | Complete |
| DOC-03 | Phase 1 | Complete |
| DOC-04 | Phase 1 | Complete |
| DOC-05 | Phase 1 | Complete |
| DOC-06 | Phase 1 | Complete |
| DOC-07 | Phase 1 | Complete |

**Coverage:**
- v1 requirements: 7 total
- Mapped to phases: 7
- Unmapped: 0 ✓

---
*Requirements defined: 2026-02-26*
*Last updated: 2026-02-26 after initial definition*
