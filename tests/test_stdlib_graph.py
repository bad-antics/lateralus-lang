"""Source-level regressions for stdlib/graph.ltl."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GRAPH_SOURCE = REPO_ROOT / "stdlib" / "graph.ltl"


def _dijkstra_python() -> str:
    text = GRAPH_SOURCE.read_text(encoding="utf-8")
    return text.split("fn dijkstra(", 1)[1].split('@python("', 1)[1].split('\n")', 1)[0]


def _run_dijkstra(adj: dict) -> dict:
    ctx = {
        "source": "s",
        "g": {"vertices": dict.fromkeys(adj), "_adj": adj},
    }
    exec(_dijkstra_python(), ctx)
    return ctx["_result"]


def test_dijkstra_preserves_mixed_vertex_ids_on_equal_costs():
    result = _run_dijkstra({
        "s": [(1, 1.0), ("1", 1.0)],
        1: [],
        "1": [],
    })

    assert result[1] == {"cost": 1.0, "path": ["s", 1]}
    assert result["1"] == {"cost": 1.0, "path": ["s", "1"]}


def test_dijkstra_tie_break_keeps_shortest_path_consistent():
    result = _run_dijkstra({
        "s": [(1, 1.0), ("1", 1.0)],
        1: [("end", 1.0)],
        "1": [("end", 1.0)],
        "end": [],
    })

    assert result["end"] == {"cost": 2.0, "path": ["s", 1, "end"]}
