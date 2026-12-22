"""File storage and data exporters (single responsibility, ISP, DIP)."""

from __future__ import annotations

import csv
from dataclasses import asdict
import io
import json
from pathlib import Path
from typing import Sequence

from backend.business_logic.solid.interfaces import IDataExporter
from backend.business_logic.solid.processor import TaxRecord


class JsonDataExporter(IDataExporter):
    """Serialize tax records as JSON."""

    def export(self, records: Sequence[TaxRecord]) -> str:
        return json.dumps(
            [asdict(record) for record in records], indent=2, ensure_ascii=False
        )


class CsvDataExporter(IDataExporter):
    """Serialize tax records as CSV."""

    def export(self, records: Sequence[TaxRecord]) -> str:
        buffer = io.StringIO()
        fieldnames = [
            "employee_name",
            "gross_income",
            "calculator_name",
            "tax_rate",
            "tax",
            "net_income",
        ]
        writer = csv.DictWriter(buffer, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(asdict(record))
        return buffer.getvalue()


class FileStorage:
    """Save exported records to a file using an injected exporter (DIP)."""

    def __init__(self, exporter: IDataExporter) -> None:
        self._exporter = exporter

    def save(self, records: Sequence[TaxRecord], path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self._exporter.export(records), encoding="utf-8")
        return target
