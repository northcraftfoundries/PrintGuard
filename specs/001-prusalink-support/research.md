# Research: PrusaLink Printer Support

**Branch**: `001-prusalink-support` | **Date**: 2026-04-06

## R1: PrusaLink API Structure & Endpoints

**Decision**: Use the PrusaLink v1 API (`/api/v1/*`) as the primary integration target, with the legacy OctoPrint-compatible API (`/api/*`) as reference only.

**Rationale**: The v1 API is the modern, documented API supported across all target printer models. It provides cleaner response structures with explicit state enums. The legacy API mimics OctoPrint's format but is less reliable and not guaranteed to be maintained long-term.

**Alternatives considered**:
- Legacy OctoPrint-compatible API: Would simplify implementation by reusing OctoPrint client logic, but response structures differ subtly (e.g., `link_state` vs `state` field naming) and the legacy API is not the recommended path.
- Prusa Connect cloud API: Out of scope per spec; would add cloud dependency.

### Key Endpoints

| Purpose | Endpoint | Method | Notes |
|---------|----------|--------|-------|
| Connection validation | `/api/version` | GET | Lightest endpoint; returns firmware/API version |
| Printer status + temps | `/api/v1/status` | GET | Combined status, temps, and job summary |
| Job details | `/api/v1/job` | GET | Returns 204 No Content when idle |
| Pause job | `/api/v1/job/{id}/pause` | PUT | Requires job ID from job endpoint |
| Resume job | `/api/v1/job/{id}/resume` | PUT | Requires job ID |
| Cancel job | `/api/v1/job/{id}` | DELETE | Requires job ID |

## R2: Authentication Method

**Decision**: Use `X-Api-Key` header authentication with the user-provided API key.

**Rationale**: Per clarification, API key header is the chosen method. It is simpler (no Digest challenge/response), matches the existing OctoPrint config model (base URL + API key), and is supported by all PrusaLink firmware versions alongside Digest auth. The firmware checks for either Digest auth or X-Api-Key on every request.

**Alternatives considered**:
- HTTP Digest Auth: Primary method for Buddy firmware (username hardcoded as `"maker"`, password = API key). Has a known bug in Buddy firmware where `algorithm` field handling is incorrect when `qop` is absent. Adds implementation complexity (digest challenge, workaround class) for no user-facing benefit.
- Both methods: Would add complexity without clear value since X-Api-Key works universally.

## R3: Response Handling Quirks

**Decision**: Handle PrusaLink-specific response patterns explicitly in the client.

**Rationale**: PrusaLink v1 API has several behavioral differences from OctoPrint:

1. **204 No Content on idle**: `GET /api/v1/job` returns 204 with no body when no job is active (OctoPrint returns 200 with a state of "Operational"). The client must handle this gracefully.
2. **Job ID required for control**: Pause and cancel operations require the job ID from the job endpoint (OctoPrint uses a single `/api/job` POST endpoint with command payloads).
3. **State enum values differ**: PrusaLink uses `PRINTING`, `PAUSED`, `IDLE`, `FINISHED`, `STOPPED`, `ERROR`, `ATTENTION`, `READY`, `BUSY`. OctoPrint uses `Printing`, `Paused`, `Operational`, etc.
4. **Temperature format differs**: PrusaLink v1 returns flat fields (`temp_nozzle`, `target_nozzle`, `temp_bed`, `target_bed`) instead of OctoPrint's nested `tool0`/`bed` structure.
5. **Prusa XL multi-tool**: The API reports only the active tool head's temperature as `temp_nozzle`/`target_nozzle` (singular values, not arrays). This aligns with the clarified decision to show only active tool head temperature.

**Alternatives considered**: None -- these are factual API behaviors that must be handled.

## R4: Printer Service Abstraction Pattern

**Decision**: Introduce a base printer service class (ABC) following the existing `InferenceEngine` pattern in the codebase, and refactor OctoPrint + add PrusaLink as concrete implementations behind a factory.

**Rationale**: The codebase already uses this exact pattern for inference engines (`InferenceEngine` ABC + `UniversalInferenceEngine` factory in `inference_engine.py`). Applying the same pattern to printer services:
- Eliminates the hardcoded `if printer_config['printer_type'] == 'octoprint'` checks
- Makes adding future printer types trivial
- Aligns with the constitution's requirement for abstraction interfaces on integration points
- Keeps the detection pipeline and routes printer-type-agnostic

**Alternatives considered**:
- Direct `if/elif` branching: Simpler short-term, but violates the constitution's API & Integration Standards ("implemented behind an abstraction interface") and would require modifying multiple files for each new printer type.

## R5: Connection Validation Strategy

**Decision**: Use `GET /api/version` to validate PrusaLink connections.

**Rationale**: This is the lightest PrusaLink endpoint, always available, and used by both Home Assistant and the `pyprusalink` library for connection validation. It returns API version info that can confirm v1 API support (`api >= "2.0.0"`). Returns 401 Unauthorized on bad credentials, providing clear auth validation.

**Alternatives considered**:
- `GET /api/v1/status`: Heavier (returns full printer state), but would also work. Unnecessary overhead for a validation check.
- `GET /api/v1/job`: Returns 204 when idle which complicates validation logic.

## R6: Model Compatibility Matrix

**Decision**: Target all PrusaLink-capable models with a minimum API version check.

| Model | PrusaLink Location | API Version | Auth Support |
|-------|-------------------|-------------|--------------|
| MK4/S, MK3.9/S, MK3.5/S | Built into firmware (Buddy board) | >= 2.0.0 | Digest + X-Api-Key |
| MINI+ | Built into firmware (Buddy board) | >= 2.0.0 | Digest + X-Api-Key |
| XL | Built into firmware (Buddy board) | >= 2.0.0 | Digest + X-Api-Key |
| MK3/S/+, MK2.5/S | Raspberry Pi (separate process) | Varies (>= 0.7.2 for v1) | X-Api-Key (primary) |

**Rationale**: All target models support the X-Api-Key header and the v1 API. The connection validation via `/api/version` confirms v1 API availability. Models running on Raspberry Pi (MK3/MK2.5) may report an older `api` version but still support v1 endpoints if the PrusaLink server is >= 0.7.2.

## R7: No New Dependencies Required

**Decision**: No new Python packages are needed for PrusaLink integration.

**Rationale**: The existing `requests` library (used by OctoPrintClient) is sufficient for all PrusaLink API calls. The X-Api-Key header authentication requires no additional auth libraries. If HTTP Digest were needed, `requests` supports it natively via `requests.auth.HTTPDigestAuth`, but this is not in scope per the clarification decision.
