/*
bachmcp.server.findpython.js
---------------------
Node for Max ([node.script]): finds a Python 3.11 or newer to run the installer with,
for [bachmcp.python], which looks up nothing itself. The same search as py/install.sh,
without a shell: Max does not have the terminal's PATH, so the usual places are tried too.

    script start <installer arguments...>

Out of the outlet, ready for [bachmcp.python] (python, folder, then what follows main.py):

    found <python> <py folder> install <installer arguments...>
    notfound <message>

The py folder is found from this file's own place in the package, so no path has to
cross a message (Max splits a message at its spaces).

Outside Max, `node bachmcp.server.findpython.js --claude true` prints the same messages.
*/

"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

let Max = null;
try { Max = require("max-api"); } catch (e) { /* outside Max: print instead */ }

const PY_FOLDER = path.resolve(__dirname, "..", "..", "py");
const VERSIONS = ["3.14", "3.13", "3.12", "3.11"];

function out(...atoms) {
    if (Max) return Max.outlet(...atoms);
    console.log(atoms.join(" "));
    return Promise.resolve();
}

// Where a Python may be, in the order install.sh tries them: by version first, then any python3.
function candidates() {
    const dirs = (process.env.PATH || "").split(":").filter(Boolean);
    for (const d of ["/opt/homebrew/bin", "/usr/local/bin", path.join(os.homedir(), ".pyenv", "shims"),
                     path.join(os.homedir(), ".local", "bin")])
        if (!dirs.includes(d)) dirs.push(d);
    const found = [];
    for (const v of VERSIONS) {
        for (const d of dirs) found.push(path.join(d, "python" + v));
        found.push(`/Library/Frameworks/Python.framework/Versions/${v}/bin/python${v}`);
    }
    for (const d of dirs) found.push(path.join(d, "python3"));
    // Apple's own python3, only where the Command Line Tools hold it: /usr/bin/python3 alone
    // opens the dialog that installs them.
    found.push("/Library/Developer/CommandLineTools/usr/bin/python3");
    return [...new Set(found)];
}

function goodPython(file) {
    try {
        fs.accessSync(file, fs.constants.X_OK);
        execFileSync(file, ["-c", "import sys; sys.exit(sys.version_info < (3, 11))"], { stdio: "ignore", timeout: 10000 });
        return true;
    } catch (e) {
        return false;
    }
}

async function main(args) {
    const python = candidates().find(goodPython);
    if (!python)
        return out("notfound", "Bach needs Python 3.11 or newer. Install it from https://www.python.org/downloads/ and try again.");
    return out("found", python, PY_FOLDER, "install", ...args);
}

main(process.argv.slice(2).filter(word => word !== ""));
