from runpy import run_path

api = run_path("lateralus_lang/notebook.py")
Notebook, Output = api["Notebook"], api["NotebookOutput"]
nb = Notebook("Table")
cell = nb.add_code("let n = 7")
cell.add_output(Output.stream("before-row"))
cell.add_output(Output.display(text="visible-row"))
cell.add_output(Output.execute_result("after-row"))

markers = ["before-row", "visible-row", "after-row"]
restored = Notebook.from_dict(nb.to_dict())
for label, notebook in [("new", nb), ("restored", restored)]:
    print(label, [o.data["text/plain"] for o in notebook.cells[0].outputs])
    for name, render in [("HTML", notebook.export_html), ("MD", notebook.export_markdown)]:
        document = render()
        print(name, [document.count(m) for m in markers])
