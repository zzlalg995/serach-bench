"""Fixed-capacity LRU cache with explicit result-hit accounting."""

from __future__ import annotations

import json
from collections import OrderedDict
from typing import Any


def make_cache_key(query: dict[str, Any]) -> str:
    """Normalize a query while ignoring its workload identifier."""
    payload = {key: value for key, value in query.items() if key != "query_id"}
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


class LRUCache:
    """Store query result lists and evict the least recently used entry."""

    def __init__(self, capacity: int) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0:
            raise ValueError("cache capacity 必须是非负整数")
        self._capacity = capacity
        self._items: OrderedDict[str, list[int]] = OrderedDict()
        self._hits = 0
        self._misses = 0
        self._inserts = 0
        self._evictions = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def get(self, key: str) -> list[int] | None:
        if key not in self._items:
            self._misses += 1
            return None
        self._items.move_to_end(key)
        self._hits += 1
        return list(self._items[key])

    def put(self, key: str, value: list[int]) -> None:
        if self._capacity == 0:
            return
        self._inserts += 1
        if key in self._items:
            self._items[key] = list(value)
            self._items.move_to_end(key)
            return
        self._items[key] = list(value)
        if len(self._items) > self._capacity:
            self._items.popitem(last=False)
            self._evictions += 1

    def clear(self, *, reset_stats: bool = True) -> None:
        self._items.clear()
        if reset_stats:
            self._hits = 0
            self._misses = 0
            self._inserts = 0
            self._evictions = 0

    def stats(self) -> dict[str, int]:
        return {
            "capacity": self._capacity,
            "size": len(self._items),
            "hits": self._hits,
            "misses": self._misses,
            "inserts": self._inserts,
            "evictions": self._evictions,
        }
