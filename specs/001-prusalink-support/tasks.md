# Tasks: PrusaLink Printer Support

**Input**: Design documents from `/specs/001-prusalink-support/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in spec. Test tasks omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Project initialization — no new dependencies or project structure changes required.

- [ ] T001 Add `PRUSALINK = "prusalink"` to `PrinterType` enum in `printguard/models.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Introduce printer service abstraction layer and refactor existing code to use it. MUST be complete before any user story implementation.

**Warning**: No user story work can begin until this phase is complete.

- [ ] T002 Create `BasePrinterService` ABC in `printguard/utils/printer_services/base.py` with abstract methods: `get_job_info()`, `cancel_job()`, `pause_job()`, `get_printer_temperatures()`, `nozzle_and_bed_temps()`, `get_printer_state()` — per `contracts/printer-service-interface.md`
- [ ] T003 Refactor `OctoPrintClient` in `printguard/utils/printer_services/octoprint.py` to extend `BasePrinterService` — no behavior changes, only add inheritance
- [ ] T004 Implement `PrinterServiceFactory.create()` in `printguard/utils/printer_services/__init__.py` that returns the correct client based on `printer_type` string — per `contracts/printer-service-interface.md`
- [ ] T005 Update `start_printer_state_polling()` in `printguard/utils/printer_utils.py` to use `PrinterServiceFactory.create()` instead of hardcoded `OctoPrintClient` instantiation (line 111-114)
- [ ] T006 Update `suspend_print_job()` in `printguard/utils/printer_utils.py` to use `PrinterServiceFactory.create()` instead of hardcoded `if printer_config['printer_type'] == 'octoprint'` check (line 131)
- [ ] T007 Update `add_printer_ep()` in `printguard/routes/printer_routes.py` to use `PrinterServiceFactory.create()` instead of hardcoded `OctoPrintClient` instantiation (line 29)

**Checkpoint**: All existing OctoPrint functionality must still work identically. Factory pattern is in place. No PrusaLink-specific code yet.

---

## Phase 3: User Story 1 — Connect a Prusa Printer via PrusaLink (Priority: P1) MVP

**Goal**: Users can select PrusaLink as printer type, enter connection details, and validate the connection.

**Independent Test**: Configure a PrusaLink printer (or mock endpoint), enter URL + API key in UI, verify connection validates and printer is linked to camera.

### Implementation for User Story 1

- [ ] T008 [US1] Implement `PrusaLinkClient.__init__()` and `validate_connection()` in `printguard/utils/printer_services/prusalink.py` — constructor takes `base_url` and `api_key`, sets up `X-Api-Key` header; `validate_connection()` calls `GET /api/version` and checks `api >= "2.0.0"` per `contracts/prusalink-api.md`
- [ ] T009 [US1] Implement stub methods in `PrusaLinkClient` for `get_job_info()`, `cancel_job()`, `pause_job()`, `get_printer_temperatures()`, `nozzle_and_bed_temps()`, `get_printer_state()` in `printguard/utils/printer_services/prusalink.py` — return safe defaults (empty state, no-op) so the class satisfies `BasePrinterService` contract
- [ ] T010 [US1] Register `PrusaLinkClient` in `PrinterServiceFactory.create()` in `printguard/utils/printer_services/__init__.py` for `printer_type="prusalink"`
- [ ] T011 [US1] Update `add_printer_ep()` in `printguard/routes/printer_routes.py` to use `validate_connection()` for PrusaLink printers (instead of `get_job_info()`) when testing connection on add — the factory already provides the right client, but validation method differs
- [ ] T012 [US1] Add "PrusaLink" option to the printer type dropdown in `printguard/templates/index.html` — find the `modalPrinterConnectionType` select element and add `<option value="prusalink">PrusaLink</option>`
- [ ] T013 [US1] Update client-side JavaScript in `printguard/static/js/index.js` to handle "prusalink" printer type in the add-printer form submission (if any printer-type-specific UI logic exists)

**Checkpoint**: Users can select PrusaLink, enter URL + API key, connection validates via `/api/version`, and printer config is saved to camera state. Dashboard shows the printer but with placeholder/empty state data.

---

## Phase 4: User Story 2 — Monitor Prusa Printer State (Priority: P1)

