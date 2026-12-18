{
  "name": "lateralus-lang",
  "displayName": "Lateralus Language Support",
  "description": "First-class language support, syntax highlighting, snippets, and tools for the Lateralus programming language.",
  "version": "1.0.0",
  "publisher": "bad-antics",
  "engines": {
    "vscode": "^1.75.0"
  },
  "categories": [
    "Programming Languages",
    "Snippets"
  ],
  "contributes": {
    "languages": [
      {
        "id": "lateralus",
        "aliases": ["Lateralus", "lateralus"],
        "extensions": [".lat", ".lateralus"],
        "configuration": "./language-configuration.json"
      }
    ],
    "grammars": [
      {
        "language": "lateralus",
        "scopeName": "source.lateralus",
        "path": "./syntaxes/lateralus.tmLanguage.json"
      }
    ],
    "snippets": [
      {
        "language": "lateralus",
        "path": "./snippets/lateralus.json"
      }
    ]
  },
  "activationEvents": [
    "onLanguage:lateralus"
  ],
  "main": "./out/extension.js",
  "scripts": {
    "vscode:prepublish": "npm run compile",
    "compile": "tsc -p ./",
    "watch": "tsc -watch -p ./",
    "test": "node ./out/test/runTest.js"
  },
  "devDependencies": {
    "@types/node": "^16.11.7",
    "@types/vscode": "^1.75.0",
    "typescript": "^4.9.4"
  }
}
{
  "comments": {
    "lineComment": "--"
  },
  "brackets": [
    ["{", "}"],
    ["[", "]"],
    ["(", ")"]
  ],
  "autoClosingPairs": [
    { "open": "{", "close": "}" },
    { "open": "[", "close": "]" },
    { "open": "(", "close": ")" },
    { "open": "\"", "close": "\"" },
    { "open": "'", "close": "'" }
  ],
  "surroundingPairs": [
    { "open": "{", "close": "}" },
    { "open": "[", "close": "]" },
    { "open": "(", "close": ")" },
    { "open": "\"", "close": "\"" },
    { "open": "'", "close": "'" }
  ]
}
{
  "scopeName": "source.lateralus",
  "fileTypes": ["lat", "lateralus"],
  "patterns": [
    { "include": "#comments" },
    { "include": "#strings" },
    { "include": "#keywords" },
    { "include": "#types" },
    { "include": "#operators" },
    { "include": "#constants" },
    { "include": "#functions" },
    { "include": "#identifiers" }
  ],
  "repository": {
    "comments": {
      "patterns": [
        {
          "name": "comment.line.documentation.lateralus",
          "match": "---.*$"
        },
        {
          "name": "comment.line.double-dash.lateralus",
          "match": "--.*$"
        }
      ]
    },
    "strings": {
      "patterns": [
        {
          "name": "string.quoted.double.lateralus",
          "begin": "\"",
          "end": "\"",
          "patterns": [
            {
              "name": "constant.character.escape.lateralus",
              "match": "\\\\."
            }
          ]
        },
        {
          "name": "string.quoted.single.lateralus",
          "begin": "'",
          "end": "'",
          "patterns": [
            {
              "name": "constant.character.escape.lateralus",
              "match": "\\\\."
            }
          ]
        }
      ]
    },
    "keywords": {
      "patterns": [
        {
          "name": "keyword.control.lateralus",
          "match": "\\b(fn|let|mut|if|else|match|return|use|mod|pub|struct|enum|trait|impl|try|recover|async|await|loop|while|for|in|break|continue)\\b"
        },
        {
          "name": "storage.modifier.lateralus",
          "match": "\\b(const|static|extern|unsafe)\\b"
        }
      ]
    },
    "types": {
      "patterns": [
        {
          "name": "storage.type.lateralus",
          "match": "\\b(Int|Int8|Int16|Int32|Int64|UInt|UInt8|UInt16|UInt32|UInt64|Float|Float32|Float64|Bool|String|Char|Void|Result|Option|Future|Stream)\\b"
        }
      ]
    },
    "operators": {
      "patterns": [
        {
          "name": "keyword.operator.pipeline.lateralus",
          "match": "\\|\\?>|\\|>>|\\|>\\||\\|>"
        },
        {
          "name": "keyword.operator.arithmetic.lateralus",
          "match": "\\+|-|\\*|/|%|\\*\\*"
        },
        {
          "name": "keyword.operator.logical.lateralus",
          "match": "&&|\\|\\||!"
        },
        {
          "name": "keyword.operator.comparison.lateralus",
          "match": "==|!=|<=|>=|<|>"
        },
        {
          "name": "keyword.operator.assignment.lateralus",
          "match": "=|=>|\\+=|-=|\\*=|/="
        }
      ]
    },
    "constants": {
      "patterns": [
        {
          "name": "constant.language.boolean.lateralus",
          "match": "\\b(true|false|nil)\\b"
        },
        {
          "name": "constant.numeric.hex.lateralus",
          "match": "\\b0x[0-9A-Fa-f]+\\b"
        },
        {
          "name": "constant.numeric.binary.lateralus",
          "match": "\\b0b[01]+\\b"
        },
        {
          "name": "constant.numeric.decimal.lateralus",
          "match": "\\b[0-9]+(\\.[0-9]+)?([eE][+-]?[0-9]+)?\\b"
        }
      ]
    },
    "functions": {
      "patterns": [
        {
          "name": "entity.name.function.lateralus",
          "match": "\\b([a-zA-Z_][a-zA-Z0-9_]*)\\s*(?=\\()"
        }
      ]
    },
    "identifiers": {
      "patterns": [
        {
          "name": "variable.other.lateralus",
          "match": "\\b[a-zA-Z_][a-zA-Z0-9_]*\\b"
        }
      ]
    }
  }
}
{
  "IO: Read File": {
    "prefix": "std_io_read",
    "body": [
      "use io;",
      "",
      "let content = io::read_to_string(\"${1:path/to/file}\")",
      "    |> io::unwrap();"
    ],
    "description": "Read file contents using standard IO module"
  },
  "Net: TCP Server": {
    "prefix": "std_net_server",
    "body": [
      "use net;",
      "",
      "let listener = net::listen(\"${1:127.0.0.1:8080}\")",
      "    |> net::unwrap();",
      "",
      "for conn in listener {",
      "    conn |> net::handle_connection();",
      "}"
    ],
    "description": "Start a basic TCP server"
  },
  "FS: Directory Walk": {
    "prefix": "std_fs_walk",
    "body": [
      "use fs;",
      "",
      "fs::walk(\"${1:.}\")",
      "    |> fs::filter_ext(\"${2:lat}\")",
      "    |> fs::each(fn(path) {",
      "        log(\"Found: {path}\");",
      "    });"
    ],
    "description": "Walk directory and filter by extension"
  },
  "HTTP: Server": {
    "prefix": "std_http_server",
    "body": [
      "use http;",
      "",
      "http::router()",
      "    |-> http::get(\"/\", fn(req) {",
      "        http::response(200, \"Hello from Lateralus!\")",
      "    })",
      "    |> http::listen(\"${1:8080}\");"
    ],
    "description": "Create an HTTP server with routing"
  },
  "JSON: Parse": {
    "prefix": "std_json_parse",
    "body": [
      "use json;",
      "",
      "let data = \"${1:{\\\"key\\\": \\\"value\\\"}}\"",
      "    |> json::parse()",
      "    |> json::unwrap();"
    ],
    "description": "Parse JSON string"
  },
  "Crypto: SHA256": {
    "prefix": "std_crypto_hash",
    "body": [
      "use crypto;",
      "",
      "let hash = \"${1:secret}\"",
      "    |> crypto::sha256()",
      "    |> crypto::to_hex();"
    ],
    "description": "Compute SHA256 hash"
  },
  "Async: Task Spawn": {
    "prefix": "std_async_spawn",
    "body": [
      "use async;",
      "",
      "let handle = async::spawn(|| {",
      "    ${1:-- async work}",
      "});",
      "let res = handle |> async::await();"
    ],
    "description": "Spawn an async task and await result"
  },
  "Sync: Mutex": {
    "prefix": "std_sync_mutex",
    "body": [
      "use sync;",
      "",
      "let mtx = sync::Mutex::new(${1:0});",
      "mtx |> sync::lock(|val| {",
      "    *val = *val + 1;",
      "});"
    ],
    "description": "Use a synchronized mutex"
  },
  "Math: Operations": {
    "prefix": "std_math_ops",
    "body": [
      "use math;",
      "",
      "let result = ${1:2.0}",
      "    |> math::sqrt()",
      "    |> math::floor();"
    ],
    "description": "Perform math operations via pipeline"
  },
  "Random: Generator": {
    "prefix": "std_random_gen",
    "body": [
      "use random;",
      "",
      "let val = random::int(${1:1}, ${2:100});"
    ],
    "description": "Generate random number within range"
  },
  "Regex: Match": {
    "prefix": "std_regex_match",
    "body": [
      "use regex;",
      "",
      "let is_match = \"${1:target}\"",
      "    |> regex::is_match(\"${2:^\\\\d+$\");"
    ],
    "description": "Check regex match"
  },
  "Process: Run": {
    "prefix": "std_process_run",
    "body": [
      "use process;",
      "",
      "let output = process::Command::new(\"${1:ls}\")",
      "    |> process::arg(\"${2:-la}\")",
      "    |> process::output()",
      "    |> process::unwrap();"
    ],
    "description": "Execute external process and capture output"
  },
  "Env: Get Var": {
    "prefix": "std_env_get",
    "body": [
      "use env;",
      "",
      "let val = env::var(\"${1:PORT}\")",
      "    |> option::unwrap_or(\"${2:3000}\");"
    ],
    "description": "Get environment variable with default"
  },
  "Path: Join": {
    "prefix": "std_path_join",
    "body": [
      "use path;",
      "",
      "let full_path = path::join(\"${1:dir}\", \"${2:file.lat}\");"
    ],
    "description": "Join path segments safely"
  },
  "Time: Measure": {
    "prefix": "std_time_measure",
    "body": [
      "use time;",
      "",
      "let start = time::now();",
      "-- ${1:work}",
      "let elapsed = start |> time::elapsed();"
    ],
    "description": "Measure elapsed execution time"
  },
  "DB: Connection": {
    "prefix": "std_db_query",
    "body": [
      "use db;",
      "",
      "let conn = db::connect(\"${1:sqlite://data.db}\")",
      "    |> db::unwrap();",
      "let rows = conn |> db::query(\"${2:SELECT * FROM users}\");"
    ],
    "description": "Connect to database and query rows"
  },
  "Log: Message": {
    "prefix": "std_log_msg",
    "body": [
      "use log;",
      "",
      "log::info(\"${1:Operation completed successfully}\");"
    ],
    "description": "Log informational message"
  },
  "UUID: Generate": {
    "prefix": "std_uuid_gen",
    "body": [
      "use uuid;",
      "",
      "let id = uuid::v4() |> uuid::to_string();"
    ],
    "description": "Generate V4 UUID"
  },
  "Compression: Gzip": {
    "prefix": "std_compression_gzip",
    "body": [
      "use compression;",
      "",
      "let compressed = \"${1:data}\"",
      "    |> compression::gzip()",
      "    |> compression::unwrap();"
    ],
    "description": "Compress data with gzip"
  },
  "Encoding: Base64": {
    "prefix": "std_encoding_base64",
    "body": [
      "use encoding;",
      "",
      "let encoded = \"${1:hello}\"",
      "    |> encoding::base64_encode();"
    ],
    "description": "Encode data to Base64"
  }
}
import * as vscode from 'vscode';
import * as cp from 'child_process';

