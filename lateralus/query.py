from typing import Any, Callable, Dict, List, Tuple

class Query:
    def __init__(self, data: List[Dict[str, Any]]) -> None:
        self.data = data
        self._group_by_key: str | None = None

    def group_by(self, key: str) -> 'Query':
        self._group_by_key = key
        return self

    def aggregate(self, aggregations: Dict[str, Tuple[str, Callable[[List[Any]], Any]]]) -> List[Dict[str, Any]]:
        if not self._group_by_key:
            return self.data

        # Group the data
        groups: Dict[Any, List[Dict[str, Any]]] = {}
        for item in self.data:
            key_val = item.get(self._group_by_key)
            if key_val not in groups:
                groups[key_val] = []
            groups[key_val].append(item)

        result = []
        for group_key, group_items in groups.items():
            row: Dict[str, Any] = {self._group_by_key: group_key}
            for agg_name, (field, func) in aggregations.items():
                values = [item.get(field) for item in group_items]
                
                # Check if func corresponds to min or max or general aggregate
                # and safely handle all-None or empty values to avoid ValueError.
                func_name = getattr(func, '__name__', str(func))
                if func_name in ('min', 'max') or func in (min, max):
                    non_none_values = [v for v in values if v is not None]
                    if not non_none_values:
                        row[agg_name] = None
                    else:
                        row[agg_name] = func(non_none_values)
                else:
                    row[agg_name] = func(values)
            result.append(row)

        return result