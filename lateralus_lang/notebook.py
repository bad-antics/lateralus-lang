import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Dict, List, Optional, Union

class Cell:
    def __init__(self, cell_type: str, source: str, metadata: Optional[Dict[str, Any]] = None):
        self.cell_type = cell_type
        self.source = source
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cell_type": self.cell_type,
            "source": self.source,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Cell":
        return cls(
            cell_type=data.get("cell_type", "code"),
            source=data.get("source", ""),
            metadata=data.get("metadata", {}),
        )


class Notebook:
    def __init__(self, title: str = "Untitled", metadata: Optional[Dict[str, Any]] = None):
        self.title = title
        self.metadata = metadata or {}
        self.cells: List[Cell] = []

    def add_markdown(self, source: str, metadata: Optional[Dict[str, Any]] = None) -> Cell:
        cell = Cell("markdown", source, metadata)
        self.cells.append(cell)
        return cell

    def add_code(self, source: str, metadata: Optional[Dict[str, Any]] = None) -> Cell:
        cell = Cell("code", source, metadata)
        self.cells.append(cell)
        return cell

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "metadata": self.metadata,
            "cells": [cell.to_dict() for cell in self.cells],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Notebook":
        nb = cls(title=data.get("title", "Untitled"), metadata=data.get("metadata", {}))
        nb.cells = [Cell.from_dict(c) for c in data.get("cells", [])]
        return nb

    def save(self, path: Union[str, Path]) -> None:
        path = Path(path)
        
        # Serialize to JSON string first. If serialization fails (e.g. TypeError due to 
        # non-serializable objects in metadata), this raises BEFORE any file is modified or truncated.
        data = self.to_dict()
        serialized = json.dumps(data, indent=2)
        encoded_data = serialized.encode("utf-8")

        # Write atomically using a temporary file in the destination directory
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_file = NamedTemporaryFile("wb", dir=str(path.parent), delete=False)
        try:
            tmp_file.write(encoded_data)
            tmp_file.close()
            Path(tmp_file.name).replace(path)
        except Exception:
            try:
                Path(tmp_file.name).unlink(missing_ok=True)
            except Exception:
                pass
            raise

    @classmethod
    def load(cls, path: Union[str, Path]) -> "Notebook":
        path = Path(path)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)