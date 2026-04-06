import logging
from typing import Dict, Optional

import requests

from ...models import (
    FileInfo, JobInfoResponse, Progress,
    PrinterState, PrinterTemperatures, TemperatureReading,
)
from .base import BasePrinterService

_STATE_MAP = {
    "PRINTING": "Printing",
    "PAUSED": "Paused",
    "IDLE": "Operational",
    "FINISHED": "Operational",
    "STOPPED": "Operational",
    "READY": "Operational",
    "BUSY": "Operational",
    "ERROR": "Error",
    "ATTENTION": "Error",
}


class PrusaLinkClient(BasePrinterService):
    """Client for interacting with PrusaLink's v1 REST API."""

    def __init__(self, base_url: str, api_key: str):
        super().__init__(base_url, api_key)
        self.headers = {
            "X-Api-Key": api_key,
            "Content-Type": "application/json",
        }

    def validate_connection(self) -> None:
        """Validate connection by calling GET /api/version and checking api >= 2.0.0.

        Raises:
            requests.HTTPError: If the request fails or API version is unsupported.
        """
        resp = requests.get(
            f"{self.base_url}/api/version",
            headers=self.headers,
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        api_version = data.get("api", "0.0.0")
        if api_version < "2.0.0":
            raise ValueError(
                f"PrusaLink API version {api_version!r} is not supported (requires >= 2.0.0)"
            )

    def get_printer_temperatures(self) -> Dict[str, TemperatureReading]:
        """Return temperature readings from GET /api/v1/status.

        Returns:
            Dict with keys 'tool0' and 'bed', or empty dict on failure.
        """
        try:
            resp = requests.get(
                f"{self.base_url}/api/v1/status",
                headers=self.headers,
                timeout=10,
            )
            resp.raise_for_status()
            printer = resp.json().get("printer", {})
            return {
                "tool0": TemperatureReading(
                    actual=printer.get("temp_nozzle", 0.0),
                    target=printer.get("target_nozzle", 0.0),
                    offset=None,
                ),
                "bed": TemperatureReading(
                    actual=printer.get("temp_bed", 0.0),
                    target=printer.get("target_bed", 0.0),
                    offset=None,
                ),
            }
        except requests.RequestException as e:
            logging.warning("PrusaLink: failed to get temperatures: %s", e)
            return {}

    def nozzle_and_bed_temps(self) -> Dict[str, float]:
        """Return simplified temperature dict with fixed keys."""
        temps = self.get_printer_temperatures()
        if not temps:
            return {
                "nozzle_actual": 0.0,
                "nozzle_target": 0.0,
                "bed_actual": 0.0,
                "bed_target": 0.0,
            }
        tool0 = temps.get("tool0")
        bed = temps.get("bed")
        return {
            "nozzle_actual": tool0.actual if tool0 else 0.0,
            "nozzle_target": tool0.target if tool0 else 0.0,
            "bed_actual": bed.actual if bed else 0.0,
            "bed_target": bed.target if bed else 0.0,
        }

    def get_job_info(self) -> JobInfoResponse:
        """Return current job info from GET /api/v1/job.

        Returns 204 No Content when idle — treated as Operational state with no job.
        """
        resp = requests.get(
            f"{self.base_url}/api/v1/job",
            headers=self.headers,
            timeout=10,
        )
        if resp.status_code == 204:
            return JobInfoResponse(job={}, progress=None, state="Operational")

        if resp.status_code == 401:
            logging.error("PrusaLink: authentication failed (401)")
            resp.raise_for_status()

        resp.raise_for_status()
        data = resp.json()

        raw_state = data.get("state", "IDLE")
        normalized_state = _STATE_MAP.get(raw_state, "Operational")

        progress: Optional[Progress] = None
        if data.get("progress") is not None:
            progress = Progress(
                completion=data.get("progress"),
                filepos=None,
                printTime=data.get("time_printing"),
                printTimeLeft=data.get("time_remaining"),
            )

        file_data = data.get("file", {})
        job_dict: Dict = {}
        if file_data:
            job_dict["file"] = {
                "name": file_data.get("display_name") or file_data.get("name"),
                "origin": file_data.get("path"),
                "size": file_data.get("size"),
                "date": file_data.get("m_timestamp"),
            }

        return JobInfoResponse(job=job_dict, progress=progress, state=normalized_state)

    def cancel_job(self) -> None:
        """Cancel the active print by calling DELETE /api/v1/job/{id}."""
        job_id = self._get_current_job_id()
        if job_id is None:
            return
        resp = requests.delete(
            f"{self.base_url}/api/v1/job/{job_id}",
            headers=self.headers,
            timeout=10,
        )
        if resp.status_code in (204, 409, 404):
            if resp.status_code == 409:
                logging.warning("PrusaLink: cancel_job conflict (409) — job not cancellable")
            return
        resp.raise_for_status()

    def pause_job(self) -> None:
        """Pause the active print by calling PUT /api/v1/job/{id}/pause."""
        job_id = self._get_current_job_id()
        if job_id is None:
            return
        resp = requests.put(
            f"{self.base_url}/api/v1/job/{job_id}/pause",
            headers=self.headers,
            timeout=10,
        )
        if resp.status_code in (204, 409, 404):
            if resp.status_code == 409:
                logging.warning("PrusaLink: pause_job conflict (409) — job not pauseable")
            return
        resp.raise_for_status()

    def get_printer_state(self) -> PrinterState:
        """Return comprehensive printer state combining job info and temperatures."""
        temperature_readings = self.get_printer_temperatures()
        tool0_temp = temperature_readings.get("tool0") if temperature_readings else None
        bed_temp = temperature_readings.get("bed") if temperature_readings else None
        printer_temps = PrinterTemperatures(
            nozzle_actual=tool0_temp.actual if tool0_temp else None,
            nozzle_target=tool0_temp.target if tool0_temp else None,
            bed_actual=bed_temp.actual if bed_temp else None,
            bed_target=bed_temp.target if bed_temp else None,
        )
        try:
            job_info = self.get_job_info()
        except Exception:
            job_info = None
        return PrinterState(jobInfoResponse=job_info, temperatureReading=printer_temps)

    def _get_current_job_id(self) -> Optional[int]:
        """Retrieve the current job ID from GET /api/v1/job. Returns None if no active job."""
        try:
            resp = requests.get(
                f"{self.base_url}/api/v1/job",
                headers=self.headers,
                timeout=10,
            )
            if resp.status_code == 204:
                return None
            resp.raise_for_status()
            return resp.json().get("id")
        except requests.RequestException as e:
            logging.warning("PrusaLink: failed to get job ID: %s", e)
            return None
