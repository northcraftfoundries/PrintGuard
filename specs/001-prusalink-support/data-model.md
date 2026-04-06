# Data Model: PrusaLink Printer Support

**Branch**: `001-prusalink-support` | **Date**: 2026-04-06

## Entity Changes

### PrinterType (Enum) — Modified

Existing enum extended with a new member.

| Value | Description | Status |
|-------|-------------|--------|
| `octoprint` | OctoPrint printer service | Existing |
| `prusalink` | PrusaLink printer service | **New** |

### PrinterConfig / PrinterConfigRequest (BaseModel) — Unchanged

The existing model is sufficient for PrusaLink. Both printer types use the same configuration fields:

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | User-assigned printer name |
| `printer_type` | `PrinterType` | `"octoprint"` or `"prusalink"` |
| `camera_uuid` | `str` | UUID of the linked camera |
| `base_url` | `str` | Base URL of the printer service (e.g., `http://192.168.1.50`) |
| `api_key` | `str` | API key for authentication |

### PrinterState (BaseModel) — Unchanged

The unified printer state model works for both printer types:

| Field | Type | Description |
|-------|------|-------------|
| `jobInfoResponse` | `Optional[JobInfoResponse]` | Job info (None if no job or retrieval failed) |
| `temperatureReading` | `Optional[PrinterTemperatures]` | Nozzle and bed temperatures |

### JobInfoResponse (BaseModel) — Unchanged

| Field | Type | Description |
|-------|------|-------------|
| `job` | `Dict` | Job details (file info, etc.) |
| `progress` | `Optional[Progress]` | Completion, print time, time remaining |
| `state` | `str` | Printer state string |
| `error` | `Optional[str]` | Error message if applicable |

**Note**: The PrusaLink client is responsible for mapping PrusaLink's v1 response format into this model. State values from PrusaLink (`PRINTING`, `PAUSED`, `IDLE`, etc.) will be normalized to match the OctoPrint conventions (`Printing`, `Paused`, `Operational`, etc.) used by the dashboard.

### PrinterTemperatures (BaseModel) — Unchanged

| Field | Type | Description |
|-------|------|-------------|
| `nozzle_actual` | `Optional[float]` | Current nozzle temperature |
| `nozzle_target` | `Optional[float]` | Target nozzle temperature |
| `bed_actual` | `Optional[float]` | Current bed temperature |
| `bed_target` | `Optional[float]` | Target bed temperature |

**Note**: For multi-tool Prusa XL printers, `nozzle_actual`/`nozzle_target` represent the active tool head only (per clarification decision).

### Progress (BaseModel) — Unchanged

| Field | Type | Description |
|-------|------|-------------|
| `completion` | `Optional[float]` | Completion percentage (0.0–100.0) |
| `filepos` | `Optional[int]` | File position in bytes |
| `printTime` | `Optional[int]` | Elapsed print time in seconds |
| `printTimeLeft` | `Optional[int]` | Estimated remaining time in seconds |

## New Abstractions

### BasePrinterService (ABC) — New

Abstract base class defining the printer service interface. All printer service implementations must implement these methods.

| Method | Returns | Description |
|--------|---------|-------------|
| `get_job_info()` | `JobInfoResponse` | Get current job info |
| `cancel_job()` | `None` | Cancel active print |
| `pause_job()` | `None` | Pause active print |
| `get_printer_temperatures()` | `Dict[str, TemperatureReading]` | Get raw temperature readings |
| `nozzle_and_bed_temps()` | `Dict[str, float]` | Get simplified temp readings |
| `get_printer_state()` | `PrinterState` | Get comprehensive printer state |

### PrinterServiceFactory — New

Factory that creates the appropriate printer service client based on `printer_type`.

| Input | Output |
|-------|--------|
| `printer_type="octoprint"`, `base_url`, `api_key` | `OctoPrintClient` instance |
| `printer_type="prusalink"`, `base_url`, `api_key` | `PrusaLinkClient` instance |

## State Mapping: PrusaLink v1 → PrintGuard Models

### Temperature Mapping

| PrusaLink v1 field | PrinterTemperatures field |
|--------------------|--------------------------|
| `printer.temp_nozzle` | `nozzle_actual` |
| `printer.target_nozzle` | `nozzle_target` |
| `printer.temp_bed` | `bed_actual` |
| `printer.target_bed` | `bed_target` |

### State Mapping

| PrusaLink v1 state | Normalized state (for dashboard) |
|--------------------|----------------------------------|
| `PRINTING` | `Printing` |
| `PAUSED` | `Paused` |
| `IDLE` | `Operational` |
| `FINISHED` | `Operational` |
| `STOPPED` | `Operational` |
| `READY` | `Operational` |
| `BUSY` | `Operational` |
| `ERROR` | `Error` |
| `ATTENTION` | `Error` |

### Job Info Mapping (when job active)

| PrusaLink v1 field | Progress field |
|--------------------|----------------|
| `job.progress` | `completion` |
| `job.time_printing` | `printTime` |
| `job.time_remaining` | `printTimeLeft` |
| (not available) | `filepos` (set to None) |

### File Info Mapping

| PrusaLink v1 field | JobInfoResponse.job["file"] field |
|--------------------|-----------------------------------|
| `file.display_name` (fallback: `file.name`) | `name` |
| `file.path` | `origin` |
| `file.size` | `size` |
| `file.m_timestamp` | `date` |
