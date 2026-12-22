"""Demonstration of the Python SOLID module."""

from __future__ import annotations

from pathlib import Path
import tempfile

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
from backend.business_logic.solid.processor import TaxProcessor
from backend.business_logic.solid.storage import (
    CsvDataExporter,
    FileStorage,
    JsonDataExporter,
)


def main() -> None:
    print("=== Python SOLID Demo (Materi 2 dan 3) ===")

    calculators: list[ITaxCalculator] = [DosenTax(), StaffTax(), MahasiswaTax()]

    print("\n[SRP] processor.py, printer.py, storage.py each have one job.")
    processor = TaxProcessor(DosenTax())
    record = processor.process("Dr. Budi", 10_000_000)
    print(
        f"  TaxProcessor({processor.calculator_name}) -> "
        f"pajak={record.tax:.2f}, bersih={record.net_income:.2f}"
    )

    print("\n[OCP] ITaxCalculator is open for extension without editing processors.")
    for calculator in calculators:
        processor_for = TaxProcessor(calculator)
        result = processor_for.process("Contoh", 10_000_000)
        print(
            f"  {calculator.name}: tarif={calculator.rate:.3f}, "
            f"pajak={result.tax:.2f}, bersih={result.net_income:.2f}"
        )

    print("\n[LSP] Every ITaxCalculator works through the same caller contract.")
    for calculator in calculators:
        tax = calculator.calculate_tax(4_000_000)
        print(f"  calculate_tax({calculator.name}, 4000000) = {tax:.2f}")
    print("  All calculators are called through the same ITaxCalculator method.")

    print("\n[ISP] IReportGenerator and IDataExporter are separate contracts.")
    generators: list[IReportGenerator] = [
        TextReportGenerator(),
        MarkdownReportGenerator(),
    ]
    exporters: list[IDataExporter] = [JsonDataExporter(), CsvDataExporter()]
    print(f"  Report generators: {[type(g).__name__ for g in generators]}")
    print(f"  Data exporters: {[type(e).__name__ for e in exporters]}")

    print("\n[DIP] Constructor-injected abstractions with swappable implementations.")
    records = [processor.process("Dr. Budi", 10_000_000)]
    for generator in generators:
        printer = ReportPrinter(generator=generator, output=lambda text: None)
        rendered = printer.print_report(records)
        print(
            f"  ReportPrinter({type(generator).__name__}) -> "
            f"{rendered.splitlines()[0]}"
        )
    with tempfile.TemporaryDirectory() as tmp_dir:
        for exporter in exporters:
            storage = FileStorage(exporter=exporter)
            suffix = ".json" if type(exporter).__name__.startswith("Json") else ".csv"
            path = storage.save(records, Path(tmp_dir) / f"laporan{suffix}")
            print(
                f"  FileStorage({type(exporter).__name__}) -> "
                f"{path.name} ({path.stat().st_size} bytes)"
            )

    print("\nPolymorphism: list[ITaxCalculator] iterated uniformly.")
    print("Demo selesai.")


if __name__ == "__main__":
    main()
