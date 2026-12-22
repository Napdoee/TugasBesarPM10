"""Report generation and printing (single responsibility, ISP)."""

from __future__ import annotations

from typing import Callable, Sequence

from backend.business_logic.solid.interfaces import IReportGenerator
from backend.business_logic.solid.processor import TaxRecord


class TextReportGenerator(IReportGenerator):
    """Plain text report implementation."""

    def generate(self, records: Sequence[TaxRecord]) -> str:
        lines = ["LAPORAN PAJAK PENGHASILAN"]
        for record in records:
            lines.append(
                f"- {record.employee_name} ({record.calculator_name}): "
                f"bruto={record.gross_income:.2f}, tarif={record.tax_rate:.3f}, "
                f"pajak={record.tax:.2f}, bersih={record.net_income:.2f}"
            )
        return "\n".join(lines)


class MarkdownReportGenerator(IReportGenerator):
    """Markdown table report implementation, swappable via DIP."""

    def generate(self, records: Sequence[TaxRecord]) -> str:
        lines = [
            "| Nama | Kalkulator | Bruto | Tarif | Pajak | Bersih |",
            "|---|---|---|---|---|---|",
        ]
        for record in records:
            lines.append(
                f"| {record.employee_name} | {record.calculator_name} | "
                f"{record.gross_income:.2f} | {record.tax_rate:.3f} | "
                f"{record.tax:.2f} | {record.net_income:.2f} |"
            )
        return "\n".join(lines)


class ReportPrinter:
    """Prints reports using an injected report generator (DIP)."""

    def __init__(
        self,
        generator: IReportGenerator,
        output: Callable[[str], None] = print,
    ) -> None:
        self._generator = generator
        self._output = output

    def render(self, records: Sequence[TaxRecord]) -> str:
        return self._generator.generate(records)

    def print_report(self, records: Sequence[TaxRecord]) -> str:
        report = self.render(records)
        self._output(report)
        return report
