"""Generate fixed dataset sizes and run the complete repeated experiment."""

from __future__ import annotations

import argparse
import csv
import json
import platform
from pathlib import Path
from typing import Any

from benchmark.runner import run_benchmark
from data_generator.generate import (
    DEFAULT_CONFIG,
    generate_dataset,
    load_config,
)
from engine.baseline import BaselineEngine
from engine.data_io import load_queries, load_records
from engine.indexed import IndexedEngine
from engine.indexed_cache import IndexedCacheEngine
from engine.validator import validate_engines


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPERIMENT = ROOT / "configs" / "formal_experiment.json"


def _resolve(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_formal_experiments(
    experiment_config: dict[str, Any],
    project_config: dict[str, Any],
    *,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    sizes = experiment_config["dataset_sizes"]
    if not sizes or any(
        isinstance(size, bool) or not isinstance(size, int) or size <= 0
        for size in sizes
    ):
        raise ValueError("dataset_sizes 必须是非空正整数列表")

    output = _resolve(output_dir or experiment_config["output_directory"])
    data_directory = _resolve(experiment_config.get("data_directory", "data"))
    workloads = [_resolve(path) for path in experiment_config["workloads"]]
    warmup = _resolve(experiment_config["warmup"])
    all_run_rows: list[dict[str, Any]] = []
    all_aggregate_rows: list[dict[str, Any]] = []
    datasets: list[dict[str, Any]] = []

    for size in sizes:
        data_path = data_directory / f"records_{size}.csv"
        generated = generate_dataset(
            project_config,
            data_path,
            record_count=size,
        )
        try:
            data_display_path = str(data_path.relative_to(ROOT))
        except ValueError:
            data_display_path = str(data_path)
        datasets.append(
            {
                "dataset_size": size,
                "path": data_display_path,
                "sha256": generated["sha256"],
            }
        )

        size_output = output / "sizes" / str(size)
        records = load_records(data_path)
        correctness_reports: list[dict[str, Any]] = []
        for workload in workloads:
            queries = load_queries(workload)
            engines = [
                BaselineEngine(),
                IndexedEngine(),
                IndexedCacheEngine(experiment_config["cache_capacity"]),
            ]
            for engine in engines:
                engine.build(records)
            report = validate_engines(engines, queries)
            try:
                workload_display = str(workload.relative_to(ROOT))
            except ValueError:
                workload_display = str(workload)
            report["workload"] = workload_display
            correctness_reports.append(report)
            if not report["consistent"]:
                correctness_path = (
                    size_output / "summary" / "correctness.json"
                )
                correctness_path.parent.mkdir(parents=True, exist_ok=True)
                correctness_path.write_text(
                    json.dumps(correctness_reports, ensure_ascii=False, indent=2)
                    + "\n",
                    encoding="utf-8",
                )
                raise RuntimeError(
                    f"{size}条数据的{workload.name}未通过三策略一致性检查"
                )
        correctness_path = size_output / "summary" / "correctness.json"
        correctness_path.parent.mkdir(parents=True, exist_ok=True)
        correctness_path.write_text(
            json.dumps(correctness_reports, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        run_benchmark(
            data_path=data_path,
            workload_paths=workloads,
            warmup_path=warmup,
            output_dir=size_output,
            strategies=experiment_config["strategies"],
            repeats=experiment_config["repeats"],
            cache_capacity=experiment_config["cache_capacity"],
        )

        run_rows = _read_csv(size_output / "raw" / "runs.csv")
        for row in run_rows:
            row["dataset_size"] = size
            row["dataset_sha256"] = generated["sha256"]
            all_run_rows.append(row)

        aggregate_rows = _read_csv(size_output / "summary" / "aggregate.csv")
        for row in aggregate_rows:
            row["dataset_size"] = size
            all_aggregate_rows.append(row)

    if all_run_rows:
        run_fields = ["dataset_size", "dataset_sha256", *[
            field for field in all_run_rows[0] if field not in {"dataset_size", "dataset_sha256"}
        ]]
        _write_csv(output / "raw" / "runs.csv", all_run_rows, run_fields)

    aggregate_fields = ["dataset_size"]
    for field in all_aggregate_rows[0]:
        if field != "dataset_size":
            aggregate_fields.append(field)
    _write_csv(
        output / "summary" / "aggregate.csv",
        all_aggregate_rows,
        aggregate_fields,
    )
    manifest = {
        "python_version": platform.python_version(),
        "dataset_sizes": sizes,
        "workloads": [str(path.relative_to(ROOT)) for path in workloads],
        "warmup": str(warmup.relative_to(ROOT)),
        "strategies": experiment_config["strategies"],
        "repeats": experiment_config["repeats"],
        "cache_capacity": experiment_config["cache_capacity"],
        "correctness_gate": "passed_before_benchmark",
        "datasets": datasets,
        "completed_run_count": len(all_run_rows),
        "aggregate_group_count": len(all_aggregate_rows),
    }
    manifest_path = output / "summary" / "experiment_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate fixed sizes and run the formal benchmark matrix."
    )
    parser.add_argument(
        "--experiment-config",
        default=str(DEFAULT_EXPERIMENT),
        help="JSON file defining sizes, workloads, strategies, and repeats.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Optional output directory overriding the experiment config.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    experiment_config = json.loads(
        _resolve(args.experiment_config).read_text(encoding="utf-8")
    )
    project_config = load_config(DEFAULT_CONFIG)
    manifest = run_formal_experiments(
        experiment_config,
        project_config,
        output_dir=args.output_dir,
    )
    print(f"datasets={len(manifest['datasets'])}")
    print(f"runs={manifest['completed_run_count']}")
    print(f"aggregate_groups={manifest['aggregate_group_count']}")


if __name__ == "__main__":
    main()
