from enum import Enum
from typing import List, Optional, Any

class OutputType(Enum):
    STREAM = "stream"
    DISPLAY_DATA = "display_data"
    EXECUTE_RESULT = "execute_result"
    ERROR = "error"

class NotebookOutput:
    def __init__(self, output_type: OutputType, name: Optional[str] = None, text: Optional[str] = None, 
                 ename: Optional[str] = None, evalue: Optional[str] = None, traceback: Optional[List[str]] = None):
        self.output_type = output_type
        self.name = name
        self.text = text
        self.ename = ename or "Error"
        self.evalue = evalue or ""
        self.traceback = traceback or []

    @classmethod
    def error(cls, ename: str, evalue: str, traceback: List[str]) -> 'NotebookOutput':
        return cls(OutputType.ERROR, ename=ename, evalue=evalue, traceback=traceback)

    @classmethod
    def stream(cls, name: str, text: str) -> 'NotebookOutput':
        return cls(OutputType.STREAM, name=name, text=text)

class NotebookCell:
    def __init__(self, source: str):
        self.source = source
        self.outputs: List[NotebookOutput] = []

    def add_output(self, output: NotebookOutput):
        self.outputs.append(output)

class Notebook:
    def __init__(self):
        self.cells: List[NotebookCell] = []

    def add_code(self, source: str) -> NotebookCell:
        cell = NotebookCell(source)
        self.cells.append(cell)
        return cell

    def export_html(self) -> str:
        html_parts = []
        for cell in self.cells:
            html_parts.append(f"<div class='cell'><code>{cell.source}</code>")
            for output in cell.outputs:
                if output.output_type == OutputType.ERROR:
                    tb = "\n".join(output.traceback) if output.traceback else f"{output.ename}: {output.evalue}"
                    html_parts.append(f"<pre class='error'>{tb}</pre>")
                elif output.output_type == OutputType.STREAM:
                    html_parts.append(f"<pre>{output.text}</pre>")
            html_parts.append("</div>")
        return "".join(html_parts)

    def export_markdown(self) -> str:
        md_parts = []
        for cell in self.cells:
            md_parts.append(f"```lateralus\n{cell.source}\n```")
            for output in cell.outputs:
                if output.output_type == OutputType.ERROR:
                    if output.traceback:
                        tb_content = "\n".join(output.traceback)
                    else:
                        tb_content = f"{output.ename}: {output.evalue}"
                    md_parts.append(f"```\n{tb_content}\n```")
                elif output.output_type == OutputType.STREAM and output.text:
                    md_parts.append(f"```\n{output.text}\n```")
        return "\n".join(md_parts)