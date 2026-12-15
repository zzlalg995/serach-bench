"""Load and filter saved benchmark results without recalculating performance."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


NUMERIC_AGGREGATE_FIELDS = {
    "dataset_size": int,
    "repeat_count": int,
    "qps": float,
    "mean_ms": float,
    "p95_ms": float,
    "build_time_ms": float,
    "tracemalloc_current_mb": float,
    "tracemalloc_peak_mb": float,
    "cache_hit_rate": float,
    "cache_hits": float,
    "cache_misses": float,
    "cache_evictions": float,
}
QUERY_FIELDS = {
    "query_id": int,
    "elapsed_ms": float,
    "result_count": int,
}


def _convert_row(row: dict[str, str], conversions: dict[str, type]) -> dict[str, Any]:
    converted: dict[str, Any] = dict(row)
    for field, converter in conversions.items():
        value = converted.get(field, "")
        if value not in {"", None}:
            converted[field] = converter(value)
    return converted


def load_aggregate(path: str | Path) -> list[dict[str, Any]]:
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"找不到汇总结果文件: {source}")
    with source.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError("汇总结果文件为空")
    return [_convert_row(row, NUMERIC_AGGREGATE_FIELDS) for row in rows]


def available_sizes(rows: list[dict[str, Any]]) -> list[int]:
    return sorted({int(row["dataset_size"]) for row in rows})


def available_workloads(rows: list[dict[str, Any]]) -> list[str]:
    return sorted({str(row["workload_name"]) for row in rows})


def available_strategies(rows: list[dict[str, Any]]) -> list[str]:
    preferred = ["baseline", "indexed", "indexed_cache"]
    present = {str(row["strategy"]) for row in rows}
    return [strategy for strategy in preferred if strategy in present]


def repeat_options(manifest: dict[str, Any]) -> list[int]:
    repeats = manifest.get("repeats")
    if isinstance(repeats, bool) or not isinstance(repeats, int) or repeats <= 0:
        raise ValueError("实验清单中的 repeats 必须是正整数")
    return list(range(1, repeats + 1))


def filter_aggregate(
    rows: list[dict[str, Any]],
    *,
    dataset_size: int,
    workload_name: str,
    strategies: list[str] | None = None,
) -> list[dict[str, Any]]:
    selected = [
        row
        for row in rows
        if int(row["dataset_size"]) == dataset_size
        and row["workload_name"] == workload_name
        and (strategies is None or row["strategy"] in strategies)
    ]
    order = {name: index for index, name in enumerate(["baseline", "indexed", "indexed_cache"])}
    return sorted(selected, key=lambda row: order.get(str(row["strategy"]), 99))


def load_query_trace(
    results_root: str | Path,
    *,
    dataset_size: int,
    workload_name: str,
    strategy: str,
    repeat: int = 1,
) -> list[dict[str, Any]]:
    path = (
        Path(results_root)
        / "sizes"
        / str(dataset_size)
        / "raw"
        / workload_name
        / strategy
        / f"run-{repeat:02d}-queries.csv"
    )
    if not path.exists():
        raise FileNotFoundError(f"找不到逐条查询结果: {path}")
    with path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    converted: list[dict[str, Any]] = []
    for row in rows:
        item = _convert_row(row, QUERY_FIELDS)
        if item.get("cache_hit") == "true":
            item["cache_hit"] = True
        elif item.get("cache_hit") == "false":
            item["cache_hit"] = False
        else:
            item["cache_hit"] = None
        converted.append(item)
    return converted
