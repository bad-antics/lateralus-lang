// Plain-Node tests for the vscode-extension-polish bounty deliverables.
// Run: node vscode-lateralus/test/polish.test.js   (from repo root)
"use strict";
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const Module = require("module");

const extDir = path.join(__dirname, "..");
const repoRoot = path.join(extDir, "..");
let passed = 0;
function check(name, fn) { fn(); passed++; console.log("ok -", name); }

// --- Grammar: valid JSON, covers every lexer keyword + bounty constructs ---
const grammar = JSON.parse(fs.readFileSync(path.join(extDir, "syntaxes/lateralus.tmLanguage.json"), "utf8"));
const grammarText = JSON.stringify(grammar);
const lexer = fs.readFileSync(path.join(repoRoot, "lateralus_lang/lexer.py"), "utf8");
const kwBlock = lexer.slice(lexer.indexOf("_KEYWORDS"), lexer.indexOf("\n}\n", lexer.indexOf("_KEYWORDS")));
const lexerKeywords = [...kwBlock.matchAll(/"([a-z_]+)":\s+TK\./g)].map((m) => m[1]);

check("grammar is valid JSON with patterns", () => {
  assert.ok(Array.isArray(grammar.patterns) && grammar.patterns.length > 0);
});
check(`grammar covers all ${lexerKeywords.length} lexer keywords`, () => {
  const missing = lexerKeywords.filter((kw) => !new RegExp(`\\\\b[^"]*\\b${kw}\\b`).test(grammarText) && !grammarText.includes(kw));
  assert.deepStrictEqual(missing, [], `missing keywords: ${missing}`);
});
check("grammar highlights bounty constructs", () => {
  for (const s of ["nursery", "select", "async", "law", "bench", "test", "derive"]) {
    assert.ok(grammarText.includes(s), `grammar missing ${s}`);
  }
  assert.ok(grammarText.includes("#\\\\["), "grammar missing #[derive] attribute pattern");
  assert.ok(/async\)\\\\s\+\(for/.test(grammarText), "grammar missing async for pattern");
});
check("every grammar regex compiles", () => {
  const walk = (o) => {
    if (Array.isArray(o)) return o.forEach(walk);
    if (o && typeof o === "object") {
      for (const [k, v] of Object.entries(o)) {
        if ((k === "match" || k === "begin" || k === "end") && typeof v === "string") new RegExp(v);
        else walk(v);
      }
    }
  };
  walk(grammar);
});

// --- Snippets: 20 stdlib modules, functions exist in real stdlib sources ---
const snippets = JSON.parse(fs.readFileSync(path.join(extDir, "snippets/lateralus-stdlib.json"), "utf8"));
check("exactly 20 stdlib snippets", () => assert.strictEqual(Object.keys(snippets).length, 20));
check("every snippet function exists in its stdlib module", () => {
  for (const [name, snip] of Object.entries(snippets)) {
    const mod = name.replace("stdlib.", "");
    const src = fs.readFileSync(path.join(repoRoot, "stdlib", `${mod}.ltl`), "utf8");
    const fns = new Set([...src.matchAll(/^(?:pub )?fn ([A-Za-z_][A-Za-z0-9_]*)/gm)].map((m) => m[1]));
    const body = snip.body.join("\n");
    assert.ok(body.includes(`import ${mod}`), `${name}: missing import`);
    const used = [...body.matchAll(new RegExp(`\\b${mod}\\.([A-Za-z_][A-Za-z0-9_]*)\\(`, "g"))].map((m) => m[1]);
    assert.ok(used.length > 0, `${name}: no module call`);
    for (const u of used) assert.ok(fns.has(u), `${name}: ${mod}.${u} not in stdlib/${mod}.ltl`);
    assert.ok(snip.prefix && snip.description, `${name}: prefix/description`);
  }
});

// --- package.json wiring ---
const pkg = JSON.parse(fs.readFileSync(path.join(extDir, "package.json"), "utf8"));
check("package.json registers snippet file, command, keybinding, setting", () => {
  assert.ok(pkg.contributes.snippets.some((s) => s.path === "./snippets/lateralus-stdlib.json"));
  assert.ok(pkg.contributes.commands.some((c) => c.command === "lateralus.runCurrentFile"));
  assert.ok(pkg.contributes.keybindings.some((k) => k.command === "lateralus.runCurrentFile"));
  assert.ok(pkg.contributes.configuration.properties["lateralus.executablePath"]);
});

// --- buildRunCommand (extension.js with vscode stubbed) ---
const origLoad = Module._load;
Module._load = function (request, ...rest) {
  if (request === "vscode") return {};
  return origLoad.call(this, request, ...rest);
};
const { buildRunCommand } = require(path.join(extDir, "extension.js"));
Module._load = origLoad;

check("buildRunCommand prefers configured executable", () => {
  const r = buildRunCommand("/tmp/a.ltl", { executablePath: "/opt/lateralus", modulePath: "/repo" });
  assert.deepStrictEqual([r.command, r.args], ["/opt/lateralus", ["run", "/tmp/a.ltl"]]);
});
check("buildRunCommand uses python -m from workspace package", () => {
  const r = buildRunCommand("/tmp/a.ltl", { pythonPath: "python3", modulePath: "/repo" });
  assert.deepStrictEqual([r.command, r.args, r.cwd],
    ["python3", ["-m", "lateralus_lang", "run", "/tmp/a.ltl"], "/repo"]);
  assert.ok(r.env.PYTHONPATH.startsWith("/repo"));
});
check("buildRunCommand falls back to lateralus on PATH", () => {
  const r = buildRunCommand("/tmp/a.ltl", {});
  assert.deepStrictEqual([r.command, r.args], ["lateralus", ["run", "/tmp/a.ltl"]]);
});

console.log(`\n${passed} checks passed`);
