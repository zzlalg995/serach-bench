from __future__ import annotations

import unittest
from pathlib import Path

from data_generator.generate import DEFAULT_CONFIG, generate_records, load_config
from engine.baseline import BaselineEngine
from engine.data_io import load_queries
from engine.indexed import IndexedEngine
from engine.indexed_cache import IndexedCacheEngine
from engine.validator import validate_engines


ROOT = Path(__file__).resolve().parents[1]


class IndexedCacheEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(DEFAULT_CONFIG)
        cls.records = generate_records(cls.config)

    def engines(self) -> list:
        baseline = BaselineEngine()
        indexed = IndexedEngine()
        cached = IndexedCacheEngine(self.config["cache_capacity"])
        for engine in (baseline, indexed, cached):
            engine.build(self.records)
        return [baseline, indexed, cached]

    def test_both_workloads_match_across_all_three_strategies(self) -> None:
        for workload_name in ("cold_unique", "mixed_hot"):
            with self.subTest(workload=workload_name):
                queries = load_queries(
                    ROOT / "workloads" / f"{workload_name}.jsonl"
                )
                report = validate_engines(self.engines(), queries)
                self.assertEqual(report["query_count"], 100)
                self.assertTrue(report["consistent"], report["mismatches"])
                self.assertEqual(report["mismatch_count"], 0)

    def test_mixed_hot_workload_has_hits_and_cold_workload_does_not(self) -> None:
        cold_queries = load_queries(ROOT / "workloads" / "cold_unique.jsonl")
        mixed_queries = load_queries(ROOT / "workloads" / "mixed_hot.jsonl")

        cold_engine = IndexedCacheEngine(self.config["cache_capacity"])
        cold_engine.build(self.records)
        for query in cold_queries:
            cold_engine.search(query)
        cold_stats = cold_engine.cache_stats()
        self.assertEqual(cold_stats["hits"], 0)
        self.assertEqual(cold_stats["misses"], 100)

        mixed_engine = IndexedCacheEngine(self.config["cache_capacity"])
        mixed_engine.build(self.records)
        for query in mixed_queries:
            mixed_engine.search(query)
        mixed_stats = mixed_engine.cache_stats()
        self.assertGreater(mixed_stats["hits"], 0)
        self.assertGreater(mixed_stats["misses"], 0)

    def test_empty_result_is_cached_as_a_hit(self) -> None:
        engine = IndexedCacheEngine(2)
        engine.build(self.records)
        query = {"type": "category_eq", "value": "c99"}
        self.assertEqual(engine.search(query), [])
        self.assertFalse(engine.last_cache_hit())
        self.assertEqual(engine.search(query), [])
        self.assertTrue(engine.last_cache_hit())
        stats = engine.cache_stats()
        self.assertEqual(stats["hits"], 1)
        self.assertEqual(stats["misses"], 1)

    def test_search_before_build_is_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            IndexedCacheEngine(2).search({"type": "id_eq", "value": 1})


if __name__ == "__main__":
    unittest.main()
