"""Indexed search strategy with a fixed-capacity LRU result cache."""

from __future__ import annotations

from typing import Any

from engine.base import SearchEngine
from engine.cache import LRUCache, make_cache_key
from engine.indexed import IndexedEngine
from engine.query import validate_query


class IndexedCacheEngine(SearchEngine):
    """Return cached query results and fall back to the indexed strategy."""

    def __init__(self, cache_capacity: int) -> None:
        self._indexed = IndexedEngine()
        self._cache = LRUCache(cache_capacity)
        self._built = False

    def name(self) -> str:
        return "indexed_cache"

    def build(self, records: list[dict[str, Any]]) -> None:
        self._indexed.build(records)
        self._cache.clear(reset_stats=True)
        self._built = True

    def search(self, query: dict[str, Any]) -> list[int]:
        if not self._built:
            raise RuntimeError("调用 search 前必须先调用 build")
        validate_query(query)
        key = make_cache_key(query)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        result = self._indexed.search(query)
        self._cache.put(key, result)
        return result

    def cache_stats(self) -> dict[str, int]:
        return self._cache.stats()
