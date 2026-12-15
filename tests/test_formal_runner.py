from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from benchmark.formal_runner import run_formal_experiments
from data_generator.generate import DEFAULT_CONFIG, load_config


ROOT = Path(__file__).resolve().parents[1]


class FormalRunnerTests(unittest.TestCase):
    def test_one_small_size_creates_combined_manifest_and_results(self) -> None:
        project_config = load_config(DEFAULT_CONFIG)
        with tempfile.TemporaryDirectory() as temp_dir:
            experiment = {
                "dataset_sizes": [20],
                "workloads": ["workloads/cold_unique.jsonl"],
                "warmup": "workloads/warmup.jsonl",
                "strategies": ["baseline"],
                "repeats": 1,
                "cache_capacity": 32,
                "data_directory": str(Path(temp_dir) / "data"),
                "output_directory": "unused-in-test",
            }
            output = Path(temp_dir) / "formal"
            manifest = run_formal_experiments(
                experiment,
                project_config,
                output_dir=output,
            )

            self.assertEqual(manifest["completed_run_count"], 1)
            self.assertEqual(manifest["aggregate_group_count"], 1)
            manifest_path = output / "summary" / "experiment_manifest.json"
            self.assertTrue(manifest_path.exists())
            self.assertEqual(
                manifest["correctness_gate"],
                "passed_before_benchmark",
            )
            self.assertTrue(
                (output / "sizes" / "20" / "summary" / "correctness.json").exists()
            )
            self.assertEqual(
                json.loads(manifest_path.read_text(encoding="utf-8"))["datasets"][0][
                    "dataset_size"
                ],
                20,
            )

            with (output / "summary" / "aggregate.csv").open(
                "r", encoding="utf-8", newline=""
            ) as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["dataset_size"], "20")
            self.assertEqual(rows[0]["strategy"], "baseline")

if __name__ == "__main__":
    unittest.main()
