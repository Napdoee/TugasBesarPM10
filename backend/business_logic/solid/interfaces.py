"""SOLID interfaces and tax calculator implementations (Materi 2 and 3)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:
    from backend.business_logic.solid.processor import TaxRecord


class ITaxCalculator(ABC):
    """Abstraction for tax calculation strategies (OCP + LSP)."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable calculator name."""

    @property
    @abstractmethod
    def rate(self) -> float:
        """Fraction of gross income taken as tax."""

    @abstractmethod
    def calculate_tax(self, gross_income: float) -> float:
        """Calculate tax for a gross income."""


class DosenTax(ITaxCalculator):
    """Lecturer tax: 5% of gross income."""

    @property
    def name(self) -> str:
        return "DosenTax"

    @property
    def rate(self) -> float:
        return 0.05

    def calculate_tax(self, gross_income: float) -> float:
        return round(float(gross_income) * self.rate, 2)


class StaffTax(ITaxCalculator):
    """Staff tax: 2.5% of gross income."""

    @property
    def name(self) -> str:
        return "StaffTax"

    @property
    def rate(self) -> float:
        return 0.025

    def calculate_tax(self, gross_income: float) -> float:
        return round(float(gross_income) * self.rate, 2)


class MahasiswaTax(ITaxCalculator):
    """New calculator added without editing the processor (OCP): 1%."""

    @property
    def name(self) -> str:
        return "MahasiswaTax"

    @property
    def rate(self) -> float:
        return 0.01

    def calculate_tax(self, gross_income: float) -> float:
        return round(float(gross_income) * self.rate, 2)


class IReportGenerator(ABC):
    """Segregated interface for generating a report (ISP)."""

    @abstractmethod
    def generate(self, records: Sequence[TaxRecord]) -> str:
        """Turn tax records into a report string."""


class IDataExporter(ABC):
    """Segregated interface for exporting tax records (ISP)."""

    @abstractmethod
    def export(self, records: Sequence[TaxRecord]) -> str:
        """Serialize tax records into a text payload."""
