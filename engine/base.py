"""Shared interface for all search strategies."""

from __future__ import annotations

from abc import ABC, abstractmethod
from time import perf_counter
from typing import Any


class SearchEngine(ABC):
    """Common build/search interface used by baseline and optimized engines."""

    @abstractmethod
    def name(self) -> str:
        """Return the stable strategy name used in experiment output."""

    @abstractmethod
    def build(self, records: list[dict[str, Any]]) -> None:
        """Prepare the strategy using the provided records."""

    @abstractmethod
    def search(self, query: dict[str, Any]) -> list[int]:
        """Return matching IDs sorted in ascending order."""

    def search_timed(self, query: dict[str, Any]) -> tuple[list[int], float]:
        """Run one query and return its result and elapsed milliseconds."""
        start = perf_counter()
        result = self.search(query)
        elapsed_ms = (perf_counter() - start) * 1000.0
        return result, elapsed_ms
