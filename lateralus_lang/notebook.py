# =============================================================================
# lateralus_lang/notebook.py — Notebook data model and export engine
# =============================================================================

import json
import html

class NotebookOutput:
    """Represents a single cell output in a Lateralus notebook."""
    
    def __init__(self, output_type, data=None):
        self.output_type = output_type  # 'stream', 'display_data', 'execute_result'
        self.data = data or {}

    @classmethod
    def stream(cls, text):
        return cls("stream", {"text/plain": text})

    @classmethod
    def display(cls, text):
        return cls("display_data", {"text/plain": text})

    @classmethod
    def execute_result(cls, text):
        return cls("execute_result", {"text/plain": text})

    def to_dict(self):
        return {
            "output_type": self.output_type,
            "data": self.data
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["output_type"], d["data"])


class NotebookCell:
    """Represents a cell within a Lateralus notebook."""

    def __init__(self, cell_type, source):
        self.cell_type = cell_type  # 'code', 'markdown'
        self.source = source
        self.outputs = []

    def add_output(self, output):
        self.outputs.append(output)

    def to_dict(self):
        return {
            "cell_type": self.cell_type,
            "source": self.source,
            "outputs": [o.to_dict() for o in self.outputs]
        }

    @classmethod
    def from_dict(cls, d):
        cell = cls(d["cell_type"], d["source"])
        cell.outputs = [NotebookOutput.from_dict(o) for o in d.get("outputs", [])]
        return cell


class Notebook:
    """Top-level Lateralus notebook document model."""

    def __init__(self, name="Untitled"):
        self.name = name
        self.cells = []

    def add_code(self, source):
        cell = NotebookCell("code", source)
        self.cells.append(cell)
        return cell

    def add_markdown(self, source):
        cell = NotebookCell("markdown", source)
        self.cells.append(cell)
        return cell

    def to_dict(self):
        return {
            "name": self.name,
            "cells": [c.to_dict() for c in self.cells]
        }

    @classmethod
    def from_dict(cls, d):
        nb = cls(d.get("name", "Untitled"))
        nb.cells = [NotebookCell.from_dict(c) for c in d.get("cells", [])]
        return nb

    def export_html(self):
        """Renders the notebook to an HTML document string."""
        html_parts = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            f"<title>{html.escape(self.name)}</title>",
            "<style>",
            "body { font-family: sans-serif; margin: 2rem; }",
            ".cell { border: 1px solid #ccc; margin-bottom: 1rem; padding: 1rem; border-radius: 4px; }",
            ".code { background: #f4f4f4; padding: 0.5rem; font-family: monospace; }",
            ".output { background: #fafafa; padding: 0.5rem; margin-top: 0.5rem; font-family: monospace; white-space: pre-wrap; }",
            "</style>",
            "</head>",
            "<body>",
            f"<h1>{html.escape(self.name)}</h1>"
        ]

        for cell in self.cells:
            html_parts.append("<div class=\"cell\">")
            if cell.cell_type == "code":
                html_parts.append(f"<div class=\"code\">{html.escape(cell.source)}</div>")
            else:
                html_parts.append(f"<div class=\"markdown\">{html.escape(cell.source)}</div>")

            for output in cell.outputs:
                text_content = output.data.get("text/plain", "")
                if output.output_type in ("stream", "execute_result", "display_data"):
                    html_parts.append(f"<div class=\"output\">{html.escape(text_content)}</div>")
                else:
                    html_parts.append("<div class=\"output\"></div>")
            html_parts.append("</div>")

        html_parts.extend(["</body>", "</html>"])
        return "\n".join(html_parts)

    def export_markdown(self):
        """Renders the notebook to a Markdown document string."""
        md_parts = [f"# {self.name}"]

        for cell in self.cells:
            if cell.cell_type == "code":
                md_parts.append(f"```lateralus\n{cell.source}\n```")
            else:
                md_parts.append(cell.source)

            for output in cell.outputs:
                text_content = output.data.get("text/plain", "")
                if output.output_type in ("stream", "execute_result", "display_data"):
                    md_parts.append(f"```\n{text_content}\n```")

        return "\n\n".join(md_parts)