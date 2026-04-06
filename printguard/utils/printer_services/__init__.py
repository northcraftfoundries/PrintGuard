from .base import BasePrinterService
from .octoprint import OctoPrintClient


class PrinterServiceFactory:
    @staticmethod
    def create(printer_type: str, base_url: str, api_key: str) -> BasePrinterService:
        if printer_type == "octoprint":
            return OctoPrintClient(base_url, api_key)
        if printer_type == "prusalink":
            from .prusalink import PrusaLinkClient
            return PrusaLinkClient(base_url, api_key)
        raise ValueError(f"Unknown printer type: {printer_type}")
