import * as vscode from 'vscode';
import * as path from 'node:path';
import * as fs from 'node:fs';
import {config} from './configuration';
import {runtimeTool,packageTool,runArguments,Tool} from './tools';
import {owningProject,packagesFrom,readBounded} from './packages';
import {parseManifest,validName,validSpec} from './manifest';
import {Server} from './client';

function trusted(){if(!vscode.workspace.isTrusted)throw new Error('Trust this workspace before running tools or scripts.');}
async function folder(uri?:vscode.Uri):Promise<string|undefined> {
    const document=uri??vscode.window.activeTextEditor?.document.uri;
    if(document?.scheme==='file')return owningProject(document.fsPath,vscode.workspace.getWorkspaceFolder(document)?.uri.fsPath);
    const roots=vscode.workspace.workspaceFolders??[];if(roots.length===1)return roots[0].uri.fsPath;
    return (await vscode.window.showQuickPick(roots.map(root=>({label:root.name,description:root.uri.fsPath,root})),{placeHolder:'Choose a LuauXTX project'}))?.root.uri.fsPath;
}
async function execute(name:string,tool:Tool|undefined,args:string[],cwd:string) {
    trusted();if(!tool)throw new Error('Tool not found. Select a native LuauXTX runtime and configure luauxtx.xtpkg.path if needed.');
    const scope=vscode.workspace.getWorkspaceFolder(vscode.Uri.file(cwd))??vscode.TaskScope.Workspace;
    const task=new vscode.Task({type:'luauxtx',task:name},scope,name,'LuauXTX',new vscode.ProcessExecution(tool.command,[...tool.args,...args],{cwd}));
    task.presentationOptions={reveal:vscode.TaskRevealKind.Always,panel:vscode.TaskPanelKind.Dedicated,clear:false};
    await vscode.tasks.executeTask(task);
}
export function registerCommands(context:vscode.ExtensionContext,server:Server) {
    const register=(name:string,callback:(uri?:vscode.Uri)=>unknown)=>context.subscriptions.push(vscode.commands.registerCommand(`luauxtx.${name}`,async(uri?:vscode.Uri)=>{
        try{return await callback(uri);}catch(error){void vscode.window.showErrorMessage(`LuauXTX: ${String(error)}`);}
    }));
    register('showOutput',()=>server.output.show());
    register('restartServer',()=>server.restart());
    register('selectRuntime',async()=>{
        trusted();const chosen=await vscode.window.showOpenDialog({canSelectMany:false,canSelectFiles:true,canSelectFolders:false,title:'Select the native LuauXTX executable'});
        if(chosen?.[0])await config().update('runtime.path',chosen[0].fsPath,vscode.ConfigurationTarget.Global);
    });
    register('runFile',async()=>{
        trusted();const document=vscode.window.activeTextEditor?.document;
        if(!document||document.uri.scheme!=='file'||!['luau','lua'].includes(document.languageId))throw new Error('Open a saved Luau source file first.');
        if(!await document.save())return;
        const settings=config(document.uri);
        const args=runArguments(document.uri.fsPath,settings.get<string>('runtime.nativeMode','directives'));
        await execute('Run '+path.basename(document.uri.fsPath),runtimeTool(settings.get<string>('runtime.path','auto')),args,path.dirname(document.uri.fsPath));
    });
    for(const [name,command]of [['init','init'],['install','install'],['update','update']]as const)register(name,async uri=>{
        trusted();const root=await folder(uri);if(!root)return;
        const c=config(vscode.Uri.file(root));await execute(`xtpkg ${command}`,packageTool(c.get<string>('xtpkg.path','auto'),runtimeTool(c.get<string>('runtime.path','auto'))),[command],root);
    });
    register('add',async uri=>{
        trusted();const root=await folder(uri);if(!root)return;
        const specification=await vscode.window.showInputBox({prompt:'Package name, optionally @version/range (or path:...)',ignoreFocusOut:true,validateInput:value=>{
            if(value.startsWith('path:'))return validSpec(value)?undefined:'Invalid path specification';
            const at=value.indexOf('@');const name=at<0?value:value.slice(0,at);const range=at<0?'*':value.slice(at+1);
            return validName(name)&&validSpec(range)?undefined:'Use a valid XTPKG name and supported version range';
        }});
        if(!specification)return;const c=config(vscode.Uri.file(root));
        await execute('xtpkg add',packageTool(c.get<string>('xtpkg.path','auto'),runtimeTool(c.get<string>('runtime.path','auto'))),['add',specification],root);
    });
    register('runScript',async uri=>{
        trusted();const root=await folder(uri);if(!root)return;
        const manifest=parseManifest(readBounded(path.join(root,'xtpkg.toml'),1024*1024));
        const scripts=Object.entries(manifest.sections.scripts??{}).filter((entry):entry is[string,string]=>typeof entry[1]==='string');
        const chosen=await vscode.window.showQuickPick(scripts.map(([label,description])=>({label,description})),{placeHolder:'Run an explicitly selected project script'});
        if(chosen){const c=config(vscode.Uri.file(root));await execute(`xtpkg run ${chosen.label}`,packageTool(c.get<string>('xtpkg.path','auto'),runtimeTool(c.get<string>('runtime.path','auto'))),['run',chosen.label],root);}
    });
    register('packageDocs',async uri=>{
        const root=await folder(uri);if(!root)return;
        const chosen=await vscode.window.showQuickPick(packagesFrom(root).map(pkg=>({label:pkg.name,description:pkg.version,pkg})),{placeHolder:'Open documentation from an installed package'});
        if(!chosen)return;
        const names=['README.md','readme.md','README','xtpkg.toml'];const file=names.map(name=>path.join(chosen.pkg.root,name)).find(filename=>fs.existsSync(filename));
        if(file)await vscode.window.showTextDocument(vscode.Uri.file(file),{preview:true});
    });
}
