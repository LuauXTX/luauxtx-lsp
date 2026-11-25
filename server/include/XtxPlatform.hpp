#pragma once
#include "Platform/LSPPlatform.hpp"
#include "ModuleResolver.hpp"
#include "Platform/StringRequireAutoImporter.hpp"

namespace xtx {
fs::path definitionsDirectory();
std::string readAsset(const std::string& name);
void traverseSources(const std::string&, const std::function<void(const std::string&)>&);
std::optional<std::string> packageVariableName(const std::string& from, const std::string& target);
bool alreadyImported(const Luau::LanguageServer::AutoImports::StringRequireAutoImporterContext&, const std::string& target);
class Platform final : public LSPPlatform {
    std::vector<std::string> natives;
public:
    Platform(WorkspaceFileResolver* resolver, WorkspaceFolder* folder);
    void setupWithConfiguration(const ClientConfiguration& config) override;
    std::optional<Luau::ModuleInfo> resolveStringRequire(const Luau::ModuleInfo* context,
        const std::string& specifier,const Luau::TypeCheckLimits& limits) override;
    void onDidChangeWatchedFiles(const lsp::FileEvent& change) override;
    std::unique_ptr<Luau::RequireSuggester> getRequireSuggester() override { return nullptr; }
    void handleCompletion(const TextDocument&,const Luau::SourceModule&,Luau::Position,
        std::vector<lsp::CompletionItem>&) override;
    Luau::LanguageServer::AutoImports::ModuleVisitor getAutoImportsModuleVisitor(const Luau::ModuleName& from) override;
    std::optional<Luau::LanguageServer::AutoImports::RequirePathComputer> getAutoImportsRequirePathComputer(
        const Luau::ModuleName& from,ImportRequireStyle style) override;
};
}
