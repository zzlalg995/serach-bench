"""Compare query results across strategies without including timing."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from engine.base import SearchEngine
from engine.baseline import BaselineEngine
from engine.data_io import load_queries, load_records
from engine.indexed import IndexedEngine
from engine.indexed_cache import IndexedCacheEngine


ROOT = Path(__file__).resolve().parents[1]


def _first_difference(expected: list[int], actual: list[int]) -> int | None:
    for index, (left, right) in enumerate(zip(expected, actual)):
        if left != right:
            return index
    if len(expected) != len(actual):
        return min(len(expected), len(actual))
    return None


def validate_engines(
    engines: list[SearchEngine],
    queries: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare every engine result with the first engine, without timing."""
    if len(engines) < 2:
        raise ValueError("至少需要两个策略才能进行结果一致性检查")

    expected_engine = engines[0]
    mismatches: list[dict[str, Any]] = []
    for query in queries:
        expected = expected_engine.search(query)
        for engine in engines[1:]:
            actual = engine.search(query)
            if actual != expected:
                mismatches.append(
                    {
                        "query_id": query.get("query_id"),
                        "type": query.get("type"),
                        "expected_engine": expected_engine.name(),
                        "expected_count": len(expected),
                        "actual_engine": engine.name(),
                        "actual_count": len(actual),
                        "first_different_index": _first_difference(expected, actual),
                    }
                )

    return {
        "engines": [engine.name() for engine in engines],
        "query_count": len(queries),
        "consistent": not mismatches,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare baseline and indexed results on a fixed workload."
    )
    parser.add_argument(
        "--data",
        default=str(ROOT / "data" / "records.csv"),
        help="Dataset CSV path.",
    )
    parser.add_argument(
        "--workload",
        default=str(ROOT / "workloads" / "cold_unique.jsonl"),
        help="Workload JSON Lines path.",
    )
    parser.add_argument(
        "--include-cache",
        action="store_true",
        help="Also compare indexed_cache with baseline.",
    )
    parser.add_argument(
        "--cache-capacity",
        type=int,
        default=32,
        help="LRU capacity used with --include-cache.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    records = load_records(args.data)
    queries = load_queries(args.workload)
    baseline = BaselineEngine()
    indexed = IndexedEngine()
    baseline.build(records)
    indexed.build(records)

    engines: list[SearchEngine] = [baseline, indexed]
    if args.include_cache:
        cached_index = IndexedCacheEngine(args.cache_capacity)
        cached_index.build(records)
        engines.append(cached_index)

    report = validate_engines(engines, queries)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["consistent"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
