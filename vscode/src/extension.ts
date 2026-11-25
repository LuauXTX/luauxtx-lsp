import * as vscode from 'vscode';
import * as path from 'node:path';
import * as fs from 'node:fs';
import {Server} from './client';
import {registerCommands} from './commands';
import {registerManifest} from './manifestProvider';
import {registerFormatting} from './formatting';
import {config} from './configuration';
import {owningProject} from './packages';
let server:Server|undefined;
export async function activate(context:vscode.ExtensionContext) {
    server=new Server(context);registerCommands(context,server);registerManifest(context);registerFormatting(context);
    const recognize=async(document:vscode.TextDocument)=>{
        if(document.uri.scheme!=='file')return;
        if(path.extname(document.uri.fsPath)==='.lua'&&document.languageId!=='luau') {
            const root=owningProject(document.uri.fsPath,vscode.workspace.getWorkspaceFolder(document.uri)?.uri.fsPath);
            if(fs.existsSync(path.join(root,'xtpkg.toml')))await vscode.languages.setTextDocumentLanguage(document,'luau');
        }
        if(['luau','lua'].includes(document.languageId))await server?.start();
    };
    context.subscriptions.push(vscode.workspace.onDidOpenTextDocument(document=>void recognize(document)),
        vscode.workspace.onDidChangeConfiguration(event=>{
            if(!event.affectsConfiguration('luauxtx'))return;
            if(event.affectsConfiguration('luauxtx.lsp.path')||event.affectsConfiguration('luauxtx.lsp.enabled'))void server?.restart();
            else void server?.applySettings();
        }),vscode.workspace.onDidGrantWorkspaceTrust(()=>void server?.restart()));
    for(const document of vscode.workspace.textDocuments)await recognize(document);
    if(vscode.workspace.workspaceFolders?.some(root=>fs.existsSync(path.join(root.uri.fsPath,'xtpkg.toml'))))await server.start();
    return {get client(){return server?.client;},output:server.output};
}
export async function deactivate(){await server?.stop();server=undefined;}
