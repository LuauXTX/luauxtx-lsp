#include "XtxPlatform.hpp"
#include "LSP/Workspace.hpp"
#include "Platform/StringRequireAutoImporter.hpp"
#include "Luau/AstQuery.h"
#include <fstream>
#include <unordered_set>
#include <chrono>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#elif defined(__APPLE__)
#include <mach-o/dyld.h>
#else
#include <unistd.h>
#endif

namespace xtx {
std::optional<std::string> resolutionError(const Luau::TypeError& error,Luau::FileResolver* resolver) {
    auto* files=dynamic_cast<WorkspaceFileResolver*>(resolver);
    auto* platform=files?dynamic_cast<Platform*>(files->platform):nullptr;
    return platform?platform->requireError(error):std::nullopt;
}
std::optional<std::string> Platform::requireError(const Luau::TypeError& error) {
    if(!Luau::get_if<Luau::UnknownRequire>(&error.data))return std::nullopt;
    auto* source=workspaceFolder->frontend.getSourceModule(error.moduleName);if(!source)return std::nullopt;
    auto ancestry=Luau::findAstAncestryOfPosition(*source,error.location.begin);
    for(auto* node:ancestry)if(auto* call=node->as<Luau::AstExprCall>()) {
        auto* function=call->func->as<Luau::AstExprGlobal>();
        if(!function||function->name!="require"||call->args.size!=1)continue;
        auto* literal=call->args.data[0]->as<Luau::AstExprConstantString>();if(!literal)continue;
        const std::string name(literal->value.data,literal->value.size);
        auto result=resolve(fs::u8path(error.moduleName),name,natives);
        return "Cannot resolve require '"+name+"': "+(result.error.empty()?"Entrypoint is unreadable or exceeds the 2 MiB source limit":result.error);
    }
    return std::nullopt;
}
void queueIndex(WorkspaceFolder& folder,std::vector<std::string> names) {
    if(auto* platform=dynamic_cast<Platform*>(folder.platform.get()))platform->queueIndex(std::move(names));
}
void Platform::queueIndex(std::vector<std::string> names) {
    pendingIndex=std::move(names);indexCursor=0;
    if(pendingIndex.empty())workspaceFolder->client->sendWorkDoneProgressEnd("luau/indexFiles","No source files to index");
}
bool Platform::indexStep() {
    if(!isIndexing())return false;
    // This runs exclusively on the semantic message thread while its request
    // queue is empty. No concurrent access to Luau's frontend is introduced.
    std::vector<std::string> batch;
    const auto deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(20);
    for(size_t count=0;isIndexing()&&count<16;++count) {
        batch={pendingIndex[indexCursor++]};workspaceFolder->frontend.parseModules(batch);
        if(std::chrono::steady_clock::now()>=deadline)break;
    }
    if(!isIndexing()) {
        auto& stats=workspaceFolder->frontend.stats;
        workspaceFolder->client->sendLogMessage(lsp::MessageType::Info,"Indexed "+std::to_string(stats.files)+" files ("+std::to_string(stats.lines)+
            " lines)\n Time read: "+std::to_string(stats.timeRead)+"\n Time parse: "+std::to_string(stats.timeParse));
        workspaceFolder->client->sendWorkDoneProgressEnd("luau/indexFiles","Indexed "+std::to_string(pendingIndex.size())+" files");
        pendingIndex.clear();indexCursor=0;
    }
    return true;
}
void traverseSources(const std::string& directory, const std::function<void(const std::string&)>& visit) {
    const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
    std::error_code ec;size_t count=0,bytes=0;
    for(fs::recursive_directory_iterator i(fs::u8path(directory),fs::directory_options::skip_permission_denied,ec),end;i!=end;i.increment(ec)) {
        if(ec||++count>50000||bytes>64*1024*1024||std::chrono::steady_clock::now()>deadline)break;
        auto name=i->path().filename().u8string();
        if(i->is_symlink(ec)){i.disable_recursion_pending();continue;}
        if(i->is_directory(ec)) {
            if(name==".git"||name=="node_modules"||name=="build"||name=="local"||name.rfind(".xtpkg-",0)==0)i.disable_recursion_pending();
            continue;
        }
        auto extension=i->path().extension();
        if(extension!=".lua"&&extension!=".luau")continue;
        auto size=i->file_size(ec);if(ec||size>2*1024*1024)continue;
        bytes+=static_cast<size_t>(size);visit(i->path().generic_u8string());
    }
}
std::unordered_set<std::string> importedModules(const Luau::LanguageServer::AutoImports::StringRequireAutoImporterContext& ctx) {
    std::unordered_set<std::string> result;
    for(const auto& group:ctx.importsVisitor->requiresMap)for(const auto& [_,statement]:group) {
        for(auto* value:statement->values)if(auto* call=value->as<Luau::AstExprCall>()) {
            if(call->args.size!=1)continue;
            auto* literal=call->args.data[0]->as<Luau::AstExprConstantString>();if(!literal)continue;
            const Luau::ModuleInfo context{ctx.from};
            const auto info=ctx.workspaceFolder->platform->resolveStringRequire(&context,
                std::string(literal->value.data,literal->value.size),ctx.workspaceFolder->limits);
            if(info)result.insert(info->name);
        }
    }
    return result;
}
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
            nativePaths[canonicalPath(i->path())]=nativePrefixes[0]+relative.generic_u8string();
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
        clearImportMapCache();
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
    if(position.line==begin.line&&position.column>=begin.column)prefix.resize(std::min<size_t>(prefix.size(),position.column-begin.column));
#ifdef _WIN32
    std::replace(prefix.begin(),prefix.end(),'\\','/');
#endif
    std::vector<std::string> names;
    if(prefix.rfind("./",0)==0||prefix.rfind("../",0)==0||fs::u8path(prefix).is_absolute()) {
        const auto slash=prefix.find_last_of('/');auto typedDirectory=prefix.substr(0,slash+1);
        auto directory=fs::u8path(source.name).parent_path()/fs::u8path(typedDirectory);std::error_code ec;size_t count=0;
        for(fs::directory_iterator i(directory,fs::directory_options::skip_permission_denied,ec),end;i!=end&&count++<2000;i.increment(ec)) {
            if(ec)break;
            auto name=i->path().filename().u8string();
            if(i->is_directory(ec))names.push_back(typedDirectory+name+"/");
            else if(i->path().extension()==".lua"||i->path().extension()==".luau")names.push_back(typedDirectory+i->path().stem().u8string());
        }
    }
    for(const auto& [name,_]:installedPackages(fs::u8path(source.name)))names.push_back(name);
    for(const auto& name:natives)
        for(const auto* spelling:nativePrefixes)names.push_back(spelling+name);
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
        for(const auto& name:pendingIndex)if(seen.insert(name).second)visit(name);
        for(const auto& [name,_]:nativePaths)if(seen.insert(name).second)visit(name);
        for(const auto& [_,path]:installedPackages(fs::u8path(from))){auto name=canonicalPath(path);if(seen.insert(name).second)visit(name);}
    };
}
std::optional<Luau::LanguageServer::AutoImports::RequirePathComputer> Platform::getAutoImportsRequirePathComputer(
    const Luau::ModuleName& importing,ImportRequireStyle style) {
    std::unordered_map<std::string,std::string> packages;
    for(const auto& [name,path]:installedPackages(fs::u8path(importing)))packages[canonicalPath(path)]=name;
    std::vector<std::string> packageFolders;for(const auto& root:installedRoots(fs::u8path(importing)))packageFolders.push_back(root.generic_u8string()+"/");
    return [this,style,packages=std::move(packages),packageFolders=std::move(packageFolders)](const Luau::ModuleName& from,const Luau::ModuleName& target)->std::optional<std::pair<std::string,const char*>>{
        if(auto native=nativePaths.find(target);native!=nativePaths.end())return std::pair<std::string,const char*>{native->second,"01"};
        if(auto package=packages.find(target);package!=packages.end())return std::pair<std::string,const char*>{package->second,"01"};
        // Dependencies expose their declared entrypoint. Do not suggest internals,
        // wrappers or obsolete entrypoints as relative imports after an update.
        if(target.find("/packages/")!=std::string::npos)return std::nullopt;
        for(const auto& folder:packageFolders)if(target.rfind(folder,0)==0)return std::nullopt;
        auto aliases=fileResolver->getConfig(from,workspaceFolder->limits).aliases;
        return Luau::LanguageServer::AutoImports::computeRequirePath(fileResolver->getUri(from),fileResolver->getUri(target),aliases,style);
    };
}
}
