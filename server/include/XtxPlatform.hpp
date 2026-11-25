#pragma once
#include "Platform/LSPPlatform.hpp"
#include "ModuleResolver.hpp"

namespace xtx {
fs::path definitionsDirectory();
std::string readAsset(const std::string& name);
class Platform final : public LSPPlatform {
    std::vector<std::string> natives;
public:
    Platform(WorkspaceFileResolver* resolver, WorkspaceFolder* folder);
    void setupWithConfiguration(const ClientConfiguration& config) override;
    std::optional<Luau::ModuleInfo> resolveStringRequire(const Luau::ModuleInfo* context,
        const std::string& specifier,const Luau::TypeCheckLimits& limits) override;
    void onDidChangeWatchedFiles(const lsp::FileEvent& change) override;
    void handleCompletion(const TextDocument&,const Luau::SourceModule&,Luau::Position,
        std::vector<lsp::CompletionItem>&) override;
    Luau::LanguageServer::AutoImports::ModuleVisitor getAutoImportsModuleVisitor(const Luau::ModuleName& from) override;
    std::optional<Luau::LanguageServer::AutoImports::RequirePathComputer> getAutoImportsRequirePathComputer(
        const Luau::ModuleName& from,ImportRequireStyle style) override;
};
}
