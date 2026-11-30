from dataclasses import dataclass, field
import time
import uuid

@dataclass
class NotebookCell:
    cell_type: str
    source: str
    cell_id: str = field(default_factory=lambda: uuid.uuid4().hex)

@dataclass
class Notebook:
    cells: list[NotebookCell] = field(default_factory=list)

    def add_code(self, source: str) -> NotebookCell:
        cell