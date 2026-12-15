from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from data_generator.generate import (
    DEFAULT_CONFIG,
    FIELDS,
    calculate_sha256,
    generate_dataset,
    load_config,
)


class DataGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(DEFAULT_CONFIG)

    def test_fixed_seed_generates_the_same_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            first = Path(temp_dir) / "first.csv"
            second = Path(temp_dir) / "second.csv"

            first_result = generate_dataset(self.config, first)
            second_result = generate_dataset(self.config, second)

            self.assertEqual(first_result["sha256"], second_result["sha256"])
            self.assertEqual(calculate_sha256(first), calculate_sha256(second))

    def test_default_dataset_has_expected_shape_and_ranges(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "records.csv"
            result = generate_dataset(self.config, output)

            self.assertEqual(result["record_count"], 100)
            with output.open("r", encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                self.assertEqual(reader.fieldnames, FIELDS)
                rows = list(reader)

            self.assertEqual(len(rows), 100)
            self.assertEqual([int(row["id"]) for row in rows], list(range(100)))

            for row in rows:
                self.assertRegex(row["category"], r"^c\d{2}$")
                self.assertRegex(row["region"], r"^r[0-7]$")
                self.assertRegex(row["status"], r"^s[0-3]$")
                self.assertGreaterEqual(int(row["score"]), 0)
                self.assertLessEqual(int(row["score"]), 1000)
                self.assertRegex(row["tag"], r"^tag_\d{4}$")

    def test_record_count_override_does_not_modify_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "five.csv"
            original = json.dumps(self.config, sort_keys=True)
            result = generate_dataset(self.config, output, record_count=5)

            self.assertEqual(result["record_count"], 5)
            self.assertEqual(original, json.dumps(self.config, sort_keys=True))

    def test_invalid_record_count_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "invalid.csv"
            with self.assertRaises(ValueError):
                generate_dataset(self.config, output, record_count=0)


if __name__ == "__main__":
    unittest.main()
