from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from benchmark.monitor import MemoryMonitor
from benchmark.runner import run_benchmark
from benchmark.statistics import calculate_metrics, percentile_nearest_rank
from data_generator.generate import (
    DEFAULT_CONFIG,
    generate_dataset,
    load_config,
)


ROOT = Path(__file__).resolve().parents[1]


class BenchmarkStatisticsTests(unittest.TestCase):
    def test_nearest_rank_p95(self) -> None:
        self.assertEqual(percentile_nearest_rank(list(range(1, 101)), 95), 95)
        self.assertEqual(percentile_nearest_rank([10, 20, 30, 40], 95), 40)

    def test_calculate_metrics(self) -> None:
        metrics = calculate_metrics(
            latencies_ms=[1.0, 2.0, 3.0, 4.0],
            elapsed_seconds=0.02,
            cache_stats={
                "capacity": 2,
                "size": 1,
                "hits": 1,
                "misses": 3,
                "inserts": 3,
                "evictions": 2,
            },
        )
        self.assertEqual(metrics["qps"], 200.0)
        self.assertEqual(metrics["mean_ms"], 2.5)
        self.assertEqual(metrics["p95_ms"], 4.0)
        self.assertEqual(metrics["cache_hit_rate"], 0.25)

    def test_memory_monitor_returns_nonnegative_values(self) -> None:
        monitor = MemoryMonitor()
        monitor.start()
        allocation = [index for index in range(1000)]
        snapshot = monitor.stop()
        self.assertTrue(allocation)
        self.assertGreaterEqual(snapshot.current_mb, 0.0)
        self.assertGreaterEqual(snapshot.peak_mb, snapshot.current_mb)


class BenchmarkRunnerTests(unittest.TestCase):
    def test_isolated_runner_writes_raw_and_aggregate_results(self) -> None:
        config = load_config(DEFAULT_CONFIG)
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            data_path = temp / "records.csv"
            output_dir = temp / "output"
            generate_dataset(config, data_path)

            result = run_benchmark(
                data_path=data_path,
                workload_paths=[ROOT / "workloads" / "cold_unique.jsonl"],
                warmup_path=ROOT / "workloads" / "warmup.jsonl",
                output_dir=output_dir,
                strategies=["baseline"],
                repeats=1,
                cache_capacity=config["cache_capacity"],
            )

            self.assertEqual(result["run_count"], 1)
            runs_path = output_dir / "raw" / "runs.csv"
            aggregate_path = output_dir / "summary" / "aggregate.csv"
            query_path = (
                output_dir
                / "raw"
                / "cold_unique"
                / "baseline"
                / "run-01-queries.csv"
            )
            self.assertTrue(runs_path.exists())
            self.assertTrue(aggregate_path.exists())

            with runs_path.open("r", encoding="utf-8", newline="") as file:
                runs = list(csv.DictReader(file))
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["strategy"], "baseline")
            self.assertGreater(float(runs[0]["qps"]), 0)
            self.assertGreaterEqual(float(runs[0]["p95_ms"]), 0)
            self.assertGreaterEqual(float(runs[0]["tracemalloc_peak_mb"]), 0)

            with query_path.open("r", encoding="utf-8", newline="") as file:
                query_rows = list(csv.DictReader(file))
            self.assertEqual(len(query_rows), 100)

    def test_failed_round_is_preserved_and_excluded_from_aggregate(self) -> None:
        config = load_config(DEFAULT_CONFIG)
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            data_path = temp / "records.csv"
            output_dir = temp / "output"
            invalid_workload = temp / "invalid.jsonl"
            invalid_workload.write_text(
                '{"query_id":1,"type":"invalid"}\n',
                encoding="utf-8",
            )
            generate_dataset(config, data_path)

            result = run_benchmark(
                data_path=data_path,
                workload_paths=[
                    ROOT / "workloads" / "cold_unique.jsonl",
                    invalid_workload,
                ],
                warmup_path=ROOT / "workloads" / "warmup.jsonl",
                output_dir=output_dir,
                strategies=["baseline"],
                repeats=1,
                cache_capacity=config["cache_capacity"],
            )

            self.assertEqual(result["run_count"], 2)
            self.assertEqual(result["success_count"], 1)
            self.assertEqual(result["failure_count"], 1)

            with (output_dir / "raw" / "runs.csv").open(
                "r", encoding="utf-8", newline=""
            ) as file:
                runs = list(csv.DictReader(file))
            self.assertEqual(len(runs), 2)
            self.assertEqual(runs[0]["success"], "True")
            self.assertEqual(runs[1]["success"], "False")
            self.assertIn("QueryValidationError", runs[1]["error_message"])

            failed_json = (
                output_dir
                / "raw"
                / "invalid"
                / "baseline"
                / "run-01-timing.json"
            )
            self.assertTrue(failed_json.exists())
            failed = json.loads(failed_json.read_text(encoding="utf-8"))
            self.assertFalse(failed["success"])
            self.assertEqual(failed["error_type"], "QueryValidationError")

            with (output_dir / "summary" / "aggregate.csv").open(
                "r", encoding="utf-8", newline=""
            ) as file:
                aggregate = list(csv.DictReader(file))
            self.assertEqual(len(aggregate), 1)
            self.assertEqual(aggregate[0]["workload_name"], "cold_unique")


if __name__ == "__main__":
    unittest.main()
