# Architecture and maintenance

The native target integrates the pinned JohnnyMorganz/luau-lsp C++ engine and its
official Luau submodule. Official Luau alone supplies syntax and semantics but
does not implement editor protocol/document orchestration. Reusing the mature
LSP avoids a new parser, type model or superficial completion database. It also
retains existing overload, contextual inference, documentation and refactoring
implementations. The server is independent of VS Code and the runtime process.

`scripts/bootstrap.py` verifies both exact source revisions. CMake invokes
`scripts/overlay.py`, which checks each source anchor exactly once and writes
small generated copies under build/overlay. The dependency checkout remains
unchanged. A failed compatibility check stops the build; updates are deliberate.

`ModuleResolver.cpp` implements LuauXTX file/native/package precedence and path
guards. Canonical paths identify frontend modules. Open managed documents also
match their canonical identity, so file aliases use unsaved source. Import maps
are cached by size and mtime in at most sixteen entries, with explicit watch
invalidation. Bad maps/records cannot fall through to a less-local package.

`XtxPlatform.cpp` plugs into native require analysis, AST-aware string completion,
semantic auto-import enumeration and watched-file/configuration changes. Package
imports use actual exported types, not package names hardcoded to signatures.
Auto-import names use the package name instead of `src/init.luau`; the AST import
visitor prevents adding another require when that module already has an alias.

`definitions/modules` is the audited native library inventory. The source hash
manifest records the runtime and declarations reviewed together. The generation
script derives global aliases from those same declarations. It detects drift,
not arbitrary Rust signature generation. The real Luau engine validates every
module and representative native calls in tests/native_types.py.

The editor client handles activation, settings, crash restart limits, output,
status and file watches. Manifest TOML/lock/cache support is a separate bounded
client module. Its parsers follow XTPKG's actual encodings. Lock metadata is for
display/staleness; it never replaces the installed map or verifies package
integrity. Source analysis never fetches registry metadata or changes lockfiles.

Ordinary edits invalidate the incremental Luau dependency graph. Semantic requests
use the engine's cancellation tokens; the input thread handles cancel messages
while analysis runs. Document changes ignore stale versions. The official engine
converts UTF-16 protocol positions to Luau byte positions and back. Manifest
diagnostics debounce 150 ms with version guards; semantic pull diagnostics use
the language client's scheduler. Full-document fragment autocomplete is disabled
after a reproduced stale-buffer regression, rather than returning outdated data.

Root enumeration and source/import/protocol sizes are bounded (README lists the
limits). Indexing parses the module graph rather than typechecking every file
eagerly. It runs on the semantic worker only while the message queue is empty,
yielding after sixteen modules or about 20 ms; no concurrent frontend access or
idle busy polling is introduced. References/rename ask for a retry until that
index finishes. Bounded indexing can yield partial workspace navigation; there is no
claim of comprehensive references beyond the indexed graph. Normal semantic
requests analyze reachable modules on demand.

Project `.config.luau`, plugins and Roblox platform/process integration are
disabled in the engine adapter. JSON `.luaurc` remains declarative analysis
configuration, with runtime-compatible resolution independent of its aliases.
The VS Code client ignores custom executable settings in untrusted workspaces;
run/install/format commands require trust. Explicit user commands use native
process argument arrays. Formatter subprocesses have cancellation/output/time
limits and only return edits for the version they formatted.

Release workflows build native targets and platform VSIX files independently.
There is no marketplace token or automatic publishing step. `scripts/package.py`
checks that the archive actually contains the native server, definitions and
production language-client dependency before declaring success. The package
license inventory includes the upstream glob implementation's CPOL notice.
