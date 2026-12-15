"""Run reproducible acceptance checks and write a machine-readable report."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from app.data_view import filter_aggregate, load_aggregate
from data_generator.generate import (
    DEFAULT_CONFIG,
    generate_dataset,
    generate_records,
    load_config,
)
from engine.baseline import BaselineEngine
from engine.data_io import load_queries
from engine.indexed import IndexedEngine
from engine.indexed_cache import IndexedCacheEngine
from engine.validator import validate_engines
from workloads.generate_queries import calculate_sha256


def run_unit_tests() -> str:
    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"unit tests failed\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return completed.stderr.strip().splitlines()[-1]


def run_data_reproducibility() -> str:
    config = load_config(DEFAULT_CONFIG)
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        first = generate_dataset(config, temp / "first.csv")
        second = generate_dataset(config, temp / "second.csv")
    if first["sha256"] != second["sha256"]:
        raise AssertionError("相同配置生成了不同的数据哈希")
    if first["record_count"] != 100:
        raise AssertionError(f"默认数据规模不是100: {first['record_count']}")
    return f"100 records, sha256={first['sha256']}"


def run_workload_hash_check() -> str:
    manifest = json.loads(
        (ROOT / "workloads" / "manifest.json").read_text(encoding="utf-8")
    )
    verified = []
    for name in ("cold_unique", "mixed_hot", "warmup"):
        entry = manifest[name]
        path = ROOT / entry["path"]
        actual = calculate_sha256(path)
        if actual != entry["sha256"]:
            raise AssertionError(f"{name} SHA-256 与清单不一致")
        verified.append(name)
    return ", ".join(verified)


def run_engine_consistency() -> str:
    config = load_config(DEFAULT_CONFIG)
    records = generate_records(config)
    summaries = []
    for workload_name in ("cold_unique", "mixed_hot"):
        queries = load_queries(ROOT / "workloads" / f"{workload_name}.jsonl")
        engines = [
            BaselineEngine(),
            IndexedEngine(),
            IndexedCacheEngine(config["cache_capacity"]),
        ]
        for engine in engines:
            engine.build(records)
        report = validate_engines(engines, queries)
        if not report["consistent"] or report["mismatch_count"] != 0:
            raise AssertionError(f"{workload_name} 三种策略结果不一致")
        summaries.append(f"{workload_name}=100/100")
    return ", ".join(summaries)


def run_formal_result_check() -> str:
    results_root = ROOT / "results" / "formal-20261215"
    with (results_root / "raw" / "runs.csv").open(
        "r", encoding="utf-8", newline=""
    ) as file:
        runs = list(csv.DictReader(file))
    if len(runs) != 54 or any(row["success"] != "True" for row in runs):
        raise AssertionError("正式实验不是54轮全部成功")
    query_files = list((results_root / "sizes").glob("**/run-*-queries.csv"))
    if len(query_files) != 54:
        raise AssertionError(f"逐条查询文件数量不是54: {len(query_files)}")
    for path in query_files:
        with path.open("r", encoding="utf-8") as file:
            row_count = sum(1 for _ in file) - 1
        if row_count != 100:
            raise AssertionError(f"{path} 不是100条正式查询")
    return "54 successful runs, 54 query files with 100 rows each"


def run_viewer_data_check() -> str:
    rows = load_aggregate(
        ROOT / "results" / "formal-20261215" / "summary" / "aggregate.csv"
    )
    selected = filter_aggregate(
        rows,
        dataset_size=100000,
        workload_name="mixed_hot",
    )
    if len(rows) != 18 or len(selected) != 3:
        raise AssertionError("页面汇总数据数量不正确")
    return "18 aggregate groups, 3 selected strategies"


def execute_check(name: str, function: Callable[[], str]) -> dict[str, Any]:
    try:
        detail = function()
        return {"name": name, "passed": True, "detail": detail}
    except Exception as error:
        return {
            "name": name,
            "passed": False,
            "detail": f"{type(error).__name__}: {error}",
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run project acceptance checks.")
    parser.add_argument(
        "--output",
        default=str(ROOT / "results" / "acceptance-report.json"),
    )
    args = parser.parse_args()
    checks = [
        execute_check("自动化测试", run_unit_tests),
        execute_check("数据可复现", run_data_reproducibility),
        execute_check("查询负载哈希", run_workload_hash_check),
        execute_check("三种策略结果一致", run_engine_consistency),
        execute_check("正式实验完整", run_formal_result_check),
        execute_check("页面汇总可读取", run_viewer_data_check),
    ]
    report = {
        "project": "固定数据集上的多策略检索性能比较平台",
        "version": "V0.2",
        "passed": all(check["passed"] for check in checks),
        "check_count": len(checks),
        "passed_count": sum(check["passed"] for check in checks),
        "checks": checks,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    for check in checks:
        status = "PASS" if check["passed"] else "FAIL"
        print(f"[{status}] {check['name']}: {check['detail']}")
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
