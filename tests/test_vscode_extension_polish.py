"""VSCode extension polish (BOUNTIES.md: vscode-extension-polish, $200).

Covers the three bounty items: dialect-keyword highlighting, snippet
completions for the top 20 stdlib modules, and a status-bar button that
runs the current file through `lateralus run` into the OUTPUT pane.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "vscode-lateralus"

TOP20 = [
    "math", "strings", "io", "crypto", "collections", "json", "http",
    "datetime", "random", "sort", "hash", "regex", "csv", "base64",
    "fmt", "os", "env", "result", "iter", "testing",
]


def load(path):
    return json.loads(path.read_text())


def grammar_text():
    return (EXT / "syntaxes" / "lateralus.tmLanguage.json").read_text()


def test_grammar_covers_all_dialect_keywords():
    grammar = load(EXT / "syntaxes" / "lateralus.tmLanguage.json")
    repo = grammar["repository"]
    keyword_patterns = " ".join(
        p["match"] for p in repo["keywords"]["patterns"])
    for word in ("match", "nursery", "select"):
        assert re.search(rf"\b{word}\b", keyword_patterns), word
    # async for is a compound, highlighted as one unit.
    assert "(async)(\\s+)(for)" in keyword_patterns
    # @law / @bench / @test get dialect scopes, not just generic decorator.
    dialect = json.dumps(repo["dialect-decorators"])
    for word in ("law", "bench", "test"):
        assert word in dialect, word
    assert "keyword.control.decorator" in dialect
    # #[derive(...)] is an attribute, and the # comment must not eat it.
    assert "derive" in json.dumps(repo["attributes"])
    comment = next(p["match"] for p in repo["comments"]["patterns"]
                   if p.get("name") == "comment.line.number-sign.ltl")
    assert "(?!\\[)" in comment
    # Attributes/decorators are matched before comments.
    includes = [p.get("include") for p in grammar["patterns"]]
    assert includes.index("#attributes") < includes.index("#comments")


def test_grammar_patterns_are_valid_regexes():
    grammar = load(EXT / "syntaxes" / "lateralus.tmLanguage.json")

    def walk(node):
        if isinstance(node, dict):
            for key in ("match", "begin", "end"):
                if key in node:
                    re.compile(node[key].replace("(?<!", "(?<!"))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(grammar["repository"]["attributes"])
    walk(grammar["repository"]["dialect-decorators"])
    walk(grammar["repository"]["keywords"])


def test_twenty_stdlib_snippets_with_real_call_patterns():
    snippets = load(EXT / "snippets" / "lateralus-stdlib.json")
    assert len(snippets) == 20
    prefixes = [s["prefix"] for s in snippets.values()]
    assert len(set(prefixes)) == 20
    for module in TOP20:
        entry = snippets[f"stdlib {module}"]
        body = "\n".join(entry["body"])
        assert f"import {module}" in body, module
        assert (ROOT / "stdlib" / f"{module}.ltl").exists(), module
        # The called function must really exist in that stdlib module.
        called = re.findall(r"(?:let \w+ = |println\(|    )(\w+)\(", body)
        source = (ROOT / "stdlib" / f"{module}.ltl").read_text()
        assert any(re.search(rf"\bfn {name}\(", source) for name in called), \
            (module, called)


def test_package_json_contributes_run_command_and_snippets():
    package = load(EXT / "package.json")
    contributes = package["contributes"]
    commands = {c["command"] for c in contributes["commands"]}
    assert "lateralus.runFile" in commands
    snippet_paths = {s["path"] for s in contributes["snippets"]}
    assert "./snippets/lateralus-stdlib.json" in snippet_paths
    props = contributes["configuration"]["properties"]
    assert props["lateralus.executablePath"]["default"] == "lateralus"


def test_status_bar_run_button_wiring():
    js = (EXT / "extension.js").read_text()
    assert '"$(play) Run LTL"' in js
    assert 'runStatusBarItem.command = "lateralus.runFile"' in js
    assert 'registerCommand("lateralus.runFile", runCurrentFile)' in js
    # Runs the current file through `lateralus run`, output to OUTPUT pane.
    assert 'spawn(executable, ["run", file]' in js
    assert "outputChannel.show(true)" in js
    assert "child.stdout.on" in js and "child.stderr.on" in js
    # Guards: untitled / non-Lateralus files warn instead of spawning.
    assert "isUntitled" in js
