"""Validation shared by all query strategies."""

from __future__ import annotations

from typing import Any


QUERY_TYPES = {
    "id_eq",
    "category_eq",
    "region_status",
    "score_range",
    "tag_prefix",
}


class QueryValidationError(ValueError):
    """Raised when a query type or parameter is invalid."""


def _require_int(query: dict[str, Any], field: str) -> int:
    value = query.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise QueryValidationError(f"{field} 必须是整数")
    return value


def _require_text(query: dict[str, Any], field: str) -> str:
    value = query.get(field)
    if not isinstance(value, str) or not value:
        raise QueryValidationError(f"{field} 必须是非空字符串")
    return value


def validate_query(query: dict[str, Any]) -> None:
    """Validate all five supported query forms before execution."""
    if not isinstance(query, dict):
        raise QueryValidationError("查询必须是JSON对象")

    query_type = query.get("type")
    if not isinstance(query_type, str) or query_type not in QUERY_TYPES:
        raise QueryValidationError(f"未知查询类型: {query_type}")

    if query_type == "id_eq":
        value = _require_int(query, "value")
        if value < 0:
            raise QueryValidationError("编号不能小于0")
    elif query_type == "category_eq":
        _require_text(query, "value")
    elif query_type == "region_status":
        _require_text(query, "region")
        _require_text(query, "status")
    elif query_type == "score_range":
        minimum = _require_int(query, "min")
        maximum = _require_int(query, "max")
        if minimum > maximum:
            raise QueryValidationError("min 不能大于 max")
    elif query_type == "tag_prefix":
        _require_text(query, "prefix")
