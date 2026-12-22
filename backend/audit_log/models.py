"""Immutable activity log entry."""

from __future__ import annotations

from collections import namedtuple

LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])
