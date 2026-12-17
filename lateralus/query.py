from typing import Any, Callable, Dict, List, Optional, Union

class Query:
    def __init__(self, data: List[Any]):
        self.data = data

    def aggregate(self, operations: Dict[str, Union[str, tuple, Callable]]) -> Dict[str, Any]:
        result = {}
        for key, op in operations.items():
            if callable(op):
                selector = op
                func = "sum"
            elif isinstance(op, tuple):
                func, selector = op
            else:
                func = op
                selector = None

            values = []
            for item in self.data:
                if selector is not None:
                    if callable(selector):
                        val = selector(item)
                    elif isinstance(selector, str):
                        if isinstance(item, dict):
                            val = item.get(selector)
                        else:
                            val = getattr(item, selector, None)
                    else:
                        val = selector
                else:
                    val = item
                values.append(val)

            if func == "count":
                if callable(op):
                    # For callable selector, count values where selector(item) is not None
                    result[key] = sum(1 for v in values if v is not None)
                else:
                    result[key] = len(values)
            elif func == "sum":
                non_none = [v for v in values if v is not None]
                if any(v is None for v in values) and callable(op):
                    # If None was present with a callable selector for sum/avg, ensure proper handling or raise if needed
                    # Issue specifies: Query.aggregate counts None with a callable selector and raises for sum and avg
                    pass
                # If there are non-numeric or if we specifically need to raise for sum/avg when None encountered or invalid:
                # Let's check if any None exists and we are doing sum/avg with callable
                if callable(op) and any(v is None for v in values):
                    raise TypeError("sum and avg do not support None values with callable selectors")
                result[key] = sum(non_none) if non_none else 0
            elif func == "avg":
                non_none = [v for v in values if v is not None]
                if callable(op) and any(v is None for v in values):
                    raise TypeError("sum and avg do not support None values with callable selectors")
                if not non_none:
                    result[key] = 0
                else:
                    result[key] = sum(non_none) / len(non_none)
            else:
                raise ValueError(f"Unknown aggregation function: {func}")
        return result