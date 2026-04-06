from abc import ABC, abstractmethod
from typing import Dict

from ...models import JobInfoResponse, PrinterState, PrinterTemperatures, TemperatureReading


class BasePrinterService(ABC):
    """Abstract base class defining the printer service interface."""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    @abstractmethod
    def get_job_info(self) -> JobInfoResponse:
        """Return current print job information."""

    @abstractmethod
    def cancel_job(self) -> None:
        """Cancel the active print job."""

    @abstractmethod
    def pause_job(self) -> None:
        """Pause the active print job."""

    @abstractmethod
    def get_printer_temperatures(self) -> Dict[str, TemperatureReading]:
        """Return raw temperature readings keyed by component name."""

    @abstractmethod
    def nozzle_and_bed_temps(self) -> Dict[str, float]:
        """Return simplified temperature dict with nozzle_actual/target and bed_actual/target."""

    @abstractmethod
    def get_printer_state(self) -> PrinterState:
        """Return comprehensive printer state combining job info and temperatures."""
