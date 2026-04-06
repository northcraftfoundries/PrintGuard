# Feature Specification: PrusaLink Printer Support

**Feature Branch**: `001-prusalink-support`  
**Created**: 2026-04-06  
**Status**: Draft  
**Input**: User description: "The current application only supports printers via the octoprint printer service. We want to extend the application to support Prusa printers via PrusaLink"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a Prusa Printer via PrusaLink (Priority: P1)

A user who owns a Prusa printer with PrusaLink enabled wants to connect it to PrintGuard so that print failures can be detected and the printer can be automatically paused or cancelled. The user navigates to the printer connection interface, selects "PrusaLink" as the printer type, enters the PrusaLink URL and API key, and links it to a camera. The system verifies the connection and begins monitoring the printer.

**Why this priority**: This is the core value proposition -- without the ability to connect a Prusa printer, no other PrusaLink functionality is possible. This story delivers the fundamental integration.

**Independent Test**: Can be fully tested by configuring a PrusaLink-enabled Prusa printer (or a mock PrusaLink endpoint), entering connection details in the UI, and verifying the printer appears as connected and linked to a camera.

**Acceptance Scenarios**:

1. **Given** a user has a Prusa printer with PrusaLink enabled on their network, **When** they select "PrusaLink" as the printer type and enter valid connection details (URL, API key), **Then** the system validates the connection and confirms the printer is linked to the selected camera.
2. **Given** a user enters incorrect PrusaLink connection details, **When** they attempt to connect, **Then** the system displays a clear error message indicating the connection failed and does not save the configuration.
3. **Given** a user has an existing OctoPrint printer connected to a camera, **When** they remove it and add a PrusaLink printer to the same camera, **Then** the new PrusaLink printer replaces the previous configuration without issues.

---

### User Story 2 - Monitor Prusa Printer State During Printing (Priority: P1)

A user with a connected Prusa printer wants to see real-time printer status (temperatures, print progress, current file) on the PrintGuard dashboard, just as they would with an OctoPrint-connected printer. The system polls the PrusaLink API and displays the printer's state alongside the camera feed.

**Why this priority**: Real-time monitoring is essential for the failure detection loop. Without knowing the printer state, PrintGuard cannot make informed decisions about pausing or cancelling prints.

**Independent Test**: Can be fully tested by connecting a PrusaLink printer, starting a print, and verifying that temperature readings, progress percentage, and file name update in real-time on the dashboard.

**Acceptance Scenarios**:

1. **Given** a Prusa printer is connected via PrusaLink and a print is in progress, **When** the user views the dashboard, **Then** they see nozzle temperature, bed temperature, print progress percentage, and the current file name, updated in real-time.
2. **Given** a Prusa printer is connected via PrusaLink but idle (no active print), **When** the user views the dashboard, **Then** they see the printer's current temperatures and an indication that no print is active.
3. **Given** a Prusa printer becomes unreachable during monitoring, **When** the system attempts to poll its state, **Then** the dashboard reflects a connection error state rather than showing stale data.

---

### User Story 3 - Automatic Failure Response for Prusa Printers (Priority: P1)

