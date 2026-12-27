from lateralus_lang.markup import render_ltlml


def _table_body(html: str) -> str:
    return html.split("<tbody>", 1)[1].split("</tbody>", 1)[0]


def test_empty_leading_table_cell_keeps_columns():
    source = "|Station|Result|Count|\n|---|---|---|\n||NG|2|"
    body = _table_body(render_ltlml(source))
    assert "<td></td><td>NG</td><td>2</td>" in body


def test_empty_trailing_table_cell_keeps_columns():
    source = "|Station|Result|Count|\n|---|---|---|\n|OK|1||"
    body = _table_body(render_ltlml(source))
    assert "<td>OK</td><td>1</td><td></td>" in body
