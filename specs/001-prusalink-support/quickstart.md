# Quickstart: PrusaLink Printer Support

**Branch**: `001-prusalink-support` | **Date**: 2026-04-06

## What This Feature Does

Adds PrusaLink as a second supported printer service type in PrintGuard, alongside OctoPrint. Users with Prusa printers (MK4, MK3.9, MK3.5, MINI+, XL) running PrusaLink can connect them to PrintGuard for real-time monitoring and automatic failure response (pause/cancel).

## Architecture Overview

### Before (current state)

```
printer_routes.py → OctoPrintClient (hardcoded)
printer_utils.py  → OctoPrintClient (hardcoded, if/else on printer_type string)
```

### After (target state)

```
printer_routes.py → PrinterServiceFactory → BasePrinterService
printer_utils.py  → PrinterServiceFactory → BasePrinterService
                                              ├── OctoPrintClient
                                              └── PrusaLinkClient
```

## Key Files to Modify

| File | Change |
|------|--------|
| `printguard/models.py` | Add `PRUSALINK = "prusalink"` to `PrinterType` enum |
| `printguard/utils/printer_services/__init__.py` | Add `PrinterServiceFactory` and `BasePrinterService` |
| `printguard/utils/printer_services/octoprint.py` | Make `OctoPrintClient` extend `BasePrinterService` |
| `printguard/utils/printer_utils.py` | Replace hardcoded OctoPrint instantiation with factory |
| `printguard/routes/printer_routes.py` | Replace hardcoded OctoPrint instantiation with factory |

## Key Files to Create

| File | Purpose |
|------|---------|
| `printguard/utils/printer_services/base.py` | `BasePrinterService` ABC |
| `printguard/utils/printer_services/prusalink.py` | `PrusaLinkClient` implementation |

## No Files to Delete

Existing OctoPrint functionality is preserved.

## Implementation Order

1. **Create base abstraction** (`base.py`) — Define `BasePrinterService` ABC
2. **Refactor OctoPrintClient** — Extend `BasePrinterService`, no behavior changes
3. **Add factory** (`__init__.py`) — `PrinterServiceFactory.create()`
4. **Update consumers** — `printer_utils.py` and `printer_routes.py` use factory
5. **Add PrinterType enum value** — `PRUSALINK = "prusalink"` in `models.py`
6. **Implement PrusaLinkClient** (`prusalink.py`) — Full v1 API integration
7. **Update UI dropdown** — Add "PrusaLink" option to printer type selector in `templates/index.html`
8. **Tests** — Unit tests for PrusaLinkClient, integration tests for factory and routes

## Dependencies

No new Python packages required. Uses existing `requests` library.

## Testing Strategy

- **Unit tests**: Mock PrusaLink HTTP responses, verify `PrusaLinkClient` methods return correct `PrinterState`/`JobInfoResponse`/`PrinterTemperatures` models
- **Unit tests**: Verify `PrinterServiceFactory` returns correct client type
- **Integration tests**: Verify printer routes work with both printer types
- **Regression tests**: Verify all existing OctoPrint flows remain functional
