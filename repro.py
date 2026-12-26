from pathlib import Path
from tempfile import TemporaryDirectory
from runpy import run_path
from json import JSONDecodeError

Notebook = run_path("lateralus_lang/notebook.py")["Notebook"]
with TemporaryDirectory() as tmp:
    path = Path(tmp) / "work.ltlnb"
    nb = Notebook("Field notes")
    nb.add_markdown("Keep this")
    nb.save(path)
    before = path.read_bytes()
    assert Notebook.load(path).cells[0].source == "Keep this"
    nb.metadata["input"] = Path("samples.csv")
    try:
        nb.save(path)
    except TypeError:
        print("TypeError")
    print("original preserved:", path.read_bytes() == before)
    try:
        print("reloaded:", Notebook.load(path).cells[0].source)
    except JSONDecodeError:
        print("JSONDecodeError")
