import * as vscode from 'vscode';
import * as assert from 'node:assert/strict';
import * as path from 'node:path';
async function until<T>(callback:()=>Promise<T|undefined>,description:string):Promise<T> {
    const deadline=Date.now()+20000;
    while(Date.now()<deadline){const result=await callback();if(result!==undefined)return result;await new Promise(resolve=>setTimeout(resolve,100));}
    throw new Error('Timed out: '+description);
}
export async function run() {
    const extension=vscode.extensions.getExtension('LuauXTX.luauxtx');assert.ok(extension);
    const api=await extension.activate();assert.ok(extension.isActive);
    const root=vscode.workspace.workspaceFolders![0].uri;const file=vscode.Uri.joinPath(root,'main.luau');
    await vscode.workspace.fs.writeFile(file,Buffer.from('--!strict\nlocal value: number="bad"\nlocal fs=require("@luauxtx/system/fs")\nfs.\n'));
    const document=await vscode.workspace.openTextDocument(file);await vscode.window.showTextDocument(document);
    await until(async()=>api.client?.isRunning()?true:undefined,'server startup');
    await until(async()=>vscode.languages.getDiagnostics(file).some(item=>item.message.includes('number'))?true:undefined,'type diagnostics');
    const completion=await until(async()=>{
        const list=await vscode.commands.executeCommand<vscode.CompletionList>('vscode.executeCompletionItemProvider',file,new vscode.Position(3,3));
        return list?.items.some(item=>(typeof item.label==='string'?item.label:item.label.label)==='readSync')?list:undefined;
    },'native member completion');assert.ok(completion.items.length>0);
    const symbols=await vscode.commands.executeCommand<vscode.DocumentSymbol[]>('vscode.executeDocumentSymbolProvider',file);assert.ok(symbols?.length);
    assert.ok((await vscode.commands.getCommands()).includes('luauxtx.add'));
    await vscode.commands.executeCommand('luauxtx.restartServer');
    await until(async()=>api.client?.isRunning()?true:undefined,'explicit restart');
    await vscode.workspace.getConfiguration('luauxtx',file).update('inlayHints.enabled',false,vscode.ConfigurationTarget.Workspace);
    assert.equal(vscode.workspace.getConfiguration('luauxtx',file).get('inlayHints.enabled'),false);
    const manifest=await vscode.workspace.openTextDocument(vscode.Uri.joinPath(root,'xtpkg.toml'));assert.equal(manifest.languageId,'xtpkg');
    console.log('VS Code integration passed: activation, native startup, diagnostics, completion, symbols, commands, restart, settings and manifest language');
}
