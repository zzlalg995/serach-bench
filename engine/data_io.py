"""Small readers used by the baseline development commands and tests."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


REQUIRED_RECORD_FIELDS = {"id", "category", "region", "status", "score", "tag"}


def load_records(path: str | Path) -> list[dict[str, Any]]:
    """Load dataset CSV records while restoring numeric field types."""
    source = Path(path)
    with source.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_RECORD_FIELDS - fields)
        if missing:
            raise ValueError(f"数据文件缺少字段: {', '.join(missing)}")

        records: list[dict[str, Any]] = []
        for row in reader:
            record = dict(row)
            record["id"] = int(record["id"])
            record["score"] = int(record["score"])
            records.append(record)
    return records


def load_queries(path: str | Path) -> list[dict[str, Any]]:
    """Load a JSON Lines query workload."""
    source = Path(path)
    queries: list[dict[str, Any]] = []
    with source.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                query = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"{source} 第{line_number}行不是有效JSON: {error.msg}"
                ) from error
            if not isinstance(query, dict):
                raise ValueError(f"{source} 第{line_number}行必须是JSON对象")
            queries.append(query)
    return queries