When PrintGuard detects a print failure on a camera linked to a Prusa printer, it should automatically pause or cancel the print job (based on the user's configured alert action), just as it does for OctoPrint printers. The user expects the same failure detection and response behavior regardless of printer type.

**Why this priority**: Automatic failure response is the primary purpose of PrintGuard. A PrusaLink integration without pause/cancel capability would not deliver the core value of the application.

**Independent Test**: Can be fully tested by triggering a simulated failure detection on a camera linked to a PrusaLink printer and verifying that the print job is paused or cancelled according to the configured alert action.

**Acceptance Scenarios**:

1. **Given** a failure is detected on a camera linked to a Prusa printer with alert action set to "pause", **When** the detection confidence exceeds the threshold, **Then** the system sends a pause command to the printer via PrusaLink and the print is paused.
2. **Given** a failure is detected on a camera linked to a Prusa printer with alert action set to "cancel", **When** the detection confidence exceeds the threshold, **Then** the system sends a cancel command to the printer via PrusaLink and the print is cancelled.
3. **Given** the PrusaLink connection is temporarily unavailable when a failure is detected, **When** the system attempts to pause/cancel, **Then** the system retries the command and notifies the user that the printer action could not be completed if retries fail.

---

### User Story 4 - Manual Pause and Cancel for Prusa Printers (Priority: P2)

A user wants to manually pause or cancel a print job running on a Prusa printer directly from the PrintGuard interface, without needing to open the PrusaLink web UI separately.

**Why this priority**: Manual controls provide users with a convenient fallback and complement the automated failure response. However, the automated response delivers more core value.

**Independent Test**: Can be fully tested by starting a print on a PrusaLink printer, then using the PrintGuard UI pause and cancel buttons to control the job.

**Acceptance Scenarios**:

1. **Given** a Prusa printer is actively printing, **When** the user clicks "Pause" in the PrintGuard interface, **Then** the print job is paused on the printer via PrusaLink.
2. **Given** a Prusa printer is actively printing, **When** the user clicks "Cancel" in the PrintGuard interface, **Then** the print job is cancelled on the printer via PrusaLink.

---

### Edge Cases

- What happens when a PrusaLink printer is connected but the PrusaLink service is restarted or updated mid-print? The system should handle temporary connection drops gracefully and resume polling once the service is available again.
- How does the system handle PrusaLink API rate limiting? The polling interval should be respectful of PrusaLink's capabilities and not overwhelm the printer's web server, which runs on limited hardware.
- What happens if the user connects a PrusaLink printer but the firmware version does not support all expected API endpoints? The system should degrade gracefully, reporting available data and noting any unsupported features.
- What happens when a user switches a camera's printer from OctoPrint to PrusaLink (or vice versa)? The transition should be clean with no leftover state from the previous printer type.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow users to select "PrusaLink" as a printer type when adding a printer to a camera.
- **FR-002**: System MUST accept PrusaLink connection parameters (URL and API key) and validate the connection before saving the configuration.
- **FR-003**: System MUST retrieve and display current print job information (file name, progress percentage, print time, estimated time remaining) from PrusaLink-connected printers.
- **FR-004**: System MUST retrieve and display temperature readings (nozzle actual/target, bed actual/target) from PrusaLink-connected printers. For multi-tool-head printers (e.g., Prusa XL), the system MUST display the active tool head's temperature only, consistent with the single-extruder display.
- **FR-005**: System MUST support pausing an active print job on a PrusaLink-connected printer.
- **FR-006**: System MUST support cancelling an active print job on a PrusaLink-connected printer.
- **FR-007**: System MUST use the same polling mechanism and dashboard display for PrusaLink printers as it does for OctoPrint printers, providing a consistent user experience.
- **FR-008**: System MUST support PrusaLink printers in the automated failure detection response flow (pause or cancel on detected failure).
- **FR-009**: System MUST persist PrusaLink printer configuration across application restarts.
- **FR-010**: System MUST provide clear error feedback when PrusaLink connection validation fails (wrong URL, invalid API key, unreachable host).

### Key Entities

- **Printer Type**: Extended to include PrusaLink as a recognized printer service type alongside OctoPrint.
- **Printer Configuration**: Includes connection details specific to PrusaLink (base URL, API key). The configuration structure should accommodate the needs of both OctoPrint and PrusaLink without breaking existing OctoPrint setups.
- **Printer State**: A unified representation of printer status (job info, temperatures, progress) that is populated by either OctoPrint or PrusaLink, and consumed by the dashboard and detection system uniformly.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can connect a PrusaLink-enabled Prusa printer and see it actively monitoring within 2 minutes of entering connection details.
- **SC-002**: Print job state (progress, temperatures, file name) for PrusaLink printers updates on the dashboard at the same frequency and fidelity as OctoPrint printers.
- **SC-003**: Automated pause/cancel commands execute successfully on PrusaLink printers within the same response time as OctoPrint printers when a failure is detected.
- **SC-004**: All existing OctoPrint functionality continues to work without regression after PrusaLink support is added.
- **SC-005**: Users experience no difference in dashboard layout or interaction patterns between OctoPrint and PrusaLink printer types -- the experience is consistent regardless of printer service.

## Clarifications

### Session 2026-04-06

- Q: Which Prusa printer models should PrusaLink support target? → A: All PrusaLink-capable models (MK4, MK3.9, MK3.5, MINI+, XL).
- Q: Which PrusaLink authentication method should be supported? → A: API key header only (`X-Api-Key`), modern PrusaLink standard.
- Q: How should multi-tool-head temperatures (Prusa XL) be displayed? → A: Show only the active tool head temperature, same as single-extruder display.

## Assumptions

- All PrusaLink-capable Prusa printer models are targeted: MK4, MK3.9, MK3.5, MINI+, and XL (including multi-tool-head configurations).
- PrusaLink is enabled and accessible on the user's local network (PrintGuard connects to PrusaLink over HTTP on the local network, same as OctoPrint).
- PrusaLink provides a REST API that supports querying job status, temperatures, and issuing pause/cancel commands. The PrusaLink API (v1) is assumed to be the target integration point.
- The existing printer configuration model (base URL + API key) is sufficient for PrusaLink authentication. PrusaLink authenticates via API key header (`X-Api-Key`); HTTP Digest (legacy) is not supported.
- PrusaLink printers have comparable API response characteristics to OctoPrint, making the existing polling interval appropriate.
- Only one printer service can be linked to a camera at a time (existing constraint, unchanged).
- The scope is limited to PrusaLink -- Prusa Connect (cloud service) integration is out of scope for this feature.
- The existing data models for job info, temperatures, and printer state are sufficiently generic to represent PrusaLink data without breaking changes.
