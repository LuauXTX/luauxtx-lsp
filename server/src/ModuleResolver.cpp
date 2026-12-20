#include "ModuleResolver.hpp"
#include "nlohmann/json.hpp"
#include <algorithm>
#include <fstream>
#include <cctype>
#include <memory>
#include <mutex>

namespace xtx {
static bool reserved(std::string part) {
    part=part.substr(0,part.find('.'));
    std::transform(part.begin(),part.end(),part.begin(),[](unsigned char c){return char(std::tolower(c));});
    return part=="con"||part=="prn"||part=="aux"||part=="nul"||
        (part.size()==4 && (part.substr(0,3)=="com"||part.substr(0,3)=="lpt") && part[3]>='0'&&part[3]<='9');
}
bool validPackageName(const std::string& name) {
    auto separator=name.find(':');
    if(separator!=std::string::npos) {
        auto alias=name.substr(0,separator);
        return name.find(':',separator+1)==std::string::npos&&alias.find('/')==std::string::npos&&
            alias!="git"&&alias!="path"&&alias!="file"&&alias!="http"&&alias!="https"&&alias!="default"&&
            validPackageName(alias)&&validPackageName(name.substr(separator+1));
    }
    if(name.empty()||name.size()>120)return false;
    size_t start=0,count=0;
    do {
        auto end=name.find('/',start);auto part=name.substr(start,end-start);
        if(part.empty()||part.size()>60||reserved(part)||!std::isalnum(static_cast<unsigned char>(part[0])))return false;
        for(char c:part)if(!((c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return false;
        if(++count>2)return false;
        if(end==std::string::npos)break;start=end+1;
    }while(true);
    return true;
}
bool safeMapPath(const std::string& path) {
    if(path.empty()||path.size()>1024)return false;
    size_t start=0;
    do {
        auto end=path.find('/',start);auto part=path.substr(start,end-start);
        if(part.empty()||part=="."||part==".."||reserved(part)||part.back()==' '||part.back()=='.')return false;
        for(unsigned char c:part)if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||std::string("_.+@ ()-").find(c)!=std::string::npos))return false;
        if(end==std::string::npos)break;start=end+1;
    }while(true);
    return true;
}
std::string canonicalPath(const fs::path& path) {
    std::error_code ec;auto result=fs::weakly_canonical(path,ec);
    return (ec?path.lexically_normal():result).generic_u8string();
}
std::optional<fs::path> resolveFile(const fs::path& path) {
    auto luau=path;luau.replace_extension(".luau");auto lua=path;lua.replace_extension(".lua");
    for(const auto& candidate:{path,luau,lua,path/"init.luau",path/"init.lua"}) {
        std::error_code ec;if(fs::is_regular_file(candidate,ec))return fs::u8path(canonicalPath(candidate));
    }
    return std::nullopt;
}
struct CachedMap {fs::file_time_type time;uintmax_t size;std::shared_ptr<const nlohmann::json> data;};
static std::unordered_map<std::string,CachedMap> maps;
static std::mutex mapMutex;
void clearImportMapCache(){std::lock_guard<std::mutex> lock(mapMutex);maps.clear();}
static std::shared_ptr<const nlohmann::json> readMap(const fs::path& path) {
    std::lock_guard<std::mutex> lock(mapMutex);
    std::error_code ec;auto size=fs::file_size(path,ec);
    if(ec||size>2*1024*1024)throw std::runtime_error("Import map is unreadable or exceeds 2 MiB");
    const auto key=canonicalPath(path);const auto time=fs::last_write_time(path);
    auto cached=maps.find(key);if(cached!=maps.end()&&cached->second.time==time&&cached->second.size==size)return cached->second.data;
    std::ifstream input(path,std::ios::binary);std::string text(size,'\0');
    if(!input.read(text.data(),static_cast<std::streamsize>(size)))throw std::runtime_error("Cannot read import map");
    auto json=nlohmann::json::parse(text);
    if(!json.is_object())throw std::runtime_error("Import map must be an object");
    // At most sixteen 2 MiB maps; shared readers remain valid across eviction.
    if(maps.size()>=16)maps.clear();
    auto data=std::make_shared<const nlohmann::json>(std::move(json));maps[key]={time,size,data};return data;
}
static bool inside(const fs::path& path,const fs::path& parent) {
    auto a=path.begin(),b=parent.begin();for(;b!=parent.end();++a,++b)if(a==path.end()||*a!=*b)return false;return true;
}
static fs::path entry(const fs::path& packages,const nlohmann::json& record) {
    if(!record.is_object()||!record.contains("path")||!record["path"].is_string()||!record.contains("entry")||!record["entry"].is_string())throw std::runtime_error("Package record needs path and entry strings");
    auto directory=record["path"].get<std::string>();auto file=record["entry"].get<std::string>();
    if(directory.rfind("./",0)==0)directory.erase(0,2);
    if(!safeMapPath(directory)||!safeMapPath(file)||(fs::u8path(file).extension()!=".lua"&&fs::u8path(file).extension()!=".luau"))throw std::runtime_error("Unsafe package path or entrypoint");
    auto root=fs::canonical(packages);auto folder=fs::canonical(root/fs::u8path(directory));
    if(!inside(folder,root)||!fs::is_directory(folder))throw std::runtime_error("Package directory escapes packages/");
    auto result=fs::canonical(folder/fs::u8path(file));
    if(!inside(result,folder)||!fs::is_regular_file(result))throw std::runtime_error("Entrypoint must be a file inside its package");return result;
}
Resolution resolve(const fs::path& importer,const std::string& specifier,const std::vector<std::string>& natives) {
    try {
        for(const auto* prefix:nativePrefixes) {
            if(specifier.rfind(prefix,0)!=0)continue;
            auto name=specifier.substr(std::char_traits<char>::length(prefix));
            if(std::find(natives.begin(),natives.end(),name)!=natives.end())return {std::nullopt,name,{}};
            return {std::nullopt,{},"Unknown native LuauXTX module: "+specifier};
        }
        auto base=fs::u8path(canonicalPath(importer.parent_path()));
        if(std::find(natives.begin(),natives.end(),specifier)!=natives.end()) {
            if(auto local=resolveFile(base/fs::u8path(specifier)))return {local,{},{}};
            return {std::nullopt,specifier,{}};
        }
        auto requested=fs::u8path(specifier);bool relative=specifier.rfind("./",0)==0||specifier.rfind("../",0)==0;
#ifdef _WIN32
        relative=relative||specifier.rfind(".\\",0)==0||specifier.rfind("..\\",0)==0;
#endif
        if(requested.is_absolute()||relative) {
            if(auto file=resolveFile(requested.is_absolute()?requested:base/requested))return {file,{},{}};
            return {std::nullopt,{},"Cannot resolve file import: "+specifier};
        }
        if(!validPackageName(specifier))return {std::nullopt,{},"Invalid package name: "+specifier};
        for(auto ancestor=base;!ancestor.empty();) {
            auto packages=ancestor/"packages";auto map=packages/".xtpkg-imports.json";
            std::error_code ec;
            if(fs::exists(map,ec)) {
                auto json=readMap(map);auto found=json->find(specifier);
                if(found!=json->end())return {entry(packages,*found),{},{}};
            }
            auto parent=ancestor.parent_path();if(parent==ancestor)break;ancestor=parent;
        }
        return {std::nullopt,{},"Package is not installed: "+specifier+". Run xtpkg install explicitly."};
    }catch(const std::exception& error){return {std::nullopt,{},error.what()};}
}
std::unordered_map<std::string,fs::path> installedPackages(const fs::path& importer) {
    std::unordered_map<std::string,fs::path> result;std::unordered_map<std::string,bool> seen;
    for(auto ancestor=fs::u8path(canonicalPath(importer.parent_path()));!ancestor.empty();) {
        auto packages=ancestor/"packages";auto map=packages/".xtpkg-imports.json";std::error_code ec;
        if(fs::exists(map,ec))try {
            auto json=readMap(map);
            for(auto it=json->begin();it!=json->end();++it)if(!seen[it.key()]) {
                seen[it.key()]=true;if(validPackageName(it.key()))try{result[it.key()]=entry(packages,it.value());}catch(...){}
            }
        }catch(...){break;}
        auto parent=ancestor.parent_path();if(parent==ancestor)break;ancestor=parent;
    }
    return result;
}
std::vector<fs::path> installedRoots(const fs::path& importer) {
    std::vector<fs::path> result;
    for(auto ancestor=importer.parent_path();!ancestor.empty();) {
        auto packages=ancestor/"packages";auto map=packages/".xtpkg-imports.json";std::error_code ec;
        if(fs::exists(map,ec))try {
            auto json=readMap(map);
            for(auto it=json->begin();it!=json->end();++it)if(validPackageName(it.key()))try {
                entry(packages,it.value());auto directory=it.value()["path"].get<std::string>();
                if(directory.rfind("./",0)==0)directory.erase(0,2);
                result.push_back(fs::canonical(packages/fs::u8path(directory)));
            }catch(...){}
        }catch(...){break;}
        auto parent=ancestor.parent_path();if(parent==ancestor)break;ancestor=parent;
    }
    return result;
}
bool isInstalledPath(const fs::path& path,const std::vector<fs::path>& roots) {
    auto canonical=fs::u8path(canonicalPath(path));
    for(const auto& root:roots)if(inside(canonical,root))return true;
    auto name=canonical.generic_u8string();
#ifdef _WIN32
    std::transform(name.begin(),name.end(),name.begin(),[](unsigned char c){return char(std::tolower(c));});
#endif
    return name.find("/packages/")!=std::string::npos;
}
}
