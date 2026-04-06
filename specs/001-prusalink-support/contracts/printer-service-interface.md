# Contract: Printer Service Interface

**Branch**: `001-prusalink-support` | **Date**: 2026-04-06

## Overview

Defines the abstract interface that all printer service implementations (OctoPrint, PrusaLink, future types) must satisfy. This contract ensures the rest of the application (routes, polling, detection) can work with any printer type without type-specific branching.

## Interface: BasePrinterService

### Constructor

```
BasePrinterService(base_url: str, api_key: str)
```

All implementations accept the same connection parameters.

### Methods

#### `get_job_info() -> JobInfoResponse`

Returns current print job information.

- **When printing**: Returns populated `JobInfoResponse` with job dict, progress, and state.
- **When idle**: Returns `JobInfoResponse` with state indicating idle/operational, progress may be None.
- **On connection error**: Raises `requests.RequestException` or subclass.
- **On auth failure**: Raises `requests.HTTPError` with 401 status.

#### `cancel_job() -> None`

Cancels the active print job.

- **When printing**: Sends cancel command, returns on success.
- **When not printing**: Returns silently (no-op) or raises `requests.HTTPError` with 409.
- **On connection error**: Raises `requests.RequestException`.

#### `pause_job() -> None`

Pauses the active print job.

- **When printing**: Sends pause command, returns on success.
- **When not printing**: Returns silently (no-op) or raises `requests.HTTPError` with 409.
- **On connection error**: Raises `requests.RequestException`.

#### `get_printer_temperatures() -> Dict[str, TemperatureReading]`

Returns raw temperature readings keyed by component name.

- **Return format**: `{"tool0": TemperatureReading, "bed": TemperatureReading}`
- **When unavailable**: Returns empty dict `{}`.
- **On connection error**: Raises `requests.RequestException` or returns `{}`.

#### `nozzle_and_bed_temps() -> Dict[str, float]`

Returns simplified temperature dict with fixed keys.

- **Return format**: `{"nozzle_actual": float, "nozzle_target": float, "bed_actual": float, "bed_target": float}`
- **When unavailable**: Returns all values as `0.0`.

#### `get_printer_state() -> PrinterState`

Returns comprehensive printer state combining job info and temperatures.

- **Always returns**: A `PrinterState` object (never raises for normal operation).
- **On partial failure**: `jobInfoResponse` may be None if job retrieval fails; temperatures still included if available.

## Factory: PrinterServiceFactory

### `create(printer_type: str, base_url: str, api_key: str) -> BasePrinterService`

Creates the appropriate client based on printer type.

- **Input `"octoprint"`**: Returns `OctoPrintClient` instance.
- **Input `"prusalink"`**: Returns `PrusaLinkClient` instance.
- **Unknown type**: Raises `ValueError`.

## Behavioral Contract

1. All implementations normalize their state strings to the dashboard-expected format (`Printing`, `Paused`, `Operational`, `Error`).
2. All implementations use `requests` with a 10-second timeout on all HTTP calls.
3. All implementations are safe to call from both sync and async contexts (they use synchronous `requests` internally, called from async code via the existing polling pattern).
4. Temperature readings always use the same key names (`tool0`, `bed`) regardless of the underlying API format.
