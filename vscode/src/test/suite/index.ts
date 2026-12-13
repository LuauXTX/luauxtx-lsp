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
    if(process.env.XTX_TEST_UNTRUSTED==='1')assert.equal(vscode.workspace.isTrusted,false,'Test editor did not enter Restricted Mode');
    const root=vscode.workspace.workspaceFolders![0].uri;const file=vscode.Uri.joinPath(root,'main.luau');
    await vscode.workspace.fs.writeFile(file,Buffer.from('--!strict\nlocal value: number="bad"\nlocal fs=require("@xtx/system/fs")\nfs.\n'));
    const document=await vscode.workspace.openTextDocument(file);await vscode.window.showTextDocument(document);
    await until(async()=>api.client?.isRunning()?true:undefined,'server startup');
    if(process.env.XTX_TEST_UNTRUSTED==='1') {
        assert.equal(vscode.workspace.isTrusted,false,'Expected a real Restricted Mode workspace');
        let tasks=0;const subscription=vscode.tasks.onDidStartTask(()=>tasks++);
        try {
            await vscode.commands.executeCommand('luauxtx.install',file);
            await new Promise(resolve=>setTimeout(resolve,200));assert.equal(tasks,0,'Untrusted install started a tool');
            const edits=await vscode.commands.executeCommand<vscode.TextEdit[]>('vscode.executeFormatDocumentProvider',file,{tabSize:4,insertSpaces:true});assert.equal(edits?.length??0,0);
            console.log('VS Code Restricted Mode passed: bundled analysis, ignored custom executable, blocked tool execution and formatting');
        }finally{subscription.dispose();}
        return;
    }
    await until(async()=>vscode.languages.getDiagnostics(file).some(item=>item.message.includes('number'))?true:undefined,'type diagnostics');
    const completion=await until(async()=>{
        const list=await vscode.commands.executeCommand<vscode.CompletionList>('vscode.executeCompletionItemProvider',file,new vscode.Position(3,3));
        return list?.items.some(item=>(typeof item.label==='string'?item.label:item.label.label)==='readSync')?list:undefined;
    },'native member completion');assert.ok(completion.items.length>0);
    const symbols=await vscode.commands.executeCommand<vscode.DocumentSymbol[]>('vscode.executeDocumentSymbolProvider',file);assert.ok(symbols?.length);
    assert.ok((await vscode.commands.getCommands()).includes('luauxtx.add'));
    await vscode.commands.executeCommand('luauxtx.restartServer');
    await until(async()=>api.client?.isRunning()?true:undefined,'explicit restart');
    const stopped=api.client.serverProcess;assert.ok(stopped?.pid);stopped.kill();
    await until(async()=>api.client?.isRunning()&&api.client.serverProcess?.pid!==stopped.pid?true:undefined,'automatic crash recovery');
    await vscode.workspace.getConfiguration('luauxtx',file).update('analysis.diagnostics',false,vscode.ConfigurationTarget.Workspace);
    await until(async()=>vscode.languages.getDiagnostics(file).length===0?true:undefined,'disable diagnostics');
    await vscode.workspace.getConfiguration('luauxtx',file).update('analysis.diagnostics',true,vscode.ConfigurationTarget.Workspace);
    await until(async()=>vscode.languages.getDiagnostics(file).some(item=>item.message.includes('number'))?true:undefined,'restore diagnostics');
    await vscode.workspace.getConfiguration('luauxtx',file).update('inlayHints.enabled',false,vscode.ConfigurationTarget.Workspace);
    assert.equal(vscode.workspace.getConfiguration('luauxtx',file).get('inlayHints.enabled'),false);
    const manifest=await vscode.workspace.openTextDocument(vscode.Uri.joinPath(root,'xtpkg.toml'));assert.equal(manifest.languageId,'xtpkg');
    if(process.env.XTX_TEST_STYLUA) {
        await vscode.workspace.getConfiguration('luauxtx',file).update('formatting.path',process.env.XTX_TEST_STYLUA,vscode.ConfigurationTarget.Workspace);
        const formatted=vscode.Uri.joinPath(root,'format.luau');await vscode.workspace.fs.writeFile(formatted,Buffer.from('local value:number="bad"\nreturn value\n'));
        await vscode.workspace.openTextDocument(formatted);
        const edits=await vscode.commands.executeCommand<vscode.TextEdit[]>('vscode.executeFormatDocumentProvider',formatted,{tabSize:4,insertSpaces:true});
        assert.ok(edits?.length);const formattedText=await vscode.workspace.openTextDocument(formatted);
        const edit=new vscode.WorkspaceEdit();edit.set(formatted,edits!);await vscode.workspace.applyEdit(edit);
        assert.ok(formattedText.getText().includes('local value: number = "bad"'));
    }
    if(process.env.XTX_TEST_RUNTIME) {
        const marker=vscode.Uri.joinPath(root,'run result.txt');const script=vscode.Uri.joinPath(root,'file with spaces.luau');
        await vscode.workspace.fs.writeFile(script,Buffer.from('fs.writeSync('+JSON.stringify(marker.fsPath.replace(/\\/g,'/'))+',"forwarded")'));
        const runnable=await vscode.workspace.openTextDocument(script);await vscode.window.showTextDocument(runnable);
        await vscode.workspace.getConfiguration('luauxtx',script).update('runtime.path',process.env.XTX_TEST_RUNTIME,vscode.ConfigurationTarget.Workspace);
        await vscode.workspace.getConfiguration('luauxtx',script).update('runtime.nativeMode','all',vscode.ConfigurationTarget.Workspace);
        await vscode.commands.executeCommand('luauxtx.runFile');
        await until(async()=>{try{return Buffer.from(await vscode.workspace.fs.readFile(marker)).toString()==='forwarded'?true:undefined;}catch{return undefined;}},'Run Current File process task with spaces');
        if(process.env.XTX_TEST_XTPKG) {
            await vscode.workspace.getConfiguration('luauxtx',script).update('xtpkg.path',process.env.XTX_TEST_XTPKG,vscode.ConfigurationTarget.Workspace);
            await vscode.commands.executeCommand('luauxtx.install',file);
            await until(async()=>{try{return Buffer.from(await vscode.workspace.fs.readFile(vscode.Uri.joinPath(root,'xtpkg.lock'))).toString().includes('lock_version = 2')?true:undefined;}catch{return undefined;}},'Install Dependencies process task');
        }
    }
    console.log('VS Code integration passed: activation, native startup, diagnostics, completion, symbols, commands, restart, settings and manifest language');
}
