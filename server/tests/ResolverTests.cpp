#include "ModuleResolver.hpp"
#include <iostream>
#include <fstream>
#include <chrono>
#include <stdexcept>
using namespace xtx;
static void check(bool value,const char* message){if(!value)throw std::runtime_error(message);}
static void write(const fs::path& path,const std::string& text){fs::create_directories(path.parent_path());std::ofstream(path)<<text;}
int main(){
    auto root=fs::temp_directory_path()/("luauxtx-resolver-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    try {
        write(root/"src/main.luau","");write(root/"src/system/fs.luau","return {}");
        write(root/"packages/scope/pkg/src/init.luau","return {}");
        write(root/"packages/.xtpkg-imports.json",R"({"scope/pkg":{"path":"./scope/pkg","entry":"src/init.luau"}})");
        auto file=root/"src/main.luau";std::vector<std::string> natives{"system/fs"};
        check(resolve(file,"@luauxtx/system/fs",natives).native=="system/fs","Explicit native precedence");
        check(resolve(file,"system/fs",natives).path==resolveFile(root/"src/system/fs"),"Legacy local override");
        check(resolve(file,"scope/pkg",natives).path==resolveFile(root/"packages/scope/pkg/src/init.luau"),"Scoped package entry");
        check(!resolve(file,"missing",natives).error.empty(),"Missing package diagnostic");
        write(root/"src/packages/.xtpkg-imports.json",R"({"scope/pkg":{"path":"../escape","entry":"init.luau"}})");
        check(!resolve(file,"scope/pkg",natives).error.empty(),"Invalid nearest map must block ancestor fallback");
        check(!validPackageName("CON")&&!validPackageName("a/../b")&&!validPackageName("Upper"),"Package name validation");
        check(!safeMapPath("../escape")&&!safeMapPath("C:/escape")&&!safeMapPath("foo\\bar")&&!safeMapPath("con.luau"),"Map path validation");
        fs::remove_all(root);std::cout<<"Resolver tests passed\n";
    }catch(const std::exception& error){fs::remove_all(root);std::cerr<<error.what()<<'\n';return 1;}
}
