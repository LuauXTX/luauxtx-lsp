# Changelog

## 0.4.0

- Add LuauXTX desktop and worker APIs, streaming IO, IPC, SQLite, XML, compression and diagnostics.
- Type cancellable Promises, interactive children, file handles, asset streams and FFI pointer slots.

## 0.3.0

- Resolve registry-qualified XTPKG imports and package-local aliases in completion and navigation.
- Support project registry mappings, format 3 lockfiles and registry-aware package suggestions.
- Add types for asynchronous runtime DLL inspection.

## 0.2.1

- Add completion and type checking for `isBundled`, `stat`, `size`, `hash` and `readRange` on the assets module and `process.bundle`.
- Infer the byte counts passed to `extract` progress callbacks and check hash algorithm names.

## 0.2.0

- Type pointer-sized FFI integers, bounded memory views, native error snapshots and the desktop text clipboard.

- Track computed imports and unions through Luau's dependency graph.
- Infer typed array comparator parameters and preserve Luau's capture narrowing.
- Add opt-in bounded expression evaluation in a separate Luau VM.
- Type installer APIs, process bundles and asset extraction. Add build manifest editing.

## 0.1.4

- Add typed filesystem errors, timestamps, metadata listings, path checks and safe write and rename options.
- Add UTF-16 buffer conversion under both native module prefixes.

## 0.1.3

- Complete and typecheck `path.absolute`, `path.relative` and `path.parts` under both module prefixes.
- Add JSON formatting, byte limits, shape checks, explicit empty objects and the shared JSON/YAML null sentinel.

## 0.1.2

- Support string signatures and bulk library bindings alongside FFI table descriptors.
- Highlight `--!native` and `@native` and add the `ffibind` snippet.
- Select directive-based, all-function or interpreted execution for Run Current File
  with `luauxtx.runtime.nativeMode`. FFI still requires explicit CLI permission.

## 0.1.1

- Resolve and complete `@xtx/` as an alias for every `@luauxtx/` module.
- Add FFI types for library bindings, signatures, structs, callbacks, and managed
  memory. Editor analysis never loads native libraries.
- Fix bootstrapping a fresh checkout when the upstream default branch has advanced.

## 0.1.0

Initial native language server and VS Code client. Official Luau semantic
analysis through pinned luau-lsp; LuauXTX native APIs, XTPKG resolution and
package auto-imports; manifest diagnostics, explicit project commands, and
optional StyLua formatting. Native binaries and declarations ship in each
platform VSIX. See README for compatibility and current limits.
