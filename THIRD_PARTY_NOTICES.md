# Third-party software

The native executable integrates JohnnyMorganz/luau-lsp and official Luau at
the exact revisions in dependencies.json. Their MIT notices are distributed
under licenses/. The source overlays are maintained in scripts/overlay.py.

The engine also includes nlohmann/json (MIT), argparse (MIT), glob (CPOL),
toml11 (MIT), rapidyaml (MIT), and doctest (MIT, test builds only). Full original engine
license files are included under licenses/engine/ and licenses/luau/.

The extension includes vscode-languageclient and its dependencies with their
original npm license files. npm package-lock.json pins the dependency graph.
Telemetry/crash reporting through Sentry and workspace Luau plugins are disabled.
