#include "PathAnalysis.hpp"
#include <algorithm>
#include "Luau/PrettyPrinter.h"

namespace xtx {
using namespace Luau;
namespace {
using Paths = std::vector<std::string>;
constexpr size_t maxPaths = 16;
constexpr size_t maxLength = 4096;

// Track bindings by identity, including writes from nested functions. A table
// that escapes through an alias or a function argument is no longer constant.
struct Bindings : AstVisitor {
    Locals values;
    std::unordered_set<AstLocal*> changed, escaped;
    std::unordered_set<AstExpr*> indexed;
    bool visit(AstStatLocal* node) override {
        for (size_t i=0;i<std::min(node->vars.size,node->values.size);++i)
            values[node->vars.data[i]]=node->values.data[i];
        return true;
    }
    bool visit(AstStatLocalFunction* node) override {
        values[node->name]=node->func;
        return true;
    }
    void invalidate(AstExpr* target) {
        for (;;) {
            if (auto* group=target->as<AstExprGroup>()) target=group->expr;
            else if (auto* cast=target->as<AstExprTypeAssertion>()) target=cast->expr;
            else if (auto* field=target->as<AstExprIndexName>()) target=field->expr;
            else if (auto* field=target->as<AstExprIndexExpr>()) target=field->expr;
            else break;
        }
        if (auto* local=target->as<AstExprLocal>()) changed.insert(local->local);
    }
    bool visit(AstStatAssign* node) override {
        for (auto* target:node->vars) invalidate(target);
        return true;
    }
    bool visit(AstStatCompoundAssign* node) override { invalidate(node->var);return true; }
    bool visit(AstStatFunction* node) override { invalidate(node->name);return true; }
    bool visit(AstExprIndexName* n) override { indexed.insert(n->expr);return true; }
    bool visit(AstExprIndexExpr* n) override { indexed.insert(n->expr);return true; }
    bool visit(AstExprLocal* n) override {
        if (!indexed.count(n)) escaped.insert(n->local);
        return true;
    }
    void collect(AstStatBlock* root) {
        root->visit(this);
        for (auto* key:changed) values.erase(key);
        for (auto* key:escaped) {
            auto it=values.find(key);
            if (it==values.end()) continue;
            auto* expr=it->second;
            for (;;) {
                if (auto* group=expr->as<AstExprGroup>()) expr=group->expr;
                else if (auto* cast=expr->as<AstExprTypeAssertion>()) expr=cast->expr;
                else break;
            }
            if (expr->is<AstExprTable>()) values.erase(it);
        }
    }
};

struct StaticPaths {
    const Locals& locals;
    Evaluation& vm;
    const TypeCheckLimits& limits;
    int fuel=512;
    AstExpr* unwrap(AstExpr* e) {
        while (e && --fuel>0) {
            if (auto* local=e->as<AstExprLocal>()) {
                auto it=locals.find(local->local);
                e=it==locals.end()?nullptr:it->second;
            } else if (auto* group=e->as<AstExprGroup>()) e=group->expr;
            else if (auto* cast=e->as<AstExprTypeAssertion>()) e=cast->expr;
            else return e;
        }
        return nullptr;
    }
    Paths keysFor(AstExpr* expr) {
        auto* k=unwrap(expr);
        if (k && k->is<AstExprConstantNumber>()) return {"n"+Luau::toString(k)};
        auto keys=paths(expr);
        if (keys.empty() && vm.options.enabled)
            if (auto key=vm.path(expr,locals,limits)) keys.push_back(*key);
        for (auto& key:keys) key="s"+key;
        return keys;
    }
    Paths lookup(AstExpr* base, const Paths& keys) {
        auto* value=unwrap(base);
        auto* table=value?value->as<AstExprTable>():nullptr;
        if (!table || table->items.size>128) return {};
        Paths result;
        size_t next=1;
        std::unordered_set<std::string> seen;
        for (auto& item:table->items) {
            Paths names=item.key?keysFor(item.key):Paths{"n"+std::to_string(next++)};
            if (names.size()!=1 || !seen.insert(names.front()).second) return {};
            if (!keys.empty() && std::find(keys.begin(),keys.end(),names[0])==keys.end()) continue;
            auto values=paths(item.value);
            if (values.empty() || result.size()+values.size()>maxPaths) return {};
            result.insert(result.end(),values.begin(),values.end());
        }
        return result;
    }
    Paths paths(AstExpr* expr) {
        auto* e=unwrap(expr);
        if (!e) return {};
        if (auto* s=e->as<AstExprConstantString>(); s && s->value.size<=maxLength)
            return {std::string(s->value.data,s->value.size)};
        if (auto* op=e->as<AstExprBinary>(); op && op->op==AstExprBinary::Concat) {
            auto left=paths(op->left),right=paths(op->right);
            if (left.size()*right.size()>maxPaths) return {};
            Paths out;
            for (auto& l:left) for (auto& r:right) {
                if (l.size()+r.size()>maxLength) return {};
                out.push_back(l+r);
            }
            return out;
        }
        if (auto* branch=e->as<AstExprIfElse>()) {
            auto* condition=unwrap(branch->condition);
            if (condition && condition->is<AstExprConstantBool>())
                return paths(condition->as<AstExprConstantBool>()->value?branch->trueExpr:branch->falseExpr);
            auto a=paths(branch->trueExpr),b=paths(branch->falseExpr);
            if (a.empty() || b.empty() || a.size()+b.size()>maxPaths) return {};
            a.insert(a.end(),b.begin(),b.end());
            return a;
        }
        if (auto* name=e->as<AstExprIndexName>()) return lookup(name->expr,{std::string("s")+name->index.value});
        if (auto* index=e->as<AstExprIndexExpr>()) return lookup(index->expr,keysFor(index->index));
        return {};
    }
};
}

void tracePaths(AstStatBlock* root,FileResolver* resolver,const ModuleName& name,
    const TypeCheckLimits& limits,const std::vector<AstExprCall*>& calls,RequireTraceResult& result) {
    if (!resolver) return;
    auto& vm=evaluation(resolver);
    vm.missing.erase(name);
    if (calls.empty()) return;
    vm.begin();
    Bindings bindings;
    bool collected=false;
    ModuleInfo here{name};
    for (auto* call:calls) {
        if (call->args.size!=1) continue;
        auto* arg=call->args.data[0];
        if (arg->is<AstExprConstantString>()) continue;
        if (!collected) { bindings.collect(root);collected=true; }
        auto paths=StaticPaths{bindings.values,vm,limits}.paths(arg);
        if (paths.empty() && vm.options.enabled) {
            if (auto path=vm.path(arg,bindings.values,limits)) paths.push_back(*path);
        }
        // Remove an inherited result if the binding was reassigned. Pure
        // constants already traced by Luau keep their normal module edges.
        auto& info=result.exprs[call];
        if (!info.name.empty() && paths.size()==1) continue;
        if (!info.name.empty()) {
            auto& edges=result.requireList;
            edges.erase(std::remove_if(edges.begin(),edges.end(),[&](auto& e){return e.second==call->location;}),edges.end());
        }
        info={};
        if (paths.empty()) {
            // Keep invalid literal arguments diagnostic. Dynamic *paths*
            // have the ordinary require result when no target can be proven.
            info.dynamic=!(arg->is<AstExprConstantNil>() || arg->is<AstExprConstantNumber>() ||
                arg->is<AstExprConstantBool>() || arg->is<AstExprTable>() || arg->is<AstExprFunction>());
            continue;
        }
        Paths targets;
        bool missing=false;
        for (auto& path:paths) {
            AstExprConstantString literal(arg->location,{path.data(),path.size()},AstExprConstantString::QuoteStyle::QuotedSimple);
            auto resolved=resolver->resolveModule(&here,&literal,limits);
            if (!resolved || resolved->name.empty()) {
                missing=true;
                auto pos=call->location.begin;
                vm.missing[name][(uint64_t(pos.line)<<32)|pos.column]=path;
                continue;
            }
            if (std::find(targets.begin(),targets.end(),resolved->name)==targets.end()) {
                targets.push_back(resolved->name);
                result.requireList.emplace_back(resolved->name,call->location);
            }
        }
        if (missing) continue;
        if (targets.size()==1) info.name=targets.front();
        else info.alternatives=std::move(targets);
        // Inserting a key may reallocate the dense map that owns info.
        ModuleInfo copy=info;
        result.exprs[arg]=std::move(copy);
    }
}
}
