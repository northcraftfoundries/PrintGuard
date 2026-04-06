# Contract: PrusaLink API Integration

**Branch**: `001-prusalink-support` | **Date**: 2026-04-06

## Overview

Documents the external PrusaLink API endpoints consumed by the `PrusaLinkClient` implementation, including request/response formats and error handling.

## Authentication

All requests include the header:
```
X-Api-Key: <user-provided-api-key>
```

## Endpoints

### GET /api/version — Connection Validation

**Purpose**: Verify connection and API version support.

**Request**: No body.

**Response 200**:
```json
{
  "api": "2.0.0",
  "version": "0.7.0",
  "printer": "1.3.1",
  "text": "PrusaLink 0.7.0",
  "firmware": "5.1.0"
}
```

**Error responses**:
- `401 Unauthorized`: Invalid API key.
- Connection timeout/refused: Host unreachable.

**Validation rule**: `api` field >= `"2.0.0"` confirms v1 API support.

---

### GET /api/v1/status — Printer Status & Temperatures

**Purpose**: Get current printer state, temperatures, and optional job summary.

**Response 200**:
```json
{
  "printer": {
    "state": "PRINTING",
    "temp_nozzle": 214.9,
    "target_nozzle": 215.0,
    "temp_bed": 59.5,
    "target_bed": 60.0,
    "axis_x": 23.2,
    "axis_y": 24.3,
    "axis_z": 0.5,
    "flow": 95,
    "speed": 100,
    "fan_hotend": 420,
    "fan_print": 420
  },
  "job": {
    "id": 420,
    "progress": 42.0,
    "time_remaining": 520,
    "time_printing": 526
  }
}
```

**Notes**:
- `job` object is present only during an active print; may be absent or null when idle.
- `printer.state` values: `IDLE`, `BUSY`, `PRINTING`, `PAUSED`, `FINISHED`, `STOPPED`, `ERROR`, `ATTENTION`, `READY`.
- For Prusa XL: `temp_nozzle`/`target_nozzle` reflect the active tool head only.

---

### GET /api/v1/job — Job Details

**Purpose**: Get detailed information about the current print job.

**Response 200** (job active):
```json
{
  "id": 420,
  "state": "PRINTING",
  "progress": 42.0,
  "time_remaining": 520,
  "time_printing": 526,
  "file": {
    "name": "SPICE~1.gco",
    "display_name": "Spice_Harvester_0.3mm_PLA_MK3S_12m.gcode",
    "path": "/usb/SPICE~1.gco",
    "size": 2393142,
    "m_timestamp": 1648042843
  }
}
```

**Response 204** (no job): Empty body. Client must treat this as "no active job" (not an error).

---

### PUT /api/v1/job/{id}/pause — Pause Job

**Purpose**: Pause an active print job.

**Request**: No body. `{id}` is the numeric job ID from the job endpoint.

**Response 204**: Success (no body).

**Error responses**:
- `404 Not Found`: Invalid job ID.
- `409 Conflict`: Job not in a pauseable state.

---

### PUT /api/v1/job/{id}/resume — Resume Job

**Purpose**: Resume a paused print job.

**Request**: No body.

**Response 204**: Success.

**Error responses**: Same as pause.

---

### DELETE /api/v1/job/{id} — Cancel Job

**Purpose**: Cancel/stop an active print job.

**Request**: No body. `{id}` is the numeric job ID.

**Response 204**: Success.

**Error responses**:
- `404 Not Found`: Invalid job ID.
- `409 Conflict`: Job not in a cancellable state.

## Error Handling Summary

| HTTP Status | Meaning | Client Action |
|-------------|---------|---------------|
| 200 | Success with body | Parse response |
| 204 | Success, no body | Treat as success / no active job |
| 401 | Unauthorized | Report auth failure to user |
| 404 | Not found (bad job ID) | Log warning, no retry |
| 409 | Conflict (invalid state) | Log, treat as no-op |
| 5xx | Server error | Log, retry on next poll cycle |
| Timeout | Connection timeout | Log warning, retry on next poll cycle |
