"""Tests for the Python SOLID module."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from backend.business_logic.solid import (
    CsvDataExporter,
    DosenTax,
    FileStorage,
    IDataExporter,
    IReportGenerator,
    ITaxCalculator,
    JsonDataExporter,
    MahasiswaTax,
    MarkdownReportGenerator,
    ReportPrinter,
    StaffTax,
    TaxProcessor,
    TextReportGenerator,
)
from backend.business_logic.solid.interfaces import IDataExporter as IDataExporter2
from backend.business_logic.solid.interfaces import IReportGenerator as IReportGenerator2

SOLID_DIR = Path(__file__).resolve().parents[1] / "backend" / "business_logic" / "solid"


class FlatTax(ITaxCalculator):
    """New calculator added in a test; the processor is not modified (OCP)."""

    @property
    def name(self) -> str:
        return "FlatTax"

    @property
    def rate(self) -> float:
        return 0.1

    def calculate_tax(self, gross_income: float) -> float:
        return round(gross_income * 0.1, 2)


def test_srp_has_separate_processor_printer_storage_modules():
    assert (SOLID_DIR / "processor.py").exists()
    assert (SOLID_DIR / "printer.py").exists()
    assert (SOLID_DIR / "storage.py").exists()
    assert TaxProcessor.__module__.endswith("processor")
    assert ReportPrinter.__module__.endswith("printer")
    assert FileStorage.__module__.endswith("storage")


def test_srp_processor_calculates_and_printer_formats():
    record = TaxProcessor(DosenTax()).process("Dr. Budi", 10_000_000)
    assert record.tax == 500_000.0
    assert record.net_income == 9_500_000.0

    printed: list[str] = []
    printer = ReportPrinter(TextReportGenerator(), output=printed.append)
    report = printer.print_report([record])
    assert "Dr. Budi" in report
    assert printed == [report]


def test_ocp_tax_rates_and_new_calculator_without_processor_change():
    assert DosenTax().rate == 0.05
    assert StaffTax().rate == 0.025
    assert MahasiswaTax().rate == 0.01
    assert TaxProcessor(DosenTax()).process("A", 1000).tax == 50.0
    assert TaxProcessor(StaffTax()).process("A", 1000).tax == 25.0
    assert TaxProcessor(MahasiswaTax()).process("A", 1000).tax == 10.0

    new_processor = TaxProcessor(FlatTax())
    result = new_processor.process("Baru", 2000)
    assert result.tax == 200.0
    assert result.calculator_name == "FlatTax"


def test_lsp_all_calculators_follow_same_contract_without_type_checks():
    calculators = [DosenTax(), StaffTax(), MahasiswaTax(), FlatTax()]
    for calculator in calculators:
        assert issubclass(type(calculator), ITaxCalculator)
        assert calculator.calculate_tax(1000) == round(1000 * calculator.rate, 2)

    for path in SOLID_DIR.glob("*.py"):
        assert "isinstance" not in path.read_text(encoding="utf-8")


def test_isp_interfaces_are_separate_and_implementations_are_focused():
    assert IReportGenerator is IReportGenerator2
    assert IDataExporter is IDataExporter2
    assert IReportGenerator is not IDataExporter
    for generator_cls in (TextReportGenerator, MarkdownReportGenerator):
        assert issubclass(generator_cls, IReportGenerator)
        assert not issubclass(generator_cls, IDataExporter)
    for exporter_cls in (JsonDataExporter, CsvDataExporter):
        assert issubclass(exporter_cls, IDataExporter)
        assert not issubclass(exporter_cls, IReportGenerator)


def test_dip_constructor_injection_and_swappable_implementations(tmp_path):
    record = TaxProcessor(DosenTax()).process("Siti", 4_000_000)
    records = [record]

    text = ReportPrinter(TextReportGenerator(), output=lambda _: None).render(records)
    markdown = ReportPrinter(MarkdownReportGenerator(), output=lambda _: None).render(
        records
    )
    assert text != markdown
    assert "Siti" in text and "Siti" in markdown

    json_path = FileStorage(JsonDataExporter()).save(records, tmp_path / "out.json")
    csv_path = FileStorage(CsvDataExporter()).save(records, tmp_path / "out.csv")
    parsed = json.loads(json_path.read_text(encoding="utf-8"))
    assert parsed[0]["employee_name"] == "Siti"
    assert "employee_name" in csv_path.read_text(encoding="utf-8")

    class FakeGenerator(IReportGenerator):
        def generate(self, records):
            return "fake-report"

    class FakeExporter(IDataExporter):
        def export(self, records):
            return "fake-data"

    assert ReportPrinter(FakeGenerator(), output=lambda _: None).render([]) == "fake-report"
    assert FileStorage(FakeExporter()).save([], tmp_path / "x.txt").read_text() == "fake-data"


def test_demo_runs_and_prints_all_principles():
    result = subprocess.run(
        [sys.executable, "-m", "backend.business_logic.solid.demo"],
        cwd=str(SOLID_DIR.parents[2]),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    output = result.stdout
    for marker in ("SRP", "OCP", "LSP", "ISP", "DIP"):
        assert marker in output
    for name in ("DosenTax", "StaffTax", "MahasiswaTax", "JsonDataExporter", "CsvDataExporter"):
        assert name in output
