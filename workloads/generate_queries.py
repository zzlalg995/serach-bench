"""Generate deterministic cold and mixed-hot query workloads."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from data_generator.generate import DEFAULT_CONFIG, load_config


QUERY_TYPES = [
    "id_eq",
    "category_eq",
    "region_status",
    "score_range",
    "tag_prefix",
]
WORKLOAD_CONFIG_FIELDS = {
    "workload_seed",
    "queries_per_type",
    "hot_pool_size_per_type",
    "mixed_hot_ratio",
    "warmup_query_count",
    "cold_unique_output",
    "mixed_hot_output",
    "warmup_output",
    "workload_manifest_output",
}


def _resolve_path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def validate_workload_config(config: dict[str, Any]) -> None:
    missing = sorted(WORKLOAD_CONFIG_FIELDS - set(config))
    if missing:
        raise ValueError(f"缺少查询负载配置项: {', '.join(missing)}")

    seed = config["workload_seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("workload_seed 必须是整数")

    for field in (
        "queries_per_type",
        "hot_pool_size_per_type",
        "warmup_query_count",
    ):
        value = config[field]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{field} 必须是正整数")

    ratio = config["mixed_hot_ratio"]
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
        raise ValueError("mixed_hot_ratio 必须是0到1之间的数")
    if not 0 < float(ratio) < 1:
        raise ValueError("mixed_hot_ratio 必须在0与1之间")

    queries_per_type = config["queries_per_type"]
    domain_limits = {
        "id_eq": config["record_count"],
        "category_eq": config["category_count"],
        "region_status": config["region_count"] * config["status_count"],
    }
    for query_type, limit in domain_limits.items():
        if queries_per_type > limit:
            raise ValueError(
                f"{query_type} 的取值空间只有 {limit} 个，"
                f"无法生成 {queries_per_type} 个不重复查询"
            )

    hot_size = config["hot_pool_size_per_type"]
    hot_count = round(queries_per_type * float(ratio))
    unique_count = queries_per_type - hot_count
    if hot_size > queries_per_type:
        raise ValueError("hot_pool_size_per_type 不能大于 queries_per_type")
    if hot_count == 0 or unique_count < 0:
        raise ValueError("混合热点负载的重复查询数量设置无效")
    for query_type, limit in domain_limits.items():
        if hot_size + unique_count > limit:
            raise ValueError(
                f"{query_type} 无法同时容纳热点池 {hot_size} 条和"
                f"补充不重复查询 {unique_count} 条"
            )


def query_key(query: dict[str, Any]) -> str:
    """Canonical key that ignores the per-workload query_id."""
    payload = {key: value for key, value in query.items() if key != "query_id"}
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _make_query(
    query_type: str,
    rng: random.Random,
    config: dict[str, Any],
) -> dict[str, Any]:
    if query_type == "id_eq":
        return {
            "type": query_type,
            "value": rng.randrange(config["record_count"]),
        }
    if query_type == "category_eq":
        return {
            "type": query_type,
            "value": f"c{rng.randrange(config['category_count']):02d}",
        }
    if query_type == "region_status":
        return {
            "type": query_type,
            "region": f"r{rng.randrange(config['region_count'])}",
            "status": f"s{rng.randrange(config['status_count'])}",
        }
    if query_type == "score_range":
        minimum = rng.randint(config["score_min"], config["score_max"])
        maximum = rng.randint(minimum, config["score_max"])
        return {
            "type": query_type,
            "min": minimum,
            "max": maximum,
        }
    if query_type == "tag_prefix":
        value = rng.randrange(config["tag_count"])
        width = rng.randint(1, 4)
        prefix = f"{value:04d}"[:width]
        return {
            "type": query_type,
            "prefix": f"tag_{prefix}",
        }
    raise ValueError(f"未知查询类型: {query_type}")


def _unique_queries(
    query_type: str,
    count: int,
    rng: random.Random,
    config: dict[str, Any],
    excluded_keys: set[str] | None = None,
) -> list[dict[str, Any]]:
    seen = set(excluded_keys or set())
    queries: list[dict[str, Any]] = []
    while len(queries) < count:
        query = _make_query(query_type, rng, config)
        key = query_key(query)
        if key not in seen:
            seen.add(key)
            queries.append(query)
    return queries


def _assign_query_ids(queries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {"query_id": index, **query}
        for index, query in enumerate(queries, start=1)
    ]


def generate_cold_unique(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Generate a workload where no two queries are semantically equal."""
    validate_workload_config(config)
    rng = random.Random(config["workload_seed"])
    queries: list[dict[str, Any]] = []
    for query_type in QUERY_TYPES:
        queries.extend(
            _unique_queries(query_type, config["queries_per_type"], rng, config)
        )
    rng.shuffle(queries)
    assigned = _assign_query_ids(queries)
    assert len({query_key(query) for query in assigned}) == len(assigned)
    return assigned


