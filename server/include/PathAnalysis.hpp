#pragma once

#include "Luau/Ast.h"
#include "Luau/RequireTracer.h"
#include <chrono>
#include <unordered_map>
#include <unordered_set>

namespace xtx {
using Locals = std::unordered_map<Luau::AstLocal*,Luau::AstExpr*>;
using Clock = std::chrono::steady_clock;
struct EvaluationOptions {
    bool enabled = false;
    int instructionBudget = 100000;
    int timeoutMs = 50;
    int memoryLimitMB = 16;
    int passBudgetMs = 200;
};
struct Evaluation {
    EvaluationOptions options;
    std::unordered_map<std::string,std::optional<std::string>> cache;
    std::unordered_map<std::string,std::unordered_map<uint64_t,std::string>> missing;
    size_t bytes = 0;
    Clock::time_point deadline;
    unsigned generation = 0;
    unsigned pass = 0;
    void begin();
    std::optional<std::string> path(Luau::AstExpr*,const Locals&,const Luau::TypeCheckLimits&);
};
Evaluation& evaluation(Luau::FileResolver*);
void forgetEvaluation(Luau::FileResolver*);
void cancelEvaluation();
void beginAnalysisPass();
void tracePaths(Luau::AstStatBlock*, Luau::FileResolver*, const Luau::ModuleName&,
    const Luau::TypeCheckLimits&, const std::vector<Luau::AstExprCall*>&, Luau::RequireTraceResult&);
}
