# Implementation Plan: PrusaLink Printer Support

**Branch**: `001-prusalink-support` | **Date**: 2026-04-06 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-prusalink-support/spec.md`

## Summary

Add PrusaLink as a second supported printer service in PrintGuard, enabling users with Prusa printers (MK4, MK3.9, MK3.5, MINI+, XL) to connect via PrusaLink for real-time monitoring and automatic failure response. The implementation introduces a printer service abstraction layer (ABC + factory pattern) following the existing `InferenceEngine` pattern, then adds a `PrusaLinkClient` that integrates with PrusaLink's v1 API (`/api/v1/*`) using `X-Api-Key` header authentication.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.116.1, requests (existing), Pydantic (existing)
**Storage**: JSON config files (existing `config.json` mechanism)
**Testing**: No test framework currently in place; will use pytest
**Target Platform**: Linux (amd64, arm64, arm/v7) — edge devices including Raspberry Pi 4
**Project Type**: Web service (FastAPI + Jinja2 templates)
**Performance Goals**: API responses ≤ 100ms p95; polling must not block the FastAPI event loop
**Constraints**: ≤ 256MB resident memory per active printer stream; must run on Raspberry Pi 4 class hardware
**Scale/Scope**: 1–4 simultaneous printer streams

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Pre-Phase 0 Check

| Principle | Gate | Status | Notes |
|-----------|------|--------|-------|
| I. Code Quality | Type annotations on public interfaces | PASS | All new classes will have full type annotations |
| I. Code Quality | ruff lint/format compliance | PASS | Will follow existing code style |
| II. Code Clarity | Descriptive, domain-aligned names | PASS | `BasePrinterService`, `PrusaLinkClient`, `PrinterServiceFactory` |
| II. Code Clarity | No speculative abstractions (YAGNI) | PASS | Abstraction justified by 2 concrete implementations + constitution mandate |
| III. Testing | Test-first (red-green-refactor) | PASS | Tests will be written before implementation |
| III. Testing | Unit + integration coverage | PASS | Plan includes unit tests for client, integration tests for routes |
| IV. UX Consistency | Consistent JSON envelope | PASS | Existing routes use `{"success": bool}` pattern; will maintain |
| IV. UX Consistency | State updates within 500ms | PASS | Uses existing SSE polling mechanism |
| V. Performance | ≤ 100ms p95 API latency | PASS | PrusaLink calls are async-compatible via existing polling pattern |
| V. Performance | No event loop blocking | PASS | Synchronous `requests` calls run in existing polling task pattern |
| API Standards | Abstraction interface for integrations | PASS | `BasePrinterService` ABC satisfies this requirement |
| API Standards | Health-check and graceful degradation | PASS | Connection validation via `/api/version`; error handling in all methods |

### Post-Phase 1 Check

| Principle | Gate | Status | Notes |
|-----------|------|--------|-------|
| I. Code Quality | No duplicated patterns (3+ rule) | PASS | Factory eliminates type-checking duplication |
| II. Code Clarity | Functions ≤ 40 lines | PASS | PrusaLinkClient methods are simple HTTP call + model mapping |
| III. Testing | Coverage non-regression | PASS | Adding tests to previously untested code improves coverage |
| IV. UX Consistency | Dashboard consistent across printer types | PASS | State normalization in data model ensures identical UI behavior |
| V. Performance | ≤ 256MB per stream | PASS | No new memory-intensive structures; client is stateless |

## Project Structure

### Documentation (this feature)

```text
specs/001-prusalink-support/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0: API research and decisions
├── data-model.md        # Phase 1: Entity definitions and mappings
├── quickstart.md        # Phase 1: Implementation overview
├── contracts/
│   ├── printer-service-interface.md  # BasePrinterService contract
│   └── prusalink-api.md             # PrusaLink API endpoint contract
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
printguard/
├── models.py                              # Modified: Add PRUSALINK to PrinterType enum
├── routes/
│   └── printer_routes.py                  # Modified: Use factory instead of hardcoded OctoPrint
├── utils/
│   ├── printer_utils.py                   # Modified: Use factory instead of hardcoded OctoPrint
│   └── printer_services/
│       ├── __init__.py                    # Modified: Add PrinterServiceFactory
│       ├── base.py                        # New: BasePrinterService ABC
│       ├── octoprint.py                   # Modified: Extend BasePrinterService
│       └── prusalink.py                   # New: PrusaLinkClient implementation
├── templates/
│   └── index.html                         # Modified: Add PrusaLink to printer type dropdown
└── static/
    └── js/
        └── index.js                       # Modified: Handle PrusaLink printer type in UI (if needed)

tests/
├── unit/
│   ├── test_prusalink_client.py           # New: PrusaLinkClient unit tests
│   ├── test_octoprint_client.py           # New: OctoPrintClient unit tests (regression)
│   └── test_printer_service_factory.py    # New: Factory unit tests
└── integration/
    └── test_printer_routes.py             # New: Route integration tests for both types
```

**Structure Decision**: Follows existing single-project layout. New files are added within the existing `printer_services/` package. Test directory created at repo root following Python conventions.

## Complexity Tracking

No constitution violations to justify. The printer service abstraction is mandated by the constitution's API & Integration Standards and is warranted by having two concrete implementations.
