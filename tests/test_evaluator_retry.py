"""Tests for the mock AI evaluator, retry, timeout, fallback, and JSONL log."""

from __future__ import annotations

from datetime import datetime
import json
import time

from pydantic import ValidationError
import pytest

from backend.ai_evaluator.fallback import build_fallback_summary
from backend.ai_evaluator.mock import MockAIEvaluator, grade_for_score
from backend.ai_evaluator.schemas import GradingSummary
from backend.retry_fallback.resilient import RetryFallbackEvaluator

ALAT = {"id": 1, "nama": "Laptop", "stok_total": 10, "stok_tersedia": 10}
LOAN = {"jumlah": 1, "keperluan": "Praktikum pemrograman lanjut"}


def read_log(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_mock_evaluator_formula_notes_and_grades():
    result = MockAIEvaluator().evaluate(LOAN, ALAT)
    assert result.similarity_score == 0.91
    assert result.grade == "A"
    assert result.source == "ai"
    assert "0.10" in result.notes
    assert "tidak" in result.notes
    assert "Praktikum pemrograman lanjut" in result.notes

    short_loan = {"jumlah": 10, "keperluan": "Tugas"}
    low = MockAIEvaluator().evaluate(short_loan, ALAT)
    assert low.similarity_score == 0.4
    assert low.grade == "D"

    medium = MockAIEvaluator().evaluate({"jumlah": 5, "keperluan": "Tugas"}, ALAT)
    assert medium.similarity_score == 0.6
    assert medium.grade == "C"


def test_mock_evaluator_conflict_penalty_and_clamping():
    loan = {**LOAN, "konflik_jadwal": True}
    conflicted = MockAIEvaluator().evaluate(loan, ALAT)
    assert conflicted.similarity_score == 0.66
    assert conflicted.grade == "C"
    assert "ya" in conflicted.notes

    worst = MockAIEvaluator().evaluate(
        {"jumlah": 10, "keperluan": "Tugas", "konflik_jadwal": True}, ALAT
    )
    assert worst.similarity_score == 0.15
    assert 0.0 <= worst.similarity_score <= 1.0


def test_mock_evaluator_zero_stock_total_uses_max_one_ratio():
    result = MockAIEvaluator().evaluate(
        {"jumlah": 1, "keperluan": "Tugas"}, {"stok_total": 0}
    )
    assert result.similarity_score == 0.4
    assert result.grade == "D"


def test_grade_boundaries():
    assert grade_for_score(0.85) == "A"
    assert grade_for_score(0.84) == "B"
    assert grade_for_score(0.70) == "B"
    assert grade_for_score(0.69) == "C"
    assert grade_for_score(0.55) == "C"
    assert grade_for_score(0.54) == "D"


def test_mock_evaluator_fail_times():
    evaluator = MockAIEvaluator(fail_times=2)
    with pytest.raises(RuntimeError):
        evaluator.evaluate(LOAN, ALAT)
    with pytest.raises(RuntimeError):
        evaluator.evaluate(LOAN, ALAT)
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.grade == "A"


def test_grading_summary_pydantic_validation():
    with pytest.raises(ValidationError):
        GradingSummary(grade="E", similarity_score=0.5, notes="x", source="ai")
    with pytest.raises(ValidationError):
        GradingSummary(grade="A", similarity_score=1.5, notes="x", source="ai")
    with pytest.raises(ValidationError):
        GradingSummary(grade="A", similarity_score=0.5, notes="", source="ai")
    with pytest.raises(ValidationError):
        GradingSummary(grade="A", similarity_score=0.5, notes="x", source="other")


def test_fallback_summary_shape():
    summary = build_fallback_summary("error")
    assert summary.grade == "D"
    assert summary.similarity_score == 0.0
    assert summary.source == "fallback"
    assert summary.notes


def test_retry_success_on_first_attempt(tmp_path):
    log_path = tmp_path / "logs" / "application.json"
    sleeps: list[float] = []
    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(),
        log_path,
        sleep=sleeps.append,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.source == "ai"
    assert sleeps == []
    lines = read_log(log_path)
    assert len(lines) == 1
    entry = lines[0]
    assert set(entry) == {
        "timestamp",
        "service",
        "attempt",
        "status",
        "fallback_activated",
    }
    assert entry["service"] == "ai_evaluator"
    assert entry["attempt"] == 1
    assert entry["status"] == "success"
    assert entry["fallback_activated"] is False
    assert datetime.fromisoformat(entry["timestamp"]).utcoffset().total_seconds() == 0


def test_retry_delays_backoff_and_recovery(tmp_path):
    log_path = tmp_path / "application.json"
    sleeps: list[float] = []
    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(fail_times=1),
        log_path,
        sleep=sleeps.append,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.source == "ai"
    assert sleeps == [0.2]
    lines = read_log(log_path)
    assert [(line["attempt"], line["status"], line["fallback_activated"]) for line in lines] == [
        (1, "error", False),
        (2, "success", False),
    ]


def test_retry_recovers_on_fourth_attempt(tmp_path):
    log_path = tmp_path / "application.json"
    sleeps: list[float] = []
    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(fail_times=3),
        log_path,
        sleep=sleeps.append,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.source == "ai"
    assert sleeps == [0.2, 0.4, 0.8]
    lines = read_log(log_path)
    assert [(line["attempt"], line["status"]) for line in lines] == [
        (1, "error"),
        (2, "error"),
        (3, "error"),
        (4, "success"),
    ]


def test_retry_all_fail_fallback_and_final_log_line(tmp_path):
    log_path = tmp_path / "nested" / "logs" / "application.json"
    sleeps: list[float] = []
    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(fail_times=10),
        log_path,
        sleep=sleeps.append,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.grade == "D"
    assert result.similarity_score == 0.0
    assert result.source == "fallback"
    assert result.notes
    assert sleeps == [0.2, 0.4, 0.8]
    lines = read_log(log_path)
    assert len(lines) == 5
    assert [(line["attempt"], line["status"], line["fallback_activated"]) for line in lines] == [
        (1, "error", False),
        (2, "error", False),
        (3, "error", False),
        (4, "error", False),
        (4, "fallback", True),
    ]


def test_retry_timeout_hook_logs_timeout_then_success(tmp_path):
    log_path = tmp_path / "application.json"
    calls = {"count": 0}

    def timer(func, timeout):
        calls["count"] += 1
        if calls["count"] == 1:
            raise TimeoutError("simulated timeout")
        return func()

    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(),
        log_path,
        sleep=lambda _: None,
        timer=timer,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.source == "ai"
    lines = read_log(log_path)
    assert [(line["attempt"], line["status"]) for line in lines] == [
        (1, "timeout"),
        (2, "success"),
    ]


def test_retry_all_attempts_timeout_falls_back(tmp_path):
    log_path = tmp_path / "application.json"

    def always_timeout(func, timeout):
        raise TimeoutError("timeout")

    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(),
        log_path,
        sleep=lambda _: None,
        timer=always_timeout,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.source == "fallback"
    lines = read_log(log_path)
    assert [(line["attempt"], line["status"]) for line in lines] == [
        (1, "timeout"),
        (2, "timeout"),
        (3, "timeout"),
        (4, "timeout"),
        (4, "fallback"),
    ]


def test_default_timeout_times_out_slow_evaluator(tmp_path):
    class SlowEvaluator(MockAIEvaluator):
        def evaluate(self, peminjaman, alat):
            time.sleep(0.05)
            return super().evaluate(peminjaman, alat)

    log_path = tmp_path / "application.json"
    evaluator = RetryFallbackEvaluator(
        SlowEvaluator(),
        log_path,
        delays=(0.0, 0.0, 0.0),
        timeout=0.01,
        sleep=lambda _: None,
    )
    result = evaluator.evaluate(LOAN, ALAT)
    assert result.source == "fallback"
    statuses = [line["status"] for line in read_log(log_path)]
    assert statuses == ["timeout", "timeout", "timeout", "timeout", "fallback"]


def test_delays_are_injectable_custom_values(tmp_path):
    sleeps: list[float] = []
    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(fail_times=10),
        tmp_path / "application.json",
        delays=(0.01, 0.02, 0.03),
        sleep=sleeps.append,
    )
    evaluator.evaluate(LOAN, ALAT)
    assert sleeps == [0.01, 0.02, 0.03]
