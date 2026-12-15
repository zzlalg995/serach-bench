"""Unoptimized full-scan baseline and a small development timing command."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from engine.base import SearchEngine
from engine.data_io import load_queries, load_records
from engine.query import QUERY_TYPES, QueryValidationError, validate_query


ROOT = Path(__file__).resolve().parents[1]


class BaselineEngine(SearchEngine):
    """Correct but deliberately unoptimized full scan."""

    def __init__(self) -> None:
        self._records: list[dict[str, Any]] | None = None

    def name(self) -> str:
        return "baseline"

    def build(self, records: list[dict[str, Any]]) -> None:
        self._records = list(records)

    def search(self, query: dict[str, Any]) -> list[int]:
        if self._records is None:
            raise RuntimeError("调用 search 前必须先调用 build")
        validate_query(query)

        matches: list[int] = []
        for record in self._records:
            if self._matches(record, query):
                matches.append(int(record["id"]))
        matches.sort()
        return matches

    @staticmethod
    def _matches(record: dict[str, Any], query: dict[str, Any]) -> bool:
        query_type = query["type"]
        if query_type == "id_eq":
            return int(record["id"]) == query["value"]
        if query_type == "category_eq":
            return record["category"] == query["value"]
        if query_type == "region_status":
            return (
                record["region"] == query["region"]
                and record["status"] == query["status"]
            )
        if query_type == "score_range":
            score = int(record["score"])
            return query["min"] <= score <= query["max"]
        if query_type == "tag_prefix":
            return str(record["tag"]).startswith(query["prefix"])
        raise AssertionError(f"validate_query 未拦截未知类型: {query_type}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the first queries with the full-scan baseline."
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
        "--limit",
        type=int,
        default=5,
        help="Only run the first N queries for this development check.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.limit <= 0:
        raise ValueError("limit 必须是正整数")

    records = load_records(args.data)
    queries = load_queries(args.workload)[: args.limit]
    engine = BaselineEngine()
    engine.build(records)

    print(f"strategy={engine.name()}")
    print(f"records={len(records)}")
    for query in queries:
        result, elapsed_ms = engine.search_timed(query)
        print(
            f"query_id={query.get('query_id')} "
            f"type={query['type']} "
            f"result_count={len(result)} "
            f"elapsed_ms={elapsed_ms:.6f}"
        )


if __name__ == "__main__":
    main()
