"""Generate the fixed synthetic dataset used by the search benchmark."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "project.json"
FIELDS = ["id", "category", "region", "status", "score", "tag"]


def _resolve_path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_config(path: str | Path = DEFAULT_CONFIG) -> dict[str, Any]:
    """Load and validate the generator configuration."""
    config_path = _resolve_path(path)
    with config_path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    required = {
        "seed",
        "record_count",
        "category_count",
        "region_count",
        "status_count",
        "score_min",
        "score_max",
        "tag_count",
        "output_path",
    }
    missing = sorted(required - set(config))
    if missing:
        raise ValueError(f"缺少配置项: {', '.join(missing)}")

    validate_config(config)
    return config


def validate_config(config: dict[str, Any]) -> None:
    """Reject configurations that cannot produce meaningful records."""
    positive_fields = [
        "record_count",
        "category_count",
        "region_count",
        "status_count",
        "tag_count",
    ]
    for field in positive_fields:
        value = config.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{field} 必须是正整数")

    score_min = config.get("score_min")
    score_max = config.get("score_max")
    if (
        isinstance(score_min, bool)
        or isinstance(score_max, bool)
        or not isinstance(score_min, int)
        or not isinstance(score_max, int)
    ):
        raise ValueError("score_min 和 score_max 必须是整数")
    if score_min > score_max:
        raise ValueError("score_min 不能大于 score_max")


def generate_records(
    config: dict[str, Any],
    *,
    record_count: int | None = None,
) -> list[dict[str, Any]]:
    """Create records using one deterministic random generator."""
    effective_config = dict(config)
    if record_count is not None:
        effective_config["record_count"] = record_count
    validate_config(effective_config)

    count = int(effective_config["record_count"])
    rng_seed = effective_config["seed"]
    if isinstance(rng_seed, bool) or not isinstance(rng_seed, int):
        raise ValueError("seed 必须是整数")
    rng = random.Random(rng_seed)

    records: list[dict[str, Any]] = []
    for record_id in range(count):
        records.append(
            {
                "id": record_id,
                "category": f"c{rng.randrange(effective_config['category_count']):02d}",
                "region": f"r{rng.randrange(effective_config['region_count'])}",
                "status": f"s{rng.randrange(effective_config['status_count'])}",
                "score": rng.randint(
                    effective_config["score_min"],
                    effective_config["score_max"],
                ),
                "tag": f"tag_{rng.randrange(effective_config['tag_count']):04d}",
            }
        )
    return records


def calculate_sha256(path: str | Path) -> str:
    """Return the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def save_records(
    records: list[dict[str, Any]],
    output_path: str | Path,
) -> Path:
    """Save records in a stable column order and encoding."""
    path = _resolve_path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(records)
    return path


def generate_dataset(
    config: dict[str, Any],
    output_path: str | Path | None = None,
    *,
    record_count: int | None = None,
) -> dict[str, Any]:
    """Generate, write and summarize one dataset."""
    records = generate_records(config, record_count=record_count)
    target = output_path if output_path is not None else config["output_path"]
    path = save_records(records, target)
    return {
        "record_count": len(records),
        "path": str(path),
        "sha256": calculate_sha256(path),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the fixed synthetic dataset.")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG),
        help="Path to the JSON configuration file.",
    )
    parser.add_argument(
        "--record-count",
        type=int,
        default=None,
        help="Optional override for the number of records.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output CSV path relative to the project root.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    result = generate_dataset(
        config,
        output_path=args.output,
        record_count=args.record_count,
    )
    print(f"records={result['record_count']}")
    print(f"path={result['path']}")
    print(f"sha256={result['sha256']}")


if __name__ == "__main__":
    main()
