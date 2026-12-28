const path = require("path");

function createRunCurrentFile({ vscode, spawn, findPython, findLateralusModule, outputChannel }) {
    return async function runCurrentFile() {
        const editor = vscode.window.activeTextEditor;
        const document = editor && editor.document;
        if (!document || document.languageId !== "lateralus" || document.uri.scheme !== "file") {
            vscode.window.showWarningMessage("Open a saved Lateralus file to run it.");
            return;
        }

        if (document.isDirty) {
            const saved = await document.save();
            if (!saved) {
                vscode.window.showErrorMessage("Save the Lateralus file before running it.");
                return;
            }
        }

        const filePath = document.uri.fsPath;
        const modulePath = findLateralusModule();
        const env = { ...process.env };
        if (modulePath) {
            env.PYTHONPATH = modulePath + (env.PYTHONPATH ? path.delimiter + env.PYTHONPATH : "");
        }

        outputChannel.show(true);
        outputChannel.appendLine(`[lateralus] run ${filePath}`);

        const child = spawn(findPython(), ["-m", "lateralus_lang", "run", filePath], {
            cwd: path.dirname(filePath),
            env,
            stdio: ["ignore", "pipe", "pipe"],
        });
        child.stdout.on("data", (data) => outputChannel.append(data.toString()));
        child.stderr.on("data", (data) => outputChannel.append(data.toString()));
        child.on("error", (error) => {
            outputChannel.appendLine(`[lateralus] run failed: ${error.message}`);
        });
        child.on("exit", (code, signal) => {
            outputChannel.appendLine(`[lateralus] run exited (code=${code}, signal=${signal})`);
        });
    };
}

module.exports = { createRunCurrentFile };
