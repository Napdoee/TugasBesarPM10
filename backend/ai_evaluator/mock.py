"""Deterministic mock AI evaluator used by the lab application."""

from __future__ import annotations

import threading
from typing import Any, Callable

from backend.ai_evaluator.interfaces import IAIEvaluator
from backend.ai_evaluator.schemas import GradingSummary


def grade_for_score(score: float) -> str:
    """Map a 0..1 score to a letter grade per CONTRACT."""
    if score >= 0.85:
        return "A"
    if score >= 0.70:
        return "B"
    if score >= 0.55:
        return "C"
    return "D"


class MockAIEvaluator(IAIEvaluator):
    """Deterministic evaluator with an optional number of initial failures."""

    def __init__(
        self,
        fail_times: int = 0,
        conflict_checker: Callable[[dict[str, Any]], bool] | None = None,
    ) -> None:
        self.fail_times = max(0, int(fail_times))
        self._calls = 0
        self._lock = threading.Lock()
        self._conflict_checker = conflict_checker or (
            lambda peminjaman: bool(peminjaman.get("konflik_jadwal", False))
        )

    def evaluate(
        self, peminjaman: dict[str, Any], alat: dict[str, Any]
    ) -> GradingSummary:
        with self._lock:
            call_index = self._calls
            self._calls += 1
        if call_index < self.fail_times:
            raise RuntimeError("Mock AI evaluator failed")

        jumlah = int(peminjaman.get("jumlah", 0))
        stok_total = int(alat.get("stok_total", 0))
        keperluan = str(peminjaman.get("keperluan", ""))
        keperluan_clean = keperluan.strip()

        ratio = min(jumlah / max(stok_total, 1), 1.0)
        score = 0.4 + 0.4 * (1.0 - ratio)
        if len(keperluan_clean) >= 20:
            score += 0.15
        conflict = bool(self._conflict_checker(peminjaman))
        if conflict:
            score -= 0.25
        score = round(min(max(score, 0.0), 1.0), 2)

        conflict_label = "ya" if conflict else "tidak"
        notes = (
            f"Rasio jumlah terhadap stok total: {ratio:.2f} "
            f"(jumlah {jumlah} dari stok {stok_total}). "
            f"Konflik jadwal: {conflict_label}. "
            f"Keperluan ({len(keperluan_clean)} karakter): {keperluan_clean}."
        )
        return GradingSummary(
            grade=grade_for_score(score),
            similarity_score=score,
            notes=notes,
            source="ai",
        )
