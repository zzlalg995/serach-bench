from __future__ import annotations

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from data_generator.generate import DEFAULT_CONFIG, load_config
from workloads.generate_queries import (
    QUERY_TYPES,
    generate_workloads,
    query_key,
)


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


class WorkloadGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(DEFAULT_CONFIG)

    def test_workloads_have_expected_counts_and_query_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            generate_workloads(self.config, output_dir=temp_dir)
            for name in ("cold_unique", "mixed_hot"):
                queries = read_jsonl(Path(temp_dir) / "workloads" / f"{name}.jsonl")
                expected = self.config["queries_per_type"] * len(QUERY_TYPES)
                self.assertEqual(len(queries), expected)
                self.assertEqual(
                    [query["query_id"] for query in queries],
                    list(range(1, expected + 1)),
                )
                counts = Counter(query["type"] for query in queries)
                self.assertEqual(
                    counts,
                    Counter(
                        {
                            query_type: self.config["queries_per_type"]
                            for query_type in QUERY_TYPES
                        }
                    ),
                )

    def test_cold_workload_contains_no_duplicate_queries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest = generate_workloads(self.config, output_dir=temp_dir)
            self.assertEqual(
                manifest["cold_unique"]["unique_query_count"],
                manifest["cold_unique"]["query_count"],
            )

    def test_mixed_workload_contains_real_repeated_queries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest = generate_workloads(self.config, output_dir=temp_dir)
            self.assertLess(
                manifest["mixed_hot"]["unique_query_count"],
                manifest["mixed_hot"]["query_count"],
            )
            self.assertGreater(
                manifest["mixed_hot"]["repeated_occurrence_count"],
                0,
            )
            self.assertGreaterEqual(
                manifest["mixed_hot"]["max_occurrences_of_one_query"],
                2,
            )

    def test_generation_is_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as first_dir:
            with tempfile.TemporaryDirectory() as second_dir:
                first = generate_workloads(self.config, output_dir=first_dir)
                second = generate_workloads(self.config, output_dir=second_dir)
                self.assertEqual(first, second)

    def test_all_query_parameters_are_in_domain(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            generate_workloads(self.config, output_dir=temp_dir)
            queries = read_jsonl(
                Path(temp_dir) / "workloads" / "cold_unique.jsonl"
            )
            for query in queries:
                query_type = query["type"]
                if query_type == "id_eq":
                    self.assertLess(query["value"], self.config["record_count"])
                elif query_type == "category_eq":
                    self.assertGreaterEqual(int(query["value"][1:]), 0)
                    self.assertLess(
                        int(query["value"][1:]),
                        self.config["category_count"],
                    )
                elif query_type == "region_status":
                    self.assertLess(
                        int(query["region"][1:]),
                        self.config["region_count"],
                    )
                    self.assertLess(
                        int(query["status"][1:]),
                        self.config["status_count"],
                    )
                elif query_type == "score_range":
                    self.assertGreaterEqual(query["min"], self.config["score_min"])
                    self.assertLessEqual(query["max"], self.config["score_max"])
                    self.assertLessEqual(query["min"], query["max"])
                elif query_type == "tag_prefix":
                    self.assertTrue(query["prefix"].startswith("tag_"))

    def test_warmup_is_counted_and_disjoint_from_formal_workloads(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest = generate_workloads(self.config, output_dir=temp_dir)
            base = Path(temp_dir) / "workloads"
            warmup = read_jsonl(base / "warmup.jsonl")
            cold = read_jsonl(base / "cold_unique.jsonl")
            mixed = read_jsonl(base / "mixed_hot.jsonl")

            self.assertEqual(len(warmup), self.config["warmup_query_count"])
            warmup_keys = {query_key(query) for query in warmup}
            cold_keys = {query_key(query) for query in cold}
            mixed_keys = {query_key(query) for query in mixed}
            self.assertFalse(warmup_keys & cold_keys)
            self.assertFalse(warmup_keys & mixed_keys)
            self.assertEqual(manifest["warmup"]["query_count"], 100)


if __name__ == "__main__":
    unittest.main()
