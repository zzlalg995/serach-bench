from __future__ import annotations

import unittest

from engine.cache import LRUCache, make_cache_key


class LRUCacheTests(unittest.TestCase):
    def test_least_recently_used_entry_is_evicted(self) -> None:
        cache = LRUCache(2)
        cache.put("a", [1])
        cache.put("b", [2])
        self.assertEqual(cache.get("a"), [1])
        cache.put("c", [3])

        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), [1])
        self.assertEqual(cache.get("c"), [3])
        self.assertEqual(
            cache.stats(),
            {
                "capacity": 2,
                "size": 2,
                "hits": 3,
                "misses": 1,
                "inserts": 3,
                "evictions": 1,
            },
        )

    def test_zero_capacity_disables_storage(self) -> None:
        cache = LRUCache(0)
        cache.put("a", [1])
        self.assertIsNone(cache.get("a"))
        self.assertEqual(cache.stats()["size"], 0)

    def test_cached_list_is_returned_as_a_copy(self) -> None:
        cache = LRUCache(1)
        cache.put("a", [1, 2])
        returned = cache.get("a")
        self.assertIsNotNone(returned)
        returned.append(3)
        self.assertEqual(cache.get("a"), [1, 2])

    def test_query_id_does_not_change_cache_key(self) -> None:
        first = {"query_id": 1, "type": "id_eq", "value": 5}
        second = {"query_id": 2, "value": 5, "type": "id_eq"}
        self.assertEqual(make_cache_key(first), make_cache_key(second))

    def test_invalid_capacity_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            LRUCache(-1)


if __name__ == "__main__":
    unittest.main()
