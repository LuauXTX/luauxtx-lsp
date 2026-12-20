import * as vscode from 'vscode';
import * as path from 'node:path';
import {buildChoices,buildKeys,manifestDocs,parseManifest,validateManifest} from './manifest';
import {cachedPackageNames,packagesFrom,readBounded} from './packages';
import {parseLock} from './lockfile';

export function registerManifest(context:vscode.ExtensionContext) {
    const selector=[{language:'xtpkg',scheme:'file'},{language:'toml',pattern:'**/xtpkg.toml',scheme:'file'}];
    const diagnostics=vscode.languages.createDiagnosticCollection('xtpkg');const timers=new Map<string,NodeJS.Timeout>();
    const update=(document:vscode.TextDocument)=>{
        if(path.basename(document.uri.fsPath)!=='xtpkg.toml')return;
        const old=timers.get(document.uri.toString());if(old)clearTimeout(old);const version=document.version;
        timers.set(document.uri.toString(),setTimeout(()=>{
            timers.delete(document.uri.toString());if(document.isClosed||document.version!==version)return;
            const parsed=parseManifest(document.getText());const issues=validateManifest(parsed);
            const installed=new Set(packagesFrom(path.dirname(document.uri.fsPath)).map(p=>p.name));
            const result=issues.map(issue=>new vscode.Diagnostic(new vscode.Range(issue.line,issue.start,issue.line,issue.end),issue.message,vscode.DiagnosticSeverity.Error));
            try {
                const lock=parseLock(readBounded(path.join(path.dirname(document.uri.fsPath),'xtpkg.lock'),4*1024*1024));
                const dependencies=parsed.sections.dependencies??{};
                if(Object.keys(dependencies).length!==Object.keys(lock.roots).length||Object.entries(dependencies).some(([name,spec])=>lock.roots[name]!==spec)) {
                    const diagnostic=new vscode.Diagnostic(new vscode.Range(0,0,0,1),'xtpkg.lock does not match the manifest. Run LuauXTX: Install Dependencies explicitly.',vscode.DiagnosticSeverity.Warning);diagnostic.code='xtpkg-lock-stale';result.push(diagnostic);
                }
            }catch{/* Missing/unsupported locks remain the package manager's responsibility. */}
            for(const declaration of parsed.declarations)if(declaration.section==='dependencies'&&!installed.has(declaration.key)) {
                const diagnostic=new vscode.Diagnostic(new vscode.Range(declaration.line,declaration.start,declaration.line,declaration.end),`Package ${declaration.key} is not installed. Run LuauXTX: Install Dependencies explicitly.`,vscode.DiagnosticSeverity.Warning);diagnostic.code='xtpkg-missing-package';result.push(diagnostic);
            }
            diagnostics.set(document.uri,result);
        },150));
    };
    const watcher=vscode.workspace.createFileSystemWatcher('**/{xtpkg.lock,.xtpkg-imports.json}');
    const refresh=()=>{for(const document of vscode.workspace.textDocuments)update(document);};
    context.subscriptions.push(diagnostics,watcher,watcher.onDidCreate(refresh),watcher.onDidChange(refresh),watcher.onDidDelete(refresh),
        vscode.workspace.onDidOpenTextDocument(update),vscode.workspace.onDidChangeTextDocument(event=>update(event.document)),
        vscode.workspace.onDidCloseTextDocument(document=>{diagnostics.delete(document.uri);const timer=timers.get(document.uri.toString());if(timer)clearTimeout(timer);timers.delete(document.uri.toString());}),
        {dispose:()=>{for(const timer of timers.values())clearTimeout(timer);timers.clear();}},
        vscode.languages.registerCompletionItemProvider(selector,{
            provideCompletionItems(document,position) {
                const prefix=document.getText(new vscode.Range(0,0,position.line,position.character));
                const headers=[...prefix.matchAll(/^\s*\[([\w_.-]+)\]\s*$/gm)];const section=headers.at(-1)?.[1];const line=document.lineAt(position.line).text;
                const assignment=line.slice(0,position.character).match(/^\s*(\w+)\s*=\s*["'][^"']*$/);
                if(section && Object.hasOwn(buildKeys,section) && assignment && buildKeys[section].includes(assignment[1]) && Object.hasOwn(buildChoices,assignment[1]))
                    return buildChoices[assignment[1]].map(value=>new vscode.CompletionItem(value,vscode.CompletionItemKind.EnumMember));
                if(section==='dependencies' && !line.trimStart().startsWith('['))return cachedPackageNames(path.dirname(document.uri.fsPath)).map(name=>{
                    const item=new vscode.CompletionItem(name,vscode.CompletionItemKind.Module);item.insertText=`"${name}" = "*"`;item.detail='Installed package or local registry metadata';return item;
                });
                const names=line.trimStart().startsWith('[')||!section?['package','registries','dependencies','scripts','bin',...Object.keys(buildKeys)]:section==='package'?['name','version','entry','description','license','repository']:Object.hasOwn(buildKeys,section)?buildKeys[section]:[];
                return names.map(name=>{
                    const item=new vscode.CompletionItem(name,vscode.CompletionItemKind.Property);
                    item.documentation=manifestDocs[name];
                    if(line.trimStart().startsWith('['))item.insertText=name;
                    else if(!section)item.insertText=`[${name}]`;
                    else if(Object.hasOwn(buildChoices,name))item.insertText=new vscode.SnippetString(name+' = "').appendChoice(buildChoices[name]).appendText('"');
                    else if(['strip','compress','installed_runtime'].includes(name))item.insertText=new vscode.SnippetString(name+' = ').appendChoice(['false','true']);
                    else if(['include','exclude'].includes(name))item.insertText=new vscode.SnippetString(name+' = [$0]');
                    else item.insertText=new vscode.SnippetString(name+' = "$0"');
                    return item;
                });
            },
        },'[','"'),
        vscode.languages.registerHoverProvider(selector,{
            provideHover(document,position) {
                const parsed=parseManifest(document.getText());const declaration=parsed.declarations.find(d=>d.line===position.line&&position.character>=d.start&&position.character<=d.end);
                if(!declaration)return undefined;
                const installed=packagesFrom(path.dirname(document.uri.fsPath)).find(p=>p.name===declaration.key);
                let locked;try{const lock=parseLock(readBounded(path.join(path.dirname(document.uri.fsPath),'xtpkg.lock'),4*1024*1024));locked=lock.packages[lock.references?.[declaration.key]??declaration.key];}catch{/* Optional metadata. */}
                const description=declaration.section==='dependencies'?`${installed?'Installed':'Declared'} dependency **${declaration.key}**${installed?.version?` (${installed.version})`:''}.\n\nSpecification: \`${declaration.value}\`${locked?`\n\nLocked: ${locked.version}, revision \`${locked.revision}\``:''}`:manifestDocs[declaration.key];
                return description?new vscode.Hover(description):undefined;
            },
        }),
        vscode.languages.registerDefinitionProvider(selector,{
            provideDefinition(document,position) {
                const parsed=parseManifest(document.getText());const declaration=parsed.declarations.find(d=>d.line===position.line);
                if(declaration?.section==='build'&&declaration.key==='entrypoint'&&typeof declaration.value==='string')
                    return new vscode.Location(vscode.Uri.file(path.resolve(path.dirname(document.uri.fsPath),declaration.value)),new vscode.Position(0,0));
                if(declaration?.section!=='dependencies')return undefined;
                const installed=declaration&&packagesFrom(path.dirname(document.uri.fsPath)).find(p=>p.name===declaration.key);
                return installed?new vscode.Location(vscode.Uri.file(installed.entry),new vscode.Position(0,0)):undefined;
            },
        }),
        vscode.languages.registerCodeActionsProvider(selector,{
            provideCodeActions(document,_range,actionContext) {
                if(!actionContext.diagnostics.some(d=>d.code==='xtpkg-missing-package'||d.code==='xtpkg-lock-stale'))return [];
                const action=new vscode.CodeAction('Install project dependencies',vscode.CodeActionKind.QuickFix);action.command={command:'luauxtx.install',title:action.title,arguments:[document.uri]};return [action];
            },
        },{providedCodeActionKinds:[vscode.CodeActionKind.QuickFix]}),
    );
    refresh();
}
