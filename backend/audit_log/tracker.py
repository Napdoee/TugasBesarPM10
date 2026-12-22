"""In-memory activity tracker using Counter, defaultdict(list), and set."""

from __future__ import annotations

from collections import Counter, defaultdict
import threading
from typing import Any

from backend.audit_log.interfaces import ILogTracker
from backend.audit_log.models import LogEntry


class MemoryLogTracker(ILogTracker):
    """Aggregate completed HTTP requests in memory."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._status_counts: Counter[str] = Counter()
        self._endpoints_by_status: defaultdict[str, list[str]] = defaultdict(list)
        self._unique_ips: set[str] = set()

    def record_log(self, entry: object) -> None:
        ip_address = str(getattr(entry, "ip_address", "") or "unknown")
        endpoint = str(getattr(entry, "endpoint", ""))
        status_code = str(getattr(entry, "status_code", ""))
        with self._lock:
            self._status_counts[status_code] += 1
            self._endpoints_by_status[status_code].append(endpoint)
            self._unique_ips.add(ip_address)

    def get_frequency_by_status(self) -> dict[str, int]:
        with self._lock:
            return dict(self._status_counts)

    def get_summary(self) -> dict[str, Any]:
        with self._lock:
            by_status = dict(self._status_counts)
            endpoints_by_status = {
                status: sorted(set(endpoints))
                for status, endpoints in self._endpoints_by_status.items()
            }
            unique_ips = len(self._unique_ips)
        return {
            "total_requests": sum(by_status.values()),
            "by_status": by_status,
            "endpoints_by_status": endpoints_by_status,
            "unique_ips": unique_ips,
        }

    def clear(self) -> None:
        """Reset all collected activity (used by tests)."""
        with self._lock:
            self._status_counts.clear()
            self._endpoints_by_status.clear()
            self._unique_ips.clear()
