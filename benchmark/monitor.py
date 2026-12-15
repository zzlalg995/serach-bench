"""Small wrapper around tracemalloc for a separate memory pass."""

from __future__ import annotations

import tracemalloc
from dataclasses import dataclass


@dataclass(frozen=True)
class MemorySnapshot:
    current_mb: float
    peak_mb: float


class MemoryMonitor:
    def start(self) -> None:
        if tracemalloc.is_tracing():
            raise RuntimeError("tracemalloc 已经在运行")
        tracemalloc.start()

    def stop(self) -> MemorySnapshot:
        if not tracemalloc.is_tracing():
            raise RuntimeError("tracemalloc 尚未启动")
        current_bytes, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        return MemorySnapshot(
            current_mb=current_bytes / (1024 * 1024),
            peak_mb=peak_bytes / (1024 * 1024),
        )