**Goal**: Real-time printer status (temperatures, progress, file name) displays on the dashboard for PrusaLink printers.

**Independent Test**: Connect a PrusaLink printer, start a print, verify temperature readings, progress percentage, and file name update in real-time on the dashboard.

**Dependencies**: Requires US1 complete (PrusaLinkClient exists and is registered in factory).

### Implementation for User Story 2

- [ ] T014 [US2] Implement `get_printer_temperatures()` in `printguard/utils/printer_services/prusalink.py` — call `GET /api/v1/status`, extract `printer.temp_nozzle`, `printer.target_nozzle`, `printer.temp_bed`, `printer.target_bed`, return as `Dict[str, TemperatureReading]` with keys `"tool0"` and `"bed"` per `data-model.md` temperature mapping
- [ ] T015 [US2] Implement `nozzle_and_bed_temps()` in `printguard/utils/printer_services/prusalink.py` — use `get_printer_temperatures()` to return simplified `Dict[str, float]` with keys `nozzle_actual`, `nozzle_target`, `bed_actual`, `bed_target`; return all `0.0` when unavailable
- [ ] T016 [US2] Implement `get_job_info()` in `printguard/utils/printer_services/prusalink.py` — call `GET /api/v1/job`, handle 204 No Content (return idle state), map response to `JobInfoResponse` model: normalize state strings (`PRINTING` → `Printing`, `PAUSED` → `Paused`, `IDLE`/`FINISHED`/`STOPPED`/`READY`/`BUSY` → `Operational`, `ERROR`/`ATTENTION` → `Error`), map `file.display_name` to file name, map `progress`/`time_printing`/`time_remaining` to `Progress` model — per `data-model.md` state mapping and job info mapping
- [ ] T017 [US2] Implement `get_printer_state()` in `printguard/utils/printer_services/prusalink.py` — combine `get_printer_temperatures()` and `get_job_info()` into `PrinterState` model, handle partial failures (job info None if retrieval fails, temps still included) — same pattern as `OctoPrintClient.get_printer_state()`

**Checkpoint**: Dashboard shows live temperatures, print progress, and file name for PrusaLink printers, updating at the configured polling rate via SSE. Idle and error states display correctly.

---

## Phase 5: User Story 3 — Automatic Failure Response (Priority: P1)

**Goal**: When PrintGuard detects a failure on a camera linked to a PrusaLink printer, it automatically pauses or cancels the print.

**Independent Test**: Trigger a simulated failure detection on a camera linked to a PrusaLink printer, verify print is paused or cancelled according to alert action.

**Dependencies**: Requires US2 complete (`get_job_info()` needed to retrieve job ID for pause/cancel).

### Implementation for User Story 3

- [ ] T018 [US3] Implement `pause_job()` in `printguard/utils/printer_services/prusalink.py` — call `get_job_info()` to get current job ID, then call `PUT /api/v1/job/{id}/pause`; handle 204 success, 409 conflict (not pauseable), and 404 (no job) per `contracts/prusalink-api.md`
- [ ] T019 [US3] Implement `cancel_job()` in `printguard/utils/printer_services/prusalink.py` — call `get_job_info()` to get current job ID, then call `DELETE /api/v1/job/{id}`; handle 204 success, 409 conflict, and 404 per `contracts/prusalink-api.md`

**Checkpoint**: The automated detection loop (`suspend_print_job()` in `printer_utils.py`) now works with PrusaLink printers. When a failure is detected, the configured alert action (pause or cancel) executes on the PrusaLink printer.

---

## Phase 6: User Story 4 — Manual Pause and Cancel (Priority: P2)

**Goal**: Users can manually pause or cancel prints on PrusaLink printers via the PrintGuard UI.

**Independent Test**: Start a print on a PrusaLink printer, use the pause and cancel buttons in the PrintGuard UI to control the job.

**Dependencies**: Requires US3 complete (`pause_job()` and `cancel_job()` implemented).

### Implementation for User Story 4

No new implementation tasks required. The manual pause/cancel routes (`/printer/pause/{camera_uuid}` and `/printer/cancel/{camera_uuid}` in `printer_routes.py`) already call `suspend_print_job()`, which was refactored in Phase 2 (T006) to use `PrinterServiceFactory`. The `pause_job()` and `cancel_job()` methods were implemented in Phase 5 (T018, T019).

