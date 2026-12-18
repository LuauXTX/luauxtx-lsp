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
    if not destination.exists() or destination.read_text(encoding="utf-8") != text:
        destination.write_text(text, encoding="utf-8", newline="\n")

patch("luau/Analysis/src/ConstraintGenerator.cpp", [
    ('if (i == 0 && matchAssert(*call))', '''// Contextualize the comparator from the already checked array.
            // Keep the ordinary call constraints, annotations and return checks.
            if (i == 1 && args.size() == 1 && arg->is<AstExprFunction>() && !call->self)
            {
                auto* member = call->func->as<AstExprIndexName>();
                auto* base = member ? member->expr->as<AstExprGlobal>() : nullptr;
                auto* array = get<TableType>(follow(args.front()));
                // An annotated local can still be blocked until constraints
                // solve. Its declared type is available during generation.
                if (!array)
                    if (auto* local = exprArgs[0]->as<AstExprLocal>(); local && local->local->annotation)
                        if (auto* declared = module->astResolvedTypes.find(local->local->annotation))
                            array = get<TableType>(follow(*declared));
                if (base && base->name == "table" && member->index == "sort" && array && array->indexer)
                {
                    TypeId element = array->indexer->indexResultType;
                    expectedType = arena->addType(FunctionType{arena->addTypePack({element, element}),
                        arena->addTypePack({builtinTypes->booleanType})});
                }
            }
            if (i == 0 && matchAssert(*call))'''),
])
patch("luau/Analysis/include/Luau/FileResolver.h", [
    ('    bool optional = false;', '''    bool optional = false;
    bool dynamic = false;
    std::vector<ModuleName> alternatives = {};'''),
])
patch("luau/Analysis/src/RequireTracer.cpp", [
    ('#include "Luau/RequireTracer.h"', '#include "Luau/RequireTracer.h"\n#include "PathAnalysis.hpp"'),
    ('    tracer.process(limits);', '''    tracer.process(limits);
    xtx::tracePaths(root, fileResolver, currentModuleName, limits, tracer.requireCalls, result);'''),
])
patch("luau/Analysis/src/BuiltinDefinitions.cpp", [
    ('        return WithPredicate<TypePackId>{arena.addTypePack({typechecker.checkRequire(scope, *moduleInfo, expr.location)})};',
     '''    {
        if (moduleInfo->dynamic)
            return WithPredicate<TypePackId>{arena.addTypePack({typechecker.anyType})};
        if (!moduleInfo->alternatives.empty())
        {
            std::vector<TypeId> types;
            for (const auto& name : moduleInfo->alternatives)
                types.push_back(typechecker.checkRequire(scope, ModuleInfo{name}, expr.location));
            return WithPredicate<TypePackId>{arena.addTypePack({arena.addType(UnionType{std::move(types)})})};
        }
        return WithPredicate<TypePackId>{arena.addTypePack({typechecker.checkRequire(scope, *moduleInfo, expr.location)})};
    }'''),
    ('''        TypeId moduleType = FFlag::LuauCyclicRequireTypeInference
                                ? context.solver->resolveModule(*moduleInfo, context.callSite->location, *context.constraint->moduleName)
                                : context.solver->DEPRECATED_resolveModule(*moduleInfo, context.callSite->location);''',
     '''        auto resolve = [&](const ModuleInfo& info) {
            return FFlag::LuauCyclicRequireTypeInference
                ? context.solver->resolveModule(info, context.callSite->location, *context.constraint->moduleName)
                : context.solver->DEPRECATED_resolveModule(info, context.callSite->location);
        };
        TypeId moduleType = context.solver->builtinTypes->anyType;
        if (!moduleInfo->alternatives.empty())
        {
            std::vector<TypeId> types;
            for (const auto& name : moduleInfo->alternatives)
                types.push_back(resolve(ModuleInfo{name}));
            moduleType = context.solver->arena->addType(UnionType{std::move(types)});
        }
        else if (!moduleInfo->dynamic)
            moduleType = resolve(*moduleInfo);'''),
])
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
    ('change.uri.filename() == ".luaurc" ||',
     'change.uri.filename() == ".xtpkg-imports.json" || change.uri.filename() == "xtpkg.toml" || change.uri.filename() == "xtpkg.lock" || change.uri.filename() == ".luaurc" ||'),
    ('auto& textDocument = fileResolver.managedFiles.at(uri);',
     'auto& textDocument = fileResolver.managedFiles.at(uri);\n    if (params.textDocument.version <= textDocument.version()) return;'),
    ('Luau::FileUtils::traverseDirectoryRecursive(directory,', 'xtx::traverseSources(directory,'),
    ('moduleNames.size() >= config.index.maxFiles', 'moduleNames.size() >= std::min<size_t>(config.index.maxFiles, 10000)'),
    ('''    frontend.parseModules(moduleNames);

    client->sendLogMessage(lsp::MessageType::Info,
        "Indexed " + std::to_string(frontend.stats.files) + " files (" + std::to_string(frontend.stats.lines) +
            " lines)\\n Time read: " + std::to_string(frontend.stats.timeRead) + "\\n Time parse: " + std::to_string(frontend.stats.timeParse));

    client->sendWorkDoneProgressEnd(kIndexProgressToken, "Indexed " + std::to_string(moduleNames.size()) + " files");''',
     '    xtx::queueIndex(*this, std::move(moduleNames));'),
])
patch("src/WorkspaceFileResolver.cpp", [
    ('#include <optional>', '#include <optional>\n#include "ModuleResolver.hpp"'),
    ('return name.fsPath();', 'return xtx::canonicalPath(std::filesystem::u8path(name.fsPath()));'),
    ('if (std::optional<std::string> contents = Luau::FileUtils::readFile(luauConfigPath.fsPath()))',
     'if (std::optional<std::string> contents = std::nullopt) // Executable config is disabled'),
    ('if (base && isInitLuauFile(uri))', 'if (false) // LuauXTX init files resolve from their own directory'),
    ('return getTextDocument(getUri(name));', '''if (auto document = getTextDocument(getUri(name))) return document;
    for (const auto& [uri, document] : managedFiles)
        if (uri.scheme == "file" && getModuleName(uri) == name) return &document;
    return nullptr;'''),
    ('if (auto* textDoc = getTextDocument(uri))', 'if (auto* textDoc = getTextDocumentFromModuleName(name))'),
    ('return configCache[uri] = result;', 'result.aliases.clear(); // LuauXTX has no .luaurc path aliases\n    return configCache[uri] = result;'),
])
patch("src/platform/StringRequireAutoImporter.cpp", [
    ('#include "Platform/StringRequireAutoImporter.hpp"', '#include "Platform/StringRequireAutoImporter.hpp"\n#include "XtxPlatform.hpp"'),
    ('auto processModule = [&](const Luau::ModuleName& moduleName)',
     'auto imported = xtx::importedModules(ctx);\n    auto processModule = [&](const Luau::ModuleName& moduleName)'),
    ('auto name = requireNameFromModuleName(moduleName);',
     '''auto computedPath = ctx.requirePathComputer ? (*ctx.requirePathComputer)(ctx.from, moduleName) : std::nullopt;
        auto name = computedPath && xtx::validPackageName(computedPath->first)
            ? makeValidVariableName(std::filesystem::u8path(computedPath->first).filename().u8string()) : requireNameFromModuleName(moduleName);
        if (imported.count(moduleName)) return;'''),
    ('auto computed = (*ctx.requirePathComputer)(ctx.from, moduleName);', 'auto computed = computedPath;'),
    ('if (isInitLuauFile(from))', 'if (false) // LuauXTX resolves init files from their own directory'),
])
patch("src/LanguageServer.cpp", [
    ('    messages.pop();','    messages.pop();\n    xtx::beginAnalysisPass();'),
    ('#include "LSP/LanguageServer.hpp"', '#include "LSP/LanguageServer.hpp"\n#include "XtxPlatform.hpp"\n#include "PathAnalysis.hpp"'),
    ('messages.push(std::move(msg));', '''if (msg.method == "textDocument/didChange" || msg.method == "textDocument/didClose" ||
                            msg.method == "workspace/didChangeConfiguration" || msg.method == "workspace/didChangeWatchedFiles" ||
                            msg.method == "textDocument/completion" || msg.method == "textDocument/hover")
                            xtx::cancelEvaluation();
                        messages.push(std::move(msg));'''),
    ('Response response;\n\n    if (method', '''if (method == "textDocument/rename" || method == "textDocument/references" || method == "textDocument/prepareRename") {
        ASSERT_PARAMS(baseParams, "navigation")
        auto folder = findWorkspace(baseParams->at("textDocument").at("uri").get<Uri>());
        if (auto* platform = dynamic_cast<xtx::Platform*>(folder->platform.get()); platform && platform->isIndexing())
            throw JsonRpcException(lsp::ErrorCode::ServerCancelled, "Workspace indexing is in progress; retry navigation when indexing finishes");
    }
    Response response;

    if (method'''),
    ('''    messagesCv.wait(guard,
        [this]
        {
            return !messages.empty() || shutdownRequested;
        });''', '''    while (messages.empty() && !shutdownRequested) {
        guard.unlock();
        bool worked = false;
        for (const auto& folder : workspaceFolders)
            if (auto* platform = dynamic_cast<xtx::Platform*>(folder->platform.get()); platform && platform->indexStep()) {
                worked = true; break;
            }
        guard.lock();
        if (!worked) messagesCv.wait(guard, [this] { return !messages.empty() || shutdownRequested; });
    }'''),
    ('watchers.push_back(lsp::FileSystemWatcher{"**/.luaurc"});', '''watchers.push_back(lsp::FileSystemWatcher{"**/.luaurc"});
        watchers.push_back(lsp::FileSystemWatcher{"**/packages/.xtpkg-imports.json"});
        watchers.push_back(lsp::FileSystemWatcher{"**/xtpkg.toml"});
        watchers.push_back(lsp::FileSystemWatcher{"**/xtpkg.lock"});'''),
    ('if (client->readRawMessage(jsonString))', 'if (!client->readRawMessage(jsonString)) std::exit(1);\n        else'),
])
patch("src/operations/Diagnostics.cpp", [
    ('#include "LSP/Workspace.hpp"', '#include "LSP/Workspace.hpp"\n#include "XtxPlatform.hpp"'),
    ('Luau::FileUtils::traverseDirectoryRecursive(rootPath,', 'xtx::traverseSources(rootPath,'),
    ('files.push_back(uri);', 'if (files.size() < std::min<size_t>(config.index.maxFiles, 10000)) files.push_back(uri);'),
])
patch("src/LuauExt.cpp", [
    ('#include "LSP/LuauExt.hpp"', '#include "LSP/LuauExt.hpp"\n#include "XtxPlatform.hpp"'),
    ('diagnostic.message = message;', 'diagnostic.message = xtx::resolutionError(error, fileResolver).value_or(message);'),
])
patch("src/LuauFileUtils.cpp", [('if (length < 0)', 'if (length < 0 || length > 2 * 1024 * 1024)')])
patch("src/transport/StdioTransport.cpp", [
    ('std::getline(std::cin, output);\n    return true;', '''output.clear(); char character;
    while (std::cin.get(character)) {
        if (character == '\\n') return true;
        if (output.size() >= 4096) return false;
        output.push_back(character);
    }
    return false;'''),
])
original = (source / 'src/JsonRpc.cpp').read_text(encoding='utf-8')
begin = original.index('    unsigned int contentLength = 0;', original.index('bool readRawMessage'))
end = original.index('\n}', begin)
patch('src/JsonRpc.cpp', [(original[begin:end], '''    unsigned int contentLength = 0;
    bool found = false;
    std::string line;
    for (unsigned headers = 0;; ++headers) {
        if (headers >= 32 || !transport->readLine(line)) return false;
        trim_end(line);
        if (line.empty()) break;
        const auto colon = line.find(':');
        if (colon == std::string::npos) return false;
        auto key = line.substr(0, colon);
        for (char& c : key) if (c >= 'A' && c <= 'Z') c += 'a' - 'A';
        if (key != "content-length") continue;
        if (found) return false;
        found = true;
        auto number = line.substr(colon + 1);
        const auto first = number.find_first_not_of(" \\t");
        if (first == std::string::npos) return false;
        number.erase(0, first);
        for (char c : number) {
            if (c < '0' || c > '9' || contentLength > (32 * 1024 * 1024 - (c - '0')) / 10) return false;
            contentLength = contentLength * 10 + (c - '0');
        }
    }
    if (!found || !contentLength) return false;
    output.resize(contentLength);
    transport->read(output.data(), contentLength);
    return true;''')])
