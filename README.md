# LuauXTX language tools

A native stdio language server and VS Code extension for LuauXTX. The server
uses the official Luau parser, typechecker and incremental frontend through a
pinned [luau-lsp](https://github.com/JohnnyMorganz/luau-lsp) engine. It performs
static analysis without starting LuauXTX or XTPKG.

## Install

Install the VSIX for your OS/architecture using **Extensions: Install from VSIX**
or `code --install-extension luauxtx-0.3.0-win32-x64.vsix`. The executable,
32 native-module declarations and language client ship together; no server
download or runtime installation is needed for analysis.

Build targets are Windows x64, Linux x64, macOS x64 and macOS arm64. The local
artifact is the Windows x64 build; other targets are built/tested by CI when it
runs. Standalone server ZIPs include definitions and licenses for other editors.

Open a folder containing `xtpkg.toml`, or any `.luau` file. Project `.lua` files
are recognized when their nearest parent contains an XTPKG manifest. Standalone
`.lua` files retain VS Code's existing language association. Multi-root folders
have independent analysis configurations and module graphs.

Disable other Luau language servers for this workspace to avoid duplicate results.
Use **LuauXTX: Show Server Output** for startup failures. Unsupported platform
builds can select a separately built native executable with `luauxtx.lsp.path`.

## Semantic features

Completion, inferred types, contextual table properties, hover documentation,
signature help, definitions, references, semantic rename, diagnostics, symbols,
semantic tokens and inlay hints come from Luau analysis. Auto-imports insert
real `require()` declarations and preserve existing imports. Rename refuses an
edit that would modify an installed `packages/` dependency. Package types come
from their own source; untyped dynamic exports cannot acquire invented types.

```luau
--!strict
local fs = require("@luauxtx/system/fs")
local gfx = require("@luauxtx/gfx")
local source: string = fs.readSync("xtpkg.toml")
local font = gfx.loadFont(nil, 16)
local width, height = gfx.measureText(source, font)
```

Native names come from LuauXTX's `lib/` inventory. Both `@xtx/` and `@luauxtx/`
resolve to the same built-in declarations. Require-string completion supports
both spellings. Auto-imports use `@luauxtx/` and recognize existing aliases.
Legacy `system/fs` first checks the importer's
relative file, matching the runtime. `process`, `Promise`, `task`, `fs` and `http`
globals are typed too. Native declarations are parsed, never executed.

### Filesystem and UTF-16

The filesystem declarations distinguish name listings from metadata listings.
Both module aliases and the global `fs` expose the same overloads.

```luau
--!strict
local fs = require("@xtx/system/fs")
local utf16 = require("@luauxtx/serde/utf16")
local entries = fs.readDir(".", {metadata = true, followSymlinks = false}):await()
for _, entry in ipairs(entries) do
    print(entry.name, entry.size, entry.isReparsePoint)
end
local bytes: buffer = utf16.encode("Hello", {endian = "little", nullTerminated = true})
fs.write("hello.bin", bytes, {atomic = true, overwrite = false}):await()
```

### Paths and serialization

Both module prefixes provide signature help and completion for the path
and JSON APIs. The path functions are synchronous. JSON null values use
`json.null`, including inside arrays. YAML shares this sentinel.

```luau
--!strict
local path = require("@xtx/system/path")
local json = require("@luauxtx/serde/json")
local file: string = path.absolute("src/main.luau")
local parts: {string} = path.parts(path.relative(".", file))
local record = json.emptyObject()
record.parts = parts
record.archive = json.null
print(json.pretty(record))
```

### Native FFI

```luau
--!strict
local ffi = require("@xtx/ffi")
local lib = ffi.load("./example.dll", { add = "(i32, i32) -> i32" })
local twice = lib:bind("twice", "(i32, (i32) -> i32) -> i32")
local result: number = lib.add(10, 20)
print(twice(3, function(n: number) return n * 2 end))
```

The server checks table descriptors, callback and struct declarations,
and managed memory methods. Use `ffi.Bindings` to annotate a bulk declaration
for stricter checking. The runtime parses signature strings and resolves
export names. Bound functions have dynamic arguments and results.
In strict mode, annotate callback parameters, for example `function(n: number) return n * 2 end`.
The server never loads libraries or inspects native exports. Running the script
requires `luauxtx --allow-ffi script.luau` in a terminal. Run Current File
leaves FFI disabled. **Native libraries bypass the Luau sandbox and can crash
the runtime.** See the [runtime FFI guide](https://github.com/LuauXTX/LuauXTX/blob/main/docs/ffi.md)
for ABI availability, memory ownership and callback limits.

## XTPKG projects

Run `xtpkg add xtest` explicitly, then `require("xtest")` works immediately.
The resolver walks from the importing file to the nearest
`packages/.xtpkg-imports.json`, then parent directories. Scoped names, nested
dependency maps, exact entrypoints and canonical file identities match LuauXTX.
Invalid nearest records block fallback. Paths cannot escape their packages.
Map, manifest, lockfile and module watches invalidate analysis without restart.

Use the same registry-qualified dependency name in the manifest and in
`require("tools:author/widget")`. A package can bind `tools` to a different
registry through its own nested map. The extension recognizes `[registries]`,
reads format 2 and format 3 locks for hover information, and qualifies
cached suggestions by the registry that supplied the index.

The extension validates the scalar TOML format actually accepted by XTPKG,
including package fields, dependency ranges, scripts and executable declarations.
It reads existing lock/import metadata and bounded local registry/cache metadata;
it never requests registry data from the network. Package names, local entries,
hover and navigation are available in manifests. Missing dependencies offer an
explicit install action. `xtpkg.lock` remains controlled by XTPKG.

Typed packages expose their usual exported contracts. For example, the companion
XTGUI source exports application options, components, callbacks and generic state:

```luau
local gui = require("xtgui")
local app = gui.createApp({title="Example",width=800,height=600})
local count = gui.state(0)
app:render(function()
    return gui.Button({text="Increment",onClick=function()
        count:update(function(value) return value+1 end)
    end})
end)
app:run()
```

## Commands and settings

The command palette provides restart/output, select runtime, run current file,
initialize project, install/add/update dependencies, run a selected manifest
script and open installed package documentation. These actions require workspace
trust and an explicit command. Runtime and package-manager detection reads PATH
and known launchers without running them. Native processes receive argument arrays
through VS Code process tasks, including paths containing spaces.

| Setting | Default |
| --- | --- |
| `luauxtx.lsp.enabled` | `true` |
| `luauxtx.lsp.path` | `auto` (bundled server) |
| `luauxtx.runtime.path`, `luauxtx.xtpkg.path` | `auto` |
| `luauxtx.runtime.nativeMode` | `directives` (respect `--!native` and `@native`), `all` or `off` for Run Current File |
| `luauxtx.analysis.mode` | `strict` (`nonstrict`, `nocheck` also supported) |
| `luauxtx.analysis.diagnostics` | `true` |
| `luauxtx.analysis.maxFiles` | `5000`, maximum `10000` |
| `luauxtx.completion.autoImports` | `true` |
| `luauxtx.inlayHints.enabled`, `.variableTypes` | `true` |
| `luauxtx.inlayHints.parameterNames` | `literals` (`none`, `all`) |
| `luauxtx.inlayHints.returnTypes` | `false` |
| `luauxtx.formatting.enabled` | `true` |
| `luauxtx.formatting.path` | `auto` (StyLua on PATH) |
| `luauxtx.trace.server` | `off` (`messages`, `verbose`) |

Luau `--!strict`/`--!nonstrict`/`--!nocheck` directives override the workspace
default. `.luaurc` supports normal declarative Luau lint/type configuration;
runtime resolution does not use Luau aliases. `.config.luau` and Luau plugins
are never executed. Formatting uses an existing StyLua executable with stdin,
cancellation, a timeout and version checks. Missing StyLua is reported; it is
never installed automatically. Use normal VS Code format-on-save settings.

## Module inference and installer APIs

Hover, completion, navigation and diagnostics use the same Luau module graph.
In addition to literals, the tracer follows immutable local strings, concatenations,
table entries and conditional paths. It asks the existing resolver about each
candidate. Several known exports form a union. An unresolved dynamic import
falls back to `any`. Missing known modules still produce errors. Dynamic
requires cannot supply a single exported type namespace across several modules.

[Evaluation-assisted resolution](docs/evaluation.md) is an optional, bounded
second pass for closed expressions such as `require(pathFor("local"))`.
Enable it in trusted projects through the user setting
`luauxtx.analysis.evaluation.enabled`. Static analysis remains active.

The 0.3.0 definitions cover `@xtx/assets`, `@xtx/system/registry`,
`@xtx/system/os`, the global `process` and its packaged `bundle`. Both module
prefixes work. Asset declarations include metadata, hashing, partial reads,
bundle detection and extraction progress callbacks. The manifest editor understands the build, metadata and Windows
tables, including glob arrays, GUI subsystem and execution level. Go to
definition on the build entrypoint opens the project script.

## Other editors

Launch `luauxtx-lsp lsp` using JSON-RPC/LSP over stdio; stdout is protocol only.
Keep the adjacent `definitions/` directory. Send workspace configuration under
`luau-lsp` (the engine wire namespace); `xtxAnalysisMode` selects the default
checking mode. Register watches for `.luaurc`, Lua files, `xtpkg.toml`,
`xtpkg.lock` and `packages/.xtpkg-imports.json`. The server advertises dynamic
watches if the client supports them. The VS Code manifest provider and commands
are client-side conveniences; semantic Luau features remain editor-independent.

## Build and test

Requirements: Python 3.10+, Git, CMake 3.24+, C++17 compiler, Node 22+ and npm.
Windows needs MSVC C++ build tools/SDK; Unix needs a C++ compiler and build tool.
Bootstrapping and npm installation access the network. Normal analysis does not.

```sh
python scripts/bootstrap.py
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target luauxtx-lsp ResolverTests --parallel 4
ctest --test-dir build -C Release --output-on-failure
python tests/integration.py --server build/bin/luauxtx-lsp
python tests/native_types.py --server build/bin/luauxtx-lsp
npm ci --prefix vscode --ignore-scripts
npm run test:unit --prefix vscode
python scripts/package.py --server build/bin/luauxtx-lsp
npm run test:integration --prefix vscode
```

On Windows append `.exe` to server paths. `scripts/package.py --stage-only`
prepares the development extension without producing a VSIX. Extension-host
tests use a separate temporary profile; `XTX_TEST_VSCODE` can select an installed
VS Code executable. Otherwise @vscode/test-electron downloads its test editor.

See [architecture](docs/architecture.md), [validation](docs/validation.md),
[contributing/releasing](CONTRIBUTING.md), and the
[ecosystem demonstration](examples/ecosystem/README.md).
Dependencies and runtime API revisions are pinned in `dependencies.json`.
After reviewing native API changes, update the module declarations and run
`python scripts/definitions.py --runtime ../LuauXTX --record`. CI uses the same
script without `--record` to reject API drift. Update the runtime revision too
when intentionally changing the supported API baseline.

## Boundaries

The optional evaluator only supplies constant paths and table keys for imports.
The Luau checker remains responsible for types. Dynamic JSON and deliberately
dynamic package APIs retain `any`. For a dynamic export with a final returned
table, completions can suggest explicit field assignments from its source.
Package-specific types belong in the package.
There is no implicit package installation, project plugin execution, telemetry,
debugger or package publishing. StyLua is optional and separate.

Indexing skips build/VCS/vendor scratch directories and symlink directories. It
is bounded to 50,000 visited entries, three seconds of enumeration, 64 MiB of
enumerated source and 10,000 indexed files per root. Individual source files are
limited to 2 MiB and import maps to 2 MiB. Open-buffer protocol messages are
limited to 32 MiB. Index limits can make whole-workspace reference/rename results
partial; directly imported modules are still resolved on demand. Index work runs
in small idle batches and gives queued editor requests priority. References and
rename report that indexing is in progress until it completes. Fragment
autocomplete is disabled after a reproduced stale-result bug; the incremental
Luau dependency frontend remains enabled. Cross-platform CI is provided; local
validation results are documented separately from CI targets.

Remaining improvements include broader platform/soak coverage, richer documentation
on individual native members, a broader code-action test corpus and better types
in dynamic third-party packages. This server cannot infer an accurate API from
arbitrary runtime metaprogramming without package-side annotations. The native
CLI currently reports the upstream engine version (1.70.1); extension/distribution
version metadata is 0.3.0. Release workflows prepare drafts; no publishing happens
during development or normal installation.
