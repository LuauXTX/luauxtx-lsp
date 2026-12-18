import * as vscode from 'vscode';
export function config(uri?: vscode.Uri) { return vscode.workspace.getConfiguration('luauxtx', uri); }
export function analysisSettings(uri?: vscode.Uri) {
    const c=config(uri); const hints=c.get<boolean>('inlayHints.enabled',true);
    return {
        platform:{type:'standard'}, types:{roblox:false}, sourcemap:{enabled:false,autogenerate:false}, plugins:{enabled:false,paths:[]},
        xtxAnalysisMode:c.get<string>('analysis.mode','strict'),
        xtxEvaluation:{
            enabled:vscode.workspace.isTrusted && c.get<boolean>('analysis.evaluation.enabled',false),
            instructionBudget:c.get<number>('analysis.evaluation.instructionBudget',100000),
            timeoutMs:c.get<number>('analysis.evaluation.timeoutMs',50),
            memoryLimitMB:c.get<number>('analysis.evaluation.memoryLimitMB',16),
            passBudgetMs:c.get<number>('analysis.evaluation.passBudgetMs',200),
        },
        diagnostics:{includeDependents:true,workspace:false},
        index:{enabled:true,maxFiles:Math.min(10000,Math.max(1,c.get<number>('analysis.maxFiles',5000)))},
        completion:{enableFragmentAutocomplete:false,imports:{enabled:c.get<boolean>('completion.autoImports',true),suggestRequires:true},addParentheses:true},
        inlayHints:{variableTypes:hints&&c.get<boolean>('inlayHints.variableTypes',true),parameterNames:hints?c.get<string>('inlayHints.parameterNames','literals'):'none',functionReturnTypes:hints&&c.get<boolean>('inlayHints.returnTypes',false)},
    };
}
