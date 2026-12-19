# Validation record

## 0.2.1

The Windows x64 VSIX passed the isolated installation and native navigation
tests. A separate clean VS Code profile upgraded from 0.2.0 to 0.2.1 without
`--force`. Both installations reported the same extension ID. The packaged
asset declarations include `isBundled` and match runtime revision `c4cf732`.

## 0.2.0

The Windows x64 server passed the inference regression suite covering type
packs, narrowing, generic callbacks, sorted arrays, dynamic and missing
imports, edited dependencies, cancellation and sandbox limits. The tests
query the compiled server over stdio. See [evaluation](evaluation.md) for
the VM boundaries and reproduction commands. CTest, the other four stdio
suites, 17 extension unit tests, all 32 native declarations and the extracted
VSIX passed. The real-package test installed XTGUI, Pretty and XTest into
a temporary consumer, verified a frozen install and checked runtime imports,
editor completions and package navigation. XTest uses a dynamic cache return.
Its `create` completion comes from a field assigned on the returned binding.

The following Windows 11 x64 measurements used synthetic modules, with
20 requests per warm operation. Each pair shows median / p95 in ms.
The static scenario imports a literal and the opt-in scenario computes the
same path through a function. The benchmark verifies completion of the imported
function in both scenarios. Other builds were running during these measurements,
so the figures include the effects of competing CPU and disk activity.

| Modules | Evaluation | First diagnostics | Full index | Hover | Diagnostics | Edit + completion |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 100 | off | 181 ms | 1.94 s | 3.40 / 5.38 | 0.80 / 1.19 | 2.95 / 4.74 |
| 100 | on | 143 ms | 0.94 s | 4.95 / 6.03 | 0.93 / 1.64 | 4.57 / 5.84 |
| 5,000 | off | 1.07 s | 92.59 s | 8.13 / 11.11 | 1.93 / 4.18 | 6.62 / 11.43 |
| 5,000 | on | 1.55 s | 102.11 s | 6.20 / 11.76 | 1.44 / 3.34 | 6.25 / 13.03 |

On the two large runs, source reads accounted for 87 and 93 seconds.
During indexing the p95 hover latencies were 35.45 and 57.30 ms.
The final working sets were 51.07 and 51.56 MiB.

## 0.1.4

The Windows x64 build passed CTest, the four stdio suites, the runtime
source hash check and all 16 extension unit tests. All 30 declarations
typechecked against the build and the extracted standalone ZIP. New
checks exercise filesystem metadata overloads, structured error callbacks,
safe write and rename options, UTF-16 buffers and invalid arguments.

The packaged VSIX installed in an isolated profile and resolved both
the filesystem and UTF-16 APIs. VS Code 1.151.0 passed the editor
integration suites in normal and Restricted Mode.

## 0.1.3

The Windows x64 Release build passed CTest, the four stdio suites, source
hash validation and all 16 extension unit tests. All 29 native declarations
typechecked in the build and the extracted server ZIP. The regressions
cover path and JSON completions, relative path signature help, valid and
invalid calls, and the shared JSON/YAML null sentinel.

The packaged VSIX installed and resolved definitions in an isolated VS Code
profile. Normal and Restricted Mode editor integration tests passed.

## 0.1.2

The Windows x64 Release build passed CTest, all four stdio suites, the runtime
source hash check and 16 extension unit tests. All 29 native declarations
typechecked in the build and the extracted server ZIP. The runtime FFI
example and JIT benchmark produced no language server errors.

The VSIX installed and resolved native definitions in an isolated VS Code
profile. Normal and Restricted Mode integration tests passed. Run Current
File was exercised with `luauxtx.runtime.nativeMode` set to `all`. Unit tests
also cover the default and disabled modes and reject FFI permission flags
as native mode settings.

## 0.1.1

The Windows x64 Release build passed CTest, all four stdio suites, the runtime
source hash check, and 15 extension unit tests. All 29 declarations typechecked
in both the build and the extracted server ZIP. The tests cover both native
prefixes, FFI member completion, hover, signature help, invalid descriptors,
and duplicate import suppression.

VS Code 1.150.0 passed the extension tests in normal and Restricted Mode
profiles. The normal profile also ran the LuauXTX and XTPKG process tests.
A separate isolated installation of the VSIX verified navigation from
`@xtx/ffi` to the bundled declaration.

## 0.1.0 baseline

Local checks used Windows 11 x64, MSVC 19.51, CMake 4.3.0-rc2, Python,
Node 24 and an installed VS Code editor. The server is a Release executable
using the static MSVC runtime. Runtime/API revisions are in dependencies.json;
the engine and Luau submodule pins are verified by the bootstrap script.

