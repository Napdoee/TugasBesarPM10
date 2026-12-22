"""Fallback grading summary used when every AI attempt fails."""

from __future__ import annotations

from backend.ai_evaluator.schemas import GradingSummary


def build_fallback_summary(reason: str | None = None) -> GradingSummary:
    """Return the deterministic fallback summary (grade D, score 0.0)."""
    detail = f" Penyebab: {reason}." if reason else ""
    return GradingSummary(
        grade="D",
        similarity_score=0.0,
        notes=(
            "Evaluasi AI gagal setelah beberapa percobaan; penilaian memakai "
            f"fallback dengan grade D dan skor 0.0.{detail}"
        ),
        source="fallback",
    )
