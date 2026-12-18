#pragma once
#include "Platform/LSPPlatform.hpp"
#include "ModuleResolver.hpp"
#include "Platform/StringRequireAutoImporter.hpp"

namespace xtx {
fs::path definitionsDirectory();
std::string readAsset(const std::string& name);
void traverseSources(const std::string&, const std::function<void(const std::string&)>&);
std::unordered_set<std::string> importedModules(const Luau::LanguageServer::AutoImports::StringRequireAutoImporterContext&);
void queueIndex(WorkspaceFolder&,std::vector<std::string>);
std::optional<std::string> resolutionError(const Luau::TypeError&,Luau::FileResolver*);
class Platform final : public LSPPlatform {
    std::vector<std::string> natives;
    std::unordered_map<std::string,std::string> nativePaths;
    std::vector<std::string> pendingIndex;
    size_t indexCursor=0;
public:
    Platform(WorkspaceFileResolver* resolver, WorkspaceFolder* folder);
    ~Platform() override;
    void queueIndex(std::vector<std::string> names);
    bool indexStep();
    bool isIndexing() const {return indexCursor<pendingIndex.size();}
    std::optional<std::string> requireError(const Luau::TypeError&);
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