let outputChannel: vscode.OutputChannel;

export function activate(context: vscode.ExtensionContext) {
    outputChannel = vscode.window.createOutputChannel('Lateralus');
    context.subscriptions.push(outputChannel);

    // Create Status Bar Run Button
    const runButton = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
    runButton.command = 'lateralus.runScript';
    runButton.text = '$(play) Run Lateralus';
    runButton.tooltip = 'Run current Lateralus file';
    runButton.show();
    context.subscriptions.push(runButton);

    // Register Run Command
    const runCommand = vscode.commands.registerCommand('lateralus.runScript', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active Lateralus editor found.');
            return;
        }

        const document = editor.document;
        if (document.languageId !== 'lateralus') {
            vscode.window.showErrorMessage('Active file is not a Lateralus document.');
            return;
        }

        document.save().then(() => {
            const filePath = document.fileName;
            outputChannel.clear();
            outputChannel.show(true);
            outputChannel.appendLine(`[Lateralus] Running: ${filePath}\n`);

            const child = cp.spawn('lateralus', [filePath]);

            child.stdout.on('data', (data) => {
                outputChannel.append(data.toString());
            });

            child.stderr.on('data', (data) => {
                outputChannel.append(data.toString());
            });

            child.on('error', (err) => {
                outputChannel.appendLine(`\n[Lateralus] Failed to start process: ${err.message}`);
                outputChannel.appendLine(`Make sure 'lateralus' is installed and available in your PATH.`);
            });

            child.on('close', (code) => {
                outputChannel.appendLine(`\n[Lateralus] Process exited with code ${code}`);
            });
        });
    });

    context.subscriptions.push(runCommand);
}

