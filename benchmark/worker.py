"""Run exactly one isolated timing or memory measurement."""

from __future__ import annotations

import argparse
import csv
import gc
import json
from pathlib import Path
from time import perf_counter
from typing import Any

from benchmark.monitor import MemoryMonitor
from benchmark.statistics import calculate_metrics
from engine.base import SearchEngine
from engine.baseline import BaselineEngine
from engine.data_io import load_queries, load_records
from engine.indexed import IndexedEngine
from engine.indexed_cache import IndexedCacheEngine


def create_engine(strategy: str, cache_capacity: int) -> SearchEngine:
    if strategy == "baseline":
        return BaselineEngine()
    if strategy == "indexed":
        return IndexedEngine()
    if strategy == "indexed_cache":
        return IndexedCacheEngine(cache_capacity)
    raise ValueError(f"未知策略: {strategy}")


def run_warmup(records: list[dict[str, Any]], queries: list[dict[str, Any]], strategy: str, cache_capacity: int) -> None:
    engine = create_engine(strategy, cache_capacity)
    engine.build(records)
    for query in queries:
        engine.search(query)


def _write_json(path: str | Path, payload: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _write_query_rows(path: str | Path, rows: list[dict[str, Any]]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "query_id",
        "query_type",
        "elapsed_ms",
        "result_count",
        "cache_hit",
    ]
    with target.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def run_timing(args: argparse.Namespace, records: list[dict[str, Any]], queries: list[dict[str, Any]], warmup: list[dict[str, Any]]) -> dict[str, Any]:
    run_warmup(records, warmup, args.strategy, args.cache_capacity)
    engine = create_engine(args.strategy, args.cache_capacity)

    build_start = perf_counter()
    engine.build(records)
    build_time_ms = (perf_counter() - build_start) * 1000.0

    query_rows: list[dict[str, Any]] = []
    for query in queries:
        result, elapsed_ms = engine.search_timed(query)
        cache_hit: bool | None = None
        if isinstance(engine, IndexedCacheEngine):
            cache_hit = engine.last_cache_hit()
        query_rows.append(
            {
                "query_id": query.get("query_id"),
                "query_type": query["type"],
                "elapsed_ms": f"{elapsed_ms:.9f}",
                "result_count": len(result),
                "cache_hit": "" if cache_hit is None else str(cache_hit).lower(),
            }
        )
    elapsed_seconds = sum(float(row["elapsed_ms"]) for row in query_rows) / 1000.0

    cache_stats = (
        engine.cache_stats() if isinstance(engine, IndexedCacheEngine) else None
    )
    metrics = calculate_metrics(
        [float(row["elapsed_ms"]) for row in query_rows],
        elapsed_seconds,
        cache_stats,
    )
    _write_query_rows(args.query_output, query_rows)
    return {
        "success": True,
        "strategy": args.strategy,
        "repeat": args.repeat,
        "workload_name": args.workload_name,
        "build_time_ms": build_time_ms,
        **metrics,
        "cache_stats": cache_stats,
    }


def run_memory(args: argparse.Namespace, records: list[dict[str, Any]], queries: list[dict[str, Any]], warmup: list[dict[str, Any]]) -> dict[str, Any]:
    run_warmup(records, warmup, args.strategy, args.cache_capacity)
    gc.collect()
    monitor = MemoryMonitor()
    monitor.start()
    engine = create_engine(args.strategy, args.cache_capacity)
    engine.build(records)
    for query in queries:
        engine.search(query)
    snapshot = monitor.stop()
    return {
        "success": True,
        "strategy": args.strategy,
        "repeat": args.repeat,
        "workload_name": args.workload_name,
        "tracemalloc_current_mb": snapshot.current_mb,
        "tracemalloc_peak_mb": snapshot.peak_mb,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one isolated benchmark pass.")
    parser.add_argument(
        "--strategy",
        choices=["baseline", "indexed", "indexed_cache"],
        required=True,
    )
    parser.add_argument("--data", required=True)
    parser.add_argument("--workload", required=True)
    parser.add_argument("--warmup", required=True)
    parser.add_argument("--workload-name", required=True)
    parser.add_argument("--repeat", type=int, required=True)
    parser.add_argument("--cache-capacity", type=int, required=True)
    parser.add_argument("--mode", choices=["timing", "memory"], required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--query-output", default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        if args.repeat <= 0:
            raise ValueError("repeat 必须是正整数")
        records = load_records(args.data)
        queries = load_queries(args.workload)
        warmup = load_queries(args.warmup)
        if args.mode == "timing":
            if not args.query_output:
                raise ValueError("timing 模式必须提供 --query-output")
            payload = run_timing(args, records, queries, warmup)
        else:
            payload = run_memory(args, records, queries, warmup)
        _write_json(args.result, payload)
    except Exception as error:
        _write_json(
            args.result,
            {
                "success": False,
                "strategy": args.strategy,
                "repeat": args.repeat,
                "workload_name": args.workload_name,
                "error_type": type(error).__name__,
                "error": str(error),
            },
        )
        raise


if __name__ == "__main__":
    main()
