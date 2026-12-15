from __future__ import annotations

import unittest
from pathlib import Path

from data_generator.generate import DEFAULT_CONFIG, generate_records, load_config
from engine.baseline import BaselineEngine
from engine.data_io import load_queries
from engine.indexed import IndexedEngine
from engine.validator import validate_engines


ROOT = Path(__file__).resolve().parents[1]


class IndexedEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.records = [
            {
                "id": 4,
                "category": "c01",
                "region": "r2",
                "status": "s1",
                "score": 500,
                "tag": "tag_0102",
            },
            {
                "id": 1,
                "category": "c02",
                "region": "r1",
                "status": "s0",
                "score": 900,
                "tag": "tag_0201",
            },
            {
                "id": 3,
                "category": "c01",
                "region": "r2",
                "status": "s0",
                "score": 200,
                "tag": "tag_0110",
            },
            {
                "id": 2,
                "category": "c03",
                "region": "r1",
                "status": "s0",
                "score": 500,
                "tag": "tag_0199",
            },
        ]
        self.engine = IndexedEngine()
        self.engine.build(self.records)

    def test_five_query_types_return_expected_sorted_ids(self) -> None:
        cases = [
            ({"type": "id_eq", "value": 4}, [4]),
            ({"type": "category_eq", "value": "c01"}, [3, 4]),
            (
                {"type": "region_status", "region": "r1", "status": "s0"},
                [1, 2],
            ),
            ({"type": "score_range", "min": 200, "max": 500}, [2, 3, 4]),
            ({"type": "tag_prefix", "prefix": "tag_01"}, [2, 3, 4]),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual(self.engine.search(query), expected)

    def test_no_match_returns_empty_list(self) -> None:
        self.assertEqual(
            self.engine.search({"type": "category_eq", "value": "c99"}),
            [],
        )

    def test_search_before_build_is_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            IndexedEngine().search({"type": "id_eq", "value": 1})

    def test_duplicate_record_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            IndexedEngine().build([self.records[0], self.records[0]])

    def test_all_100_cold_queries_match_baseline(self) -> None:
        config = load_config(DEFAULT_CONFIG)
        records = generate_records(config)
        queries = load_queries(ROOT / "workloads" / "cold_unique.jsonl")
        baseline = BaselineEngine()
        indexed = IndexedEngine()
        baseline.build(records)
        indexed.build(records)

        report = validate_engines([baseline, indexed], queries)
        self.assertEqual(report["query_count"], 100)
        self.assertTrue(report["consistent"], report["mismatches"])
        self.assertEqual(report["mismatch_count"], 0)


if __name__ == "__main__":
    unittest.main()
