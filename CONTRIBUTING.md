# Contributing

Build instructions are in README. Keep runtime/package behavior authoritative:
inspect LuauXTX `src/resolution.rs`, `src/native.rs`, `lib/`, and XTPKG's
Manifest/Toml/Lockfile/Installer modules before changing integrations. Add actual
stdio or extension-host regression coverage for behavior changes. Do not run
project code during analysis or add automatic tool/dependency downloads.

The pinned engine owns Luau syntax and semantics. Use its existing AST/type/LSP
facilities; do not parse Luau with regular expressions. Keep the dependency
checkout clean. Put minimal, checked source overlays in scripts/overlay.py.
Every include consumer must put generated header overlays before upstream
headers, including CLI/test targets, to prevent mismatched C++ type layouts.

When updating the engine, update both exact engine/Luau revisions in
dependencies.json. Run bootstrap and every native/editor test before committing.
When updating native signatures, audit actual public runtime wrappers, update
definitions/modules, and record/check source hashes with scripts/definitions.py.
That script is a drift checker, not an automatic signature correctness proof.

For semantic package regression tests use explicit local trusted Git checkouts:

```sh
python tests/packages.py --server build/bin/luauxtx-lsp --runtime /path/to/luauxtx \
  --xtpkg ../xtpkg --xtgui ../xtgui --xtest ../xtest --pretty ../pretty
```

The test clones committed source HEADs, installs snapshots using real XTPKG in a
temporary project, checks native runtime imports and queries the real server.
No user settings, cache, global packages or registry credentials are used.

## Releases

Run scripts/package.py for a platform VSIX and standalone server ZIP. Test the
VSIX before distribution. Keep extension/version metadata, changelog and API
baseline consistent. A `v<version>` tag triggers tested platform builds and a
**draft** GitHub release with checksums. A maintainer reviews/publishes that draft
separately. The release script refuses to change an already published release.
Nothing in the build publishes to the Visual Studio Marketplace.

For Marketplace publication, a maintainer needs a real `LuauXTX` publisher and
their own authorized publishing credentials. Install vsce through the pinned
development dependencies, authenticate using VS Code's documented publishing
process and publish the reviewed platform artifacts. Do not commit tokens or
place credentials in workspace settings. No credentials are supplied here.

Private companion repositories require a read-only cross-repository
`DEPENDENCIES_READ_TOKEN` for the API-drift CI job. The default workflow token
only grants access to this repository. New XTGUI/XTest public-type annotations
must be published in those repositories before testing their remote versions;
the local integration runner tests explicit committed local sources today.