patch("src/include/LSP/ClientConfiguration.hpp", [
    ('bool enableFragmentAutocomplete = true;', 'bool enableFragmentAutocomplete = false;'),
    ('bool autocompleteEnd = false;\n    std::vector<std::string> ignoreGlobs',
     'bool autocompleteEnd = false;\n    std::string xtxAnalysisMode = "strict";\n    nlohmann::json xtxEvaluation = nlohmann::json::object();\n    std::vector<std::string> ignoreGlobs'),
    ('index, fflags, bytecode, format, plugins);', 'index, fflags, bytecode, format, plugins, xtxAnalysisMode, xtxEvaluation);'),
])
patch("src/operations/GotoDefinition.cpp", [
    ('''        if (ancestry.size() >= 2)
        {
            if (auto call = ancestry[ancestry.size() - 2]->as<Luau::AstExprCall>(); call && types::matchRequire(*call))
            {
                if (auto moduleInfo = frontend.moduleResolver.resolveModuleInfo(moduleName, *call))
                {
                    if (auto uri = platform->resolveToRealPath(moduleInfo->name))
                    {
                        result.emplace_back(lsp::Location{*uri, lsp::Range{{0, 0}, {0, 0}}});
                    }
                }
            }
        }''', '''        for (auto it = ancestry.rbegin(); it != ancestry.rend(); ++it)
        {
            auto* call = (*it)->as<Luau::AstExprCall>();
            if (!call || !types::matchRequire(*call)) continue;
            if (auto info = frontend.moduleResolver.resolveModuleInfo(moduleName, *call))
            {
                auto add = [&](const Luau::ModuleName& target) {
                    if (!target.empty())
                        if (auto uri = platform->resolveToRealPath(target))
                            result.emplace_back(lsp::Location{*uri, lsp::Range{{0, 0}, {0, 0}}});
                };
                add(info->name);
                for (const auto& target : info->alternatives) add(target);
            }
            break;
        }'''),
])
patch("src/operations/Rename.cpp", [
    ('#include "LSP/Workspace.hpp"', '#include "LSP/Workspace.hpp"\n#include "ModuleResolver.hpp"'),
    ('for (const auto& reference : references)\n    {', '''const auto protectedRoots = xtx::installedRoots(std::filesystem::u8path(rootUri.fsPath()) / "__editor__.luau");
    for (const auto& reference : references)
    {
        if (xtx::isInstalledPath(std::filesystem::u8path(reference.uri.fsPath()), protectedRoots))
            throw JsonRpcException(lsp::ErrorCode::RequestFailed,
                "Rename would edit an installed package. Refactor the package's source project instead.");'''),
])