export function deactivate() {}
import * as path from 'path';
import * as Mocha from 'mocha';
import * as glob from 'glob';

export function run(): Promise<void> {
    const mocha = new Mocha({
        ui: 'tdd',
        color: true
    });

    const testsRoot = path.resolve(__dirname, '..');

    return new Promise((c, e) => {
        glob('**/**.test.js', { cwd: testsRoot }, (err, files) => {
            if (err) {
                return e(err);
            }

            files.forEach(f => mocha.addFile(path.resolve(testsRoot, f)));

            try {
                mocha.run(failures => {
                    if (failures > 0) {
                        e(new Error(`${failures} tests failed.`));
                    } else {
                        c();
                    }
                });
            } catch (err) {
                console.error(err);
                e(err);
            }
        });
    });
}
import * as path from 'path';
import { runTests } from '@vscode/test-electron';

async function main() {
    try {
        const extensionDevelopmentPath = path.resolve(__dirname, '../../');
        const extensionTestsPath = path.resolve(__dirname, './suite/index');

        await runTests({ extensionDevelopmentPath, extensionTestsPath });
    } catch (err) {
        console.error('Failed to run tests', err);
        process.exit(1);
    }
}

main();
import * as assert from 'assert';
import * as vscode from 'vscode';

suite('Lateralus Extension Test Suite', () => {
    vscode.window.showInformationMessage('Start all tests.');

    test('Extension should be present', () => {
        assert.ok(vscode.extensions.getExtension('bad-antics.lateralus-lang'));
    });

    test('Commands should be registered', async () => {
        await vscode.extensions.getExtension('bad-antics.lateralus-lang')?.activate();
        const commands = await vscode.commands.getCommands(true);
        assert.ok(commands.includes('lateralus.runScript'));
    });
});