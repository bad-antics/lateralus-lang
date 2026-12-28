const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("path");
const { createRunCurrentFile } = require("../run-current-file");

function harness(document) {
    const events = new Map();
    const output = [];
    const warnings = [];
    let spawnCall;
    const child = {
        stdout: { on: (event, handler) => events.set(`stdout:${event}`, handler) },
        stderr: { on: (event, handler) => events.set(`stderr:${event}`, handler) },
        on: (event, handler) => events.set(event, handler),
    };
    const run = createRunCurrentFile({
        vscode: {
            window: {
                activeTextEditor: document ? { document } : null,
                showWarningMessage: (message) => warnings.push(message),
                showErrorMessage: (message) => warnings.push(message),
            },
        },
        spawn: (command, args, options) => {
            spawnCall = { command, args, options };
            return child;
        },
        findPython: () => "python-test",
        findLateralusModule: () => path.resolve("workspace-module"),
        outputChannel: {
            show: () => output.push("show"),
            append: (text) => output.push(text),
            appendLine: (text) => output.push(text),
        },
    });
    return { run, events, output, warnings, spawnCall: () => spawnCall };
}

test("saves and runs a Lateralus file without a shell and forwards output", async () => {
    const filePath = path.resolve("folder with spaces", "demo.ltl");
    let saved = false;
    const document = {
        languageId: "lateralus",
        uri: { scheme: "file", fsPath: filePath },
        isDirty: true,
        save: async () => {
            saved = true;
            return true;
        },
    };
    const h = harness(document);

    await h.run();

    assert.equal(saved, true);
    const call = h.spawnCall();
    assert.equal(call.command, "python-test");
    assert.deepEqual(call.args, ["-m", "lateralus_lang", "run", filePath]);
    assert.equal(call.options.cwd, path.dirname(filePath));
    assert.equal(call.options.shell, undefined);
    assert.equal(call.options.stdio[0], "ignore");
    assert.ok(call.options.env.PYTHONPATH.startsWith(path.resolve("workspace-module")));

    h.events.get("stdout:data")("standard output");
    h.events.get("stderr:data")("standard error");
    h.events.get("exit")(0, null);
    assert.ok(h.output.includes("standard output"));
    assert.ok(h.output.includes("standard error"));
    assert.ok(h.output.some((line) => line.includes("code=0")));
});

test("rejects a non-file editor before spawning", async () => {
    const h = harness({
        languageId: "lateralus",
        uri: { scheme: "untitled", fsPath: "untitled:demo.ltl" },
        isDirty: false,
    });

    await h.run();

    assert.equal(h.spawnCall(), undefined);
    assert.equal(h.warnings.length, 1);
});

test("does not spawn when saving fails", async () => {
    const h = harness({
        languageId: "lateralus",
        uri: { scheme: "file", fsPath: path.resolve("demo.ltl") },
        isDirty: true,
        save: async () => false,
    });

    await h.run();

    assert.equal(h.spawnCall(), undefined);
    assert.equal(h.warnings.length, 1);
});
