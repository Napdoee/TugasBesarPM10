"""Abstract AI evaluator contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from backend.ai_evaluator.schemas import GradingSummary


class IAIEvaluator(ABC):
    """Evaluate a loan request and return a validated grading summary."""

    @abstractmethod
    def evaluate(
        self, peminjaman: dict[str, Any], alat: dict[str, Any]
    ) -> GradingSummary:
        """Return a grading summary or raise on failure."""
