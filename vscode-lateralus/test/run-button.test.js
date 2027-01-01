// Run-button behaviour test with a stubbed `vscode` module.
// Run: node vscode-lateralus/test/run-button.test.js
// Original work, MIT-licensed (BOUNTIES.md: vscode-extension-polish).
"use strict";
const assert = require("assert");
const { EventEmitter } = require("events");
const Module = require("module");
const path = require("path");

// --- stub child_process.spawn before extension.js destructures it ---
const spawnCalls = [];
let fakeChild = null;
const realChildProcess = require("child_process");
const childProcessStub = Object.assign({}, realChildProcess, {
  spawn: (cmd, args, opts) => {
    spawnCalls.push({ cmd, args, opts });
    fakeChild = new EventEmitter();
    fakeChild.stdout = new EventEmitter();
    fakeChild.stderr = new EventEmitter();
    fakeChild.kill = () => {};
    return fakeChild;
  },
});

// --- stub vscode ---
const outputLines = [];
const statusItems = [];
const commands = {};
const warnings = [];
let activeEditor = null;

const vscodeStub = {
  StatusBarAlignment: { Left: 1, Right: 2 },
  ThemeColor: class { constructor(id) { this.id = id; } },
  Range: class {}, SelectionRange: class {}, WorkspaceEdit: class {},
  CodeActionKind: { QuickFix: "quickfix", Refactor: "refactor",
    Source: "source", SourceOrganizeImports: "source.organizeImports",
    SourceFixAll: "source.fixAll" },
  Uri: { parse: (s) => ({ toString: () => s }) },
  window: {
    createOutputChannel: () => ({
      appendLine: (s) => outputLines.push(s),
      append: (s) => outputLines.push(s),
      show: () => outputLines.push("[shown]"),
      dispose: () => {},
    }),
    createStatusBarItem: () => {
      const item = { text: "", tooltip: "", command: "", visible: false,
        show() { this.visible = true; }, hide() { this.visible = false; },
        dispose() {} };
      statusItems.push(item);
      return item;
    },
    onDidChangeActiveTextEditor: () => ({ dispose() {} }),
    showWarningMessage: (msg) => { warnings.push(msg); return Promise.resolve(); },
    get activeTextEditor() { return activeEditor; },
  },
  languages: new Proxy({}, { get: () => () => ({ dispose() {} }) }),
  workspace: {
    getConfiguration: () => ({ get: (key, dflt) => key === "enableLSP" ? false : dflt }),
    getWorkspaceFolder: () => undefined,
    onDidOpenTextDocument: () => ({ dispose() {} }),
    onDidChangeTextDocument: () => ({ dispose() {} }),
    onDidCloseTextDocument: () => ({ dispose() {} }),
    onDidSaveTextDocument: () => ({ dispose() {} }),
  },
  commands: {
    registerCommand: (id, fn) => { commands[id] = fn; return { dispose() {} }; },
    executeCommand: () => Promise.resolve(),
  },
};
const realLoad = Module._load;
Module._load = function (request, ...rest) {
  if (request === "vscode") return vscodeStub;
  if (request === "child_process") return childProcessStub;
  return realLoad.call(this, request, ...rest);
};

const ext = require(path.join(__dirname, "..", "extension.js"));
const context = { subscriptions: [] };
ext.activate(context);

// Status-bar run button exists and is wired to lateralus.runFile.
const runItem = statusItems.find((i) => i.command === "lateralus.runFile");
assert(runItem, "run status-bar item created");
assert.strictEqual(runItem.text, "$(play) Run LTL");
assert.strictEqual(typeof commands["lateralus.runFile"], "function");

(async () => {
  // No editor: warns, does not spawn.
  activeEditor = null;
  await commands["lateralus.runFile"]();
  assert.strictEqual(spawnCalls.length, 0);
  assert(warnings.length >= 1);

  // Untitled file: warns, does not spawn.
  activeEditor = { document: { languageId: "lateralus", isUntitled: true,
    isDirty: false, uri: { fsPath: "" } } };
  await commands["lateralus.runFile"]();
  assert.strictEqual(spawnCalls.length, 0);

  // Real .ltl file: spawns `lateralus run <file>`, streams to OUTPUT.
  activeEditor = { document: { languageId: "lateralus", isUntitled: false,
    isDirty: false, uri: { fsPath: "/tmp/hello.ltl" } } };
  ext._test.updateRunButton();
  assert.strictEqual(runItem.visible, true);
  await commands["lateralus.runFile"]();
  assert.strictEqual(spawnCalls.length, 1);
  assert.strictEqual(spawnCalls[0].cmd, "lateralus");
  assert.deepStrictEqual(spawnCalls[0].args, ["run", "/tmp/hello.ltl"]);
  fakeChild.stdout.emit("data", Buffer.from("Hello from Lateralus!\n"));
  fakeChild.emit("close", 0);
  assert(outputLines.some((l) => l.includes("Hello from Lateralus!")),
    "stdout reached OUTPUT pane");
  assert(outputLines.some((l) => l.includes("exited with code 0")));

  ext.deactivate();
  console.log("run-button.test.js: all assertions passed");
})().catch((err) => { console.error(err); process.exit(1); });
