"""Small verified source overlays; upstream checkout remains unchanged.

The semantic/LSP implementation stays upstream. These hooks select our platform
and prevent execution of project plugins/config scripts during static analysis.
"""
from pathlib import Path
import sys

source, output = map(Path, sys.argv[1:])

def patch(name, replacements):
    text = (source / name).read_text(encoding="utf-8")
    for before, after in replacements:
        if text.count(before) != 1:
            raise SystemExit(f"Upstream compatibility check failed: {name}: {before[:70]}")
        text = text.replace(before, after, 1)
    destination = output / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8", newline="\n")

patch("src/platform/LSPPlatform.cpp", [
    ('#include "Platform/LSPPlatform.hpp"', '#include "Platform/LSPPlatform.hpp"\n#include "XtxPlatform.hpp"'),
    ('if (config.types.roblox && config.platform.type == LSPPlatformConfig::Roblox)', 'if (false)'),
    ('return std::make_unique<LSPPlatform>(fileResolver, workspaceFolder);', 'return std::make_unique<xtx::Platform>(fileResolver, workspaceFolder);'),
])
patch("src/Workspace.cpp", [
    ('#include "Plugin/PluginManager.hpp"', '#include "Plugin/PluginManager.hpp"\n#include "XtxPlatform.hpp"'),
    ('auto& tagRegisterGlobals =', 'loadDefinitionFile("@luauxtx", xtx::readAsset("luauxtx.d.luau"));\n    auto& tagRegisterGlobals ='),
    ('if (configuration.plugins.enabled && !configuration.plugins.paths.empty())',
     'if (false) // LuauXTX never executes workspace plugins'),
])
patch("src/WorkspaceFileResolver.cpp", [
    ('#include <optional>', '#include <optional>\n#include "ModuleResolver.hpp"'),
    ('return name.fsPath();', 'return xtx::canonicalPath(std::filesystem::u8path(name.fsPath()));'),
    ('if (std::optional<std::string> contents = Luau::FileUtils::readFile(luauConfigPath.fsPath()))',
     'if (std::optional<std::string> contents = std::nullopt) // Executable config is disabled'),
    ('if (base && isInitLuauFile(uri))', 'if (false) // LuauXTX init files resolve from their own directory'),
])
patch("src/include/LSP/ClientConfiguration.hpp", [
    ('bool enableFragmentAutocomplete = true;', 'bool enableFragmentAutocomplete = false;'),
    ('bool autocompleteEnd = false;\n    std::vector<std::string> ignoreGlobs',
     'bool autocompleteEnd = false;\n    std::string xtxAnalysisMode = "strict";\n    std::vector<std::string> ignoreGlobs'),
    ('index, fflags, bytecode, format, plugins);', 'index, fflags, bytecode, format, plugins, xtxAnalysisMode);'),
])
patch("src/operations/Rename.cpp", [
    ('for (const auto& reference : references)\n    {', '''for (const auto& reference : references)
    {
        auto path = reference.uri.fsPath();
        std::replace(path.begin(), path.end(), '\\\\', '/');
        if (path.find("/packages/") != std::string::npos)
            throw JsonRpcException(lsp::ErrorCode::RequestFailed,
                "Rename would edit an installed package. Refactor the package's source project instead.");'''),
])
