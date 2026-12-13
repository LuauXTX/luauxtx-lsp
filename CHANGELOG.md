# Changelog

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
