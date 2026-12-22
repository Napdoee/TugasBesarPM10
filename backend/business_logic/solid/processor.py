"""Tax calculation processor (single responsibility)."""

from __future__ import annotations

from dataclasses import dataclass

from backend.business_logic.solid.interfaces import ITaxCalculator


@dataclass(frozen=True)
class TaxRecord:
    """Immutable calculation result."""

    employee_name: str
    gross_income: float
    calculator_name: str
    tax_rate: float
    tax: float
    net_income: float


class TaxProcessor:
    """Applies an injected tax calculator to an employee income."""

    def __init__(self, calculator: ITaxCalculator) -> None:
        self._calculator = calculator

    @property
    def calculator_name(self) -> str:
        return self._calculator.name

    def process(self, employee_name: str, gross_income: float) -> TaxRecord:
        gross = float(gross_income)
        tax = self._calculator.calculate_tax(gross)
        return TaxRecord(
            employee_name=employee_name,
            gross_income=gross,
            calculator_name=self._calculator.name,
            tax_rate=self._calculator.rate,
            tax=tax,
            net_income=round(gross - tax, 2),
        )