def generate_mixed_hot(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Generate a workload with a fixed hot pool and supplementary unique queries."""
    validate_workload_config(config)
    rng = random.Random(config["workload_seed"] + 1)
    queries_per_type = config["queries_per_type"]
    hot_size = config["hot_pool_size_per_type"]
    hot_count = round(queries_per_type * float(config["mixed_hot_ratio"]))
    unique_count = queries_per_type - hot_count
    queries: list[dict[str, Any]] = []

    for query_type in QUERY_TYPES:
        hot_pool = _unique_queries(query_type, hot_size, rng, config)
        if hot_count >= hot_size:
            hot_occurrences = list(hot_pool)
            hot_occurrences.extend(
                rng.choice(hot_pool) for _ in range(hot_count - hot_size)
            )
        else:
            hot_occurrences = rng.sample(hot_pool, hot_count)

        excluded = {query_key(query) for query in hot_pool}
        unique_occurrences = _unique_queries(
            query_type,
            unique_count,
            rng,
            config,
            excluded_keys=excluded,
        )
        type_queries = hot_occurrences + unique_occurrences
        rng.shuffle(type_queries)
        queries.extend(type_queries)

    rng.shuffle(queries)
    return _assign_query_ids(queries)


def generate_warmup(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Generate valid no-match queries disjoint from both formal workloads."""
    validate_workload_config(config)
    rng = random.Random(config["workload_seed"] + 2)
    base_queries: list[dict[str, Any]] = []
    for index in range(5):
        sentinel_score = config["score_max"] + 1 + index
        base_queries.extend(
            [
                {
                    "type": "id_eq",
                    "value": config["record_count"] + index,
                },
                {
                    "type": "category_eq",
                    "value": f"warmup_c{index:02d}",
                },
                {
                    "type": "region_status",
                    "region": f"warmup_r{index}",
                    "status": f"warmup_s{index}",
                },
                {
                    "type": "score_range",
                    "min": sentinel_score,
                    "max": sentinel_score,
                },
                {
                    "type": "tag_prefix",
                    "prefix": f"warmup_{index}",
                },
            ]
        )

    warmup: list[dict[str, Any]] = []
    while len(warmup) < config["warmup_query_count"]:
        cycle = list(base_queries)
        rng.shuffle(cycle)
        warmup.extend(cycle)
    warmup = warmup[: config["warmup_query_count"]]
    return _assign_query_ids(warmup)


def calculate_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_jsonl(queries: list[dict[str, Any]], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as file:
        for query in queries:
            file.write(
                json.dumps(
                    query,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                )
            )
            file.write("\n")
    return target


def summarize_workload(queries: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {query_type: 0 for query_type in QUERY_TYPES}
    keys: dict[str, int] = {}
    for query in queries:
        counts[query["type"]] += 1
        key = query_key(query)
        keys[key] = keys.get(key, 0) + 1
    return {
        "query_count": len(queries),
        "type_counts": counts,
        "unique_query_count": len(keys),
        "repeated_occurrence_count": len(queries) - len(keys),
        "max_occurrences_of_one_query": max(keys.values()),
    }


def generate_workloads(
    config: dict[str, Any] | None = None,
    *,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    config = config or load_config(DEFAULT_CONFIG)
    validate_workload_config(config)
    base_dir = Path(output_dir) if output_dir is not None else ROOT

    cold = generate_cold_unique(config)
    mixed = generate_mixed_hot(config)
    warmup = generate_warmup(config)
    cold_path = write_jsonl(cold, base_dir / config["cold_unique_output"])
    mixed_path = write_jsonl(mixed, base_dir / config["mixed_hot_output"])
    warmup_path = write_jsonl(warmup, base_dir / config["warmup_output"])

    manifest = {
        "seed": config["workload_seed"],
        "commands": "python workloads/generate_queries.py",
        "query_types": QUERY_TYPES,
        "cold_unique": {
            **summarize_workload(cold),
            "path": config["cold_unique_output"],
            "sha256": calculate_sha256(cold_path),
        },
        "mixed_hot": {
            **summarize_workload(mixed),
            "config": {
                "hot_pool_size_per_type": config["hot_pool_size_per_type"],
                "repeat_ratio": config["mixed_hot_ratio"],
            },
            "path": config["mixed_hot_output"],
            "sha256": calculate_sha256(mixed_path),
        },
        "warmup": {
            **summarize_workload(warmup),
            "path": config["warmup_output"],
            "sha256": calculate_sha256(warmup_path),
        },
    }
    manifest_path = base_dir / config["workload_manifest_output"]
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate fixed query workloads.")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG),
        help="Project configuration containing dataset and workload settings.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    manifest = generate_workloads(config)
    print(f"cold_unique={manifest['cold_unique']['query_count']}")
    print(f"cold_unique_sha256={manifest['cold_unique']['sha256']}")
    print(f"mixed_hot={manifest['mixed_hot']['query_count']}")
    print(f"mixed_hot_unique={manifest['mixed_hot']['unique_query_count']}")
    print(f"mixed_hot_sha256={manifest['mixed_hot']['sha256']}")
    print(f"warmup={manifest['warmup']['query_count']}")
    print(f"warmup_sha256={manifest['warmup']['sha256']}")


if __name__ == "__main__":
    main()
