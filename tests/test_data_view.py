from __future__ import annotations

import unittest
from pathlib import Path

from app.data_view import (
    available_sizes,
    available_strategies,
    available_workloads,
    filter_aggregate,
    load_aggregate,
    load_query_trace,
)


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "formal-20261215"


class DataViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rows = load_aggregate(RESULTS / "summary" / "aggregate.csv")

    def test_aggregate_contains_three_sizes_and_three_strategies(self) -> None:
        self.assertEqual(len(self.rows), 18)
        self.assertEqual(available_sizes(self.rows), [10000, 50000, 100000])
        self.assertEqual(
            available_workloads(self.rows),
            ["cold_unique", "mixed_hot"],
        )
        self.assertEqual(
            available_strategies(self.rows),
            ["baseline", "indexed", "indexed_cache"],
        )

    def test_filter_keeps_expected_three_strategies(self) -> None:
        selected = filter_aggregate(
            self.rows,
            dataset_size=100000,
            workload_name="mixed_hot",
        )
        self.assertEqual(
            [row["strategy"] for row in selected],
            ["baseline", "indexed", "indexed_cache"],
        )
        cache = selected[-1]
        self.assertAlmostEqual(float(cache["cache_hit_rate"]), 0.2)

    def test_raw_trace_has_100_queries_and_cache_hits(self) -> None:
        trace = load_query_trace(
            RESULTS,
            dataset_size=100000,
            workload_name="mixed_hot",
            strategy="indexed_cache",
            repeat=1,
        )
        self.assertEqual(len(trace), 100)
        self.assertEqual(sum(item["cache_hit"] is True for item in trace), 20)

    def test_missing_trace_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_query_trace(
                RESULTS,
                dataset_size=123,
                workload_name="cold_unique",
                strategy="indexed",
            )


class StreamlitPageTests(unittest.TestCase):
    def test_page_starts_without_exception(self) -> None:
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(
            str(ROOT / "app" / "streamlit_app.py"),
            default_timeout=30,
        ).run()
        self.assertFalse(app.exception)
        self.assertGreaterEqual(len(app.selectbox), 2)


if __name__ == "__main__":
    unittest.main()
