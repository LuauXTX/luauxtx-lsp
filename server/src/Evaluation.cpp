#include "PathAnalysis.hpp"
#include "Luau/PrettyPrinter.h"
#include "Luau/Compiler.h"
#include "lua.h"
#include "lualib.h"
#include <atomic>
#include <algorithm>
#include <cstdlib>
#include <memory>

namespace xtx {
using namespace Luau;
namespace {
std::atomic<unsigned> generation{0};
thread_local unsigned analysisPass=1;
// The semantic thread owns the resolver and its analysis cache.
thread_local std::unordered_map<FileResolver*,Evaluation> caches;
}
Evaluation& evaluation(FileResolver* resolver) { return caches[resolver]; }
void forgetEvaluation(FileResolver* resolver) { caches.erase(resolver); }
void cancelEvaluation() { ++generation; }
void beginAnalysisPass() { ++analysisPass; }
void Evaluation::begin() {
    if (pass==analysisPass) return;
    pass=analysisPass;
    generation=xtx::generation.load();
    deadline=Clock::now()+std::chrono::milliseconds(options.passBudgetMs);
}
}

namespace xtx {
namespace {
// Only closed slices of the AST may run. Captures are reproduced in
// dependency order. Reject shadow collisions, writes to captures, varargs
// and dependencies that can read host state, even on untaken branches.
struct Slice : AstVisitor {
    const Locals& locals;
    AstExpr* boundary=nullptr;
    std::unordered_map<std::string,AstLocal*> emitted;
    std::string source;
    bool valid=true;
    unsigned nodes=0;
    explicit Slice(const Locals& l):locals(l) {}
    bool visit(AstNode* node) override {
        if (++nodes>512 || node->is<AstExprError>() || node->is<AstStatError>() ||
            node->is<AstExprVarargs>()) valid=false;
        return valid;
    }
    bool visit(AstExprGlobal* node) override {
        if (node->name!="string" && node->name!="tostring") valid=false;
        return false;
    }
    bool visit(AstExprLocal* ref) override {
        auto* local=ref->local;
        if (boundary->location.contains(local->location.begin)) return false;
        auto it=locals.find(local);
        if (it==locals.end()) {valid=false;return false;}
        auto [seen,fresh]=emitted.emplace(local->name.value,local);
        if (!fresh) {
            if (seen->second!=local) valid=false;
            return false;
        }
        if (emitted.size()>12 || it->second->is<AstExprTable>()) {valid=false;return false;}
        auto* previous=boundary;
        boundary=it->second;
        append(boundary,local->name.value);
        boundary=previous;
        return false;
    }
    void append(AstExpr* e,const std::string& name) {
        if (!valid || e->location.end.line-e->location.begin.line>128) {valid=false;return;}
        boundary=e;
        e->visit(this);
        if (!valid) return;
        if (name.empty()) source+="return ";
        else source+="local "+name+"\n"+name+" = ";
        source+=Luau::toString(e)+"\n";
        if (source.size()>16384) valid=false;
    }
};

struct Budget {
    size_t used,limit;
    int remaining;
    Clock::time_point until;
    unsigned epoch;
    const TypeCheckLimits& limits;
    bool stopped() const {
        return generation.load()!=epoch || Clock::now()>=until ||
            (limits.cancellationToken && limits.cancellationToken->requested());
    }
    static void* allocate(void* context,void* ptr,size_t old,size_t size) {
        auto& b=*static_cast<Budget*>(context);
        if (!ptr) old=0;
        if (!size) { b.used-=old;std::free(ptr);return nullptr; }
        if (size>b.limit-b.used+old) return nullptr;
        void* result=std::realloc(ptr,size);
        if (result) b.used=b.used-old+size;
        return result;
    }
    static void charge(lua_State* L,int steps=1) {
        auto& b=*static_cast<Budget*>(lua_callbacks(L)->userdata);
        b.remaining-=steps;
        if (b.remaining<0 || b.stopped()) luaL_error(L,"evaluation cancelled or over budget");
    }
};

// No standard libraries, loaders, debug objects or environment bindings.
// These byte-oriented primitives have bounded output and charge for input.
enum class Op { Lower, Upper, Reverse, Sub, Length, ToString };
template<Op op> int primitive(lua_State* L) {
    size_t size=0;
    if (op==Op::ToString && lua_type(L,1)==LUA_TBOOLEAN) {
        lua_pushstring(L,lua_toboolean(L,1)?"true":"false");return 1;
    }
    const char* s=luaL_checklstring(L,1,&size);
    if (size>4096) luaL_error(L,"string limit");
    Budget::charge(L,1+int(size));
    int n=int(size);
    if constexpr (op==Op::Length) lua_pushinteger(L,n);
    else if constexpr (op==Op::Sub) {
        int i=luaL_checkinteger(L,2),j=luaL_optinteger(L,3,-1);
        i=std::max(1,i<0?n+1+i:i);
        j=std::min(n,j<0?n+1+j:j);
        if (j<i) lua_pushliteral(L,"");
        else lua_pushlstring(L,s+i-1,size_t(j-i+1));
    } else {
        char out[4096];
        for (int i=0;i<n;++i) {
            char c=s[op==Op::Reverse?n-i-1:i];
            if (op==Op::Lower && c>='A' && c<='Z') c=char(c+32);
            if (op==Op::Upper && c>='a' && c<='z') c=char(c-32);
            out[i]=c;
        }
        lua_pushlstring(L,out,size);
    }
    return 1;
}

std::optional<std::string> run(Budget& b,const std::string& code) {
    CompileOptions opts;
    opts.optimizationLevel=0;
    opts.debugLevel=0;
    auto bytecode=Luau::compile(code,opts);
    if (b.stopped() || bytecode.size()>65536 || bytecode.empty() || bytecode.front()==0) return {};
    std::unique_ptr<lua_State,decltype(&lua_close)> vm(lua_newstate(Budget::allocate,&b),lua_close);
    auto L=vm.get();
    if (!L) return {};
    lua_callbacks(L)->userdata=&b;
    lua_newtable(L);
    for (auto [name,fn]:std::initializer_list<std::pair<const char*,lua_CFunction>>{
        {"upper",primitive<Op::Upper>},{"lower",primitive<Op::Lower>},{"sub",primitive<Op::Sub>},
        {"len",primitive<Op::Length>},{"reverse",primitive<Op::Reverse>}}) {
        lua_pushcfunction(L,fn,name);lua_setfield(L,-2,name);
    }
    lua_setreadonly(L,-1,true);
    lua_setglobal(L,"string");
    lua_pushliteral(L,"");lua_newtable(L);lua_getglobal(L,"string");lua_setfield(L,-2,"__index");
    lua_setreadonly(L,-1,true);lua_setmetatable(L,-2);lua_pop(L,1);
    lua_pushcfunction(L,primitive<Op::ToString>,"tostring");lua_setglobal(L,"tostring");
    lua_setreadonly(L,LUA_GLOBALSINDEX,true);
    if (luau_load(L,"=path",bytecode.data(),bytecode.size(),0)!=0) return {};
    lua_callbacks(L)->debugstep=[](lua_State* L,lua_Debug*){ Budget::charge(L); };
    lua_callbacks(L)->interrupt=[](lua_State* L,int gc){ if (gc<0) Budget::charge(L,0); };
    lua_singlestep(L,1);
    if (lua_pcall(L,0,1,0)!=0 || lua_type(L,-1)!=LUA_TSTRING || b.stopped()) return {};
    size_t size=0;
    const char* value=lua_tolstring(L,-1,&size);
    if (size>4096 || !size) return {};
    std::string result(value,size);
    // Never probe absolute paths, network shares or device names from evaluation.
    if (result.find_first_of(":\0",0,2)!=std::string::npos || result[0]=='/' || result[0]=='\\') return {};
    return result;
}
}

std::optional<std::string> Evaluation::path(AstExpr* expr,const Locals& locals,const TypeCheckLimits& limits) {
    Budget budget{0,size_t(options.memoryLimitMB)*1024*1024,options.instructionBudget,
        std::min(deadline,Clock::now()+std::chrono::milliseconds(options.timeoutMs)),generation,limits};
    if (!options.enabled || budget.stopped()) return {};
    try {
        Slice slice(locals);
        slice.append(expr,"");
        if (!slice.valid || budget.stopped()) return {};
        auto found=cache.find(slice.source);
        if (found!=cache.end()) return found->second;
        auto result=run(budget,slice.source);
        if (budget.stopped()) return {};
        if (cache.size()>=256 || bytes>=1024*1024) {cache.clear();bytes=0;}
        bytes+=slice.source.size()+(result?result->size():0);
        cache.emplace(std::move(slice.source),result);
        return result;
    } catch (const std::exception&) { return {}; }
}
}
