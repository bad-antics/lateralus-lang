# -*- coding: utf-8 -*-
"""
Lateralus Query Engine - LQL Fluent API
"""

import copy
from typing import Any, Callable, Dict, Iterable, List, Optional, Union


class Query:
    """
    Lateralus Query Language (LQL) Fluent API Query Engine.
    Provides LINQ-like querying capabilities over in-memory collections.
    """

    def __init__(self, data: Optional[Iterable[Dict[str, Any]]] = None) -> None:
        self._data: List[Dict[str, Any]] = list(data) if data is not None else []
        self._operations: List[Callable[[List[Dict[str, Any]]], List[Dict[str, Any]]]] = []

    def from_(self, data: Iterable[Dict[str, Any]]) -> "Query":
        """Initialize or replace the base data source."""
        self._data = list(data)
        return self

    def where(self, predicate: Callable[[Dict[str, Any]], bool]) -> "Query":
        """Filter rows based on a predicate function."""
        def op(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            return [row for row in rows if predicate(row)]
        self._operations.append(op)
        return self

    def select(self, selector: Callable[[Dict[str, Any]], Any]) -> "Query":
        """Transform each row using a selector function."""
        def op(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            res = []
            for row in rows:
                val = selector(row)
                if isinstance(val, dict):
                    res.append(val)
                else:
                    res.append({"value": val})
            return res
        self._operations.append(op)
        return self

    def order_by(self, key_selector: Callable[[Dict[str, Any]], Any], descending: bool = False) -> "Query":
        """Sort rows by a key selector."""
        def op(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            return sorted(rows, key=key_selector, reverse=descending)
        self._operations.append(op)
        return self

    def join(
        self,
        other: Iterable[Dict[str, Any]],
        left_key: Union[str, Callable[[Dict[str, Any]], Any]],
        right_key: Union[str, Callable[[Dict[str, Any]], Any]],
        result_selector: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> "Query":
        """Perform an inner join with another collection."""
        return self._apply_join(other, left_key, right_key, kind="inner", result_selector=result_selector)

    def left_join(
        self,
        other: Iterable[Dict[str, Any]],
        left_key: Union[str, Callable[[Dict[str, Any]], Any]],
        right_key: Union[str, Callable[[Dict[str, Any]], Any]],
        result_selector: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> "Query":
        """Perform a left outer join with another collection."""
        return self._apply_join(other, left_key, right_key, kind="left", result_selector=result_selector)

    def right_join(
        self,
        other: Iterable[Dict[str, Any]],
        left_key: Union[str, Callable[[Dict[str, Any]], Any]],
        right_key: Union[str, Callable[[Dict[str, Any]], Any]],
        result_selector: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> "Query":
        """Perform a right outer join with another collection."""
        return self._apply_join(other, left_key, right_key, kind="right", result_selector=result_selector)

    def _apply_join(
        self,
        other: Iterable[Dict[str, Any]],
        left_key: Union[str, Callable[[Dict[str, Any]], Any]],
        right_key: Union[str, Callable[[Dict[str, Any]], Any]],
        kind: str = "inner",
        result_selector: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> "Query":
        other_list = list(other)

        def get_key_fn(k: Union[str, Callable[[Dict[str, Any]], Any]]) -> Callable[[Dict[str, Any]], Any]:
            if callable(k):
                return k
            return lambda row: row.get(k)

        l_key_fn = get_key_fn(left_key)
        r_key_fn = get_key_fn(right_key)

        def op(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            # Precompute union of all keys on the nullable sides to ensure optional columns
            # are never lost due to row ordering or disjoint key sets across records.
            right_all_keys = set()
            for r in other_list:
                right_all_keys.update(r.keys())

            left_all_keys = set()
            for l in rows:
                left_all_keys.update(l.keys())

            right_default = {k: None for k in right_all_keys}
            left_default = {k: None for k in left_all_keys}

            # Index other collection by right_key
            right_index: Dict[Any, List[Dict[str, Any]]] = {}
            for r_item in other_list:
                rk = r_key_fn(r_item)
                right_index.setdefault(rk, []).append(r_item)

            # Index current rows by left_key (needed for right join)
            left_index: Dict[Any, List[Dict[str, Any]]] = {}
            for l_item in rows:
                lk = l_key_fn(l_item)
                left_index.setdefault(lk, []).append(l_item)

            result = []

            if kind in ("inner", "left"):
                matched_right_keys = set()
                for l_item in rows:
                    lk = l_key_fn(l_item)
                    matches = right_index.get(lk, [])
                    if matches:
                        for r_item in matches:
                            matched_right_keys.add(id(r_item))
                            if result_selector:
                                result.append(result_selector(l_item, r_item))
                            else:
                                merged = dict(l_item)
                                for k, v in r_item.items():
                                    if k not in merged:
                                        merged[k] = v
                                    else:
                                        merged[k] = v
                                result.append(merged)
                    elif kind == "left":
                        if result_selector:
                            result.append(result_selector(l_item, right_default))
                        else:
                            merged = dict(l_item)
                            for k, v in right_default.items():
                                if k not in merged:
                                    merged[k] = v
                            result.append(merged)

                if kind == "right":
                    # Handled below or integrated
                    pass

            elif kind == "right":
                matched_left_keys = set()
                for r_item in other_list:
                    rk = r_key_fn(r_item)
                    matches = left_index.get(rk, [])
                    if matches:
                        for l_item in matches:
                            matched_left_keys.add(id(l_item))
                            if result_selector:
                                result.append(result_selector(l_item, r_item))
                            else:
                                merged = dict(right_default)
                                merged.update(l_item)
                                for k, v in r_item.items():
                                    merged[k] = v
                                result.append(merged)
                    else:
                        if result_selector:
                            result.append(result_selector(left_default, r_item))
                        else:
                            merged = dict(left_default)
                            for k, v in r_item.items():
                                merged[k] = v
                            result.append(merged)

            return result

        self._operations.append(op)
        return self

    def execute(self) -> List[Dict[str, Any]]:
        """Execute all queued query operations on the base data source."""
        current = list(self._data)
        for op in self._operations:
            current = op(current)
        return current