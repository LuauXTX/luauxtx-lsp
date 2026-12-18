# Evaluation-assisted module resolution

The server uses the pinned Luau parser, type checker, bytecode compiler and
interpreter. The static tracer first resolves constants, local bindings,
concatenation, table lookups and conditional alternatives. Every concrete
target creates a real dependency edge through the existing filesystem,
native-module and xtpkg resolver. For a table indexed by an unknown key, all
known candidate values must be strings. Alternatives are limited to 16.
Writes, aliases or untracked table use prevent treating a table as immutable.
The solver combines the actual exported types. An unresolvable dynamic path
has an `any` result. Literal mistakes, missing computed targets, invalid
argument counts and incompatible uses of known exports remain diagnostic.

## Enable evaluation

Use VS Code user settings in a trusted workspace.

```json
{
  "luauxtx.analysis.evaluation.enabled": true,
  "luauxtx.analysis.evaluation.instructionBudget": 100000,
  "luauxtx.analysis.evaluation.timeoutMs": 50,
  "luauxtx.analysis.evaluation.memoryLimitMB": 16,
  "luauxtx.analysis.evaluation.passBudgetMs": 200
}
```

The feature defaults to off. The client sends these five fields in the
`xtxEvaluation` object of its language server configuration. Other clients
can send that object directly. Enablement is machine-scoped so a cloned
workspace cannot grant itself permission.

```luau
local function pathFor(name: string)
    return "../providers/" .. name:lower()
end

local provider = require(pathFor("LOCAL"))
```

Only a computed import path can receive an evaluated result. The result is
specific to this expression and its dependencies. No variable or function is
globally narrowed based on a single execution. Unknown inputs, mutations,
side effects, unsupported operations and budget overruns retain static analysis.

## Isolation and limits

The evaluator gathers the selected expression and its known local dependencies
by AST binding identity. It does not run the document, import modules or launch
a runtime process. Each cache miss uses a new allocator-limited Luau state.
The VM has no host environment, standard libraries, file access, external
module loader, process API, credentials, FFI, network, registry or debug API.
The frozen environment contains only a limited scalar `tostring` and
byte-oriented `string.lower`, `upper`, `len`, `sub` and `reverse`. Native
helpers reject inputs over 4096 bytes and charge work against the instruction
budget. Arithmetic, table construction and conditionals use Luau instructions.
Only a string path or a string lookup key of up to 4096 bytes goes back to
the ordinary static resolver. For example, an evaluated key can select one
entry from a constant provider map. Unknown keys retain the union of exports.

The pinned interpreter exposes `lua_singlestep` and `debugstep`. The server
counts observable dispatch steps. The VM skips some internal instructions,
so this is an approximation of bytecode work. A safepoint interrupt checks
cancellation and elapsed time. The allocator enforces the VM memory cap.
Compilation and AST serialization occur outside this allocator. A 512-node
slice limit, 12 captured bindings and a 16 KiB generated-source limit bound
the compiler input. Timeouts are cooperative and cannot interrupt a single
compiler call. The total budget applies to a semantic message or idle index
batch. Incoming edits, configuration changes, hover and completion requests
signal cancellation from the reader thread.

Each workspace caches up to 256 results with about 1 MiB of keys and values.
Keys contain the expression and its referenced initializer text. The cache
only holds paths. Module types and dependencies remain in Luau's invalidated
graph. File watch events and settings updates clear cached results. Changing
bundled declarations requires restarting the server. Document edits that do
not affect a slice can reuse its result.

## Validation

Run these commands from the language server checkout after building.

```sh
python tests/inference.py --server build/bin/luauxtx-lsp
python tests/benchmark.py --server build/bin/luauxtx-lsp --sizes 100 5000
python tests/benchmark.py --server build/bin/luauxtx-lsp --sizes 100 5000 --evaluation
```

Use the `.exe` suffix on Windows. The benchmark exercises real JSON-RPC
diagnostics, hover and completion after document changes. In evaluation mode
the import comes from a local function returning a computed path.
