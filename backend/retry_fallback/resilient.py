"""Resilient evaluator: retries with exponential backoff and fallback."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from pathlib import Path
import time
from typing import Any, Callable

from backend.ai_evaluator.fallback import build_fallback_summary
from backend.ai_evaluator.interfaces import IAIEvaluator
from backend.ai_evaluator.schemas import GradingSummary
from backend.retry_fallback.jsonl_logger import JsonlAttemptLogger

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOG_PATH = REPO_ROOT / "logs" / "application.json"
DEFAULT_DELAYS = (0.2, 0.4, 0.8)
DEFAULT_TIMEOUT = 2.0
MAX_ATTEMPTS = 4


def _default_timer(func: Callable[..., Any], timeout: float) -> Any:
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(func)
    try:
        return future.result(timeout=timeout)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


class RetryFallbackEvaluator(IAIEvaluator):
    """Run one initial attempt plus up to three retries, then fall back."""

    def __init__(
        self,
        evaluator: IAIEvaluator,
        log_path: str | Path | None = None,
        *,
        delays: tuple[float, ...] = DEFAULT_DELAYS,
        timeout: float = DEFAULT_TIMEOUT,
        sleep: Callable[[float], None] = time.sleep,
        timer: Callable[[Callable[..., Any], float], Any] | None = None,
        logger: JsonlAttemptLogger | None = None,
    ) -> None:
        self._evaluator = evaluator
        self._delays = tuple(delays)
        self._timeout = timeout
        self._sleep = sleep
        self._timer = timer or _default_timer
        self._logger = logger or JsonlAttemptLogger(log_path or DEFAULT_LOG_PATH)

    def _attempt(
        self, peminjaman: dict[str, Any], alat: dict[str, Any]
    ) -> tuple[GradingSummary | None, str]:
        try:
            result = self._timer(
                lambda: self._evaluator.evaluate(peminjaman, alat),
                self._timeout,
            )
        except (FuturesTimeoutError, TimeoutError):
            return None, "timeout"
        except Exception:
            return None, "error"
        return result, "success"

    def evaluate(
        self, peminjaman: dict[str, Any], alat: dict[str, Any]
    ) -> GradingSummary:
        last_failure = "error"
        for attempt in range(1, MAX_ATTEMPTS + 1):
            result, status = self._attempt(peminjaman, alat)
            if status == "success" and result is not None:
                self._logger.log(
                    attempt=attempt, status="success", fallback_activated=False
                )
                return result
            if status == "success":
                status = "error"
            last_failure = status
            self._logger.log(
                attempt=attempt, status=status, fallback_activated=False
            )
            if attempt < MAX_ATTEMPTS:
                delay_index = min(attempt - 1, len(self._delays) - 1)
                self._sleep(self._delays[delay_index])

        self._logger.log(attempt=MAX_ATTEMPTS, status="fallback", fallback_activated=True)
        reason = "timeout" if last_failure == "timeout" else "error"
        return build_fallback_summary(reason)
