from typing import List, Optional

class Query:
    def __init__(self):
        self._rows = []
        self._limit = None

    def from_(self, rows: List[dict]) -> 'Query':
        self._rows = rows
        return self

    def limit(self, limit: int) -> 'Query':
        self._limit = limit
        return self

    def count(self) -> int:
        if self._limit is not None:
            return min(self._limit, len(self._rows))
        return len(self._rows)

    def first(self) -> Optional[dict]:
        if self._limit == 0:
            return None
        if self._limit is not None:
            rows = self._rows[:self._limit]
        else:
            rows = self._rows
        if rows:
            return rows[0]
        return None

    def execute(self) -> List[dict]:
        if self._limit is not None:
            return self._rows[:self._limit]
        return self._rows
