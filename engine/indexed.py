"""Indexed search implementation for all five supported query types."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
from typing import Any

from engine.base import SearchEngine
from engine.query import validate_query


class IndexedEngine(SearchEngine):
    """Use purpose-specific structures instead of scanning every record."""

    def __init__(self) -> None:
        self._id_index: dict[int, int] | None = None
        self._category_index: dict[str, list[int]] | None = None
        self._region_status_index: dict[tuple[str, str], list[int]] | None = None
        self._score_values: list[int] | None = None
        self._score_ids: list[int] | None = None
        self._tag_values: list[str] | None = None
        self._tag_ids: list[int] | None = None

    def name(self) -> str:
        return "indexed"

    def build(self, records: list[dict[str, Any]]) -> None:
        id_index: dict[int, int] = {}
        category_index: dict[str, list[int]] = defaultdict(list)
        region_status_index: dict[tuple[str, str], list[int]] = defaultdict(list)
        score_pairs: list[tuple[int, int]] = []
        tag_pairs: list[tuple[str, int]] = []

        for record in records:
            record_id = int(record["id"])
            if record_id in id_index:
                raise ValueError(f"记录编号重复: {record_id}")
            id_index[record_id] = record_id
            category_index[str(record["category"])].append(record_id)
            region_status_index[
                (str(record["region"]), str(record["status"]))
            ].append(record_id)
            score_pairs.append((int(record["score"]), record_id))
            tag_pairs.append((str(record["tag"]), record_id))

        for ids in category_index.values():
            ids.sort()
        for ids in region_status_index.values():
            ids.sort()

        score_pairs.sort()
        tag_pairs.sort()
        self._id_index = id_index
        self._category_index = dict(category_index)
        self._region_status_index = dict(region_status_index)
        self._score_values = [score for score, _ in score_pairs]
        self._score_ids = [record_id for _, record_id in score_pairs]
        self._tag_values = [tag for tag, _ in tag_pairs]
        self._tag_ids = [record_id for _, record_id in tag_pairs]

    def _ensure_built(self) -> None:
        if self._id_index is None:
            raise RuntimeError("调用 search 前必须先调用 build")

    def search(self, query: dict[str, Any]) -> list[int]:
        self._ensure_built()
        validate_query(query)
        query_type = query["type"]

        if query_type == "id_eq":
            record_id = self._id_index.get(query["value"])
            return [] if record_id is None else [record_id]

        if query_type == "category_eq":
            return list(self._category_index.get(query["value"], []))

        if query_type == "region_status":
            key = (query["region"], query["status"])
            return list(self._region_status_index.get(key, []))

        if query_type == "score_range":
            start = bisect_left(self._score_values, query["min"])
            end = bisect_right(self._score_values, query["max"])
            return sorted(self._score_ids[start:end])

        if query_type == "tag_prefix":
            prefix = query["prefix"]
            start = bisect_left(self._tag_values, prefix)
            end = bisect_right(self._tag_values, prefix + "\U0010ffff")
            return sorted(self._tag_ids[start:end])

        raise AssertionError(f"validate_query 未拦截未知类型: {query_type}")
