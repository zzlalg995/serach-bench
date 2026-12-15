"""Metric calculations used by one benchmark run and repeat summaries."""

from __future__ import annotations

import math
from typing import Any


def percentile_nearest_rank(values: list[float], percentile: float) -> float:
    if not values:
        raise ValueError("空列表不能计算分位数")
    if not 0 < percentile <= 100:
        raise ValueError("percentile 必须在0到100之间")
    ordered = sorted(values)
    position = math.ceil(percentile / 100.0 * len(ordered))
    return ordered[position - 1]


def calculate_metrics(
    latencies_ms: list[float],
    elapsed_seconds: float,
    cache_stats: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Calculate QPS, mean and nearest-rank P95 for one formal query phase."""
    if not latencies_ms:
        raise ValueError("至少需要一条查询延迟")
    if elapsed_seconds <= 0:
        raise ValueError("正式查询耗时必须大于0")

    metrics: dict[str, Any] = {
        "query_count": len(latencies_ms),
        "elapsed_seconds": elapsed_seconds,
        "qps": len(latencies_ms) / elapsed_seconds,
        "mean_ms": sum(latencies_ms) / len(latencies_ms),
        "p95_ms": percentile_nearest_rank(latencies_ms, 95.0),
    }
    if cache_stats is not None:
        lookups = cache_stats["hits"] + cache_stats["misses"]
        metrics["cache_hit_rate"] = (
            cache_stats["hits"] / lookups if lookups else None
        )
    return metrics
