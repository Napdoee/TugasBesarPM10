"""Python SOLID module: SRP, OCP, LSP, ISP, DIP."""

from backend.business_logic.solid.interfaces import (
    DosenTax,
    IDataExporter,
    IReportGenerator,
    ITaxCalculator,
    MahasiswaTax,
    StaffTax,
)
from backend.business_logic.solid.printer import (
    MarkdownReportGenerator,
    ReportPrinter,
    TextReportGenerator,
)
from backend.business_logic.solid.processor import TaxProcessor, TaxRecord
from backend.business_logic.solid.storage import (
    CsvDataExporter,
    FileStorage,
    JsonDataExporter,
)

__all__ = [
    "CsvDataExporter",
    "DosenTax",
    "FileStorage",
    "IDataExporter",
    "IReportGenerator",
    "ITaxCalculator",
    "JsonDataExporter",
    "MahasiswaTax",
    "MarkdownReportGenerator",
    "ReportPrinter",
    "StaffTax",
    "TaxProcessor",
    "TaxRecord",
    "TextReportGenerator",
]