- [ ] T020 [US4] Verify manual pause and cancel work end-to-end for PrusaLink printers — test the `/printer/pause/{camera_uuid}` and `/printer/cancel/{camera_uuid}` endpoints with a PrusaLink printer connected, confirming the UI buttons trigger the correct PrusaLink API calls

**Checkpoint**: Manual pause and cancel buttons work for both OctoPrint and PrusaLink printers from the PrintGuard dashboard.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [ ] T021 [P] Add error handling for PrusaLink-specific HTTP responses (401 auth failure, 409 conflict) with user-friendly error messages in `printguard/utils/printer_services/prusalink.py`
- [ ] T022 [P] Verify OctoPrint regression — test all existing OctoPrint printer flows (add, monitor, pause, cancel) to confirm no behavioral changes after refactoring
- [ ] T023 Review and clean up any remaining hardcoded OctoPrint references across the codebase (search for `octoprint` string literals outside of `printer_services/octoprint.py` and `models.py`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 (T001) — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 completion
- **US2 (Phase 4)**: Depends on US1 (PrusaLinkClient exists and is registered)
- **US3 (Phase 5)**: Depends on US2 (`get_job_info()` needed for job ID)
- **US4 (Phase 6)**: Depends on US3 (`pause_job()`/`cancel_job()` implemented)
- **Polish (Phase 7)**: Depends on all user stories complete

### User Story Dependencies

```
Phase 1: Setup
    │
    ▼
Phase 2: Foundational (ABC, factory, refactor)
    │
    ▼
Phase 3: US1 — Connect (PrusaLinkClient + UI dropdown)
    │
    ▼
Phase 4: US2 — Monitor (status, temps, job info)
    │
    ▼
Phase 5: US3 — Auto Failure Response (pause/cancel)
    │
    ▼
Phase 6: US4 — Manual Pause/Cancel (verification only)
    │
    ▼
Phase 7: Polish
```

**Note**: User stories are sequential in this feature because each builds on the previous (connection → monitoring → control). This is a natural dependency chain, not an organizational limitation.

### Within Each Phase

- Foundational: T002 → T003 → T004 → T005, T006, T007 (last three can be parallel)
- US1: T008 → T009 → T010 → T011; T012, T013 can be parallel with T008-T010
- US2: T014, T015 can be parallel → T016 → T017
- US3: T018, T019 can be parallel

### Parallel Opportunities

```
# Phase 2 — after T004 (factory created):
Task T005: Update start_printer_state_polling
Task T006: Update suspend_print_job
Task T007: Update add_printer_ep

# Phase 3 — UI tasks parallel with client:
Task T008-T010: PrusaLinkClient + factory registration
Task T012-T013: UI dropdown and JS updates (parallel, different files)

# Phase 4 — temperature methods parallel:
Task T014: get_printer_temperatures()
Task T015: nozzle_and_bed_temps()

# Phase 5 — pause/cancel parallel:
Task T018: pause_job()
Task T019: cancel_job()

# Phase 7 — polish tasks all parallel:
Task T021: Error handling
Task T022: OctoPrint regression
Task T023: Hardcoded reference cleanup
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001)
2. Complete Phase 2: Foundational (T002–T007)
3. Complete Phase 3: User Story 1 (T008–T013)
4. **STOP and VALIDATE**: Test connecting a PrusaLink printer
5. Dashboard shows connected printer with empty/placeholder state

### Incremental Delivery

1. Setup + Foundational → Abstraction layer in place, OctoPrint still works
2. Add US1 → PrusaLink connection works → Validate
3. Add US2 → Live monitoring works → Validate
4. Add US3 → Auto failure response works → Validate
5. Add US4 → Manual controls verified → Validate
6. Polish → Error handling, regression testing, cleanup

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- No new Python dependencies required (uses existing `requests`)
- PrusaLink v1 API used throughout (`/api/v1/*`) with `X-Api-Key` header auth
- State strings normalized to OctoPrint conventions for dashboard compatibility
- Job ID required for PrusaLink pause/cancel (unlike OctoPrint's stateless commands)
- Commit after each task or logical group
- Stop at any checkpoint to validate independently
