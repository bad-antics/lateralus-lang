const test = require("node:test");
const assert = require("node:assert/strict");
const manifest = require("../package.json");
const grammar = require("../syntaxes/lateralus.tmLanguage.json");
const snippets = require("../snippets/lateralus-stdlib.json");

test("manifest registers the run command and stdlib snippets", () => {
    assert.ok(manifest.contributes.commands.some((entry) => entry.command === "lateralus.runCurrentFile"));
    assert.ok(manifest.contributes.snippets.some((entry) => entry.path === "./snippets/lateralus-stdlib.json"));
});

test("twenty named stdlib modules have typical-call snippets", () => {
    const modules = [
        "base64", "json", "csv", "regex", "http", "xxhash", "lz4", "chacha20",
        "aho_corasick", "radix_sort", "uuid", "math", "strings", "sort",
        "dict_encoding", "time", "filepath", "encoding", "random", "hash",
    ];
    const bodies = Object.values(snippets).map((snippet) => snippet.body.join("\n"));
    assert.equal(Object.keys(snippets).length, modules.length);
    for (const moduleName of modules) {
        assert.ok(
            bodies.some((body) => body.includes(`${moduleName}_`)),
            `missing a call snippet for ${moduleName}`,
        );
    }
});

test("grammar matches every required dialect token", () => {
    const patterns = [
        ...grammar.repository.keywords.patterns,
        ...grammar.repository["dialect-attributes"].patterns,
    ].map((entry) => new RegExp(entry.match));

    for (const token of ["match", "nursery", "select", "async for", "@law", "@bench", "@test", "#[derive]"]) {
        assert.ok(patterns.some((pattern) => pattern.test(token)), `unhighlighted token: ${token}`);
    }
});
