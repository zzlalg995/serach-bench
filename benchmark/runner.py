"""Coordinate isolated benchmark workers and save raw plus aggregate results."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any

from engine.data_io import load_records


ROOT = Path(__file__).resolve().parents[1]
NUMERIC_FIELDS = [
    "qps",
    "mean_ms",
    "p95_ms",
    "build_time_ms",
    "tracemalloc_current_mb",
    "tracemalloc_peak_mb",
    "cache_hit_rate",
    "cache_hits",
    "cache_misses",
    "cache_evictions",
]


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def current_git_commit() -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else "unknown"


def _run_worker(command: list[str]) -> dict[str, Any]:
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"worker 执行失败，返回码 {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return {}


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _aggregate(run_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in run_rows:
        if row.get("success") is not True:
            continue
        groups.setdefault((row["workload_name"], row["strategy"]), []).append(row)

    output: list[dict[str, Any]] = []
    for (workload_name, strategy), rows in groups.items():
        aggregate: dict[str, Any] = {
            "workload_name": workload_name,
            "strategy": strategy,
            "repeat_count": len(rows),
        }
        for field in NUMERIC_FIELDS:
            values = [
                float(row[field])
                for row in rows
                if row.get(field) not in {"", None}
            ]
            aggregate[field] = statistics.median(values) if values else ""
        output.append(aggregate)
    return output


def run_benchmark(
    *,
    data_path: str | Path,
    workload_paths: list[str | Path],
    warmup_path: str | Path,
    output_dir: str | Path,
    strategies: list[str],
    repeats: int,
    cache_capacity: int,
) -> dict[str, Any]:
    if repeats <= 0:
        raise ValueError("repeats 必须是正整数")
    if cache_capacity < 0:
        raise ValueError("cache_capacity 必须是非负整数")
    data = Path(data_path).resolve()
    warmup = Path(warmup_path).resolve()
    output = Path(output_dir).resolve()
    records = load_records(data)
    dataset_sha = sha256_file(data)
    git_commit = current_git_commit()

    run_rows: list[dict[str, Any]] = []
    summary_fields = [
        "git_commit",
        "python_version",
        "dataset_size",
        "dataset_sha256",
        "workload_name",
        "workload_sha256",
        "strategy",
        "cache_capacity",
        "repeat_number",
        "query_count",
        "qps",
        "mean_ms",
        "p95_ms",
        "build_time_ms",
        "tracemalloc_current_mb",
        "tracemalloc_peak_mb",
        "cache_hit_rate",
        "cache_hits",
        "cache_misses",
        "cache_evictions",
        "success",
        "error_message",
    ]
    runs_path = output / "raw" / "runs.csv"
    _write_csv(runs_path, [], summary_fields)

    def load_worker_payload(path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    for workload_arg in workload_paths:
        workload = Path(workload_arg).resolve()
        workload_name = workload.stem
        workload_sha = sha256_file(workload)
        for repeat in range(1, repeats + 1):
            for strategy in strategies:
                base = output / "raw" / workload_name / strategy
                timing_json = base / f"run-{repeat:02d}-timing.json"
                memory_json = base / f"run-{repeat:02d}-memory.json"
                query_csv = base / f"run-{repeat:02d}-queries.csv"
                common = [
                    "--data",
                    str(data),
                    "--workload",
                    str(workload),
                    "--warmup",
                    str(warmup),
                    "--workload-name",
                    workload_name,
                    "--repeat",
                    str(repeat),
                    "--cache-capacity",
                    str(cache_capacity),
                    "--strategy",
                    strategy,
                ]
                error_message = ""
                try:
                    _run_worker(
                        [
                            sys.executable,
                            "-m",
                            "benchmark.worker",
                            *common,
                            "--mode",
                            "timing",
                            "--result",
                            str(timing_json),
                            "--query-output",
                            str(query_csv),
                        ]
                    )
                    _run_worker(
                        [
                            sys.executable,
                            "-m",
                            "benchmark.worker",
                            *common,
                            "--mode",
                            "memory",
                            "--result",
                            str(memory_json),
                        ]
                    )
                except Exception as error:
                    error_message = f"{type(error).__name__}: {error}"

                timing = load_worker_payload(timing_json)
                memory = load_worker_payload(memory_json)
                if not error_message:
                    for label, payload in (("timing", timing), ("memory", memory)):
                        if payload.get("success") is False:
                            error_message = (
                                f"{label}: {payload.get('error_type', 'Error')}: "
                                f"{payload.get('error', '')}"
                            )
                            break
                cache_stats = timing.get("cache_stats") or {}
                success = (
                    not error_message
                    and timing.get("success") is True
                    and memory.get("success") is True
                )
                run_rows.append(
                    {
                        "git_commit": git_commit,
                        "python_version": platform.python_version(),
                        "dataset_size": len(records),
                        "dataset_sha256": dataset_sha,
                        "workload_name": workload_name,
                        "workload_sha256": workload_sha,
                        "strategy": strategy,
                        "cache_capacity": cache_capacity,
                        "repeat_number": repeat,
                        "query_count": timing.get("query_count", ""),
                        "qps": timing.get("qps", ""),
                        "mean_ms": timing.get("mean_ms", ""),
                        "p95_ms": timing.get("p95_ms", ""),
                        "build_time_ms": timing.get("build_time_ms", ""),
                        "tracemalloc_current_mb": memory.get(
                            "tracemalloc_current_mb", ""
                        ),
                        "tracemalloc_peak_mb": memory.get("tracemalloc_peak_mb", ""),
                        "cache_hit_rate": timing.get("cache_hit_rate", ""),
                        "cache_hits": cache_stats.get("hits", ""),
                        "cache_misses": cache_stats.get("misses", ""),
                        "cache_evictions": cache_stats.get("evictions", ""),
                        "success": success,
                        "error_message": error_message,
                    }
                )
                # Write after every combination so a later exception cannot erase
                # completed or failed run evidence.
                _write_csv(runs_path, run_rows, summary_fields)

    aggregate_rows = _aggregate(run_rows)
    aggregate_fields = [
        "workload_name",
        "strategy",
        "repeat_count",
        *NUMERIC_FIELDS,
    ]
    _write_csv(
        output / "summary" / "aggregate.csv",
        aggregate_rows,
        aggregate_fields,
    )
    success_count = sum(row["success"] is True for row in run_rows)
    return {
        "run_count": len(run_rows),
        "success_count": success_count,
        "failure_count": len(run_rows) - success_count,
        "aggregate": aggregate_rows,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run isolated timing and memory measurements."
    )
    parser.add_argument("--data", default=str(ROOT / "data" / "records.csv"))
    parser.add_argument(
        "--workloads",
        nargs="+",
        default=[
            str(ROOT / "workloads" / "cold_unique.jsonl"),
            str(ROOT / "workloads" / "mixed_hot.jsonl"),
        ],
    )
    parser.add_argument(
        "--warmup",
        default=str(ROOT / "workloads" / "warmup.jsonl"),
    )
    parser.add_argument(
        "--strategies",
        nargs="+",
        default=["baseline", "indexed", "indexed_cache"],
    )
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--cache-capacity", type=int, default=32)
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "results" / "pilot"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_benchmark(
        data_path=args.data,
        workload_paths=args.workloads,
        warmup_path=args.warmup,
        output_dir=args.output_dir,
        strategies=args.strategies,
        repeats=args.repeats,
        cache_capacity=args.cache_capacity,
    )
    print(f"run_count={result['run_count']}")
    print(f"success_count={result['success_count']}")
    print(f"failure_count={result['failure_count']}")
    print(f"aggregate_groups={len(result['aggregate'])}")
    if result["failure_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
