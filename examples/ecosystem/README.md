# Reproducible editor demonstration

Open this folder in VS Code with the LuauXTX extension. Run `xtpkg install`
explicitly, using a registry where these package versions are available.
For development, install explicit trusted local sources instead:

```sh
xtpkg add path:/path/to/pretty
xtpkg add path:/path/to/xtest
xtpkg add path:/path/to/xtgui
```

The XTGUI/XTest sources should include the public-type commits described in
docs/validation.md. Older untyped releases retain their actual dynamic types.

In main.luau, complete `gui.` to see components, `gui.createApp({ ... })` to see
window options, and `count:` to see state methods. Hover functions, Ctrl+Click
package exports, and rename the local `count`. Change title to a number or pass
a string to `count:set` to see actual Luau type diagnostics. Restore the valid
source, then **LuauXTX: Run Current File** opens the window on a supported desktop.
Analysis opens no window. The real install/runtime/LSP test is tests/packages.py.
