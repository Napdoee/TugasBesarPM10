"""Pydantic schema for the AI evaluator result."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GradingSummary(BaseModel):
    """Validated grading result returned by evaluators and fallback."""

    grade: Literal["A", "B", "C", "D"]
    similarity_score: float = Field(ge=0.0, le=1.0)
    notes: str = Field(min_length=1)
    source: Literal["ai", "fallback"]
