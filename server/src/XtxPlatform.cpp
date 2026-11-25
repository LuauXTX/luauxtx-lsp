#include "XtxPlatform.hpp"
#include "LSP/Workspace.hpp"
#include "Platform/StringRequireAutoImporter.hpp"
#include "Luau/AstQuery.h"
#include <fstream>
#include <unordered_set>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#elif defined(__APPLE__)
#include <mach-o/dyld.h>
#else
#include <unistd.h>
#endif

namespace xtx {
fs::path definitionsDirectory() {
    static fs::path location=[] {
        fs::path executable;
#ifdef _WIN32
        std::wstring buffer(32768,L'\0');auto size=GetModuleFileNameW(nullptr,buffer.data(),static_cast<DWORD>(buffer.size()));buffer.resize(size);executable=buffer;
#elif defined(__APPLE__)
        char buffer[8192];uint32_t size=sizeof(buffer);if(_NSGetExecutablePath(buffer,&size)==0)executable=buffer;
#else
        char buffer[8192];auto size=readlink("/proc/self/exe",buffer,sizeof(buffer));if(size>0)executable=std::string(buffer,size);
#endif
        auto adjacent=executable.parent_path()/"definitions";
        if(fs::exists(adjacent/"luauxtx.d.luau"))return adjacent;
        return fs::path(XTX_DEFINITIONS_DIR);
    }();return location;
}
std::string readAsset(const std::string& name) {
    std::ifstream input(definitionsDirectory()/fs::u8path(name),std::ios::binary);
    if(!input)throw std::runtime_error("Missing bundled LuauXTX definitions: "+name);
    return std::string(std::istreambuf_iterator<char>(input),{});
}
Platform::Platform(WorkspaceFileResolver* resolver,WorkspaceFolder* folder):LSPPlatform(resolver,folder) {
    std::error_code ec;auto root=definitionsDirectory()/"modules";
    for(fs::recursive_directory_iterator i(root,fs::directory_options::skip_permission_denied,ec),end;i!=end;i.increment(ec)) {
        if(ec)break;
        if(i->is_regular_file()&&i->path().extension()==".luau") {
            auto relative=fs::relative(i->path(),root);relative.replace_extension();natives.push_back(relative.generic_u8string());
        }
    }
    std::sort(natives.begin(),natives.end());
}
void Platform::setupWithConfiguration(const ClientConfiguration& config) {
    auto mode=config.xtxAnalysisMode=="nonstrict"?Luau::Mode::Nonstrict:config.xtxAnalysisMode=="nocheck"?Luau::Mode::NoCheck:Luau::Mode::Strict;
    if(fileResolver->defaultConfig.mode!=mode) {
        fileResolver->defaultConfig.mode=mode;fileResolver->clearConfigCache();
        for(const auto& [name,_]:workspaceFolder->frontend.sourceNodes)workspaceFolder->frontend.markDirty(name);
    }
}
std::optional<Luau::ModuleInfo> Platform::resolveStringRequire(const Luau::ModuleInfo* context,
    const std::string& specifier,const Luau::TypeCheckLimits&) {
    if(!context)return std::nullopt;
    auto path=fileResolver->getUri(context->name);
    auto result=resolve(fs::u8path(path.fsPath()),specifier,natives);
    if(!result.native.empty())result.path=definitionsDirectory()/"modules"/fs::u8path(result.native+".luau");
    if(result.path)return Luau::ModuleInfo{canonicalPath(*result.path)};
    return std::nullopt;
}
void Platform::onDidChangeWatchedFiles(const lsp::FileEvent& change) {
    auto name=change.uri.filename();
    if(name==".xtpkg-imports.json"||name=="xtpkg.toml"||name=="xtpkg.lock") {
        // Import-map swaps can change every require edge in this owning workspace.
        for(const auto& [module,_]:workspaceFolder->frontend.sourceNodes)workspaceFolder->frontend.markDirty(module);
    }
}
void Platform::handleCompletion(const TextDocument& document,const Luau::SourceModule& source,
    Luau::Position position,std::vector<lsp::CompletionItem>& items) {
    auto ancestry=Luau::findAstAncestryOfPosition(source,position);
    Luau::AstExprConstantString* literal=nullptr;Luau::AstExprCall* call=nullptr;
    for(auto* node:ancestry){if(auto* s=node->as<Luau::AstExprConstantString>())literal=s;if(auto* c=node->as<Luau::AstExprCall>())call=c;}
    if(!literal||!call||call->args.size==0||call->args.data[0]!=literal)return;
    auto* function=call->func->as<Luau::AstExprGlobal>();if(!function||function->name!="require")return;
    std::string prefix(literal->value.data,literal->value.size);
    auto begin=literal->location.begin;begin.column+=1;auto end=literal->location.end;if(end.column>0)end.column-=1;
    std::vector<std::string> names;
    for(const auto& [name,_]:installedPackages(fs::u8path(source.name)))names.push_back(name);
    for(const auto& name:natives)names.push_back("@luauxtx/"+name);
    std::unordered_set<std::string> existing;for(const auto& item:items)existing.insert(item.label);
    for(const auto& name:names)if(name.rfind(prefix,0)==0&&!existing.count(name)) {
        lsp::CompletionItem item;item.label=name;item.kind=lsp::CompletionItemKind::Module;
        item.detail="Installed LuauXTX module";item.textEdit=lsp::TextEdit{{document.convertPosition(begin),document.convertPosition(end)},name};items.push_back(item);
    }
}
Luau::LanguageServer::AutoImports::ModuleVisitor Platform::getAutoImportsModuleVisitor(const Luau::ModuleName& from) {
    return [this,from](const auto& visit){
        std::unordered_set<std::string> seen;
        for(const auto& [name,_]:workspaceFolder->frontend.sourceNodes)if(seen.insert(name).second)visit(name);
        for(const auto& [_,path]:installedPackages(fs::u8path(from))){auto name=canonicalPath(path);if(seen.insert(name).second)visit(name);}
    };
}
std::optional<Luau::LanguageServer::AutoImports::RequirePathComputer> Platform::getAutoImportsRequirePathComputer(
    const Luau::ModuleName&,ImportRequireStyle style) {
    return [this,style](const Luau::ModuleName& from,const Luau::ModuleName& target)->std::optional<std::pair<std::string,const char*>>{
        for(const auto& [name,path]:installedPackages(fs::u8path(from)))if(canonicalPath(path)==canonicalPath(fs::u8path(target)))return std::pair<std::string,const char*>{name,"01"};
        auto aliases=fileResolver->getConfig(from,workspaceFolder->limits).aliases;
        return Luau::LanguageServer::AutoImports::computeRequirePath(fileResolver->getUri(from),fileResolver->getUri(target),aliases,style);
    };
}
}