| Check | Local result |
| --- | --- |
| CMake Release build and CTest resolver executable | Passed |
| Real stdio foundation | Diagnostics, package types/completion, documented hover, definition, rename, symbols, tokens, hints passed |
| Real stdio regressions | References, signatures, protected rename, imports/quick fixes, native imports, map refresh, UTF-16 edits and stale versions passed |
| Resolution/reliability | Independent roots, native/relative precedence, canonical unsaved imports, missing-package messages and cancellation passed |
| Protocol malformed/oversized headers | Rejected without crash |
| Native type declarations | All 28 modules plus process/Promise/task/fs/http globals passed actual typechecking |
| Extension units | 15 manifest, lockfile, package-boundary and launcher tests passed |
| Supported VS Code extension-host tests | Activation, startup, diagnostics toggle, native completion, symbols, commands, restart, automatic crash recovery and settings passed |
| Real tools in isolated VS Code profile | StyLua formatting, Run Current File with spaces and Install Dependencies passed |
| Restricted Mode in a normal isolated editor | Bundled server works; custom executable ignored; install and formatting blocked |
| Real XTPKG install/frozen + runtime + LSP | XTGUI options/components/state errors, Pretty/XTest inference and package navigation passed; lock unchanged by analysis |
| Companion package runtime regressions | XTGUI 35 tests passed; XTest 210 integration checks and 48 Luau self-tests passed |
| Ecosystem example | Installed demo opened, rendered and closed a real native GPU window successfully |
| Distribution | VSIX installed in a temporary VS Code profile; distributed server/definitions/dependencies and native navigation passed |

The package test clones local committed sources, installs them with the native
runtime and real XTPKG, then checks bare imports and semantic requests. The
language server does not invoke those tools. XTGUI supplies its own flattened
public types, XTest declares its matcher/registration/result contracts, and Pretty
declares its printer/optional-options contract; no package names are hardcoded in the LSP.
Those companion source changes are local commits and must be distributed with
the packages to benefit users of older package releases.

## Reproduce

```sh
ctest --test-dir build -C Release --output-on-failure
python tests/integration.py --server build/bin/luauxtx-lsp
python tests/features.py --server build/bin/luauxtx-lsp
python tests/resolution.py --server build/bin/luauxtx-lsp
python tests/native_types.py --server build/bin/luauxtx-lsp
npm run test:unit --prefix vscode
python scripts/package.py --server build/bin/luauxtx-lsp --stage-only
npm run test:integration --prefix vscode
```

Windows server paths end in `.exe`. `XTX_TEST_VSCODE` selects an installed editor.
Optional `XTX_TEST_STYLUA`, `XTX_TEST_RUNTIME` and `XTX_TEST_XTPKG` select explicit
tools for editor command tests; package caches/configuration stay temporary.
Set `XTX_TEST_UNTRUSTED=1` to run Restricted Mode checks in a separate normal
editor with a test-only driver. Some VS Code extension-test modes force trust,
so that check deliberately avoids `--extensionTestsPath`. It asserts the actual
trust state, rather than mocking the VS Code API. Profiles are removed on exit.

## Performance

Measured by tests/benchmark.py; raw samples summarized in
[benchmark-windows-x64.json](benchmark-windows-x64.json). Workloads are generated
typed three-line modules plus one importing file, not representative of every
application or type-level program. Twenty warm samples per operation:

| Module files | First diagnostics | Full background index | Warm completion p95 | Hover while indexing p95 | Working set |
| --- | --- | --- | --- | --- | --- |
| 100 | 375 ms | 701 ms | 2.24 ms | 21.26 ms | 11.86 MiB |
| 1,000 | 177 ms | 3.93 s | 2.24 ms | 26.86 ms | 18.95 MiB |
| 5,000 | 1.31 s | 31.67 s | 2.07 ms | 28.45 ms | 50.67 MiB |

First file reads dominate the large Windows sample. Indexing yields to queued
semantic requests after at most sixteen modules or about 20 ms of work; a single
filesystem read/parser invocation is not preempted. Full indexing finishes in
the background. References/rename ask the client to retry until it finishes.
The elapsed budget is cooperative, not a hard wall-clock guarantee.

## Limits of this validation

Linux x64 and macOS x64/arm64 build/editor tests are defined in GitHub Actions;
they were not run on this Windows machine. Their presence is not a hosted pass.
The API-drift job may require a read-only token for private runtime sources.
No GitHub release, Marketplace publication or push was performed.

No long-duration soak, remote filesystem, symlink privilege matrix, device,
every native operation's runtime execution, or exhaustive semantic/code-action
coverage is claimed. Existing mature engine features are available, but only
the checks listed above have local integration evidence. Invalid project Lua
is diagnosed, not executed. Dynamic user tables and metaprogrammed exports may
need package-side type annotations. The configured bounded index can produce
partial whole-workspace results beyond its limits, with a warning at the file cap.

XTGUI's constructor declarations use dot calls for contextual inference; colon
calls still work at runtime. Its render callback's optional namespace parameter
is dynamic to bound recursive type complexity; the captured `gui` import remains
fully typed. These package-side limits are documented in XTGUI's public API guide.
